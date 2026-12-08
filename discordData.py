"""Shared helpers for reading a Discord data package.

Supports both export layouts:
  new (2024+): <root>/Messages/c<channel_id>/messages.json  + Messages/index.json
  old:         <root>/messages/<channel_id>/messages.csv    + messages/index.json

Voice chat comes from the analytics event logs, <root>/Activity/<kind>/events-*.json
(one JSON object per line), which are only there if the export included "Activity".
"""

import glob
import json
import os
import pickle
import re

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PATH = os.path.join(BASE_DIR, "discord-data")
DATA_DIR = os.path.join(BASE_DIR, "data")      # static inputs shipped with the repo
OUTPUT_DIR = os.path.join(BASE_DIR, "output")  # generated files (contain your data, gitignored)

COLUMNS = ["ID", "Timestamp", "Contents", "Attachments"]

_cache = {}


def output_path(name):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return os.path.join(OUTPUT_DIR, name)


def find_messages_dir(path):
    """Accept either the package root or the Messages folder itself."""
    path = os.path.expanduser(path)
    if os.path.isfile(os.path.join(path, "index.json")):
        return path
    for name in ("Messages", "messages"):
        candidate = os.path.join(path, name)
        if os.path.isdir(candidate):
            return candidate
    raise FileNotFoundError(
        f"Could not find a Messages folder in '{path}'. "
        "Point it at your extracted Discord data package."
    )


def _normalize(df):
    # Map column names case-insensitively onto the canonical ones
    rename = {c: canon for c in df.columns for canon in COLUMNS if c.lower() == canon.lower()}
    df = df.rename(columns=rename)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    return df[COLUMNS]


# channel.json "type" is a string in new exports ("DM", "GUILD_TEXT", ...) and an int in old ones
_DM_TYPES = {"DM", 1}
_GROUP_TYPES = {"GROUP_DM", 3}


def _read_channel_info(folder):
    """channel.json for a channel folder, or {} if it's missing/unreadable."""
    info_file = os.path.join(folder, "channel.json")
    if not os.path.isfile(info_file):
        return {}
    try:
        with open(info_file, "r", encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return {}
    return info if isinstance(info, dict) else {}


def channel_kind(info, name):
    """Classify a channel as 'dm', 'group', 'server' or 'other'."""
    ctype = info.get("type")
    if ctype in _DM_TYPES:
        return "dm"
    if ctype in _GROUP_TYPES:
        return "group"
    if isinstance(info.get("guild"), dict) or (isinstance(ctype, str) and ctype.startswith("GUILD")):
        return "server"
    if str(name).startswith("Direct Message with "):
        return "dm"
    if " in " in str(name):  # index.json names server channels "<channel> in <server>"
        return "server"
    return "other"


def guild_name(info, name):
    guild = info.get("guild")
    if isinstance(guild, dict) and guild.get("name"):
        return guild["name"]
    # Fallback: "<channel> in <server>"; text channel names can't contain spaces, so split on the first " in "
    _, sep, server = str(name).partition(" in ")
    return server if sep else None


def _read_channel(folder):
    json_file = os.path.join(folder, "messages.json")
    csv_file = os.path.join(folder, "messages.csv")
    if os.path.isfile(json_file):
        with open(json_file, "r", encoding="utf-8") as f:
            records = json.load(f)
        return _normalize(pd.DataFrame(records))
    if os.path.isfile(csv_file):
        return _normalize(pd.read_csv(csv_file))
    return None


def load_channels(path=DEFAULT_PATH, progress=None):
    """Return a list of dicts: {id, name, kind, guild, messages (DataFrame)}. Cached per path.

    kind is 'dm', 'group', 'server' or 'other'; guild is the server name (or None).
    """
    messages_dir = find_messages_dir(path)
    if messages_dir in _cache:
        return _cache[messages_dir]

    index_file = os.path.join(messages_dir, "index.json")
    index = {}
    if os.path.isfile(index_file):
        with open(index_file, "r", encoding="utf-8") as f:
            index = json.load(f)

    folders = sorted(
        e for e in os.listdir(messages_dir)
        if os.path.isdir(os.path.join(messages_dir, e))
    )

    channels = []
    for i, entry in enumerate(folders, start=1):
        folder = os.path.join(messages_dir, entry)
        df = _read_channel(folder)
        if df is not None:
            match = re.search(r"\d+", entry)
            channel_id = match.group(0) if match else entry
            info = _read_channel_info(folder)
            name = index.get(channel_id)
            if not name or name == "None":
                # Group DMs are often "None" in index.json but named in channel.json
                name = info.get("name") or f"Unknown channel ({channel_id})"
            channels.append({
                "id": channel_id,
                "name": name,
                "kind": channel_kind(info, name),
                "guild": guild_name(info, name),
                "messages": df,
            })
        if progress:
            progress(i, len(folders))

    _cache[messages_dir] = channels
    return channels


def display_name(name):
    name = str(name).replace("Direct Message with ", "")
    return name[:-2] if name.endswith("#0") else name  # new-style usernames get a "#0" suffix


def all_messages(path=DEFAULT_PATH):
    """All messages from every channel concatenated into one DataFrame."""
    frames = [c["messages"] for c in load_channels(path) if len(c["messages"])]
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------- servers

def _package_root(path):
    """The data package's top folder, even if `path` points at its Messages folder."""
    path = os.path.expanduser(path)
    try:
        return os.path.dirname(find_messages_dir(path))
    except FileNotFoundError:
        return path


def _find_dir(root, name):
    for candidate in (name, name.lower()):
        full = os.path.join(root, candidate)
        if os.path.isdir(full):
            return full
    return None


def load_guild_names(path=DEFAULT_PATH):
    """{guild_id: server name} from Servers/index.json, or {} if the export has none."""
    servers = _find_dir(_package_root(path), "Servers")
    index_file = servers and os.path.join(servers, "index.json")
    if not index_file or not os.path.isfile(index_file):
        return {}
    try:
        with open(index_file, "r", encoding="utf-8") as f:
            index = json.load(f)
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in index.items()} if isinstance(index, dict) else {}


