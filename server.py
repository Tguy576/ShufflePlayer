"""
Shuffle Player - server.py
==========================
Runs on your PC. It is your music LIBRARY: it stores the songs, lets you
add / remove / organise them, and hands them to your iPhone.

The iPhone app downloads every song and keeps its own copy, so it plays
offline. Each time the app is open and can reach this PC it SYNCS:
  * songs you added here are downloaded to the phone
  * songs you removed here are deleted from the phone
  * the phone's shuffle odds and timestamps are backed up here

  * Every song file is stored ONCE, in music/All Songs.
  * Every other FOLDER inside "music" is a playlist: it holds no song files,
    just a hidden list (.songs.json) of which All Songs files it contains.
    So one song can be in many folders without taking extra space.
  * Songs copied straight into a folder (or loose into "music") are moved
    into All Songs automatically and added to that folder's list.

Settings are changed in the app (Settings) and on the manage page
(Library settings) - you don't need to edit this file.

Start it with start.bat (Windows) or:  python server.py
"""

import gzip
import hashlib
import json
import os
import sys
import re
import shutil
import socket
import threading
import time
import uuid
from collections import OrderedDict

from flask import Response, Flask, jsonify, request, send_from_directory, abort

try:
    from mutagen import File as MutagenFile   # reads song lengths
except ImportError:
    MutagenFile = None

# =============================================================================
#  VERSION - shown in the app's Settings and on the manage page, so you can
#  check an update worked. Bump it whenever the code changes.
# =============================================================================
APP_VERSION = "2026.12.31.1"   # build number: only for update checks (devices compare it), never shown
APP_NAME = "1.26.1.13 BETA"        # the version you see: ShufflePlayer.year.update[.small update]

# All other settings are changed in the app (iPhone: Settings) or on the
# manage page (PC: Settings). Library settings are saved in
# "server-settings.json"; these are only the starting values.
DEFAULT_SERVER_SETTINGS = {
    "port": 8080,                          # the number after the colon in the address
    "default_folder": "My Music",          # where songs dropped loose into /music go
    "extensions": [".mp3", ".m4a", ".aac", ".wav"],   # which files count as songs
    "iphone_mode": "app",                  # "app" = Home Screen app, "safari" = a website in Safari
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MUSIC_DIR = os.path.join(BASE_DIR, "music")
WEB_DIR = os.path.join(BASE_DIR, "web")
DATA_FILE = os.path.join(BASE_DIR, "library-data.json")   # song lengths, odds resets
BACKUP_DIR = os.path.join(BASE_DIR, "device-backups")
LYRICS_DIR = os.path.join(BASE_DIR, "lyrics")              # one text file per song: "<song name>.txt"     # each device's shuffle odds/timestamps
OLD_BACKUP_FILE = os.path.join(BASE_DIR, "phone-backup.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "server-settings.json")
KNOWN_EXTENSIONS = [".mp3", ".m4a", ".aac", ".wav"]
ALL_NAME = "All Songs"    # holds every song file; other folders point at these
LINKS_FILE = ".songs.json"  # hidden list of the songs in a folder
INCOMING = ".incoming"      # uploads land here before being sorted into All Songs
ID_FILE = ".folder-id"   # hidden file inside each folder so renames keep its history
COVER_FILE = ".cover.jpg"  # the folder's icon (hidden), set from the app or the manage page

os.makedirs(MUSIC_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024 * 1024  # 4 GB per upload batch
lock = threading.Lock()


# -----------------------------------------------------------------------------
#  Small JSON files
# -----------------------------------------------------------------------------

def read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data, compact=False):
    """compact: for the big files only the app reads. Python's fast JSON writer is only
    used without indentation, and the file is smaller too."""
    text = json.dumps(data, separators=(",", ":")) if compact else json.dumps(data, indent=1)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)   # atomic: never leaves a half-written file
    JSON_CACHE.pop(path, None)


# Parsed JSON files, kept while the file on disk hasn't changed (checked with one "stat" per use,
# so edits made outside the app are still noticed). Never change what these return: copy first.
JSON_CACHE = OrderedDict()
JSON_CACHE_MAX = 512


def file_sig(path):
    """Changes whenever the file does. None = no such file."""
    try:
        st_ = os.stat(path)
    except OSError:
        return None
    return st_.st_mtime_ns, st_.st_size, st_.st_ino


def settled(t_ns):
    """False for a moment after a file's time: a second change in the same instant could look identical."""
    return abs(time.time_ns() - t_ns) > 50_000_000


def read_json_cached(path, default):
    sig = file_sig(path)
    if sig is None:
        JSON_CACHE.pop(path, None)
        return default
    hit = JSON_CACHE.get(path)
    if hit and hit[0] == sig:
        return hit[1]
    data = read_json(path, default)
    if settled(sig[0]):      # just written: another write could still carry the same time
        JSON_CACHE[path] = (sig, data)
        while len(JSON_CACHE) > JSON_CACHE_MAX:
            try:
                JSON_CACHE.popitem(last=False)
            except KeyError:
                break
    return data


def server_settings():
    s = dict(DEFAULT_SERVER_SETTINGS)
    s.update(read_json_cached(SETTINGS_FILE, {}))
    return s


def song_exts():
    return tuple(server_settings()["extensions"])


def migrate_old_backup():
    """Earlier versions kept a single phone-backup.json. Keep it as a device."""
    if os.path.exists(OLD_BACKUP_FILE):
        data = read_json(OLD_BACKUP_FILE, {})
        if data.get("state"):
            data.setdefault("device_id", "iphone-old")
            data.setdefault("device_name", "iPhone")
            write_json(os.path.join(BACKUP_DIR, "iphone-old.json"), data)
        os.remove(OLD_BACKUP_FILE)


def all_backups():
    out = []
    for n in os.listdir(BACKUP_DIR):
        if n.endswith(".json"):
            b = read_json_cached(os.path.join(BACKUP_DIR, n), {})
            if b.get("state"):
                out.append(b)
    return sorted(out, key=lambda b: b.get("received", 0), reverse=True)


def load_data(shared=False):
    """shared: only to look something up (the answer is reused, so it must not be changed)."""
    data = dict(read_json_cached(DATA_FILE, {})) if shared else read_json(DATA_FILE, {})
    data.setdefault("durations", {})
    data.setdefault("resets", {})
    data.setdefault("song_names", {})      # song file -> {"name": shown name ("" = original), "t": when changed (ms)}
    data.setdefault("lyrics_deleted", {})  # song file -> when its lyrics were deleted (ms), so other devices delete theirs too
    data.setdefault("lyrics_links", {})    # export file -> {"file": the original song, "ranges": its kept parts}: one lyrics file for both
    data.setdefault("imports", [])   # per-song settings from imported exports, applied once by every device
    data.setdefault("aliases", {})  # old song ID -> new ID (so the phone keeps its odds)   # folder id -> time "Reset shuffle odds" was pressed
    data.setdefault("audio_rev", {})  # song ID -> when its audio was last replaced (a new address, so old copies aren't reused)
    data.setdefault("replaced", {})  # old song ID -> new ID after "Replace audio": settings move, the old downloaded copy doesn't
    return data


# -----------------------------------------------------------------------------
#  Files and folders
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
#  Lyrics: a plain text file per song in the "lyrics" folder, named after the song.
#  Lines may start with times like [0:12.34] (LRC style) so the app can follow along.
#  The newest version wins: every change carries the time it was made.
# -----------------------------------------------------------------------------

def lyrics_path(song_file):
    return os.path.join(LYRICS_DIR, os.path.splitext(song_file)[0] + ".txt")


def lyrics_owner(data, song_file):
    """The song whose lyrics file this song uses: an export uses its original's (while the original exists)."""
    link = data.get("lyrics_links", {}).get(song_file)
    if link and has_song(link.get("file")):
        return link["file"]
    return song_file


def lyrics_time(data, song_file):
    p = lyrics_path(song_file)
    if os.path.isfile(p):
        return int(os.path.getmtime(p) * 1000)
    return -int(data["lyrics_deleted"].get(song_file, 0))


def safe_name(raw):
    """Keep real names (spaces, accents) but strip anything unsafe."""
    name = os.path.basename((raw or "").replace("\\", "/"))
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name).strip().strip(".")
    return name[:150]


def is_song(path, exts=None):
    return os.path.splitext(path)[1].lower() in (exts or song_exts()) and os.path.isfile(path)


