"""Contrato único entre o harness e os workers de GPU.

Cada worker recebe um WorkerRequest e devolve um WorkerResponse. O harness
converte a resposta em Report, que vira report.json ao lado do arquivo gerado.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Kind = Literal["image", "video", "audio", "lipsync"]
AssetRole = Literal[
    "person", "scene", "outfit", "start_frame", "driving_video", "base_video", "voice", "speech"
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Asset(Strict):
    role: AssetRole
    mime: str
    data: bytes
    # Identificador do registro de consentimento ou licença. Obrigatório: sem
    # proveniência, o material não entra no pipeline.
    provenance_id: str = Field(min_length=1)


class WorkerRequest(Strict):
    job_id: str
    kind: Kind
    prompt: str = ""
    assets: list[Asset] = []
    seed: int = 0
    params: dict[str, Any] = {}


class Timings(Strict):
    """Segundos medidos dentro do worker."""

    load_s: float = 0.0  # zero quando o contêiner já estava quente
    preprocess_s: float = 0.0
    inference_s: float = 0.0
    postprocess_s: float = 0.0

    @property
    def total_s(self) -> float:
        return self.load_s + self.preprocess_s + self.inference_s + self.postprocess_s


class WorkerResponse(Strict):
    job_id: str
    status: Literal["ok", "error"]
    model_id: str
    model_revision: str
    gpu: str
    cold_start: bool
    timings: Timings
    peak_vram_gb: float | None = None
    mime: str | None = None
    data: bytes | None = None
    width: int | None = None  # só o vídeo informa; a imagem é medida por quem recebe
    height: int | None = None
    error: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> "WorkerResponse":
        if self.status == "ok" and (not self.data or not self.mime):
            raise ValueError("status ok exige data e mime")
        if self.status == "error" and not self.error:
            raise ValueError("status error exige error")
        return self


class Report(Strict):
    job_id: str
    kind: Kind
    status: Literal["ok", "error"]
    model_id: str
    model_revision: str
    gpu: str
    seed: int
    cold_start: bool
    timings: Timings
    wall_s: float
    peak_vram_gb: float | None
    # Estimativa a partir dos tempos medidos no worker. Não inclui boot do
    # contêiner nem janela ociosa; a fatura do provedor é a fonte final.
    estimated_cost_usd: float | None
    provenance_ids: list[str]
    ai_generated: Literal[True] = True
    approved: bool | None = None  # preenchido pela revisão
    output_file: str | None = None
    error: str | None = None


def cost_per_approved(reports: list[Report]) -> float | None:
    """Custo de todas as tentativas dividido pelos resultados aprovados.

    Devolve None sem aprovados ou se algum custo for desconhecido: omitir uma
    tentativa sem preço faria o número parecer menor do que é.
    """
    approved = sum(r.approved is True for r in reports)
    costs = [r.estimated_cost_usd for r in reports]
    if not approved or any(c is None for c in costs):
        return None
    return sum(costs) / approved
