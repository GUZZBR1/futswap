"""Persistência: SQLite da biblioteca padrão para pedidos, uploads e tentativas; arquivos em disco.

Cada operação abre a própria conexão com BEGIN IMMEDIATE, então threads do FastAPI
e a thread de trabalho não compartilham conexão.
"""

import hashlib
import mimetypes
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

RETENTION = timedelta(hours=24)
MAX_QUEUE = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS uploads (
    id TEXT PRIMARY KEY,
    path TEXT NOT NULL,
    mime TEXT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    order_id TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,
    request_hash TEXT NOT NULL,
    experience_slug TEXT NOT NULL,
    status TEXT NOT NULL,
    inputs_text TEXT,
    upload_id TEXT NOT NULL,
    terms_version TEXT NOT NULL,
    accepted_at TEXT NOT NULL,
    photo_sha256 TEXT NOT NULL,
    token_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    result_path TEXT,
    result_mime TEXT,
    result_width INTEGER,
    result_height INTEGER,
    failure_code TEXT,
    report TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

# Pedido com a contagem de tentativas, usada no limite de novas tentativas.
ORDER_SELECT = """
SELECT o.*, (SELECT COUNT(*) FROM jobs j WHERE j.order_id = o.id) AS attempts
FROM orders o
"""


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


def later(ts: str) -> str:
    return (datetime.fromisoformat(ts) + RETENTION).isoformat(timespec="microseconds")


def _insert(db: sqlite3.Connection, table: str, row: dict[str, Any]) -> None:
    cols = ", ".join(row)
    marks = ", ".join("?" * len(row))
    db.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", tuple(row.values()))


def _admit(db: sqlite3.Connection, day: str, max_daily: int) -> str | None:
    jobs_today = db.execute("SELECT COUNT(*) FROM jobs WHERE day = ?", (day,)).fetchone()[0]
    if jobs_today >= max_daily:
        return "daily_limit"
    queued = db.execute("SELECT COUNT(*) FROM orders WHERE status = 'queued'").fetchone()[0]
    if queued >= MAX_QUEUE:
        return "queue_full"
    return None


def _drop_upload(db: sqlite3.Connection, upload_id: str) -> list[str]:
    row = db.execute("SELECT path FROM uploads WHERE id = ?", (upload_id,)).fetchone()
    if row is None:
        return []
    db.execute("DELETE FROM uploads WHERE id = ?", (upload_id,))
    return [row["path"]]


def _remove(paths: list[str | None]) -> None:
    for path in paths:
        if path:
            Path(path).unlink(missing_ok=True)


class Store:
    def __init__(self, data_dir: Path) -> None:
        self.db_path = data_dir / "viral.sqlite3"
        self.uploads_dir = data_dir / "uploads"
        self.results_dir = data_dir / "results"

    def init(self) -> None:
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            conn.executescript(SCHEMA)
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def tx(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    # Uploads

    def add_upload(self, data: bytes, *, mime: str, ext: str, width: int, height: int) -> str:
        upload_id = uuid.uuid4().hex
        path = self.uploads_dir / f"{upload_id}{ext}"
        path.write_bytes(data)
        t = now()
        with self.tx() as db:
            _insert(db, "uploads", {
                "id": upload_id, "path": str(path), "mime": mime, "width": width, "height": height,
                "sha256": hashlib.sha256(data).hexdigest(), "created_at": t, "expires_at": later(t),
                "order_id": None,
            })
        return upload_id

    def get_upload(self, upload_id: str) -> dict[str, Any] | None:
        with self.tx() as db:
            row = db.execute("SELECT * FROM uploads WHERE id = ?", (upload_id,)).fetchone()
        return dict(row) if row else None

    # Pedidos

    def create_order(self, row: dict[str, Any], *, day: str, max_daily: int) -> str | None:
        """Grava o pedido, vincula o upload e registra a tentativa. Devolve o motivo de recusa."""
        with self.tx() as db:
            upload = db.execute(
                "SELECT order_id, expires_at FROM uploads WHERE id = ?", (row["upload_id"],)
            ).fetchone()
            if upload is None or upload["order_id"] is not None or upload["expires_at"] <= row["created_at"]:
                return "upload_unavailable"
            reason = _admit(db, day, max_daily)
            if reason:
                return reason
            try:
                _insert(db, "orders", row)
            except sqlite3.IntegrityError:
                return "duplicate"
            db.execute("UPDATE uploads SET order_id = ? WHERE id = ?", (row["id"], row["upload_id"]))
            db.execute(
                "INSERT INTO jobs (order_id, day, created_at) VALUES (?, ?, ?)",
                (row["id"], day, row["created_at"]),
            )
        return None

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        with self.tx() as db:
            row = db.execute(ORDER_SELECT + "WHERE o.id = ?", (order_id,)).fetchone()
        return dict(row) if row else None

    def get_order_by_key(self, key: str) -> dict[str, Any] | None:
        with self.tx() as db:
            row = db.execute(ORDER_SELECT + "WHERE o.idempotency_key = ?", (key,)).fetchone()
        return dict(row) if row else None

    def retry(self, order_id: str, *, day: str, max_daily: int, max_attempts: int) -> str | None:
        with self.tx() as db:
            row = db.execute("SELECT status, upload_id FROM orders WHERE id = ?", (order_id,)).fetchone()
            if row is None:
                return "not_found"
            if row["status"] != "failed":
                return "not_failed"
            attempts = db.execute("SELECT COUNT(*) FROM jobs WHERE order_id = ?", (order_id,)).fetchone()[0]
            if attempts >= max_attempts:
                return "no_retries_left"
            if db.execute("SELECT 1 FROM uploads WHERE id = ?", (row["upload_id"],)).fetchone() is None:
                return "photo_missing"
            reason = _admit(db, day, max_daily)
            if reason:
                return reason
            db.execute(
                "UPDATE orders SET status = 'queued', failure_code = NULL, updated_at = ? WHERE id = ?",
                (now(), order_id),
            )
            db.execute("INSERT INTO jobs (order_id, day, created_at) VALUES (?, ?, ?)", (order_id, day, now()))
        return None

    def delete_order(self, order_id: str) -> None:
        """Apaga foto, resultado e texto. Se houver geração em curso, o resultado é descartado depois."""
        with self.tx() as db:
            row = db.execute("SELECT upload_id, result_path FROM orders WHERE id = ?", (order_id,)).fetchone()
            if row is None:
                return
            paths = [row["result_path"], *_drop_upload(db, row["upload_id"])]
            db.execute(
                "UPDATE orders SET status = 'deleted', inputs_text = NULL, result_path = NULL, updated_at = ? "
                "WHERE id = ?",
                (now(), order_id),
            )
        _remove(paths)

    def expire_due(self) -> None:
        """Expira pedidos e uploads vencidos e apaga os arquivos."""
        t = now()
        paths: list[str | None] = []
        with self.tx() as db:
            rows = db.execute(
                "SELECT id, upload_id, result_path FROM orders "
                "WHERE status IN ('queued', 'ready', 'failed') AND expires_at <= ?",
                (t,),
            ).fetchall()
            for row in rows:
                paths.append(row["result_path"])
                paths.extend(_drop_upload(db, row["upload_id"]))
                db.execute(
                    "UPDATE orders SET status = 'expired', inputs_text = NULL, result_path = NULL, "
                    "updated_at = ? WHERE id = ?",
                    (t, row["id"]),
                )
            orphans = db.execute(
                "SELECT id, path FROM uploads WHERE expires_at <= ? AND order_id IS NULL", (t,)
            ).fetchall()
            for orphan in orphans:
                paths.append(orphan["path"])
                db.execute("DELETE FROM uploads WHERE id = ?", (orphan["id"],))
        _remove(paths)

    def interrupt_processing(self, report: str) -> None:
        """Na inicialização, pedido preso em processing vira failed, sem nova geração automática."""
        with self.tx() as db:
            db.execute(
                "UPDATE orders SET status = 'failed', failure_code = 'interrupted', report = ?, updated_at = ? "
                "WHERE status = 'processing'",
                (report, now()),
            )

    # Trabalho

    def claim_next(self) -> dict[str, Any] | None:
        with self.tx() as db:
            row = db.execute(
                "SELECT o.id, o.experience_slug, o.inputs_text, u.path AS photo_path, u.mime AS photo_mime "
                "FROM orders o JOIN uploads u ON u.id = o.upload_id "
                "WHERE o.status = 'queued' ORDER BY o.created_at LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            db.execute("UPDATE orders SET status = 'processing', updated_at = ? WHERE id = ?", (now(), row["id"]))
            return dict(row)

    def finish_ready(self, order_id: str, *, data: bytes, mime: str, width: int, height: int, report: str) -> bool:
        """Grava o resultado. Devolve False (e descarta o arquivo) se o pedido foi apagado durante a geração."""
        path = self.results_dir / f"{order_id}{mimetypes.guess_extension(mime) or '.bin'}"
        path.write_bytes(data)
        with self.tx() as db:
            cur = db.execute(
                "UPDATE orders SET status = 'ready', result_path = ?, result_mime = ?, result_width = ?, "
                "result_height = ?, report = ?, updated_at = ? WHERE id = ? AND status = 'processing'",
                (str(path), mime, width, height, report, now(), order_id),
            )
            saved = cur.rowcount == 1
        if not saved:
            _remove([str(path)])
        return saved

    def finish_failed(self, order_id: str, *, report: str) -> None:
        with self.tx() as db:
            db.execute(
                "UPDATE orders SET status = 'failed', failure_code = 'generation_failed', report = ?, updated_at = ? "
                "WHERE id = ? AND status = 'processing'",
                (report, now(), order_id),
            )