def all_dir():
    path = os.path.join(MUSIC_DIR, ALL_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def raw_folders():
    return [n for n in os.listdir(MUSIC_DIR)
            if os.path.isdir(os.path.join(MUSIC_DIR, n)) and not n.startswith(".")]


def same_bytes(a, b):
    import filecmp
    try:
        return os.path.getsize(a) == os.path.getsize(b) and filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False


def unique_name(name):
    stem, ext = os.path.splitext(name)
    n = 2
    while os.path.exists(os.path.join(all_dir(), name)):
        name = f"{stem} ({n}){ext}"
        n += 1
    return name


ALIASES = {}   # old song ID -> new ID, when a file got a new name on the way in


def note_alias(old_name, size, new_name):
    if old_name != new_name:
        new_size = os.path.getsize(os.path.join(all_dir(), new_name))
        ALIASES[song_id(old_name, size)] = song_id(new_name, new_size)


def adopt_file(src, name=None):
    """Put a song file into All Songs and return its name there.
    name: the name it should have (an upload waits under a temporary name).
    1) Already in All Songs (same bytes, any name)? -> keep that one, drop this copy.
    2) Otherwise move it in (a different song with the same name gets ' (2)')."""
    name = safe_name(name or os.path.basename(src)) or "song" + os.path.splitext(src)[1]
    size = os.path.getsize(src)
    adir = all_dir()
    same = os.path.join(adir, name)
    if os.path.exists(same) and same_bytes(src, same):
        os.remove(src)
        return name
    for other, st_ in scan_songs().items():      # one pass over the folder; only files of the same size are compared
        p = os.path.join(adir, other)
        if st_.st_size == size and same_bytes(src, p):
            os.remove(src)
            note_alias(name, size, other)
            return other
    new = unique_name(name)
    shutil.move(src, os.path.join(adir, new))
    note_alias(name, size, new)
    return new


CODE_PREFIX = re.compile(r"[0-9a-f]{8}-(.+)")


def fix_code_names():
    """Before 2026.12.15, songs added from the app or PC page were saved with an
    8-character code in front of the name ("1d814961-Song.mp3"). Put the real
    names back once, and note the ID change so devices keep odds, names and lyrics."""
    adir, fixed = all_dir(), 0
    data = load_data()
    links = {f: read_links(f) for f in raw_folders() if f != ALL_NAME}
    for old in all_songs():
        m = CODE_PREFIX.fullmatch(old)
        if not m:
            continue
        clean = safe_name(m.group(1))
        if not clean or not is_song(os.path.join(adir, old)):
            continue
        src, dst = os.path.join(adir, old), os.path.join(adir, clean)
        size = os.path.getsize(src)
        if os.path.exists(dst):
            if not same_bytes(src, dst):
                continue                      # a different song already has that name: leave it
            os.remove(src)                    # the same song twice: keep the clean one
        else:
            os.rename(src, dst)
        ALIASES[song_id(old, size)] = song_id(clean, os.path.getsize(dst))
        for f, names in links.items():
            if old in names:
                names[:] = [clean if n == old else n for n in names]
                names[:] = list(dict.fromkeys(names))
                links[f] = names
                write_links(f, names)
        for key in ("song_names", "lyrics_deleted"):
            if old in data[key] and clean not in data[key]:
                data[key][clean] = data[key].pop(old)
        lo, ln = lyrics_path(old), lyrics_path(clean)
        if os.path.isfile(lo) and not os.path.exists(ln):
            os.replace(lo, ln)
        fixed += 1
    if fixed:
        data["aliases"].update(ALIASES)
        write_json(DATA_FILE, data, compact=True)
        print(f"Fixed {fixed} song file name(s) that had a code in front of them.")
    return fixed


def read_links(folder):
    return list(read_json_cached(os.path.join(MUSIC_DIR, folder, LINKS_FILE), []))


def write_links(folder, names):
    path = os.path.join(MUSIC_DIR, folder, LINKS_FILE)
    if os.path.exists(path) and os.name == "nt":   # Windows won't overwrite a hidden file
        os.remove(path)
    write_json(path, names)
    hide_file(path)


def tidy():
    """Called before every look at the library (and once at start-up).
    Moves any real song files into All Songs and lists them in their folder.
    This is also how an older library (songs inside each folder) is converted."""
    all_dir()
    s = server_settings()
    exts = song_exts()
    for folder in raw_folders():
        if folder == ALL_NAME:
            continue
        path = os.path.join(MUSIC_DIR, folder)
        files = sorted((n for n in os.listdir(path) if is_song(os.path.join(path, n), exts)), key=str.lower)
        if files:
            add_links(folder, [adopt_file(os.path.join(path, n)) for n in files])
    loose = [n for n in os.listdir(MUSIC_DIR) if is_song(os.path.join(MUSIC_DIR, n), exts)]
    if loose:
        default = safe_name(s["default_folder"]) or ALL_NAME
        for n in loose:
            got = adopt_file(os.path.join(MUSIC_DIR, n))
            if default.lower() != ALL_NAME.lower():
                add_links(default, [got])


def add_links(folder, names):
    path = os.path.join(MUSIC_DIR, folder)
    if not os.path.isdir(path):
        os.makedirs(path)
        folder_id(folder)
    links = read_links(folder)
    have = {n.lower() for n in links}
    added = []
    for n in names:
        if n.lower() not in have:
            links.append(n)
            have.add(n.lower())
            added.append(n)
    if added:
        write_links(folder, links)
    return added


def list_folders():
    return sorted(raw_folders(), key=str.lower)


def find_folder(name):
    """Folder names can't differ only by capitals ("Gym" and "gym" are the same)."""
    name = (name or "").strip().lower()
    return next((f for f in raw_folders() if f.lower() == name), None)


def require_folder(folder):
    if folder not in list_folders():
        abort(404, "No folder called " + str(folder))
    return os.path.join(MUSIC_DIR, folder)


ID_CACHE = {}   # ID file -> (its signature, the ID in it)


def read_id(path):
    sig = file_sig(path)
    if sig is None:
        return ""
    hit = ID_CACHE.get(path)
    if hit and hit[0] == sig:
        return hit[1]
    try:
        with open(path, "r", encoding="utf-8") as f:
            fid = f.read().strip()
    except OSError:
        return ""
    if fid and settled(sig[0]):
        ID_CACHE[path] = (sig, fid)
    return fid


def folder_id(folder):
    """A permanent ID stored inside the folder, so renaming it (here or in
    File Explorer) keeps its shuffle odds and timestamp on the phone."""
    path = os.path.join(MUSIC_DIR, folder, ID_FILE)
    fid = read_id(path)
    if fid:
        return fid
    fid = uuid.uuid4().hex[:12]
    with open(path, "w", encoding="utf-8") as f:
        f.write(fid)
    hide_file(path)
    return fid


def scan_songs():
    """Every song file in All Songs with its size and times: {name: stat}. One pass over the
    folder (on Windows the sizes and times come with the listing, without opening any file)."""
    exts, out = song_exts(), {}
    with os.scandir(all_dir()) as it:
        for e in it:
            n = e.name
            if os.path.splitext(n)[1].lower() in exts:
                try:
                    if e.is_file():
                        out[n] = e.stat()
                except OSError:      # deleted while looking
                    pass
    KNOWN_SONGS[0] = (out.keys(), exts)
    return out


KNOWN_SONGS = [((), ())]   # the last scan (names, extensions), for quick "is this a song" answers


def has_song(name):
    """Same answer as "name in all_songs()", without listing the whole folder when the last scan saw it."""
    if not name:
        return False
    names, exts = KNOWN_SONGS[0]
    if name in names and exts == song_exts() and os.path.isfile(os.path.join(MUSIC_DIR, ALL_NAME, name)):
        return True
    return name in scan_songs()


def all_songs():
    return sorted(scan_songs(), key=str.lower)


def list_songs(folder, everything=None):
    """The song file names in a folder (all of them for All Songs).
    everything: the result of all_songs(), when you already have it."""
    if everything is None:
        everything = all_songs()
    if folder == ALL_NAME:
        return everything
    return linked_songs(folder, {n.lower(): n for n in everything})


def linked_songs(folder, exists):
    links = read_links(folder)
    kept = [exists[n.lower()] for n in links if n.lower() in exists]
    if len(kept) != len(links):            # songs deleted from All Songs leave every folder
        write_links(folder, kept)
    return sorted(kept, key=str.lower)


def song_id(name, size):
    """Same file name + same size = same song (even if it's in two folders)."""
    return hashlib.sha1(f"{name}|{size}".encode("utf-8")).hexdigest()[:16]


def song_seconds(path):
    if MutagenFile is not None:
        try:
            info = MutagenFile(path)
            if info is not None and info.info:
                return round(float(info.info.length), 1)
        except Exception:
            pass
    return 0.0


FOLD_CASE = os.name == "nt" or sys.platform == "darwin"   # "Song.txt" and "song.txt" are the same file there


def scan_lyrics():
    """Every lyrics file and when it was last changed (ms), from one look at the folder."""
    out = {}
    try:
        with os.scandir(LYRICS_DIR) as it:
            for e in it:
                if e.is_file():
                    out[e.name.lower() if FOLD_CASE else e.name] = int(e.stat().st_mtime * 1000)
    except OSError:
        pass
    return out


SONG_IDS = {}   # (name, size) -> ID, so each one is only worked out once


def all_song_info(data, files, lyr_files):
    """What the app needs to know about every song. files = scan_songs(), lyr_files = scan_lyrics()."""
    durations, names = data["durations"], data["song_names"]
    links, deleted = data["lyrics_links"], data["lyrics_deleted"]
    global SONG_IDS
    ids = {}
    for n, st_ in files.items():
        key = (n, st_.st_size)
        ids[key] = SONG_IDS.get(key) or song_id(*key)
    SONG_IDS = ids
    adir, out = all_dir(), {}
    for n in sorted(files, key=str.lower):
        st_ = files[n]
        size = st_.st_size
        sid = ids[(n, size)]
        if sid not in durations:
            durations[sid] = song_seconds(os.path.join(adir, n))
        stem = os.path.splitext(n)[0]
        link = links.get(n)
        owner = link["file"] if link and link.get("file") in files else n   # an export uses its original's lyrics
        txt = os.path.splitext(owner)[0] + ".txt"
        lyr = lyr_files.get(txt.lower() if FOLD_CASE else txt)
        named = names.get(n) or {}
        out[n] = {
            "id": sid,
            "file": n,
            "title": stem,
            "duration": durations[sid],
            "bytes": size,
            "added": int(added_time(st_)),   # when the file arrived (for "newest" sorting)
            "lyr": -int(deleted.get(owner, 0)) if lyr is None else lyr,   # >0: lyrics last changed then (ms) · <0: deleted then · 0: none
            "nm": named.get("name", ""),     # the name you gave it (same in every folder)
            "nmt": named.get("t", 0),        # when that name was set (newest wins)
        }
        if owner != n:   # for an export: which song's lyrics it shares, and the parts of that song it contains
            out[n]["lyr_of"] = {"id": ids[(owner, files[owner].st_size)], "file": owner,   # (lyric times are the original's; the app converts them)
                                "ranges": link.get("ranges")}
    return out


def added_time(st_):
    if hasattr(st_, "st_birthtime"):      # Mac
        return st_.st_birthtime
    if os.name == "nt":                   # Windows: creation time = when it was copied in
        return st_.st_ctime
    return min(st_.st_mtime, st_.st_ctime)


def cover_version(folder):
    path = os.path.join(MUSIC_DIR, folder, COVER_FILE)
    return int(os.path.getmtime(path) * 1000) if os.path.exists(path) else None


def hide_file(path):
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(path, 0x02)
        except Exception:
            pass


# The finished library, kept until something on disk changes. Every request still looks at the disk
# (one directory listing per folder), so songs you add, replace or delete in File Explorer show up
# at once; only the work of putting the answer together again is saved.
LIB = {"sig": None, "folders": None, "data": None, "json": {}}


def library_state():
    """(what the library looks like on disk now, the song files, the lyrics files)"""
    exts = song_exts()
    real = False                                  # song files outside All Songs, to be moved in
    folders = []
    all_dir()
    with os.scandir(MUSIC_DIR) as top:
        for e in top:
            n = e.name
            if e.is_dir():
                if n == ALL_NAME or n.startswith("."):
                    continue
                row = []
                with os.scandir(e.path) as it:
                    for x in it:
                        if x.name in (LINKS_FILE, ID_FILE, COVER_FILE):
                            row.append((x.name, file_sig(x.path)))
                        elif os.path.splitext(x.name)[1].lower() in exts and x.is_file():
                            real = True
                folders.append((n, tuple(sorted(row, key=lambda r: r[0]))))
            elif os.path.splitext(n)[1].lower() in exts and e.is_file():
                real = True
    files, lyr = scan_songs(), scan_lyrics()
    adir = os.path.join(MUSIC_DIR, ALL_NAME)
    sig = (tuple(sorted(folders)),
           tuple((n, s.st_size, s.st_mtime_ns, s.st_ctime_ns) for n, s in files.items()),
           tuple(lyr.items()),
           file_sig(os.path.join(adir, ID_FILE)), file_sig(os.path.join(adir, COVER_FILE)),
           file_sig(DATA_FILE), file_sig(SETTINGS_FILE))
    return sig, files, lyr, real


def build_library():
    """The folders with their songs, and library-data.json. Shared between requests: don't change them, copy first."""
    with lock:
        sig, files, lyr, real = library_state()
        if real:
            tidy()
            sig, files, lyr, real = library_state()
        if not ALIASES and LIB["sig"] == sig:
            return LIB["folders"], LIB["data"]
        data = load_data()
        before = json.dumps(data, sort_keys=True)
        if ALIASES:
            data["aliases"].update(ALIASES)
            ALIASES.clear()
        info = all_song_info(data, files, lyr)
        exists = {n.lower(): n for n in info}
        order = list_folders()
        lists = {f: list(info) if f == ALL_NAME else linked_songs(f, exists) for f in order}
        for f, names in lists.items():
            if f != ALL_NAME:
                for n in names:
                    info[n]["in"] = info[n].get("in", 0) + 1   # how many folders (besides All Songs) it's in
        folders = []
        for folder in order:
            songs = [info[n] for n in lists[folder]]
            folders.append({
                "all": folder == ALL_NAME,
                "id": folder_id(folder),
                "name": folder,
                "count": len(songs),
                "bytes": sum(s["bytes"] for s in songs),
                "duration": round(sum(s["duration"] for s in songs), 1),
                "cover": cover_version(folder),
                "songs": songs,
            })
        if json.dumps(data, sort_keys=True) != before or not os.path.exists(DATA_FILE):
            write_json(DATA_FILE, data, compact=True)
        folders.sort(key=lambda f: f["name"].lower())
        # Only remember it when the disk still looks the way it did and has been quiet for a moment
        # (two changes in the same instant can carry the same file time).
        now = library_state()[0]
        LIB.update(sig=now if now[1:3] == sig[1:3] and quiet(now) else None, folders=folders, data=data, json={})
        return folders, data


def quiet(sig):
    times = [s[2] for s in sig[1]] + [t * 1_000_000 for _, t in sig[2]]         + [x[1][0] for f in sig[0] for x in f[1] if x[1]] + [x[0] for x in sig[3:] if x]
    return all(settled(t) for t in times)


def phone_chances(backup, fid, songs):
    """Each song's % chance to play next, from a device's last backup.
    Same rules as the app: play mode, smart-shuffle odds and permanent chances."""
    state = backup.get("state") or {}
    strictness = (state.get("settings") or {}).get("strictness", 1.0)
    f = (state.get("folders") or {}).get(fid)
    if not f:
        return {}
    weights = f.get("weights", {})
    ids = [s["id"] for s in songs if s["id"] in weights]
    if not ids:
        return {}
    known = set(ids)
    mode = f.get("mode", "smart")
    if mode in ("order", "repeat"):
        return {}                                   # not chance-based
    if mode == "deck":
        deck = [i for i in f.get("deck") or [] if i in known] or [i for i in ids if i != f.get("current")] or ids
        each, deck = round(100.0 / len(deck), 3), set(deck)
        return {i: each if i in deck else 0 for i in ids}
    if mode == "random":
        base = {i: 0.0 if (i == f.get("current") and len(ids) > 1) else 1.0 for i in ids}
    else:
        base = {i: (weights[i] ** strictness if weights[i] > 0 else 0.0) for i in ids}
    pins = {i: float(p) for i, p in (f.get("pins") or {}).items() if i in known and p and p > 0}
    pinned = min(100.0, sum(pins.values()))
    free = [i for i in ids if i not in pins]
    out = {}
    if free:
        total = sum(base[i] for i in free)
        share = 100.0 - pinned
        for i in free:
            out[i] = (base[i] / total * share) if total > 0 else share / len(free)
        for i, p in pins.items():
            out[i] = p
    else:
        tot = sum(pins.values()) or 1
        out = {i: p / tot * 100 for i, p in pins.items()}
    return {i: round(v, 3) for i, v in out.items()}


# -----------------------------------------------------------------------------
#  Pages and files
# -----------------------------------------------------------------------------

@app.after_request
def no_stale_app(resp):
    """Never let a phone or browser keep an old copy of the app itself:
    it must always ask the PC (that's how updates arrive)."""
    p = request.path
    if p in ("/", "/manage", "/sw.js", "/manifest.json") or p.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        resp.headers["Pragma"] = "no-cache"
    return resp


class Packed:
    """A finished answer that is sent many times: compressed once, and only when a device asks for it."""
    def __init__(self, raw):
        self.raw, self.gz = raw, None

    def response(self, content_type):
        if "gzip" in request.headers.get("Accept-Encoding", "").lower():
            if self.gz is None:
                self.gz = gzip.compress(self.raw, 6, mtime=0)
            resp = Response(self.gz, content_type=content_type)
            resp.headers["Content-Encoding"] = "gzip"
        else:
            resp = Response(self.raw, content_type=content_type)
        resp.headers["Vary"] = "Accept-Encoding"
        return resp


PAGE = {"key": None, "body": None}


@app.route("/")
def player_page():
    """The app. In Safari mode the "open me as my own app" tags are left out."""
    path = os.path.join(WEB_DIR, "player.html")
    safari = server_settings().get("iphone_mode") == "safari"
    key = (file_sig(path), safari)
    if PAGE["key"] != key:
        with open(path, "r", encoding="utf-8") as h:
            html = h.read()
        if safari:
            html = html.replace('<meta name="apple-mobile-web-app-capable" content="yes">', "")
            html = html.replace('<meta name="mobile-web-app-capable" content="yes">', "")
        PAGE.update(key=key, body=Packed(html.encode("utf-8")))
    return PAGE["body"].response("text/html; charset=utf-8")


@app.route("/manage")
def manage_page():
    return send_from_directory(WEB_DIR, "manage.html")


@app.route("/sw.js")
def service_worker():
    # The "service worker" is what lets the app open with no connection.
    resp = send_from_directory(WEB_DIR, "sw.js")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/manifest.json")
def manifest():
    """Tells the iPhone how to open the app from the Home Screen:
    "standalone" = its own app (default), "browser" = in Safari."""
    m = read_json(os.path.join(WEB_DIR, "manifest.json"), {})
    if server_settings().get("iphone_mode") == "safari":
        m["display"] = "browser"
    return jsonify(m)


@app.route("/icon.png")
def icon():
    return send_from_directory(WEB_DIR, "icon.png")


@app.route("/music/<folder>/<path:filename>")
def music_file(folder, filename):
    # Every file lives in All Songs; the folder in the address doesn't matter
    # (older app versions still ask for /music/<their folder>/<file>).
    if not has_song(filename):
        abort(404)
    return send_from_directory(all_dir(), filename, conditional=True)


# -----------------------------------------------------------------------------
#  API used by the phone
# -----------------------------------------------------------------------------

def body():
    return request.get_json(silent=True, force=True) or {}


# A different id every time the server starts, so open pages notice a restart within seconds.
BOOT_ID = uuid.uuid4().hex[:12]


@app.route("/api/version")
def api_version():
    """Tiny and fast: open pages ask every few seconds whether the server restarted or updated."""
    return jsonify({"version": APP_VERSION, "name": APP_NAME, "boot": BOOT_ID})


def live_ids(folders):
    return {s["id"] for f in folders for s in f.get("songs", [])}


def small_json(x):
    return app.json.dumps(x, separators=(",", ":"))


def library_body(folders, data):
    ids = live_ids(folders)
    return {
        "folders": folders,
        "resets": data["resets"],
        "aliases": data["aliases"],
        "replaced": {k: v for k, v in data["replaced"].items() if k not in ids},   # an ID that's a song again isn't "replaced"
        "audio_rev": data["audio_rev"],
        "imports": data["imports"],
        "version": APP_VERSION,
        "version_name": APP_NAME,
        "server_settings": server_settings(),
        "server_time": time.time(),
    }


def compact_library(body):
    """The same library with every song listed once; folders hold positions in that list.
    (In the full form a song is repeated for every folder it's in.)"""
    songs, at = [], {}
    folders = []
    for f in body["folders"]:
        row = []
        for s in f["songs"]:
            i = at.get(s["file"])
            if i is None:
                i = at[s["file"]] = len(songs)
                songs.append(s)
            row.append(i)
        folders.append({**f, "songs": row})
    return {**body, "songs": songs, "folders": folders}


@app.route("/api/library")
def api_library():
    """Everything the phone needs to sync: folders, songs and settings.
    ?compact=1       every song once (smaller and quicker to read on the phone)
    ?have=<stamp>    the stamp of the copy the phone already has: nothing is sent if it's still right"""
    folders, data = build_library()
    kind = "compact" if request.args.get("compact") else "full"
    with lock:
        packs = LIB["json"] if LIB["folders"] is folders else {}
        got = packs.get(kind)
        if not got:
            full = library_body(folders, data)
            text = small_json({k: v for k, v in full.items() if k != "server_time"})
            stamp = hashlib.sha1((kind + text).encode("utf-8")).hexdigest()[:20]
            if kind == "compact":
                text = small_json({**compact_library(full), "stamp": stamp})
            else:
                text = small_json(full)
            got = packs[kind] = (stamp, Packed(text.encode("utf-8")))
    if request.args.get("have") == got[0]:
        return jsonify({"same": True, "stamp": got[0], "version": APP_VERSION, "version_name": APP_NAME})
    return got[1].response("application/json")


@app.route("/api/backup", methods=["GET", "POST"])
def api_backup():
    """Each device (iPhone, laptop…) saves a copy of its shuffle odds,
    timestamps, song names and settings here. A newly added app restores
    from the most recent one."""
    if request.method == "POST":
        data = body()
        dev = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("device_id", "")))[:40]
        if isinstance(data.get("state"), dict) and dev:
            data["received"] = time.time()
            with lock:
                write_json(os.path.join(BACKUP_DIR, dev + ".json"), data, compact=True)
        return jsonify({"ok": True})
    backups = all_backups()
    return jsonify(backups[0] if backups else {})


