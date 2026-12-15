"""Gravação de documentos em pastas padronizadas: cliente / ano / mês / tipo."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from .base import MESES, partes

EXTENSOES_PERMITIDAS = {".pdf", ".png", ".jpg", ".jpeg", ".xml", ".ofx", ".csv", ".xlsx", ".xls", ".txt"}
TAMANHO_MAXIMO = 20 * 1024 * 1024  # 20 MB


def slug(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^A-Za-z0-9.]+", "-", texto).strip("-.").lower()
    return texto or "arquivo"


def pasta_do_documento(base: Path, cliente_id: int, cliente_nome: str, comp: str, tipo: str) -> Path:
    ano, mes = partes(comp)
    mes_pasta = f"{mes:02d}-{slug(MESES[mes - 1]).capitalize()}"
    return base / f"{cliente_id:04d}-{slug(cliente_nome)}" / str(ano) / mes_pasta / tipo


def nome_seguro(nome_original: str) -> str:
    p = Path(nome_original)
    return f"{slug(p.stem)}{p.suffix.lower()}"


def validar(nome_original: str, tamanho: int) -> str | None:
    """Devolve a mensagem de erro, ou None se o arquivo pode ser aceito."""
    if Path(nome_original).suffix.lower() not in EXTENSOES_PERMITIDAS:
        return f"Tipo de arquivo não aceito: {nome_original}"
    if tamanho > TAMANHO_MAXIMO:
        return f"Arquivo maior que 20 MB: {nome_original}"
    return None


def salvar(base: Path, cliente_id: int, cliente_nome: str, comp: str, tipo: str,
           nome_original: str, conteudo: bytes) -> Path:
    pasta = pasta_do_documento(base, cliente_id, cliente_nome, comp, tipo)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / nome_seguro(nome_original)
    n = 2
    while destino.exists():
        destino = pasta / f"{Path(nome_seguro(nome_original)).stem}-{n}{destino.suffix}"
        n += 1
    destino.write_bytes(conteudo)
    return destino
