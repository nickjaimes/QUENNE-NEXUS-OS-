"""Local redacted checkpoint/audit storage and bounded trusted CPU subprocess."""
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import threading
import time

ACTIVE = ("PROPOSED","QUEUED","RUNNING","CANCEL_REQUESTED")
EVENT_LIMIT = 2048
CHECKPOINT_LIMIT = 256

class StorageError(Exception):
    pass

class Journal:
    """One owner, SQLite transaction per state transition; no prompts or outputs."""
    def __init__(self, path):
        self.path = Path(path).expanduser()
        self.lock = threading.RLock()
        self.connection = None
        self.fd = None
        try:
            self.path.mkdir(mode=0o700,parents=True,exist_ok=True)
            info = self.path.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise StorageError("State directory must be owned by the current user and private (0700).")
            self.fd = self._private_file("instance.lock")
            fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            dbfd = self._private_file("journal.sqlite3")
            os.close(dbfd)
            self.connection=sqlite3.connect(str(self.path/"journal.sqlite3"),timeout=2,check_same_thread=False)
            self.connection.execute("PRAGMA journal_mode=DELETE")
            self.connection.execute("PRAGMA synchronous=FULL")
            with self.connection:
                self.connection.execute("""CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, time REAL NOT NULL, event TEXT NOT NULL,
                    job_id TEXT, operation TEXT)""")
                self.connection.execute("""CREATE TABLE IF NOT EXISTS checkpoints (
                    job_id TEXT PRIMARY KEY, operation TEXT NOT NULL, state TEXT NOT NULL,
                    created_at REAL NOT NULL, updated REAL NOT NULL, event_seq INTEGER NOT NULL)""")
            self.recovered=self._recover()
        except (OSError,sqlite3.Error,StorageError):
            self.close()
            raise StorageError("Cannot open private state directory (permissions, lock or database error).") from None

    def _private_file(self,name):
        fd=os.open(self.path/name,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077 or info.st_nlink!=1:
            os.close(fd)
            raise StorageError("State files must be private regular files.")
        return fd

    def _recover(self):
        with self.lock,self.connection:
            rows=self.connection.execute("SELECT job_id,operation FROM checkpoints WHERE state IN (?,?,?,?)",ACTIVE).fetchall()
            for job_id,operation in rows:
                stamp=time.time()
                cursor=self.connection.execute("INSERT INTO events(time,event,job_id,operation) VALUES(?,?,?,?)",
                                               (stamp,"interrupted_on_restart",job_id,operation))
                self.connection.execute("UPDATE checkpoints SET state='INTERRUPTED',updated=?,event_seq=? WHERE job_id=?",
                                        (stamp,cursor.lastrowid,job_id))
            self._prune()
        return len(rows)

    def _prune(self):
        self.connection.execute("DELETE FROM events WHERE seq NOT IN (SELECT seq FROM events ORDER BY seq DESC LIMIT ?)",(EVENT_LIMIT,))
        # Live checkpoints are never evicted. Engine admits at most 64 live records.
        self.connection.execute("""DELETE FROM checkpoints WHERE state NOT IN (?,?,?,?) AND job_id NOT IN
             (SELECT job_id FROM checkpoints ORDER BY event_seq DESC LIMIT ?)""",(*ACTIVE,CHECKPOINT_LIMIT))

    def append(self,event,job=None):
        with self.lock:
            if self.connection is None: raise StorageError("Journal closed.")
            with self.connection:
                cursor=self.connection.execute("INSERT INTO events(time,event,job_id,operation) VALUES(?,?,?,?)",
                  (event["time"],event["event"],event["job_id"],event["operation"]))
                if job is not None:
                    self.connection.execute("""INSERT INTO checkpoints(job_id,operation,state,created_at,updated,event_seq)
                        VALUES(?,?,?,?,?,?) ON CONFLICT(job_id) DO UPDATE SET state=excluded.state,
                        updated=excluded.updated,event_seq=excluded.event_seq""",
                        (job["id"],job["operation"],job["state"],job["created_at"],event["time"],cursor.lastrowid))
                self._prune()

    def events(self):
        with self.lock:
            rows=self.connection.execute("SELECT seq,time,event,job_id,operation FROM events ORDER BY seq DESC LIMIT 128").fetchall()
            return [dict(zip(("seq","time","event","job_id","operation"),r)) for r in rows]

    def checkpoints(self):
        with self.lock:
            rows=self.connection.execute("SELECT job_id,operation,state,created_at,updated FROM checkpoints ORDER BY event_seq DESC LIMIT 64").fetchall()
            return [dict(zip(("job_id","operation","state","created_at","updated"),r)) for r in rows]

    def close(self):
        with self.lock:
            if self.connection is not None:
                self.connection.close();self.connection=None
            if self.fd is not None:
                os.close(self.fd);self.fd=None

class WorkerError(Exception):
    pass

def cpu_trial(milliseconds,cancel):
    """Run only our fixed arithmetic script with child-enforced resource limits."""
    if not sys.platform.startswith("linux"):
        raise WorkerError("Resource-limited CPU worker requires Linux.")
    if type(milliseconds) is not int or not 100<=milliseconds<=1000:
        raise WorkerError("Invalid trial duration.")
    script=Path(__file__).resolve().with_name("cpu_worker.py")
    if cancel.is_set(): raise WorkerError("Cancelled.")
    deadline=time.monotonic()+5
    with subprocess.Popen([sys.executable,"-I","-S",str(script),str(milliseconds)],
           stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
           cwd=str(script.parent),env={"LANG":"C"},close_fds=True) as proc:
        try:
            while True:
                if cancel.is_set() or time.monotonic()>=deadline:
                    raise WorkerError("CPU worker cancelled or timed out.")
                try:
                    out,_=proc.communicate(timeout=.05)
                    break
                except subprocess.TimeoutExpired:
                    continue
            if proc.returncode!=0 or len(out)>4096:
                raise WorkerError("CPU worker failed.")
            result=json.loads(out)
            if not isinstance(result,dict) or type(result.get("iterations")) is not int or result["iterations"]<=0:
                raise WorkerError("CPU worker returned invalid data.")
            return result
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
