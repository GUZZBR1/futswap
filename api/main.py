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
from pillow_heif import register_heif_opener

from api import catalog, engine, library, moderation, pedido
from api.schemas import (
    Experience,
    FailureOut,
    IntentIn,
    IntentSuggestion,
    Media,
    OrderCreated,
    OrderIn,
    OrderOut,
    RenewIn,
    ResultOut,
    RevokeIn,
    WalletIn,
    WalletOut,
)
from api.store import Store, later, now
from harness.contracts import Asset
from harness.run import build_report, load_prices

logger = logging.getLogger(__name__)

register_heif_opener()  # fotos de iPhone em HEIC abrem como as outras

TERMS_VERSION = "2026-12-24"  # a versão publicada em /termos e /privacidade
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_ATTEMPTS = 3  # tentativa inicial e até duas novas
UPLOAD_FORMATS = {"JPEG": ("image/jpeg", ".jpg"), "PNG": ("image/png", ".png"), "WEBP": ("image/webp", ".webp")}
# O worker recusa a foto com "recusado:<motivo>"; o cliente vê o código e outra tentativa com a mesma foto não adianta.
REFUSALS = {"menor": "photo_minor", "sem_rosto": "photo_no_face", "impropria": "unsafe_result"}
FINAL_FAILURES = {"photo_minor", "photo_no_face"}

router = APIRouter(prefix="/v1")


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    max_daily_jobs: int
    cookie_secure: bool
    require_credits: bool = True
    workers: int = 1  # pedidos gerados ao mesmo tempo
    grant_key: str = ""  # segredo que o servidor do site usa para conceder créditos após o pagamento


def settings_from_env() -> Settings:
    return Settings(
        data_dir=Path(os.environ.get("VIRAL_DATA_DIR", "artifacts/api")),
        max_daily_jobs=int(os.environ.get("VIRAL_MAX_DAILY_JOBS", "50")),
        cookie_secure=os.environ.get("VIRAL_COOKIE_SECURE", "1") != "0",
        require_credits=os.environ.get("VIRAL_REQUIRE_CREDITS", "1") != "0",
        workers=int(os.environ.get("VIRAL_WORKERS", "3")),
        grant_key=os.environ.get("VIRAL_GRANT_KEY", ""),
    )