@app.route("/api/devices")
def api_devices():
    return jsonify([{"id": b.get("device_id"), "name": b.get("device_name") or "Device",
                     "received": b.get("received"), "opened_as": b.get("opened_as"),
                     "ios": b.get("ios")} for b in all_backups()])


@app.route("/api/server-settings", methods=["GET", "POST"])
def api_server_settings():
    """Library settings, changed from the app or the manage page."""
    if request.method == "POST":
        data = body()
        s = server_settings()
        if "default_folder" in data:
            name = safe_name(data["default_folder"])
            if not name:
                return jsonify({"error": "The default folder needs a name."}), 400
            s["default_folder"] = name
        if "extensions" in data:
            exts = [e for e in data["extensions"] if e in KNOWN_EXTENSIONS]
            if not exts:
                return jsonify({"error": "Pick at least one file type."}), 400
            s["extensions"] = exts
        if "iphone_mode" in data:
            if data["iphone_mode"] not in ("app", "safari"):
                return jsonify({"error": "Unknown iPhone mode."}), 400
            s["iphone_mode"] = data["iphone_mode"]
        if "port" in data:
            try:
                port = int(data["port"])
                assert 1024 <= port <= 65535
            except (TypeError, ValueError, AssertionError):
                return jsonify({"error": "The port must be a number from 1024 to 65535."}), 400
            s["port"] = port
        with lock:
            write_json(SETTINGS_FILE, s)
    s = server_settings()
    s["running_port"] = RUNNING_PORT
    s["known_extensions"] = KNOWN_EXTENSIONS
    s["version"] = APP_VERSION
    s["version_name"] = APP_NAME
    return jsonify(s)