# ---------------------------------------------------------------- voice chat

_VOICE_EVENTS = ("join_voice_channel", "leave_voice_channel", "voice_disconnect")
_VOICE_NEEDLES = tuple(t.encode() for t in _VOICE_EVENTS)
_VOICE_CACHE_VERSION = 1
MAX_VOICE_SESSION_MS = 24 * 3600 * 1000  # anything longer is a lost leave event, not a real call


def _event_files(path):
    activity = _find_dir(_package_root(path), "Activity")
    if not activity:
        return []
    return sorted(glob.glob(os.path.join(activity, "*", "events-*.json")))


def _parse_ts(value):
    """Event timestamps are strings that sometimes carry their own quotes: '"2026-01-01T..Z"'."""
    if value is None:
        return None
    ts = pd.to_datetime(str(value).strip().strip('"'), utc=True, errors="coerce")
    return None if pd.isna(ts) else ts


def _number(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if v == v else None  # drop NaN


def _id(value):
    return None if value in (None, "", "None") else str(value)


def _read_voice_events(files):
    """The few fields we need from every voice event, de-duplicated by event_id
    (the export repeats events across its folders, e.g. tns/ is a subset of reporting/)."""
    seen, events = set(), []
    for file in files:
        with open(file, "rb") as fh:
            for line in fh:
                if not any(needle in line for needle in _VOICE_NEEDLES):
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(e, dict) or e.get("event_type") not in _VOICE_EVENTS:
                    continue
                event_id = e.get("event_id")
                if event_id is not None:
                    if event_id in seen:
                        continue
                    seen.add(event_id)
                ts = _parse_ts(e.get("timestamp"))
                if ts is None:
                    continue
                events.append({
                    "type": e["event_type"],
                    "ts": ts,
                    "channel": _id(e.get("channel_id")),
                    "guild": _id(e.get("guild_id")),
                    "channel_type": _id(e.get("channel_type")),
                    "duration_ms": _number(e.get("duration")),
                    "speaking_s": _number(e.get("duration_speaking")),
                })
    return events


def voice_sessions(events):
    """One row per voice session you ended: start, end (UTC), ms, channel, guild, channel_type.

    Each leave_voice_channel is a session. Its `duration` (milliseconds) is used when it's
    valid; otherwise the session runs from your last join to that channel.
    """
    guild_of = {e["channel"]: e["guild"] for e in events if e["channel"] and e["guild"]}
    open_joins, rows = {}, []
    for e in sorted(events, key=lambda e: e["ts"]):
        ch = e["channel"]
        if e["type"] == "join_voice_channel":
            if ch:
                open_joins[ch] = e["ts"]
        elif e["type"] == "leave_voice_channel":
            joined = open_joins.pop(ch, None)
            ms = e["duration_ms"]
            if not ms or ms <= 0:
                ms = (e["ts"] - joined).total_seconds() * 1000 if joined is not None else None
            if not ms or ms <= 0 or ms > MAX_VOICE_SESSION_MS:
                continue
            rows.append({
                "start": e["ts"] - pd.Timedelta(milliseconds=ms),
                "end": e["ts"],
                "ms": ms,
                "channel": ch,
                "guild": guild_of.get(ch),
                "channel_type": e["channel_type"],
            })
    return pd.DataFrame(rows, columns=["start", "end", "ms", "channel", "guild", "channel_type"])


def speaking_time(events):
    """When each voice connection ended and how many seconds you spoke in it."""
    rows = [{"ts": e["ts"], "seconds": e["speaking_s"]} for e in events
            if e["type"] == "voice_disconnect" and e["speaking_s"]
            and 0 < e["speaking_s"] <= MAX_VOICE_SESSION_MS / 1000]
    return pd.DataFrame(rows, columns=["ts", "seconds"])


def load_voice(path=DEFAULT_PATH, log=print):
    """{'sessions': DataFrame, 'speaking': DataFrame}, or None if the export has no voice events.

    The event logs run to gigabytes, so the voice events are cached in output/ and only
    re-read when the logs change.
    """
    files = _event_files(path)
    if not files:
        return None
    key = (_VOICE_CACHE_VERSION, [(f, os.path.getsize(f), os.path.getmtime(f)) for f in files])
    cache_file = output_path("voice_events.pickle")
    events = None
    try:
        with open(cache_file, "rb") as f:
            cached = pickle.load(f)
        if cached.get("key") == key:
            events = cached["events"]
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError, KeyError, TypeError):
        pass
    if events is None:
        if log:
            log("Reading voice activity from your event logs (only slow the first time)...")
        events = _read_voice_events(files)
        try:
            with open(cache_file, "wb") as f:
                pickle.dump({"key": key, "events": events}, f)
        except OSError:
            pass
    if not events:
        return None
    return {"sessions": voice_sessions(events), "speaking": speaking_time(events)}
