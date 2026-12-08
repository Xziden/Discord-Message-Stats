"""Shared helpers for reading a Discord data package.

Supports both export layouts:
  new (2024+): <root>/Messages/c<channel_id>/messages.json  + Messages/index.json
  old:         <root>/messages/<channel_id>/messages.csv    + messages/index.json
"""

import json
import os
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
