"""Leitura de extratos bancários em CSV e OFX."""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime


def _valor(texto: str) -> float:
    t = texto.strip().replace("R$", "").replace(" ", "")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    return float(t)


def _data(texto: str) -> date:
    t = texto.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Data não reconhecida: {texto}")


def _decodificar(conteudo: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return conteudo.decode(enc)
        except UnicodeDecodeError:
            pass
    return conteudo.decode("utf-8", errors="replace")


def ler_csv(conteudo: bytes) -> list[dict]:
    """CSV com colunas data, descricao e valor (negativo = saída). Aceita ';' ou ','."""
    texto = _decodificar(conteudo)
    dialeto = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=";,\t")
    leitor = csv.DictReader(io.StringIO(texto), dialect=dialeto)
    mapa = {}
    for col in leitor.fieldnames or []:
        chave = col.strip().lower()
        if chave.startswith("data"):
            mapa["data"] = col
        elif chave.startswith("descri") or chave in ("historico", "histórico", "lancamento", "lançamento"):
            mapa["descricao"] = col
        elif chave.startswith("valor"):
            mapa["valor"] = col
    faltando = {"data", "descricao", "valor"} - set(mapa)
    if faltando:
        raise ValueError("O CSV precisa das colunas data, descricao e valor. Faltando: "
                         + ", ".join(sorted(faltando)))
    linhas = []
    for linha in leitor:
        if not (linha.get(mapa["valor"]) or "").strip():
            continue
        linhas.append({
            "data": _data(linha[mapa["data"]]),
            "descricao": (linha[mapa["descricao"]] or "").strip(),
            "valor": _valor(linha[mapa["valor"]]),
        })
    return linhas


def ler_ofx(conteudo: bytes) -> list[dict]:
    texto = _decodificar(conteudo)
    linhas = []
    for bloco in re.findall(r"<STMTTRN>(.*?)</STMTTRN>", texto, flags=re.S | re.I):
        def campo(nome: str) -> str:
            m = re.search(rf"<{nome}>([^<\r\n]*)", bloco, flags=re.I)
            return m.group(1).strip() if m else ""
        data_txt = campo("DTPOSTED")[:8]
        valor_txt = campo("TRNAMT")
        if not data_txt or not valor_txt:
            continue
        linhas.append({
            "data": datetime.strptime(data_txt, "%Y%m%d").date(),
            "descricao": campo("MEMO") or campo("NAME"),
            "valor": _valor(valor_txt),
        })
    return linhas