class Worker(threading.Thread):
    """Uma thread por processo: processa um pedido por vez, na ordem da fila."""

    def __init__(self, store: Store, max_daily: int) -> None:
        super().__init__(name="viral-worker", daemon=True)
        self.store = store
        self.max_daily = max_daily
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
        """Qualquer falha, na geração ou ao gravar, marca o pedido como falho e devolve o crédito."""
        try:
            self._generate(job)
        except Exception as exc:
            logger.exception("geração falhou no pedido %s", job["id"])
            self.store.finish_failed(job["id"], report=json.dumps({"error": f"{type(exc).__name__}: {exc}"}))

    def _generate(self, job: dict[str, Any]) -> None:
        order_id = job["id"]
        started = time.perf_counter()
        person = Asset(
            role="person",
            mime=job["photo_mime"],
            data=Path(job["photo_path"]).read_bytes(),
            provenance_id=order_id,
        )
        slug, text = job["experience_slug"], job["inputs_text"]
        extra = pedido.Pedido(*json.loads(job["rewrite"])) if job["rewrite"] else None
        if extra or engine.mode() != "fake":  # o texto cru do cliente nunca chega ao modelo real
            text = extra.image if extra else None
        if job["stage"] == "preview":
            req = catalog.build_preview_request(order_id, slug, text, person, job.get("club"))
            req.seed = job["attempts"] - 1  # cada nova prévia sai diferente
        else:
            if job["preview_path"]:  # anima a imagem que o cliente aprovou, não a selfie
                person = Asset(
                    role="person", mime="image/png", data=Path(job["preview_path"]).read_bytes(),
                    provenance_id=order_id,
                )
            req = catalog.build_request(order_id, slug, text, person, motion=extra and extra.motion)
        resp = engine.generate(req)
        report = build_report(req, resp, time.perf_counter() - started, load_prices()).model_dump_json()
        if resp.status != "ok" or resp.data is None or resp.mime is None:
            reason = (resp.error or "").removeprefix("recusado:")
            self.store.finish_failed(order_id, report=report, code=REFUSALS.get(reason, "generation_failed"))
            return
        if resp.mime.startswith("image/"):
            Image.open(io.BytesIO(resp.data)).verify()  # bytes que não abrem não podem virar resultado
        if job["stage"] == "preview":
            self.store.finish_preview(order_id, data=resp.data, report=report)
            if job["auto_approve"]:
                # recusa (cota do dia, fila cheia) deixa o pedido em preview_ready e o cliente tenta de novo
                reason = self.store.approve(
                    order_id, day=now()[:10], max_daily=self.max_daily, max_attempts=MAX_ATTEMPTS
                )
                if reason:
                    logger.warning("pedido %s ficou na imagem: %s", order_id, reason)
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
    workers = [Worker(store, settings.max_daily_jobs) for _ in range(settings.workers)]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine.mode()  # valor inválido impede o início
        store.init()
        store.interrupt_processing(json.dumps({"error": "interrompido antes de terminar"}))
        for worker in workers:
            worker.start()
        try:
            yield
        finally:
            for worker in workers:
                worker.stop_event.set()
            for worker in workers:
                worker.stop()

    app = FastAPI(title="Viral API", version="0.1.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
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


# Biblioteca de reações prontas

@router.get("/library")
def list_library() -> list[dict[str, Any]]:
    return [{**clip, "ready": library.published_file(clip["id"], "video") is not None} for clip in library.catalog()]


def _clip_file(clip_id: str, kind: str, media_type: str, cache: str = "public, max-age=86400") -> FileResponse:
    path = library.published_file(clip_id, kind)
    if path is None:
        raise HTTPException(404, "Clipe não encontrado.")
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": cache})


@router.get("/library/{clip_id}/preview")
def read_clip_preview(clip_id: str) -> FileResponse:
    return _clip_file(clip_id, "preview", "video/mp4")


@router.get("/library/{clip_id}/poster")
def read_clip_poster(clip_id: str) -> FileResponse:
    return _clip_file(clip_id, "poster", "image/jpeg")


@router.get("/library/{clip_id}/video")
def read_clip(clip_id: str, request: Request) -> FileResponse:
    """O arquivo cheio exige ter comprado esta reação ou um passe; não gasta crédito."""
    wallet_id = _wallet_id(request)
    clips = request.app.state.store.get_wallet(wallet_id)["clips"] if wallet_id else None
    if clips is not None and clip_id not in clips:
        raise HTTPException(402, "Compre esta reação para baixar.")
    return _clip_file(clip_id, "video", "video/mp4", cache="private, no-store")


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
        raise HTTPException(422, "Arquivo não é uma imagem JPEG, PNG, WebP ou HEIC.")
    if img.format not in (*UPLOAD_FORMATS, "HEIF"):
        raise HTTPException(422, "Arquivo não é uma imagem JPEG, PNG, WebP ou HEIC.")
    if img.width * img.height > MAX_PIXELS:
        raise HTTPException(413, "Imagem com resolução demais.")
    try:
        img.load()
    except Exception:
        raise HTTPException(422, "Imagem corrompida.")
    fmt = "JPEG" if img.format == "HEIF" else img.format
    rgb = ImageOps.exif_transpose(img).convert("RGB")
    out = io.BytesIO()
    rgb.save(out, format=fmt, **({"quality": 95} if fmt == "JPEG" else {}))
    return out.getvalue(), fmt, rgb.width, rgb.height


@router.post("/uploads", status_code=201)
def create_upload(request: Request, file: UploadFile = File(...)) -> dict[str, str]:
    wallet_id = _wallet_id(request)  # só quem comprou grava no disco
    data = _read_limited(file.file, MAX_UPLOAD_BYTES)
    clean, fmt, width, height = _clean_photo(data)
    mime, ext = UPLOAD_FORMATS[fmt]
    upload_id = request.app.state.store.add_upload(
        clean, mime=mime, ext=ext, width=width, height=height, wallet_id=wallet_id,
    )
    return {"uploadId": upload_id}


# Créditos

def _wallet_id(request: Request) -> str | None:
    """Carteira do cabeçalho X-Wallet-Token. None quando a cobrança está desligada."""
    if not request.app.state.settings.require_credits:
        return None
    token = request.headers.get("x-wallet-token", "")
    wallet_id = _hash_token(token)
    if not token or request.app.state.store.get_wallet(wallet_id) is None:
        raise HTTPException(402, "Compre um pacote de créditos para criar.")
    return wallet_id


def _require_grant_key(request: Request, given: str) -> str:
    key = request.app.state.settings.grant_key
    if not key or not hmac.compare_digest(given.encode(), key.encode()):
        raise HTTPException(403, "Não autorizado.")
    return key


def _purchase_token(key: str, purchase_id: str) -> str:
    """Determinístico: webhook e retorno do pagamento recebem o mesmo token para a mesma compra."""
    return hmac.new(key.encode(), purchase_id.encode(), hashlib.sha256).hexdigest()


def _order_token(key: str, order_id: str) -> str:
    return hmac.new(key.encode(), f"pedido:{order_id}".encode(), hashlib.sha256).hexdigest()


def _wallet_out(wallet: dict[str, Any], token: str | None = None) -> WalletOut:
    purchase = wallet["purchase_id"]
    return WalletOut(
        credits=wallet["credits"], photo_credits=wallet["photo_credits"], previews_left=wallet["previews_left"],
        clips=wallet["clips"], subscription_id=purchase if purchase.startswith("sub_") else None, wallet_token=token,
    )


@router.post("/wallets", status_code=201, response_model=WalletOut, response_model_exclude_none=True)
def grant_wallet(body: WalletIn, request: Request, x_grant_key: str = Header(default="")) -> WalletOut:
    """Chamada só pelo servidor do site, depois de confirmar o pagamento."""
    key = _require_grant_key(request, x_grant_key)
    if any(clip not in library.TEMPLATES for clip in body.clips or []):
        raise HTTPException(422, "Reação desconhecida.")
    token = _purchase_token(key, body.purchase_id)
    store: Store = request.app.state.store
    store.grant_wallet(_hash_token(token), body.purchase_id, body.credits, body.clips, body.photo_credits)
    return _wallet_out(store.get_wallet(_hash_token(token)), token)


@router.post("/wallets/renew", status_code=204)
def renew_wallet(body: RenewIn, request: Request, x_grant_key: str = Header(default="")) -> Response:
    _require_grant_key(request, x_grant_key)
    if not request.app.state.store.renew_wallet(body.purchase_id, body.period_id, body.credits):
        raise HTTPException(404, "Compra desconhecida.")
    return Response(status_code=204)


@router.post("/wallets/revoke", status_code=204)
def revoke_wallet(body: RevokeIn, request: Request, x_grant_key: str = Header(default="")) -> Response:
    key = _require_grant_key(request, x_grant_key)
    token = _purchase_token(key, body.purchase_id)
    request.app.state.store.revoke_wallet(_hash_token(token), body.purchase_id)
    return Response(status_code=204)


@router.get("/wallets/me", response_model=WalletOut, response_model_exclude_none=True)
def read_wallet(request: Request) -> WalletOut:
    wallet_id = _wallet_id(request)
    if wallet_id is None:
        raise HTTPException(404, "Créditos desligados neste servidor.")
    return _wallet_out(request.app.state.store.get_wallet(wallet_id))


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
        failure = FailureOut(code=row["failure_code"], can_retry=row["attempts"] < MAX_ATTEMPTS and row["failure_code"] not in FINAL_FAILURES)
    preview_url, remaining = None, None
    if row["status"] == "preview_ready":
        preview_url = f"/v1/orders/{row['id']}/preview"
        remaining = max(MAX_ATTEMPTS - row["attempts"], 0)
    return OrderOut(
        preview_url=preview_url, previews_remaining=remaining,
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
        if replay["request_hash"] != fingerprint or replay["wallet_id"] != _wallet_id(request):
            raise HTTPException(409, "Chave de idempotência já usada com outro pedido.")
        response.status_code = 200
        # a resposta do primeiro envio pode ter se perdido: a mesma carteira recebe o mesmo token
        token = _order_token(settings.grant_key, replay["id"]) if replay["wallet_id"] and settings.grant_key else ""
        same = hmac.compare_digest(_hash_token(token), replay["token_hash"])
        return {"order": _order_out(replay), **({"accessToken": token} if same else {})}

    experience = catalog.EXPERIENCES.get(body.experience_slug)
    if experience is None:
        raise HTTPException(404, "Experiência não encontrada.")
    if experience.availability != "available":
        raise HTTPException(422, "Experiência ainda não disponível.")
    if body.accepted_terms_version != TERMS_VERSION:
        raise HTTPException(422, "Versão do termo desatualizada; recarregue a página.")
    if set(body.inputs) - {"text", "club"}:
        raise HTTPException(422, "Entrada desconhecida no pedido.")
    club = body.inputs.get("club") or None
    if club is not None and club not in catalog.CLUB_SHIRTS:
        raise HTTPException(422, "Time desconhecido.")
    if len(text) > catalog.MAX_TEXT:
        raise HTTPException(422, f"Texto com mais de {catalog.MAX_TEXT} caracteres.")
    if text and moderation.is_blocked(text):
        raise HTTPException(422, "Texto não permitido. Reescreva o pedido sem esse conteúdo.")

    upload = store.get_upload(body.upload_id)
    if upload is None or upload["expires_at"] <= now():
        raise HTTPException(422, "Foto não encontrada ou expirada. Envie a foto de novo.")
    if min(upload["width"], upload["height"]) < catalog.PHOTO_MIN_SIDE:
        raise HTTPException(422, f"A foto precisa ter lado menor de pelo menos {catalog.PHOTO_MIN_SIDE} px.")

    wallet_id = _wallet_id(request)
    if upload["wallet_id"] and upload["wallet_id"] != wallet_id:
        raise HTTPException(422, "Foto não encontrada ou expirada. Envie a foto de novo.")
    try:
        rewrite = pedido.reescreve(catalog.build_prompt(body.experience_slug, None), text or None)
    except pedido.Recusado:
        raise HTTPException(422, "Não geramos isso. Tire dos detalhes nudez, violência, crianças e pessoas famosas.")
    except pedido.Indisponivel:
        raise HTTPException(503, "Não conseguimos conferir os detalhes agora. Tente de novo ou envie sem eles.")
    stage = "preview" if experience.type == "video" else "final"
    order_id = uuid.uuid4().hex
    token = _order_token(settings.grant_key, order_id) if settings.grant_key else secrets.token_urlsafe(32)
    t = now()
    reason = store.create_order(
        {
            "id": order_id, "idempotency_key": idempotency_key, "request_hash": fingerprint,
            "experience_slug": body.experience_slug, "status": "queued", "inputs_text": text or None,
            "upload_id": body.upload_id, "terms_version": body.accepted_terms_version,
            "accepted_at": t, "consent": body.consent, "club": club, "photo_sha256": upload["sha256"], "token_hash": _hash_token(token),
            "created_at": t, "updated_at": t, "expires_at": later(t),
            "wallet_id": wallet_id, "stage": stage, "photo": int(experience.type != "video"),
            "auto_approve": int(body.auto_approve), "rewrite": json.dumps(rewrite) if rewrite else None,
        },
        day=t[:10],
        max_daily=settings.max_daily_jobs,
    )
    if reason in ("no_credits", "no_previews"):
        raise HTTPException(402, RETRY_MESSAGES[reason][1])
    if reason in ("wallet_busy", "wallet_daily_limit"):
        raise HTTPException(429, RETRY_MESSAGES[reason][1])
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
    if not Path(row["result_path"]).is_file():
        raise HTTPException(404, "Arquivo não encontrado.")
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
    "wallet_busy": (429, "Você já tem gerações em andamento. Espere uma terminar."),
    "wallet_daily_limit": (429, "Você atingiu o limite de gerações de hoje. Tente amanhã."),
    "queue_full": (429, "Fila cheia. Tente de novo em alguns minutos."),
    "not_preview_ready": (409, "Não há prévia esperando aprovação."),
    "no_credits": (402, "Seus créditos acabaram."),
    "no_previews": (402, "Você usou todas as prévias do seu pacote."),
}


def _requeue(order_id: str, request: Request, action: str) -> OrderOut:
    _authorized_order(request, order_id)
    store: Store = request.app.state.store
    reason = getattr(store, action)(
        order_id,
        day=now()[:10],
        max_daily=request.app.state.settings.max_daily_jobs,
        max_attempts=MAX_ATTEMPTS,
    )
    if reason:
        status, message = RETRY_MESSAGES[reason]
        raise HTTPException(status, message)
    return _order_out(store.get_order(order_id))


@router.post("/orders/{order_id}/retry", response_model=OrderOut, response_model_exclude_none=True)
def retry_order(order_id: str, request: Request) -> OrderOut:
    return _requeue(order_id, request, "retry")


@router.get("/orders/{order_id}/preview")
def read_preview(order_id: str, request: Request) -> FileResponse:
    row = _authorized_order(request, order_id)
    if row["status"] != "preview_ready" or not row["preview_path"]:
        raise HTTPException(409, "Prévia ainda não disponível.")
    if not Path(row["preview_path"]).is_file():
        raise HTTPException(404, "Arquivo não encontrado.")
    return FileResponse(row["preview_path"], media_type="image/png", headers={"Cache-Control": "no-store"})


@router.post("/orders/{order_id}/preview", response_model=OrderOut, response_model_exclude_none=True)
def another_preview(order_id: str, request: Request) -> OrderOut:
    return _requeue(order_id, request, "new_preview")


@router.post("/orders/{order_id}/approve", response_model=OrderOut, response_model_exclude_none=True)
def approve_order(order_id: str, request: Request) -> OrderOut:
    return _requeue(order_id, request, "approve")


@router.delete("/orders/{order_id}", status_code=204)
def delete_order(order_id: str, request: Request) -> Response:
    _authorized_order(request, order_id)
    request.app.state.store.delete_order(order_id)
    response = Response(status_code=204)
    response.delete_cookie(_cookie_name(order_id), path="/")
    return response


app = create_app()
