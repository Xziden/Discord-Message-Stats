"""Discord Rewind: a year-in-review of the messages you sent.

Run on its own:  python rewind.py [YEAR] [--path PATH] [--json FILE] [--no-open]
or pick it from messageStats.py.

Discord exports timestamps in UTC; they're converted to this computer's local
timezone so "peak hour" and "busiest day" match your own clock.
"""

import argparse
import json
import re
import webbrowser
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from dateutil import tz

import commonWords
import discordData

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_CUSTOM_EMOJI = re.compile(r"<a?:(\w+):\d+>")
_EMOJI_CORE = (
    r"[\U0001F300-\U0001FAFF☀-➿⬅-⭕⌚-⏿]"
    r"️?[\U0001F3FB-\U0001F3FF]?"
)
_UNICODE_EMOJI = re.compile(
    r"[\U0001F1E6-\U0001F1FF]{2}"                      # flags
    rf"|{_EMOJI_CORE}(?:‍{_EMOJI_CORE})*"          # emoji, incl. skin tones and ZWJ sequences
)


# ---------------------------------------------------------------- helpers

def local_timezone():
    return tz.tzlocal()


def fmt_hour(h):
    return f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"


def fmt_day(d):
    return f"{d:%b} {d.day}"


def fmt_hours(h):
    if h < 1:
        m = round(h * 60)
        return f"{m} minute{'s' if m != 1 else ''}"
    text = f"{h:.1f}".rstrip("0").rstrip(".") if h < 10 else f"{h:,.0f}"
    return f"{text} hour{'s' if text != '1' else ''}"


def hour_persona(h):
    if 5 <= h < 12:
        return "Early bird"
    if 12 <= h < 18:
        return "Afternoon chatter"
    if 18 <= h < 24:
        return "Evening regular"
    return "Night owl"


def _pct(part, whole):
    return 100 * part / whole if whole else 0


def _all_messages(channels, tzinfo):
    """Every message as one DataFrame with a local-time 'ts' and its 'channel' id."""
    frames = []
    for c in channels:
        m = c["messages"]
        if len(m):
            frames.append(pd.DataFrame({
                "Timestamp": m["Timestamp"].values,
                "Contents": m["Contents"].values,
                "Attachments": m["Attachments"].values,
                "channel": c["id"],
            }))
    if not frames:
        return pd.DataFrame(columns=["ts", "Contents", "Attachments", "channel"])
    df = pd.concat(frames, ignore_index=True)
    df["ts"] = pd.to_datetime(df["Timestamp"], format="mixed", utc=True, errors="coerce")
    df = df.dropna(subset=["ts"])
    df["ts"] = df["ts"].dt.tz_convert(tzinfo)
    return df.drop(columns=["Timestamp"])


def available_years(channels, tzinfo=None):
    df = _all_messages(channels, tzinfo or local_timezone())
    return sorted(int(y) for y in df["ts"].dt.year.unique())


def default_year(channels, tzinfo=None):
    """This year if you've sent anything this year, otherwise the latest year with messages."""
    years = available_years(channels, tzinfo)
    if not years:
        return date.today().year
    return date.today().year if date.today().year in years else years[-1]


def _ranked(counts, label, n=3):
    """[(label, count)] for the top n keys of a Counter/Series."""
    return [(label(k), int(v)) for k, v in counts.head(n).items()]


def top_words(df, n=5):
    """Most common real words: stop words removed, and emoji / custom-emoji / link tokens skipped."""
    counts = commonWords.count_words(df)
    return [(w, c) for w, c in counts.most_common()
            if re.search(r"[^\W_]", w) and not _CUSTOM_EMOJI.search(w) and "://" not in w][:n]


def count_emoji(contents):
    counts = Counter()
    for text in contents:
        counts.update(f":{name}:" for name in _CUSTOM_EMOJI.findall(text))
        counts.update(_UNICODE_EMOJI.findall(_CUSTOM_EMOJI.sub("", text)))
    return counts


def _longest_streak(days):
    """(length, start, end) of the longest run of consecutive dates."""
    days = sorted(days)
    best = (1, days[0], days[0])
    run_start, run_len = days[0], 1
    for prev, d in zip(days, days[1:]):
        if (d - prev).days == 1:
            run_len += 1
        else:
            run_start, run_len = d, 1
        if run_len > best[0]:
            best = (run_len, run_start, d)
    return best


