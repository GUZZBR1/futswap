"""Persistência: SQLite da biblioteca padrão para pedidos, uploads e tentativas; arquivos em disco.

Cada operação abre a própria conexão com BEGIN IMMEDIATE, então threads do FastAPI
e a thread de trabalho não compartilham conexão.
"""

import hashlib
import json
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
# Por carteira, para uma compra só não ocupar a fila, a cota do dia ou o disco de todas as outras.
MAX_WALLET_IN_FLIGHT = 3
MAX_WALLET_DAILY = 20
MAX_PENDING_UPLOADS = 5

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
    report TEXT,
    wallet_id TEXT,
    charged INTEGER NOT NULL DEFAULT 0,
    stage TEXT NOT NULL DEFAULT 'final',
    preview_path TEXT,
    preview_report TEXT,
    photo INTEGER NOT NULL DEFAULT 0,
    consent TEXT,
    club TEXT,
    auto_approve INTEGER NOT NULL DEFAULT 0,
    rewrite TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'final'
);
CREATE TABLE IF NOT EXISTS wallets (
    id TEXT PRIMARY KEY,
    purchase_id TEXT NOT NULL UNIQUE,
    credits INTEGER NOT NULL,
    previews_left INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    clips TEXT,
    photo_credits INTEGER NOT NULL DEFAULT 0,
    revoked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS renewals (
    id TEXT PRIMARY KEY,
    purchase_id TEXT NOT NULL
);
"""

# Colunas acrescentadas depois da primeira versão: bancos antigos ganham na inicialização.
ADDED_COLUMNS = {
    "orders": {
        "wallet_id": "TEXT", "charged": "INTEGER NOT NULL DEFAULT 0",
        "stage": "TEXT NOT NULL DEFAULT 'final'", "preview_path": "TEXT", "preview_report": "TEXT",
        "photo": "INTEGER NOT NULL DEFAULT 0", "consent": "TEXT", "club": "TEXT",
        "auto_approve": "INTEGER NOT NULL DEFAULT 0", "rewrite": "TEXT",
    },
    "uploads": {"wallet_id": "TEXT"},
    "jobs": {"stage": "TEXT NOT NULL DEFAULT 'final'"},
    "wallets": {"clips": "TEXT", "photo_credits": "INTEGER NOT NULL DEFAULT 0", "revoked": "INTEGER NOT NULL DEFAULT 0"},
}
# Prévias que cada crédito comprado dá direito a gerar. Sem teto, a prévia grátis seria GPU ilimitada.
PREVIEWS_PER_CREDIT = 3

# Pedido com a contagem de tentativas, usada no limite de novas tentativas.
ORDER_SELECT = """
SELECT o.*, (SELECT COUNT(*) FROM jobs j WHERE j.order_id = o.id AND j.stage = o.stage) AS attempts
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


def _admit(db: sqlite3.Connection, day: str, max_daily: int, wallet_id: str | None) -> str | None:
    if wallet_id:
        busy = db.execute(
            "SELECT COUNT(*) FROM orders WHERE wallet_id = ? AND status IN ('queued', 'processing')", (wallet_id,)
        ).fetchone()[0]
        if busy >= MAX_WALLET_IN_FLIGHT:
            return "wallet_busy"
        used = db.execute(
            "SELECT COUNT(*) FROM jobs j JOIN orders o ON o.id = j.order_id WHERE j.day = ? AND o.wallet_id = ?",
            (day, wallet_id),
        ).fetchone()[0]
        if used >= MAX_WALLET_DAILY:
            return "wallet_daily_limit"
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


def _queue_job(db: sqlite3.Connection, order_id: str, stage: str, day: str) -> None:
    db.execute(
        "INSERT INTO jobs (order_id, day, created_at, stage) VALUES (?, ?, ?, ?)", (order_id, day, now(), stage)
    )


def _jobs(db: sqlite3.Connection, order_id: str, stage: str) -> int:
    return db.execute(
        "SELECT COUNT(*) FROM jobs WHERE order_id = ? AND stage = ?", (order_id, stage)
    ).fetchone()[0]


def _charge(db: sqlite3.Connection, wallet_id: str | None, stage: str, photo: bool) -> tuple[str | None, int]:
    """Prévia gasta a franquia; a geração final gasta um crédito. Devolve (recusa, tipo cobrado).

    `credits` vale para foto ou vídeo; `photo_credits` (compra avulsa de foto) só para foto.
    Tipo cobrado: 0 nada, 1 `credits`, 2 `photo_credits`. Pedido sem carteira não cobra.
    """
    if wallet_id is None:
        return None, 0
    wallet = db.execute(
        "SELECT credits, photo_credits, previews_left FROM wallets WHERE id = ?", (wallet_id,)
    ).fetchone()
    if wallet is None or wallet["credits"] + (wallet["photo_credits"] if photo else 0) < 1:
        return "no_credits", 0
    if stage == "preview":
        if wallet["previews_left"] < 1:
            return "no_previews", 0
        db.execute("UPDATE wallets SET previews_left = previews_left - 1 WHERE id = ?", (wallet_id,))
        return None, 0
    if photo and wallet["photo_credits"] > 0:
        db.execute("UPDATE wallets SET photo_credits = photo_credits - 1 WHERE id = ?", (wallet_id,))
        return None, 2
    db.execute("UPDATE wallets SET credits = credits - 1 WHERE id = ?", (wallet_id,))
    return None, 1


def _refund(db: sqlite3.Connection, order_id: str) -> None:
    """Devolve o crédito ou a prévia de uma geração que não entregou resultado. Chamar uma vez por geração.

    Compra encerrada (reembolso, contestação) não recebe nada de volta: o dinheiro já voltou ao cliente.
    """
    row = db.execute("SELECT wallet_id, charged, stage FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None or not row["wallet_id"]:
        return
    if row["stage"] == "preview":
        db.execute("UPDATE wallets SET previews_left = previews_left + 1 WHERE id = ? AND NOT revoked", (row["wallet_id"],))
    if not row["charged"]:
        return
    column = "photo_credits" if row["charged"] == 2 else "credits"
    db.execute(f"UPDATE wallets SET {column} = {column} + 1 WHERE id = ? AND NOT revoked", (row["wallet_id"],))
    db.execute("UPDATE orders SET charged = 0 WHERE id = ?", (order_id,))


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
            conn.execute("PRAGMA journal_mode=WAL")  # leitura não espera quem está gravando
            conn.executescript(SCHEMA)
            for table, columns in ADDED_COLUMNS.items():
                existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
                for name, kind in columns.items():
                    if name not in existing:
                        conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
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

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        """Consulta de um comando só, sem travar a escrita."""
        conn = self._connect()
        try:
            yield conn
        finally:
            conn.close()

    # Uploads

    def add_upload(self, data: bytes, *, mime: str, ext: str, width: int, height: int,
                   wallet_id: str | None = None) -> str:
        upload_id = uuid.uuid4().hex
        path = self.uploads_dir / f"{upload_id}{ext}"
        path.write_bytes(data)
        t = now()
        with self.tx() as db:
            _insert(db, "uploads", {
                "id": upload_id, "path": str(path), "mime": mime, "width": width, "height": height,
                "sha256": hashlib.sha256(data).hexdigest(), "created_at": t, "expires_at": later(t),
                "order_id": None, "wallet_id": wallet_id,
            })
            extra = db.execute(
                "SELECT id FROM uploads WHERE wallet_id = ? AND order_id IS NULL "
                "ORDER BY created_at DESC LIMIT -1 OFFSET ?",
                (wallet_id, MAX_PENDING_UPLOADS),
            ).fetchall()
            paths = [path for old in extra for path in _drop_upload(db, old["id"])]
        _remove(paths)
        return upload_id

    def get_upload(self, upload_id: str) -> dict[str, Any] | None:
        with self.read() as db:
            row = db.execute("SELECT * FROM uploads WHERE id = ?", (upload_id,)).fetchone()
        return dict(row) if row else None

    # Carteiras

    def grant_wallet(self, wallet_id: str, purchase_id: str, credits: int, clips: list[str] | None = None,
                     photo_credits: int = 0) -> None:
        """Uma carteira por compra: repetir a mesma compra não soma créditos."""
        with self.tx() as db:
            db.execute(
                "INSERT OR IGNORE INTO wallets (id, purchase_id, credits, photo_credits, previews_left, created_at, "
                "clips) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (wallet_id, purchase_id, credits, photo_credits, (credits + photo_credits) * PREVIEWS_PER_CREDIT,
                 now(), None if clips is None else json.dumps(clips)),
            )

    def renew_wallet(self, purchase_id: str, period_id: str, credits: int) -> bool:
        """Novo mês da assinatura: o saldo volta à franquia (não acumula), uma vez por cobrança."""
        with self.tx() as db:
            wallet = db.execute("SELECT clips FROM wallets WHERE purchase_id = ?", (purchase_id,)).fetchone()
            if wallet is None:
                return False
            if wallet["clips"] == "[]":  # encerrada: fatura que chega atrasada não devolve o acesso
                return True
            added = db.execute(
                "INSERT OR IGNORE INTO renewals (id, purchase_id) VALUES (?, ?)", (period_id, purchase_id)
            ).rowcount
            if added:
                db.execute(
                    "UPDATE wallets SET credits = ?, previews_left = ? WHERE purchase_id = ?",
                    (credits, credits * PREVIEWS_PER_CREDIT, purchase_id),
                )
        return True

    def revoke_wallet(self, wallet_id: str, purchase_id: str) -> None:
        """Assinatura encerrada, reembolso ou contestação: sem saldo e sem biblioteca."""
        with self.tx() as db:
            # o aviso pode chegar antes da concessão: a carteira já nasce zerada e a concessão não a substitui
            db.execute(
                "INSERT OR IGNORE INTO wallets (id, purchase_id, credits, previews_left, created_at, clips) "
                "VALUES (?, ?, 0, 0, ?, '[]')",
                (wallet_id, purchase_id, now()),
            )
            db.execute(
                "UPDATE wallets SET credits = 0, photo_credits = 0, previews_left = 0, clips = '[]', revoked = 1 "
                "WHERE purchase_id = ?",
                (purchase_id,),
            )

    def get_wallet(self, wallet_id: str) -> dict[str, Any] | None:
        with self.read() as db:
            row = db.execute("SELECT * FROM wallets WHERE id = ?", (wallet_id,)).fetchone()
        return {**row, "clips": json.loads(row["clips"]) if row["clips"] else None} if row else None

    # Pedidos

    def create_order(self, row: dict[str, Any], *, day: str, max_daily: int) -> str | None:
        """Grava o pedido, vincula o upload e registra a tentativa. Devolve o motivo de recusa."""
        with self.tx() as db:
            upload = db.execute(
                "SELECT order_id, expires_at FROM uploads WHERE id = ?", (row["upload_id"],)
            ).fetchone()
            if upload is None or upload["order_id"] is not None or upload["expires_at"] <= row["created_at"]:
                return "upload_unavailable"
            reason = _admit(db, day, max_daily, row["wallet_id"])
            if reason:
                return reason
            if db.execute("SELECT 1 FROM orders WHERE idempotency_key = ?", (row["idempotency_key"],)).fetchone():
                return "duplicate"
            stage = row["stage"]
            reason, charged = _charge(db, row["wallet_id"], stage, bool(row["photo"]))
            if reason:
                return reason
            _insert(db, "orders", {**row, "charged": charged})
            db.execute("UPDATE uploads SET order_id = ? WHERE id = ?", (row["id"], row["upload_id"]))
            _queue_job(db, row["id"], stage, day)
        return None

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        with self.read() as db:
            row = db.execute(ORDER_SELECT + "WHERE o.id = ?", (order_id,)).fetchone()
        return dict(row) if row else None

    def get_order_by_key(self, key: str) -> dict[str, Any] | None:
        with self.read() as db:
            row = db.execute(ORDER_SELECT + "WHERE o.idempotency_key = ?", (key,)).fetchone()
        return dict(row) if row else None

    def _requeue(self, order_id: str, *, status: str, stage: str | None, day: str, max_daily: int,
                 max_attempts: int) -> str | None:
        """Recoloca na fila um pedido que está em `status`, na etapa dada (None mantém a atual)."""
        with self.tx() as db:
            row = db.execute(
                "SELECT status, stage, upload_id, wallet_id, charged, photo FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
            if row is None:
                return "not_found"
            if row["status"] != status:
                return f"not_{status}"
            stage = stage or row["stage"]
            if _jobs(db, order_id, stage) >= max_attempts:
                return "no_retries_left"
            photo = db.execute("SELECT expires_at FROM uploads WHERE id = ?", (row["upload_id"],)).fetchone()
            if photo is None or photo["expires_at"] <= now():
                return "photo_missing"
            reason = _admit(db, day, max_daily, row["wallet_id"])
            if reason:
                return reason
            charged = row["charged"]
            if not charged:
                reason, charged = _charge(db, row["wallet_id"], stage, bool(row["photo"]))
                if reason:
                    return reason
            db.execute(
                "UPDATE orders SET status = 'queued', stage = ?, charged = ?, failure_code = NULL, updated_at = ? "
                "WHERE id = ?",
                (stage, charged, now(), order_id),
            )
            _queue_job(db, order_id, stage, day)
        return None

    def retry(self, order_id: str, **limits: Any) -> str | None:
        return self._requeue(order_id, status="failed", stage=None, **limits)

    def approve(self, order_id: str, **limits: Any) -> str | None:
        """O cliente aprovou a prévia: cobra o crédito e enfileira a animação."""
        return self._requeue(order_id, status="preview_ready", stage="final", **limits)

    def new_preview(self, order_id: str, **limits: Any) -> str | None:
        return self._requeue(order_id, status="preview_ready", stage="preview", **limits)

    def delete_order(self, order_id: str) -> None:
        """Apaga foto, resultado e texto. Se houver geração em curso, o resultado é descartado depois."""
        with self.tx() as db:
            row = db.execute(
                "SELECT status, upload_id, result_path, preview_path FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
            if row is None:
                return
            if row["status"] in ("queued", "processing"):  # nada foi entregue; o worker não devolve de novo
                _refund(db, order_id)
            paths = [row["result_path"], row["preview_path"], *_drop_upload(db, row["upload_id"])]
            db.execute(
                "UPDATE orders SET status = 'deleted', inputs_text = NULL, rewrite = NULL, result_path = NULL, preview_path = NULL, "
                "updated_at = ? "
                "WHERE id = ?",
                (now(), order_id),
            )
        _remove(paths)

    def expire_due(self) -> None:
        """Expira pedidos e uploads vencidos e apaga os arquivos."""
        t = now()
        with self.read() as db:  # quase sempre não há nada vencido: não trava a escrita à toa
            if not db.execute(
                "SELECT EXISTS (SELECT 1 FROM orders WHERE status IN ('queued', 'preview_ready', 'ready', 'failed') "
                "AND expires_at <= ?) OR EXISTS (SELECT 1 FROM uploads WHERE expires_at <= ? AND order_id IS NULL)",
                (t, t),
            ).fetchone()[0]:
                return
        paths: list[str | None] = []
        with self.tx() as db:
            rows = db.execute(
                "SELECT id, status, upload_id, result_path, preview_path FROM orders "
                "WHERE status IN ('queued', 'preview_ready', 'ready', 'failed') AND expires_at <= ?",
                (t,),
            ).fetchall()
            for row in rows:
                if row["status"] == "queued":
                    _refund(db, row["id"])
                paths.extend([row["result_path"], row["preview_path"]])
                paths.extend(_drop_upload(db, row["upload_id"]))
                db.execute(
                    "UPDATE orders SET status = 'expired', inputs_text = NULL, rewrite = NULL, result_path = NULL, "
                    "preview_path = NULL, updated_at = ? WHERE id = ?",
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
            for row in db.execute("SELECT id FROM orders WHERE status = 'processing'").fetchall():
                _refund(db, row["id"])
            db.execute(
                "UPDATE orders SET status = 'failed', failure_code = 'interrupted', report = ?, updated_at = ? "
                "WHERE status = 'processing'",
                (report, now()),
            )

    # Trabalho

    def claim_next(self) -> dict[str, Any] | None:
        with self.read() as db:
            if db.execute("SELECT 1 FROM orders WHERE status = 'queued' LIMIT 1").fetchone() is None:
                return None
        with self.tx() as db:
            row = db.execute(
                "SELECT o.id, o.experience_slug, o.inputs_text, o.club, o.stage, o.preview_path, o.auto_approve, o.rewrite, u.path AS photo_path, "
                "u.mime AS photo_mime, "
                "(SELECT COUNT(*) FROM jobs j WHERE j.order_id = o.id AND j.stage = o.stage) AS attempts "
                "FROM orders o JOIN uploads u ON u.id = o.upload_id "
                "WHERE o.status = 'queued' ORDER BY o.created_at LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            db.execute("UPDATE orders SET status = 'processing', updated_at = ? WHERE id = ?", (now(), row["id"]))
            return dict(row)

    def finish_preview(self, order_id: str, *, data: bytes, report: str) -> None:
        path = self.results_dir / f"{order_id}-previa-{uuid.uuid4().hex}.png"
        path.write_bytes(data)
        with self.tx() as db:
            row = db.execute("SELECT status, preview_path FROM orders WHERE id = ?", (order_id,)).fetchone()
            saved = row is not None and row["status"] == "processing"
            if saved:
                db.execute(
                    "UPDATE orders SET status = 'preview_ready', preview_path = ?, preview_report = ?, "
                    "updated_at = ? WHERE id = ?",
                    (str(path), report, now(), order_id),
                )
        _remove([row["preview_path"] if saved else str(path)])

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

    def finish_failed(self, order_id: str, *, report: str, code: str = "generation_failed") -> None:
        with self.tx() as db:
            row = db.execute(
                "SELECT status FROM orders WHERE id = ?", (order_id,)
            ).fetchone()
            if row is None or row["status"] != "processing":  # apagado: já devolvido em delete_order
                return
            _refund(db, order_id)
            db.execute(
                "UPDATE orders SET status = 'failed', failure_code = ?, report = ?, updated_at = ? "
                "WHERE id = ? AND status = 'processing'",
                (code, report, now(), order_id),
            )
