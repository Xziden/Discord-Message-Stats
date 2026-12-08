import pandas as pd
import plotly.graph_objects as go

import commonWords
import discordData


def daily_counts_from(df):
    """Messages per day for a messages DataFrame, with days that had no messages filled in as 0."""
    timestamps = pd.to_datetime(df['Timestamp'], format='mixed', utc=True, errors='coerce').dropna()
    if timestamps.empty:
        return pd.DataFrame({'Timestamp': pd.Series(dtype='datetime64[ns]'), 'Messages': pd.Series(dtype=int)})

    days = timestamps.dt.tz_localize(None).dt.normalize()
    counts = days.value_counts().sort_index()
    full_range = pd.date_range(start=counts.index.min(), end=counts.index.max(), freq='D')
    counts = counts.reindex(full_range, fill_value=0)

    return pd.DataFrame({'Timestamp': counts.index, 'Messages': counts.values})


def daily_counts(path=discordData.DEFAULT_PATH):
    """Messages per day across every channel."""
    return daily_counts_from(discordData.all_messages(path))


UNITS = ('day', 'week', 'month', 'year')

# pandas frequency for each unit; a period is labelled by its first day (weeks start on Monday)
_FREQ = {'day': 'D', 'week': 'W-MON', 'month': 'MS', 'year': 'YS'}


def period_label(ts, unit):
    if unit == 'week':
        return f"week of {ts.date()}"   # weeks start on Monday
    if unit == 'month':
        return ts.strftime('%Y-%m')
    if unit == 'year':
        return ts.strftime('%Y')
    return str(ts.date())


def bin_counts(daily, unit='day'):
    """Re-bin a daily-counts DataFrame into weeks (starting Monday), months or years."""
    if unit not in _FREQ:
        raise ValueError(f"unit must be one of {UNITS}, got {unit!r}")
    if unit == 'day' or daily.empty:
        return daily
    s = daily.set_index('Timestamp')['Messages']
    if unit == 'week':
        s = s.resample('W-MON', label='left', closed='left').sum()
    else:
        s = s.resample(_FREQ[unit]).sum()
    return pd.DataFrame({'Timestamp': s.index, 'Messages': s.values})


def summarize(daily, unit='day'):
    """Summary statistics for a daily-counts DataFrame, with per-period stats binned by unit."""
    if daily.empty:
        return None
    binned = bin_counts(daily, unit)
    active = binned[binned['Messages'] > 0]
    busiest = binned.loc[binned['Messages'].idxmax()]
    return {
        'unit': unit,
        'total': int(daily['Messages'].sum()),
        'first_day': daily['Timestamp'].iloc[0].date(),
        'last_day': daily['Timestamp'].iloc[-1].date(),
        'periods_spanned': len(binned),
        'active_periods': len(active),
        'busiest_period': period_label(busiest['Timestamp'], unit),
        'busiest_count': int(busiest['Messages']),
        'avg_per_active_period': binned['Messages'].sum() / max(len(active), 1),
        'avg_per_period': binned['Messages'].mean(),
    }


def format_summary(stats):
    if stats is None:
        return ["No messages with valid timestamps."]
    u = stats['unit']
    rows = [
        ("Total messages", f"{stats['total']:,}"),
        ("First / last message", f"{stats['first_day']} -> {stats['last_day']}"),
        (f"Active {u}s", f"{stats['active_periods']:,} of {stats['periods_spanned']:,}"),
        (f"Busiest {u}", f"{stats['busiest_period']} ({stats['busiest_count']:,} messages)"),
        (f"Average per active {u}", f"{stats['avg_per_active_period']:.1f}"),
        (f"Average per {u} overall", f"{stats['avg_per_period']:.2f}"),
    ]
    width = max(len(label) for label, _ in rows) + 2
    return [f"{label + ':':<{width}}{value}" for label, value in rows]


def make_figure(df, title="Message Stats"):
    # Define custom color palette
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

    # Generate graph using Figure Constructor
    fig = go.Figure(
        go.Scatter(
            x=df["Timestamp"],
            y=df["Messages"],
            mode="lines" if len(df) > 60 else "lines+markers",
            line=dict(color=colors[0], width=2),
            marker=dict(color=colors[0], size=6)
        )
    )

    fig.update_layout(
        title=title,
        paper_bgcolor="#1c1e26",  # Sets background color outside of the graph
        plot_bgcolor="#0d1117",
        xaxis=dict(
            title="Time",
            linecolor="#7f7f7f",
            tickfont=dict(color="#1f77b4"),
            showgrid=False,
        ),
        yaxis=dict(
            title="Messages",
            linecolor="#7f7f7f",
            tickfont=dict(color="#1f77b4"),
            showgrid=False,
        ),
        font=dict(color="#1f77b4"),
    )
    return fig


def graph(path=discordData.DEFAULT_PATH, unit='day'):
    df = daily_counts(path)
    df.to_csv(discordData.output_path('df1.csv'), index=False)  # always daily; the dashboard re-bins it
    make_figure(bin_counts(df, unit), title=f"Messages per {unit}").show()


# Chat kinds graph_top_chats ranks together by default; short tags shown after each name
ALL_KINDS = ('dm', 'group', 'server')
KIND_TAGS = {'dm': 'DM', 'group': 'group', 'server': 'server', 'other': 'other'}


