"""Persistence service using Cloud Firestore when configured, with SQLite fallback."""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from app.core.config import settings
from app.schemas.prediction import FeedbackRequest, HistoryRecord, HistoryRecordCreate

logger = logging.getLogger("leafscan.storage")


class PersistenceService:
    def __init__(self) -> None:
        self._firestore = None
        self._db_path: Path = settings.resolve_path(settings.SQLITE_DB_PATH)

    def init(self) -> None:
        self._init_sqlite()
        cred_path = settings.FIREBASE_CREDENTIALS_PATH.strip()
        if cred_path:
            resolved = settings.resolve_path(cred_path)
            if resolved.exists():
                try:
                    import firebase_admin
                    from firebase_admin import credentials, firestore

                    if not firebase_admin._apps:
                        cred = credentials.Certificate(str(resolved))
                        firebase_admin.initialize_app(
                            cred,
                            {"storageBucket": settings.FIREBASE_STORAGE_BUCKET}
                            if settings.FIREBASE_STORAGE_BUCKET
                            else None,
                        )
                    self._firestore = firestore.client()
                    logger.info("Firebase Firestore initialized.")
                except Exception as exc:
                    logger.warning("Firebase init failed, using SQLite fallback: %s", exc)

    def _init_sqlite(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scan_history (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prediction_feedback (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def list_history(self, user_id: str, limit: int = 50) -> List[HistoryRecord]:
        if self._firestore is not None and user_id != "guest":
            docs = (
                self._firestore.collection("users")
                .document(user_id)
                .collection("scan_history")
                .order_by("scan_timestamp", direction="DESCENDING")
                .limit(limit)
                .stream()
            )
            return [HistoryRecord(**d.to_dict()) for d in docs]

        with sqlite3.connect(self._db_path) as conn:
            rows = conn.execute(
                "SELECT payload_json FROM scan_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [HistoryRecord(**json.loads(r[0])) for r in rows]

    def save_history(self, user_id: str, record: HistoryRecordCreate) -> HistoryRecord:
        rec_id = record.id or str(uuid.uuid4())
        full = HistoryRecord(**record.model_dump(exclude={"id"}), id=rec_id, user_id=user_id)
        now = datetime.now(timezone.utc).isoformat()

        if self._firestore is not None and user_id != "guest":
            (
                self._firestore.collection("users")
                .document(user_id)
                .collection("scan_history")
                .document(rec_id)
                .set(full.model_dump())
            )
        else:
            with sqlite3.connect(self._db_path) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO scan_history (id, user_id, payload_json, created_at) VALUES (?, ?, ?, ?)",
                    (rec_id, user_id, full.model_dump_json(), now),
                )
        return full

    def get_history_item(self, user_id: str, record_id: str) -> Optional[HistoryRecord]:
        if self._firestore is not None and user_id != "guest":
            doc = (
                self._firestore.collection("users")
                .document(user_id)
                .collection("scan_history")
                .document(record_id)
                .get()
            )
            return HistoryRecord(**doc.to_dict()) if doc.exists else None

        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                "SELECT payload_json FROM scan_history WHERE id = ? AND user_id = ?",
                (record_id, user_id),
            ).fetchone()
        return HistoryRecord(**json.loads(row[0])) if row else None

    def delete_history(self, user_id: str, record_id: str) -> bool:
        if self._firestore is not None and user_id != "guest":
            ref = (
                self._firestore.collection("users")
                .document(user_id)
                .collection("scan_history")
                .document(record_id)
            )
            if not ref.get().exists:
                return False
            ref.delete()
            return True

        with sqlite3.connect(self._db_path) as conn:
            cur = conn.execute(
                "DELETE FROM scan_history WHERE id = ? AND user_id = ?",
                (record_id, user_id),
            )
            return cur.rowcount > 0

    def save_feedback(self, user_id: str, feedback: FeedbackRequest) -> str:
        fb_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        payload = {**feedback.model_dump(), "id": fb_id, "user_id": user_id, "created_at": now}

        if self._firestore is not None and user_id != "guest":
            self._firestore.collection("prediction_feedback").document(fb_id).set(payload)
        else:
            with sqlite3.connect(self._db_path) as conn:
                conn.execute(
                    "INSERT INTO prediction_feedback (id, user_id, payload_json, created_at) VALUES (?, ?, ?, ?)",
                    (fb_id, user_id, json.dumps(payload), now),
                )
        return fb_id


persistence_service = PersistenceService()
