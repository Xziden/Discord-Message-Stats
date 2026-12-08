import json
from collections import Counter

import dash
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

import commonWords
import discordData
import graphMessages

ALL = "__all__"


def overtime_figure(daily, unit, title):
    binned = graphMessages.bin_counts(daily, unit)
    fig = go.Figure(
        data=go.Scatter(x=binned['Timestamp'], y=binned['Messages'],
                        mode="lines" if len(binned) > 60 else "lines+markers"),
        layout=go.Layout(width=2500, height=500),
    )
    fig.update_layout(template='plotly_dark', title=title)
    return fig


def words_figure(word_counts, title):
    top = word_counts.most_common(10)
    fig = go.Figure(
        go.Bar(x=[w for w, _ in top], y=[c for _, c in top], orientation='v'),
        layout=go.Layout(title='', width=1250 - 22, height=500),
    )
    fig.update_layout(template='plotly_dark', title=title)
    return fig


def stats_block(daily, unit):
    lines = graphMessages.format_summary(graphMessages.summarize(daily, unit))
    return html.Pre("\n".join(lines), style={'color': '#dddddd', 'padding': '0 20px'})


def build_app(path=discordData.DEFAULT_PATH):
    df = pd.read_csv(discordData.output_path('df1.csv'), parse_dates=['Timestamp'])
    topUsers = pd.read_pickle(discordData.output_path('topUsers.pickle'))
    x_values = topUsers[0][-11:]
    y_values = [discordData.display_name(name) for name in topUsers[2][-11:]]
    with open(discordData.output_path('word_counts.json'), encoding='utf-8') as f:
        all_words = Counter(json.load(f))

    # Channels for the per-chat dropdown, most messages first
    channels = sorted(discordData.load_channels(path), key=lambda c: len(c['messages']), reverse=True)
    channels = [c for c in channels if len(c['messages'])]
    by_id = {c['id']: c for c in channels}
    options = [{'label': f"All chats ({int(df['Messages'].sum()):,})", 'value': ALL}] + [
        {'label': f"#{rank} {discordData.display_name(c['name'])} ({len(c['messages']):,})", 'value': c['id']}
        for rank, c in enumerate(channels, start=1)
    ]

    fig1 = go.Figure(
        go.Bar(x=x_values, y=y_values, orientation='h'),
        layout=go.Layout(title='', width=1250, height=500),
    )
    fig1.update_layout(template='plotly_dark', title="Top Chats")

    app = dash.Dash(
        __name__,
        meta_tags=[
            {"name": "viewport", "content": "width=device-width, initial-scale=1"}
        ],
    )

    app.layout = html.Div(children=[
        html.H1('Discord Stats', style={'color': 'black', 'text-align': 'center'}),

        html.Div(className='row', style={'display': 'flex', 'align-items': 'center', 'gap': '20px', 'margin': '0 20px 10px'}, children=[
            dcc.Dropdown(id='channel-select', options=options, value=ALL, clearable=False,
                         style={'width': '600px'}),
            dcc.RadioItems(id='unit-select', value='day', inline=True,
                           options=[{'label': f" {u.title()} ", 'value': u} for u in graphMessages.UNITS],
                           style={'color': '#dddddd'}),
        ]),
        html.Div(id='channel-stats'),

        html.Div(className='row', children=[
            html.Div(className='col', children=[
                dcc.Graph(id='top-graph'),
            ], style={'float': 'left', 'width': '100%'}),
        ]),

        html.Div(className='row', children=[
            html.Div(className='col', children=[
                dcc.Graph(id='bottom-left-graph', figure=fig1),
            ], style={'float': 'left', 'width': '50%'}),

            html.Div(className='col', children=[
                dcc.Graph(id='bottom-right-graph'),
            ], style={'float': 'left', 'width': '50%'}),
        ])
    ])

    @app.callback(
        Output('top-graph', 'figure'),
        Output('channel-stats', 'children'),
        Output('bottom-right-graph', 'figure'),
        Input('channel-select', 'value'),
        Input('unit-select', 'value'),
    )
    def update(channel_id, unit):
        if channel_id == ALL or channel_id not in by_id:
            return (overtime_figure(df, unit, f"Messages per {unit}"),
                    stats_block(df, unit),
                    words_figure(all_words, "Top Words"))
        channel = by_id[channel_id]
        name = discordData.display_name(channel['name'])
        daily = graphMessages.daily_counts_from(channel['messages'])
        return (overtime_figure(daily, unit, f"Messages per {unit}: {name}"),
                stats_block(daily, unit),
                words_figure(commonWords.count_words(channel['messages']), f"Top Words: {name}"))

    return app


def displayStats(path=discordData.DEFAULT_PATH):
    app = build_app(path)
    app.run(debug=True, use_reloader=False)