# ---------------------------------------------------------------- voice

# channel_type in the event logs: 1 DM call, 3 group call, 2 server voice channel, 13 stage
_CALL_KINDS = {"1": ("dm", "Unknown DM"), "3": ("group", "Unknown group chat")}


def voice_places(sessions, channels, guild_names):
    """`sessions` with 'name', 'kind' ('dm', 'group' or 'server') and 'hours' columns added.

    The export only logs your own voice events, so a person can only be named for DM
    calls; server voice channels are grouped by server.
    """
    by_id = {c["id"]: c for c in channels}

    def place(ch, guild, channel_type):
        info = by_id.get(ch)
        if info and info["kind"] in ("dm", "group"):
            return discordData.display_name(info["name"]), info["kind"]
        if channel_type in _CALL_KINDS:
            kind, unknown = _CALL_KINDS[channel_type]
            return unknown, kind
        return guild_names.get(guild) or (info and info["guild"]) or "Unknown server", "server"

    places = [place(*row) for row in zip(sessions["channel"], sessions["guild"], sessions["channel_type"])]
    out = sessions.copy()
    out["name"] = [name for name, _ in places]
    out["kind"] = [kind for _, kind in places]
    out["hours"] = out["ms"] / 3_600_000
    return out


def hours_by(sessions, kinds):
    """[(name, kind, hours)] for the given kinds, most hours first."""
    sub = sessions[sessions["kind"].isin(kinds)]
    totals = sub.groupby(["name", "kind"])["hours"].sum().sort_values(ascending=False)
    return [(name, kind, float(h)) for (name, kind), h in totals.items()]


def voice_stats(voice, year, tzinfo, channels, guild_names, n_people=10, n_places=5):
    """Hours in voice chat during `year` (by when each session started), or None."""
    if not voice or voice["sessions"].empty:
        return None
    sessions = voice["sessions"]
    start = sessions["start"].dt.tz_convert(tzinfo)
    in_year = (start.dt.year == year).values
    if not in_year.any():
        return None
    yr = voice_places(sessions[in_year].reset_index(drop=True), channels, guild_names)
    start = start[in_year].reset_index(drop=True)

    speaking = voice["speaking"]
    speaking_hours = 0.0
    if not speaking.empty:
        spoke_at = speaking["ts"].dt.tz_convert(tzinfo)
        speaking_hours = float(speaking.loc[spoke_at.dt.year == year, "seconds"].sum() / 3600)

    people = hours_by(yr, ["dm"])
    longest = yr["hours"].idxmax()
    return {
        "hours": float(yr["hours"].sum()),
        "sessions": int(len(yr)),
        "days": int(start.dt.date.nunique()),
        "speaking_hours": speaking_hours,
        "longest": (float(yr.at[longest, "hours"]), start[longest].date(), yr.at[longest, "name"]),
        "people_count": len(people),
        "people": [(name, h) for name, _, h in people[:n_people]],
        "places": hours_by(yr, ["server", "group"])[:n_places],
    }


# ---------------------------------------------------------------- stats

