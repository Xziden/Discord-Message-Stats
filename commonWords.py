import json
import os
from collections import Counter

import discordData

_stop_words = None


def stop_words():
    """Common English words (data/english.csv) that are excluded from word counts."""
    global _stop_words
    if _stop_words is None:
        with open(os.path.join(discordData.DATA_DIR, 'english.csv'), 'r', encoding='utf-8') as file:
            _stop_words = {line.strip() for line in file if line.strip()}
    return _stop_words


def count_words(df):
    """Counter of words in a messages DataFrame, lowercased, with stop words removed."""
    # Skip messages with no text (e.g. image-only), which used to show up as 'nan'
    contents = df['Contents'].dropna().astype(str)
    skip = stop_words()

    word_counts = Counter()
    for sentence in contents:
        word_counts.update(w for w in (x.lower().strip() for x in sentence.split()) if w and w not in skip)
    return word_counts


def format_top_words(word_counts, n=10):
    if not word_counts:
        return ["No words found."]
    top = word_counts.most_common(n)
    width = max(len(w) for w, _ in top) + 2
    return [f"#{i:<3}{w:<{width}}{c:,}" for i, (w, c) in enumerate(top, start=1)]


def filterWords(word_counts):
    # Saved for the dashboard (displayStats.py)
    with open(discordData.output_path('word_counts.json'), 'w', encoding='utf-8') as jsonfile:
        json.dump(word_counts, jsonfile)


def wordStats(path=discordData.DEFAULT_PATH, show=20):
    word_counts = count_words(discordData.all_messages(path))
    filterWords(word_counts)

    print(f"\nYour {min(show, len(word_counts))} most common words (all chats, common English words excluded):")
    for line in format_top_words(word_counts, show):
        print("  " + line)
    print(f"Full counts saved to {discordData.output_path('word_counts.json')}")
    return word_counts
