"""Cross-platform advisory lock for one local app process per database.

On POSIX uses flock; on Windows uses msvcrt.locking. This prevents our
own CLI restore from replacing a DB while our server is running. It is
not an adversarial multi-user or remote authentication mechanism.
"""
from __future__ import annotations
import os
from pathlib import Path

class DatabaseBusy(RuntimeError):
    pass

class DatabaseGuard:
    def __init__(self, database):
        self.path=Path(str(database)+'.running.lock')
        self.fd=None
    def acquire(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        try:
            if self.path.is_symlink(): raise DatabaseBusy('Database lock path is unsafe.')
            flags=os.O_CREAT|os.O_RDWR
            if hasattr(os,'O_NOFOLLOW'): flags |= os.O_NOFOLLOW
            self.fd=os.open(self.path,flags,0o600)
            if os.name=='nt':
                import msvcrt
                os.lseek(self.fd,0,os.SEEK_SET)
                os.write(self.fd,b'0')
                os.lseek(self.fd,0,os.SEEK_SET)
                msvcrt.locking(self.fd,msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except (OSError,DatabaseBusy):
            self.release()
            raise DatabaseBusy('Another local studio process is using this database. Close it before continuing.') from None
        return self
    def release(self):
        if self.fd is None:return
        try:
            if os.name=='nt':
                import msvcrt
                os.lseek(self.fd,0,os.SEEK_SET)
                msvcrt.locking(self.fd,msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(self.fd,fcntl.LOCK_UN)
        except OSError: pass
        finally:
            os.close(self.fd)
            self.fd=None
    def __enter__(self):return self.acquire()
    def __exit__(self,*args):self.release()