def compute(channels, year, tzinfo=None, voice=None, guild_names=None):
    """All the Rewind stats for `year`, or None if no messages were sent that year.

    `voice` is discordData.load_voice() output (optional); `guild_names` names its servers.
    """
    tzinfo = tzinfo or local_timezone()
    df = _all_messages(channels, tzinfo)
    if df.empty:
        return None
    yr = df[df["ts"].dt.year == year]
    if yr.empty:
        return None

    by_id = {c["id"]: c for c in channels}

    def label(cid):
        return discordData.display_name(by_id[cid]["name"])

    total = len(yr)
    prev_total = int((df["ts"].dt.year == year - 1).sum())

    # Days: the period runs Jan 1 -> Dec 31, or to your newest message if the export was made mid-year
    days = yr["ts"].dt.date
    period_end = min(date(year, 12, 31), df["ts"].max().date())
    days_in_period = (period_end - date(year, 1, 1)).days + 1
    streak_len, streak_start, streak_end = _longest_streak(set(days))

    per_day = days.value_counts()
    busiest_day = per_day.idxmax()
    busiest_day_chat = yr.loc[days == busiest_day, "channel"].value_counts()

    months = yr["ts"].dt.month.value_counts().reindex(range(1, 13), fill_value=0)
    weekdays = yr["ts"].dt.dayofweek.value_counts().reindex(range(7), fill_value=0)
    hours = yr["ts"].dt.hour.value_counts().reindex(range(24), fill_value=0)
    peak_hour = int(hours.idxmax())

    contents = yr["Contents"].dropna().astype(str)
    words = int(contents.str.split().str.len().sum())
    attachments = yr["Attachments"].dropna().astype(str).str.strip()
    files = int(attachments[attachments != ""].str.split().str.len().sum())

    # Who and where
    kinds = yr["channel"].map(lambda cid: by_id[cid]["kind"])
    per_channel = yr["channel"].value_counts()
    dm_counts = yr.loc[kinds == "dm", "channel"].value_counts()
    group_counts = yr.loc[kinds == "group", "channel"].value_counts()
    server_counts = (yr.loc[kinds == "server", "channel"]
                     .map(lambda cid: by_id[cid]["guild"] or "Unknown server")
                     .value_counts())

    # People you DMed for the first time this year
    first_seen = df.groupby("channel")["ts"].min().dt.year
    new_dms = dm_counts[[first_seen[cid] == year for cid in dm_counts.index]]

    first = yr.loc[yr["ts"].idxmin()]

    return {
        "year": year,
        "total": total,
        "prev_total": prev_total,
        "change_pct": _pct(total - prev_total, prev_total) if prev_total else None,
        "words": words,
        "avg_words": words / total,
        "files": files,
        "days_active": int(per_day.size),
        "days_in_period": days_in_period,
        "period_end": period_end,
        "per_active_day": total / per_day.size,
        "streak": (streak_len, streak_start, streak_end),
        "busiest_day": (busiest_day, int(per_day.max()), label(busiest_day_chat.index[0])),
        "daily": [int(per_day.get(date(year, 1, 1) + timedelta(days=i), 0))
                  for i in range((date(year, 12, 31) - date(year, 1, 1)).days + 1)],
        "months": [int(v) for v in months.values],
        "busiest_month": int(months.idxmax()),
        "weekdays": [int(v) for v in weekdays.values],
        "favorite_weekday": int(weekdays.idxmax()),
        "hours": [int(v) for v in hours.values],
        "peak_hour": peak_hour,
        "persona": hour_persona(peak_hour),
        "late_night": int(hours[0:5].sum()),
        "chats": int(per_channel.size),
        "people": int(dm_counts.size),
        "top_people": _ranked(dm_counts, label, n=10),
        "top_servers": _ranked(server_counts, str),
        "server_count": int(server_counts.size),
        "top_groups": _ranked(group_counts, label),
        "new_people": int(new_dms.size),
        "top_new_people": _ranked(new_dms, label),
        "top_words": top_words(yr),
        "top_emoji": count_emoji(contents).most_common(5),
        "first_message": (first["ts"], label(first["channel"])),
        "voice": voice_stats(voice, year, tzinfo, channels, guild_names or {}),
    }


# ---------------------------------------------------------------- terminal

def hour_ranking(lines, title, items, total_hours):
    """Append a ranked list of (name, hours) to `lines`."""
    if not items:
        return
    lines.extend(["", f"  {title}"])
    width = max(len(name) for name, _ in items) + 2
    hours_width = max(len(fmt_hours(h)) for _, h in items)
    for i, (name, h) in enumerate(items, start=1):
        lines.append(f"    #{i:<2} {name:<{width}}{fmt_hours(h):>{hours_width}}  ({_pct(h, total_hours):.0f}%)")


