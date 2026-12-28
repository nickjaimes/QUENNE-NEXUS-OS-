"""Private, redacted durable checkpoint journal for single-operator HYPERCORE."""
import fcntl
import os
from pathlib import Path
import sqlite3
import stat
import threading
import time

class JournalError(Exception):
    pass

PENDING=("PROPOSED","APPROVED")
ACTIVE=(*PENDING,"DISPATCH_INTENT")

class BatchJournal:
    def __init__(self,path):
        self.path=Path(path).expanduser();self.lock=threading.RLock()
        self.db=None;self.fd=None
        try:
            self.path.mkdir(mode=0o700,parents=True,exist_ok=True)
            info=self.path.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
                raise JournalError("State directory must be private and owned by this user.")
            self.fd=self._file("hypercore.lock")
            fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fd=self._file("hypercore.sqlite3");os.close(fd)
            self.db=sqlite3.connect(str(self.path/"hypercore.sqlite3"),timeout=2,check_same_thread=False)
            self.db.execute("PRAGMA journal_mode=DELETE")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("""CREATE TABLE IF NOT EXISTS batches(
                    id TEXT PRIMARY KEY,created REAL NOT NULL,updated REAL NOT NULL)""")
                self.db.execute("""CREATE TABLE IF NOT EXISTS children(
                    batch_id TEXT NOT NULL,job_id TEXT NOT NULL,node_id TEXT,
                    state TEXT NOT NULL,updated REAL NOT NULL,PRIMARY KEY(batch_id,job_id))""")
            self.recovered=self._recover()
        except (OSError,sqlite3.Error,JournalError):
            self.close()
            raise JournalError("Private batch journal unavailable (permissions, lock or storage).") from None

    def _file(self,name):
        fd=os.open(self.path/name,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1:
            os.close(fd);raise JournalError("Invalid private state file.")
        return fd

    def _recover(self):
        with self.lock,self.db:
            now=time.time()
            count=self.db.execute("""UPDATE children SET state=CASE WHEN state='DISPATCH_INTENT'
              THEN 'INTERRUPTED_OUTCOME_UNKNOWN' ELSE 'INTERRUPTED_BEFORE_DISPATCH' END,updated=?
              WHERE state IN ('PROPOSED','APPROVED','DISPATCH_INTENT')""",(now,)).rowcount
            self._prune()
        return count

    def _prune(self):
        # Retain at most 64 recent terminal batches; never evict active children.
        self.db.execute("""DELETE FROM children WHERE batch_id NOT IN
          (SELECT id FROM batches ORDER BY updated DESC LIMIT 64)
          AND batch_id NOT IN (SELECT batch_id FROM children WHERE state IN ('PROPOSED','APPROVED','DISPATCH_INTENT'))""")
        self.db.execute("DELETE FROM batches WHERE id NOT IN (SELECT batch_id FROM children)")

    def _write(self,fn):
        with self.lock:
            if self.db is None:raise JournalError("Journal closed.")
            try:
                with self.db:fn()
            except sqlite3.Error:raise JournalError("Batch journal write failed.") from None

    def create(self,plan):
        def apply():
            if self.db.execute("SELECT 1 FROM children WHERE state IN ('PROPOSED','APPROVED','DISPATCH_INTENT') LIMIT 1").fetchone():
                raise JournalError("Another batch has active checkpoints.")
            stamp=time.time();batch=plan["batch_id"]
            self.db.execute("INSERT INTO batches VALUES(?,?,?)",(batch,stamp,stamp))
            for p in plan["placements"]:
                self.db.execute("INSERT INTO children VALUES(?,?,?,?,?)",(batch,p["job"],p["node"],"PROPOSED",stamp))
            for p in plan["deferred"]:
                self.db.execute("INSERT INTO children VALUES(?,?,?,?,?)",(batch,p["job"],None,"DEFERRED",stamp))
            self._prune()
        self._write(apply)

    def approve(self,batch):
        def apply():
            stamp=time.time()
            self.db.execute("UPDATE children SET state='APPROVED',updated=? WHERE batch_id=? AND state='PROPOSED'",(stamp,batch))
            self.db.execute("UPDATE batches SET updated=? WHERE id=?",(stamp,batch))
        self._write(apply)

    def transition(self,batch,job,expected,state):
        def apply():
            stamp=time.time()
            n=self.db.execute("UPDATE children SET state=?,updated=? WHERE batch_id=? AND job_id=? AND state=?",
                              (state,stamp,batch,job,expected)).rowcount
            if n!=1:raise JournalError("Checkpoint state mismatch; refusing transition.")
            self.db.execute("UPDATE batches SET updated=? WHERE id=?",(stamp,batch))
        self._write(apply)

    def supersede(self,batch):
        def apply():
            stamp=time.time()
            self.db.execute("UPDATE children SET state='SUPERSEDED_BEFORE_DISPATCH',updated=? WHERE batch_id=? AND state='PROPOSED'",(stamp,batch))
            self.db.execute("UPDATE batches SET updated=? WHERE id=?",(stamp,batch))
        self._write(apply)

    def status(self):
        with self.lock:
            if self.db is None:raise JournalError("Journal closed.")
            try:
                rows=self.db.execute("""SELECT batch_id,job_id,node_id,state,updated FROM children
                        ORDER BY updated DESC,batch_id,job_id LIMIT 1024""").fetchall()
            except sqlite3.Error:raise JournalError("Batch journal read failed.") from None
            return {"recovered_on_open":self.recovered,
                    "checkpoints":[dict(zip(("batch_id","job_id","node_id","state","updated"),r)) for r in rows],
                    "automatic_replay":False}

    def close(self):
        with self.lock:
            if self.db is not None:self.db.close();self.db=None
            if self.fd is not None:os.close(self.fd);self.fd=None
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()
