"""Explicit local database backup/recovery. No credentials, network or model calls.

Recovery archives are *integrity checked*, not cryptographically authenticated.
They are sensitive and contain chat/research history; keep them private.
Restores must only be run after closing every app/server process using this DB.
"""
from __future__ import annotations
import hashlib
from contextlib import closing
from .runtime_guard import DatabaseGuard, DatabaseBusy
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

DB_ENTRY = 'database.sqlite3'
MANIFEST_ENTRY = 'manifest.json'
MAX_DB_BYTES = 50_000_000
REQUIRED_TABLES = {'opportunities'}  # CLI-only databases add chat tables on first chat launch.

class RecoveryError(ValueError):
    pass


def _validate_sqlite(path: Path) -> dict:
    if not path.is_file() or path.stat().st_size > MAX_DB_BYTES:
        raise RecoveryError('Database is absent or too large for the local backup tool.')
    try:
        with path.open('rb') as fp:
            if fp.read(16) != b'SQLite format 3\x00':
                raise RecoveryError('Backup does not contain a SQLite database.')
        with closing(sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro',uri=True,timeout=3)) as db:
            check=db.execute('PRAGMA integrity_check').fetchone()[0]
            if check != 'ok': raise RecoveryError('SQLite integrity check failed.')
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not REQUIRED_TABLES.issubset(tables):
                raise RecoveryError('Database does not contain the required Frontier Forge tables.')
            if ('chat_sessions' in tables) != ('chat_messages' in tables):
                raise RecoveryError('Chat storage tables are incomplete.')
            project_count=db.execute('SELECT COUNT(*) FROM opportunities').fetchone()[0]
            chat_count=db.execute('SELECT COUNT(*) FROM chat_sessions').fetchone()[0] if 'chat_sessions' in tables else 0
            return {'integrity_ok':True,'projects':int(project_count),'conversations':int(chat_count)}
    except (sqlite3.Error, OSError, TypeError) as exc:
        raise RecoveryError('SQLite validation failed.') from None


def create_backup(database: str | Path, destination: str | Path) -> dict:
    source=Path(database)
    archive=Path(destination)
    if source.is_symlink() or archive.is_symlink():
        raise RecoveryError('Backup source or destination cannot be a symbolic link.')
    _validate_sqlite(source)
    if archive.exists():
        raise RecoveryError('Backup destination already exists; choose another file.')
    archive.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        snapshot=Path(folder)/DB_ENTRY
        try:
            # SQLite's backup API creates a consistent snapshot even if readers exist.
            with closing(sqlite3.connect(f'file:{source.resolve().as_posix()}?mode=ro',uri=True,timeout=5)) as original:
                with closing(sqlite3.connect(str(snapshot))) as target:
                    original.backup(target)
        except sqlite3.Error:
            raise RecoveryError('Could not snapshot the database. Check local database access.') from None
        summary=_validate_sqlite(snapshot)
        raw=snapshot.read_bytes()
        manifest={'format':'frontier-forge-data-v1','created_utc':datetime.now(timezone.utc).isoformat(),
                  'database_sha256':hashlib.sha256(raw).hexdigest(), 'database_bytes':len(raw),
                  'excluded':['Gemini API key','local credential settings','generated application outputs'],
                  'summary':summary}
        # 'x' forbids overwriting an existing archive. Do not include any other path.
        try:
            with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
                z.writestr(DB_ENTRY,raw)
                z.writestr(MANIFEST_ENTRY,json.dumps(manifest,sort_keys=True,indent=2))
        except (OSError,zipfile.BadZipFile):
            archive.unlink(missing_ok=True)
            raise RecoveryError('Backup could not be created.') from None
    return {'path':str(archive),'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
            'summary':summary,'contains_api_key':False}


def _read_validated_backup(archive: Path) -> tuple[bytes,dict]:
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size>MAX_DB_BYTES + 100_000:
        raise RecoveryError('Backup file is missing, linked or too large.')
    try:
        with zipfile.ZipFile(archive) as z:
            items=z.infolist()
            if len(items)!=2 or {i.filename for i in items}!={DB_ENTRY,MANIFEST_ENTRY}:
                raise RecoveryError('Backup must contain exactly one database and one manifest.')
            if any(i.is_dir() or i.file_size>MAX_DB_BYTES + 4096 or (i.external_attr >> 16)&0o170000==0o120000
                   for i in items):
                raise RecoveryError('Invalid backup entries.')
            if z.getinfo(MANIFEST_ENTRY).file_size>4096 or z.getinfo(DB_ENTRY).file_size>MAX_DB_BYTES:
                raise RecoveryError('Backup contents too large.')
            manifest=json.loads(z.read(MANIFEST_ENTRY))
            raw=z.read(DB_ENTRY)
    except (zipfile.BadZipFile, OSError, KeyError, ValueError, TypeError) as exc:
        if isinstance(exc,RecoveryError): raise
        raise RecoveryError('Invalid or corrupt backup container.') from None
    if (not isinstance(manifest,dict) or manifest.get('format')!='frontier-forge-data-v1'
        or manifest.get('database_bytes')!=len(raw)
        or manifest.get('database_sha256')!=hashlib.sha256(raw).hexdigest()):
        raise RecoveryError('Backup checksum or manifest does not match the database.')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/DB_ENTRY
        path.write_bytes(raw)
        _validate_sqlite(path)
    return raw,manifest


def verify_backup(archive: str | Path) -> dict:
    try:
        _,manifest=_read_validated_backup(Path(archive))
        return {'valid':True,'summary':manifest['summary'],
                'warning':'Checksum verifies integrity, not provenance or authenticity.'}
    except (RecoveryError, OSError,KeyError,TypeError,ValueError):
        return {'valid':False,'error':'Backup was rejected by integrity validation.'}


def restore_backup(archive: str | Path, database: str | Path, *,confirmed: bool = False) -> dict:
    if confirmed is not True:
        raise RecoveryError('Explicit --confirm-offline is required. Close the app before restoring.')
    dest=Path(database)
    if dest.is_symlink() or dest.parent.is_symlink():
        raise RecoveryError('Restore destination cannot be a symbolic link.')
    # Verify fully before touching the destination.
    raw,manifest=_read_validated_backup(Path(archive))
    dest.parent.mkdir(parents=True,exist_ok=True)
    try:
        lock=DatabaseGuard(dest).acquire()
    except DatabaseBusy:
        raise RecoveryError('The studio is still using this database. Shut down the app before restoring.') from None
    try:
        return _restore_locked(raw,manifest,dest)
    finally:
        lock.release()


def _restore_locked(raw: bytes,manifest:dict,dest:Path)->dict:
    # WAL and SHM files indicate a potentially active database; fail closed.
    if Path(str(dest)+'-wal').exists() or Path(str(dest)+'-shm').exists():
        raise RecoveryError('SQLite WAL files exist. Close the app and checkpoint the database before restoring.')
    old_copy=None
    if dest.exists():
        _validate_sqlite(dest)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        old_copy=dest.with_name(dest.name+'.before-restore-'+stamp)
        shutil.copy2(dest,old_copy)
    temporary=None
    try:
        fd,temporary=tempfile.mkstemp(prefix='.forge-restore-',suffix='.sqlite3',dir=dest.parent)
        os.chmod(temporary,0o600)
        with os.fdopen(fd,'wb') as out:
            out.write(raw)
            out.flush();os.fsync(out.fileno())
        _validate_sqlite(Path(temporary))
        os.replace(temporary,dest)
    except OSError:
        raise RecoveryError('Restore could not replace the local database. Close the app first.') from None
    finally:
        if temporary and os.path.exists(temporary): os.unlink(temporary)
    return {'restored':True,'database':str(dest),'previous_database_saved_as':str(old_copy) if old_copy else None,
            'summary':manifest['summary'], 'credentials_affected':False}
