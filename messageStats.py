# last updated: 12/02/2026

import pickle

import commonWords
import discordData
import displayStats
import graphMessages
import rewind


# Loading bar
def loadbar(iteration, total, prefix='', suffix='', decimals=1, length=100, fill='>'):
    percent = ('{0:.' + str(decimals) + 'f}').format(100 * (iteration / float(total)))
    filledLength = int(length * iteration // total)
    bar = fill * filledLength + '-' * (length - filledLength)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='\r')
    if iteration == total:
        print()


# Convert number to number with commas
def commas(number):
    return "{:,}".format(number)


def ask(question):
    return input(question).strip().lower() == "y"


def ask_unit():
    choices = {"": "day", "d": "day", "day": "day",
               "w": "week", "week": "week",
               "m": "month", "month": "month",
               "y": "year", "year": "year"}
    while True:
        answer = input("Group by (d)ay, (w)eek, (m)onth or (y)ear? [d]: ").strip().lower()
        if answer in choices:
            return choices[answer]
        print("Please enter d, w, m or y.")


def showVoice(path, channels, top_n):
    """All-time hours in voice chat, per person (DM calls) and per server / group chat."""
    try:
        voice = discordData.load_voice(path)
    except OSError as err:
        print(f"\nSkipped voice chat stats: {err}")
        return
    if not voice or voice["sessions"].empty:
        print("\nNo voice chat data found (it's in the export's Activity folder, if you requested it).")
        return
    sessions = rewind.voice_places(voice["sessions"], channels, discordData.load_guild_names(path))
    total = sessions["hours"].sum()
    print(f"\nTime in voice chat (all time): {rewind.fmt_hours(total)} across {commas(len(sessions))} calls")
    lines = []
    people = [(name, h) for name, _, h in rewind.hours_by(sessions, ["dm"])]
    places = [(name, h) for name, _, h in rewind.hours_by(sessions, ["server", "group"])]
    rewind.hour_ranking(lines, f"Voice calls by person (DM calls, top {min(top_n, len(people))} of {len(people)})",
                        people[:top_n], total)
    rewind.hour_ranking(lines, "Voice chat by server / group", places[:top_n], total)
    for line in lines:
        print(line)


def main():
    path = discordData.DEFAULT_PATH
    displayGraph = False
    displayPeople = False
    displayCommonWords = False
    displayS = False
    displayRewind = False

    # Incase user wants to change path
    if ask("The current path is: " + path + "\nDo you want to change the path? (Y/N): "):
        path = input("Enter your path: ").strip()
        print("The new path is: " + path)

    if ask("Do everything (Discord Rewind, messages-over-time graphs, most common words, and the browser dashboard with all of it)? (Y/N): "):
        displayS = True
        displayGraph = True
        displayPeople = True
        displayCommonWords = True
        displayRewind = True
    else:
        displayRewind = ask("Show your Discord Rewind (year in review)? (Y/N): ")
        displayGraph = ask("Graph all your messages over time? (Y/N): ")
        displayPeople = ask("Graph your top chats (DMs, group chats and servers) over time? (Y/N): ")
        displayCommonWords = ask("List your most common words? (Y/N): ")

    channels = discordData.load_channels(
        path,
        progress=lambda i, n: loadbar(i, n, prefix="Reading messages", suffix="Complete", length=50),
    )

    # Sort channels by message count (ascending, same layout the old pickle used)
    channels = sorted(channels, key=lambda c: len(c["messages"]))
    counts = [len(c["messages"]) for c in channels]
    ids = [[c["id"]] for c in channels]
    names = [c["name"] for c in channels]
    messagesSorted = [counts, ids, names]
    row_count = sum(counts)
    length = len(channels)

    print("You have " + commas(row_count) + " messages")

    with open(discordData.output_path('topUsers.pickle'), 'wb') as f:
        pickle.dump(messagesSorted, f)

    print(f"Across {commas(length)} chats (DMs, group DMs and server channels)")

    answer = input(f"\nHow many of your most-messaged chats should be listed? (1-{length}, Enter for 10): ").strip()
    userDisplay = int(answer) if answer.isdigit() else 10
    userDisplay = max(0, min(userDisplay, length))
    print(f"\nYour top {userDisplay} chats by messages you sent:\n")

    for k in range(1, userDisplay + 1):
        print("#" + str(k) + " "
              + discordData.display_name(names[length - k])
              + " [" + commas(counts[length - k]) + " Messages]")

    print("Your total messages are: " + commas(row_count))

    showVoice(path, channels, userDisplay)

    if displayRewind:
        default = rewind.default_year(channels)
        answer = input(f"\nWhich year should your Discord Rewind cover? (Enter for {default}): ").strip()
        rewind.run(path, int(answer) if answer.isdigit() else default)

    # Per-channel stats: rank #k is channels[length - k]
    while length:
        choice = input(f"\nEnter a chat's rank (1-{length}) to see its stats over time, or press Enter to continue: ").strip()
        if not choice:
            break
        if not choice.lstrip('#').isdigit() or not 1 <= int(choice.lstrip('#')) <= length:
            print(f"Please enter a number between 1 and {length}.")
            continue
        graphMessages.graph_channel(channels[length - int(choice.lstrip('#'))], ask_unit())

    if displayGraph:
        print("\nGraphing all your messages over time...")
        graphMessages.graph(path, ask_unit())

    if displayPeople:
        answer = input("\nHow many of your top chats should be graphed? (Enter for 5): ").strip()
        n = int(answer) if answer.isdigit() and int(answer) > 0 else 5
        hide_servers = ask("Hide servers (only rank DMs and group chats)? (Y/N): ")
        kinds = ('dm', 'group') if hide_servers else graphMessages.ALL_KINDS
        unit = ask_unit()
        print(f"Graphing all your messages and your top {n} {'DMs and group chats' if hide_servers else 'chats'} over time...")
        graphMessages.graph_top_chats(path, n, unit, kinds)

    if displayCommonWords:
        print("\nCounting your most common words...")
        commonWords.wordStats(path)

    if displayS:
        print("\nStarting the stats dashboard (open the http://127.0.0.1:8050 link below, Ctrl+C to quit)...")
        displayStats.displayStats(path)


if __name__ == "__main__":
    main()
