"""Bounded local append-log poller. SQLite checkpoint and records commit together."""
import hashlib
import json
import os
import sqlite3
import stat
import time
from pathlib import Path
from .adapters import adapt, SOURCES
from .core import site_id

MAX_LINE = 65536
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sources(
 id TEXT PRIMARY KEY, config_hash TEXT NOT NULL, kind TEXT NOT NULL, site TEXT NOT NULL,
 dev TEXT, inode TEXT, offset INTEGER NOT NULL DEFAULT 0, discard INTEGER NOT NULL DEFAULT 0,
 accepted INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0,
 skipped INTEGER NOT NULL DEFAULT 0, rotations INTEGER NOT NULL DEFAULT 0,
 errors INTEGER NOT NULL DEFAULT 0, last_poll REAL, lag_bytes INTEGER,
 state TEXT NOT NULL DEFAULT 'waiting');
CREATE TABLE IF NOT EXISTS events(
 seq INTEGER PRIMARY KEY AUTOINCREMENT, source_id TEXT NOT NULL REFERENCES sources(id),
 observed REAL NOT NULL, received REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_source_time ON events(source_id,observed);
CREATE TABLE IF NOT EXISTS counters(name TEXT PRIMARY KEY, value INTEGER NOT NULL);
INSERT OR IGNORE INTO counters VALUES('retention_removed',0);
"""

def connect(path):
    # Store only in a local operator-controlled directory. Never use an untrusted database.
    p = Path(path)
    if p.is_symlink(): raise ValueError("database symlink refused")
    p.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(str(p),timeout=10)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA_SQL)
    return conn

def validate_config(config):
    if not isinstance(config,dict) or not isinstance(config.get("sources"),list) or not 1<=len(config["sources"])<=32:
        raise ValueError("config needs 1..32 sources")
    allowed={"sources","max_events","batch_chunks","interval_seconds"}
    if set(config)-allowed: raise ValueError("unknown config keys")
    max_events=config.get("max_events",100000)
    batch=config.get("batch_chunks",200)
    interval=config.get("interval_seconds",2)
    if type(max_events) is not int or not 100<=max_events<=1000000: raise ValueError("max_events range 100..1000000")
    if type(batch) is not int or not 1<=batch<=2000: raise ValueError("batch_chunks range 1..2000")
    if type(interval) not in (int,float) or not 0.1<=interval<=300: raise ValueError("interval range 0.1..300")
    ids=set();paths=set()
    for s in config["sources"]:
        if not isinstance(s,dict) or set(s)!={"id","site","kind","path"}: raise ValueError("invalid source fields")
        site_id(s["id"]);site_id(s["site"])
        if s["id"] in ids or s["kind"] not in SOURCES: raise ValueError("duplicate or unsupported source")
        if not isinstance(s["path"],str) or not s["path"] or "\x00" in s["path"]: raise ValueError("invalid path")
        normalized=os.path.abspath(s["path"])
        if normalized in paths: raise ValueError("duplicate source path")
        ids.add(s["id"]);paths.add(normalized)
    return max_events,batch,interval

def register(conn,s):
    fingerprint=hashlib.sha256(json.dumps([os.path.abspath(s["path"]),s["kind"],s["site"]],separators=(",",":")).encode()).hexdigest()
    with conn:
        conn.execute("INSERT OR IGNORE INTO sources(id,config_hash,kind,site) VALUES(?,?,?,?)",(s["id"],fingerprint,s["kind"],s["site"]))
        row=conn.execute("SELECT config_hash FROM sources WHERE id=?",(s["id"],)).fetchone()
        if row["config_hash"] != fingerprint:
            raise ValueError("source id already bound to another configuration")

def _secure_reader(path):
    # NOFOLLOW for final component and NONBLOCK prevents opening a named pipe from hanging.
    flags=os.O_RDONLY | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_NONBLOCK",0)
    fd=os.open(path,flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise ValueError("source must be a regular file")
        return os.fdopen(fd,"rb")
    except BaseException:
        os.close(fd);raise

def poll_source(conn,s,batch_chunks,max_events):
    register(conn,s)
    now=time.time()
    try:
        reader=_secure_reader(s["path"])
    except (OSError,ValueError):
        with conn:
            conn.execute("UPDATE sources SET errors=errors+1,state='unavailable',last_poll=?,lag_bytes=NULL WHERE id=?",(now,s["id"]))
        return
    with reader:
        # Single transaction protects cursor from duplicate local writes after restart.
        conn.execute("BEGIN IMMEDIATE")
        try:
            row=conn.execute("SELECT * FROM sources WHERE id=?",(s["id"],)).fetchone()
            st=os.fstat(reader.fileno()); dev,inode=str(st.st_dev),str(st.st_ino)
            offset,discard=row["offset"],row["discard"]
            rotated=int(row["dev"] is not None and (row["dev"]!=dev or row["inode"]!=inode or st.st_size<offset))
            if rotated: offset,discard=0,0
            reader.seek(offset);accepted=rejected=skipped=0
            for _ in range(batch_chunks):
                start=reader.tell()
                raw=reader.readline(MAX_LINE+1)
                if not raw: break
                complete=raw.endswith(b"\n")
                if discard:
                    if complete: discard=0
                    offset=reader.tell();continue
                if len(raw)>MAX_LINE:
                    rejected+=1;discard=int(not complete)
                    offset=reader.tell();continue
                if not complete:
                    # Incomplete final record is retried when the writer appends a newline.
                    reader.seek(start);break
                offset=reader.tell()
                if not raw.strip(): skipped+=1;continue
                try:
                    record=json.loads(raw)
                    item=adapt(record,s["kind"],s["site"])
                    if item is None: skipped+=1;continue
                    payload=json.dumps(item,ensure_ascii=True,allow_nan=False,separators=(",",":"))
                except (ValueError,TypeError,OverflowError,RecursionError):
                    rejected+=1;continue
                conn.execute("INSERT INTO events(source_id,observed,received,kind,payload) VALUES(?,?,?,?,?)",
                             (s["id"],item["ts"],now,item["kind"],payload))
                accepted+=1
            lag=max(0,os.fstat(reader.fileno()).st_size-offset)
            conn.execute("""UPDATE sources SET dev=?,inode=?,offset=?,discard=?,accepted=accepted+?,rejected=rejected+?,
                         skipped=skipped+?,rotations=rotations+?,last_poll=?,lag_bytes=?,state='readable' WHERE id=?""",
                         (dev,inode,offset,discard,accepted,rejected,skipped,rotated,now,lag,s["id"]))
            cur=conn.execute("""DELETE FROM events WHERE seq IN (
                  SELECT seq FROM events ORDER BY seq DESC LIMIT -1 OFFSET ?)""",(max_events,))
            conn.execute("UPDATE counters SET value=value+? WHERE name='retention_removed'",(cur.rowcount,))
            conn.commit()
        except BaseException:
            conn.rollback();raise

def poll(conn,config):
    max_events,batch,_=validate_config(config)
    for s in config["sources"]: poll_source(conn,s,batch,max_events)

def report(conn):
    sources=[dict(r) for r in conn.execute("""SELECT id,kind,site,state,accepted,rejected,skipped,rotations,errors,last_poll,
                                              lag_bytes FROM sources ORDER BY id""")]
    # State describes the most recent read, not sensor availability.
    recent=[{"source_id":r["source_id"],"received":r["received"],"data":json.loads(r["payload"])}
            for r in conn.execute("SELECT source_id,received,payload FROM events ORDER BY seq DESC LIMIT 100")]
    by_source=[dict(r) for r in conn.execute("SELECT source_id,kind,count(*) AS records FROM events GROUP BY source_id,kind ORDER BY source_id,kind")]
    return {"generated_unix":time.time(),"sources":sources,"retained":conn.execute("SELECT count(*) FROM events").fetchone()[0],
            "retention_removed":conn.execute("SELECT value FROM counters WHERE name='retention_removed'").fetchone()[0],
            "retained_by_source":by_source,"recent":recent,
            "health_boundary":"file readability/cursor lag only; upstream drops and true sensor coverage unknown"}
