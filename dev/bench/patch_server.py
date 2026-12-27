import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
import re,sys
p=APP+'/server.py'
s=open(p,encoding='utf-8').read()
def rep(a,b,n=1):
    global s
    c=s.count(a)
    assert c==n,(c,a[:90])
    s=s.replace(a,b)

rep("import hashlib\nimport json\n","import gzip\nimport hashlib\nimport json\n")
rep("import threading\nimport time\nimport uuid\n","import threading\nimport time\nimport uuid\nfrom collections import OrderedDict\n")

# ---- small JSON files
rep('''def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)   # atomic: never leaves a half-written file


def server_settings():
    s = dict(DEFAULT_SERVER_SETTINGS)
    s.update(read_json(SETTINGS_FILE, {}))
    return s
''','''def write_json(path, data, compact=False):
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
''')
rep('''            b = read_json(os.path.join(BACKUP_DIR, n), {})
            if b.get("state"):''','''            b = read_json_cached(os.path.join(BACKUP_DIR, n), {})
            if b.get("state"):''')

# ---- songs
rep('''    link = data.get("lyrics_links", {}).get(song_file)
    if link and link.get("file") in all_songs():
        return link["file"]
    return song_file
''','''    link = data.get("lyrics_links", {}).get(song_file)
    if link and has_song(link.get("file")):
        return link["file"]
    return song_file
''')
rep('''def is_song(path):
    return os.path.isfile(path) and os.path.splitext(path)[1].lower() in server_settings()["extensions"]
''','''def is_song(path, exts=None):
    return os.path.splitext(path)[1].lower() in (exts or song_exts()) and os.path.isfile(path)
''')
rep('''    for other in os.listdir(adir):
        p = os.path.join(adir, other)
        if os.path.isfile(p) and os.path.getsize(p) == size and is_song(p) and same_bytes(src, p):
            os.remove(src)
''','''    for other, st_ in scan_songs().items():      # one pass over the folder; only files of the same size are compared
        p = os.path.join(adir, other)
        if st_.st_size == size and same_bytes(src, p):
            os.remove(src)
''')
rep('''def read_links(folder):
    return list(read_json(os.path.join(MUSIC_DIR, folder, LINKS_FILE), []))
''','''def read_links(folder):
    return list(read_json_cached(os.path.join(MUSIC_DIR, folder, LINKS_FILE), []))
''')
rep('''    all_dir()
    s = server_settings()
    for folder in raw_folders():
        if folder == ALL_NAME:
            continue
        path = os.path.join(MUSIC_DIR, folder)
        files = sorted((n for n in os.listdir(path) if is_song(os.path.join(path, n))), key=str.lower)
        if files:
            add_links(folder, [adopt_file(os.path.join(path, n)) for n in files])
    loose = [n for n in os.listdir(MUSIC_DIR) if is_song(os.path.join(MUSIC_DIR, n))]
''','''    all_dir()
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
''')
rep('''    path = os.path.join(MUSIC_DIR, folder, ID_FILE)
    try:
        with open(path, "r", encoding="utf-8") as f:
            fid = f.read().strip()
        if fid:
            return fid
    except OSError:
        pass
    fid = uuid.uuid4().hex[:12]
''','''    path = os.path.join(MUSIC_DIR, folder, ID_FILE)
    fid = read_id(path)
    if fid:
        return fid
    fid = uuid.uuid4().hex[:12]
''')
rep('''def folder_id(folder):
    """A permanent''','''ID_CACHE = {}   # ID file -> (its signature, the ID in it)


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
    """A permanent''')
a=s.index("def all_songs():\n"); b=s.index("def song_id(name, size):")
s=s[:a]+'''def scan_songs():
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


'''+s[b:]

# ---- song_info .. build_library
a=s.index("def song_info(data, name):\n"); b=s.index("def added_time(path):")
s=s[:a]+'''def song_seconds(path):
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


'''+s[b:]
rep('''def added_time(path):
    st_ = os.stat(path)
    if''','''def added_time(st_):
    if''')
a=s.index("def build_library():\n"); b=s.index("def phone_chances(")
s=s[:a]+'''# The finished library, kept until something on disk changes. Every request still looks at the disk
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
    times = [s[2] for s in sig[1]] + [t * 1_000_000 for _, t in sig[2]] \
        + [x[1][0] for f in sig[0] for x in f[1] if x[1]] + [x[0] for x in sig[3:] if x]
    return all(settled(t) for t in times)


'''+s[b:]

# phone_chances
rep('''    ids = [s["id"] for s in songs if s["id"] in weights]
    if not ids:
        return {}
''','''    ids = [s["id"] for s in songs if s["id"] in weights]
    if not ids:
        return {}
    known = set(ids)
''')
rep('''        deck = [i for i in f.get("deck") or [] if i in ids] or [i for i in ids if i != f.get("current")] or ids
        return {i: round(100.0 / len(deck), 3) if i in deck else 0 for i in ids}
''','''        deck = [i for i in f.get("deck") or [] if i in known] or [i for i in ids if i != f.get("current")] or ids
        each, deck = round(100.0 / len(deck), 3), set(deck)
        return {i: each if i in deck else 0 for i in ids}
''')
rep('''(f.get("pins") or {}).items() if i in ids and p and p > 0}''','''(f.get("pins") or {}).items() if i in known and p and p > 0}''')

