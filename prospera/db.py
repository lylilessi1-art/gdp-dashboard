"""Banco SQLite do MVP. Na Fase 2 o mesmo esquema vai para o Postgres (Supabase)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .base import DESPESAS_FOLHA, RECEITAS_OPERACIONAIS, competencia_de

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    cnpj TEXT,
    regime TEXT NOT NULL CHECK (regime IN ('MEI', 'Simples Nacional')),
    atividade_mei TEXT,
    anexo TEXT,
    sujeito_fator_r INTEGER NOT NULL DEFAULT 0,
    abertura TEXT,
    email TEXT,
    telefone TEXT,
    honorario REAL,
    observacoes TEXT,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lancamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    data TEXT NOT NULL,
    competencia TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('receita', 'despesa')),
    categoria TEXT NOT NULL,
    descricao TEXT,
    valor REAL NOT NULL CHECK (valor >= 0),
    com_nf INTEGER NOT NULL DEFAULT 0,
    origem TEXT NOT NULL DEFAULT 'manual',
    criado_em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_lanc_cliente_comp ON lancamentos(cliente_id, competencia);
CREATE TABLE IF NOT EXISTS checklist (
    cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    competencia TEXT NOT NULL,
    item TEXT NOT NULL,
    feito INTEGER NOT NULL DEFAULT 0,
    atualizado_em TEXT NOT NULL,
    PRIMARY KEY (cliente_id, competencia, item)
);
CREATE TABLE IF NOT EXISTS documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
    competencia TEXT NOT NULL,
    tipo TEXT NOT NULL,
    nome_original TEXT NOT NULL,
    caminho TEXT NOT NULL,
    tamanho INTEGER NOT NULL,
    enviado_em TEXT NOT NULL
);
"""

CAMPOS_CLIENTE = [
    "nome", "cnpj", "regime", "atividade_mei", "anexo", "sujeito_fator_r",
    "abertura", "email", "telefone", "honorario", "observacoes", "ativo",
]


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def conectar(caminho: str | Path) -> sqlite3.Connection:
    if str(caminho) != ":memory:":
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(caminho, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(ESQUEMA)
    return conn


# ----------------------------------------------------------------------- clientes

def salvar_cliente(conn: sqlite3.Connection, dados: dict, cliente_id: int | None = None) -> int:
    valores = {c: dados.get(c) for c in CAMPOS_CLIENTE}
    valores["sujeito_fator_r"] = int(bool(valores["sujeito_fator_r"]))
    valores["ativo"] = 1 if valores["ativo"] is None else int(bool(valores["ativo"]))
    with conn:
        if cliente_id is None:
            cols = ", ".join(CAMPOS_CLIENTE + ["criado_em"])
            marcas = ", ".join("?" * (len(CAMPOS_CLIENTE) + 1))
            cur = conn.execute(f"INSERT INTO clientes ({cols}) VALUES ({marcas})",
                               [valores[c] for c in CAMPOS_CLIENTE] + [_agora()])
            return int(cur.lastrowid)
        sets = ", ".join(f"{c} = ?" for c in CAMPOS_CLIENTE)
        conn.execute(f"UPDATE clientes SET {sets} WHERE id = ?",
                     [valores[c] for c in CAMPOS_CLIENTE] + [cliente_id])
        return cliente_id


def listar_clientes(conn: sqlite3.Connection, somente_ativos: bool = True) -> list[dict]:
    sql = "SELECT * FROM clientes"
    if somente_ativos:
        sql += " WHERE ativo = 1"
    return [dict(r) for r in conn.execute(sql + " ORDER BY nome")]


def obter_cliente(conn: sqlite3.Connection, cliente_id: int) -> dict | None:
    r = conn.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
    return dict(r) if r else None


# -------------------------------------------------------------------- lançamentos

def inserir_lancamento(conn: sqlite3.Connection, cliente_id: int, data: str, tipo: str,
                       categoria: str, valor: float, descricao: str = "",
                       com_nf: bool = False, origem: str = "manual") -> int:
    from datetime import date as _date
    comp = competencia_de(_date.fromisoformat(data))
    with conn:
        cur = conn.execute(
            "INSERT INTO lancamentos (cliente_id, data, competencia, tipo, categoria, "
            "descricao, valor, com_nf, origem, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (cliente_id, data, comp, tipo, categoria, descricao, round(abs(valor), 2),
             int(bool(com_nf)), origem, _agora()),
        )
        return int(cur.lastrowid)


