# Discord Message Stats

See how you've used Discord, from your own data package: who you message most, how your activity changed over time, your most-used words, and a year-in-review "Discord Rewind".

Everything runs on your computer. Your data package only includes messages **you** sent, so all stats are about your side of the conversation.

![Discord Rewind](examples/rewind.png)

## What it does

- **Top chats:** your DMs, group chats and server channels, ranked by how many messages you sent.
- **Per-chat stats:** pick any chat to see its activity over time and its most-used words.
- **Messages over time:** a graph of everything you sent, by day, week, month or year.
- **Top chats over time:** your N most-messaged DMs, group chats and servers (or just DMs and group chats) on one graph, next to all your messages, by day, week, month or year.
- **Most common words:** with common English words filtered out.
- **Dashboard:** all of the above in your browser at http://127.0.0.1:8050, with a dropdown to switch between chats.
- **Voice chat hours:** total time in voice, hours per person from DM calls, and hours per server and group chat (all time in `messageStats.py`, per year in the Rewind).
- **Discord Rewind:** your year in review. Total messages, your top people, servers and group chats, busiest days and hours, streaks, new people you started talking to, top words and emoji, and time in voice chat.

![Messages over time](examples/graph.png)

## Setup

1. **Request your data from Discord:** User Settings → Data & Privacy → Request your data. Discord emails you a download link, which can take a few days.
2. **Extract it** into a folder named `discord-data` next to `messageStats.py`, so you have `discord-data/Messages/...`. Both the current export layout and the older one (`messages/` with CSV files) work.
3. **Install the dependencies:** run `nix-shell`, or use Python 3 with `pip install -r requirements.txt`.

Voice chat stats need the **Activity** data in your export (`discord-data/Activity/reporting/events-*.json`). Those logs can be several GB, so the first run reads them once and caches the voice events in `output/voice_events.pickle`. Discord only logs your own side, so time in server voice channels can't be split by who else was there; per-person hours come from DM calls.

## Usage

```
python messageStats.py
```

It asks which features you want, lists your top chats, and lets you open any chat's stats by its rank.

### Discord Rewind

Pick it from `messageStats.py`, or run it on its own:

```
python rewind.py            # this year (or your latest year with messages)
python rewind.py 2024       # a specific year
python rewind.py --no-open  # don't open the page in a browser
```

It prints a summary in the terminal and saves `output/rewind_<year>.html`, a single page that works offline and makes no network requests. Times are shown in your computer's timezone.

## Privacy

Your data package contains every message you've sent on Discord. Don't share it with anyone.

`discord-data/` and `output/` are gitignored. Everything in `output/` is made from your messages, including the Rewind pages, so check what a file contains before you share it.

## Development

The Rewind page is a Svelte + Tailwind app in `web/`. It builds into one file, `web/dist/index.html`, and `rewind.py` fills your stats into it. You only need Node and pnpm to change the design; `nix-shell` includes both.

```
cd web
pnpm install
pnpm dev      # live preview with made-up sample data (src/sample.json)
pnpm build    # rebuild dist/index.html after changing the design
pnpm check    # type-check
```

To preview the design with your own numbers, `python rewind.py --json some-file.json` saves the raw stats. Don't commit that file.

| File | What it does |
| --- | --- |
| `messageStats.py` | The interactive entry point |
| `discordData.py` | Reads the data package (both export layouts) |
| `graphMessages.py` | Messages over time, per-chat summaries |
| `commonWords.py` | Word counts |
| `displayStats.py` | The browser dashboard (Dash) |
| `rewind.py` | Discord Rewind stats, terminal summary and page |
| `web/` | The Rewind page (Svelte + Tailwind) |
| `data/english.csv` | Common English words left out of word counts |

## Credits

- Tyler Luedtke for the loading bar: https://www.youtube.com/watch?v=MtYOrIwW1FQ
- [@Alir3z4](https://github.com/Alir3z4) for the stop words list

Licensed under the GNU GPL v3. See [LICENSE](LICENSE).