# pages
rep('''def player_page():
    """The app. In Safari mode the "open me as my own app" tags are left out."""
    with open(os.path.join(WEB_DIR, "player.html"), "r", encoding="utf-8") as h:
        html = h.read()
    if server_settings().get("iphone_mode") == "safari":
        html = html.replace('<meta name="apple-mobile-web-app-capable" content="yes">', "")
        html = html.replace('<meta name="mobile-web-app-capable" content="yes">', "")
    return Response(html, mimetype="text/html")
''','''def player_page():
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
''')
rep('''@app.route("/")
def player_page''','''class Packed:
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
def player_page''')
rep('''    if filename not in all_songs():
        abort(404)
    return send_from_directory(all_dir(), filename, conditional=True)''','''    if not has_song(filename):
        abort(404)
    return send_from_directory(all_dir(), filename, conditional=True)''')

a=s.index('''@app.route("/api/library")\n'''); b=s.index('''@app.route("/api/backup"''')
s=s[:a]+'''def small_json(x):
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


'''+s[b:]
rep('''                write_json(os.path.join(BACKUP_DIR, dev + ".json"), data)
        return''','''                write_json(os.path.join(BACKUP_DIR, dev + ".json"), data, compact=True)
        return''')

# api_folder must not touch the shared library
rep('''    f = next(x for x in folders if x["name"] == folder)
    backups''','''    f = dict(next(x for x in folders if x["name"] == folder))
    f["songs"] = [dict(s) for s in f["songs"]]     # the library is shared: change a copy
    backups''')
rep('''def folder_by_id(fid):
    for f in raw_folders():
        try:
            with open(os.path.join(MUSIC_DIR, f, ID_FILE), "r", encoding="utf-8") as h:
                if h.read().strip() == fid:
                    return f
        except OSError:
            pass
    return None
''','''def folder_by_id(fid):
    for f in raw_folders():
        if fid and read_id(os.path.join(MUSIC_DIR, f, ID_FILE)) == fid:
            return f
    return None
''')
rep('''    if name not in all_songs():
        abort(404)
    name = lyrics_owner(load_data(), name)
    p = lyrics_path(name)
    if not os.path.isfile(p):
        return jsonify({"text": "", "t": lyrics_time(load_data(), name)})
''','''    if not has_song(name):
        abort(404)
    d = load_data(shared=True)
    name = lyrics_owner(d, name)
    p = lyrics_path(name)
    if not os.path.isfile(p):
        return jsonify({"text": "", "t": lyrics_time(d, name)})
''')
rep('''    if name not in all_songs():
        abort(404)
    name = lyrics_owner(load_data(), name)
    if not''','''    if not has_song(name):
        abort(404)
    name = lyrics_owner(load_data(shared=True), name)
    if not''')
rep('''    if name not in all_songs():
        return jsonify({"error": "No such song."}), 404''','''    if not has_song(name):
        return jsonify({"error": "No such song."}), 404''',2)
rep('''    if name not in all_songs():
        abort(404, "No such song")
    sid = song_id(name, os.path.getsize(path))''','''    if not has_song(name):
        abort(404, "No such song")
    sid = song_id(name, os.path.getsize(path))''')
rep('''def load_data():
    data = read_json(DATA_FILE, {})
''','''def load_data(shared=False):
    """shared: only to look something up (the answer is reused, so it must not be changed)."""
    data = dict(read_json_cached(DATA_FILE, {})) if shared else read_json(DATA_FILE, {})
''')
s=s.replace("write_json(DATA_FILE, data)","write_json(DATA_FILE, data, compact=True)").replace("write_json(DATA_FILE, d)","write_json(DATA_FILE, d, compact=True)")
# upload / delete / export
rep('''            before = set(all_songs())
            got = adopt_file(tmp, name)''','''            before = scan_songs()
            got = adopt_file(tmp, name)''')
rep('''            for other in list_folders():
                if other != ALL_NAME:
                    list_songs(other)   # drops the deleted songs from its list''','''            left = {n.lower(): n for n in all_songs()}
            for other in list_folders():
                if other != ALL_NAME:
                    linked_songs(other, left)   # drops the deleted songs from its list''')
rep('''def ids_to_files():
    out = {}
    for n in all_songs():
        try:
            out[song_id(n, os.path.getsize(os.path.join(all_dir(), n)))] = n
        except OSError:
            pass
    return out
''','''def ids_to_files():
    return {song_id(n, st_.st_size): n for n, st_ in scan_songs().items()}
''')
rep('''        names = {n: v["name"] for n, v in d["song_names"].items() if want["names"] and v.get("name") and n in songs_set(songs)}
''','''        listed = songs_set(songs)
        names = {n: v["name"] for n, v in d["song_names"].items() if want["names"] and v.get("name") and n in listed}
''')
rep('''    songs = sorted(allf["songs"], key=lambda s: s["bytes"])
    for i, a in enumerate(songs):
        if a["file"] in used:
            continue
        group = [a]
        for b in songs[i + 1:]:
''','''    songs = sorted((dict(s) for s in allf["songs"]), key=lambda s: s["bytes"])   # copies: the library is shared
    for i, a in enumerate(songs):
        if a["file"] in used:
            continue
        group = [a]
        for j in range(i + 1, len(songs)):
            b = songs[j]
''')
rep('''/api/library", timeout=3) as r:''','''/api/version", timeout=3) as r:''')
rep('APP_VERSION = "2026.12.24.2"','APP_VERSION = "2026.12.27.3"')
rep('APP_NAME = "1.26.1.4 BETA"','APP_NAME = "1.26.1.10 BETA"')
open(p,'w',encoding='utf-8').write(s)
