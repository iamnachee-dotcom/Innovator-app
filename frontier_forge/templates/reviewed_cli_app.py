"""Frontier Forge reviewed Python CLI application. Local-only, standard library.

This exact source is distributed as a vetted template and is checked byte-for-byte
before local tests. app_spec.json is data, never evaluated as Python code.
"""
from __future__ import annotations
import argparse
import json
import math
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_spec(path: Path | None = None) -> dict:
    obj = json.loads((path or ROOT / 'app_spec.json').read_text(encoding='utf-8'))
    fields = obj.get('fields')
    if not isinstance(fields, list) or not 2 <= len(fields) <= 8:
        raise ValueError('Invalid number of fields')
    seen = set()
    import re
    for field in fields:
        k = field.get('key')
        if not isinstance(k, str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,29}', k) or k in seen:
            raise ValueError('Invalid or duplicate key')
        seen.add(k)
        if field.get('type') not in ('text','textarea','number','date'):
            raise ValueError('Invalid type')
        if not isinstance(field.get('label'), str) or not 1 <= len(field['label']) <= 100:
            raise ValueError('Invalid label')
        if type(field.get('required')) is not bool:
            raise ValueError('Invalid required flag')
    return obj


def validate_record(spec: dict, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError('Record must be an object')
    fields = {f['key']: f for f in spec['fields']}
    unknown = set(payload) - set(fields)
    if unknown:
        raise ValueError('Unknown fields: ' + ', '.join(sorted(unknown)))
    normalized = {}
    for key, field in fields.items():
        val = payload.get(key)
        if val is None or val == '':
            if field['required']:
                raise ValueError(f'Required field: {key}')
            normalized[key] = None
        elif field['type'] in ('text','textarea'):
            if not isinstance(val, str) or len(val) > 3000:
                raise ValueError(f'Invalid text: {key}')
            normalized[key] = val
        elif field['type'] == 'date':
            if not isinstance(val, str) or len(val) != 10:
                raise ValueError(f'Invalid date: {key}')
            try: date.fromisoformat(val)
            except ValueError as exc: raise ValueError(f'Invalid date: {key}') from exc
            normalized[key] = val
        elif field['type'] == 'number':
            if type(val) not in (int, float) or not math.isfinite(val):
                raise ValueError(f'Invalid number: {key}')
            normalized[key] = val
    return normalized


class RecordStore:
    def __init__(self, path: str | Path, spec: dict):
        self.spec = spec
        self.db = sqlite3.connect(str(path))
        self.db.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL)')
        self.db.commit()

    def close(self):
        self.db.close()

    def add(self, payload: dict) -> int:
        data = validate_record(self.spec, payload)
        with self.db:
            cursor = self.db.execute('INSERT INTO records(payload) VALUES (?)', (json.dumps(data, ensure_ascii=False),))
            return cursor.lastrowid

    def list(self, query: str = '') -> list[dict]:
        if len(query) > 200: raise ValueError('Search too long')
        records = [{'id': row[0], **json.loads(row[1])} for row in self.db.execute('SELECT id,payload FROM records ORDER BY id')]
        if not query: return records
        q = query.casefold()
        return [rec for rec in records if any(q in str(v).casefold() for k, v in rec.items() if k != 'id' and v is not None)]

    def update(self, record_id: int, patch: dict) -> bool:
        if not isinstance(patch, dict): raise ValueError('Patch must be an object')
        row = self.db.execute('SELECT payload FROM records WHERE id=?', (record_id,)).fetchone()
        if row is None: return False
        current = json.loads(row[0]); current.update(patch)
        data = validate_record(self.spec, current)
        with self.db:
            self.db.execute('UPDATE records SET payload=? WHERE id=?', (json.dumps(data, ensure_ascii=False), record_id))
        return True

    def delete(self, record_id: int) -> bool:
        with self.db:
            return self.db.execute('DELETE FROM records WHERE id=?', (record_id,)).rowcount == 1

    def export(self, filename: Path) -> int:
        records = [dict(rec) for rec in self.list()]
        filename.write_text(json.dumps({'format':'frontier-forge-records-v1','records':records}, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        return len(records)

    def import_records(self, filename: Path) -> int:
        if filename.stat().st_size > 2_000_000: raise ValueError('Import too large')
        obj = json.loads(filename.read_text(encoding='utf-8'))
        if obj.get('format') != 'frontier-forge-records-v1' or not isinstance(obj.get('records'), list) or len(obj['records']) > 10000:
            raise ValueError('Unsupported import')
        checked = []
        for record in obj['records']:
            if not isinstance(record, dict): raise ValueError('Invalid record')
            checked.append(validate_record(self.spec, {k:v for k,v in record.items() if k != 'id'}))
        with self.db:
            self.db.executemany('INSERT INTO records(payload) VALUES (?)', [(json.dumps(rec, ensure_ascii=False),) for rec in checked])
        return len(checked)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Frontier Forge generated local record application')
    parser.add_argument('--db', default=str(ROOT / 'records.sqlite'), help='Local SQLite path')
    sub=parser.add_subparsers(dest='command',required=True)
    add=sub.add_parser('add');add.add_argument('--json',required=True)
    ls=sub.add_parser('list');ls.add_argument('--query',default='')
    update=sub.add_parser('update');update.add_argument('id',type=int);update.add_argument('--json',required=True)
    delete=sub.add_parser('delete');delete.add_argument('id',type=int)
    imp=sub.add_parser('import');imp.add_argument('filename')
    exp=sub.add_parser('export');exp.add_argument('filename')
    args=parser.parse_args(argv)
    try:
        spec = load_spec()
        store = RecordStore(args.db, spec)
        try:
            if args.command == 'add': result={'id':store.add(json.loads(args.json))}
            elif args.command == 'list': result={'records':store.list(args.query)}
            elif args.command == 'update': result={'updated':store.update(args.id,json.loads(args.json))}
            elif args.command == 'delete': result={'deleted':store.delete(args.id)}
            elif args.command == 'import': result={'imported':store.import_records(Path(args.filename))}
            else: result={'exported':store.export(Path(args.filename))}
        finally: store.close()
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({'error':type(exc).__name__,'message':str(exc)[:120]}))
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