def format_rewind(s):
    year = s["year"]
    lines = ["", "=" * 46, f"{'YOUR DISCORD REWIND ' + str(year):^46}", "=" * 46, ""]

    def row(name, value):
        lines.append(f"  {name + ':':<20}{value}")

    vs = ""
    if s["change_pct"] is not None:
        vs = f"  ({s['change_pct']:+.0f}% vs {year - 1})"
    row("Messages sent", f"{s['total']:,}{vs}")
    row("Words typed", f"{s['words']:,}  (~{s['avg_words']:.1f} per message)")
    if s["files"]:
        row("Files shared", f"{s['files']:,}")
    row("Days active", f"{s['days_active']:,} of {s['days_in_period']:,}"
                       f"  ({_pct(s['days_active'], s['days_in_period']):.0f}%)")
    n, start, end = s["streak"]
    row("Longest streak", f"{n} day{'s' if n != 1 else ''}"
                          + (f"  ({fmt_day(start)} -> {fmt_day(end)})" if n > 1 else ""))
    d, count, chat = s["busiest_day"]
    row("Busiest day", f"{fmt_day(d)}  ({count:,} messages, mostly to {chat})")
    m = s["busiest_month"]
    row("Busiest month", f"{MONTHS[m - 1]}  ({s['months'][m - 1]:,} messages)")
    row("Favorite day", f"{WEEKDAYS[s['favorite_weekday']]}s")
    row("Peak hour", f"{fmt_hour(s['peak_hour'])}  ({s['persona']})")
    row("After midnight", f"{s['late_night']:,} messages between 12 AM and 5 AM")
    ts, chat = s["first_message"]
    row("First message", f"{fmt_day(ts)} at {ts:%H:%M}, to {chat}")
    row("Chats", f"{s['chats']:,}  ({s['people']:,} DMs, {s['server_count']:,} servers)")
    v = s.get("voice")
    if v:
        row("Voice chat", f"{fmt_hours(v['hours'])} across {v['sessions']:,} "
                          f"call{'s' if v['sessions'] != 1 else ''} on {v['days']:,} "
                          f"day{'s' if v['days'] != 1 else ''}")
        if v["speaking_hours"]:
            row("Talking", f"{fmt_hours(v['speaking_hours'])} of that was you talking")
        h, d, where = v["longest"]
        row("Longest call", f"{fmt_hours(h)} on {fmt_day(d)}, in {where}")

    def ranking(title, items):
        if not items:
            return
        lines.extend(["", f"  {title}"])
        width = max(len(name) for name, _ in items) + 2
        num_width = max(len(f"{count:,}") for _, count in items)
        for i, (name, count) in enumerate(items, start=1):
            lines.append(f"    #{i}  {name:<{width}}{count:>{num_width},}  ({_pct(count, s['total']):.1f}%)")

    ranking("Top people", s["top_people"])
    ranking("Top servers", s["top_servers"])
    ranking("Top group chats", s["top_groups"])

    if v:
        hour_ranking(lines, "Voice calls by person (DM calls)", v["people"], v["hours"])
        hour_ranking(lines, "Voice chat by server / group", [(name, h) for name, _, h in v["places"]], v["hours"])

    if s["new_people"]:
        lines.extend(["", f"  New this year: you started DMs with {s['new_people']:,} "
                          f"{'person' if s['new_people'] == 1 else 'people'}"])
        for i, (name, count) in enumerate(s["top_new_people"], start=1):
            lines.append(f"    #{i}  {name}  ({count:,})")

    if s["top_words"]:
        lines.extend(["", "  Top words:  " + ", ".join(f"{w} ({c:,})" for w, c in s["top_words"])])
    if s["top_emoji"]:
        lines.append("  Top emoji:  " + "  ".join(f"{e} {c:,}" for e, c in s["top_emoji"]))
    lines.append("")
    return lines




# ---------------------------------------------------------------- html (web/ Svelte app)

WEB_TEMPLATE = Path(discordData.BASE_DIR) / "web" / "dist" / "index.html"
_PLACEHOLDER = "__REWIND_DATA__"


def _people(items):
    return [{"name": name, "count": count} for name, count in items]


def _voice_payload(v):
    if not v:
        return None
    hours, day, where = v["longest"]
    return {
        "hours": v["hours"],
        "sessions": v["sessions"],
        "days": v["days"],
        "speakingHours": v["speaking_hours"],
        "longest": {"hours": hours, "date": day.isoformat(), "place": where},
        "peopleCount": v["people_count"],
        "people": [{"name": name, "hours": h} for name, h in v["people"]],
        "places": [{"name": name, "kind": kind, "hours": h} for name, kind, h in v["places"]],
    }