# -----------------------------------------------------------------------------
#  API used by the manage page (and folder renaming from the phone)
# -----------------------------------------------------------------------------

@app.route("/api/folders")
def api_folders():
    folders, _ = build_library()
    return jsonify({"folders": [
        {k: f[k] for k in ("id", "name", "count", "bytes", "duration")} for f in folders
    ]})


@app.route("/api/folder/<folder>")
def api_folder(folder):
    require_folder(folder)
    folders, _ = build_library()
    f = dict(next(x for x in folders if x["name"] == folder))
    f["songs"] = [dict(s) for s in f["songs"]]     # the library is shared: change a copy
    backups = all_backups()
    want = request.args.get("device")
    backup = next((b for b in backups if b.get("device_id") == want), backups[0] if backups else {})
    chances = phone_chances(backup, f["id"], f["songs"])
    on_phone = set(backup.get("cached") or [])
    current = (((backup.get("state") or {}).get("folders") or {}).get(f["id"]) or {}).get("current")
    for s in f["songs"]:
        s["chance"] = chances.get(s["id"])
        s["on_phone"] = s["id"] in on_phone
    f["current"] = current
    f["phone_synced"] = backup.get("received")
    f["device_name"] = backup.get("device_name")
    f["device_id"] = backup.get("device_id")
    names = (backup.get("state") or {}).get("songNames") or {}
    for s in f["songs"]:
        s["phone_name"] = names.get(s["id"])
    return jsonify(f)


