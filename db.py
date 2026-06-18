import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

DB_PATH = os.path.join("feedback", "cybershield.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with conn() as c:
        c.executescript("""
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                language TEXT,
                redacted_text TEXT NOT NULL,
                sealed_original TEXT NOT NULL,
                primary_category TEXT,
                primary_confidence REAL,
                all_categories TEXT,
                risk_level TEXT,
                risk_score REAL,
                needs_review INTEGER DEFAULT 0,
                status TEXT DEFAULT 'new',
                assigned_officer TEXT,
                ip_hash TEXT,
                pii_counts TEXT,
                incident_time TEXT,
                hours_since_incident REAL
            );
            CREATE INDEX IF NOT EXISTS idx_cases_status ON cases(status);
            CREATE INDEX IF NOT EXISTS idx_cases_category ON cases(primary_category);
            CREATE INDEX IF NOT EXISTS idx_cases_created ON cases(created_at);

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                ip_hash TEXT,
                endpoint TEXT,
                case_id TEXT,
                action TEXT,
                meta TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_audit_case ON audit_log(case_id);
            CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts);

            CREATE TABLE IF NOT EXISTS training_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                added_at TEXT NOT NULL,
                redacted_text TEXT NOT NULL,
                corrected_category TEXT NOT NULL,
                source TEXT,
                applied INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS victim_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submitted_at TEXT NOT NULL,
                case_id TEXT,
                predicted_category TEXT,
                overall_rating INTEGER NOT NULL,
                category_correct TEXT,
                helpfulness INTEGER,
                clarity INTEGER,
                would_recommend TEXT,
                comments TEXT,
                anonymous INTEGER DEFAULT 1,
                contact TEXT
            );
        """)
        existing_cols = {r[1] for r in c.execute("PRAGMA table_info(cases)").fetchall()}
        for col, decl in [
            ("incident_time", "TEXT"),
            ("hours_since_incident", "REAL"),
            ("suspect_details_enc", "TEXT"),
            ("victim_details_enc", "TEXT"),
            ("contact_phone_hash", "TEXT"),
            ("location_state", "TEXT"),
            ("location_district", "TEXT"),
            ("location_police_station", "TEXT"),
            ("loss_amount_inr", "REAL"),
            ("women_child_track", "INTEGER DEFAULT 0"),
            ("transaction_details_enc", "TEXT"),
            ("intake_complete", "INTEGER DEFAULT 1"),
        ]:
            if col not in existing_cols:
                c.execute(f"ALTER TABLE cases ADD COLUMN {col} {decl}")
        c.executescript("""
            CREATE TABLE IF NOT EXISTS case_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                ts TEXT NOT NULL,
                actor TEXT,
                action TEXT NOT NULL,
                public_note TEXT,
                internal_note TEXT,
                FOREIGN KEY(case_id) REFERENCES cases(case_id)
            );
            CREATE INDEX IF NOT EXISTS idx_actions_case ON case_actions(case_id);

            CREATE TABLE IF NOT EXISTS otp_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone_hash TEXT NOT NULL,
                otp_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                consumed INTEGER DEFAULT 0,
                attempts INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_otp_phone ON otp_sessions(phone_hash);
        """)


def new_case_id() -> str:
    date_part = datetime.utcnow().strftime("%Y%m%d")
    for _ in range(8):
        candidate = f"CS-{date_part}-{uuid.uuid4().hex[:8].upper()}"
        with conn() as c:
            exists = c.execute("SELECT 1 FROM cases WHERE case_id = ?", (candidate,)).fetchone()
        if not exists:
            return candidate
    return f"CS-{date_part}-{uuid.uuid4().hex[:12].upper()}"


def create_case(*, redacted_text, sealed_original, language, primary_category,
                primary_confidence, all_categories, risk_level, risk_score,
                needs_review, ip_hash, pii_counts,
                incident_time=None, hours_since_incident=None,
                suspect_details_enc=None, victim_details_enc=None,
                contact_phone_hash=None,
                location_state=None, location_district=None, location_police_station=None,
                loss_amount_inr=None, women_child_track=False,
                transaction_details_enc=None, intake_complete=True,
                initial_status=None) -> str:
    cid = new_case_id()
    now = datetime.utcnow().isoformat()
    status = initial_status or 'registered'
    with conn() as c:
        c.execute(
            """INSERT INTO cases
               (case_id, created_at, updated_at, language, redacted_text, sealed_original,
                primary_category, primary_confidence, all_categories, risk_level, risk_score,
                needs_review, status, ip_hash, pii_counts, incident_time, hours_since_incident,
                suspect_details_enc, victim_details_enc, contact_phone_hash,
                location_state, location_district, location_police_station,
                loss_amount_inr, women_child_track, transaction_details_enc, intake_complete)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (cid, now, now, language, redacted_text, sealed_original,
             primary_category, primary_confidence, json.dumps(all_categories),
             risk_level, risk_score, int(bool(needs_review)),
             status, ip_hash, json.dumps(pii_counts or {}),
             incident_time, hours_since_incident,
             suspect_details_enc, victim_details_enc, contact_phone_hash,
             location_state, location_district, location_police_station,
             loss_amount_inr, int(bool(women_child_track)),
             transaction_details_enc, int(bool(intake_complete))),
        )
        c.execute(
            "INSERT INTO case_actions (case_id, ts, actor, action, public_note) VALUES (?, ?, ?, ?, ?)",
            (cid, now, "system", "registered", "Complaint registered and routed for triage."),
        )
    return cid


def get_case(case_id: str) -> Optional[dict]:
    with conn() as c:
        row = c.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        return dict(row) if row else None


def list_cases(status=None, category=None, limit=200, offset=0):
    q = "SELECT case_id, created_at, updated_at, language, primary_category, primary_confidence, risk_level, risk_score, needs_review, status, assigned_officer FROM cases WHERE 1=1"
    args = []
    if status:
        q += " AND status = ?"
        args.append(status)
    if category:
        q += " AND primary_category = ?"
        args.append(category)
    q += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    with conn() as c:
        return [dict(r) for r in c.execute(q, args).fetchall()]


def update_case_status(case_id, status, assigned_officer=None):
    now = datetime.utcnow().isoformat()
    with conn() as c:
        if assigned_officer is not None:
            c.execute(
                "UPDATE cases SET status = ?, assigned_officer = ?, updated_at = ? WHERE case_id = ?",
                (status, assigned_officer, now, case_id),
            )
        else:
            c.execute(
                "UPDATE cases SET status = ?, updated_at = ? WHERE case_id = ?",
                (status, now, case_id),
            )


def audit(*, ip_hash, endpoint, case_id=None, action="", meta=None):
    with conn() as c:
        c.execute(
            "INSERT INTO audit_log (ts, ip_hash, endpoint, case_id, action, meta) VALUES (?, ?, ?, ?, ?, ?)",
            (datetime.utcnow().isoformat(), ip_hash, endpoint, case_id, action,
             json.dumps(meta) if meta else None),
        )


def queue_training(redacted_text, corrected_category, source="feedback"):
    with conn() as c:
        c.execute(
            "INSERT INTO training_queue (added_at, redacted_text, corrected_category, source) VALUES (?, ?, ?, ?)",
            (datetime.utcnow().isoformat(), redacted_text, corrected_category, source),
        )


def list_all_for_clustering(limit=5000):
    with conn() as c:
        return [
            dict(r) for r in c.execute(
                "SELECT case_id, redacted_text, primary_category, created_at, location_state, location_district FROM cases WHERE redacted_text IS NOT NULL ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]


def list_recent_redacted(limit=2000):
    with conn() as c:
        return [
            (r["case_id"], r["redacted_text"], r["primary_category"])
            for r in c.execute(
                "SELECT case_id, redacted_text, primary_category FROM cases ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        ]


def add_case_action(case_id, actor, action, public_note=None, internal_note=None):
    with conn() as c:
        c.execute(
            "INSERT INTO case_actions (case_id, ts, actor, action, public_note, internal_note) VALUES (?, ?, ?, ?, ?, ?)",
            (case_id, datetime.utcnow().isoformat(), actor, action, public_note, internal_note),
        )


def get_case_actions(case_id, public_only=True):
    with conn() as c:
        if public_only:
            rows = c.execute(
                "SELECT ts, actor, action, public_note FROM case_actions WHERE case_id = ? AND public_note IS NOT NULL ORDER BY ts ASC",
                (case_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT ts, actor, action, public_note, internal_note FROM case_actions WHERE case_id = ? ORDER BY ts ASC",
                (case_id,),
            ).fetchall()
        return [dict(r) for r in rows]


def update_case_fields(case_id, **fields):
    if not fields:
        return
    fields["updated_at"] = datetime.utcnow().isoformat()
    sets = ", ".join(f"{k} = ?" for k in fields.keys())
    with conn() as c:
        c.execute(f"UPDATE cases SET {sets} WHERE case_id = ?", (*fields.values(), case_id))


def cases_for_phone_hash(phone_hash, limit=100):
    with conn() as c:
        rows = c.execute(
            "SELECT case_id, created_at, primary_category, primary_confidence, risk_level, status FROM cases WHERE contact_phone_hash = ? ORDER BY created_at DESC LIMIT ?",
            (phone_hash, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def store_otp(phone_hash, otp_hash, ttl_minutes=5):
    from datetime import timedelta
    now = datetime.utcnow()
    expires = now + timedelta(minutes=ttl_minutes)
    with conn() as c:
        c.execute("UPDATE otp_sessions SET consumed = 1 WHERE phone_hash = ? AND consumed = 0", (phone_hash,))
        c.execute(
            "INSERT INTO otp_sessions (phone_hash, otp_hash, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (phone_hash, otp_hash, now.isoformat(), expires.isoformat()),
        )


def verify_otp(phone_hash, otp_hash):
    now = datetime.utcnow().isoformat()
    with conn() as c:
        row = c.execute(
            "SELECT id, expires_at, attempts FROM otp_sessions WHERE phone_hash = ? AND consumed = 0 ORDER BY created_at DESC LIMIT 1",
            (phone_hash,),
        ).fetchone()
        if not row:
            return False, "No OTP requested."
        if row["expires_at"] < now:
            c.execute("UPDATE otp_sessions SET consumed = 1 WHERE id = ?", (row["id"],))
            return False, "OTP expired. Please request a new one."
        if row["attempts"] >= 5:
            c.execute("UPDATE otp_sessions SET consumed = 1 WHERE id = ?", (row["id"],))
            return False, "Too many attempts. Please request a new OTP."
        match = c.execute(
            "SELECT 1 FROM otp_sessions WHERE id = ? AND otp_hash = ?",
            (row["id"], otp_hash),
        ).fetchone()
        if not match:
            c.execute("UPDATE otp_sessions SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
            return False, "Wrong OTP."
        c.execute("UPDATE otp_sessions SET consumed = 1 WHERE id = ?", (row["id"],))
        return True, "OK"


def metrics_summary():
    with conn() as c:
        total = c.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        review = c.execute("SELECT COUNT(*) FROM cases WHERE needs_review = 1").fetchone()[0]
        by_status = {r[0]: r[1] for r in c.execute("SELECT status, COUNT(*) FROM cases GROUP BY status").fetchall()}
        by_cat = {r[0]: r[1] for r in c.execute(
            "SELECT primary_category, COUNT(*) FROM cases GROUP BY primary_category ORDER BY 2 DESC LIMIT 20"
        ).fetchall()}
        by_risk = {r[0]: r[1] for r in c.execute("SELECT risk_level, COUNT(*) FROM cases GROUP BY risk_level").fetchall()}
        fb_total = c.execute("SELECT COUNT(*) FROM victim_feedback").fetchone()[0]
        avg_rating = c.execute("SELECT AVG(overall_rating) FROM victim_feedback").fetchone()[0]
        queue_size = c.execute("SELECT COUNT(*) FROM training_queue WHERE applied = 0").fetchone()[0]
    return {
        "total_cases": total,
        "needs_review": review,
        "by_status": by_status,
        "by_category": by_cat,
        "by_risk": by_risk,
        "feedback_total": fb_total,
        "avg_rating": round(avg_rating, 2) if avg_rating else None,
        "training_queue_pending": queue_size,
    }
