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


UNITS = ('day', 'week', 'month')


def period_label(ts, unit):
    if unit == 'week':
        return f"week of {ts.date()}"   # weeks start on Monday
    if unit == 'month':
        return ts.strftime('%Y-%m')
    return str(ts.date())


def bin_counts(daily, unit='day'):
    """Re-bin a daily-counts DataFrame into weeks (starting Monday) or months."""
    if unit == 'day' or daily.empty:
        return daily
    s = daily.set_index('Timestamp')['Messages']
    if unit == 'week':
        s = s.resample('W-MON', label='left', closed='left').sum()
    elif unit == 'month':
        s = s.resample('MS').sum()
    else:
        raise ValueError(f"unit must be one of {UNITS}, got {unit!r}")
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
