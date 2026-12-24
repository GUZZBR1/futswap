"""Rotas HTTP (prefixo /v1) e thread de trabalho que processa os pedidos."""

import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import threading
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO

from fastapi import (
    APIRouter,
    FastAPI,
    File,
    Header,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import FileResponse
from PIL import Image, ImageOps

from api import catalog, engine, moderation
from api.schemas import (
    Experience,
    FailureOut,
    IntentIn,
    IntentSuggestion,
    Media,
    OrderCreated,
    OrderIn,
    OrderOut,
    ResultOut,
)
from api.store import Store, later, now
from harness.contracts import Asset
from harness.run import build_report, load_prices

logger = logging.getLogger(__name__)

TERMS_VERSION = "2026-12-23"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_ATTEMPTS = 3  # tentativa inicial e até duas novas
UPLOAD_FORMATS = {"JPEG": ("image/jpeg", ".jpg"), "PNG": ("image/png", ".png"), "WEBP": ("image/webp", ".webp")}

router = APIRouter(prefix="/v1")


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    max_daily_jobs: int
    cookie_secure: bool


def settings_from_env() -> Settings:
    return Settings(
        data_dir=Path(os.environ.get("VIRAL_DATA_DIR", "artifacts/api")),
        max_daily_jobs=int(os.environ.get("VIRAL_MAX_DAILY_JOBS", "50")),
        cookie_secure=os.environ.get("VIRAL_COOKIE_SECURE", "1") != "0",
    )


class Worker(threading.Thread):
    """Uma thread por processo: processa um pedido por vez, na ordem da fila."""

    def __init__(self, store: Store) -> None:
        super().__init__(name="viral-worker", daemon=True)
        self.store = store
        self.stop_event = threading.Event()

    def run(self) -> None:
        while not self.stop_event.is_set():
            try:
                self.store.expire_due()
                job = self.store.claim_next()
                if job is None:
                    self.stop_event.wait(0.5)
                    continue
                self.process(job)
            except Exception:
                logger.exception("falha na thread de trabalho")
                self.stop_event.wait(1)

    def stop(self) -> None:
        self.stop_event.set()
        self.join(timeout=2)

    def process(self, job: dict[str, Any]) -> None:
        order_id = job["id"]
        started = time.perf_counter()
        try:
            person = Asset(
                role="person",
                mime=job["photo_mime"],
                data=Path(job["photo_path"]).read_bytes(),
                provenance_id=order_id,
            )
            req = catalog.build_request(order_id, job["experience_slug"], job["inputs_text"], person)
            resp = engine.generate(req)
        except Exception as exc:
            logger.exception("geração falhou no pedido %s", order_id)
            self.store.finish_failed(order_id, report=json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
            return

        report = build_report(req, resp, time.perf_counter() - started, load_prices()).model_dump_json()
        if resp.status != "ok" or resp.data is None or resp.mime is None:
            self.store.finish_failed(order_id, report=report)
            return
        if req.kind == "image":
            width, height = Image.open(io.BytesIO(resp.data)).size
        elif resp.width and resp.height:
            width, height = resp.width, resp.height
        else:
            logger.error("worker de vídeo não informou as dimensões no pedido %s", order_id)
            self.store.finish_failed(order_id, report=report)
            return
        self.store.finish_ready(
            order_id, data=resp.data, mime=resp.mime, width=width, height=height, report=report,
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or settings_from_env()
    store = Store(settings.data_dir)
    worker = Worker(store)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine.mode()  # valor inválido impede o início
        store.init()
        store.interrupt_processing(json.dumps({"error": "interrompido antes de terminar"}))
        worker.start()
        try:
            yield
        finally:
            worker.stop()

    app = FastAPI(title="Viral API", version="0.1.0", lifespan=lifespan)
    app.state.store = store
    app.state.settings = settings
    app.include_router(router)
    return app


# Experiências

@router.get("/experiences", response_model=list[Experience], response_model_exclude_none=True)
def list_experiences() -> list[Experience]:
    return list(catalog.EXPERIENCES.values())


@router.get("/experiences/{slug}", response_model=Experience, response_model_exclude_none=True)
def get_experience(slug: str) -> Experience:
    experience = catalog.EXPERIENCES.get(slug)
    if experience is None:
        raise HTTPException(404, "Experiência não encontrada.")
    return experience


# Intenção

@router.post("/intents", response_model=list[IntentSuggestion], response_model_exclude_none=True)
def create_intents(body: IntentIn) -> list[IntentSuggestion]:
    words = set(re.findall(r"[a-z0-9]+", moderation.normalize(body.text)))
    suggestions = []
    for slug, template in catalog.TEMPLATES.items():
        experience = template.experience
        if experience.availability == "available" and words & template.keywords:
            has_text = any(i.kind == "text" for i in experience.inputs)
            suggestions.append(IntentSuggestion(
                experience_slug=slug, prefilled={"text": body.text} if has_text else {},
            ))
    return suggestions[:3]


# Uploads

def _read_limited(stream: BinaryIO, limit: int) -> bytes:
    buf = bytearray()
    while chunk := stream.read(64 * 1024):
        buf += chunk
        if len(buf) > limit:
            raise HTTPException(413, "Arquivo maior que 10 MB.")
    return bytes(buf)


def _clean_photo(data: bytes) -> tuple[bytes, str, int, int]:
    """Valida pelo conteúdo, aplica a rotação EXIF e regrava sem metadados."""
    try:
        img = Image.open(io.BytesIO(data))
    except Image.DecompressionBombError:
        raise HTTPException(413, "Imagem com resolução demais.")
    except Exception:  # Pillow não reconhece o conteúdo
        raise HTTPException(422, "Arquivo não é uma imagem JPEG, PNG ou WebP.")
    if img.format not in UPLOAD_FORMATS:
        raise HTTPException(422, "Arquivo não é uma imagem JPEG, PNG ou WebP.")
    if img.width * img.height > MAX_PIXELS:
        raise HTTPException(413, "Imagem com resolução demais.")
    try:
        img.load()
    except Exception:
        raise HTTPException(422, "Imagem corrompida.")
    fmt = img.format
    rgb = ImageOps.exif_transpose(img).convert("RGB")
    out = io.BytesIO()
    rgb.save(out, format=fmt, **({"quality": 95} if fmt == "JPEG" else {}))
    return out.getvalue(), fmt, rgb.width, rgb.height


@router.post("/uploads", status_code=201)
def create_upload(request: Request, file: UploadFile = File(...)) -> dict[str, str]:
    data = _read_limited(file.file, MAX_UPLOAD_BYTES)
    clean, fmt, width, height = _clean_photo(data)
    mime, ext = UPLOAD_FORMATS[fmt]
    upload_id = request.app.state.store.add_upload(clean, mime=mime, ext=ext, width=width, height=height)
    return {"uploadId": upload_id}


# Pedidos

def _cookie_name(order_id: str) -> str:
    return f"viral_order_{order_id}"


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _order_out(row: dict[str, Any]) -> OrderOut:
    result = None
    if row["status"] == "ready":
        url = f"/v1/orders/{row['id']}/result"
        result = ResultOut(
            media=Media(
                url=url, mime=row["result_mime"], width=row["result_width"], height=row["result_height"],
                alt="Vídeo gerado por IA" if row["result_mime"].startswith("video/") else "Imagem gerada por IA",
            ),
            download_url=url,
            available_until=row["expires_at"],
        )
    failure = None
    if row["status"] == "failed":
        failure = FailureOut(code=row["failure_code"], can_retry=row["attempts"] < MAX_ATTEMPTS)
    return OrderOut(
        id=row["id"], experience_slug=row["experience_slug"], status=row["status"],
        created_at=row["created_at"], updated_at=row["updated_at"], result=result, failure=failure,
    )


def _authorized_order(request: Request, order_id: str) -> dict[str, Any]:
    """Token em Authorization: Bearer ou no cookie do pedido. Token errado e pedido inexistente dão o mesmo 404."""
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
    else:
        token = request.cookies.get(_cookie_name(order_id), "")
    row = request.app.state.store.get_order(order_id)
    if row is None or not token or not hmac.compare_digest(row["token_hash"], _hash_token(token)):
        raise HTTPException(404, "Pedido não encontrado.")
    return row


@router.post("/orders", status_code=201, response_model=OrderCreated, response_model_exclude_none=True)
def create_order(
    body: OrderIn,
    request: Request,
    response: Response,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> dict[str, Any]:
    store: Store = request.app.state.store
    settings: Settings = request.app.state.settings
    text = (body.inputs.get("text") or "").strip()
    fingerprint = hashlib.sha256(json.dumps(body.model_dump(), sort_keys=True).encode()).hexdigest()

    replay = store.get_order_by_key(idempotency_key)
    if replay is not None:
        if replay["request_hash"] != fingerprint:
            raise HTTPException(409, "Chave de idempotência já usada com outro pedido.")
        response.status_code = 200
        return {"order": _order_out(replay)}

    experience = catalog.EXPERIENCES.get(body.experience_slug)
    if experience is None:
        raise HTTPException(404, "Experiência não encontrada.")
    if experience.availability != "available":
        raise HTTPException(422, "Experiência ainda não disponível.")
    if body.accepted_terms_version != TERMS_VERSION:
        raise HTTPException(422, "Versão do termo desatualizada; recarregue a página.")
    if set(body.inputs) - {"text"}:
        raise HTTPException(422, "Entrada desconhecida no pedido.")
    if len(text) > catalog.MAX_TEXT:
        raise HTTPException(422, f"Texto com mais de {catalog.MAX_TEXT} caracteres.")
    if text and moderation.is_blocked(text):
        raise HTTPException(422, "Texto não permitido. Reescreva o pedido sem esse conteúdo.")

    upload = store.get_upload(body.upload_id)
    if upload is None or upload["expires_at"] <= now():
        raise HTTPException(422, "Foto não encontrada ou expirada. Envie a foto de novo.")
    if min(upload["width"], upload["height"]) < catalog.PHOTO_MIN_SIDE:
        raise HTTPException(422, f"A foto precisa ter lado menor de pelo menos {catalog.PHOTO_MIN_SIDE} px.")

    order_id = uuid.uuid4().hex
    token = secrets.token_urlsafe(32)
    t = now()
    reason = store.create_order(
        {
            "id": order_id, "idempotency_key": idempotency_key, "request_hash": fingerprint,
            "experience_slug": body.experience_slug, "status": "queued", "inputs_text": text or None,
            "upload_id": body.upload_id, "terms_version": body.accepted_terms_version,
            "accepted_at": t, "photo_sha256": upload["sha256"], "token_hash": _hash_token(token),
            "created_at": t, "updated_at": t, "expires_at": later(t),
        },
        day=t[:10],
        max_daily=settings.max_daily_jobs,
    )
    if reason == "daily_limit":
        raise HTTPException(429, "Limite diário de gerações atingido. Tente amanhã.")
    if reason == "queue_full":
        raise HTTPException(429, "Fila cheia. Tente de novo em alguns minutos.")
    if reason == "upload_unavailable":
        raise HTTPException(422, "Foto já usada ou expirada. Envie a foto de novo.")
    if reason == "duplicate":
        raise HTTPException(409, "Pedido repetido em andamento. Consulte a chave de idempotência.")

    response.set_cookie(
        _cookie_name(order_id), token, httponly=True, samesite="lax",
        secure=settings.cookie_secure, path="/",
    )
    return {"order": _order_out(store.get_order(order_id)), "accessToken": token}


@router.get("/orders/{order_id}", response_model=OrderOut, response_model_exclude_none=True)
def read_order(order_id: str, request: Request) -> OrderOut:
    return _order_out(_authorized_order(request, order_id))


@router.get("/orders/{order_id}/result")
def read_result(order_id: str, request: Request) -> FileResponse:
    row = _authorized_order(request, order_id)
    if row["status"] != "ready" or not row["result_path"]:
        raise HTTPException(409, "Resultado ainda não disponível.")
    return FileResponse(
        row["result_path"],
        media_type=row["result_mime"],
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex"},
    )


RETRY_MESSAGES = {
    "not_found": (404, "Pedido não encontrado."),
    "not_failed": (409, "Só é possível repetir um pedido com falha."),
    "no_retries_left": (409, "Limite de novas tentativas atingido."),
    "photo_missing": (409, "A foto expirou. Faça um novo pedido."),
    "daily_limit": (429, "Limite diário de gerações atingido. Tente amanhã."),
    "queue_full": (429, "Fila cheia. Tente de novo em alguns minutos."),
}


@router.post("/orders/{order_id}/retry", response_model=OrderOut, response_model_exclude_none=True)
def retry_order(order_id: str, request: Request) -> OrderOut:
    _authorized_order(request, order_id)
    store: Store = request.app.state.store
    reason = store.retry(
        order_id,
        day=now()[:10],
        max_daily=request.app.state.settings.max_daily_jobs,
        max_attempts=MAX_ATTEMPTS,
    )
    if reason:
        status, message = RETRY_MESSAGES[reason]
        raise HTTPException(status, message)
    return _order_out(store.get_order(order_id))


@router.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: str, request: Request) -> Response:
    _authorized_order(request, order_id)
    request.app.state.store.delete_order(order_id)
    response = Response(status_code=204)
    response.delete_cookie(_cookie_name(order_id), path="/")
    return response


app = create_app()
