"""Local, opt-in source memory. No uploads, media bytes or model state in SQLite."""
import hashlib
import os
from pathlib import Path
import re
import sqlite3
from contextlib import contextmanager
from urllib.parse import urlsplit, urlunsplit

from video_notes import passages


def location():
    custom = os.environ.get("REVIEW_DESK_DB")
    if custom:
        return Path(custom).expanduser()
    base = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
                or Path.home() / ".local" / "share")
    return base / "ReviewDesk" / "library.sqlite3"


@contextmanager
def library():
    path = location()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS sources(
                id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL,
                saved TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE VIRTUAL TABLE IF NOT EXISTS snippets USING fts5(
                source_id UNINDEXED, position UNINDEXED, label, body);
        """)
        with db:
            yield db
    finally:
        db.close()


def clean_title(title):
    if title.startswith("https://"):
        url = urlsplit(title)
        return urlunsplit(("https", url.hostname, url.path, "", ""))
    return title


def save(title, kind, content, rows):
    title = clean_title(title)
    material = content.encode() if isinstance(content, str) else content
    digest = hashlib.sha256(material).hexdigest()
    sid = hashlib.sha256(f"{kind}\0{title}\0{digest}".encode()).hexdigest()
    pieces = []
    for row in rows:
        label = row["label"]
        for part in passages(row["text"]):
            pieces.append((label, part["text"]))
    if not pieces:
        raise ValueError("No readable passages to save.")
    with library() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT OR IGNORE INTO sources(id,title,kind) VALUES(?,?,?)", (sid, title, kind))
        previous = db.execute("SELECT label,body FROM snippets WHERE source_id=? ORDER BY position",
                              (sid,)).fetchall()
        # Preserve earlier video windows when the same video is reopened.
        if kind == "Video":
            labels = {label for label, _ in pieces}
            pieces.extend(tuple(r) for r in previous if r["label"] not in labels)
            pieces.sort(key=lambda x: float(re.search(r"[\d.]+", x[0]).group()))
        if pieces == [tuple(r) for r in previous]:
            return sid, "Already saved"
        db.execute("DELETE FROM snippets WHERE source_id=?", (sid,))
        db.executemany("INSERT INTO snippets VALUES(?,?,?,?)",
                       ((sid, i, label, body) for i, (label, body) in enumerate(pieces)))
        db.execute("UPDATE sources SET saved=CURRENT_TIMESTAMP WHERE id=?", (sid,))
    return sid, "Updated" if previous else "Saved"


def remove(sid):
    with library() as db:
        db.execute("DELETE FROM snippets WHERE source_id=?", (sid,))
        db.execute("DELETE FROM sources WHERE id=?", (sid,))


def catalog():
    with library() as db:
        return [dict(r) for r in db.execute("""
            SELECT s.*, COUNT(*) AS total FROM sources s JOIN snippets p ON p.source_id=s.id
            GROUP BY s.id ORDER BY s.saved DESC, s.id
        """)]


def search(question="", ids=(), limit=30, offset=0):
    words = re.findall(r"\w+", question.casefold())
    terms = [w for w in words if w not in "the where did and is what was a in to of who how does".split()]
    terms = list(dict.fromkeys(terms or words))[:24]
    if question.strip() and not terms:
        return []
    sql = """SELECT s.id,s.title,s.kind,p.position,p.label,p.body AS text
             FROM snippets p JOIN sources s ON s.id=p.source_id WHERE 1=1"""
    params = []
    if ids:
        sql += " AND s.id IN (" + ",".join("?" for _ in ids) + ")"
        params.extend(ids)
    if terms:
        sql += " AND snippets MATCH ? ORDER BY rank,s.id,p.position"
        params.append(" OR ".join(f'"{word}"' for word in terms))
    else:
        sql += " ORDER BY s.saved DESC,s.id,p.position"
    with library() as db:
        return [dict(r) for r in db.execute(sql + " LIMIT ? OFFSET ?", [*params, limit, offset])]


def retrieve(question, ids):
    if not question.strip():
        return []
    hits = search(question, ids, 100)
    # Show the highest ranked passage per matching source before adding more.
    first, rest, seen = [], [], set()
    for hit in hits:
        (rest if hit["id"] in seen else first).append(hit)
        seen.add(hit["id"])
    return (first + rest)[:6]
