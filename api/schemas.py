"""Modelos públicos da API. JSON em camelCase, igual aos tipos do contrato do frontend."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Media(CamelModel):
    url: str
    mime: str
    width: int
    height: int
    duration_ms: int | None = None
    poster_url: str | None = None
    alt: str


class PhotoInput(CamelModel):
    kind: Literal["photo"] = "photo"
    key: str
    label: str
    accepted_mimes: list[str]
    max_bytes: int
    min_side: int


class TextInput(CamelModel):
    kind: Literal["text"] = "text"
    key: str
    label: str
    max_length: int


class Output(CamelModel):
    aspect_ratio: Literal["9:16", "4:5", "3:4"]
    has_audio: bool


class Experience(CamelModel):
    id: str
    slug: str
    title: str
    description: str
    type: Literal["image", "video", "message"]
    category: Literal["fotos", "videos", "mensagens", "comemoracoes", "uniformes", "estadios", "momentos"]
    availability: Literal["available", "coming_soon"]
    preview: Media | None = None  # o MVP ainda não tem prévia; o campo some da resposta
    preview_source: Literal["concept", "engine"]
    inputs: list[PhotoInput | TextInput]
    output: Output


class IntentIn(CamelModel):
    text: str = Field(max_length=1000)


class IntentSuggestion(CamelModel):
    experience_slug: str
    prefilled: dict[str, str]
    note: str | None = None


class OrderIn(CamelModel):
    experience_slug: str
    inputs: dict[str, str] = Field(default_factory=dict)
    upload_id: str
    accepted_terms_version: str
    consent: Literal["photo_is_mine_adult"]  # a caixa marcada no estúdio: foto própria, maior de 18
    auto_approve: bool = False  # o servidor anima a imagem assim que ela fica pronta, sem esperar o navegador


class WalletIn(CamelModel):
    purchase_id: str = Field(min_length=8, max_length=200)
    credits: int = Field(ge=0, le=100)
    clips: list[str] | None = None  # reações compradas; None libera a biblioteca inteira
    photo_credits: int = Field(default=0, ge=0, le=100)  # só servem para foto


class RenewIn(CamelModel):
    purchase_id: str = Field(min_length=8, max_length=200)
    period_id: str = Field(min_length=8, max_length=200)  # id da cobrança; repetida não soma
    credits: int = Field(ge=0, le=100)


class RevokeIn(CamelModel):
    purchase_id: str = Field(min_length=8, max_length=200)


class WalletOut(CamelModel):
    credits: int
    photo_credits: int = 0
    previews_left: int
    subscription_id: str | None = None  # permite gerenciar e cancelar
    clips: list[str] | None = None  # ausente = biblioteca inteira
    wallet_token: str | None = None  # só na concessão


class ResultOut(CamelModel):
    media: Media
    download_url: str
    available_until: str
    ai_generated: Literal[True] = True


class FailureOut(CamelModel):
    code: str
    can_retry: bool


class OrderOut(CamelModel):
    id: str
    experience_slug: str
    status: str
    created_at: str
    updated_at: str
    result: ResultOut | None = None
    failure: FailureOut | None = None
    preview_url: str | None = None  # prévia à espera de aprovação
    previews_remaining: int | None = None


class OrderCreated(CamelModel):
    order: OrderOut
    access_token: str | None = None  # ausente em repetição de Idempotency-Key