def listar_lancamentos(conn: sqlite3.Connection, cliente_id: int,
                       comp_inicio: str | None = None, comp_fim: str | None = None) -> list[dict]:
    sql = "SELECT * FROM lancamentos WHERE cliente_id = ?"
    args: list = [cliente_id]
    if comp_inicio:
        sql += " AND competencia >= ?"
        args.append(comp_inicio)
    if comp_fim:
        sql += " AND competencia <= ?"
        args.append(comp_fim)
    return [dict(r) for r in conn.execute(sql + " ORDER BY data, id", args)]


def atualizar_lancamento(conn: sqlite3.Connection, lancamento_id: int, categoria: str,
                         descricao: str, com_nf: bool) -> None:
    with conn:
        conn.execute("UPDATE lancamentos SET categoria = ?, descricao = ?, com_nf = ? WHERE id = ?",
                     (categoria, descricao, int(bool(com_nf)), lancamento_id))


def excluir_lancamentos(conn: sqlite3.Connection, ids: list[int]) -> None:
    with conn:
        conn.executemany("DELETE FROM lancamentos WHERE id = ?", [(i,) for i in ids])


def _soma_por_mes(conn, cliente_id: int, tipo: str, categorias: list[str]) -> dict[str, float]:
    marcas = ", ".join("?" * len(categorias))
    linhas = conn.execute(
        f"SELECT competencia, SUM(valor) AS total FROM lancamentos "
        f"WHERE cliente_id = ? AND tipo = ? AND categoria IN ({marcas}) GROUP BY competencia",
        [cliente_id, tipo, *categorias],
    )
    return {r["competencia"]: round(r["total"], 2) for r in linhas}


def receita_bruta_por_mes(conn: sqlite3.Connection, cliente_id: int) -> dict[str, float]:
    """Faturamento por competência (receitas operacionais, inclui 'a classificar')."""
    return _soma_por_mes(conn, cliente_id, "receita", list(RECEITAS_OPERACIONAIS))


def folha_por_mes(conn: sqlite3.Connection, cliente_id: int) -> dict[str, float]:
    return _soma_por_mes(conn, cliente_id, "despesa", DESPESAS_FOLHA)


def pendentes_de_classificacao(conn: sqlite3.Connection, cliente_id: int, comp: str) -> int:
    r = conn.execute(
        "SELECT COUNT(*) FROM lancamentos WHERE cliente_id = ? AND competencia = ? "
        "AND categoria IN ('Receita a classificar', 'Despesa a classificar')",
        (cliente_id, comp),
    ).fetchone()
    return int(r[0])


# ---------------------------------------------------------------------- checklist

def obter_checklist(conn: sqlite3.Connection, cliente_id: int, comp: str) -> dict[str, bool]:
    linhas = conn.execute("SELECT item, feito FROM checklist WHERE cliente_id = ? AND competencia = ?",
                          (cliente_id, comp))
    return {r["item"]: bool(r["feito"]) for r in linhas}


def marcar_checklist(conn: sqlite3.Connection, cliente_id: int, comp: str, item: str,
                     feito: bool) -> None:
    with conn:
        conn.execute(
            "INSERT INTO checklist (cliente_id, competencia, item, feito, atualizado_em) "
            "VALUES (?,?,?,?,?) ON CONFLICT (cliente_id, competencia, item) "
            "DO UPDATE SET feito = excluded.feito, atualizado_em = excluded.atualizado_em",
            (cliente_id, comp, item, int(feito), _agora()),
        )


# --------------------------------------------------------------------- documentos

def registrar_documento(conn: sqlite3.Connection, cliente_id: int, comp: str, tipo: str,
                        nome_original: str, caminho: str, tamanho: int) -> int:
    with conn:
        cur = conn.execute(
            "INSERT INTO documentos (cliente_id, competencia, tipo, nome_original, caminho, "
            "tamanho, enviado_em) VALUES (?,?,?,?,?,?,?)",
            (cliente_id, comp, tipo, nome_original, caminho, tamanho, _agora()),
        )
        return int(cur.lastrowid)


def listar_documentos(conn: sqlite3.Connection, cliente_id: int,
                      comp: str | None = None) -> list[dict]:
    sql = "SELECT * FROM documentos WHERE cliente_id = ?"
    args: list = [cliente_id]
    if comp:
        sql += " AND competencia = ?"
        args.append(comp)
    return [dict(r) for r in conn.execute(sql + " ORDER BY competencia DESC, tipo, id", args)]