def merge_servers(channels):
    """Combine each server's channels into one entry named after the server; other chats are unchanged."""
    merged, servers = [], {}
    for c in channels:
        if c['kind'] == 'server' and c['guild']:
            servers.setdefault(c['guild'], []).append(c)
        else:
            merged.append(c)
    for guild, chs in servers.items():
        merged.append({'id': guild, 'name': guild, 'kind': 'server', 'guild': guild,
                       'messages': pd.concat([c['messages'] for c in chs], ignore_index=True)})
    return merged


def top_chats(channels, n=5, kinds=ALL_KINDS):
    """The n chats with the most messages (all-time) among the given kinds ('dm', 'group', 'server').

    Servers count as one chat each (all their channels combined).
    """
    chats = [c for c in merge_servers(channels) if len(c['messages']) and c['kind'] in kinds]
    return sorted(chats, key=lambda c: len(c['messages']), reverse=True)[:n]


def counts_by_person(channels, unit='month', tag_kinds=False):
    """Wide DataFrame: one row per period, one column per chat (in the given order), message counts.

    Every period from the first message to the last is present, with 0 where nobody was messaged.
    tag_kinds adds the chat kind to each column name, e.g. "alice (DM)".
    """
    series = {}
    for c in channels:
        daily = daily_counts_from(c['messages'])
        if daily.empty:
            continue
        name = discordData.display_name(c['name'])
        if tag_kinds:
            name = f"{name} ({KIND_TAGS.get(c['kind'], c['kind'])})"
        if name in series:
            name = f"{name} ({c['id']})"
        series[name] = bin_counts(daily, unit).set_index('Timestamp')['Messages']
    if not series:
        return pd.DataFrame()

    wide = pd.DataFrame(series)
    full = pd.date_range(wide.index.min(), wide.index.max(), freq=_FREQ[unit])
    return wide.reindex(full).fillna(0).astype(int)


# Categorical series colors for a dark surface, in fixed order (never cycled).
SERIES_COLORS = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#0ca30c', '#9085e9', '#e66767']
_DARK = dict(paper_bgcolor="#1a1a19", plot_bgcolor="#1a1a19", font=dict(color="#f0efec"))
_GRID = "#383835"
_HOVER_DATE = {'day': '%Y-%m-%d', 'week': 'week of %Y-%m-%d', 'month': '%b %Y', 'year': '%Y'}


_DASHES = ['solid', 'dash', 'dot', 'dashdot']


TOTAL_COLOR = "#c3c2b7"   # neutral gray, outside the categorical palette


def make_people_figure(wide, unit, title, legend_title="Chat", total=None):
    """Messages per period for each chat, all on one line chart.

    The first 8 chats get distinct colors; after that the colors repeat with a different
    line style (dashed, dotted, ...), so every line is still distinguishable.
    total, if given, is a Series of all messages per period, drawn as a thicker gray line.
    """
    hover = "%{y:,} messages"
    mode = "lines" if len(wide) > 60 else "lines+markers"

    fig = go.Figure()
    if total is not None:
        fig.add_trace(go.Scatter(
            x=total.index, y=total.values, name="All messages", mode=mode,
            line=dict(color=TOTAL_COLOR, width=3), marker=dict(size=8),
            hovertemplate=hover,
        ))
    for i, name in enumerate(wide.columns):
        color = SERIES_COLORS[i % len(SERIES_COLORS)]
        dash = _DASHES[(i // len(SERIES_COLORS)) % len(_DASHES)]
        fig.add_trace(go.Scatter(
            x=wide.index, y=wide[name], name=f"#{i + 1} {name}", mode=mode,
            line=dict(color=color, width=2, dash=dash), marker=dict(size=8),
            hovertemplate=hover,
        ))

    fig.update_layout(title=title, hovermode="x unified", legend=dict(title=legend_title),
                      yaxis_title=f"Messages per {unit}", **_DARK)
    fig.update_xaxes(showgrid=False, linecolor=_GRID, hoverformat=_HOVER_DATE[unit])
    fig.update_yaxes(gridcolor=_GRID, zeroline=False, rangemode="tozero")
    return fig


def graph_top_chats(path=discordData.DEFAULT_PATH, n=5, unit='month', kinds=ALL_KINDS):
    """Show messages per day/week/month/year for your n most-messaged (all-time) chats, plus all messages.

    DMs, group chats and servers are ranked together by default; e.g. kinds=('dm', 'group') leaves servers out.
    """
    unknown = set(kinds) - set(KIND_TAGS)
    if unknown:
        raise ValueError(f"unknown chat kinds {sorted(unknown)}; use some of {ALL_KINDS}")
    wide = counts_by_person(top_chats(discordData.load_channels(path), n, kinds), unit, tag_kinds=len(kinds) > 1)
    if wide.empty:
        print("No chats with valid timestamps to graph.")
        return None
    # All messages, every chat; its period range covers every chat's, so line everyone up on it
    total = bin_counts(daily_counts(path), unit).set_index('Timestamp')['Messages']
    wide = wide.reindex(total.index, fill_value=0)
    title = f"Messages per {unit}: all messages and your top {len(wide.columns)} chats"
    make_people_figure(wide, unit, title, total=total).show()
    return wide


def graph_channel(channel, unit='day'):
    """Print stats for one channel and show its messages-per-day/week/month graph."""
    name = discordData.display_name(channel['name'])
    daily = daily_counts_from(channel['messages'])

    print(f"\nStats for {name} (by {unit}):")
    for line in format_summary(summarize(daily, unit)):
        print("  " + line)

    print("  Top words in this chat:")
    for line in commonWords.format_top_words(commonWords.count_words(channel['messages']), 10):
        print("    " + line)

    if not daily.empty:
        make_figure(bin_counts(daily, unit), title=f"Messages per {unit}: {name}").show()
