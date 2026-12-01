"""SQLite persistence with parametrized statements, auditable runs and durable research."""
from __future__ import annotations
import json
import sqlite3
from uuid import uuid4
from pathlib import Path
from .models import Assessment, Discovery

SCHEMA = """
CREATE TABLE IF NOT EXISTS opportunities (
  uid TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  sector TEXT NOT NULL,
  source TEXT NOT NULL,
  source_url TEXT NOT NULL,
  published_at TEXT NOT NULL,
  summary TEXT NOT NULL,
  is_demo INTEGER NOT NULL,
  metrics TEXT NOT NULL,
  score INTEGER NOT NULL,
  feasibility INTEGER NOT NULL,
  evidence_strength INTEGER NOT NULL,
  rationale TEXT NOT NULL,
  risks TEXT NOT NULL,
  hypothesis TEXT NOT NULL,
  target_user TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','approved','rejected','built')),
  discovered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS research_reports (
 uid TEXT PRIMARY KEY REFERENCES opportunities(uid), report TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS feed_health (
 scan_id INTEGER PRIMARY KEY AUTOINCREMENT,
 scanned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 mode TEXT NOT NULL,
 report TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pipeline_runs (
 run_id TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES opportunities(uid),
 started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, finished_at TEXT,
 status TEXT NOT NULL CHECK(status IN ('running','passed','failed')),
 stages TEXT NOT NULL, error TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS project_specs (
 uid TEXT PRIMARY KEY REFERENCES opportunities(uid), blueprint TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence_items (
 id TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES opportunities(uid),
 url TEXT NOT NULL, observation TEXT NOT NULL, kind TEXT NOT NULL,
 verification TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS experiment_trials (
 trial_id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL REFERENCES opportunities(uid),
 metric TEXT NOT NULL, baseline REAL NOT NULL, candidate REAL NOT NULL, unit TEXT NOT NULL,
 lower_is_better INTEGER NOT NULL, improvement_percent REAL NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS skill_measurements (
 skill_id TEXT NOT NULL, version TEXT NOT NULL, measurement TEXT NOT NULL,
 PRIMARY KEY(skill_id,version)
);

"""


class Store:
    def __init__(self, path: str = "data/forge.db"):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(SCHEMA)

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def upsert(self, opportunity: Assessment) -> None:
        d = opportunity.discovery
        with self.connection:
            self.connection.execute("""
                INSERT INTO opportunities
                (uid,title,sector,source,source_url,published_at,summary,is_demo,metrics,
                 score,feasibility,evidence_strength,rationale,risks,hypothesis,target_user)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(uid) DO UPDATE SET
                title=excluded.title,sector=excluded.sector,source=excluded.source,
                published_at=excluded.published_at,summary=excluded.summary,
                metrics=excluded.metrics,score=excluded.score,feasibility=excluded.feasibility,
                evidence_strength=excluded.evidence_strength,rationale=excluded.rationale,
                risks=excluded.risks,hypothesis=excluded.hypothesis,target_user=excluded.target_user
            """, (d.uid,d.title,d.sector,d.source,d.source_url,d.published_at,d.summary,
                  int(d.is_demo),json.dumps(d.metrics),opportunity.score,opportunity.feasibility,
                  opportunity.evidence_strength,json.dumps(opportunity.rationale),json.dumps(opportunity.risks),
                  opportunity.hypothesis,opportunity.target_user))

    def save_feed_report(self, mode: str, summary: dict) -> None:
        if mode not in ('direct', 'connector-import', 'monitor'):
            raise ValueError('Invalid scan mode')
        if summary.get('state') not in ('ok', 'partial', 'failed', 'not-requested'):
            raise ValueError('Invalid feed status')
        with self.connection:
            self.connection.execute("INSERT INTO feed_health(mode,report) VALUES (?,?)",
                                    (mode, json.dumps(summary, ensure_ascii=False)[:5000]))

    def latest_feed_report(self) -> dict | None:
        record = self.connection.execute("SELECT * FROM feed_health ORDER BY scan_id DESC LIMIT 1").fetchone()
        if not record:
            return None
        return {'mode': record['mode'], 'scanned_at': record['scanned_at'],
                'summary': json.loads(record['report'])}

    def list(self, *, limit: int = 100) -> list[dict]:
        rows = self.connection.execute(
            "SELECT * FROM opportunities ORDER BY CASE status WHEN 'approved' THEN 0 WHEN 'new' THEN 1 WHEN 'built' THEN 2 ELSE 3 END, score DESC, uid LIMIT ?",
            (min(500, max(1, limit)),)).fetchall()
        return [self._decode(row) for row in rows]

    def get(self, uid: str) -> dict | None:
        row = self.connection.execute("SELECT * FROM opportunities WHERE uid=?", (uid,)).fetchone()
        return self._decode(row) if row else None

    def update_status(self, uid: str, status: str) -> bool:
        if status not in ("approved", "rejected", "built"):
            raise ValueError("Invalid status")
        if status == "built":
            condition = "status IN ('approved','built')"
        elif status == "approved":
            condition = "status IN ('new','rejected','approved')"
        else:
            condition = "status IN ('new','approved','rejected')"
        with self.connection:
            result = self.connection.execute(
                f"UPDATE opportunities SET status=? WHERE uid=? AND {condition}", (status, uid))
        return result.rowcount == 1

    def save_research(self, uid: str, report: dict) -> None:
        if report.get("source_record_id") != uid or not self.get(uid):
            raise ValueError("Research report does not match an existing opportunity")
        with self.connection:
            self.connection.execute("""INSERT INTO research_reports(uid,report) VALUES (?,?)
                ON CONFLICT(uid) DO UPDATE SET report=excluded.report, updated_at=CURRENT_TIMESTAMP""",
                (uid, json.dumps(report, ensure_ascii=False)))

    def latest_research(self, uid: str) -> dict | None:
        row = self.connection.execute("SELECT report FROM research_reports WHERE uid=?", (uid,)).fetchone()
        return json.loads(row["report"]) if row else None

    def start_run(self, uid: str) -> str:
        if not self.get(uid):
            raise ValueError("No such opportunity")
        run_id = uuid4().hex[:20]
        with self.connection:
            self.connection.execute("INSERT INTO pipeline_runs(run_id,uid,status,stages) VALUES (?,?,?,?)",
                                    (run_id, uid, "running", "[]"))
        return run_id

    def finish_run(self, run_id: str, status: str, stages: list[str], error: str = "") -> None:
        if status not in ("passed", "failed"):
            raise ValueError("Invalid run state")
        with self.connection:
            self.connection.execute("""UPDATE pipeline_runs SET status=?, stages=?, error=?,
                finished_at=CURRENT_TIMESTAMP WHERE run_id=?""",
                (status, json.dumps(stages), error[:250], run_id))

    def runs(self, uid: str, limit: int = 20) -> list[dict]:
        rows = self.connection.execute("""SELECT * FROM pipeline_runs WHERE uid=?
            ORDER BY rowid DESC LIMIT ?""", (uid, min(50, max(1, limit)))).fetchall()
        return [{**dict(r), "stages": json.loads(r["stages"])} for r in rows]

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict:
        value = dict(row)
        for key in ("metrics", "rationale", "risks"):
            value[key] = json.loads(value[key])
        value["is_demo"] = bool(value["is_demo"])
        return value