def to_payload(s):
    """The stats as plain JSON-able data for the web page (dates as ISO strings, local time)."""
    n, start, end = s["streak"]
    day, day_count, day_chat = s["busiest_day"]
    first_ts, first_chat = s["first_message"]
    return {
        "year": s["year"],
        "total": s["total"],
        "prevTotal": s["prev_total"],
        "changePct": s["change_pct"],
        "words": s["words"],
        "avgWords": s["avg_words"],
        "files": s["files"],
        "daysActive": s["days_active"],
        "daysInPeriod": s["days_in_period"],
        "periodEnd": s["period_end"].isoformat(),
        "perActiveDay": s["per_active_day"],
        "streak": {"days": n, "start": start.isoformat(), "end": end.isoformat()},
        "busiestDay": {"date": day.isoformat(), "count": day_count, "chat": day_chat},
        "daily": s["daily"],
        "months": s["months"],
        "busiestMonth": s["busiest_month"],
        "weekdays": s["weekdays"],
        "favoriteWeekday": s["favorite_weekday"],
        "hours": s["hours"],
        "peakHour": s["peak_hour"],
        "persona": s["persona"],
        "lateNight": s["late_night"],
        "chats": s["chats"],
        "people": s["people"],
        "serverCount": s["server_count"],
        "topPeople": _people(s["top_people"]),
        "topServers": _people(s["top_servers"]),
        "topGroups": _people(s["top_groups"]),
        "newPeople": s["new_people"],
        "topNewPeople": _people(s["top_new_people"]),
        "topWords": [{"word": w, "count": c} for w, c in s["top_words"]],
        "topEmoji": [{"emoji": e, "count": c} for e, c in s["top_emoji"]],
        "firstMessage": {"at": first_ts.strftime("%Y-%m-%dT%H:%M"), "chat": first_chat},
        "voice": _voice_payload(s.get("voice")),
    }


def render_html(stats, template=WEB_TEMPLATE):
    """The built web page with this year's stats baked in (one self-contained, offline file)."""
    template = Path(template)
    if not template.is_file():
        raise FileNotFoundError(
            f"The Rewind page template is missing ({template}).\n"
            "Build it once with:  cd web && pnpm install && pnpm build"
        )
    page = template.read_text(encoding="utf-8")
    if page.count(_PLACEHOLDER) != 1:
        raise ValueError(f"{template} should contain {_PLACEHOLDER} exactly once; rebuild web/.")
    # Escape '<' so a name like "</script>" can't end the data block early
    data = json.dumps(to_payload(stats), ensure_ascii=False).replace("<", "\\u003c")
    return page.replace(_PLACEHOLDER, data)


def write_html(stats, out_file=None):
    out_file = Path(out_file or discordData.output_path(f"rewind_{stats['year']}.html"))
    out_file.write_text(render_html(stats), encoding="utf-8")
    return out_file


# ---------------------------------------------------------------- entry points

def run(path=discordData.DEFAULT_PATH, year=None, open_browser=True, out_file=None, json_file=None):
    """Print the Rewind for `year` and write/open the web version. Returns the stats (or None)."""
    channels = discordData.load_channels(path)
    tzinfo = local_timezone()
    year = year or default_year(channels, tzinfo)
    try:
        voice = discordData.load_voice(path)
    except OSError as err:
        print(f"Skipped voice chat stats: {err}")
        voice = None
    stats = compute(channels, year, tzinfo, voice=voice, guild_names=discordData.load_guild_names(path))
    if stats is None:
        years = available_years(channels, tzinfo)
        print(f"\nNo messages found for {year}."
              + (f" Years with messages: {', '.join(map(str, years))}" if years else ""))
        return None

    for line in format_rewind(stats):
        print(line)

    if json_file:
        Path(json_file).write_text(json.dumps(to_payload(stats), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Rewind data saved to {json_file}")

    try:
        out = write_html(stats, out_file)
    except (FileNotFoundError, ValueError) as err:
        print(f"Skipped the Rewind page: {err}")
        return stats
    print(f"Your Rewind page was saved to {out}")
    if open_browser:
        webbrowser.open(out.resolve().as_uri())
    return stats


def main():
    parser = argparse.ArgumentParser(description="Discord Rewind: your year in messages.")
    parser.add_argument("year", nargs="?", type=int, help="year to rewind (default: this year)")
    parser.add_argument("--path", default=discordData.DEFAULT_PATH, help="extracted Discord data package")
    parser.add_argument("--out", help="where to write the page (default: output/rewind_<year>.html)")
    parser.add_argument("--json", help="also save the raw Rewind data as JSON to this file")
    parser.add_argument("--no-open", action="store_true", help="don't open the page in a browser")
    args = parser.parse_args()
    run(args.path, args.year, open_browser=not args.no_open, out_file=args.out, json_file=args.json)


if __name__ == "__main__":
    main()
