"""Persistance SQLite : comptes, profils, candidatures, parcours, entretiens et messages."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "stagepilot.db"
STATUSES = ["Brouillon", "Envoyée", "En attente", "Acceptée", "Refusée"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    data TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    offer_id TEXT, title TEXT NOT NULL, company TEXT NOT NULL, status TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS application_events (
    id INTEGER PRIMARY KEY, application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    status TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS roadmap_progress (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    offer_id TEXT NOT NULL, step TEXT NOT NULL, done INTEGER NOT NULL,
    PRIMARY KEY (user_id, offer_id, step));
CREATE TABLE IF NOT EXISTS custom_offers (
    id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    data TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS interviews (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    offer_id TEXT, title TEXT NOT NULL, score REAL NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL, content TEXT NOT NULL, meta TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL);
"""

EMPTY_PROFILE = {
    "name": "", "level": "Bac+2", "specialty": "", "school": "", "city": "",
    "skills": {}, "languages": [], "experiences": [], "projects": [], "domains": [],
    "locations": [], "remote_ok": True, "relocate": True, "internship_types": [], "objective": "",
}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _hash(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()


class Database:
    def __init__(self, path: str | Path | None = None):
        self.path = str(path or os.environ.get("STAGEPILOT_DB", DEFAULT_PATH))
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # --- Comptes -----------------------------------------------------------
    def create_user(self, email: str, password: str, is_demo: bool = False) -> int:
        email = email.strip().lower()
        salt = secrets.token_hex(16)
        try:
            with self._conn() as c:
                return c.execute(
                    "INSERT INTO users(email,password,is_demo,created_at) VALUES (?,?,?,?)",
                    (email, f"{salt}${_hash(password, salt)}", int(is_demo), _now())).lastrowid
        except sqlite3.IntegrityError as e:
            raise ValueError("Un compte existe déjà avec cette adresse e-mail.") from e

    def authenticate(self, email: str, password: str) -> int | None:
        with self._conn() as c:
            row = c.execute("SELECT id,password FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
        if not row:
            return None
        salt, digest = row["password"].split("$")
        return row["id"] if secrets.compare_digest(digest, _hash(password, salt)) else None

    def create_demo_user(self, profile: dict) -> int:
        """Chaque visiteur de la démo reçoit son propre compte isolé."""
        uid = self.create_user(f"demo-{secrets.token_hex(6)}@stagepilot.local", secrets.token_hex(12), True)
        self.save_profile(uid, profile)
        return uid

    def delete_user(self, user_id: int) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM users WHERE id=?", (user_id,))

    # --- Profil ------------------------------------------------------------
    def get_profile(self, user_id: int) -> dict:
        with self._conn() as c:
            row = c.execute("SELECT data FROM profiles WHERE user_id=?", (user_id,)).fetchone()
        base = json.loads(json.dumps(EMPTY_PROFILE))
        return {**base, **json.loads(row["data"])} if row else base

    def save_profile(self, user_id: int, profile: dict) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO profiles VALUES (?,?,?) ON CONFLICT(user_id) DO UPDATE "
                      "SET data=excluded.data, updated_at=excluded.updated_at",
                      (user_id, json.dumps(profile, ensure_ascii=False), _now()))

    # --- Candidatures ------------------------------------------------------
    def add_application(self, user_id: int, title: str, company: str, offer_id: str | None = None,
                        status: str = "Brouillon", notes: str = "") -> int:
        self._check_status(status)
        if not title.strip() or not company.strip():
            raise ValueError("L'intitulé et l'entreprise sont obligatoires.")
        with self._conn() as c:
            if offer_id and c.execute("SELECT 1 FROM applications WHERE user_id=? AND offer_id=?",
                                      (user_id, offer_id)).fetchone():
                raise ValueError("Cette offre figure déjà dans vos candidatures.")
            now = _now()
            aid = c.execute("INSERT INTO applications(user_id,offer_id,title,company,status,notes,created_at,updated_at)"
                            " VALUES (?,?,?,?,?,?,?,?)",
                            (user_id, offer_id, title.strip(), company.strip(), status, notes, now, now)).lastrowid
            c.execute("INSERT INTO application_events(application_id,status,at) VALUES (?,?,?)", (aid, status, now))
            return aid

    def update_application(self, user_id: int, app_id: int, status: str, notes: str) -> None:
        self._check_status(status)
        with self._conn() as c:
            row = c.execute("SELECT status FROM applications WHERE id=? AND user_id=?", (app_id, user_id)).fetchone()
            if not row:
                raise ValueError("Candidature introuvable.")
            c.execute("UPDATE applications SET status=?,notes=?,updated_at=? WHERE id=?",
                      (status, notes, _now(), app_id))
            if row["status"] != status:
                c.execute("INSERT INTO application_events(application_id,status,at) VALUES (?,?,?)",
                          (app_id, status, _now()))

    def delete_application(self, user_id: int, app_id: int) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM applications WHERE id=? AND user_id=?", (app_id, user_id))

    def applications(self, user_id: int) -> list[dict]:
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT * FROM applications WHERE user_id=? ORDER BY updated_at DESC, id DESC", (user_id,))]

    def application_events(self, user_id: int) -> list[dict]:
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT e.status,e.at,a.title,a.company FROM application_events e JOIN applications a "
                "ON a.id=e.application_id WHERE a.user_id=? ORDER BY e.at DESC, e.id DESC", (user_id,))]

    @staticmethod
    def _check_status(status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"Statut inconnu : {status}")

    # --- Parcours d'apprentissage -----------------------------------------
    def set_step(self, user_id: int, offer_id: str, step: str, done: bool) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO roadmap_progress VALUES (?,?,?,?) ON CONFLICT(user_id,offer_id,step) "
                      "DO UPDATE SET done=excluded.done", (user_id, offer_id, step, int(done)))

    def steps(self, user_id: int, offer_id: str) -> dict[str, bool]:
        with self._conn() as c:
            return {r["step"]: bool(r["done"]) for r in c.execute(
                "SELECT step,done FROM roadmap_progress WHERE user_id=? AND offer_id=?", (user_id, offer_id))}

    # --- Offres ajoutées par l'étudiant ------------------------------------
    def add_offer(self, user_id: int, offer: dict) -> str:
        oid = f"perso-{secrets.token_hex(5)}"
        with self._conn() as c:
            c.execute("INSERT INTO custom_offers VALUES (?,?,?,?)",
                      (oid, user_id, json.dumps({**offer, "id": oid}, ensure_ascii=False), _now()))
        return oid

    def offers(self, user_id: int) -> list[dict]:
        with self._conn() as c:
            return [json.loads(r["data"]) for r in c.execute(
                "SELECT data FROM custom_offers WHERE user_id=? ORDER BY created_at DESC", (user_id,))]

    def delete_offer(self, user_id: int, offer_id: str) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM custom_offers WHERE id=? AND user_id=?", (offer_id, user_id))

    # --- Entretiens et messages -------------------------------------------
    def add_interview(self, user_id: int, offer_id: str | None, title: str, score: float, data: list) -> int:
        with self._conn() as c:
            return c.execute("INSERT INTO interviews(user_id,offer_id,title,score,data,created_at) VALUES (?,?,?,?,?,?)",
                             (user_id, offer_id, title, score, json.dumps(data, ensure_ascii=False), _now())).lastrowid

    def interviews(self, user_id: int) -> list[dict]:
        with self._conn() as c:
            return [{**dict(r), "data": json.loads(r["data"])} for r in c.execute(
                "SELECT * FROM interviews WHERE user_id=? ORDER BY id DESC", (user_id,))]

    def add_message(self, user_id: int, role: str, content: str, meta: dict | None = None) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO messages(user_id,role,content,meta,created_at) VALUES (?,?,?,?,?)",
                      (user_id, role, content, json.dumps(meta or {}, ensure_ascii=False), _now()))

    def messages(self, user_id: int) -> list[dict]:
        with self._conn() as c:
            return [{**dict(r), "meta": json.loads(r["meta"])} for r in c.execute(
                "SELECT * FROM messages WHERE user_id=? ORDER BY id", (user_id,))]

    def clear_messages(self, user_id: int) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM messages WHERE user_id=?", (user_id,))