@app.route("/cover/<folder>")
def folder_cover(folder):
    path = require_folder(folder)
    if not os.path.exists(os.path.join(path, COVER_FILE)):
        abort(404)
    resp = send_from_directory(path, COVER_FILE, mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/api/folder-cover", methods=["POST"])
def api_folder_cover():
    """Set a folder's icon. The app sends a small JPEG (resized on the device)."""
    path = require_folder(request.args.get("folder", ""))
    data = request.get_data()
    if not data or len(data) > 10 * 1024 * 1024:
        return jsonify({"error": "Pick an image under 10 MB."}), 400
    if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
        return jsonify({"error": "That isn't a JPEG or PNG image."}), 400
    target = os.path.join(path, COVER_FILE)
    if os.path.exists(target) and os.name == "nt":   # Windows won't overwrite a hidden file
        os.remove(target)
    with open(target, "wb") as f:
        f.write(data)
    hide_file(target)
    return jsonify({"cover": cover_version(request.args.get("folder", ""))})


@app.route("/api/folder-cover-remove", methods=["POST"])
def api_folder_cover_remove():
    path = require_folder(body().get("name"))
    target = os.path.join(path, COVER_FILE)
    if os.path.exists(target):
        os.remove(target)
    return jsonify({"ok": True})


def name_problem(name, old=None):
    if not name:
        return "Give the folder a name."
    clash = find_folder(name)
    if name.lower() == ALL_NAME.lower() and old != ALL_NAME:
        return f'"{ALL_NAME}" is the folder that holds every song. Pick another name.'
    if clash and clash != old:
        return f'There is already a folder called "{clash}". Folder names must be different (capitals don\'t count).'
    return None


def folder_by_id(fid):
    for f in raw_folders():
        if fid and read_id(os.path.join(MUSIC_DIR, f, ID_FILE)) == fid:
            return f
    return None


def free_name(name, old=None):
    """For changes made on a phone while offline: if the name was taken on the PC
    in the meantime, use "Name 2", "Name 3"… instead of failing."""
    base, n = name, 2
    while name_problem(name, old):
        name = f"{base} {n}"
        n += 1
    return name


@app.route("/api/folder-create", methods=["POST"])
def api_folder_create():
    data = body()
    name, fid = safe_name(data.get("name")), str(data.get("id") or "")
    if fid and not re.fullmatch(r"[A-Za-z0-9_-]{4,40}", fid):
        return jsonify({"error": "Bad folder ID."}), 400
    with lock:
        if fid and folder_by_id(fid):          # already made (a phone retrying)
            return jsonify({"name": folder_by_id(fid), "id": fid})
        if data.get("auto") and name:
            name = free_name(name)
        err = name_problem(name)
        if err:
            return jsonify({"error": err}), 400
        os.makedirs(os.path.join(MUSIC_DIR, name))
        if fid:                                # keep the ID the phone gave it, so its odds etc. carry over
            path = os.path.join(MUSIC_DIR, name, ID_FILE)
            with open(path, "w", encoding="utf-8") as h:
                h.write(fid)
            hide_file(path)
        write_links(name, [])
        return jsonify({"name": name, "id": folder_id(name)})


@app.route("/api/folder-rename", methods=["POST"])
def api_folder_rename():
    data = body()
    old, new = data.get("old"), safe_name(data.get("new"))
    if data.get("id"):
        old = folder_by_id(data["id"]) or old
    require_folder(old)
    if old == ALL_NAME:
        return jsonify({"error": f'"{ALL_NAME}" can\'t be renamed.'}), 400
    with lock:
        if data.get("auto") and new:
            new = free_name(new, old)
        err = name_problem(new, old)
        if err:
            return jsonify({"error": err}), 400
        folder_id(old)   # make sure the ID file exists before moving
        if new != old:
            tmp = os.path.join(MUSIC_DIR, "." + uuid.uuid4().hex[:8])   # lets "gym" -> "Gym" work on Windows
            os.rename(os.path.join(MUSIC_DIR, old), tmp)
            os.rename(tmp, os.path.join(MUSIC_DIR, new))
    return jsonify({"name": new})


@app.route("/api/folder-delete", methods=["POST"])
def api_folder_delete():
    """Deletes the folder (its list). The songs stay in All Songs."""
    data = body()
    name = data.get("name")
    if data.get("id"):
        name = folder_by_id(data["id"])
        if not name:
            return jsonify({"ok": True, "gone": True})   # already deleted
    if name == ALL_NAME:
        return jsonify({"error": f'"{ALL_NAME}" can\'t be deleted.'}), 400
    with lock:
        shutil.rmtree(require_folder(name))
    return jsonify({"ok": True})


@app.route("/api/lyrics")
def api_lyrics_get():
    name = request.args.get("file", "")
    if not has_song(name):
        abort(404)
    d = load_data(shared=True)
    name = lyrics_owner(d, name)
    p = lyrics_path(name)
    if not os.path.isfile(p):
        return jsonify({"text": "", "t": lyrics_time(d, name)})
    with open(p, "r", encoding="utf-8-sig", errors="replace") as h:
        return jsonify({"text": h.read(), "t": int(os.path.getmtime(p) * 1000)})


@app.route("/api/lyrics/download")
def api_lyrics_download():
    name = request.args.get("file", "")
    if not has_song(name):
        abort(404)
    name = lyrics_owner(load_data(shared=True), name)
    if not os.path.isfile(lyrics_path(name)):
        abort(404)
    return send_from_directory(LYRICS_DIR, os.path.basename(lyrics_path(name)), as_attachment=True)


@app.route("/api/lyrics", methods=["POST"])
def api_lyrics_set():
    """Save (or with empty text, delete) a song's lyrics. "t" = when the change was
    made; an older change than the one already here is ignored (newest wins)."""
    data = body()
    name, text = data.get("file", ""), str(data.get("text") or "")
    t = int(data.get("t") or time.time() * 1000)
    if not has_song(name):
        return jsonify({"error": "No such song."}), 404
    if len(text) > 200_000:
        return jsonify({"error": "Lyrics are too long."}), 400
    with lock:
        d = load_data()
        name = lyrics_owner(d, name)   # an export's lyrics are its original's
        have = abs(lyrics_time(d, name))
        if t < have:
            return jsonify({"stale": True, "t": lyrics_time(d, name)})
        p = lyrics_path(name)
        if text.strip():
            os.makedirs(LYRICS_DIR, exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as h:
                h.write(text.replace("\r\n", "\n"))
            os.utime(p, (t / 1000, t / 1000))   # the file's time = when the change was made
            d["lyrics_deleted"].pop(name, None)
        else:
            if os.path.isfile(p):
                os.remove(p)
            d["lyrics_deleted"][name] = t
        write_json(DATA_FILE, d, compact=True)
    return jsonify({"ok": True, "t": t if text.strip() else -t})


@app.route("/api/song-name", methods=["POST"])
def api_song_name():
    """Rename a song everywhere (every folder, every device). The song's file
    stays the same; only the name shown changes. "" goes back to the file name.
    The newest change wins, like lyrics."""
    data = request.get_json(force=True) or {}
    name, new = data.get("file", ""), str(data.get("name") or "").strip()[:200]
    t = int(data.get("t") or time.time() * 1000)
    if not has_song(name):
        return jsonify({"error": "No such song."}), 404
    if new == os.path.splitext(name)[0]:
        new = ""
    with lock:
        d = load_data()
        have = d["song_names"].get(name, {})
        if t < have.get("t", 0):
            return jsonify({"stale": True, **have})
        d["song_names"][name] = {"name": new, "t": t}
        write_json(DATA_FILE, d, compact=True)
    return jsonify({"ok": True, "name": new, "t": t})


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Add songs to a folder. Each file is checked against All Songs first
    (same song already there -> not stored twice), then against the folder
    (already in it -> nothing to do), and only then added."""
    folder = request.args.get("folder", "")
    require_folder(folder)
    inc = os.path.join(MUSIC_DIR, INCOMING)
    os.makedirs(inc, exist_ok=True)
    saved, linked, already, skipped = [], [], [], []
    for f in request.files.getlist("files"):
        name = safe_name(f.filename)
        if not name or os.path.splitext(name)[1].lower() not in server_settings()["extensions"]:
            skipped.append(f.filename)
            continue
        tmp = os.path.join(inc, uuid.uuid4().hex[:8] + "-" + name)
        f.save(tmp)
        with lock:
            before = scan_songs()
            got = adopt_file(tmp, name)
            in_all_already = got in before
            if folder == ALL_NAME:
                (already if in_all_already else saved).append(got)
            elif add_links(folder, [got]):
                (linked if in_all_already else saved).append(got)
            else:
                already.append(got)
    return jsonify({"saved": saved, "linked": linked, "already": already, "skipped": skipped})


def move_song_refs(old, new, data):
    """A song's file got a new name: move everything that's kept by file name."""
    for f in raw_folders():
        if f == ALL_NAME:
            continue
        names = read_links(f)
        if old in names:
            write_links(f, list(dict.fromkeys(new if n == old else n for n in names)))
    for key in ("song_names", "lyrics_deleted"):
        if old in data[key]:
            data[key][new] = data[key].pop(old)
    links = data["lyrics_links"]
    if old in links:
        links[new] = links.pop(old)
    for v in links.values():
        if v.get("file") == old:
            v["file"] = new
    lo, ln = lyrics_path(old), lyrics_path(new)
    if os.path.isfile(lo) and not os.path.exists(ln):
        os.replace(lo, ln)


@app.route("/api/replace", methods=["POST"])
def api_replace():
    """Replace a song's audio with another file. The song keeps its name, lyrics,
    folders and settings (devices move them over by its new ID)."""
    old = request.args.get("file", "")
    up = request.files.get("file")
    if not up:
        return jsonify({"error": "No file was sent."}), 400
    ext = os.path.splitext(safe_name(up.filename) or "")[1].lower()
    if ext not in server_settings()["extensions"]:
        return jsonify({"error": "That isn't a song file this player can use."}), 400
    inc = os.path.join(MUSIC_DIR, INCOMING)
    os.makedirs(inc, exist_ok=True)
    tmp = os.path.join(inc, uuid.uuid4().hex[:8] + "-replace" + ext)
    up.save(tmp)
    with lock:
        if old not in all_songs():
            os.remove(tmp)
            return jsonify({"error": "That song isn't on your PC any more."}), 404
        adir = all_dir()
        old_path = os.path.join(adir, old)
        old_size = os.path.getsize(old_path)
        if same_bytes(tmp, old_path):
            os.remove(tmp)
            return jsonify({"ok": True, "file": old, "same": True})
        base, old_ext = os.path.splitext(old)
        new = old if old_ext.lower() == ext else unique_name(base + ext)
        data = load_data()
        os.replace(tmp, os.path.join(adir, new))
        if new != old:
            os.remove(old_path)
            move_song_refs(old, new, data)
        oid, nid = song_id(old, old_size), song_id(new, os.path.getsize(os.path.join(adir, new)))
        if oid != nid:   # same name and same size (e.g. two WAVs of the same length) keeps the same ID
            for m in ("aliases", "replaced"):           # older IDs that pointed at the old audio point at the new one
                for k, v in data[m].items():
                    if v == oid:
                        data[m][k] = nid
            data["replaced"][oid] = nid
        data["audio_rev"][nid] = int(time.time() * 1000)   # either way: a new audio version
        data["durations"].pop(oid, None)
        shutil.rmtree(os.path.join(SEP_DIR, oid), ignore_errors=True)   # AI-separated parts of the old audio
        write_json(DATA_FILE, data, compact=True)
    return jsonify({"ok": True, "file": new, "id": nid, "old_id": oid})


@app.route("/api/link", methods=["POST"])
def api_link():
    """Add songs that are already in All Songs to a folder (no copying)."""
    data = body()
    folder = data.get("folder")
    require_folder(folder)
    if folder == ALL_NAME:
        return jsonify({"added": [], "missing": []})
    with lock:
        have = {n.lower(): n for n in all_songs()}
        ok = [have[n.lower()] for n in data.get("files", []) if n.lower() in have]
        missing = [n for n in data.get("files", []) if n.lower() not in have]
        added = add_links(folder, ok)
    return jsonify({"added": added, "missing": missing})


@app.route("/api/delete", methods=["POST"])
def api_delete():
    """From a normal folder: takes the songs out of that folder only.
    From All Songs: deletes the files, so they leave every folder."""
    data = body()
    folder = data.get("folder")
    require_folder(folder)
    removed = []
    with lock:
        if folder == ALL_NAME:
            files = set(all_songs())
            for name in data.get("files", []):
                if name in files:
                    os.remove(os.path.join(all_dir(), name))
                    removed.append(name)
            left = {n.lower(): n for n in all_songs()}
            for other in list_folders():
                if other != ALL_NAME:
                    linked_songs(other, left)   # drops the deleted songs from its list
        else:
            gone = {n.lower() for n in data.get("files", [])}
            links = read_links(folder)
            removed = [n for n in links if n.lower() in gone]
            write_links(folder, [n for n in links if n.lower() not in gone])
    return jsonify({"removed": removed})


INTENT = {"play": None, "t": 0}


@app.route("/api/intent")
def api_intent():
    """Called by a Siri shortcut ("Play Gym"): remembers the folder for a few
    minutes; the app picks it up as it opens."""
    name = find_folder(request.args.get("play", ""))
    if not name:
        return "No folder called " + request.args.get("play", ""), 404
    INTENT.update(play=name, t=time.time())
    return "OK - playing " + name


@app.route("/api/intent/take")
def api_intent_take():
    if INTENT["play"] and time.time() - INTENT["t"] < 180:
        name, INTENT["play"] = INTENT["play"], None
        return jsonify({"play": name})
    return jsonify({})



# =============================================================================
#  EXPORT / IMPORT (Admin): move a whole library to another PC.
#  An export is a normal folder:
#     export.json   what's in it (folders, names, stars, cuts, sound, chances)
#     songs/        every song file (from All Songs)
#     lyrics/       one .txt per song that has lyrics
#     covers/       folder icons
#  Importing matches songs by FILE NAME first; songs it doesn't have are added.
#  Lyrics and names in the export replace the ones here; songs the export has no
#  lyrics for keep theirs. Stars, cuts, sound and permanent chances belong to each
#  device, so they're kept here and every device applies them at its next sync.
# =============================================================================
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
IMPORT_DIR = os.path.join(BASE_DIR, "exports", ".incoming")


def ids_to_files():
    return {song_id(n, st_.st_size): n for n, st_ in scan_songs().items()}


@app.route("/api/export", methods=["POST"])
def api_export():
    data = body()
    state = data.get("state") or {}
    # What to include (switches in Admin). Anything not sent counts as on.
    want = {k: (data.get("parts") or {}).get(k, True) is not False for k in
            ("songs", "folders", "covers", "lyrics", "names", "stars", "cuts", "sound", "pins")}
    # Only some songs' files (a list of file names), or all of them (None).
    pick = data.get("song_files")
    pick = {str(x) for x in pick} if isinstance(pick, list) else None
    src_dev = data.get("from_device")
    if src_dev:                                   # another device's backed-up settings
        b = next((b for b in all_backups() if b.get("device_id") == src_dev), None)
        if b:
            state = b.get("state") or {}
    with lock:
        tidy()
        d = load_data()
        id2f = ids_to_files()
        fid2name = {folder_id(f): f for f in list_folders()}
        stamp = time.strftime("%Y-%m-%d %H.%M.%S")
        out = os.path.join(EXPORT_DIR, f"Shuffle Player export {stamp}")
        for sub in ("songs", "lyrics", "covers"):
            if want[sub]:
                os.makedirs(os.path.join(out, sub), exist_ok=True)
        # The song LIST is always included (so the other PC can match the songs it
        # already has by file name); the song FILES only with "Songs" on.
        songs, lyrics = [], []
        for n in all_songs():
            src = os.path.join(all_dir(), n)
            inside = want["songs"] and (pick is None or n in pick)
            if inside:
                shutil.copy2(src, os.path.join(out, "songs", n))
            songs.append({"file": n, "bytes": os.path.getsize(src), "in_export": inside})
            lp = lyrics_path(n)
            if want["lyrics"] and os.path.isfile(lp):
                shutil.copy2(lp, os.path.join(out, "lyrics", os.path.basename(lp)))
                lyrics.append(n)
        folders = []
        for f in list_folders():
            if not want["folders"] and not want["covers"]:
                continue
            entry = {"name": f, "all": f == ALL_NAME, "songs": [] if (f == ALL_NAME or not want["folders"]) else read_links(f)}
            cp = os.path.join(MUSIC_DIR, f, COVER_FILE)
            if want["covers"] and os.path.isfile(cp):
                cover = f"covers/{folder_id(f)}.jpg"
                shutil.copy2(cp, os.path.join(out, cover))
                entry["cover"] = cover
            folders.append(entry)
        per_song = {}
        def put(sid, key, val):
            f = id2f.get(sid)
            if f:
                per_song.setdefault(f, {})[key] = val
        for sid, v in (state.get("favs") or {}).items() if want["stars"] else []:
            if v:
                put(sid, "fav", True)
        for sid, v in (state.get("skips") or {}).items() if want["cuts"] else []:
            put(sid, "cut", v)
        used_presets = set()
        for sid, v in (state.get("songFx") or {}).items() if want["sound"] else []:
            put(sid, "sound", v)
            if isinstance(v, dict) and v.get("eq") not in (None, "main"):
                used_presets.add(v.get("eq"))
        presets = [p for p in (state.get("eqPresets") or []) if p.get("name") in used_presets]
        pins = {}
        for fid, fst in (state.get("folders") or {}).items() if want["pins"] else []:
            fname = fid2name.get(fid)
            for sid, pct in ((fst or {}).get("pins") or {}).items():
                if fname and pct and id2f.get(sid):
                    pins.setdefault(fname, {})[id2f[sid]] = pct
        listed = songs_set(songs)
        names = {n: v["name"] for n, v in d["song_names"].items() if want["names"] and v.get("name") and n in listed}
        manifest = {"type": "shuffle-player-export", "version": APP_VERSION, "made": time.time(), "parts": want,
                    "songs": songs, "folders": folders, "lyrics": lyrics, "names": names,
                    "per_song": per_song, "pins": pins, "presets": presets}
        write_json(os.path.join(out, "export.json"), manifest)
        with open(os.path.join(out, "READ ME.txt"), "w", encoding="utf-8") as h:
            h.write("Shuffle Player export\n\nCopy this whole folder to the other PC. There, open the Shuffle Player app,\n"
                    "tap Admin, then Import, and pick this folder.\n")
    opened = False
    if os.name == "nt" and request.remote_addr in ("127.0.0.1", "::1"):
        try:
            os.startfile(out)                     # show it in File Explorer
            opened = True
        except Exception:
            pass
    return jsonify({"path": out, "songs": sum(1 for x in songs if x["in_export"]), "lyrics": len(lyrics), "folders": len([f for f in folders if not f["all"]]),
                    "names": len(names), "per_song": len(per_song), "opened": opened})


def songs_set(songs):
    return {x["file"] for x in songs}


def import_job_dir(job):
    if not re.fullmatch(r"[a-f0-9]{8,32}", job or ""):
        abort(400, "Bad import job.")
    return os.path.join(IMPORT_DIR, job)


@app.route("/api/import/start", methods=["POST"])
def api_import_start():
    """Step 1: the app sends export.json; the PC says which song files it needs."""
    m = body()
    if m.get("type") != "shuffle-player-export":
        return jsonify({"error": "That folder isn't a Shuffle Player export (no export.json)."}), 400
    job = uuid.uuid4().hex[:16]
    os.makedirs(import_job_dir(job), exist_ok=True)
    write_json(os.path.join(import_job_dir(job), "export.json"), m)
    have = {n.lower() for n in all_songs()}
    need = [] if (m.get("parts") or {}).get("songs") is False else \
        [x["file"] for x in m.get("songs", []) if x.get("in_export", True) and safe_name(x["file"]).lower() not in have]
    return jsonify({"job": job, "need": need})


@app.route("/api/import/file", methods=["POST"])
def api_import_file():
    """Step 2: one file from the export folder (songs/…, lyrics/…, covers/…)."""
    base = import_job_dir(request.args.get("job"))
    rel = request.args.get("path", "").replace("\\", "/")
    parts = rel.split("/")
    if len(parts) != 2 or parts[0] not in ("songs", "lyrics", "covers") or not safe_name(parts[1]):
        return jsonify({"error": "Unexpected file."}), 400
    target = os.path.join(base, parts[0], safe_name(parts[1]))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as h:
        shutil.copyfileobj(request.stream, h, 1024 * 1024)
    return jsonify({"ok": True})


@app.route("/api/import/apply", methods=["POST"])
def api_import_apply():
    """Step 3: put everything in place."""
    job = body().get("job")
    base = import_job_dir(job)
    m = read_json(os.path.join(base, "export.json"), None)
    if not m:
        return jsonify({"error": "Import not found; start again."}), 400
    now_ms = int(time.time() * 1000)
    res = {"matched": 0, "added": 0, "missing": [], "folders_new": 0, "linked": 0, "covers": 0, "lyrics": 0, "names": 0}
    with lock:
        tidy()
        local = {n.lower(): n for n in all_songs()}
        fmap = {}
        # 1) Songs: same file name -> that song. Otherwise add it.
        for x in m.get("songs", []):
            name = safe_name(x["file"])
            if name.lower() in local:
                fmap[x["file"]] = local[name.lower()]; res["matched"] += 1
                continue
            staged = os.path.join(base, "songs", name)
            if not os.path.isfile(staged):
                res["missing"].append(x["file"])
                if not x.get("in_export", True):
                    res["not_exported"] = res.get("not_exported", 0) + 1
                continue
            got = adopt_file(staged)
            local[got.lower()] = got; fmap[x["file"]] = got; res["added"] += 1
        # 2) Folders, their songs and icons
        for f in m.get("folders", []):
            if f.get("all"):
                here = ALL_NAME
            else:
                here = find_folder(f["name"])
                if not here and (m.get("parts") or {}).get("folders") is False:
                    continue                      # only its icon was exported, and that folder isn't here
                if not here:
                    here = free_name(safe_name(f["name"]) or "Imported")
                    os.makedirs(os.path.join(MUSIC_DIR, here)); write_links(here, []); folder_id(here)
                    res["folders_new"] += 1
                res["linked"] += len(add_links(here, [fmap[n] for n in f.get("songs", []) if n in fmap]))
            cv = f.get("cover")
            staged = os.path.join(base, "covers", os.path.basename(cv)) if cv else None
            if staged and os.path.isfile(staged):
                target = os.path.join(MUSIC_DIR, here, COVER_FILE)
                if os.path.exists(target):
                    os.remove(target)
                shutil.copyfile(staged, target); hide_file(target); res["covers"] += 1
        d = load_data()
        # 3) Lyrics in the export replace these songs' lyrics; others keep theirs.
        for n in m.get("lyrics", []):
            staged = os.path.join(base, "lyrics", os.path.splitext(safe_name(n))[0] + ".txt")
            if n in fmap and os.path.isfile(staged):
                os.makedirs(LYRICS_DIR, exist_ok=True)
                lp = lyrics_path(fmap[n])
                shutil.copyfile(staged, lp)
                os.utime(lp, (now_ms / 1000, now_ms / 1000))   # newest, so devices take it
                d["lyrics_deleted"].pop(fmap[n], None); res["lyrics"] += 1
        # 4) Song names (newest wins, so they spread to every device)
        for n, new in (m.get("names") or {}).items():
            if n in fmap and new:
                d["song_names"][fmap[n]] = {"name": str(new)[:200], "t": now_ms}; res["names"] += 1
        # 5) Stars, cuts, sound, permanent chances: each device applies these once.
        per_song = {fmap[n]: v for n, v in (m.get("per_song") or {}).items() if n in fmap}
        pins = {}
        for fname, songs in (m.get("pins") or {}).items():
            here = ALL_NAME if fname.lower() == ALL_NAME.lower() else find_folder(fname)
            if here:
                pins[here] = {fmap[n]: p for n, p in songs.items() if n in fmap}
        if per_song or pins:
            d["imports"] = (d["imports"] + [{"id": job, "t": now_ms, "songs": per_song, "pins": pins,
                                             "presets": m.get("presets") or []}])[-5:]
        res["per_song"] = len(per_song)
        res["pins"] = sum(len(v) for v in pins.values())
        write_json(DATA_FILE, d, compact=True)
    shutil.rmtree(base, ignore_errors=True)
    return jsonify(res)

@app.route("/api/duplicates")
def api_duplicates():
    """Songs in All Songs that are the same recording under different names:
    identical files, or the same length and size within 1%."""
    folders, data = build_library()
    allf = next(f for f in folders if f["all"])
    where = {}
    for f in folders:
        if not f["all"]:
            for s in f["songs"]:
                where.setdefault(s["file"], []).append(f["name"])
    groups, used = [], set()
    songs = sorted((dict(s) for s in allf["songs"]), key=lambda s: s["bytes"])   # copies: the library is shared
    for i, a in enumerate(songs):
        if a["file"] in used:
            continue
        group = [a]
        for j in range(i + 1, len(songs)):
            b = songs[j]
            if b["file"] in used:
                continue
            if b["bytes"] > a["bytes"] * 1.01:
                break
            identical = b["bytes"] == a["bytes"] and same_bytes(os.path.join(all_dir(), a["file"]), os.path.join(all_dir(), b["file"]))
            close = a["duration"] and abs(a["duration"] - b["duration"]) < 1.0
            if identical or close:
                b["identical"] = identical
                group.append(b)
        if len(group) > 1:
            for s in group:
                used.add(s["file"])
                s["folders"] = where.get(s["file"], [])
            groups.append(group)
    return jsonify({"groups": groups})


@app.route("/api/merge", methods=["POST"])
def api_merge():
    """Keep one copy; every folder that had one of the others now has the kept one."""
    data = body()
    keep, drop = data.get("keep"), data.get("remove", [])
    with lock:
        have = set(all_songs())
        if keep not in have:
            return jsonify({"error": "That song is gone."}), 400
        drop = [d for d in drop if d in have and d != keep]
        low = {d.lower() for d in drop}
        for folder in list_folders():
            if folder == ALL_NAME:
                continue
            links = read_links(folder)
            if any(n.lower() in low for n in links):
                write_links(folder, [n for n in links if n.lower() not in low])
                add_links(folder, [keep])
        for d in drop:
            os.remove(os.path.join(all_dir(), d))
    return jsonify({"removed": drop})


@app.route("/api/reset-odds", methods=["POST"])
def api_reset_odds():
    """The odds live on the phone, so this leaves a note the phone acts on
    at its next sync."""
    folder = body().get("folder")
    require_folder(folder)
    with lock:
        data = load_data()
        data["resets"][folder_id(folder)] = time.time()
        write_json(DATA_FILE, data, compact=True)
    return jsonify({"ok": True})


# -----------------------------------------------------------------------------

def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


# =====================================================================
#  AI parts (stem separation) on this PC, with Demucs
#  Optional: nothing here runs until you press "Install" in the parts studio.
#  The browser sends the song already decoded (a plain WAV), so no extra audio
#  tools are needed. The parts are temporary working files in "separations";
#  only what you export is kept, as one song in the Exports folder.
# =====================================================================
SEP_DIR = os.path.join(BASE_DIR, "separations")
SEP_MODEL = "htdemucs_6s"                                       # vocals, drums, bass, guitar, piano, other
SEP_PARTS = ["vocals", "drums", "bass", "guitar", "piano", "other"]
EXPORTS_ID = "exports"                                          # the Exports folder's permanent ID (its name can change)
sep_lock = threading.Lock()
sep_install = {"state": "idle", "log": ""}                      # idle | installing | done | failed
sep_jobs = {}                                                   # song id -> {state, progress, msg, error}
sep_queue = []
sep_cancel = set()
sep_model = None


SEP_NEEDS = ["torch", "numpy", "einops", "julius", "yaml", "tqdm", "safetensors", "huggingface_hub", "demucs"]


def sep_installed():
    import importlib, importlib.util
    importlib.invalidate_caches()
    return all(importlib.util.find_spec(m) is not None for m in SEP_NEEDS)


def sep_song(name):
    """The song's ID and its own working folder."""
    path = os.path.join(all_dir(), name)
    if not has_song(name):
        abort(404, "No such song")
    sid = song_id(name, os.path.getsize(path))
    return sid, os.path.join(SEP_DIR, sid)


def sep_meta(work):
    try:
        with open(os.path.join(work, "meta.json"), encoding="utf-8") as h:
            return json.load(h)
    except (OSError, ValueError):
        return {}


def sep_parts_ready(work):
    return all(os.path.isfile(os.path.join(work, p + ".wav")) for p in SEP_PARTS)


def sep_clean_old(days=7):
    """Parts nobody came back to are deleted after a week (they're big)."""
    if not os.path.isdir(SEP_DIR):
        return
    for d in os.listdir(SEP_DIR):
        p = os.path.join(SEP_DIR, d)
        try:
            if time.time() - os.path.getmtime(p) > days * 86400:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            pass


def sep_run_install():
    """Demucs is installed WITHOUT its own dependencies: one of them (sphn, only used by Demucs to read and
    write audio files) has no ready-made version for new Pythons such as 3.15 on Windows, and building it
    needs Microsoft's C++ tools. Shuffle Player never uses that part: the browser sends the audio already
    decoded. So the parts the model really needs are installed first, then Demucs on its own."""
    import subprocess
    pip = [sys.executable, "-m", "pip", "install", "--upgrade", "--prefer-binary", "--disable-pip-version-check"]
    steps = [("the AI's building blocks (PyTorch and friends)",
              pip + ["torch", "numpy", "einops", "julius", "pyyaml", "tqdm", "safetensors", "huggingface-hub", "lameenc"]),
             ("Demucs", pip + ["--no-deps", "demucs"])]
    sep_install.update(state="installing", log="Downloading and installing the AI (PyTorch + Demucs). This takes a while.\n")
    try:
        for what, cmd in steps:
            sep_install["log"] += f"\n=== Installing {what} ===\n"
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            for line in p.stdout:
                sep_install["log"] = (sep_install["log"] + line)[-6000:]
            p.wait()
            if p.returncode != 0:
                if what.startswith("the AI") and "lameenc" in sep_install["log"][-1500:]:
                    # MP3 exports are optional (WAV is used without it): try again without lameenc
                    p = subprocess.run(cmd[:-1], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
                    sep_install["log"] = (sep_install["log"] + p.stdout)[-6000:]
                if p.returncode != 0:
                    break
        ok = sep_installed()
        sep_install["state"] = "done" if ok else "failed"
        if not ok:
            missing = [m for m in SEP_NEEDS if not __import__("importlib").util.find_spec(m)]
            sep_install["log"] += f"\nThe install didn't finish. Still missing: {', '.join(missing)} (Python {sys.version.split()[0]})."
    except Exception as e:
        sep_install.update(state="failed", log=sep_install["log"] + f"\n{e}")


def read_wav16(path):
    import wave, numpy as np
    with wave.open(path, "rb") as w:
        nc, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if sw != 2:
            raise ValueError("Expected a 16-bit WAV")
        a = np.frombuffer(w.readframes(n), dtype=np.int16).reshape(-1, nc).T.astype(np.float32) / 32768.0
    if nc == 1:
        a = np.vstack([a, a])
    return a[:2], sr


def write_wav16(path, a, sr):
    import wave, numpy as np
    x = (np.clip(a, -1, 1) * 32767).astype(np.int16).T.copy()
    tmp = path + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(x.tobytes())
    os.replace(tmp, path)


def sep_worker():
    global sep_model
    while True:
        with sep_lock:
            if not sep_queue:
                return
            sid, work = sep_queue[0]
        job = sep_jobs[sid]
        try:
            # The model is used directly (not through demucs.api, which needs sphn for files): the same
            # steps as demucs.api's separate_tensor.
            import torch
            from demucs.pretrained import get_model
            from demucs.apply import apply_model
            torch.set_num_threads(max(1, (os.cpu_count() or 2) - 1))
            if sep_model is None:
                job.update(state="running", progress=0, msg="Getting the AI model ready (the first time it's downloaded, about 80 MB)…")
                sep_model = get_model(SEP_MODEL)
                sep_model.cpu().eval()

            def cb(info):
                if sid in sep_cancel:
                    raise KeyboardInterrupt
                n = max(1, info.get("audio_length") or 1)
                frac = (info.get("model_idx_in_bag", 0) + min(1.0, info.get("segment_offset", 0) / n)) / max(1, info.get("models", 1))
                job["progress"] = max(job.get("progress", 0), round(min(0.99, frac), 3))

            job.update(state="running", msg="Splitting the song into parts…")
            wav_np, sr = read_wav16(os.path.join(work, "input.wav"))
            wav = torch.from_numpy(wav_np)
            out_sr = sep_model.samplerate
            if sr != out_sr:
                import julius
                wav = julius.resample_frac(wav, sr, out_sr)
            ref = wav.mean(0)
            mean, std = ref.mean(), ref.std() + 1e-8
            with torch.no_grad():
                out = apply_model(sep_model, ((wav - mean) / std)[None], shifts=1, split=True, overlap=0.25,
                                  device="cpu", num_workers=0, callback=cb, callback_arg={"audio_length": wav.shape[1]})
            out = out * std + mean
            for name, t in zip(sep_model.sources, out[0]):
                write_wav16(os.path.join(work, name + ".wav"), t.cpu().numpy(), out_sr)
            os.remove(os.path.join(work, "input.wav"))
            job.update(state="done", progress=1, msg="")
        except BaseException as e:   # includes the cancel (KeyboardInterrupt)
            if sid in sep_cancel:
                shutil.rmtree(work, ignore_errors=True)
                job.update(state="none", progress=0, msg="")
            else:
                job.update(state="error", msg="", error=f"{type(e).__name__}: {e}"[:600])
        finally:
            sep_cancel.discard(sid)
            with sep_lock:
                if sep_queue and sep_queue[0][0] == sid:
                    sep_queue.pop(0)


@app.route("/api/sep/status")
def api_sep_status():
    name = request.args.get("file", "")
    out = {"installed": sep_installed(), "install": {"state": sep_install["state"], "log": sep_install["log"][-3000:]},
           "parts": SEP_PARTS}
    if name:
        sid, work = sep_song(name)
        job = dict(sep_jobs.get(sid) or {"state": "none", "progress": 0})
        if job["state"] in ("none", "error") and sep_parts_ready(work):
            job = {"state": "done", "progress": 1}
        if job["state"] == "done":
            job["ranges"] = sep_meta(work).get("ranges")
        if job["state"] == "queued":
            with sep_lock:
                ids = [q[0] for q in sep_queue]
            job["ahead"] = ids.index(sid) if sid in ids else 0
        out["job"] = job
    return jsonify(out)


@app.route("/api/sep/install", methods=["POST"])
def api_sep_install():
    if sep_install["state"] != "installing" and not sep_installed():
        threading.Thread(target=sep_run_install, daemon=True).start()
        sep_install["state"] = "installing"
    return api_sep_status()


@app.route("/api/sep/start", methods=["POST"])
def api_sep_start():
    """Body: the song as a 16-bit WAV (decoded by the browser)."""
    name = request.args.get("file", "")
    sid, work = sep_song(name)
    if not sep_installed():
        return jsonify({"error": "The AI isn't installed yet."}), 400
    if sep_parts_ready(work):
        sep_jobs[sid] = {"state": "done", "progress": 1}
        return api_sep_status()
    os.makedirs(work, exist_ok=True)
    tmp = os.path.join(work, "input.wav.part")
    with open(tmp, "wb") as h:
        shutil.copyfileobj(request.stream, h, 1 << 20)
    os.replace(tmp, os.path.join(work, "input.wav"))
    try:   # the parts of the original song that went in (your ✂ cuts already applied), for the lyrics
        rg = json.loads(request.args.get("ranges") or "null")
        rg = [[round(float(a), 3), round(float(b), 3)] for a, b in rg] if isinstance(rg, list) else None
    except (ValueError, TypeError):
        rg = None
    with open(os.path.join(work, "meta.json"), "w", encoding="utf-8") as h:
        json.dump({"ranges": rg}, h)
    with sep_lock:
        if all(q[0] != sid for q in sep_queue):
            sep_queue.append((sid, work))
            sep_jobs[sid] = {"state": "queued", "progress": 0, "msg": "Waiting for the song before it…"}
            if len(sep_queue) == 1:
                threading.Thread(target=sep_worker, daemon=True).start()
    return api_sep_status()


@app.route("/api/sep/cancel", methods=["POST"])
def api_sep_cancel():
    name = request.args.get("file", "")
    sid, work = sep_song(name)
    with sep_lock:
        waiting = [q for q in sep_queue[1:] if q[0] == sid]
        for q in waiting:
            sep_queue.remove(q)
        running = bool(sep_queue) and sep_queue[0][0] == sid
    if running:
        sep_cancel.add(sid)
    else:
        shutil.rmtree(work, ignore_errors=True)
        sep_jobs.pop(sid, None)
    return api_sep_status()


@app.route("/api/sep/part")
def api_sep_part():
    name, part = request.args.get("file", ""), request.args.get("part", "")
    sid, work = sep_song(name)
    if part not in SEP_PARTS or not os.path.isfile(os.path.join(work, part + ".wav")):
        abort(404)
    os.utime(work)   # in use: not cleaned up
    return send_from_directory(work, part + ".wav", mimetype="audio/wav")


@app.route("/api/sep/discard", methods=["POST"])
def api_sep_discard():
    sid, work = sep_song(request.args.get("file", ""))
    with sep_lock:
        busy = any(q[0] == sid for q in sep_queue)
    if not busy:
        shutil.rmtree(work, ignore_errors=True)
        sep_jobs.pop(sid, None)
    return jsonify({"ok": not busy})


def exports_folder():
    """The Exports folder: found by its ID, so you can rename it. Made if missing."""
    f = folder_by_id(EXPORTS_ID)
    if f:
        return f
    name = free_name("Exports")
    os.makedirs(os.path.join(MUSIC_DIR, name), exist_ok=True)
    path = os.path.join(MUSIC_DIR, name, ID_FILE)
    with open(path, "w", encoding="utf-8") as h:
        h.write(EXPORTS_ID)
    hide_file(path)
    write_links(name, [])
    return name


@app.route("/api/sep/export", methods=["POST"])
def api_sep_export():
    """Body: the mix you chose, as a 16-bit WAV. Saved as one song (MP3 when
    possible) in All Songs and put in the Exports folder."""
    title = safe_name(request.args.get("name", "")) or "Export"
    orig = request.args.get("from", "")   # the song it was made from: the export shares its lyrics
    inc = os.path.join(MUSIC_DIR, INCOMING)
    os.makedirs(inc, exist_ok=True)
    tmp_wav = os.path.join(inc, uuid.uuid4().hex[:8] + "-export.wav")
    with open(tmp_wav, "wb") as h:
        shutil.copyfileobj(request.stream, h, 1 << 20)
    out = tmp_wav
    try:
        import lameenc, wave
        with wave.open(tmp_wav, "rb") as w:
            enc = lameenc.Encoder()
            enc.set_bit_rate(256); enc.set_in_sample_rate(w.getframerate()); enc.set_channels(w.getnchannels()); enc.set_quality(2)
            mp3 = os.path.join(inc, uuid.uuid4().hex[:8] + "-" + title + ".mp3")
            with open(mp3, "wb") as m:
                while True:
                    chunk = w.readframes(1 << 16)
                    if not chunk:
                        break
                    m.write(enc.encode(chunk))
                m.write(enc.flush())
        os.remove(tmp_wav)
        out, ext = mp3, ".mp3"
    except Exception:
        ext = ".wav"                                  # no MP3 encoder: keep it as WAV
    box = os.path.join(inc, uuid.uuid4().hex[:8])       # its own folder, so the file keeps exactly your name
    os.makedirs(box, exist_ok=True)
    final = os.path.join(box, title + ext)
    os.replace(out, final)
    with lock:
        before = set(all_songs())
        got = adopt_file(final)
        folder = exports_folder()
        add_links(folder, [got])
        if orig in all_songs() and orig != got:
            d = load_data()
            sid, work = sep_song(orig)
            d["lyrics_links"][got] = {"file": orig, "ranges": sep_meta(work).get("ranges")}
            write_json(DATA_FILE, d, compact=True)
    shutil.rmtree(box, ignore_errors=True)
    return jsonify({"file": got, "folder": folder, "new": got not in before})


RUNNING_PORT = None


def already_running(port):
    """Another copy of the server (often an older version left running) already
    has this port. On Windows both could start, and the old one would keep answering."""
    import socket, urllib.request
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        if s.connect_ex(("127.0.0.1", port)) != 0:
            return None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/version", timeout=3) as r:
            return json.loads(r.read().decode("utf-8")).get("version") or "an unknown version"
    except Exception:
        return "another program"


if __name__ == "__main__":
    other = already_running(server_settings()["port"])
    if other:
        port = server_settings()["port"]
        print("=" * 64)
        print(f" Shuffle Player {APP_NAME} can't start: port {port} is already in use")
        print(f" by {'Shuffle Player ' + other if other[0].isdigit() else other}.")
        print()
        print(" Close every other Shuffle Player (black) window. If there isn't one,")
        print(" an old copy is running in the background: open Task Manager,")
        print(" end every 'Python' task, then double-click start.bat again.")
        print("=" * 64)
        sys.exit(1)
    migrate_old_backup()
    sep_clean_old()
    with lock:
        tidy()      # converts an older library (songs inside each folder) on first start
        fix_code_names()
    PORT = server_settings()["port"]
    RUNNING_PORT = PORT
    if MutagenFile is None:
        print("Note: song lengths need 'mutagen'. Run start.bat to install it.")
    print("=" * 64)
    print(f" Shuffle Player {APP_NAME} is running. Leave this window open.")
    print()
    print(f"  Add / remove songs on this PC:  http://localhost:{PORT}/manage")
    print("  iPhone app: use your Tailscale https address (see the guide)")
    print(f"  (Home Wi-Fi only, no offline:   http://{local_ip()}:{PORT})")
    print("=" * 64)
    from waitress import serve
    serve(app, host="0.0.0.0", port=PORT, threads=8)
