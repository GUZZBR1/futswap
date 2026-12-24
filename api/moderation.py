"""Recusa mínima, antes de gerar: lista de termos sobre o texto normalizado.

É o mínimo. Não analisa a foto e não substitui moderação humana ou de modelo.
"""

import re
import unicodedata

TERMS = {
    # nudez
    # "pelada" sozinha fica de fora: em futebol, é jogo entre amigos.
    "nudez", "nu", "nua", "pelado", "sem roupa", "mulher pelada", "menina pelada",
    # conteúdo sexual
    "sexo", "sexual", "porno", "pornografia", "transar", "boquete",
    # violência explícita
    "esquartejar", "decapitar", "esfolar", "estuprar", "estupro", "tortura", "torturar", "mutilar",
    # ódio
    "nazista", "nazismo", "neonazista", "supremacista", "genocidio",
}
PATTERNS = [re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])") for term in TERMS]


def normalize(text: str) -> str:
    """Minúsculas, sem acento e com espaços simples."""
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(plain.lower().split())


def is_blocked(text: str) -> bool:
    norm = normalize(text)
    return any(pattern.search(norm) for pattern in PATTERNS)
