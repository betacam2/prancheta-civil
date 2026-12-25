"""
SUB-ROTINA DE PERSISTÊNCIA: `banco_dados.py`
============================================
Na programação clássica, quando fechávamos o programa, variáveis na memória RAM
desapareciam — era preciso gravar `RECORDS` (registros) em um arquivo em disco.

Aqui usamos o SQLite (`sqlite3`, nativo do Python): um banco de dados completo
guardado em um único arquivo local (`dados/estudos_civil.db`), sem precisar
instalar nenhum servidor externo.
"""

import json
import os
import re
import smtplib
import sqlite3
import ssl
import threading
import uuid
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .catalogos import (
    GRADE_JORNADA_ENG_CIVIL,
    PERIODOS_ATIVOS_VALIDOS,
    PERIODOS_DISCIPLINA_VALIDOS,
    PERIODOS_VALIDOS,
    STATUS_GRADE_VALIDOS,
    calcular_status_grade_relativo,
    inferir_periodo_codigo,
    obter_prerequisitos_dcn,
)

# Diretório raiz do projeto; pasta de dados respeita PRANCHETA_DADOS_DIR (isolamento de testes e VM)
BASE_DIR = Path(__file__).resolve().parent.parent


def obter_diretorio_dados() -> Path:
    """Retorna o diretório ativo de dados (`PRANCHETA_DADOS_DIR` ou `<projeto>/dados`)."""
    custom = os.environ.get("PRANCHETA_DADOS_DIR", "").strip()
    if custom:
        return Path(custom).resolve()
    return (BASE_DIR / "dados").resolve()


def obter_caminho_db() -> Path:
    """Retorna o caminho do arquivo SQLite ativo."""
    return obter_diretorio_dados() / "estudos_civil.db"


def obter_conexao() -> sqlite3.Connection:
    """Abre conexão SQLite com WAL, busy_timeout=5000ms e foreign_keys ativas (P1-4)."""
    db_path = obter_caminho_db()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def inicializar_banco() -> None:
    """
    SUB-ROTINA DE INICIALIZAÇÃO (SETUP):
    Cria as tabelas caso ainda não existam e pré-cadastra as disciplinas
    típicas da etapa padrão inicial (P5/P6) da jornada de Engenharia Civil no primeiro uso.
    """
    conn = obter_conexao()
    try:
        cursor = conn.cursor()

        # 1. Tabela de Disciplinas (com divisão recomendada Teoria vs. Cálculo)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS disciplinas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                semestre TEXT NOT NULL,
                eixo TEXT NOT NULL,
                pct_teoria INTEGER NOT NULL DEFAULT 30,
                pct_calculo INTEGER NOT NULL DEFAULT 70,
                cor TEXT NOT NULL DEFAULT '#2563eb',
                horas_estudadas REAL NOT NULL DEFAULT 0.0
            );
            """
        )

        # 2. Tabela de Tarefas, Listas de Exercícios e Provas
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS tarefas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                disciplina_id INTEGER NOT NULL,
                titulo TEXT NOT NULL,
                tipo TEXT NOT NULL,
                prazo TEXT NOT NULL,
                prioridade TEXT NOT NULL DEFAULT 'Média',
                tempo_estimado_min INTEGER NOT NULL DEFAULT 60,
                concluida INTEGER NOT NULL DEFAULT 0,
                criada_em TEXT NOT NULL,
                FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE CASCADE
            );
            """
        )

        # 3. Tabela de Resumos e Mapas Mentais do Módulo "Anti-PDF"
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS resumos_antipdf (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                disciplina_id INTEGER,
                titulo TEXT NOT NULL,
                origem_arquivo TEXT NOT NULL,
                texto_original_trecho TEXT NOT NULL,
                resumo_direto TEXT NOT NULL,
                mapa_mental TEXT NOT NULL,
                formulas_obra TEXT NOT NULL,
                perguntas_fixacao TEXT NOT NULL,
                modo_geracao TEXT NOT NULL,
                revisado INTEGER NOT NULL DEFAULT 0,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE SET NULL
            );
            """
        )

        conn.commit()

        # Migração aditiva idempotente em `disciplinas` (IMP-014: jornada P0 + P1..P10)
        colunas_disc = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(disciplinas);").fetchall()
        }
        tinha_periodo_disc = "periodo_codigo" in colunas_disc
        for nome_col_d, def_col_d in (
            ("periodo_codigo", "TEXT NOT NULL DEFAULT 'P5'"),
            ("status_grade", "TEXT NOT NULL DEFAULT 'cursando'"),
            ("prerequisitos_json", "TEXT NOT NULL DEFAULT '[]'"),
            ("professor_nome", "TEXT NOT NULL DEFAULT ''"),
            ("professor_email", "TEXT NOT NULL DEFAULT ''"),
            ("sync_uuid", "TEXT NOT NULL DEFAULT ''"),
            ("atualizado_em", "TEXT NOT NULL DEFAULT ''"),
        ):
            if nome_col_d not in colunas_disc:
                cursor.execute(
                    f"ALTER TABLE disciplinas ADD COLUMN {nome_col_d} {def_col_d};"
                )
        _backfill_disciplinas_jornada(
            conn,
            inferir_periodos_existentes=not tinha_periodo_disc,
        )

        # Migração segura: renomeia colunas/tabelas legadas sem perda de dados (Clean-Room IMP-006)
        colunas = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(resumos_antipdf);").fetchall()
        }
        col_legada_orient = next((c for c in colunas if c.startswith("mediacao_f")), None)
        if col_legada_orient and "orientacao_prisma" not in colunas:
            cursor.execute(
                f'ALTER TABLE resumos_antipdf RENAME COLUMN "{col_legada_orient}" TO orientacao_prisma;'
            )
            colunas.remove(col_legada_orient)
            colunas.add("orientacao_prisma")
        if "irt_scores_json" in colunas and "fet_scores_json" not in colunas:
            cursor.execute(
                "ALTER TABLE resumos_antipdf RENAME COLUMN irt_scores_json TO fet_scores_json;"
            )
            colunas.remove("irt_scores_json")
            colunas.add("fet_scores_json")

        migracoes = [
            ("orientacao_prisma", "TEXT NOT NULL DEFAULT '{}'"),
            ("tipo_fonte", "TEXT NOT NULL DEFAULT 'pdf_txt'"),
            ("url_imagem", "TEXT NOT NULL DEFAULT ''"),
            ("ocr_meta", "TEXT NOT NULL DEFAULT '{}'"),
            ("flag_prova", "INTEGER NOT NULL DEFAULT 0"),
            ("dominio_pct", "INTEGER NOT NULL DEFAULT 0"),
            ("anotacoes_aluno", "TEXT NOT NULL DEFAULT ''"),
            ("hipotese_inicial", "TEXT NOT NULL DEFAULT ''"),
            ("ponte_aluno", "TEXT NOT NULL DEFAULT ''"),
            ("intencao_proposito", "TEXT NOT NULL DEFAULT ''"),
            ("intencao_meta", "TEXT NOT NULL DEFAULT ''"),
            ("resposta_input_aluno", "TEXT NOT NULL DEFAULT ''"),
            ("resposta_elaboracao_aluno", "TEXT NOT NULL DEFAULT ''"),
            ("fase_prisma_atual", "INTEGER NOT NULL DEFAULT 1"),
            ("consulta_rapida_usada", "INTEGER NOT NULL DEFAULT 0"),
            ("fet_scores_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("trilha_prisma_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("sync_uuid", "TEXT NOT NULL DEFAULT ''"),
            ("atualizado_em", "TEXT NOT NULL DEFAULT ''"),
        ]
        for nome_col, definicao_col in migracoes:
            if nome_col not in colunas:
                cursor.execute(
                    f"ALTER TABLE resumos_antipdf ADD COLUMN {nome_col} {definicao_col};"
                )

        # Migração segura em tarefas (planejamento e debrief socrático PRISMA)
        colunas_tarefas = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(tarefas);").fetchall()
        }
        for nome_col, definicao_col in (
            ("intencao_cognitiva", "TEXT NOT NULL DEFAULT ''"),
            ("reflexao_fechamento", "TEXT NOT NULL DEFAULT ''"),
            ("sync_uuid", "TEXT NOT NULL DEFAULT ''"),
            ("atualizado_em", "TEXT NOT NULL DEFAULT ''"),
        ):
            if nome_col not in colunas_tarefas:
                cursor.execute(
                    f"ALTER TABLE tarefas ADD COLUMN {nome_col} {definicao_col};"
                )
        # 4. Tabela do Modo Férias (Curadoria Semanal Rotativa 4x10 + 18 trilhas de ciclo P0/P1-P4/P8-P10)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS trilha_ferias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                materia TEXT NOT NULL,
                tipo TEXT NOT NULL,
                titulo TEXT NOT NULL,
                canal_ou_autor TEXT NOT NULL,
                duracao TEXT NOT NULL,
                motivo_ferias TEXT NOT NULL,
                busca_url TEXT NOT NULL,
                concluido INTEGER NOT NULL DEFAULT 0,
                semana_ciclo INTEGER NOT NULL DEFAULT 1,
                reflexao_prisma TEXT NOT NULL DEFAULT '',
                mediado INTEGER NOT NULL DEFAULT 0,
                ciclo_jornada TEXT NOT NULL DEFAULT 'profissionalizante'
            );
            """
        )
        colunas_ferias = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(trilha_ferias);").fetchall()
        }
        for nome_col, definicao_col in (
            ("semana_ciclo", "INTEGER NOT NULL DEFAULT 1"),
            ("reflexao_prisma", "TEXT NOT NULL DEFAULT ''"),
            ("mediado", "INTEGER NOT NULL DEFAULT 0"),
            ("ciclo_jornada", "TEXT NOT NULL DEFAULT 'profissionalizante'"),
        ):
            if nome_col not in colunas_ferias:
                cursor.execute(
                    f"ALTER TABLE trilha_ferias ADD COLUMN {nome_col} {definicao_col};"
                )

        # 5. Tabela de Usuários (Autenticação própria com hash scrypt — P0-1)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL UNIQUE,
                hash TEXT NOT NULL,
                criado_em TEXT NOT NULL
            );
            """
        )

        # 6. Tabela de Sessões Ativas (armazena apenas SHA-256 do token de 32 bytes)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sessoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                criado_em REAL NOT NULL,
                expira_em REAL NOT NULL,
                FOREIGN KEY (usuario) REFERENCES usuarios(usuario) ON DELETE CASCADE
            );
            """
        )

        # 7. Tabela de Configurações do Aluno (ex.: e-mail entregue somente após login — P1-B)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS configuracoes (
                chave TEXT PRIMARY KEY,
                valor TEXT NOT NULL DEFAULT ''
            );
            """
        )
        cursor.execute(
            "INSERT OR IGNORE INTO configuracoes (chave, valor) VALUES ('periodo_ativo', 'P5');"
        )
        cursor.execute(
            "INSERT OR IGNORE INTO configuracoes (chave, valor) VALUES ('sync_tombstones_json', '[]');"
        )

        # 8. Tabela de Diagnósticos por Etapa (migra tabela legada se existir, sem perda de dados)
        tabelas_existentes = {
            row["name"]
            for row in cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        }
        sufixo_legado = "_ato_" + "mental"
        tab_legada = next((t for t in tabelas_existentes if t.endswith(sufixo_legado)), None)
        if tab_legada and "diagnosticos_etapas" not in tabelas_existentes:
            cursor.execute(f'ALTER TABLE "{tab_legada}" RENAME TO diagnosticos_etapas;')

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS diagnosticos_etapas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resumo_id INTEGER,
                disciplina_id INTEGER,
                fase TEXT NOT NULL,
                nota INTEGER NOT NULL DEFAULT 50,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (resumo_id) REFERENCES resumos_antipdf(id) ON DELETE SET NULL,
                FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE SET NULL
            );
            """
        )

        # 9. Estações Socráticas Persistidas por Estudo (PRISMA — elimina FURO-01 e FURO-02)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prisma_estacoes_estudo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resumo_id INTEGER NOT NULL,
                estacao_idx INTEGER NOT NULL,
                fase_foco TEXT NOT NULL,
                funcao_cognitiva TEXT NOT NULL,
                rascunho_aluno TEXT NOT NULL DEFAULT '',
                checks_pre_saida_json TEXT NOT NULL DEFAULT '[false,false,false]',
                nivel_pista_usado INTEGER NOT NULL DEFAULT 0,
                avaliacao_aluno INTEGER NOT NULL DEFAULT 0,
                fase_gargalo TEXT NOT NULL DEFAULT '',
                resposta_remediacao TEXT NOT NULL DEFAULT '',
                tempo_reflexao_seg REAL NOT NULL DEFAULT 0.0,
                atualizado_em TEXT NOT NULL,
                UNIQUE(resumo_id, estacao_idx),
                FOREIGN KEY (resumo_id) REFERENCES resumos_antipdf(id) ON DELETE CASCADE
            );
            """
        )
        colunas_estacoes = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(prisma_estacoes_estudo);").fetchall()
        }
        if "sync_uuid" not in colunas_estacoes:
            cursor.execute(
                "ALTER TABLE prisma_estacoes_estudo ADD COLUMN sync_uuid TEXT NOT NULL DEFAULT '';"
            )

        # 10. Ledger Auditável de Eventos Cognitivos e Sinalizações de Progresso (PRISMA — FURO-08)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prisma_eventos_progresso (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origem_modulo TEXT NOT NULL,
                referencia_id INTEGER,
                disciplina_id INTEGER,
                tipo_sinal TEXT NOT NULL,
                fase TEXT NOT NULL,
                funcao_cognitiva TEXT NOT NULL DEFAULT '',
                nivel_anterior INTEGER NOT NULL DEFAULT 0,
                nivel_novo INTEGER NOT NULL DEFAULT 0,
                score_delta INTEGER NOT NULL DEFAULT 0,
                titulo_sinal TEXT NOT NULL,
                detalhe_evidencia TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (disciplina_id) REFERENCES disciplinas(id) ON DELETE SET NULL
            );
            """
        )

        # 11. Estado Consolidado das 12 Funções Cognitivas (escopo_chave evita armadilha NULL em UNIQUE)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS prisma_funcoes_estado (
                escopo_chave TEXT PRIMARY KEY,
                disciplina_id INTEGER NOT NULL DEFAULT 0,
                funcao_codigo TEXT NOT NULL,
                fase TEXT NOT NULL,
                maturidade_pct INTEGER NOT NULL DEFAULT 0,
                nivel_atual INTEGER NOT NULL DEFAULT 0,
                acertos_autonomos INTEGER NOT NULL DEFAULT 0,
                acertos_mediados INTEGER NOT NULL DEFAULT 0,
                gargalos_registrados INTEGER NOT NULL DEFAULT 0,
                gargalos_superados INTEGER NOT NULL DEFAULT 0,
                atualizado_em TEXT NOT NULL
            );
            """
        )

        # 12. Sugestões de Melhoria & Telemetria Local do Estudante (IMP-015 / IMP-015b — 20 colunas NOT NULL)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sugestoes_melhoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_sessao TEXT NOT NULL DEFAULT '',
                nome_aluno TEXT NOT NULL DEFAULT '',
                email_aluno TEXT NOT NULL DEFAULT '',
                instituicao_aluno TEXT NOT NULL DEFAULT '',
                unidade_aluno TEXT NOT NULL DEFAULT '',
                objetivo_aluno TEXT NOT NULL DEFAULT '',
                periodo_ativo TEXT NOT NULL DEFAULT 'P5',
                categoria TEXT NOT NULL,
                area_app TEXT NOT NULL DEFAULT '',
                disciplina_nome TEXT NOT NULL DEFAULT '',
                relato TEXT NOT NULL,
                impacto TEXT NOT NULL DEFAULT 'semanal',
                aceita_retorno INTEGER NOT NULL DEFAULT 0,
                contexto_aba TEXT NOT NULL DEFAULT '',
                tema_visual TEXT NOT NULL DEFAULT '',
                dispositivo_viewport TEXT NOT NULL DEFAULT '',
                faixa_uso_estudos TEXT NOT NULL DEFAULT '0',
                versao_app TEXT NOT NULL DEFAULT '3.0.0-prisma',
                criado_em TEXT NOT NULL
            );
            """
        )
        colunas_sugestoes = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(sugestoes_melhoria);").fetchall()
        }
        if "unidade_aluno" not in colunas_sugestoes:
            cursor.execute(
                "ALTER TABLE sugestoes_melhoria ADD COLUMN unidade_aluno TEXT NOT NULL DEFAULT '';"
            )
        conn.commit()

        _popular_dados_iniciais_se_vazio(conn)
        _popular_trilha_ferias_se_vazia(conn)
        _backfill_sync_metadata(conn)
        _backfill_estacoes_prisma_faltantes(conn)
        _executar_migracao_clean_room_json_v1(conn)
    finally:
        conn.close()


def _agora_utc_iso() -> str:
    """Retorna carimbo UTC determinístico ISO-8601 ('YYYY-MM-DDTHH:MM:SSZ') para Delta-Merge v3.1."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalizar_ts_utc(valor: Any, fallback: str = "") -> str:
    """Normaliza carimbos locais ou ISO para string comparável UTC 'YYYY-MM-DDTHH:MM:SSZ'."""
    txt = str(valor or "").strip()
    if not txt:
        return fallback or "1970-01-01T00:00:00Z"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", txt):
        return txt
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", txt):
        return txt[:19] + "Z"
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(txt[:19], fmt)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue
    return fallback or "1970-01-01T00:00:00Z"


def _uuid_deterministico_sync(entidade: str, chave_natural: str) -> str:
    """Gera UUIDv5 determinístico para backfill idempotente de registros legados/semeados e pacotes v3.0."""
    semente = f"prancheta-civil-v31:{entidade}:{str(chave_natural or '').strip().lower()}"
    return str(uuid.uuid5(uuid.NAMESPACE_OID, semente))


def _backfill_sync_metadata(conn: sqlite3.Connection) -> None:
    """Preenche `sync_uuid` e `atualizado_em` vazios de forma determinística e idempotente (IMP-019)."""
    ts_seed = "2026-01-01T00:00:00Z"
    alterou = False

    rows_d = conn.execute("SELECT id, nome, sync_uuid, atualizado_em FROM disciplinas;").fetchall()
    mapa_res_uuid: Dict[int, str] = {}
    for r in rows_d:
        su = str(r["sync_uuid"] or "").strip() or _uuid_deterministico_sync("disciplina", str(r["nome"]))
        at = str(r["atualizado_em"] or "").strip() or ts_seed
        if su != r["sync_uuid"] or at != r["atualizado_em"]:
            conn.execute(
                "UPDATE disciplinas SET sync_uuid = ?, atualizado_em = ? WHERE id = ?;",
                (su, at, int(r["id"])),
            )
            alterou = True

    rows_t = conn.execute(
        "SELECT id, disciplina_id, titulo, prazo, criada_em, sync_uuid, atualizado_em FROM tarefas;"
    ).fetchall()
    for r in rows_t:
        su = str(r["sync_uuid"] or "").strip() or _uuid_deterministico_sync(
            "tarefa", f"{r['disciplina_id']}:{r['titulo']}:{r['prazo']}:{r['criada_em']}"
        )
        at = str(r["atualizado_em"] or "").strip() or _normalizar_ts_utc(r["criada_em"], ts_seed)
        if su != r["sync_uuid"] or at != r["atualizado_em"]:
            conn.execute(
                "UPDATE tarefas SET sync_uuid = ?, atualizado_em = ? WHERE id = ?;",
                (su, at, int(r["id"])),
            )
            alterou = True

    rows_r = conn.execute(
        "SELECT id, titulo, criado_em, sync_uuid, atualizado_em FROM resumos_antipdf;"
    ).fetchall()
    for r in rows_r:
        su = str(r["sync_uuid"] or "").strip() or _uuid_deterministico_sync(
            "resumo", f"{r['titulo']}:{r['criado_em']}:{r['id']}"
        )
        at = str(r["atualizado_em"] or "").strip() or _normalizar_ts_utc(r["criado_em"], ts_seed)
        mapa_res_uuid[int(r["id"])] = su
        if su != r["sync_uuid"] or at != r["atualizado_em"]:
            conn.execute(
                "UPDATE resumos_antipdf SET sync_uuid = ?, atualizado_em = ? WHERE id = ?;",
                (su, at, int(r["id"])),
            )
            alterou = True

    rows_e = conn.execute(
        "SELECT id, resumo_id, estacao_idx, sync_uuid, atualizado_em FROM prisma_estacoes_estudo;"
    ).fetchall()
    for r in rows_e:
        ruuid = mapa_res_uuid.get(int(r["resumo_id"]), str(r["resumo_id"]))
        su = str(r["sync_uuid"] or "").strip() or _uuid_deterministico_sync(
            "estacao", f"{ruuid}:{r['estacao_idx']}"
        )
        at_norm = _normalizar_ts_utc(r["atualizado_em"], ts_seed)
        if su != r["sync_uuid"] or at_norm != str(r["atualizado_em"] or "").strip():
            conn.execute(
                "UPDATE prisma_estacoes_estudo SET sync_uuid = ?, atualizado_em = ? WHERE id = ?;",
                (su, at_norm, int(r["id"])),
            )
            alterou = True

    if alterou:
        conn.commit()


def _registrar_tombstones_conn(
    conn: sqlite3.Connection,
    itens: List[Tuple[str, str]],
    apagado_em: Optional[str] = None,
) -> None:
    """Registra tombstones `{entidade, sync_uuid, apagado_em}` em `configuracoes.sync_tombstones_json`."""
    validos = [(str(ent).strip(), str(su).strip()) for ent, su in itens if str(ent).strip() and str(su).strip()]
    if not validos:
        return
    ts = apagado_em or _agora_utc_iso()
    row = conn.execute(
        "SELECT valor FROM configuracoes WHERE chave = 'sync_tombstones_json';"
    ).fetchone()
    existentes: List[Dict[str, str]] = []
    if row and row["valor"]:
        try:
            parsed = json.loads(str(row["valor"]))
            if isinstance(parsed, list):
                existentes = [x for x in parsed if isinstance(x, dict)]
        except Exception:
            existentes = []
    mapa: Dict[Tuple[str, str], str] = {}
    for item in existentes:
        e_k = str(item.get("entidade") or "").strip()
        u_k = str(item.get("sync_uuid") or "").strip()
        a_k = _normalizar_ts_utc(item.get("apagado_em"), ts)
        if e_k and u_k:
            chave = (e_k, u_k)
            if chave not in mapa or a_k > mapa[chave]:
                mapa[chave] = a_k
    for ent, su in validos:
        chave = (ent, su)
        if chave not in mapa or ts > mapa[chave]:
            mapa[chave] = ts
    ordenados = sorted(
        [{"entidade": k[0], "sync_uuid": k[1], "apagado_em": v} for k, v in mapa.items()],
        key=lambda x: (x["apagado_em"], x["entidade"], x["sync_uuid"]),
    )[-1000:]
    conn.execute(
        """
        INSERT INTO configuracoes (chave, valor) VALUES ('sync_tombstones_json', ?)
        ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
        """,
        (json.dumps(ordenados, ensure_ascii=False),),
    )


def listar_sync_tombstones() -> List[Dict[str, str]]:
    """Retorna a lista canônica de tombstones locais `{entidade, sync_uuid, apagado_em}`."""
    conn = obter_conexao()
    try:
        row = conn.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'sync_tombstones_json';"
        ).fetchone()
        if not row or not row["valor"]:
            return []
        parsed = json.loads(str(row["valor"]))
        if not isinstance(parsed, list):
            return []
        saida: List[Dict[str, str]] = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            ent = str(item.get("entidade") or "").strip()
            su = str(item.get("sync_uuid") or "").strip()
            ap = _normalizar_ts_utc(item.get("apagado_em"))
            if ent and su:
                saida.append({"entidade": ent, "sync_uuid": su, "apagado_em": ap})
        return saida
    except Exception:
        return []
    finally:
        conn.close()


def _backfill_disciplinas_jornada(
    conn: sqlite3.Connection,
    inferir_periodos_existentes: bool = False,
) -> None:
    """
    Backfill aditivo e não-destrutivo de `periodo_codigo` e `prerequisitos_json`:
    - Infere `periodo_codigo` a partir de `semestre` em registros legados recém-migrados
      (ou caso esteja vazio);
    - Preenche `prerequisitos_json` pelo catálogo DCN somente quando `'[]'`;
    - Nunca altera `horas_estudadas`, `status_grade` customizado, `tarefas` ou `resumos_antipdf`.
    """
    rows = conn.execute(
        "SELECT id, nome, semestre, periodo_codigo, prerequisitos_json FROM disciplinas;"
    ).fetchall()
    alterou = False
    for row in rows:
        did = int(row["id"])
        nome = str(row["nome"] or "")
        semestre = str(row["semestre"] or "")
        atual_p = str(row["periodo_codigo"] or "").strip()
        atual_pre = str(row["prerequisitos_json"] or "").strip()

        novo_p = atual_p
        if inferir_periodos_existentes or not atual_p:
            novo_p = inferir_periodo_codigo(semestre, default="P5")

        novo_pre = atual_pre or "[]"
        if novo_pre == "[]":
            prereqs_dcn = obter_prerequisitos_dcn(nome)
            if prereqs_dcn:
                novo_pre = json.dumps(prereqs_dcn, ensure_ascii=False)

        if novo_p != atual_p or novo_pre != atual_pre:
            conn.execute(
                "UPDATE disciplinas SET periodo_codigo = ?, prerequisitos_json = ? WHERE id = ?;",
                (novo_p, novo_pre, did),
            )
            alterou = True

    if alterou:
        conn.commit()


def _popular_dados_iniciais_se_vazio(conn: sqlite3.Connection) -> None:
    """Sub-rotina interna: insere a grade base inicial (P5/P6) da jornada na primeira execução."""
    qtd = conn.execute("SELECT COUNT(*) AS total FROM disciplinas;").fetchone()["total"]
    if qtd > 0:
        return

    disciplinas_3_ano = [
        (
            "Resistência dos Materiais II",
            "5º Semestre",
            "Estruturas",
            20,
            80,
            "#dc2626",
            0.0,
        ),
        (
            "Análise Estrutural / Hiperestática",
            "5º / 6º Semestre",
            "Estruturas",
            20,
            80,
            "#ea580c",
            0.0,
        ),
        (
            "Mecânica dos Solos I e II",
            "5º e 6º Semestres",
            "Geotecnia",
            35,
            65,
            "#b45309",
            0.0,
        ),
        (
            "Hidráulica Geral e Aplicada",
            "5º / 6º Semestre",
            "Hidráulica & Saneamento",
            35,
            65,
            "#0284c7",
            0.0,
        ),
        (
            "Materiais de Construção Civil II",
            "5º Semestre",
            "Construção & Materiais",
            60,
            40,
            "#059669",
            0.0,
        ),
        (
            "Topografia e Geotecnia Aplicada",
            "5º / 6º Semestre",
            "Infraestrutura & Transportes",
            40,
            60,
            "#4f46e5",
            0.0,
        ),
        (
            "Estruturas de Concreto Armado I",
            "6º Semestre",
            "Estruturas",
            25,
            75,
            "#7c3aed",
            0.0,
        ),
    ]

    cursor = conn.cursor()
    cursor.executemany(
        """
        INSERT INTO disciplinas (nome, semestre, eixo, pct_teoria, pct_calculo, cor, horas_estudadas)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        disciplinas_3_ano,
    )

    hoje = date.today()
    agora_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    tarefas_iniciais = [
        (
            1,
            "Lista 02: Flexão Oblíqua, Círculo de Mohr e Flambagem de Pilares",
            "Lista de Cálculo",
            (hoje + timedelta(days=3)).isoformat(),
            "Alta",
            120,
            0,
            agora_str,
        ),
        (
            3,
            "Prova P1: Tensões Efetivas (Terzaghi) e Cisalhamento (Mohr-Coulomb)",
            "Prova",
            (hoje + timedelta(days=6)).isoformat(),
            "Alta",
            150,
            0,
            agora_str,
        ),
        (
            4,
            "Exercícios de Perda de Carga em Tubulações (Darcy-Weisbach e Hazen-Williams)",
            "Lista de Cálculo",
            (hoje + timedelta(days=5)).isoformat(),
            "Média",
            90,
            0,
            agora_str,
        ),
        (
            5,
            "Relatório de Laboratório: Dosagem de Concreto, Curva de Abrams e Slump Test",
            "Laboratório / Projeto",
            (hoje + timedelta(days=8)).isoformat(),
            "Média",
            60,
            0,
            agora_str,
        ),
        (
            2,
            "Resolver 4 pórticos hiperestáticos pelo Processo de Cross",
            "Lista de Cálculo",
            (hoje + timedelta(days=10)).isoformat(),
            "Alta",
            120,
            0,
            agora_str,
        ),
        (
            6,
            "Cálculo de Volume de Corte e Aterro (Curvas de Nível)",
            "Leitura / Teoria",
            (hoje - timedelta(days=1)).isoformat(),
            "Baixa",
            60,
            1,
            agora_str,
        ),
    ]

    cursor.executemany(
        """
        INSERT INTO tarefas (disciplina_id, titulo, tipo, prazo, prioridade, tempo_estimado_min, concluida, criada_em)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """,
        tarefas_iniciais,
    )
    _backfill_disciplinas_jornada(conn, inferir_periodos_existentes=True)
    conn.commit()


def _popular_trilha_ferias_se_vazia(conn: sqlite3.Connection) -> None:
    """
    Garante os 4 ciclos semanais de curadoria (40 itens: 10 por semana, renovação automática toda segunda).
    Insere somente ciclos ausentes para preservar marcações já feitas pelo aluno.
    """
    ciclos_existentes = {
        int(row["semana_ciclo"])
        for row in conn.execute("SELECT DISTINCT semana_ciclo FROM trilha_ferias;").fetchall()
    }

    catalogo_por_ciclo = {
        1: [
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Flexão em Vigas, Momento de Inércia e Círculo de Mohr (Visual)",
                "Explica Professor · Playlist ResMat (Hibbeler)",
                "18 min",
                "Mostra fisicamente por que a altura da viga ao cubo (h³) domina a rigidez, antes de você enfrentar integrais na aula.",
                "Explica Professor Resistencia dos Materiais Flexao Momento de Inercia Hibbeler",
            ),
            (
                "Resistência dos Materiais II",
                "Leitura Leve",
                "A Concepção Estrutural e a Arquitetura (Cap. Vigas e Flambagem)",
                "Yopanan Conrado Pereira Rebello",
                "25 min",
                "Livro 100% visual e sem contas pesadas: ensina a 'enxergar' tração, compressão e flambagem nos prédios reais.",
                "Yopanan Rebello A Concepcao Estrutural vigas pilares flambagem",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Origem dos Solos, Tensões Efetivas de Terzaghi e Poropressão",
                "Prof. Claudemir Lima · Mecânica dos Solos",
                "20 min",
                "Didática tranquila de sala de aula explicando como a água nos poros alivia o atrito entre grãos e derruba taludes.",
                "Prof Claudemir Lima Mecanica dos Solos Tensoes Efetivas Terzaghi",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Ensaios de Compactação Proctor e Cisalhamento no Laboratório",
                "Prof. Edu · Canal Geotécnico",
                "15 min",
                "Ver o equipamento de Proctor e cisalhamento direto em vídeo faz os gráficos secos de índice de vazios fazerem sentido na hora.",
                "Canal Geotecnico Prof Edu Ensaio de Compactacao Proctor Cisalhamento",
            ),
            (
                "Mecânica dos Solos I e II",
                "Leitura Leve",
                "Curso Básico de Mecânica dos Solos em 16 Aulas (Aulas 1 e 5)",
                "Carlos de Sousa Pinto",
                "25 min",
                "O livro mais direto e elogiado da Geotecnia brasileira: capítulos curtos que parecem uma conversa com um engenheiro sênior.",
                "Curso Basico de Mecanica dos Solos em 16 Aulas Carlos de Sousa Pinto",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Hidráulica Aplicada: Bernoulli, Perda de Carga e Condutos",
                "UNIVESP · Engenharia Civil",
                "22 min",
                "Aula universitária clara conectando pressão em tubulações prediais, reservatórios e perda de carga localizada.",
                "UNIVESP Engenharia Civil Hidraulica Bernoulli Perda de Carga",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Maquetes Reais de Canais, Ressalto Hidráulico e Golpe de Aríete",
                "Practical Engineering (Legendado PT-BR)",
                "14 min",
                "Experimentos em acrílico no laboratório caseiro mostrando a água escoando em canais, barragens e tubulações.",
                "Practical Engineering water hammer hydraulic jump open channel",
            ),
            (
                "Análise Estrutural / Hiperestática",
                "Vídeo YouTube",
                "O que é Hiperestaticidade e Intuição Física do Processo de Cross",
                "Explica Professor / UNIVESP Estruturas",
                "19 min",
                "Entenda nas férias por que barras mais rígidas 'puxam' mais momento fletor para si nos pórticos de edifícios.",
                "Analise Estrutural Hiperestatica Processo de Cross intuicao engenharia civil",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Dosagem de Concreto, Slump Test, Lei de Abrams e NBR 6118",
                "UNIVESP · Materiais e Concreto Armado I",
                "20 min",
                "Conecta o traço da betoneira na obra com a resistência característica fck que você vai usar o ano inteiro em Concreto I.",
                "UNIVESP Concreto Armado I Slump Test relacao agua cimento NBR 6118",
            ),
            (
                "Topografia & Terraplenagem",
                "Vídeo YouTube",
                "Como Ler Curvas de Nível e Calcular Corte e Aterro sem Mistério",
                "UNIVESP · Topografia Aplicada",
                "16 min",
                "Treina a visão espacial 3D do terreno a partir da planta 2D antes dos projetos de estradas e drenagem.",
                "UNIVESP Topografia Curvas de Nivel Corte e Aterro Engenharia Civil",
            ),
        ],
        2: [
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Flambagem de Pilares (Euler) Demonstrada na Prática",
                "Practical Engineering / Engenharia Civil Visual",
                "15 min",
                "Mostra com réguas e perfis reais por que dobrar o comprimento do pilar reduz a carga crítica a 1/4.",
                "flambagem de pilares Euler engenharia civil demonstracao pratica",
            ),
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Torção em Eixos e Seções Fechadas vs. Abertas",
                "UNIVESP · Resistência dos Materiais II",
                "21 min",
                "Explica de forma visual por que um tubo fechado resiste muito mais à torção do que um perfil C aberto.",
                "UNIVESP Resistencia dos Materiais torcao secoes abertas fechadas",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Sondagem SPT na Obra: Como Ler um Boletim de Sondagem",
                "Engenharia na Prática · Geotecnia",
                "18 min",
                "Transforma o relatório de SPT (NSPT, nível d'água e tipo de solo) em decisão real de fundação.",
                "como ler boletim sondagem SPT engenharia civil fundacoes",
            ),
            (
                "Mecânica dos Solos I e II",
                "Leitura Leve",
                "Limites de Atterberg (LL e LP) e Classificação SUCS sem Decoreba",
                "Notas Guiadas de Geotecnia (Sousa Pinto)",
                "20 min",
                "Explica o comportamento plástico das argilas e por que o índice de plasticidade muda a fundação.",
                "Limites de Atterberg liquidez plasticidade classificacao SUCS solos",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Curva de Bomba, Altura Manométrica e Cavitação na Prática",
                "UNIVESP · Instalações e Hidráulica",
                "20 min",
                "Mostra como o ponto de trabalho da bomba cruza a curva do sistema e por que a cavitação destrói rotores.",
                "UNIVESP curva caracteristica bomba altura manometrica cavitacao",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Escoamento em Canais Abertos: Equação de Manning Visual",
                "Practical Engineering · Open Channels",
                "14 min",
                "Conecta rugosidade do revestimento, raio hidráulico e declividade em galerias de drenagem urbana.",
                "equacao de Manning canais abertos hidraulica engenharia civil",
            ),
            (
                "Análise Estrutural / Hiperestática",
                "Vídeo YouTube",
                "Diagramas de Esforços em Pórticos: Checagem Rápida de Equilíbrio",
                "Explica Professor · Análise Estrutural",
                "17 min",
                "Ensina truques visuais para saber na hora se o diagrama de momento fletor de um pórtico faz sentido físico.",
                "diagrama momento fletor porticos hiperestatica checagem rapida",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Ensaio de Compressão de Corpo de Prova e Módulo de Elasticidade",
                "Laboratório de Materiais · Engenharia Civil",
                "13 min",
                "Mostra a prensa hidráulica rompendo corpos de prova cilíndricos e como nasce a curva tensão-deformação do concreto.",
                "ensaio compressao corpo de prova concreto prensa NBR 5739",
            ),
            (
                "Materiais & Concreto Armado I",
                "Leitura Leve",
                "Armadura de Vigas na Obra: Positiva, Negativa e Estribos",
                "Guia Visual NBR 6118",
                "20 min",
                "Mostra onde o concreto traciona em vigas contínuas e por que os estribos ficam mais juntos perto dos apoios.",
                "armadura vigas concreto armado positiva negativa estribos cisalhamento",
            ),
            (
                "Topografia & Terraplenagem",
                "Vídeo YouTube",
                "Estação Total e Nivelamento Geométrico em Campo",
                "Canal Topografia Aplicada",
                "16 min",
                "Acompanha um levantamento real em campo para você visualizar visada de ré, vante e fechamento de poligonal.",
                "estacao total nivelamento geometrico visada re vante topografia",
            ),
        ],
        3: [
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Análise Forense: Por que Pontes e Marquises Rompem?",
                "Practical Engineering · Structural Failures",
                "16 min",
                "Estudos de casos reais de fadiga, punção e erro de detalhamento — fixa a importância dos coeficientes de segurança.",
                "Practical Engineering structural failure bridge collapse analysis",
            ),
            (
                "Resistência dos Materiais II",
                "Leitura Leve",
                "Por que os Edifícios Ficam de Pé (Cap. Arcos, Cabos e Treliças)",
                "Mario Salvadori",
                "25 min",
                "Clássico mundial de leitura deliciosa sobre o caminho das cargas das lajes até o solo.",
                "Mario Salvadori Por que os edificios ficam de pe resumo estruturas",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Estabilidade de Taludes, Escorregamentos e Muros de Arrimo",
                "Practical Engineering · Retaining Walls & Landslides",
                "15 min",
                "Mostra em tanque de areia como a drenagem atrás do muro de arrimo evita tombamento e deslizamento.",
                "Practical Engineering retaining wall drainage landslide soil mechanics",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Adensamento de Argilas e Recalques em Prédios (Caso Santos/Pisa)",
                "Canal Geotécnico · Mecânica dos Solos II",
                "19 min",
                "Explica por que argilas moles demoram anos para recalcar e como calcular o recalque primário.",
                "adensamento argilas recalque predios Santos mecanica dos solos",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Como Funcionam Redes de Abastecimento e Reservatórios Elevados",
                "Practical Engineering · Water Distribution",
                "15 min",
                "Conecta a linha piezométrica que você desenha em Hidráulica com as caixas d'água e bombas da cidade.",
                "Practical Engineering how water towers work hydraulic grade line",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Drenagem Urbana, Bacias de Detenção e Método Racional",
                "UNIVESP · Hidrologia e Drenagem",
                "20 min",
                "Mostra como o coeficiente de escoamento superficial transforma chuva intensa em vazão de projeto.",
                "UNIVESP drenagem urbana metodo racional hidrologia engenharia civil",
            ),
            (
                "Análise Estrutural / Hiperestática",
                "Vídeo YouTube",
                "Linhas de Influência em Pontes e Cargas Móveis",
                "UNIVESP · Análise Estrutural II",
                "21 min",
                "Explica de forma visual onde posicionar o caminhão-tipo para gerar o maior momento fletor na ponte.",
                "UNIVESP linhas de influencia pontes cargas moveis analise estrutural",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Patologias do Concreto: Corrosão de Armaduras, Fissuras e Cobrimento",
                "Engenharia Diagnóstica / Patologia",
                "17 min",
                "Mostra por que respeitar o cobrimento da NBR 6118 e o fator água/cimento evita dor de cabeça 10 anos depois.",
                "patologia concreto armado corrosao armaduras fissuras cobrimento NBR 6118",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Aço CA-50 e CA-60 na Obra: Dobramento, Ancoragem e Emendas",
                "Engenharia na Prática · Estruturas",
                "15 min",
                "Visualiza ganchos, comprimento de ancoragem e transpasse de barras diretamente no canteiro.",
                "aco CA-50 CA-60 ancoragem transpasse concreto armado obra",
            ),
            (
                "Topografia & Terraplenagem",
                "Vídeo YouTube",
                "Drones, Fotogrametria e LiDAR na Topografia Moderna",
                "Geotecnologias na Engenharia Civil",
                "14 min",
                "Mostra como modelos digitais de terreno (MDT) aceleram projetos viários e cálculo de volumes.",
                "topografia com drone fotogrametria MDT calculo volume terraplenagem",
            ),
        ],
        4: [
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Estado Plano de Tensões e Critérios de Escoamento (Tresca e von Mises)",
                "UNIVESP · Resistência dos Materiais II",
                "22 min",
                "Fecha a ponte entre o Círculo de Mohr e o critério de falha usado em softwares de elementos finitos.",
                "UNIVESP estado plano tensoes circulo de Mohr Tresca von Mises",
            ),
            (
                "Resistência dos Materiais II",
                "Vídeo YouTube",
                "Flexão Composta e Núcleo Central de Inércia em Pilares",
                "Explica Professor · ResMat II",
                "18 min",
                "Mostra a região onde a carga excêntrica pode atuar sem gerar tração na base de um pilar ou sapata.",
                "flexao composta nucleo central de inercia resistencia dos materiais",
            ),
            (
                "Mecânica dos Solos I e II",
                "Vídeo YouTube",
                "Empuxos de Terra (Ativo e Passivo) — Rankine e Coulomb",
                "Prof. Claudemir Lima · Geotecnia",
                "21 min",
                "Explica a diferença física entre o solo empurrando o muro (ativo) e o muro empurrando o solo (passivo).",
                "empuxo de terra ativo passivo Rankine Coulomb mecanica dos solos",
            ),
            (
                "Mecânica dos Solos I e II",
                "Leitura Leve",
                "Percolação, Redes de Fluxo e Fenômeno de Areia Movediça (Gradiente Crítico)",
                "Carlos de Sousa Pinto · Cap. Percolação",
                "25 min",
                "Mostra como a água subindo no fundo de uma escavação anula a tensão efetiva e causa ruptura hidráulica.",
                "percolacao redes de fluxo gradiente critico areia movedica solos",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Vídeo YouTube",
                "Orifícios, Bocais e Vertedores: Como Medir Vazão na Prática",
                "UNIVESP · Hidráulica Geral",
                "19 min",
                "Conecta as fórmulas de vertedores triangulares e retangulares com barragens e canais de laboratório.",
                "UNIVESP orificios bocais vertedores hidraulica engenharia civil",
            ),
            (
                "Hidráulica Geral e Aplicada",
                "Leitura Leve",
                "Dimensionamento Rápido de Tubulações Prediais (Água Fria e Esgoto)",
                "Resumo Prático NBR 5626 / NBR 8160",
                "20 min",
                "Traz a Hidráulica para dentro do apartamento: pressões mínima/máxima, barrilete e declividades.",
                "hidraulica predial NBR 5626 pressao perda de carga resumo",
            ),
            (
                "Análise Estrutural / Hiperestática",
                "Vídeo YouTube",
                "Método dos Deslocamentos e Introdução à Análise Matricial",
                "UNIVESP · Análise Estrutural",
                "20 min",
                "Mostra o motor matemático que está por trás do Ftool, TQS, Eberick e SAP2000.",
                "metodo dos deslocamentos analise matricial estruturas Ftool",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Domínios de Deformação da NBR 6118 (Domínios 2, 3 e 4)",
                "Explica Professor · Concreto Armado I",
                "19 min",
                "O conceito mais cobrado em prova de Concreto I: por que projetamos vigas no domínio 3 (dúctil) e evitamos o 4.",
                "dominios de deformacao NBR 6118 concreto armado vigas ductil",
            ),
            (
                "Materiais & Concreto Armado I",
                "Vídeo YouTube",
                "Concreto Protendido vs. Concreto Armado: Intuição Física",
                "Practical Engineering · Prestressed Concrete",
                "14 min",
                "Demonstra com blocos de madeira e elástico como a pré-compressão elimina fissuras em grandes vãos.",
                "Practical Engineering prestressed concrete how it works",
            ),
            (
                "Topografia & Terraplenagem",
                "Vídeo YouTube",
                "Diagrama de Massas (Bruckner) e Compensação de Corte e Aterro",
                "UNIVESP · Estradas e Terraplenagem",
                "18 min",
                "Ensina a economizar caminhões na obra equilibrando o volume escavado com o aterrado.",
                "diagrama de Bruckner terraplenagem corte aterro estradas engenharia civil",
            ),
        ],
    }

    novos_registros = []
    for ciclo, itens in catalogo_por_ciclo.items():
        if ciclo in ciclos_existentes:
            continue
        for materia, tipo, titulo, canal, duracao, motivo, busca in itens:
            novos_registros.append(
                (materia, tipo, titulo, canal, duracao, motivo, busca, 0, ciclo, "profissionalizante")
            )

    if novos_registros:
        conn.executemany(
            """
            INSERT INTO trilha_ferias (
                materia, tipo, titulo, canal_ou_autor, duracao, motivo_ferias, busca_url, concluido, semana_ciclo, ciclo_jornada
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            novos_registros,
        )

    # Classificação retroativa determinística dos 40 itens semanais (semana_ciclo 1..4)
    titulos_basico_semanais = (
        "Como Ler Curvas de Nível e Calcular Corte e Aterro sem Mistério",
        "Estação Total e Nivelamento Geométrico em Campo",
    )
    titulos_avancado_semanais = (
        "Linhas de Influência em Pontes e Cargas Móveis",
        "Patologias do Concreto: Corrosão de Armaduras, Fissuras e Cobrimento",
        "Concreto Protendido vs. Concreto Armado: Intuição Física",
        "Diagrama de Massas (Bruckner) e Compensação de Corte e Aterro",
    )
    conn.executemany(
        "UPDATE trilha_ferias SET ciclo_jornada = 'basico' WHERE semana_ciclo IN (1, 2, 3, 4) AND titulo = ?;",
        [(t,) for t in titulos_basico_semanais],
    )
    conn.executemany(
        "UPDATE trilha_ferias SET ciclo_jornada = 'avancado' WHERE semana_ciclo IN (1, 2, 3, 4) AND titulo = ?;",
        [(t,) for t in titulos_avancado_semanais],
    )

    # Seed idempotente das +18 trilhas Clean-Room por ciclo com semana_ciclo = 0
    # (6 ingresso P0 + 6 basico P1..P4 + 6 avancado P8..P10 -> preserva len(listar_trilha_ferias(d)) == 10!)
    catalogo_ciclos_extras = [
        # --- INGRESSO · P0 (6 itens) ---
        (
            "Física — Mecânica, Hidrostática & Energia (P0)",
            "Vídeo YouTube",
            "Hidrostática Visual para Engenharia: Stevin, Pascal e Empuxo em Barragens",
            "Física Universitária & Vestibular · Engenharia",
            "17 min",
            "Conecta a pressão hidrostática cobrada no ENEM/vestibular diretamente ao empuxo da água em barragens e reservatórios.",
            "Lei de Stevin Empuxo Arquimedes hidrostatica vestibular engenharia civil",
            "ingresso",
        ),
        (
            "Matemática & Geometria para Engenharia (P0)",
            "Vídeo YouTube",
            "Escalas 1:k vs. 1:k², Geometria Espacial e Volumes de Concreto no ENEM",
            "Matemática Aplicada · Preparação Engenharia",
            "19 min",
            "Elimina a pegadinha clássica de conversão quadrática de área em plantas e calcula volumes reais de estacas e caixas d'água.",
            "escala cartografica area volume cilindro prisma ENEM engenharia civil",
            "ingresso",
        ),
        (
            "Química — Materiais, Eletroquímica & Meio Ambiente (P0)",
            "Vídeo YouTube",
            "Pilhas Galvânicas, Metal de Sacrifício e Proteção Catódica de Estruturas",
            "Química Geral · Vestibular & Engenharia",
            "16 min",
            "Explica por que o zinco se oxida para salvar o aço de pontes, adutoras e plataformas marítimas.",
            "eletroquimica protecao catodica metal de sacrificio zinco ferro ENEM",
            "ingresso",
        ),
        (
            "Física — Eletricidade, Termologia & Ondulatória (P0)",
            "Vídeo YouTube",
            "Potência Elétrica (P = V·I), Efeito Joule e Disjuntores Residenciais sem Decoreba",
            "Física na Prática · Vestibular",
            "15 min",
            "Mostra fisicamente por que chuveiros em 127 V exigem o dobro da corrente e cabos mais grossos que em 220 V.",
            "potencia eletrica efeito Joule disjuntor chuveiro 127V 220V ENEM",
            "ingresso",
        ),
        (
            "Redação & Argumentação Técnica (ENEM / Vestibular) (P0)",
            "Leitura Leve",
            "Saneamento Básico, Drenagem Urbana e Mobilidade como Repertório Técnico na Redação",
            "Guia Clean-Room de Argumentação & Infraestrutura",
            "20 min",
            "Ensina a estruturar proposta de intervenção completa (Agente, Ação, Meio, Efeito e Detalhamento) com visão de futuro engenheiro.",
            "redacao ENEM saneamento basico drenagem urbana infraestrutura proposta intervencao",
            "ingresso",
        ),
        (
            "Raciocínio Lógico, Funções & Análise Dimensional (P0)",
            "Leitura Leve",
            "Análise Dimensional e Potências de 10: Como Auditar Qualquer Conta antes de Marcar o Gabarito",
            "Caderno de Fundamentos SI para Vestibulandos de Engenharia",
            "15 min",
            "Treina a conversão rápida L/s -> m³/h e N/mm² -> MPa para nunca perder questão fácil da TRI por fator 1.000.",
            "analise dimensional conversao unidades SI vestibular engenharia",
            "ingresso",
        ),
        # --- CICLO BÁSICO · P1–P4 (6 itens) ---
        (
            "Cálculo Diferencial e Integral I a III (P1–P3)",
            "Vídeo YouTube",
            "De Onde Vem b·h³/12? Integrais Duplas, Centroide e Teorema de Steiner Visual",
            "UNIVESP · Cálculo & Mecânica",
            "20 min",
            "Dá sentido físico imediato às integrais de Cálculo II/III mostrando como nasce a rigidez à flexão de vigas.",
            "UNIVESP momento de inercia integral dupla teorema de Steiner viga",
            "basico",
        ),
        (
            "Álgebra Linear & Cálculo Numérico (P2–P3)",
            "Vídeo YouTube",
            "Matrizes de Rigidez [K]{u}={F}: Como a Álgebra Linear Move Softwares Estruturais",
            "Engenharia Computacional Visual",
            "18 min",
            "Conecta autovalores, sistemas lineares simétricos e decomposição matricial aos pórticos modelados em computador.",
            "matriz de rigidez trelica algebra linear elementos finitos intuicao",
            "basico",
        ),
        (
            "Mecânica Geral — Estática (P2–P3)",
            "Vídeo YouTube",
            "Treliças Isostáticas, Método de Ritter e Linhas de Estado (V e M) na Prática",
            "UNIVESP · Mecânica Geral",
            "21 min",
            "Mostra passo a passo como identificar barras de tração, compressão e barras de força zero antes de ResMat I.",
            "UNIVESP mecanica geral trelicas metodo dos nos Ritter cortante momento",
            "basico",
        ),
        (
            "Expressão Gráfica, Desenho Técnico & BIM (P1–P2)",
            "Leitura Leve",
            "Leitura de Plantas, Cortes, Cotagem NBR 8196 e Introdução à Modelagem BIM",
            "Guia Visual de Desenho Técnico para Engenharia Civil",
            "20 min",
            "Ensina a enxergar cortes arquitetônicos, formas estruturais e compatibilização 3D sem erros de escala.",
            "desenho tecnico engenharia civil NBR 8196 leitura de plantas cortes BIM",
            "basico",
        ),
        (
            "Geologia de Engenharia (P3)",
            "Vídeo YouTube",
            "Rochas Ígneas, Metamórficas e Sedimentares, Fraturas e Índice RQD em Obras",
            "UNIVESP · Geologia de Engenharia",
            "19 min",
            "Explica como a origem geológica do terreno governa túneis, barragens, britagem de agregados e escavações.",
            "UNIVESP geologia de engenharia rochas testemunho sondagem RQD",
            "basico",
        ),
        (
            "Fenômenos de Transporte & Resistência dos Materiais I (P4)",
            "Vídeo YouTube",
            "Experimento de Reynolds (Laminar vs. Turbulento) e Lei de Hooke no Laboratório",
            "Practical Engineering & UNIVESP · Fenômenos de Transporte",
            "16 min",
            "Visualiza filetes de corante transicionando para turbulência e corpos metálicos alongando no regime elástico.",
            "UNIVESP numero de Reynolds escoamento laminar turbulento lei de Hooke",
            "basico",
        ),
        # --- CICLO AVANÇADO & OBRA · P8–P10 (6 itens) ---
        (
            "Estruturas Metálicas & de Madeira (P8)",
            "Vídeo YouTube",
            "Galpões Metálicos (NBR 8800) e Estruturas de Madeira Laminada (NBR 7190) em Grandes Vãos",
            "Engenharia Estrutural Aplicada",
            "20 min",
            "Compara ligações parafusadas, contraventamentos de aço e o efeito da umidade (k_mod) em coberturas de madeira.",
            "galpao estrutura metalica NBR 8800 madeira laminada colada NBR 7190",
            "avancado",
        ),
        (
            "Fundações e Obras de Contenção (P7–P9)",
            "Vídeo YouTube",
            "Execução Real de Hélice Contínua, Estaca Raiz e Cortinas Atirantadas (NBR 6122)",
            "Engenharia Geotécnica de Canteiro",
            "22 min",
            "Mostra o monitoramento eletrônico de concretagem de estacas e o ensaio de arrancamento de tirantes.",
            "execucao estaca helice continua cortina atirantada NBR 6122 obra",
            "avancado",
        ),
        (
            "Pontes, Concreto Protendido & Pavimentação (P8–P9)",
            "Vídeo YouTube",
            "Construção de Pontes Estaiadas e Viadutos Protendidos: Balanços Sucessivos e TB-450",
            "Practical Engineering · Bridges & Pavements",
            "18 min",
            "Acompanha a montagem de aduelas protendidas, aparelhos de apoio e o efeito dinâmico de cargas móveis.",
            "construcao ponte concreto protendido balancos sucessivos NBR 7188",
            "avancado",
        ),
        (
            "Planejamento, Orçamento & BIM 4D/5D (P9)",
            "Leitura Leve",
            "Como Montar um Orçamento SINAPI com Curva ABC, BDI e Caminho Crítico (CPM)",
            "Roteiro Prático de Custos e Planejamento de Obras",
            "25 min",
            "Traduz composições unitárias, encargos sociais e folga zero em decisões diárias de engenheiro residente.",
            "orcamento de obras SINAPI curva ABC BDI caminho critico CPM",
            "avancado",
        ),
        (
            "Gestão de Canteiro, NR-18 & Patologia (P9)",
            "Vídeo YouTube",
            "Segurança em Canteiro (NR-18 / SPIQ) e Inspeção Diagnóstica de Fachadas e Estruturas",
            "Engenharia Diagnóstica & Segurança de Obra",
            "17 min",
            "Conecta proteções coletivas de periferia, ensaios não destrutivos (pacometria/esclerometria) e vida útil NBR 15575.",
            "NR 18 protecao coletiva canteiro de obras engenharia diagnostica patologia",
            "avancado",
        ),
        (
            "Perícias (NBR 14653), Ética/CREA & TCC (P9–P10)",
            "Leitura Leve",
            "Do Estágio à Assinatura da Primeira ART: Laudos NBR 14653, PGRCC CONAMA 307 e TCC",
            "Guia de Transição Acadêmico-Profissional em Engenharia Civil",
            "20 min",
            "Prepara para o último ano: responsabilidade técnica CONFEA/CREA, avaliação técnica de imóveis e validação analítica no TCC.",
            "ART CREA engenharia civil laudo avaliacao imoveis NBR 14653 CONAMA 307",
            "avancado",
        ),
    ]

    titulos_existentes = {
        str(row["titulo"])
        for row in conn.execute("SELECT titulo FROM trilha_ferias;").fetchall()
    }
    novos_extras = [
        (materia, tipo, titulo, canal, duracao, motivo, busca, 0, 0, ciclo_j)
        for materia, tipo, titulo, canal, duracao, motivo, busca, ciclo_j in catalogo_ciclos_extras
        if titulo not in titulos_existentes
    ]
    if novos_extras:
        conn.executemany(
            """
            INSERT INTO trilha_ferias (
                materia, tipo, titulo, canal_ou_autor, duracao, motivo_ferias, busca_url, concluido, semana_ciclo, ciclo_jornada
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            novos_extras,
        )

    conn.commit()


# ==============================================================================
# SUB-ROTINAS DE DISCIPLINAS
# ==============================================================================

def _hidratar_disciplina(row: Any) -> Dict[str, Any]:
    """Preserva todas as colunas SQLite de `disciplinas` e desserializa `prerequisitos` (`list`)."""
    item = dict(row)
    if "tarefas_concluidas" in item:
        item["tarefas_concluidas"] = item["tarefas_concluidas"] or 0
    bruto_pre = item.get("prerequisitos_json")
    if isinstance(bruto_pre, str):
        try:
            parsed = json.loads(bruto_pre)
            prereqs = (
                [str(x).strip() for x in parsed if str(x).strip()]
                if isinstance(parsed, list)
                else []
            )
        except Exception:
            prereqs = []
    elif isinstance(bruto_pre, list):
        prereqs = [str(x).strip() for x in bruto_pre if str(x).strip()]
        item["prerequisitos_json"] = json.dumps(prereqs, ensure_ascii=False)
    else:
        prereqs = []
        item["prerequisitos_json"] = "[]"
    item["prerequisitos"] = prereqs
    item.setdefault(
        "periodo_codigo",
        inferir_periodo_codigo(str(item.get("semestre") or ""), default="P5"),
    )
    item.setdefault("status_grade", "cursando")
    item["professor_nome"] = str(item.get("professor_nome") or "").strip()
    item["professor_email"] = str(item.get("professor_email") or "").strip()
    return item


_EMAIL_PROFESSOR_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validar_professor_nome(valor: Optional[str]) -> str:
    limpo = str(valor or "").strip().replace("\r", " ").replace("\n", " ")
    if len(limpo) > 120:
        raise ValueError("O nome do(a) professor(a) deve ter no máximo 120 caracteres.")
    return limpo


def _validar_professor_email(valor: Optional[str]) -> str:
    limpo = str(valor or "").strip()
    if not limpo:
        return ""
    if len(limpo) > 140 or "\r" in limpo or "\n" in limpo or not _EMAIL_PROFESSOR_RE.match(limpo):
        raise ValueError("Informe um e-mail válido para o(a) professor(a) (máx. 140 caracteres).")
    return limpo


def _validar_periodo_disciplina(periodo_codigo: Optional[str], semestre: str) -> str:
    if periodo_codigo is None or not str(periodo_codigo).strip():
        return inferir_periodo_codigo(semestre, default="P5")
    cod = str(periodo_codigo).strip().upper()
    if cod not in PERIODOS_DISCIPLINA_VALIDOS:
        raise ValueError(
            f"Período inválido '{periodo_codigo}'. Valores permitidos: P0 a P10 ou ELETIVA."
        )
    return cod


def _validar_status_grade(status_grade: Optional[str], default: str = "cursando") -> str:
    if status_grade is None or not str(status_grade).strip():
        return default
    st = str(status_grade).strip().lower()
    if st not in STATUS_GRADE_VALIDOS:
        raise ValueError(
            f"Status de grade inválido '{status_grade}'. Use: cursando, concluida ou planejada."
        )
    return st


def _serializar_prerequisitos(
    prerequisitos: Optional[List[str]],
    nome_disc: str,
    usar_catalogo_se_none: bool = True,
) -> str:
    if prerequisitos is None:
        lista = obter_prerequisitos_dcn(nome_disc) if usar_catalogo_se_none else []
    elif isinstance(prerequisitos, (list, tuple)):
        lista = [str(p).strip()[:120] for p in prerequisitos if str(p).strip()]
    else:
        raise ValueError("O campo 'prerequisitos' deve ser uma lista de disciplinas.")
    return json.dumps(lista, ensure_ascii=False)


def listar_disciplinas(conn: Optional[sqlite3.Connection] = None) -> List[Dict[str, Any]]:
    """Retorna todas as disciplinas com contadores de tarefas, resumos e metadados da grade."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            """
            SELECT
                d.*,
                COUNT(DISTINCT t.id) AS total_tarefas,
                SUM(CASE WHEN t.concluida = 1 THEN 1 ELSE 0 END) AS tarefas_concluidas,
                (SELECT COUNT(*) FROM resumos_antipdf r WHERE r.disciplina_id = d.id) AS total_resumos
            FROM disciplinas d
            LEFT JOIN tarefas t ON t.disciplina_id = d.id
            GROUP BY d.id
            ORDER BY d.id ASC;
            """
        ).fetchall()
        return [_hidratar_disciplina(row) for row in rows]
    finally:
        if fechar:
            c.close()


def criar_disciplina(
    nome: str,
    semestre: str,
    eixo: str,
    pct_teoria: int,
    cor: str = "#2563eb",
    periodo_codigo: Optional[str] = None,
    status_grade: Optional[str] = None,
    prerequisitos: Optional[List[str]] = None,
    professor_nome: Optional[str] = None,
    professor_email: Optional[str] = None,
) -> Dict[str, Any]:
    """Cadastra uma nova matéria e calcula automaticamente o % de cálculo e metadados da jornada."""
    nome_limpo = nome.strip()
    semestre_limpo = semestre.strip()
    pct_teoria = max(5, min(95, int(pct_teoria)))
    pct_calculo = 100 - pct_teoria
    p_cod = _validar_periodo_disciplina(periodo_codigo, semestre_limpo)
    st_grade = _validar_status_grade(status_grade, default="cursando")
    prereqs_json = _serializar_prerequisitos(prerequisitos, nome_limpo, usar_catalogo_se_none=True)
    prof_nome = _validar_professor_nome(professor_nome)
    prof_email = _validar_professor_email(professor_email)
    sync_uuid_novo = _uuid_deterministico_sync("disciplina", nome_limpo)
    agora_utc = _agora_utc_iso()

    conn = obter_conexao()
    try:
        dup_uuid = conn.execute(
            "SELECT id FROM disciplinas WHERE sync_uuid = ?;",
            (sync_uuid_novo,),
        ).fetchone()
        if dup_uuid:
            sync_uuid_novo = str(uuid.uuid4())
        cur = conn.execute(
            """
            INSERT INTO disciplinas (
                nome, semestre, eixo, pct_teoria, pct_calculo, cor,
                horas_estudadas, periodo_codigo, status_grade, prerequisitos_json,
                professor_nome, professor_email, sync_uuid, atualizado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                nome_limpo,
                semestre_limpo,
                eixo.strip(),
                pct_teoria,
                pct_calculo,
                cor,
                p_cod,
                st_grade,
                prereqs_json,
                prof_nome,
                prof_email,
                sync_uuid_novo,
                agora_utc,
            ),
        )
        conn.commit()
        novo_id = cur.lastrowid
        row = conn.execute("SELECT * FROM disciplinas WHERE id = ?;", (novo_id,)).fetchone()
        return _hidratar_disciplina(row)
    finally:
        conn.close()


def registrar_horas_estudo(disciplina_id: int, minutos: float) -> Optional[Dict[str, Any]]:
    """Soma tempo estudado na disciplina preservando precisão de 4 casas (evita deriva em 20/40 min)."""
    horas_exatas = float(minutos) / 60.0
    conn = obter_conexao()
    try:
        conn.execute(
            "UPDATE disciplinas SET horas_estudadas = ROUND(horas_estudadas + ?, 4), atualizado_em = ? WHERE id = ?;",
            (horas_exatas, _agora_utc_iso(), disciplina_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM disciplinas WHERE id = ?;", (disciplina_id,)).fetchone()
        return _hidratar_disciplina(row) if row else None
    finally:
        conn.close()


def zerar_horas_disciplinas(disciplina_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Zera `horas_estudadas = 0.0` de uma matéria específica ou de todas (`disciplina_id is None`),
    preservando 100% dos estudos, lousas, tarefas e histórico cognitivo PRISMA.
    """
    conn = obter_conexao()
    alvo_hidratado: Optional[Dict[str, Any]] = None
    total_zeradas = 0
    try:
        agora_utc = _agora_utc_iso()
        if disciplina_id is not None:
            did = int(disciplina_id)
            existente = conn.execute("SELECT id FROM disciplinas WHERE id = ?;", (did,)).fetchone()
            if not existente:
                raise LookupError("Disciplina não encontrada.")
            conn.execute("UPDATE disciplinas SET horas_estudadas = 0.0, atualizado_em = ? WHERE id = ?;", (agora_utc, did))
            conn.commit()
            row = conn.execute("SELECT * FROM disciplinas WHERE id = ?;", (did,)).fetchone()
            alvo_hidratado = _hidratar_disciplina(row) if row else None
            total_zeradas = 1
        else:
            cur = conn.execute("UPDATE disciplinas SET horas_estudadas = 0.0, atualizado_em = ?;", (agora_utc,))
            conn.commit()
            total_zeradas = int(cur.rowcount or 0)
    finally:
        conn.close()

    todas = listar_disciplinas()
    return {
        "ok": True,
        "escopo": "disciplina" if disciplina_id is not None else "todas",
        "total_zeradas": total_zeradas,
        "disciplina": alvo_hidratado,
        "disciplinas": todas,
    }


def editar_disciplina(
    disciplina_id: int,
    nome: str,
    semestre: str,
    eixo: str,
    pct_teoria: int,
    cor: str = "#2563eb",
    periodo_codigo: Optional[str] = None,
    status_grade: Optional[str] = None,
    prerequisitos: Optional[List[str]] = None,
    professor_nome: Optional[str] = None,
    professor_email: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Atualiza os dados de uma disciplina existente preservando metadados omitidos (FURO-11 / IMP-014 / IMP-018d)."""
    pct_t = max(5, min(95, int(pct_teoria)))
    pct_c = 100 - pct_t
    nome_limpo = nome.strip()
    semestre_limpo = semestre.strip()

    conn = obter_conexao()
    try:
        atual = conn.execute(
            "SELECT * FROM disciplinas WHERE id = ?;",
            (int(disciplina_id),),
        ).fetchone()
        if not atual:
            return None

        p_cod = (
            _validar_periodo_disciplina(periodo_codigo, semestre_limpo)
            if periodo_codigo is not None
            else str(atual["periodo_codigo"] or inferir_periodo_codigo(semestre_limpo, default="P5"))
        )
        st_grade = (
            _validar_status_grade(status_grade, default="cursando")
            if status_grade is not None
            else str(atual["status_grade"] or "cursando")
        )
        prereqs_json = (
            _serializar_prerequisitos(prerequisitos, nome_limpo, usar_catalogo_se_none=False)
            if prerequisitos is not None
            else str(atual["prerequisitos_json"] or "[]")
        )
        prof_nome = (
            _validar_professor_nome(professor_nome)
            if professor_nome is not None
            else str(atual["professor_nome"] or "")
        )
        prof_email = (
            _validar_professor_email(professor_email)
            if professor_email is not None
            else str(atual["professor_email"] or "")
        )

        conn.execute(
            """
            UPDATE disciplinas
            SET nome = ?, semestre = ?, eixo = ?, pct_teoria = ?, pct_calculo = ?, cor = ?,
                periodo_codigo = ?, status_grade = ?, prerequisitos_json = ?,
                professor_nome = ?, professor_email = ?, atualizado_em = ?
            WHERE id = ?;
            """,
            (
                nome_limpo,
                semestre_limpo,
                eixo.strip(),
                pct_t,
                pct_c,
                cor.strip() or "#2563eb",
                p_cod,
                st_grade,
                prereqs_json,
                prof_nome,
                prof_email,
                _agora_utc_iso(),
                int(disciplina_id),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM disciplinas WHERE id = ?;", (int(disciplina_id),)).fetchone()
        return _hidratar_disciplina(row) if row else None
    finally:
        conn.close()


def excluir_disciplina(disciplina_id: int) -> bool:
    """
    Remove uma disciplina cadastrada.
    Preserva os estudos salvos na biblioteca (`ON DELETE SET NULL`) e remove tarefas vinculadas (`ON DELETE CASCADE`).
    Impede excluir caso reste apenas 1 matéria na grade.
    """
    conn = obter_conexao()
    try:
        total = conn.execute("SELECT COUNT(*) AS c FROM disciplinas;").fetchone()["c"]
        if total <= 1:
            raise ValueError("Mantenha ao menos uma matéria cadastrada na sua grade.")
        alvo = conn.execute(
            "SELECT sync_uuid FROM disciplinas WHERE id = ?;",
            (int(disciplina_id),),
        ).fetchone()
        tarefas_vinc = conn.execute(
            "SELECT sync_uuid FROM tarefas WHERE disciplina_id = ?;",
            (int(disciplina_id),),
        ).fetchall()
        cur = conn.execute("DELETE FROM disciplinas WHERE id = ?;", (int(disciplina_id),))
        if cur.rowcount > 0:
            tomb_list: List[Tuple[str, str]] = []
            if alvo and str(alvo["sync_uuid"] or "").strip():
                tomb_list.append(("disciplina", str(alvo["sync_uuid"])))
            for tv in tarefas_vinc:
                if str(tv["sync_uuid"] or "").strip():
                    tomb_list.append(("tarefa", str(tv["sync_uuid"])))
            _registrar_tombstones_conn(conn, tomb_list)
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def obter_disciplina_por_id(disciplina_id: int) -> Optional[Dict[str, Any]]:
    """Busca uma disciplina específica pelo ID com `prerequisitos` desserializado."""
    conn = obter_conexao()
    try:
        row = conn.execute("SELECT * FROM disciplinas WHERE id = ?;", (int(disciplina_id),)).fetchone()
        return _hidratar_disciplina(row) if row else None
    finally:
        conn.close()


# Catálogo Completo de Engenharia Civil — 1º ao 10º Semestres (3 Ciclos, Aditivo & Idempotente)
CATALOGO_GRADES_ENG_CIVIL: Dict[str, Dict[str, Any]] = {
    "basico": {
        "id": "basico",
        "titulo": "Ciclo Básico · 1º ao 4º Semestres",
        "descricao": "Base matemática, física, desenho CAD/BIM, topografia, estática e fenômenos de transporte.",
        "materias": [
            ("Cálculo Diferencial e Integral I–III", "1º–3º Semestres", "Ciências Básicas", 20, "#2563eb"),
            ("Geometria Analítica & Álgebra Linear", "1º–2º Semestres", "Ciências Básicas", 25, "#3b82f6"),
            ("Física Geral & Experimental I–III", "1º–3º Semestres", "Ciências Básicas", 30, "#0284c7"),
            ("Desenho Técnico & CAD/BIM", "1º–2º Semestres", "Representação", 35, "#0d9488"),
            ("Estatística & Probabilidade", "3º Semestre", "Ciências Básicas", 30, "#6366f1"),
            ("Topografia & Geoprocessamento", "4º Semestre", "Geodésia & Obra", 35, "#16a34a"),
            ("Mecânica Geral (Estática)", "3º Semestre", "Estruturas", 20, "#4f46e5"),
            ("Fenômenos de Transporte", "4º Semestre", "Hidráulica", 25, "#0891b2"),
        ],
    },
    "profissionalizante": {
        "id": "profissionalizante",
        "titulo": "Ciclo Profissionalizante · 5º ao 7º Semestres",
        "descricao": "Núcleo estrutural, geotécnico, hidráulico, materiais, concreto armado, fundações e estradas.",
        "materias": [
            ("Resistência dos Materiais II", "5º Semestre", "Estruturas", 25, "#2563eb"),
            ("Análise Estrutural / Hiperestática", "5º Semestre", "Estruturas", 20, "#7c3aed"),
            ("Mecânica dos Solos I e II", "5º–6º Semestres", "Geotecnia", 30, "#d97706"),
            ("Hidráulica Geral e Condutos", "5º Semestre", "Recursos Hídricos", 25, "#0891b2"),
            ("Materiais de Construção Civil", "5º Semestre", "Construção", 45, "#059669"),
            ("Concreto Armado I", "6º Semestre", "Estruturas", 20, "#dc2626"),
            ("Hidrologia & Drenagem Urbana", "6º Semestre", "Recursos Hídricos", 30, "#0284c7"),
            ("Fundações e Obras de Terra", "7º Semestre", "Geotecnia", 25, "#b45309"),
            ("Estradas, Transportes & Pavimentação", "7º Semestre", "Infraestrutura", 35, "#65a30d"),
        ],
    },
    "avancado": {
        "id": "avancado",
        "titulo": "Ciclo Avançado & Obra · 8º ao 10º Semestres",
        "descricao": "Concreto protendido, metálicas, saneamento, pontes, orçamento/BIM, patologia, NR-18 e TCC.",
        "materias": [
            ("Concreto Armado II & Protendido", "8º Semestre", "Estruturas", 20, "#dc2626"),
            ("Estruturas Metálicas & de Madeira", "8º Semestre", "Estruturas", 25, "#475569"),
            ("Saneamento Básico (Água & Esgoto)", "8º Semestre", "Recursos Hídricos", 35, "#0891b2"),
            ("Pontes & Obras de Arte Especiais", "9º Semestre", "Estruturas", 25, "#7c3aed"),
            ("Planejamento, Orçamento & BIM 4D/5D", "9º Semestre", "Gestão & Obra", 40, "#0d9488"),
            ("Patologia & Recuperação das Estruturas", "9º Semestre", "Construção", 45, "#ea580c"),
            ("Gestão de Canteiro & Segurança (NR-18)", "9º Semestre", "Gestão & Obra", 55, "#16a34a"),
            ("TCC / Projeto Integrador de Engenharia Civil", "10º Semestre", "Projeto Final", 50, "#1d4ed8"),
        ],
    },
}


def listar_catalogo_periodos() -> List[Dict[str, Any]]:
    """Retorna os 3 ciclos de Engenharia Civil (1º ao 10º semestres) com contagem e prévia."""
    saida: List[Dict[str, Any]] = []
    for chave in ("basico", "profissionalizante", "avancado"):
        ciclo = CATALOGO_GRADES_ENG_CIVIL[chave]
        saida.append(
            {
                "id": ciclo["id"],
                "titulo": ciclo["titulo"],
                "descricao": ciclo["descricao"],
                "total_materias": len(ciclo["materias"]),
                "materias_previa": [m[0] for m in ciclo["materias"]],
            }
        )
    return saida


def listar_periodos_jornada() -> List[Dict[str, Any]]:
    """Retorna os 11 períodos individualizados da jornada ('P0' Vestibular + 'P1..P10' DCNs MEC)."""
    saida: List[Dict[str, Any]] = []
    for cod in PERIODOS_VALIDOS:
        info = GRADE_JORNADA_ENG_CIVIL[cod]
        materias_obj = [
            {
                "nome": m[0],
                "semestre": m[1],
                "periodo_codigo": m[2],
                "eixo": m[3],
                "pct_teoria": int(m[4]),
                "pct_calculo": 100 - int(m[4]),
                "cor": m[5],
                "prerequisitos": list(m[6]),
            }
            for m in info["materias"]
        ]
        saida.append(
            {
                "id": cod,
                "codigo": cod,
                "titulo": info["titulo"],
                "semestre": info["semestre"],
                "ciclo": info["ciclo"],
                "descricao": info["descricao"],
                "total_materias": len(materias_obj),
                "materias_previa": [m[0] for m in info["materias"]],
                "materias": materias_obj,
            }
        )
    return saida


def aplicar_grade_periodo(ciclo_id: str, definir_como_ativo: bool = False) -> Dict[str, Any]:
    """
    Expande a grade de disciplinas de forma estritamente ADITIVA e IDEMPOTENTE:
    aceita tanto os 3 macro-ciclos legados ('basico', 'profissionalizante', 'avancado')
    quanto qualquer período individual ('P0'..'P10'), atribuindo `status_grade` relativo
    a `obter_periodo_ativo()` ('concluida' < ativo, 'cursando' == ativo, 'planejada' > ativo)
    sem apagar ou sobrescrever matérias, tarefas, horas ou estudos existentes.
    Quando `definir_como_ativo=True` e o alvo pertence a `P0..P10`, persiste `periodo_ativo`
    antes da inserção, cadastra matérias DCN ausentes como `'cursando'` e promove matérias
    existentes daquele período que estavam `'planejada'` para `'cursando'` sem regredir `'concluida'`.
    """
    bruto = str(ciclo_id or "").strip()
    cid_low = bruto.lower()
    cid_up = bruto.upper()
    ativou_periodo = False

    itens_grade: List[tuple] = []
    if cid_low in CATALOGO_GRADES_ENG_CIVIL:
        ativo = obter_periodo_ativo()
        ciclo = CATALOGO_GRADES_ENG_CIVIL[cid_low]
        chave_retorno = cid_low
        periodo_retorno = ""
        titulo_retorno = ciclo["titulo"]
        for nome, semestre, eixo, pct_t, cor in ciclo["materias"]:
            p_cod = inferir_periodo_codigo(semestre, default="P5")
            prereqs = obter_prerequisitos_dcn(nome)
            itens_grade.append((nome, semestre, p_cod, eixo, pct_t, cor, prereqs))
    elif cid_up in GRADE_JORNADA_ENG_CIVIL:
        if definir_como_ativo:
            ativo = salvar_periodo_ativo(cid_up)
            ativou_periodo = True
        else:
            ativo = obter_periodo_ativo()
        info_p = GRADE_JORNADA_ENG_CIVIL[cid_up]
        chave_retorno = cid_up
        periodo_retorno = cid_up
        titulo_retorno = info_p["titulo"]
        itens_grade = list(info_p["materias"])
    else:
        raise ValueError(
            "Período ou ciclo inválido. Use P0 a P10 ou basico, profissionalizante, avancado."
        )

    conn = obter_conexao()
    adicionadas: List[str] = []
    ja_existentes: List[str] = []
    promovidas_cursando: List[str] = []
    try:
        rows = conn.execute("SELECT nome FROM disciplinas;").fetchall()
        existentes_norm = {str(r["nome"]).strip().lower() for r in rows}

        for nome, semestre, p_cod, eixo, pct_t, cor, prereqs in itens_grade:
            chave_norm = nome.strip().lower()
            if chave_norm in existentes_norm:
                ja_existentes.append(nome)
                continue
            pct_teoria = max(5, min(95, int(pct_t)))
            pct_calculo = 100 - pct_teoria
            st_rel = "cursando" if ativou_periodo else calcular_status_grade_relativo(p_cod, ativo)
            prereqs_json = json.dumps(list(prereqs or []), ensure_ascii=False)
            conn.execute(
                """
                INSERT INTO disciplinas (
                    nome, semestre, eixo, pct_teoria, pct_calculo, cor,
                    horas_estudadas, periodo_codigo, status_grade, prerequisitos_json,
                    sync_uuid, atualizado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?);
                """,
                (
                    nome,
                    semestre,
                    eixo,
                    pct_teoria,
                    pct_calculo,
                    cor,
                    p_cod,
                    st_rel,
                    prereqs_json,
                    _uuid_deterministico_sync("disciplina", nome),
                    _agora_utc_iso(),
                ),
            )
            existentes_norm.add(chave_norm)
            adicionadas.append(nome)

        if ativou_periodo:
            rows_prom = conn.execute(
                """
                SELECT id, nome FROM disciplinas
                WHERE UPPER(TRIM(periodo_codigo)) = ?
                  AND LOWER(TRIM(status_grade)) = 'planejada';
                """,
                (cid_up,),
            ).fetchall()
            if rows_prom:
                promovidas_cursando = [str(r["nome"]) for r in rows_prom]
                conn.execute(
                    """
                    UPDATE disciplinas
                    SET status_grade = 'cursando'
                    WHERE UPPER(TRIM(periodo_codigo)) = ?
                      AND LOWER(TRIM(status_grade)) = 'planejada';
                    """,
                    (cid_up,),
                )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "ciclo_id": chave_retorno,
        "periodo_codigo": periodo_retorno,
        "periodo_ativo": ativo,
        "definir_como_ativo": ativou_periodo,
        "ciclo_titulo": titulo_retorno,
        "adicionadas_qtd": len(adicionadas),
        "ja_existentes_qtd": len(ja_existentes),
        "promovidas_cursando_qtd": len(promovidas_cursando),
        "adicionadas": adicionadas,
        "ja_existentes": ja_existentes,
        "promovidas_cursando": promovidas_cursando,
        "disciplinas": listar_disciplinas(),
    }


# ==============================================================================
# SUB-ROTINAS DO MODO FÉRIAS (VÍDEOS YOUTUBE & LEITURAS LEVES)
# ==============================================================================

TOTAL_CICLOS_FERIAS = 4
TEMAS_CICLOS_FERIAS = {
    1: "Fundamentos Visuais & Intuição Física",
    2: "Laboratório, Ensaios & Canteiro Real",
    3: "Patologias, Casos Reais & Engenharia Forense",
    4: "Projeto, Normas NBR & Foco em Provas",
}


def obter_meta_curadoria_ferias(
    data_ref: Optional[date] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> Dict[str, Any]:
    """
    Calcula o ciclo semanal ativo (renova automaticamente toda segunda-feira pela semana ISO)
    somando eventual avanço manual salvo em `configuracoes`.
    """
    hoje = data_ref or date.today()
    iso_ano, semana_iso, dia_sem = hoje.isocalendar()  # dia_sem: 1=Seg .. 7=Dom
    dias_ate_segunda = 8 - dia_sem
    proxima_segunda = (hoje + timedelta(days=dias_ate_segunda)).isoformat()

    offset_manual = 0
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        row = c.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'ferias_offset_semana';"
        ).fetchone()
        if row and str(row["valor"]).lstrip("-").isdigit():
            offset_manual = int(row["valor"])
    finally:
        if fechar:
            c.close()

    ciclo_atual = ((semana_iso - 1 + offset_manual) % TOTAL_CICLOS_FERIAS) + 1
    return {
        "ano_iso": iso_ano,
        "semana_iso": semana_iso,
        "ciclo_atual": ciclo_atual,
        "total_ciclos": TOTAL_CICLOS_FERIAS,
        "tema_semana": TEMAS_CICLOS_FERIAS.get(ciclo_atual, "Curadoria Semanal"),
        "proxima_renovacao": proxima_segunda,
    }


def rotacionar_curadoria_ferias() -> Dict[str, Any]:
    """Avança manualmente para a próxima semana de curadoria e devolve os novos metadados."""
    conn = obter_conexao()
    try:
        row = conn.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'ferias_offset_semana';"
        ).fetchone()
        atual = int(row["valor"]) if (row and str(row["valor"]).lstrip("-").isdigit()) else 0
        novo = (atual + 1) % TOTAL_CICLOS_FERIAS
        conn.execute(
            """
            INSERT INTO configuracoes (chave, valor) VALUES ('ferias_offset_semana', ?)
            ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
            """,
            (str(novo),),
        )
        conn.commit()
    finally:
        conn.close()
    return obter_meta_curadoria_ferias()


def listar_trilha_ferias(
    data_ref: Optional[date] = None,
    ciclo_jornada: Optional[str] = None,
    conn: Optional[sqlite3.Connection] = None,
    meta_precalculada: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Lista as 10 recomendações da semana ativa (quando `ciclo_jornada` é None/'semana'/'todos',
    renovação automática toda segunda-feira) ou filtra pelas recomendações de um macro-ciclo
    específico (`ingresso`, `basico`, `profissionalizante`, `avancado`), sempre com Lente PRISMA.
    """
    from .motor_prisma import gerar_lente_ferias

    filtro_ciclo = str(ciclo_jornada or "").strip().lower()
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        if filtro_ciclo in ("ingresso", "basico", "profissionalizante", "avancado"):
            rows = c.execute(
                "SELECT * FROM trilha_ferias WHERE ciclo_jornada = ? ORDER BY concluido ASC, semana_ciclo ASC, id ASC;",
                (filtro_ciclo,),
            ).fetchall()
        else:
            meta = meta_precalculada or obter_meta_curadoria_ferias(data_ref=data_ref, conn=c)
            ciclo = int(meta["ciclo_atual"])
            rows = c.execute(
                "SELECT * FROM trilha_ferias WHERE semana_ciclo = ? ORDER BY concluido ASC, id ASC;",
                (ciclo,),
            ).fetchall()
        itens = []
        for r in rows:
            item = dict(r)
            item["lente_prisma"] = gerar_lente_ferias(item)
            itens.append(item)
        return itens
    finally:
        if fechar:
            c.close()


def listar_trilha_ferias_todos_ciclos(conn: Optional[sqlite3.Connection] = None) -> List[Dict[str, Any]]:
    """Retorna o catálogo completo persistido de recomendações de Férias (58 itens: 40 semanais + 18 por ciclo) com Lente PRISMA."""
    from .motor_prisma import gerar_lente_ferias

    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            "SELECT * FROM trilha_ferias ORDER BY concluido ASC, semana_ciclo ASC, id ASC;"
        ).fetchall()
        itens = []
        for r in rows:
            item = dict(r)
            item["lente_prisma"] = gerar_lente_ferias(item)
            itens.append(item)
        return itens
    finally:
        if fechar:
            c.close()


def alternar_item_ferias(item_id: int) -> Optional[Dict[str, Any]]:
    """Marca/desmarca um vídeo ou leitura de férias como já visto pelo aluno."""
    conn = obter_conexao()
    try:
        atual = conn.execute(
            "SELECT concluido FROM trilha_ferias WHERE id = ?;", (int(item_id),)
        ).fetchone()
        if not atual:
            return None
        novo = 0 if atual["concluido"] == 1 else 1
        conn.execute(
            "UPDATE trilha_ferias SET concluido = ? WHERE id = ?;", (novo, int(item_id))
        )
        conn.commit()
        row = conn.execute("SELECT * FROM trilha_ferias WHERE id = ?;", (int(item_id),)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def obter_email_aluno(conn: Optional[sqlite3.Connection] = None) -> str:
    """Retorna o e-mail configurado no SQLite (ou via env PRANCHETA_EMAIL_ALUNO). Nunca em arquivos públicos."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        row = c.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'email_aluno';"
        ).fetchone()
        if row and str(row["valor"]).strip():
            return str(row["valor"]).strip()
    finally:
        if fechar:
            c.close()
    return os.environ.get("PRANCHETA_EMAIL_ALUNO", "").strip()


def salvar_email_aluno(email: str) -> str:
    """Salva (ou limpa) o e-mail do aluno no SQLite após validação básica."""
    limpo = (email or "").strip()
    if limpo and ("@" not in limpo or "." not in limpo.split("@", 1)[-1] or len(limpo) > 120):
        raise ValueError("Informe um endereço de e-mail válido.")
    conn = obter_conexao()
    try:
        conn.execute(
            """
            INSERT INTO configuracoes (chave, valor) VALUES ('email_aluno', ?)
            ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
            """,
            (limpo,),
        )
        conn.commit()
        return limpo
    finally:
        conn.close()


def obter_periodo_ativo(conn: Optional[sqlite3.Connection] = None) -> str:
    """Retorna o período ativo do estudante ('P0'..'P10', 'ELETIVA' ou 'TODOS', padrão 'P5')."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        row = c.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'periodo_ativo';"
        ).fetchone()
        if row:
            val = str(row["valor"] or "").strip().upper()
            if val in PERIODOS_ATIVOS_VALIDOS:
                return val
    finally:
        if fechar:
            c.close()
    return "P5"


def salvar_periodo_ativo(periodo_codigo: str) -> str:
    """Valida e persiste `periodo_ativo` em `configuracoes` ('P0'..'P10', 'ELETIVA', 'TODOS')."""
    cod = str(periodo_codigo or "").strip().upper()
    if cod not in PERIODOS_ATIVOS_VALIDOS:
        raise ValueError(
            "Período ativo inválido. Valores permitidos: P0 a P10, ELETIVA ou TODOS."
        )
    conn = obter_conexao()
    try:
        conn.execute(
            """
            INSERT INTO configuracoes (chave, valor) VALUES ('periodo_ativo', ?)
            ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
            """,
            (cod,),
        )
        conn.commit()
        return cod
    finally:
        conn.close()


def obter_calibrador_sisu(conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """Retorna o estado persistido do Calibrador de Pesos SiSU (chave `sisu_calibrador_json`)."""
    from .catalogos import PESOS_SISU_PRESETS, calcular_simulacao_sisu

    padrao_notas = {
        "matematica": 720.0,
        "natureza": 690.0,
        "redacao": 780.0,
        "linguagens": 630.0,
        "humanas": 650.0,
    }
    padrao_preset = "padrao_eng_civil"
    padrao_pesos = dict(PESOS_SISU_PRESETS[padrao_preset])
    padrao_corte = 740.0

    fechar = conn is None
    c = conn or obter_conexao()
    try:
        row = c.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'sisu_calibrador_json';"
        ).fetchone()
    finally:
        if fechar:
            c.close()

    if row and row["valor"]:
        try:
            salvo = json.loads(str(row["valor"]))
            if isinstance(salvo, dict):
                preset = str(salvo.get("preset") or padrao_preset).strip()
                if preset not in PESOS_SISU_PRESETS and preset != "customizado":
                    preset = padrao_preset
                notas = salvo.get("notas") or padrao_notas
                pesos = salvo.get("pesos") or padrao_pesos
                corte = float(salvo.get("nota_corte_ref", padrao_corte))
                sim = calcular_simulacao_sisu(notas, pesos, nota_corte_ref=corte)
                return {
                    "preset": preset,
                    "presets_disponiveis": PESOS_SISU_PRESETS,
                    **sim,
                }
        except Exception:
            pass

    sim = calcular_simulacao_sisu(padrao_notas, padrao_pesos, nota_corte_ref=padrao_corte)
    return {
        "preset": padrao_preset,
        "presets_disponiveis": PESOS_SISU_PRESETS,
        **sim,
    }


def salvar_calibrador_sisu(dados: Dict[str, Any]) -> Dict[str, Any]:
    """Valida e persiste o Calibrador de Pesos SiSU em `configuracoes` (`sisu_calibrador_json`)."""
    from .catalogos import PESOS_SISU_PRESETS, calcular_simulacao_sisu

    if not isinstance(dados, dict):
        raise ValueError("Dados do calibrador SiSU devem ser um objeto JSON.")

    atual = obter_calibrador_sisu()
    preset = str(dados.get("preset") or atual.get("preset") or "padrao_eng_civil").strip()
    if preset in PESOS_SISU_PRESETS and "pesos" not in dados:
        pesos = dict(PESOS_SISU_PRESETS[preset])
    else:
        pesos = dados.get("pesos") or atual["pesos"]
        if preset not in PESOS_SISU_PRESETS:
            preset = "customizado"

    notas = dados.get("notas") or atual["notas"]
    corte = dados.get("nota_corte_ref", atual["nota_corte_ref"])
    sim = calcular_simulacao_sisu(notas, pesos, nota_corte_ref=float(corte))

    payload_db = {
        "preset": preset,
        "notas": sim["notas"],
        "pesos": sim["pesos"],
        "nota_corte_ref": sim["nota_corte_ref"],
    }
    conn = obter_conexao()
    try:
        conn.execute(
            """
            INSERT INTO configuracoes (chave, valor) VALUES ('sisu_calibrador_json', ?)
            ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
            """,
            (json.dumps(payload_db, ensure_ascii=False),),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "preset": preset,
        "presets_disponiveis": PESOS_SISU_PRESETS,
        **sim,
    }


OBJETIVOS_ALUNO_VALIDOS = (
    "",
    "vestibular",
    "ciclo_basico",
    "calculo_projetos",
    "estagio_obra",
    "tcc",
)
ROTULOS_OBJETIVO_ALUNO = {
    "": "Não informado",
    "vestibular": "Vestibular / Ingresso em Engenharia Civil (P0)",
    "ciclo_basico": "Base Matemática e Física (Ciclo Básico P1–P4)",
    "calculo_projetos": "Cálculo Estrutural, Geotecnia e Hidráulica (P5–P7)",
    "estagio_obra": "Estágio, Canteiro de Obras e Normas NBR (P8–P10)",
    "tcc": "TCC / Projeto Integrador Final",
}
CATEGORIAS_SUGESTAO_VALIDAS = (
    "ideia_funcionalidade",
    "conteudo_materia_nbr",
    "usabilidade_tela",
    "erro_bug_ocr",
    "elogio",
)
ROTULOS_CATEGORIA_SUGESTAO = {
    "ideia_funcionalidade": "Ideia de Funcionalidade",
    "conteudo_materia_nbr": "Conteúdo de Matéria / Norma NBR",
    "usabilidade_tela": "Usabilidade / Layout da Tela",
    "erro_bug_ocr": "Erro / Leitura OCR",
    "elogio": "Ponto Positivo / Elogio",
}
IMPACTOS_SUGESTAO_VALIDOS = (
    "detalhe",
    "semanal",
    "essencial_provas",
)
ROTULOS_IMPACTO_SUGESTAO = {
    "detalhe": "Detalhe de polimento",
    "semanal": "Ajuda toda semana nos estudos",
    "essencial_provas": "Essencial para provas e projetos",
}
FAIXAS_USO_ESTUDOS_VALIDAS = ("0", "1-5", "6+")


def _normalizar_flag_zero_um(valor: Any) -> str:
    if isinstance(valor, bool):
        return "1" if valor else "0"
    if isinstance(valor, int):
        return "1" if valor != 0 else "0"
    txt = str(valor or "").strip().lower()
    return "1" if txt in ("1", "true", "sim", "yes", "on") else "0"


def obter_perfil_aluno(conn: Optional[sqlite3.Connection] = None) -> Dict[str, str]:
    """Retorna as 8 chaves pós-login do perfil do estudante em `configuracoes` (RN-007 / RN-032 / RN-033 / RN-034 / RN-042)."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            """
            SELECT chave, valor FROM configuracoes
            WHERE chave IN (
                'nome_aluno', 'email_aluno', 'instituicao_aluno', 'unidade_aluno',
                'ra_turma_aluno', 'objetivo_aluno', 'periodo_ativo', 'aceite_lgpd_perfil'
            );
            """
        ).fetchall()
        mapa = {str(r["chave"]): str(r["valor"] or "") for r in rows}
    finally:
        if fechar:
            c.close()

    email_val = mapa.get("email_aluno", "").strip() or os.environ.get("PRANCHETA_EMAIL_ALUNO", "").strip()
    ra_val = mapa.get("ra_turma_aluno", "").replace("\r", " ").replace("\n", " ").strip()[:60]
    obj_val = mapa.get("objetivo_aluno", "").strip().lower()
    if obj_val not in OBJETIVOS_ALUNO_VALIDOS:
        obj_val = ""
    per_val = mapa.get("periodo_ativo", "").strip().upper()
    if per_val not in PERIODOS_ATIVOS_VALIDOS:
        per_val = "P5"
    lgpd_val = "1" if mapa.get("aceite_lgpd_perfil", "").strip() == "1" else "0"

    return {
        "nome_aluno": mapa.get("nome_aluno", "").strip()[:120],
        "email_aluno": email_val[:120],
        "instituicao_aluno": mapa.get("instituicao_aluno", "").strip()[:140],
        "unidade_aluno": mapa.get("unidade_aluno", "").strip()[:120],
        "ra_turma_aluno": ra_val,
        "objetivo_aluno": obj_val,
        "periodo_ativo": per_val,
        "aceite_lgpd_perfil": lgpd_val,
    }


def salvar_perfil_aluno(dados: Dict[str, Any]) -> Dict[str, str]:
    """Atualiza de forma parcial e não-destrutiva as chaves de perfil do estudante em `configuracoes`."""
    if not isinstance(dados, dict):
        raise ValueError("Os dados de perfil devem ser um objeto JSON.")

    upserts: List[tuple] = []
    if "nome_aluno" in dados:
        nome = str(dados.get("nome_aluno") or "").strip()
        if len(nome) > 120:
            raise ValueError("O nome do estudante deve ter no máximo 120 caracteres.")
        upserts.append(("nome_aluno", nome))

    if "instituicao_aluno" in dados:
        inst = str(dados.get("instituicao_aluno") or "").strip()
        if len(inst) > 140:
            raise ValueError("A instituição deve ter no máximo 140 caracteres.")
        upserts.append(("instituicao_aluno", inst))

    if "unidade_aluno" in dados:
        unid = str(dados.get("unidade_aluno") or "").strip()
        if len(unid) > 120:
            raise ValueError("A unidade ou campus deve ter no máximo 120 caracteres.")
        upserts.append(("unidade_aluno", unid))

    if "ra_turma_aluno" in dados:
        ra_turma = str(dados.get("ra_turma_aluno") or "").replace("\r", " ").replace("\n", " ").strip()
        if len(ra_turma) > 60:
            raise ValueError("O campo RA / Matrícula ou Turma deve ter no máximo 60 caracteres.")
        upserts.append(("ra_turma_aluno", ra_turma))

    if "objetivo_aluno" in dados:
        obj = str(dados.get("objetivo_aluno") or "").strip().lower()
        if obj not in OBJETIVOS_ALUNO_VALIDOS:
            raise ValueError(
                "Objetivo inválido. Use: vestibular, ciclo_basico, calculo_projetos, estagio_obra ou tcc."
            )
        upserts.append(("objetivo_aluno", obj))

    if "aceite_lgpd_perfil" in dados:
        upserts.append(("aceite_lgpd_perfil", _normalizar_flag_zero_um(dados.get("aceite_lgpd_perfil"))))

    if "email_aluno" in dados:
        salvar_email_aluno(str(dados.get("email_aluno") or ""))

    if "periodo_ativo" in dados:
        salvar_periodo_ativo(str(dados.get("periodo_ativo") or ""))

    if upserts:
        conn = obter_conexao()
        try:
            conn.executemany(
                """
                INSERT INTO configuracoes (chave, valor) VALUES (?, ?)
                ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
                """,
                upserts,
            )
            conn.commit()
        finally:
            conn.close()

    return obter_perfil_aluno()


def obter_prefs_update_sistema(conn: Optional[sqlite3.Connection] = None) -> Dict[str, str]:
    """Lê preferências locais opt-in de verificação de atualização em `configuracoes`."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            """
            SELECT chave, valor FROM configuracoes
            WHERE chave IN ('verificar_update_semanal', 'ultima_verificacao_update');
            """
        ).fetchall()
        mapa = {str(r["chave"]): str(r["valor"] or "") for r in rows}
    finally:
        if fechar:
            c.close()
    return {
        "verificar_update_semanal": "1" if mapa.get("verificar_update_semanal", "").strip() == "1" else "0",
        "ultima_verificacao_update": mapa.get("ultima_verificacao_update", "").strip()[:40],
    }


def salvar_prefs_update_sistema(dados: Dict[str, Any]) -> Dict[str, str]:
    """Persiste `verificar_update_semanal` ('0'|'1') e/ou `ultima_verificacao_update` em `configuracoes`."""
    if not isinstance(dados, dict):
        raise ValueError("Os dados de preferência devem ser um objeto JSON.")
    upserts: List[tuple] = []
    if "verificar_update_semanal" in dados:
        upserts.append(
            ("verificar_update_semanal", _normalizar_flag_zero_um(dados.get("verificar_update_semanal")))
        )
    if "ultima_verificacao_update" in dados:
        ts = str(dados.get("ultima_verificacao_update") or "").strip().replace("\r", "").replace("\n", "")[:40]
        upserts.append(("ultima_verificacao_update", ts))
    if upserts:
        conn = obter_conexao()
        try:
            conn.executemany(
                """
                INSERT INTO configuracoes (chave, valor) VALUES (?, ?)
                ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
                """,
                upserts,
            )
            conn.commit()
        finally:
            conn.close()
    return obter_prefs_update_sistema()


def _calcular_faixa_uso_estudos(conn: sqlite3.Connection) -> str:
    qtd = int(conn.execute("SELECT COUNT(*) AS c FROM resumos_antipdf;").fetchone()["c"])
    if qtd <= 0:
        return "0"
    if qtd <= 5:
        return "1-5"
    return "6+"


def formatar_texto_sugestao(item: Dict[str, Any]) -> str:
    """Formata resumo textual limpo da sugestão para cópia em 1 clique ou corpo de e-mail."""
    cat = str(item.get("categoria") or "ideia_funcionalidade")
    imp = str(item.get("impacto") or "semanal")
    obj = str(item.get("objetivo_aluno") or "")
    linhas = [
        f"[Prancheta Civil {item.get('versao_app') or '3.0.0-prisma'}] Sugestão #{item.get('id', '-')}",
        f"Data/Hora: {item.get('criado_em') or ''}",
        f"Categoria: {ROTULOS_CATEGORIA_SUGESTAO.get(cat, cat)}",
        f"Impacto: {ROTULOS_IMPACTO_SUGESTAO.get(imp, imp)}",
        f"Etapa Ativa: {item.get('periodo_ativo') or 'P5'}",
    ]
    if item.get("area_app"):
        linhas.append(f"Área do App: {item['area_app']}")
    if item.get("disciplina_nome"):
        linhas.append(f"Matéria Relacionada: {item['disciplina_nome']}")
    if item.get("nome_aluno") or item.get("instituicao_aluno") or item.get("unidade_aluno"):
        ident = " · ".join(
            p
            for p in (
                str(item.get("nome_aluno") or "").strip(),
                str(item.get("instituicao_aluno") or "").strip(),
                str(item.get("unidade_aluno") or "").strip(),
            )
            if p
        )
        linhas.append(f"Estudante: {ident}")
    if obj:
        linhas.append(f"Foco Atual: {ROTULOS_OBJETIVO_ALUNO.get(obj, obj)}")
    if item.get("aceita_retorno") and item.get("email_aluno"):
        linhas.append(f"Contato p/ Retorno (LGPD autorizado): {item['email_aluno']}")
    else:
        linhas.append(
            f"Retorno Autorizado (LGPD): {'Sim' if item.get('aceita_retorno') else 'Não'}"
        )
    linhas.extend(
        [
            "",
            "Relato / Sugestão:",
            str(item.get("relato") or "").strip(),
            "",
            (
                "Diagnóstico Local Automático: "
                f"aba={item.get('contexto_aba') or '-'} | "
                f"tema={item.get('tema_visual') or '-'} | "
                f"tela={item.get('dispositivo_viewport') or '-'} | "
                f"estudos={item.get('faixa_uso_estudos') or '0'}"
            ),
        ]
    )
    return "\n".join(linhas)


def registrar_sugestao_melhoria(
    dados: Dict[str, Any],
    usuario_sessao: str = "",
) -> Dict[str, Any]:
    """Valida domínios estritos e persiste sugestão de melhoria + telemetria local em `sugestoes_melhoria`."""
    if not isinstance(dados, dict):
        raise ValueError("Os dados da sugestão devem ser um objeto JSON.")

    categoria = str(dados.get("categoria") or "").strip().lower()
    if categoria not in CATEGORIAS_SUGESTAO_VALIDAS:
        raise ValueError(
            "Categoria inválida. Use: ideia_funcionalidade, conteudo_materia_nbr, usabilidade_tela, erro_bug_ocr ou elogio."
        )

    impacto = str(dados.get("impacto") or "semanal").strip().lower()
    if impacto not in IMPACTOS_SUGESTAO_VALIDOS:
        raise ValueError("Impacto inválido. Use: detalhe, semanal ou essencial_provas.")

    relato = str(dados.get("relato") or "").strip()
    if len(relato) < 10 or len(relato) > 2000:
        raise ValueError("O relato da sugestão deve ter entre 10 e 2000 caracteres.")

    perfil_atual = obter_perfil_aluno()
    parcial_perfil: Dict[str, Any] = {}

    if "nome_aluno" in dados:
        nome_aluno = str(dados.get("nome_aluno") or "").strip()
        if len(nome_aluno) > 120:
            raise ValueError("O nome do estudante deve ter no máximo 120 caracteres.")
        if nome_aluno:
            parcial_perfil["nome_aluno"] = nome_aluno
    else:
        nome_aluno = perfil_atual["nome_aluno"]

    if "email_aluno" in dados:
        email_aluno = str(dados.get("email_aluno") or "").strip()
        if email_aluno and (
            "@" not in email_aluno
            or "." not in email_aluno.split("@", 1)[-1]
            or len(email_aluno) > 120
        ):
            raise ValueError("Informe um endereço de e-mail válido.")
        if email_aluno:
            parcial_perfil["email_aluno"] = email_aluno
    else:
        email_aluno = perfil_atual["email_aluno"]

    if "instituicao_aluno" in dados:
        instituicao_aluno = str(dados.get("instituicao_aluno") or "").strip()
        if len(instituicao_aluno) > 140:
            raise ValueError("A instituição deve ter no máximo 140 caracteres.")
        if instituicao_aluno:
            parcial_perfil["instituicao_aluno"] = instituicao_aluno
    else:
        instituicao_aluno = perfil_atual["instituicao_aluno"]

    if "unidade_aluno" in dados:
        unidade_aluno = str(dados.get("unidade_aluno") or "").strip()
        if len(unidade_aluno) > 120:
            raise ValueError("A unidade ou campus deve ter no máximo 120 caracteres.")
        if unidade_aluno:
            parcial_perfil["unidade_aluno"] = unidade_aluno
    else:
        unidade_aluno = perfil_atual["unidade_aluno"]

    if "objetivo_aluno" in dados:
        objetivo_aluno = str(dados.get("objetivo_aluno") or "").strip().lower()
        if objetivo_aluno not in OBJETIVOS_ALUNO_VALIDOS:
            raise ValueError(
                "Objetivo inválido. Use: vestibular, ciclo_basico, calculo_projetos, estagio_obra ou tcc."
            )
        if objetivo_aluno:
            parcial_perfil["objetivo_aluno"] = objetivo_aluno
    else:
        objetivo_aluno = perfil_atual["objetivo_aluno"]

    if parcial_perfil and bool(dados.get("salvar_perfil", True)):
        perfil_atual = salvar_perfil_aluno(parcial_perfil)

    if "periodo_ativo" in dados and str(dados.get("periodo_ativo") or "").strip():
        periodo_ativo = str(dados.get("periodo_ativo") or "").strip().upper()
        if periodo_ativo not in PERIODOS_ATIVOS_VALIDOS:
            raise ValueError("Período ativo inválido na sugestão.")
    else:
        periodo_ativo = perfil_atual["periodo_ativo"]

    area_app = str(dados.get("area_app") or "Geral").strip()[:80]
    disciplina_nome = str(dados.get("disciplina_nome") or "").strip()[:120]
    aceita_retorno_raw = dados.get("aceita_retorno", False)
    if isinstance(aceita_retorno_raw, str):
        aceita_retorno = 1 if aceita_retorno_raw.strip().lower() in ("1", "true", "sim", "yes") else 0
    else:
        aceita_retorno = 1 if bool(aceita_retorno_raw) else 0

    contexto_aba = str(dados.get("contexto_aba") or "tab-antipdf").strip()[:60] or "tab-antipdf"
    tema_visual = str(dados.get("tema_visual") or "dark-ag").strip()[:40] or "dark-ag"
    dispositivo_viewport = str(dados.get("dispositivo_viewport") or "desktop").strip()[:40] or "desktop"
    versao_app = str(dados.get("versao_app") or "3.0.0-prisma").strip()[:30] or "3.0.0-prisma"
    usuario_limpo = str(usuario_sessao or "local").strip()[:80]

    faixa_raw = str(dados.get("faixa_uso_estudos") or "").strip()
    if faixa_raw and faixa_raw not in FAIXAS_USO_ESTUDOS_VALIDAS:
        raise ValueError("Faixa de uso de estudos inválida. Use: '0', '1-5' ou '6+'.")

    conn = obter_conexao()
    try:
        faixa_uso = faixa_raw or _calcular_faixa_uso_estudos(conn)
        criado_em = _agora_str()
        cur = conn.execute(
            """
            INSERT INTO sugestoes_melhoria (
                usuario_sessao, nome_aluno, email_aluno, instituicao_aluno, unidade_aluno,
                objetivo_aluno, periodo_ativo, categoria, area_app, disciplina_nome,
                relato, impacto, aceita_retorno, contexto_aba, tema_visual,
                dispositivo_viewport, faixa_uso_estudos, versao_app, criado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                usuario_limpo,
                nome_aluno,
                email_aluno,
                instituicao_aluno,
                unidade_aluno,
                objetivo_aluno,
                periodo_ativo,
                categoria,
                area_app,
                disciplina_nome,
                relato,
                impacto,
                aceita_retorno,
                contexto_aba,
                tema_visual,
                dispositivo_viewport,
                faixa_uso,
                versao_app,
                criado_em,
            ),
        )
        conn.commit()
        novo_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM sugestoes_melhoria WHERE id = ?;", (novo_id,)).fetchone()
        item = dict(row)
    finally:
        conn.close()

    item["texto_formatado"] = formatar_texto_sugestao(item)
    return item


def listar_sugestoes_melhoria(limite: int = 50) -> List[Dict[str, Any]]:
    """Lista o histórico local de sugestões de melhoria em ordem decrescente de criação."""
    teto = max(1, min(200, int(limite or 50)))
    conn = obter_conexao()
    try:
        rows = conn.execute(
            "SELECT * FROM sugestoes_melhoria ORDER BY id DESC LIMIT ?;",
            (teto,),
        ).fetchall()
        itens = [dict(r) for r in rows]
    finally:
        conn.close()

    for item in itens:
        item["texto_formatado"] = formatar_texto_sugestao(item)
    return itens


def notificacao_coord_configurada() -> bool:
    """Retorna `True` somente quando `PRANCHETA_NOTIFY_EMAIL` e `PRANCHETA_SMTP_HOST` estão configurados."""
    dest = os.environ.get("PRANCHETA_NOTIFY_EMAIL", "").strip()
    host = os.environ.get("PRANCHETA_SMTP_HOST", "").strip()
    return bool(dest and host)


def _sanitizar_header_smtp(valor: str, max_len: int = 180) -> str:
    limpo = str(valor or "").replace("\r", " ").replace("\n", " ").replace("\x00", " ")
    return " ".join(limpo.split())[:max_len]


def _enviar_email_smtp_sync(assunto: str, corpo: str) -> None:
    """Rotina interna síncrona executada em thread daemon (timeout=8s, falha 100% silenciosa)."""
    try:
        dest = _sanitizar_header_smtp(os.environ.get("PRANCHETA_NOTIFY_EMAIL", ""), 160)
        host = os.environ.get("PRANCHETA_SMTP_HOST", "").strip()
        if not dest or not host:
            return
        porta_raw = os.environ.get("PRANCHETA_SMTP_PORT", "587").strip() or "587"
        porta = int(porta_raw) if porta_raw.isdigit() else 587
        usuario_smtp = os.environ.get("PRANCHETA_SMTP_USER", "").strip()
        senha_smtp = os.environ.get("PRANCHETA_SMTP_PASS", "")
        remetente = _sanitizar_header_smtp(
            os.environ.get("PRANCHETA_SMTP_FROM", "").strip() or usuario_smtp or dest,
            160,
        )

        msg = EmailMessage()
        msg["Subject"] = _sanitizar_header_smtp(assunto, 180)
        msg["From"] = remetente
        msg["To"] = dest
        msg.set_content(str(corpo or ""), charset="utf-8")

        ctx = ssl.create_default_context()
        if porta == 465:
            with smtplib.SMTP_SSL(host, porta, timeout=8, context=ctx) as srv:
                if usuario_smtp and senha_smtp:
                    srv.login(usuario_smtp, senha_smtp)
                srv.send_message(msg)
        else:
            with smtplib.SMTP(host, porta, timeout=8) as srv:
                srv.ehlo()
                srv.starttls(context=ctx)
                srv.ehlo()
                if usuario_smtp and senha_smtp:
                    srv.login(usuario_smtp, senha_smtp)
                srv.send_message(msg)
    except Exception:
        # Falha de rede/SMTP jamais afeta ou expõe erro ao estudante
        pass


def disparar_notificacao_coord_async(evento: str, payload: Dict[str, Any]) -> bool:
    """
    Dispara notificação assíncrona em background via SMTP TLS (RN-034 / LGPD Art. 7º, I):
    - `evento == 'perfil'`: exige `aceite_lgpd_perfil == '1'` e ao menos 1 dado acadêmico preenchido.
    - `evento == 'sugestao'`: exige opt-in explícito `aceita_retorno == 1` (bloqueia envio se falso/0).
    Retorna `True` se a thread foi agendada, `False` caso contrário.
    """
    if not notificacao_coord_configurada() or not isinstance(payload, dict):
        return False

    if evento == "perfil":
        if _normalizar_flag_zero_um(payload.get("aceite_lgpd_perfil")) != "1":
            return False
        tem_dado = any(
            str(payload.get(k) or "").strip()
            for k in ("nome_aluno", "email_aluno", "instituicao_aluno", "unidade_aluno")
        )
        if not tem_dado:
            return False
        etapa = str(payload.get("periodo_ativo") or "P5").strip()
        inst = str(payload.get("instituicao_aluno") or "Não informada").strip()
        unid = str(payload.get("unidade_aluno") or "Não informada").strip()
        obj = str(payload.get("objetivo_aluno") or "").strip()
        assunto = f"[Prancheta Civil] Perfil Acadêmico ({etapa} · {inst[:48]})"
        corpo = "\n".join(
            [
                "[Prancheta Civil 3.0] Atualização de Perfil Acadêmico (Consentimento LGPD ativo)",
                f"Nome: {str(payload.get('nome_aluno') or 'Não informado').strip()}",
                f"E-mail: {str(payload.get('email_aluno') or 'Não informado').strip()}",
                f"Faculdade / Instituição: {inst}",
                f"Unidade / Campus: {unid}",
                f"Etapa Ativa: {etapa}",
                f"Objetivo: {ROTULOS_OBJETIVO_ALUNO.get(obj, obj or 'Não informado')}",
            ]
        )
    elif evento == "sugestao":
        item_copia = dict(payload)
        if (
            not item_copia.get("aceita_retorno")
            or _normalizar_flag_zero_um(item_copia.get("aceita_retorno")) != "1"
        ):
            return False
        cat = str(item_copia.get("categoria") or "sugestao")
        etapa = str(item_copia.get("periodo_ativo") or "P5")
        assunto = f"[Prancheta Civil] Nova Sugestão ({ROTULOS_CATEGORIA_SUGESTAO.get(cat, cat)} · {etapa})"
        corpo = formatar_texto_sugestao(item_copia)
    else:
        return False

    th = threading.Thread(
        target=_enviar_email_smtp_sync,
        args=(assunto, corpo),
        daemon=True,
    )
    th.start()
    return True


# ==============================================================================
# SUB-ROTINAS DE TAREFAS E CRONOGRAMA
# ==============================================================================

def listar_tarefas(conn: Optional[sqlite3.Connection] = None) -> List[Dict[str, Any]]:
    """Lista todas as tarefas ordenadas por status (pendentes primeiro) e prazo."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            """
            SELECT
                t.*,
                d.nome AS disciplina_nome,
                d.cor AS disciplina_cor,
                d.pct_teoria AS disciplina_pct_teoria,
                d.pct_calculo AS disciplina_pct_calculo,
                d.sync_uuid AS disciplina_sync_uuid
            FROM tarefas t
            JOIN disciplinas d ON d.id = t.disciplina_id
            ORDER BY t.concluida ASC, t.prazo ASC, t.id DESC;
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        if fechar:
            c.close()


def criar_tarefa(
    disciplina_id: int,
    titulo: str,
    tipo: str,
    prazo: str,
    prioridade: str = "Média",
    tempo_estimado_min: int = 60,
) -> Dict[str, Any]:
    """Grava uma nova prova, lista ou estudo no cronograma."""
    agora_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    agora_utc = _agora_utc_iso()
    novo_uuid = str(uuid.uuid4())
    conn = obter_conexao()
    try:
        cur = conn.execute(
            """
            INSERT INTO tarefas (
                disciplina_id, titulo, tipo, prazo, prioridade, tempo_estimado_min,
                concluida, criada_em, sync_uuid, atualizado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?);
            """,
            (
                int(disciplina_id),
                titulo.strip(),
                tipo.strip(),
                prazo.strip(),
                prioridade.strip(),
                int(tempo_estimado_min),
                agora_str,
                novo_uuid,
                agora_utc,
            ),
        )
        conn.commit()
        row = conn.execute(
            """
            SELECT t.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.pct_teoria AS disciplina_pct_teoria, d.pct_calculo AS disciplina_pct_calculo
            FROM tarefas t
            JOIN disciplinas d ON d.id = t.disciplina_id
            WHERE t.id = ?;
            """,
            (cur.lastrowid,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def alternar_tarefa_concluida(tarefa_id: int) -> Optional[Dict[str, Any]]:
    """Marca/desmarca uma tarefa como estudada e atualiza horas da disciplina."""
    conn = obter_conexao()
    try:
        atual = conn.execute("SELECT * FROM tarefas WHERE id = ?;", (tarefa_id,)).fetchone()
        if not atual:
            return None

        novo_status = 0 if atual["concluida"] == 1 else 1
        agora_utc = _agora_utc_iso()
        conn.execute(
            "UPDATE tarefas SET concluida = ?, atualizado_em = ? WHERE id = ?;",
            (novo_status, agora_utc, tarefa_id),
        )

        # Ao concluir, credita o tempo exato em horas (4 casas decimais para evitar erro em 1/3h e 2/3h)
        delta_horas = float(atual["tempo_estimado_min"]) / 60.0
        if novo_status == 1:
            conn.execute(
                "UPDATE disciplinas SET horas_estudadas = ROUND(horas_estudadas + ?, 4), atualizado_em = ? WHERE id = ?;",
                (delta_horas, agora_utc, atual["disciplina_id"]),
            )
        else:
            conn.execute(
                "UPDATE disciplinas SET horas_estudadas = MAX(0, ROUND(horas_estudadas - ?, 4)), atualizado_em = ? WHERE id = ?;",
                (delta_horas, agora_utc, atual["disciplina_id"]),
            )

        conn.commit()
        row = conn.execute(
            """
            SELECT t.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.pct_teoria AS disciplina_pct_teoria, d.pct_calculo AS disciplina_pct_calculo
            FROM tarefas t
            JOIN disciplinas d ON d.id = t.disciplina_id
            WHERE t.id = ?;
            """,
            (tarefa_id,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def editar_tarefa(
    tarefa_id: int,
    disciplina_id: int,
    titulo: str,
    tipo: str,
    prazo: str,
    prioridade: str = "Média",
    tempo_estimado_min: int = 60,
) -> Optional[Dict[str, Any]]:
    """Atualiza uma tarefa ou prova existente no cronograma (FURO-11)."""
    conn = obter_conexao()
    try:
        cur = conn.execute(
            """
            UPDATE tarefas
            SET disciplina_id = ?, titulo = ?, tipo = ?, prazo = ?, prioridade = ?,
                tempo_estimado_min = ?, atualizado_em = ?
            WHERE id = ?;
            """,
            (
                int(disciplina_id),
                titulo.strip(),
                tipo.strip(),
                prazo.strip(),
                prioridade.strip(),
                max(10, min(600, int(tempo_estimado_min))),
                _agora_utc_iso(),
                int(tarefa_id),
            ),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            """
            SELECT t.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.pct_teoria AS disciplina_pct_teoria, d.pct_calculo AS disciplina_pct_calculo
            FROM tarefas t
            JOIN disciplinas d ON d.id = t.disciplina_id
            WHERE t.id = ?;
            """,
            (int(tarefa_id),),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def excluir_tarefa(tarefa_id: int) -> bool:
    """Remove uma tarefa do banco local e registra tombstone para sincronização v3.1."""
    conn = obter_conexao()
    try:
        alvo = conn.execute("SELECT sync_uuid FROM tarefas WHERE id = ?;", (tarefa_id,)).fetchone()
        cur = conn.execute("DELETE FROM tarefas WHERE id = ?;", (tarefa_id,))
        if cur.rowcount > 0 and alvo and str(alvo["sync_uuid"] or "").strip():
            _registrar_tombstones_conn(conn, [("tarefa", str(alvo["sync_uuid"]))])
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


# ==============================================================================
# SUB-ROTINAS DO ACERVO "ANTI-PDF" (RESUMOS SALVOS)
# ==============================================================================

def salvar_resumo_antipdf(
    disciplina_id: Optional[int],
    titulo: str,
    origem_arquivo: str,
    texto_original: str,
    resultado_estudo: Dict[str, Any],
    tipo_fonte: str = "pdf_txt",
    url_imagem: str = "",
    ocr_meta: Optional[Dict[str, Any]] = None,
    flag_prova: int = 0,
    sync_uuid_override: Optional[str] = None,
    anotacoes_iniciais: str = "",
) -> Dict[str, Any]:
    """Persiste no SQLite todo o estudo gerado (PDF, TXT ou Foto da Lousa via OCR) com trilha PRISMA."""
    agora_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    agora_utc = _agora_utc_iso()
    resumo_uuid = str(sync_uuid_override or "").strip() or str(uuid.uuid4())
    trecho = texto_original.strip()[:60000]
    resumo_direto_norm = _normalizar_rotulos_legados_prisma(resultado_estudo["resumo_direto"])
    perguntas_norm = _normalizar_rotulos_legados_prisma(resultado_estudo["perguntas_fixacao"])
    orient_norm = _normalizar_subchaves_orientacao_prisma(
        _normalizar_rotulos_legados_prisma(resultado_estudo.get("orientacao_prisma", {}))
    )
    trilha_prisma = _normalizar_subchaves_trilha_prisma(
        _normalizar_rotulos_legados_prisma(resultado_estudo.get("trilha_prisma") or {})
    )

    proposito_auto = "redacao_enem" if trilha_prisma.get("modo_redacao_enem") else ""

    conn = obter_conexao()
    try:
        cur = conn.execute(
            """
            INSERT INTO resumos_antipdf (
                disciplina_id, titulo, origem_arquivo, texto_original_trecho,
                resumo_direto, mapa_mental, formulas_obra, perguntas_fixacao,
                orientacao_prisma, modo_geracao, revisado, criado_em,
                tipo_fonte, url_imagem, ocr_meta, flag_prova, dominio_pct,
                trilha_prisma_json, fet_scores_json, fase_prisma_atual, intencao_proposito,
                anotacoes_aluno, sync_uuid, atualizado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, 0, ?, '{}', 1, ?, ?, ?, ?);
            """,
            (
                int(disciplina_id) if disciplina_id else None,
                titulo.strip(),
                origem_arquivo.strip(),
                trecho,
                json.dumps(resumo_direto_norm, ensure_ascii=False),
                resultado_estudo["mapa_mental"],
                json.dumps(resultado_estudo["formulas_obra"], ensure_ascii=False),
                json.dumps(perguntas_norm, ensure_ascii=False),
                json.dumps(orient_norm, ensure_ascii=False),
                resultado_estudo.get("modo_geracao", "Motor Local · Metodologia PRISMA"),
                agora_str,
                tipo_fonte,
                url_imagem,
                json.dumps(ocr_meta or {}, ensure_ascii=False),
                1 if flag_prova else 0,
                json.dumps(trilha_prisma, ensure_ascii=False),
                proposito_auto,
                str(anotacoes_iniciais or "").strip()[:8000],
                resumo_uuid,
                agora_utc,
            ),
        )
        novo_id = cur.lastrowid

        # Pré-cria as 3 estações socráticas persistidas no SQLite (FURO-02)
        estacoes_def = trilha_prisma.get("estacoes_output") or []
        padroes = [
            (0, "input", "I3"),
            (1, "elaboracao", "E1"),
            (2, "saida", "E3"),
        ]
        for idx, fase_pad, func_pad in padroes:
            est_info = estacoes_def[idx] if idx < len(estacoes_def) else {}
            conn.execute(
                """
                INSERT OR IGNORE INTO prisma_estacoes_estudo (
                    resumo_id, estacao_idx, fase_foco, funcao_cognitiva,
                    rascunho_aluno, checks_pre_saida_json, nivel_pista_usado,
                    avaliacao_aluno, fase_gargalo, resposta_remediacao,
                    tempo_reflexao_seg, sync_uuid, atualizado_em
                )
                VALUES (?, ?, ?, ?, '', '[false,false,false]', 0, 0, '', '', 0.0, ?, ?);
                """,
                (
                    novo_id,
                    idx,
                    str(est_info.get("fase_foco") or fase_pad),
                    str(est_info.get("funcao_cognitiva") or func_pad),
                    _uuid_deterministico_sync("estacao", f"{resumo_uuid}:{idx}"),
                    agora_utc,
                ),
            )
        conn.commit()
    finally:
        conn.close()

    if url_imagem:
        aplicar_buffer_fotos_lousa()
    return obter_resumo_por_id(novo_id)


def aplicar_buffer_fotos_lousa() -> int:
    """
    Aplica o buffer rotativo FIFO de fotos de lousa quando `PRANCHETA_MAX_FOTOS_BUFFER > 0`:
    mantém apenas as N imagens mais recentes em disco e descarta apenas o arquivo físico
    das mais antigas (`url_imagem = ''`), preservando 100% do resumo, fórmulas e texto OCR.
    Retorna quantas imagens foram descartadas.
    """
    try:
        limite = max(0, int(os.environ.get("PRANCHETA_MAX_FOTOS_BUFFER", "0").strip() or "0"))
    except ValueError:
        limite = 0
    if limite <= 0:
        return 0

    descartadas = 0
    lousas_dir = obter_diretorio_dados() / "lousas"
    conn = obter_conexao()
    try:
        rows = conn.execute(
            """
            SELECT id, url_imagem
            FROM resumos_antipdf
            WHERE url_imagem IS NOT NULL AND url_imagem != ''
            ORDER BY id DESC;
            """
        ).fetchall()

        mantidas_urls = {str(r["url_imagem"]) for r in rows[:limite]}
        excedentes = rows[limite:]
        for r in excedentes:
            url_ant = str(r["url_imagem"])
            conn.execute(
                "UPDATE resumos_antipdf SET url_imagem = '' WHERE id = ?;",
                (int(r["id"]),),
            )
            if url_ant.startswith("/lousas/") and url_ant not in mantidas_urls:
                nome_arq = Path(url_ant.replace("/lousas/", "")).name
                alvo = lousas_dir / nome_arq
                try:
                    if alvo.exists() and alvo.is_file():
                        alvo.unlink()
                except OSError:
                    pass
            descartadas += 1

        if excedentes:
            conn.commit()
        return descartadas
    finally:
        conn.close()


_PAUSA_LEGADA_CLEAN_RE = re.compile(
    r"\bPausa de (?!Ativa[çc][ãa]o)[A-Za-zÀ-ÖØ-öø-ÿ]+\s*\(15s\):"
)
_ESTACOES_PADROES_TUPLAS = (
    (0, "input", "I3"),
    (1, "elaboracao", "E1"),
    (2, "saida", "E3"),
)


def _normalizar_rotulos_legados_prisma(valor: Any) -> Any:
    """Normaliza rótulos legados pré-IMP-006 em estudos persistidos de forma 100% Clean-Room."""
    if isinstance(valor, str):
        return _PAUSA_LEGADA_CLEAN_RE.sub("Pausa de Ativação Socrática (15s):", valor)
    if isinstance(valor, dict):
        return {k: _normalizar_rotulos_legados_prisma(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_normalizar_rotulos_legados_prisma(elem) for elem in valor]
    return valor


def _normalizar_subchaves_orientacao_prisma(orient: Any) -> Dict[str, Any]:
    if not isinstance(orient, dict):
        return {}
    novo = dict(orient)
    if not novo.get("conexao_interdisciplinar"):
        val_leg = next((v for k, v in novo.items() if str(k).startswith("transc") and v), "")
        if val_leg:
            novo["conexao_interdisciplinar"] = val_leg
    if not novo.get("foco_objetivo"):
        val_leg = next((v for k, v in novo.items() if str(k).startswith("intenc") and v), "")
        if val_leg:
            novo["foco_objetivo"] = val_leg
    for k_old in [k for k in list(novo.keys()) if str(k).startswith(("transc", "intenc"))]:
        novo.pop(k_old, None)
    return novo


def _normalizar_subchaves_trilha_prisma(trilha: Any) -> Dict[str, Any]:
    if not isinstance(trilha, dict):
        return {}
    novo = dict(trilha)
    if not novo.get("desafio_transferencia"):
        val_tr = next((v for k, v in novo.items() if str(k).startswith("desafio_transc") and v), None)
        if val_tr:
            novo["desafio_transferencia"] = val_tr
    for k_old in [k for k in list(novo.keys()) if str(k).startswith("desafio_transc")]:
        novo.pop(k_old, None)
    return novo


def _normalizar_json_campo_ingestao(valor_bruto: Any, fallback: Any, tipo_campo: str = "") -> str:
    """Normaliza campo JSON em ingestão/restore/sync antes de persistir no SQLite."""
    if isinstance(valor_bruto, str):
        try:
            obj = json.loads(valor_bruto or "")
        except Exception:
            obj = fallback
    elif valor_bruto is None:
        obj = fallback
    else:
        obj = valor_bruto
    obj_norm = _normalizar_rotulos_legados_prisma(obj)
    if tipo_campo == "orientacao":
        obj_norm = _normalizar_subchaves_orientacao_prisma(obj_norm)
    elif tipo_campo == "trilha":
        obj_norm = _normalizar_subchaves_trilha_prisma(obj_norm)
    return json.dumps(obj_norm, ensure_ascii=False)


def _migracao_clean_room_json_ativa(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT valor FROM configuracoes WHERE chave = 'migracao_clean_room_json_v1';"
    ).fetchone()
    return bool(row and str(row["valor"]).strip() == "1")


def _executar_migracao_clean_room_json_v1(conn: sqlite3.Connection) -> None:
    """
    Migração única no boot (`migracao_clean_room_json_v1 = '1'`):
    normaliza definitivamente `resumo_direto`, `perguntas_fixacao`, `orientacao_prisma` e
    `trilha_prisma_json` (incluindo subchaves `transc*` e `intenc*`), eliminando varredura
    recursiva repetida a cada `listar_resumos_antipdf()`.
    """
    if _migracao_clean_room_json_ativa(conn):
        return
    rows = conn.execute(
        """
        SELECT id, resumo_direto, perguntas_fixacao, orientacao_prisma, trilha_prisma_json
        FROM resumos_antipdf;
        """
    ).fetchall()
    for r in rows:
        rid = int(r["id"])
        rd_ant = str(r["resumo_direto"] or "[]")
        pf_ant = str(r["perguntas_fixacao"] or "[]")
        or_ant = str(r["orientacao_prisma"] or "{}")
        tr_ant = str(r["trilha_prisma_json"] or "{}")

        rd_nov = _normalizar_json_campo_ingestao(rd_ant, [])
        pf_nov = _normalizar_json_campo_ingestao(pf_ant, [])
        or_nov = _normalizar_json_campo_ingestao(or_ant, {}, tipo_campo="orientacao")
        tr_nov = _normalizar_json_campo_ingestao(tr_ant, {}, tipo_campo="trilha")

        if (rd_nov, pf_nov, or_nov, tr_nov) != (rd_ant, pf_ant, or_ant, tr_ant):
            conn.execute(
                """
                UPDATE resumos_antipdf
                SET resumo_direto = ?, perguntas_fixacao = ?, orientacao_prisma = ?, trilha_prisma_json = ?
                WHERE id = ?;
                """,
                (rd_nov, pf_nov, or_nov, tr_nov, rid),
            )
    conn.execute(
        """
        INSERT INTO configuracoes (chave, valor) VALUES ('migracao_clean_room_json_v1', '1')
        ON CONFLICT(chave) DO UPDATE SET valor = '1';
        """
    )
    conn.commit()


def _garantir_estacoes_persistidas_conn(
    conn: sqlite3.Connection,
    resumo_id: int,
    sync_uuid_resumo: str = "",
    trilha_prisma: Optional[Dict[str, Any]] = None,
    ts_utc: str = "",
) -> None:
    """Garante as 3 linhas em `prisma_estacoes_estudo` exclusivamente em fluxos de escrita/boot."""
    rid = int(resumo_id)
    su_base = str(sync_uuid_resumo or "").strip()
    if not su_base:
        row_su = conn.execute("SELECT sync_uuid FROM resumos_antipdf WHERE id = ?;", (rid,)).fetchone()
        su_base = str((row_su["sync_uuid"] if row_su else "") or "").strip() or f"resumo-{rid}"
    agora_u = str(ts_utc or "").strip() or _agora_utc_iso()
    estacoes_def = (trilha_prisma or {}).get("estacoes_output") if isinstance(trilha_prisma, dict) else None
    estacoes_lista = estacoes_def if isinstance(estacoes_def, list) else []
    for idx, fase_pad, func_pad in _ESTACOES_PADROES_TUPLAS:
        est_info = estacoes_lista[idx] if idx < len(estacoes_lista) and isinstance(estacoes_lista[idx], dict) else {}
        conn.execute(
            """
            INSERT OR IGNORE INTO prisma_estacoes_estudo (
                resumo_id, estacao_idx, fase_foco, funcao_cognitiva,
                rascunho_aluno, checks_pre_saida_json, nivel_pista_usado,
                avaliacao_aluno, fase_gargalo, resposta_remediacao,
                tempo_reflexao_seg, sync_uuid, atualizado_em
            )
            VALUES (?, ?, ?, ?, '', '[false,false,false]', 0, 0, '', '', 0.0, ?, ?);
            """,
            (
                rid,
                idx,
                str(est_info.get("fase_foco") or fase_pad),
                str(est_info.get("funcao_cognitiva") or func_pad),
                _uuid_deterministico_sync("estacao", f"{su_base}:{idx}"),
                agora_u,
            ),
        )


def _backfill_estacoes_prisma_faltantes(conn: sqlite3.Connection) -> None:
    """Backfill idempotente no boot para qualquer `resumos_antipdf` legado sem 3 estações."""
    rows_faltantes = conn.execute(
        """
        SELECT r.id, r.sync_uuid, r.trilha_prisma_json, r.atualizado_em
        FROM resumos_antipdf r
        WHERE (SELECT COUNT(*) FROM prisma_estacoes_estudo e WHERE e.resumo_id = r.id) < 3;
        """
    ).fetchall()
    if not rows_faltantes:
        return
    for r in rows_faltantes:
        try:
            trilha_obj = json.loads(str(r["trilha_prisma_json"] or "{}"))
        except Exception:
            trilha_obj = {}
        _garantir_estacoes_persistidas_conn(
            conn,
            int(r["id"]),
            sync_uuid_resumo=str(r["sync_uuid"] or ""),
            trilha_prisma=trilha_obj if isinstance(trilha_obj, dict) else {},
            ts_utc=_normalizar_ts_utc(r["atualizado_em"]),
        )
    conn.commit()


def _estacoes_padrao_memoria(resumo_id: int) -> List[Dict[str, Any]]:
    """Devolve as 3 estações padrão em memória sem gravar no SQLite durante leituras GET."""
    rid = int(resumo_id or 0)
    return [
        {
            "id": 0,
            "resumo_id": rid,
            "estacao_idx": idx,
            "fase_foco": fase_pad,
            "funcao_cognitiva": func_pad,
            "rascunho_aluno": "",
            "checks_pre_saida_json": "[false,false,false]",
            "checks_pre_saida": [False, False, False],
            "nivel_pista_usado": 0,
            "avaliacao_aluno": 0,
            "fase_gargalo": "",
            "resposta_remediacao": "",
            "tempo_reflexao_seg": 0.0,
            "sync_uuid": "",
            "atualizado_em": "",
        }
        for idx, fase_pad, func_pad in _ESTACOES_PADROES_TUPLAS
    ]


def _deserializar_resumo(
    row: sqlite3.Row,
    estacoes: Optional[List[Dict[str, Any]]] = None,
    aplicar_normalizacao_legada: bool = True,
    omitir_texto_original: bool = False,
) -> Dict[str, Any]:
    """Converte as colunas JSON salvas no SQLite para estruturas Python sem chaves duplicadas."""
    item = dict(row)
    rd_parsed = json.loads(item["resumo_direto"])
    item["resumo_direto"] = (
        _normalizar_rotulos_legados_prisma(rd_parsed) if aplicar_normalizacao_legada else rd_parsed
    )

    bruto_fet = item.pop("fet_scores_json", None) or "{}"
    try:
        item["fet_scores"] = json.loads(bruto_fet)
    except Exception:
        item["fet_scores"] = {}

    if omitir_texto_original:
        texto_orig = str(item.pop("texto_original_trecho", "") or "")
        for chave_pesada in (
            "trilha_prisma_json",
            "perguntas_fixacao",
            "formulas_obra",
            "orientacao_prisma",
            "mapa_mental",
            "ocr_meta",
        ):
            item.pop(chave_pesada, None)
        item["texto_original_omitido"] = True
        item["texto_original_chars"] = len(texto_orig)
        if estacoes is not None:
            item["estacoes_prisma"] = estacoes if estacoes else _estacoes_padrao_memoria(int(item.get("id") or 0))
        return item

    pf_parsed = json.loads(item["perguntas_fixacao"])
    item["formulas_obra"] = json.loads(item["formulas_obra"])
    item["perguntas_fixacao"] = (
        _normalizar_rotulos_legados_prisma(pf_parsed) if aplicar_normalizacao_legada else pf_parsed
    )
    for campo_json in ("orientacao_prisma", "ocr_meta", "trilha_prisma_json"):
        bruto = item.get(campo_json) or "{}"
        try:
            parsed_campo = json.loads(bruto)
        except Exception:
            parsed_campo = {}
        if aplicar_normalizacao_legada and campo_json in ("orientacao_prisma", "trilha_prisma_json"):
            parsed_campo = _normalizar_rotulos_legados_prisma(parsed_campo)
        item[campo_json] = parsed_campo

    item["trilha_prisma"] = item.pop("trilha_prisma_json", {})

    if aplicar_normalizacao_legada:
        item["orientacao_prisma"] = _normalizar_subchaves_orientacao_prisma(item.get("orientacao_prisma"))
        item["trilha_prisma"] = _normalizar_subchaves_trilha_prisma(item.get("trilha_prisma"))

    trilha = item.get("trilha_prisma")
    if isinstance(trilha, dict) and not trilha.get("desafio_agentico"):
        from .motor_prisma import gerar_desafio_orquestracao_agentica

        trilha["desafio_agentico"] = gerar_desafio_orquestracao_agentica(
            titulo=str(item.get("titulo") or ""),
            disciplina_nome=str(item.get("disciplina_nome") or "Engenharia Civil"),
            termos_chave=[],
            formulas_obra=item.get("formulas_obra") or [],
            analise_estrutural=trilha.get("analise_estrutural") or {},
        )

    if estacoes is not None:
        item["estacoes_prisma"] = estacoes if estacoes else _estacoes_padrao_memoria(int(item.get("id") or 0))
    return item


def _deserializar_estacao(row: sqlite3.Row) -> Dict[str, Any]:
    est = dict(row)
    try:
        checks = json.loads(est.get("checks_pre_saida_json") or "[false,false,false]")
        if not isinstance(checks, list) or len(checks) < 3:
            checks = [False, False, False]
    except Exception:
        checks = [False, False, False]
    est["checks_pre_saida"] = [bool(c) for c in checks[:3]]
    return est


def listar_estacoes_resumo(resumo_id: int, conn: Optional[sqlite3.Connection] = None) -> List[Dict[str, Any]]:
    """Lista as 3 estações socráticas persistidas de um estudo (zero INSERT durante leituras GET)."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            "SELECT * FROM prisma_estacoes_estudo WHERE resumo_id = ? ORDER BY estacao_idx ASC;",
            (int(resumo_id),),
        ).fetchall()
        if not rows:
            return _estacoes_padrao_memoria(int(resumo_id))
        return [_deserializar_estacao(r) for r in rows]
    finally:
        if fechar:
            c.close()


def obter_resumo_por_id(
    resumo_id: int,
    conn: Optional[sqlite3.Connection] = None,
) -> Optional[Dict[str, Any]]:
    """Busca um estudo Anti-PDF específico pelo ID incluindo suas estações PRISMA (zero escrita)."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        row = c.execute(
            """
            SELECT r.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.periodo_codigo AS disciplina_periodo_codigo, d.semestre AS disciplina_semestre,
                   d.professor_nome AS disciplina_professor_nome, d.professor_email AS disciplina_professor_email,
                   d.sync_uuid AS disciplina_sync_uuid
            FROM resumos_antipdf r
            LEFT JOIN disciplinas d ON d.id = r.disciplina_id
            WHERE r.id = ?;
            """,
            (resumo_id,),
        ).fetchone()
        if not row:
            return None
        migrada = _migracao_clean_room_json_ativa(c)
        estacoes = listar_estacoes_resumo(int(resumo_id), conn=c)
        return _deserializar_resumo(
            row,
            estacoes=estacoes,
            aplicar_normalizacao_legada=not migrada,
        )
    finally:
        if fechar:
            c.close()


def listar_resumos_antipdf(
    conn: Optional[sqlite3.Connection] = None,
    omitir_texto_original: bool = False,
) -> List[Dict[str, Any]]:
    """Lista todos os materiais processados e salvos localmente (mais recentes primeiro, zero escrita)."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        migrada = _migracao_clean_room_json_ativa(c)
        rows = c.execute(
            """
            SELECT r.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.periodo_codigo AS disciplina_periodo_codigo, d.semestre AS disciplina_semestre,
                   d.professor_nome AS disciplina_professor_nome, d.professor_email AS disciplina_professor_email,
                   d.sync_uuid AS disciplina_sync_uuid
            FROM resumos_antipdf r
            LEFT JOIN disciplinas d ON d.id = r.disciplina_id
            ORDER BY r.id DESC;
            """
        ).fetchall()
        est_rows = c.execute(
            "SELECT * FROM prisma_estacoes_estudo ORDER BY resumo_id ASC, estacao_idx ASC;"
        ).fetchall()
        por_resumo: Dict[int, List[Dict[str, Any]]] = {}
        for er in est_rows:
            rid = int(er["resumo_id"])
            por_resumo.setdefault(rid, []).append(_deserializar_estacao(er))
        return [
            _deserializar_resumo(
                r,
                estacoes=por_resumo.get(int(r["id"]), []),
                aplicar_normalizacao_legada=not migrada,
                omitir_texto_original=omitir_texto_original,
            )
            for r in rows
        ]
    finally:
        if fechar:
            c.close()


def alternar_resumo_revisado(resumo_id: int) -> Optional[Dict[str, Any]]:
    """Marca/desmarca um resumo Anti-PDF como já revisado pelo aluno."""
    conn = obter_conexao()
    try:
        atual = conn.execute(
            "SELECT revisado FROM resumos_antipdf WHERE id = ?;", (resumo_id,)
        ).fetchone()
        if not atual:
            return None
        novo = 0 if atual["revisado"] == 1 else 1
        conn.execute(
            "UPDATE resumos_antipdf SET revisado = ?, atualizado_em = ? WHERE id = ?;",
            (novo, _agora_utc_iso(), resumo_id),
        )
        conn.commit()
        return obter_resumo_por_id(resumo_id)
    finally:
        conn.close()


def salvar_anotacoes_resumo(resumo_id: int, anotacoes: str) -> Optional[Dict[str, Any]]:
    """Salva anotações pessoais do aluno (dicas orais do professor, correções, lembretes de prova)."""
    texto_limpo = str(anotacoes or "").strip()[:8000]
    conn = obter_conexao()
    try:
        cur = conn.execute(
            "UPDATE resumos_antipdf SET anotacoes_aluno = ?, atualizado_em = ? WHERE id = ?;",
            (texto_limpo, _agora_utc_iso(), resumo_id),
        )
        conn.commit()
        return obter_resumo_por_id(resumo_id) if cur.rowcount > 0 else None
    finally:
        conn.close()


def salvar_mediacao_aluno(
    resumo_id: int,
    hipotese_inicial: Optional[str] = None,
    ponte_aluno: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Salva os registros ativos PRISMA do estudante: Hipótese Inicial (Etapa 1) e Conexão Interdisciplinar (Etapa 2)."""
    campos = []
    valores: List[Any] = []
    if hipotese_inicial is not None:
        campos.append("hipotese_inicial = ?")
        valores.append(str(hipotese_inicial).strip()[:2000])
    if ponte_aluno is not None:
        campos.append("ponte_aluno = ?")
        valores.append(str(ponte_aluno).strip()[:2000])
    if not campos:
        return obter_resumo_por_id(resumo_id)

    campos.append("atualizado_em = ?")
    valores.append(_agora_utc_iso())
    valores.append(int(resumo_id))
    conn = obter_conexao()
    try:
        cur = conn.execute(
            f"UPDATE resumos_antipdf SET {', '.join(campos)} WHERE id = ?;",
            valores,
        )
        conn.commit()
        return obter_resumo_por_id(resumo_id) if cur.rowcount > 0 else None
    finally:
        conn.close()


FASES_ETAPAS_VALIDAS = ("entrada", "leitura", "elaboracao", "modelagem", "saida", "verificacao")

RECOMENDACOES_ETAPAS = {
    "entrada": (
        "Seu maior ponto de alavancagem agora está na Etapa 1 (Leitura & Dados): antes de abrir contas, "
        "liste todas as variáveis dadas, desenhe o esquema e converta tudo para o SI (kN, m, kPa)."
    ),
    "elaboracao": (
        "Seu maior ponto de alavancagem agora está na Etapa 2 (Modelagem Física): antes de aplicar fórmulas, "
        "defina qual fenômeno físico governa o problema e trace o plano passo a passo."
    ),
    "saida": (
        "Seu maior ponto de alavancagem agora está na Etapa 3 (Verificação & Decisão): use a Trava Pré-Cálculo — "
        "revise sinais, expoentes e cheque se a ordem de grandeza faz sentido físico."
    ),
}


def registrar_diagnostico_etapa(
    resumo_id: Optional[int],
    disciplina_id: Optional[int],
    fase: str,
    nota: int = 50,
) -> Dict[str, Any]:
    """Registra em qual etapa de resolução (Leitura/Modelagem/Verificação) ocorreu o travamento."""
    fase_raw = str(fase or "").strip().lower()
    if fase_raw not in FASES_ETAPAS_VALIDAS:
        raise ValueError("Etapa inválida. Use: entrada/leitura, elaboracao/modelagem ou saida/verificacao.")
    fase_norm = {"leitura": "entrada", "modelagem": "elaboracao", "verificacao": "saida"}.get(fase_raw, fase_raw)
    nota_limpa = max(0, min(100, int(nota)))
    agora_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = obter_conexao()
    try:
        conn.execute(
            """
            INSERT INTO diagnosticos_etapas (resumo_id, disciplina_id, fase, nota, criado_em)
            VALUES (?, ?, ?, ?, ?);
            """,
            (
                int(resumo_id) if resumo_id else None,
                int(disciplina_id) if disciplina_id else None,
                fase_norm,
                nota_limpa,
                agora_str,
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return obter_perfil_etapas()


def obter_perfil_etapas(conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """Calcula o resumo histórico por etapa de resolução (Leitura / Modelagem / Verificação)."""
    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows = c.execute(
            "SELECT fase, COUNT(*) AS qtd FROM diagnosticos_etapas GROUP BY fase;"
        ).fetchall()
    finally:
        if fechar:
            c.close()

    contagens = {"entrada": 0, "elaboracao": 0, "saida": 0}
    for r in rows:
        f = str(r["fase"])
        if f in contagens:
            contagens[f] = int(r["qtd"])
    total = sum(contagens.values())
    if total == 0:
        return {
            "total": 0,
            "entrada": {"qtd": 0, "pct": 0},
            "elaboracao": {"qtd": 0, "pct": 0},
            "saida": {"qtd": 0, "pct": 0},
            "fase_dominante": None,
            "recomendacao": (
                "Ao praticar na Etapa 3, marque em qual etapa de resolução (Leitura, Modelagem ou Verificação) "
                "você travou — o app constrói aqui o seu Mapa de Resolução PRISMA."
            ),
        }

    pct_entrada = round((contagens["entrada"] * 100.0) / total)
    pct_elab = round((contagens["elaboracao"] * 100.0) / total)
    pct_saida = max(0, 100 - pct_entrada - pct_elab)
    dominante = max(("entrada", "elaboracao", "saida"), key=lambda k: contagens[k])
    return {
        "total": total,
        "entrada": {"qtd": contagens["entrada"], "pct": pct_entrada},
        "elaboracao": {"qtd": contagens["elaboracao"], "pct": pct_elab},
        "saida": {"qtd": contagens["saida"], "pct": pct_saida},
        "fase_dominante": dominante,
        "recomendacao": RECOMENDACOES_ETAPAS[dominante],
    }


def atualizar_dominio_resumo(resumo_id: int, dominio_pct: int) -> Optional[Dict[str, Any]]:
    """Atualiza o percentual de Domínio Cognitivo (Autonomia Técnica — PRISMA)."""
    pct = max(0, min(100, int(dominio_pct)))
    revisado = 1 if pct >= 75 else 0
    conn = obter_conexao()
    try:
        cur = conn.execute(
            "UPDATE resumos_antipdf SET dominio_pct = ?, revisado = CASE WHEN ? = 1 THEN 1 ELSE revisado END, atualizado_em = ? WHERE id = ?;",
            (pct, revisado, _agora_utc_iso(), resumo_id),
        )
        conn.commit()
        return obter_resumo_por_id(resumo_id) if cur.rowcount > 0 else None
    finally:
        conn.close()


def excluir_resumo_antipdf(resumo_id: int) -> bool:
    """Exclui um resumo do acervo local e remove a foto de lousa associada se não houver outra referência (P2-6)."""
    conn = obter_conexao()
    url_imagem = ""
    ainda_usada = False
    try:
        atual = conn.execute(
            "SELECT tipo_fonte, url_imagem, sync_uuid FROM resumos_antipdf WHERE id = ?;",
            (resumo_id,),
        ).fetchone()
        estacoes_vinc = conn.execute(
            "SELECT sync_uuid FROM prisma_estacoes_estudo WHERE resumo_id = ?;",
            (resumo_id,),
        ).fetchall()
        if atual and atual["tipo_fonte"] == "lousa" and atual["url_imagem"]:
            url_imagem = str(atual["url_imagem"])

        cur = conn.execute("DELETE FROM resumos_antipdf WHERE id = ?;", (resumo_id,))
        removido = cur.rowcount > 0
        if removido:
            tomb_res: List[Tuple[str, str]] = []
            if atual and str(atual["sync_uuid"] or "").strip():
                tomb_res.append(("resumo", str(atual["sync_uuid"])))
            for ev in estacoes_vinc:
                if str(ev["sync_uuid"] or "").strip():
                    tomb_res.append(("estacao", str(ev["sync_uuid"])))
            _registrar_tombstones_conn(conn, tomb_res)
        if removido and url_imagem:
            restantes = conn.execute(
                "SELECT COUNT(*) AS c FROM resumos_antipdf WHERE url_imagem = ?;",
                (url_imagem,),
            ).fetchone()["c"]
            ainda_usada = restantes > 0
        conn.commit()
    finally:
        conn.close()

    if removido and url_imagem.startswith("/lousas/") and not ainda_usada:
        nome_arq = Path(url_imagem.replace("/lousas/", "", 1)).name
        dir_lousas = (obter_diretorio_dados() / "lousas").resolve()
        candidato = (dir_lousas / nome_arq).resolve()
        try:
            if (
                os.path.commonpath([str(candidato), str(dir_lousas)]) == str(dir_lousas)
                and candidato.is_file()
            ):
                candidato.unlink()
        except OSError:
            pass

    return removido



# ==============================================================================
# SUB-ROTINAS DA METODOLOGIA PRISMA (COGNIÇÃO, SINALIZAÇÃO E BACKUP v3.0)
# ==============================================================================

def _agora_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def registrar_evento_progresso_prisma(
    conn: sqlite3.Connection,
    origem_modulo: str,
    referencia_id: Optional[int],
    disciplina_id: Optional[int],
    tipo_sinal: str,
    fase: str,
    funcao_cognitiva: str,
    nivel_anterior: int,
    nivel_novo: int,
    score_delta: int,
    titulo_sinal: str,
    detalhe_evidencia: str,
) -> Dict[str, Any]:
    """Grava um marco auditável no ledger `prisma_eventos_progresso` e retorna o dicionário do sinal."""
    criado_em = _agora_str()
    cur = conn.execute(
        """
        INSERT INTO prisma_eventos_progresso (
            origem_modulo, referencia_id, disciplina_id, tipo_sinal, fase,
            funcao_cognitiva, nivel_anterior, nivel_novo, score_delta,
            titulo_sinal, detalhe_evidencia, criado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            str(origem_modulo),
            int(referencia_id) if referencia_id else None,
            int(disciplina_id) if disciplina_id else None,
            str(tipo_sinal),
            str(fase),
            str(funcao_cognitiva),
            int(nivel_anterior),
            int(nivel_novo),
            int(score_delta),
            str(titulo_sinal),
            str(detalhe_evidencia),
            criado_em,
        ),
    )
    return {
        "id": cur.lastrowid,
        "origem_modulo": str(origem_modulo),
        "referencia_id": int(referencia_id) if referencia_id else None,
        "disciplina_id": int(disciplina_id) if disciplina_id else None,
        "tipo_sinal": str(tipo_sinal),
        "fase": str(fase),
        "funcao_cognitiva": str(funcao_cognitiva),
        "nivel_anterior": int(nivel_anterior),
        "nivel_novo": int(nivel_novo),
        "score_delta": int(score_delta),
        "titulo_sinal": str(titulo_sinal),
        "detalhe_evidencia": str(detalhe_evidencia),
        "criado_em": criado_em,
    }


def _atualizar_funcao_em_conexao(
    conn: sqlite3.Connection,
    disciplina_id: Optional[int],
    funcao_codigo: str,
    modo_acao: str,
    origem_modulo: str,
    referencia_id: Optional[int],
    transferivel: bool = False,
) -> List[Dict[str, Any]]:
    """
    Atualiza uma função cognitiva ('I1'..'O4') no escopo global (`global:XX`) e,
    se houver disciplina_id, no escopo da disciplina (`disc_N:XX`).
    Retorna os sinais de progresso gerados (`SUBIDA_NIVEL_FUNCAO`, `SUPERACAO_GARGALO`).
    """
    from .motor_prisma import (
        FASES_PRISMA_LABEL,
        NIVEIS_FUNCAO_PRISMA,
        TAXONOMIA_FUNCOES_PRISMA,
        calcular_atualizacao_cognitiva,
    )

    codigo = str(funcao_codigo or "I1").strip().upper()
    if codigo not in TAXONOMIA_FUNCOES_PRISMA:
        codigo = "I1"
    meta_func = TAXONOMIA_FUNCOES_PRISMA[codigo]
    fase = meta_func["fase"]
    agora = _agora_str()
    sinais: List[Dict[str, Any]] = []

    escopos: List[tuple[str, int, bool]] = [(f"global:{codigo}", 0, True)]
    if disciplina_id:
        escopos.append((f"disc_{int(disciplina_id)}:{codigo}", int(disciplina_id), False))

    for escopo_chave, disc_val, emitir_sinal in escopos:
        row = conn.execute(
            "SELECT * FROM prisma_funcoes_estado WHERE escopo_chave = ?;",
            (escopo_chave,),
        ).fetchone()
        estado_antes = dict(row) if row else {
            "maturidade_pct": 0,
            "nivel_atual": 0,
            "acertos_autonomos": 0,
            "acertos_mediados": 0,
            "gargalos_registrados": 0,
            "gargalos_superados": 0,
        }
        calc = calcular_atualizacao_cognitiva(estado_antes, modo_acao, transferivel=transferivel)
        conn.execute(
            """
            INSERT INTO prisma_funcoes_estado (
                escopo_chave, disciplina_id, funcao_codigo, fase,
                maturidade_pct, nivel_atual, acertos_autonomos, acertos_mediados,
                gargalos_registrados, gargalos_superados, atualizado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(escopo_chave) DO UPDATE SET
                maturidade_pct = excluded.maturidade_pct,
                nivel_atual = excluded.nivel_atual,
                acertos_autonomos = excluded.acertos_autonomos,
                acertos_mediados = excluded.acertos_mediados,
                gargalos_registrados = excluded.gargalos_registrados,
                gargalos_superados = excluded.gargalos_superados,
                atualizado_em = excluded.atualizado_em;
            """,
            (
                escopo_chave,
                disc_val,
                codigo,
                fase,
                calc["maturidade_pct"],
                calc["nivel_atual"],
                calc["acertos_autonomos"],
                calc["acertos_mediados"],
                calc["gargalos_registrados"],
                calc["gargalos_superados"],
                agora,
            ),
        )

        if emitir_sinal:
            fase_lbl = FASES_PRISMA_LABEL.get(fase, fase)
            if calc["superou_gargalo"]:
                sinais.append(
                    registrar_evento_progresso_prisma(
                        conn=conn,
                        origem_modulo=origem_modulo,
                        referencia_id=referencia_id,
                        disciplina_id=disciplina_id,
                        tipo_sinal="SUPERACAO_GARGALO",
                        fase=fase,
                        funcao_cognitiva=codigo,
                        nivel_anterior=calc["nivel_anterior"],
                        nivel_novo=calc["nivel_atual"],
                        score_delta=calc["delta"],
                        titulo_sinal=f"Gargalo Superado em Autonomia · {codigo} ({fase_lbl})",
                        detalhe_evidencia=(
                            f"Função {codigo} ({meta_func['nome']}) superou travamento anterior em nível autônomo · "
                            f"Maturidade: {calc['maturidade_antes']}% -> {calc['maturidade_pct']}% (+{calc['delta']}%)."
                        ),
                    )
                )
            if calc["subiu_nivel"]:
                niv_ant = NIVEIS_FUNCAO_PRISMA.get(calc["nivel_anterior"], str(calc["nivel_anterior"]))
                niv_nov = NIVEIS_FUNCAO_PRISMA.get(calc["nivel_atual"], str(calc["nivel_atual"]))
                sinais.append(
                    registrar_evento_progresso_prisma(
                        conn=conn,
                        origem_modulo=origem_modulo,
                        referencia_id=referencia_id,
                        disciplina_id=disciplina_id,
                        tipo_sinal="SUBIDA_NIVEL_FUNCAO",
                        fase=fase,
                        funcao_cognitiva=codigo,
                        nivel_anterior=calc["nivel_anterior"],
                        nivel_novo=calc["nivel_atual"],
                        score_delta=calc["delta"],
                        titulo_sinal=f"Evolução Cognitiva · {codigo} subiu para {niv_nov}",
                        detalhe_evidencia=(
                            f"{meta_func['nome']} avançou de '{niv_ant}' para '{niv_nov}' "
                            f"({calc['maturidade_antes']}% -> {calc['maturidade_pct']}%)."
                        ),
                    )
                )

    return sinais


def _listar_disciplinas_em_conexao(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows_d = conn.execute("SELECT * FROM disciplinas ORDER BY id ASC;").fetchall()
    saida: List[Dict[str, Any]] = []
    for rd in rows_d:
        d_obj = dict(rd)
        try:
            pr_list = json.loads(str(d_obj.get("prerequisitos_json") or "[]"))
            d_obj["prerequisitos"] = [str(x).strip() for x in pr_list if str(x or "").strip()] if isinstance(pr_list, list) else []
        except Exception:
            d_obj["prerequisitos"] = []
        saida.append(d_obj)
    return saida


def obter_perfil_prisma(conn: Optional[sqlite3.Connection] = None) -> Dict[str, Any]:
    """
    Retorna o Perfil Longitudinal PRISMA:
    - Maturidade real (0..100%) por etapa ('input': Leitura & Dados, 'elaboracao': Modelagem Física, 'saida': Verificação & Decisão)
    - Estado detalhado das 12 habilidades ('I1'..'O4')
    - Radar FET (Foco & Objetivo, Engajamento Construtivo, Transferência de Invariantes)
    - Marcos recentes de progressão cognitiva
    - Resumo cognitivo por disciplina (incluindo contagem de Conexões Interdisciplinares FET)
    """
    from .motor_prisma import NIVEIS_FUNCAO_PRISMA, ORDEM_FUNCOES_PRISMA, TAXONOMIA_FUNCOES_PRISMA

    fechar = conn is None
    c = conn or obter_conexao()
    try:
        rows_global = c.execute(
            "SELECT * FROM prisma_funcoes_estado WHERE disciplina_id = 0;"
        ).fetchall()
        mapa_global = {str(r["funcao_codigo"]): dict(r) for r in rows_global}

        funcoes_lista: List[Dict[str, Any]] = []
        por_fase_vals: Dict[str, List[int]] = {"input": [], "elaboracao": [], "saida": [], "agencia": []}
        gargalos_ativos: List[Dict[str, Any]] = []

        for cod in ORDEM_FUNCOES_PRISMA:
            meta = TAXONOMIA_FUNCOES_PRISMA[cod]
            st = mapa_global.get(cod, {})
            mat = int(st.get("maturidade_pct", 0))
            niv = int(st.get("nivel_atual", 0))
            g_reg = int(st.get("gargalos_registrados", 0))
            g_sup = int(st.get("gargalos_superados", 0))
            g_ativo = max(0, g_reg - g_sup)
            item_f = {
                "codigo": cod,
                "nome": meta["nome"],
                "fase": meta["fase"],
                "maturidade_pct": mat,
                "nivel_atual": niv,
                "nivel_nome": NIVEIS_FUNCAO_PRISMA.get(niv, "Latente"),
                "acertos_autonomos": int(st.get("acertos_autonomos", 0)),
                "acertos_mediados": int(st.get("acertos_mediados", 0)),
                "gargalos_registrados": g_reg,
                "gargalos_superados": g_sup,
                "gargalo_ativo": g_ativo > 0,
            }
            funcoes_lista.append(item_f)
            por_fase_vals.setdefault(meta["fase"], []).append(mat)
            if g_ativo > 0:
                gargalos_ativos.append(item_f)

        mat_input = round(sum(por_fase_vals["input"]) / max(1, len(por_fase_vals["input"])))
        mat_elab = round(sum(por_fase_vals["elaboracao"]) / max(1, len(por_fase_vals["elaboracao"])))
        mat_saida = round(sum(por_fase_vals["saida"]) / max(1, len(por_fase_vals["saida"])))
        mat_agencia = round(sum(por_fase_vals["agencia"]) / max(1, len(por_fase_vals["agencia"])))
        mat_geral = round((mat_input + mat_elab + mat_saida + mat_agencia) / 4.0)

        # Radar FET consolidado a partir dos estudos e eventos
        rows_fet = c.execute(
            "SELECT intencao_proposito, resposta_input_aluno, ponte_aluno, fet_scores_json, disciplina_id FROM resumos_antipdf;"
        ).fetchall()
        total_est = len(rows_fet)
        com_foco = 0
        com_engajamento = 0
        com_transferencia = 0
        conexoes_por_disc: Dict[int, int] = {}

        for r in rows_fet:
            try:
                sc = json.loads(r["fet_scores_json"] or "{}")
            except Exception:
                sc = {}
            val_foco = int(sc.get("foco") or next((v for k, v in sc.items() if k.startswith("intenc")), 0) or 0)
            val_transf = int(sc.get("transferencia") or next((v for k, v in sc.items() if k.startswith("transc")), 0) or 0)
            if str(r["intencao_proposito"] or "").strip() or val_foco > 0:
                com_foco += 1
            if str(r["resposta_input_aluno"] or "").strip() or int(sc.get("input", 0) or 0) > 0:
                com_engajamento += 1
            if val_transf >= 60 or len(str(r["ponte_aluno"] or "").strip()) >= 25:
                com_transferencia += 1
                if r["disciplina_id"]:
                    did = int(r["disciplina_id"])
                    conexoes_por_disc[did] = conexoes_por_disc.get(did, 0) + 1

        # Marcos recentes
        rows_ev = c.execute(
            "SELECT * FROM prisma_eventos_progresso ORDER BY id DESC LIMIT 15;"
        ).fetchall()
        marcos_recentes = [dict(e) for e in rows_ev]
        total_marcos = c.execute(
            "SELECT COUNT(*) AS c FROM prisma_eventos_progresso;"
        ).fetchone()["c"]

        # Perfil por disciplina (para Cards de Matérias e Cronograma)
        rows_disc_f = c.execute(
            "SELECT disciplina_id, fase, AVG(maturidade_pct) AS media FROM prisma_funcoes_estado WHERE disciplina_id > 0 GROUP BY disciplina_id, fase;"
        ).fetchall()
        por_disciplina: Dict[str, Dict[str, Any]] = {}
        for r in rows_disc_f:
            did_str = str(int(r["disciplina_id"]))
            por_disciplina.setdefault(
                did_str,
                {"input": 0, "elaboracao": 0, "saida": 0, "conexoes_fet": conexoes_por_disc.get(int(r["disciplina_id"]), 0)},
            )
            por_disciplina[did_str][str(r["fase"])] = round(float(r["media"] or 0.0))
        for did, qtd_p in conexoes_por_disc.items():
            did_str = str(did)
            por_disciplina.setdefault(did_str, {"input": 0, "elaboracao": 0, "saida": 0, "conexoes_fet": 0})
            por_disciplina[did_str]["conexoes_fet"] = qtd_p

        # IMP-017: Sugestões de Revisão de Base (até 4 disciplinas com gargalo ativo e pré-requisitos mapeados)
        from .catalogos import sugerir_revisao_base_gargalo

        todas_disc = _listar_disciplinas_em_conexao(c)
        mapa_disc_id = {int(d["id"]): d for d in todas_disc if d.get("id") is not None}
        rows_garg_disc = c.execute(
            """
            SELECT disciplina_id, fase,
                   SUM(gargalos_registrados - gargalos_superados) AS saldo_gargalos
            FROM prisma_funcoes_estado
            WHERE disciplina_id > 0 AND gargalos_registrados > gargalos_superados
            GROUP BY disciplina_id, fase
            ORDER BY saldo_gargalos DESC, disciplina_id ASC;
            """
        ).fetchall()

        agrup_garg_disc: Dict[int, Dict[str, Any]] = {}
        for rg in rows_garg_disc:
            did_g = int(rg["disciplina_id"])
            saldo_f = int(rg["saldo_gargalos"] or 0)
            if saldo_f <= 0 or did_g not in mapa_disc_id:
                continue
            info_g = agrup_garg_disc.setdefault(
                did_g,
                {"total_saldo": 0, "melhor_fase": str(rg["fase"] or "elaboracao"), "maior_saldo_fase": 0},
            )
            info_g["total_saldo"] += saldo_f
            if saldo_f > info_g["maior_saldo_fase"]:
                info_g["maior_saldo_fase"] = saldo_f
                info_g["melhor_fase"] = str(rg["fase"] or "elaboracao")

        ordenados_garg = sorted(
            agrup_garg_disc.items(),
            key=lambda kv: (-kv[1]["total_saldo"], kv[0]),
        )
        sugestoes_revisao_base: List[Dict[str, Any]] = []
        for did_g, meta_g in ordenados_garg:
            disc_reg = mapa_disc_id[did_g]
            fase_dom = meta_g["melhor_fase"] if meta_g["melhor_fase"] in ("input", "elaboracao", "saida") else "elaboracao"
            sug_d = sugerir_revisao_base_gargalo(
                disc_reg,
                fase_gargalo=fase_dom,
                disciplinas_cadastradas=todas_disc,
            )
            if sug_d.get("tem_sugestao"):
                sug_d["disciplina_id"] = did_g
                sug_d["gargalos_ativos_qtd"] = int(meta_g["total_saldo"])
                sugestoes_revisao_base.append(sug_d)
                if len(sugestoes_revisao_base) >= 4:
                    break

        foco_atencao = sorted(
            [
                {"fase": "input", "label": "1. Leitura & Dados", "maturidade_pct": mat_input},
                {"fase": "elaboracao", "label": "2. Modelagem Física", "maturidade_pct": mat_elab},
                {"fase": "saida", "label": "3. Verificação & Decisão", "maturidade_pct": mat_saida},
                {"fase": "agencia", "label": "4. Regência Agêntica (A1)", "maturidade_pct": mat_agencia},
            ],
            key=lambda x: x["maturidade_pct"],
        )[0]

        if total_marcos == 0 and mat_geral == 0:
            recomendacao = (
                "Abra um estudo ou foto de lousa e responda à sondagem socrática de Leitura & Dados: "
                "o painel PRISMA registra sua maturidade real (0–100%) e sinaliza cada avanço de etapa."
            )
        elif gargalos_ativos:
            g0 = gargalos_ativos[0]
            recomendacao = (
                f"Foco de superação ativa em {g0['codigo']} ({g0['nome']}): "
                f"resolva uma nova estação sem pistas para disparar o marco de Superação de Gargalo."
            )
        else:
            recomendacao = (
                f"Maturidade global PRISMA em {mat_geral}%. Seu próximo ganho de alavancagem está em "
                f"{foco_atencao['label']} ({foco_atencao['maturidade_pct']}%)."
            )

        return {
            "metodologia": "PRISMA",
            "maturidade_geral_pct": mat_geral,
            "fases": {
                "input": {"maturidade_pct": mat_input, "label": "Leitura & Dados"},
                "elaboracao": {"maturidade_pct": mat_elab, "label": "Modelagem Física"},
                "saida": {"maturidade_pct": mat_saida, "label": "Verificação & Decisão"},
                "agencia": {"maturidade_pct": mat_agencia, "label": "Regência Agêntica"},
            },
            "foco_atencao": foco_atencao,
            "funcoes": funcoes_lista,
            "gargalos_ativos": [g["codigo"] for g in gargalos_ativos],
            "radar_fet": {
                "total_estudos": total_est,
                "foco_qtd": com_foco,
                "engajamento_qtd": com_engajamento,
                "transferencia_qtd": com_transferencia,
                "foco_pct": round((com_foco * 100.0) / total_est) if total_est else 0,
                "engajamento_pct": round((com_engajamento * 100.0) / total_est) if total_est else 0,
                "transferencia_pct": round((com_transferencia * 100.0) / total_est) if total_est else 0,
            },
            "total_marcos": int(total_marcos),
            "marcos_recentes": marcos_recentes,
            "por_disciplina": por_disciplina,
            "sugestoes_revisao_base": sugestoes_revisao_base,
            "recomendacao": recomendacao,
        }
    finally:
        if fechar:
            c.close()


def obter_pacote_estado_banco(modo_leve: bool = False) -> Dict[str, Any]:
    """
    Consolida todas as leituras SQLite de `GET /api/estado` em 1 única conexão
    com `conn.close()` explícito e zero escrita (`conn.total_changes == 0`).
    """
    conn = obter_conexao()
    try:
        ferias_meta = obter_meta_curadoria_ferias(conn=conn)
        pacote: Dict[str, Any] = {
            "disciplinas": listar_disciplinas(conn=conn),
            "tarefas": listar_tarefas(conn=conn),
            "resumos": listar_resumos_antipdf(conn=conn, omitir_texto_original=modo_leve),
            "ferias": listar_trilha_ferias(conn=conn, meta_precalculada=ferias_meta),
            "ferias_meta": ferias_meta,
            "perfil_etapas": obter_perfil_etapas(conn=conn),
            "perfil_prisma": obter_perfil_prisma(conn=conn),
            "email_aluno": obter_email_aluno(conn=conn),
            "periodo_ativo": obter_periodo_ativo(conn=conn),
            "calibrador_sisu": obter_calibrador_sisu(conn=conn),
            "perfil_aluno": obter_perfil_aluno(conn=conn),
            "_prefs_update": obter_prefs_update_sistema(conn=conn),
        }
        if not modo_leve:
            pacote["ferias_todos_ciclos"] = listar_trilha_ferias_todos_ciclos(conn=conn)
        return pacote
    finally:
        conn.close()


def salvar_rascunho_prisma(
    resumo_id: int,
    campo: str,
    valor: Any,
    estacao_idx: Optional[int] = None,
    checks_pre_saida: Optional[List[bool]] = None,
    nivel_pista_usado: Optional[int] = None,
) -> Dict[str, Any]:
    """Auto-save silencioso de rascunhos PRISMA (FURO-02 e FURO-18)."""
    agora = _agora_utc_iso()
    conn = obter_conexao()
    try:
        existe = conn.execute("SELECT id FROM resumos_antipdf WHERE id = ?;", (int(resumo_id),)).fetchone()
        if not existe:
            raise ValueError("Estudo não encontrado.")

        campo_norm = str(campo or "").strip().lower()
        if campo_norm in ("intencao_proposito", "intencao_meta", "resposta_input_aluno", "resposta_elaboracao_aluno", "ponte_aluno", "anotacoes_aluno", "hipotese_inicial"):
            limite = 8000 if campo_norm == "anotacoes_aluno" else 3000
            texto = str(valor or "").strip()[:limite]
            conn.execute(
                f"UPDATE resumos_antipdf SET {campo_norm} = ?, atualizado_em = ? WHERE id = ?;",
                (texto, agora, int(resumo_id)),
            )
            if campo_norm == "resposta_input_aluno":
                conn.execute("UPDATE resumos_antipdf SET hipotese_inicial = ? WHERE id = ?;", (texto[:2000], int(resumo_id)))
        elif campo_norm == "estacao_rascunho" and estacao_idx is not None:
            idx = max(0, min(2, int(estacao_idx)))
            _garantir_estacoes_persistidas_conn(conn, int(resumo_id))
            texto = str(valor or "")[:4000]
            updates = ["rascunho_aluno = ?", "atualizado_em = ?"]
            params: List[Any] = [texto, agora]
            if isinstance(checks_pre_saida, list) and len(checks_pre_saida) >= 3:
                updates.append("checks_pre_saida_json = ?")
                params.append(json.dumps([bool(c) for c in checks_pre_saida[:3]]))
            if nivel_pista_usado is not None:
                updates.append("nivel_pista_usado = MAX(nivel_pista_usado, ?)")
                params.append(max(0, min(3, int(nivel_pista_usado))))
            params.extend([int(resumo_id), idx])
            conn.execute(
                f"UPDATE prisma_estacoes_estudo SET {', '.join(updates)} WHERE resumo_id = ? AND estacao_idx = ?;",
                params,
            )
        elif campo_norm == "estacao_pista" and estacao_idx is not None:
            idx = max(0, min(2, int(estacao_idx)))
            _garantir_estacoes_persistidas_conn(conn, int(resumo_id))
            pista_n = max(0, min(3, int(nivel_pista_usado or valor or 0)))
            conn.execute(
                "UPDATE prisma_estacoes_estudo SET nivel_pista_usado = MAX(nivel_pista_usado, ?), atualizado_em = ? WHERE resumo_id = ? AND estacao_idx = ?;",
                (pista_n, agora, int(resumo_id), idx),
            )
        else:
            raise ValueError("Campo de auto-save inválido.")

        conn.commit()
        return {"ok": True, "salvo_em": agora}
    finally:
        conn.close()


def interagir_fase_prisma(resumo_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Orquestrador central das interações socráticas da Metodologia PRISMA (Clean-Room):
    - etapa='consulta_rapida': destrava visualização sem crédito cognitivo (honestidade epistemológica)
    - etapa='input' (ou 'leitura'): valida Foco & Objetivo + Engajamento Construtivo, destrava Véu Socrático e Etapa 2
    - etapa='elaboracao' (ou 'modelagem'): valida Engajamento Construtivo (relação causal) e evolui E1/E3
    - etapa='transferencia': valida Transferência de Invariantes (Princípio + Novo Domínio), destrava Etapa 3 e emite VETOR_FET_COMPLETO
    - etapa='output_estacao' (ou 'verificacao'): valida Trava Pré-Cálculo PRISMA (3 gates + Engajamento), salva avaliação/remediação por estação, recalcula dominio_pct fixo/3 e sinaliza
    """
    from .motor_prisma import (
        calcular_dominio_estudo_prisma,
        verificar_engajamento_construtivo,
        verificar_foco_objetivo,
        verificar_orquestracao_agentica,
        verificar_transferencia_invariante,
    )

    etapa_raw = str(payload.get("etapa") or "").strip().lower()
    if etapa_raw in ("input", "leitura"):
        etapa = "input"
    elif etapa_raw in ("elaboracao", "modelagem"):
        etapa = "elaboracao"
    elif etapa_raw == "transferencia" or etapa_raw.startswith("transc"):
        etapa = "transferencia"
    elif etapa_raw in ("output_estacao", "verificacao"):
        etapa = "output_estacao"
    elif etapa_raw in ("agencia", "orquestracao"):
        etapa = "agencia"
    elif etapa_raw == "consulta_rapida":
        etapa = "consulta_rapida"
    else:
        raise ValueError("Etapa PRISMA inválida. Use: input, elaboracao, transferencia, output_estacao, agencia ou consulta_rapida.")

    resumo = obter_resumo_por_id(int(resumo_id))
    if not resumo:
        raise ValueError("Estudo não encontrado.")

    disc_id = resumo.get("disciplina_id")
    disc_nome = str(resumo.get("disciplina_nome") or "Engenharia Civil")
    trilha = resumo.get("trilha_prisma") or {}
    fet_scores = dict(resumo.get("fet_scores") or {})
    fase_atual = int(resumo.get("fase_prisma_atual") or 1)
    texto_aluno = str(payload.get("texto_aluno") or "").strip()
    tempo_seg = float(payload.get("tempo_reflexao_seg", 10.0) or 10.0)
    nivel_pista = max(0, min(3, int(payload.get("nivel_pista_usado", 0) or 0)))

    sinais_progresso: List[Dict[str, Any]] = []
    agora = _agora_str()

    conn = obter_conexao()
    try:
        # 0. MODO CONSULTA RÁPIDA (sem crédito cognitivo)
        if etapa == "consulta_rapida":
            conn.execute(
                "UPDATE resumos_antipdf SET consulta_rapida_usada = 1 WHERE id = ?;",
                (int(resumo_id),),
            )
            conn.commit()
            return {
                "ok": True,
                "aprovado_fet": False,
                "modo_consulta_rapida": True,
                "feedback_socratico": (
                    "Modo Consulta Rápida ativado: síntese liberada para consulta emergencial, "
                    "sem crédito de maturidade PRISMA. Você pode responder às perguntas socráticas quando quiser."
                ),
                "contra_pergunta": "",
                "resumo": obter_resumo_por_id(int(resumo_id)),
                "estacoes": listar_estacoes_resumo(int(resumo_id)),
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": [],
            }

        # 1. ETAPA 1 — LEITURA & DADOS (Foco & Objetivo + Engajamento Construtivo)
        if etapa == "input":
            proposito = str(payload.get("intencao_proposito") or resumo.get("intencao_proposito") or "").strip()
            meta = str(payload.get("intencao_meta") or resumo.get("intencao_meta") or "").strip()
            v_foco = verificar_foco_objetivo({"proposito": proposito, "meta_especifica": meta})
            if not v_foco["aprovado"]:
                return {
                    "ok": True,
                    "aprovado_fet": False,
                    "feedback_socratico": v_foco["feedback_socratico"],
                    "contra_pergunta": v_foco["contra_pergunta_socratica"],
                    "resumo": resumo,
                    "estacoes": resumo.get("estacoes_prisma", []),
                    "perfil_prisma": obter_perfil_prisma(),
                    "sinais_progresso": [],
                }

            termos_alvo = (trilha.get("desafio_input") or {}).get("termos_alvo") or []
            modo_vest_alt = bool(
                trilha.get("modo_vestibular_alternativas") or proposito == "simulado_vestibular"
            )
            modo_red_enem = bool(
                trilha.get("modo_redacao_enem") or proposito == "redacao_enem"
            )
            v_eng = verificar_engajamento_construtivo(
                texto_aluno,
                {
                    "etapa": "input",
                    "termos_alvo": termos_alvo,
                    "modo_vestibular_alternativas": modo_vest_alt,
                    "modo_redacao_enem": modo_red_enem,
                },
                tempo_reflexao_seg=tempo_seg,
            )
            if not v_eng["aprovado"]:
                return {
                    "ok": True,
                    "aprovado_fet": False,
                    "motivo_pedagogico": v_eng.get("motivo_pedagogico", ""),
                    "elementos_faltantes": v_eng.get("elementos_faltantes", []),
                    "feedback_socratico": v_eng["feedback_socratico"],
                    "contra_pergunta": v_eng["contra_pergunta_socratica"],
                    "resumo": resumo,
                    "estacoes": resumo.get("estacoes_prisma", []),
                    "perfil_prisma": obter_perfil_prisma(),
                    "sinais_progresso": [],
                }

            fet_scores["foco"] = v_foco["score"]
            fet_scores["input"] = v_eng["score_engajamento"]
            nova_fase = max(fase_atual, 2)
            _garantir_estacoes_persistidas_conn(conn, int(resumo_id), trilha_prisma=trilha)
            estacoes_atuais = listar_estacoes_resumo(int(resumo_id), conn=conn)
            novo_dominio = calcular_dominio_estudo_prisma(fet_scores, estacoes_atuais)

            conn.execute(
                """
                UPDATE resumos_antipdf
                SET intencao_proposito = ?, intencao_meta = ?, resposta_input_aluno = ?,
                    hipotese_inicial = ?, fase_prisma_atual = ?, fet_scores_json = ?, dominio_pct = ?
                WHERE id = ?;
                """,
                (
                    v_foco["proposito"],
                    meta[:120],
                    texto_aluno[:3000],
                    texto_aluno[:2000],
                    nova_fase,
                    json.dumps(fet_scores, ensure_ascii=False),
                    novo_dominio,
                    int(resumo_id),
                ),
            )

            func_input = str((trilha.get("desafio_input") or {}).get("funcao") or "I1")
            modo_acao = "autonomo" if nivel_pista == 0 else "mediado"
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(conn, disc_id, func_input, modo_acao, "estudar", int(resumo_id))
            )
            if fase_atual < 2:
                sinais_progresso.append(
                    registrar_evento_progresso_prisma(
                        conn=conn,
                        origem_modulo="estudar",
                        referencia_id=int(resumo_id),
                        disciplina_id=disc_id,
                        tipo_sinal="TRANSICAO_FASE",
                        fase="input",
                        funcao_cognitiva=func_input,
                        nivel_anterior=1,
                        nivel_novo=2,
                        score_delta=v_eng["score_engajamento"],
                        titulo_sinal="Progressão de Etapa · Leitura & Dados concluída -> Modelagem Física destravada",
                        detalhe_evidencia=(
                            f"Véu Socrático desvelado em '{resumo['titulo']}'. "
                            f"{v_eng['feedback_socratico']}"
                        ),
                    )
                )
            conn.commit()
            return {
                "ok": True,
                "aprovado_fet": True,
                "feedback_socratico": f"{v_foco['feedback_socratico']} {v_eng['feedback_socratico']}",
                "contra_pergunta": "",
                "evidencias_detectadas": v_eng["evidencias_detectadas"],
                "resumo": obter_resumo_por_id(int(resumo_id)),
                "estacoes": listar_estacoes_resumo(int(resumo_id)),
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": sinais_progresso,
            }

        # 2. ETAPA 2 — MODELAGEM FÍSICA (Fenômeno & Sensibilidade)
        if etapa == "elaboracao":
            termos_alvo = (trilha.get("desafio_input") or {}).get("termos_alvo") or []
            prop_resumo = str(resumo.get("intencao_proposito") or "").strip()
            v_eng = verificar_engajamento_construtivo(
                texto_aluno,
                {
                    "etapa": "elaboracao",
                    "termos_alvo": termos_alvo,
                    "modo_vestibular_alternativas": bool(
                        trilha.get("modo_vestibular_alternativas") or prop_resumo == "simulado_vestibular"
                    ),
                    "modo_redacao_enem": bool(
                        trilha.get("modo_redacao_enem") or prop_resumo == "redacao_enem"
                    ),
                },
                tempo_reflexao_seg=tempo_seg,
            )
            if not v_eng["aprovado"]:
                return {
                    "ok": True,
                    "aprovado_fet": False,
                    "motivo_pedagogico": v_eng.get("motivo_pedagogico", ""),
                    "elementos_faltantes": v_eng.get("elementos_faltantes", []),
                    "feedback_socratico": v_eng["feedback_socratico"],
                    "contra_pergunta": v_eng["contra_pergunta_socratica"],
                    "resumo": resumo,
                    "estacoes": resumo.get("estacoes_prisma", []),
                    "perfil_prisma": obter_perfil_prisma(),
                    "sinais_progresso": [],
                }

            fet_scores["elaboracao"] = v_eng["score_engajamento"]
            _garantir_estacoes_persistidas_conn(conn, int(resumo_id), trilha_prisma=trilha)
            estacoes_atuais = listar_estacoes_resumo(int(resumo_id), conn=conn)
            novo_dominio = calcular_dominio_estudo_prisma(fet_scores, estacoes_atuais)
            conn.execute(
                """
                UPDATE resumos_antipdf
                SET resposta_elaboracao_aluno = ?, fet_scores_json = ?, dominio_pct = ?
                WHERE id = ?;
                """,
                (texto_aluno[:3000], json.dumps(fet_scores, ensure_ascii=False), novo_dominio, int(resumo_id)),
            )
            func_elab = str((trilha.get("desafio_elaboracao") or {}).get("funcao") or "E3")
            modo_acao = "autonomo" if nivel_pista == 0 else "mediado"
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(conn, disc_id, func_elab, modo_acao, "estudar", int(resumo_id))
            )
            conn.commit()
            return {
                "ok": True,
                "aprovado_fet": True,
                "feedback_socratico": v_eng["feedback_socratico"],
                "contra_pergunta": "",
                "resumo": obter_resumo_por_id(int(resumo_id)),
                "estacoes": listar_estacoes_resumo(int(resumo_id)),
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": sinais_progresso,
            }

        # 3. TRANSFERÊNCIA DE INVARIANTES (Conexão FET -> Destrava Etapa 3 Verificação & Decisão)
        if etapa == "transferencia":
            orient = resumo.get("orientacao_prisma") or {}
            med_ex = str(orient.get("transferencia_ponte") or next((v for k, v in orient.items() if k.startswith("transc")), "") or "")
            v_tr = verificar_transferencia_invariante(
                texto_aluno,
                disciplina_atual=disc_nome,
                texto_exemplo=med_ex,
            )
            if not v_tr["aprovado"]:
                return {
                    "ok": True,
                    "aprovado_fet": False,
                    "feedback_socratico": v_tr["feedback_socratico"],
                    "contra_pergunta": v_tr["contra_pergunta_socratica"],
                    "resumo": resumo,
                    "estacoes": resumo.get("estacoes_prisma", []),
                    "perfil_prisma": obter_perfil_prisma(),
                    "sinais_progresso": [],
                }

            ja_tinha_transf = int(fet_scores.get("transferencia", 0) or 0) >= 60
            fet_scores["transferencia"] = v_tr["score_transferencia"]
            nova_fase = max(fase_atual, 3)
            _garantir_estacoes_persistidas_conn(conn, int(resumo_id), trilha_prisma=trilha)
            estacoes_atuais = listar_estacoes_resumo(int(resumo_id), conn=conn)
            novo_dominio = calcular_dominio_estudo_prisma(fet_scores, estacoes_atuais)
            conn.execute(
                """
                UPDATE resumos_antipdf
                SET ponte_aluno = ?, fase_prisma_atual = ?, fet_scores_json = ?, dominio_pct = ?
                WHERE id = ?;
                """,
                (
                    texto_aluno[:2000],
                    nova_fase,
                    json.dumps(fet_scores, ensure_ascii=False),
                    novo_dominio,
                    int(resumo_id),
                ),
            )
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(
                    conn, disc_id, "E4", "autonomo", "estudar", int(resumo_id), transferivel=True
                )
            )
            if fase_atual < 3:
                sinais_progresso.append(
                    registrar_evento_progresso_prisma(
                        conn=conn,
                        origem_modulo="estudar",
                        referencia_id=int(resumo_id),
                        disciplina_id=disc_id,
                        tipo_sinal="TRANSICAO_FASE",
                        fase="elaboracao",
                        funcao_cognitiva="E4",
                        nivel_anterior=2,
                        nivel_novo=3,
                        score_delta=v_tr["score_transferencia"],
                        titulo_sinal="Progressão de Etapa · Modelagem Física concluída -> Verificação & Decisão destravada",
                        detalhe_evidencia=v_tr["feedback_socratico"],
                    )
                )
            val_foco = int(fet_scores.get("foco") or next((v for k, v in fet_scores.items() if k.startswith("intenc")), 0) or 0)
            if not ja_tinha_transf and val_foco > 0 and int(fet_scores.get("input", 0) or 0) > 0:
                sinais_progresso.append(
                    registrar_evento_progresso_prisma(
                        conn=conn,
                        origem_modulo="estudar",
                        referencia_id=int(resumo_id),
                        disciplina_id=disc_id,
                        tipo_sinal="VETOR_FET_COMPLETO",
                        fase="transferencia",
                        funcao_cognitiva="E4",
                        nivel_anterior=0,
                        nivel_novo=1,
                        score_delta=100,
                        titulo_sinal="Vetor FET Completo · Foco + Engajamento + Transferência",
                        detalhe_evidencia=(
                            f"Você fechou os 3 eixos do Vetor FET em '{resumo['titulo']}', "
                            f"transferindo o princípio para {v_tr['alvo_detectado']}."
                        ),
                    )
                )
            conn.commit()
            return {
                "ok": True,
                "aprovado_fet": True,
                "feedback_socratico": v_tr["feedback_socratico"],
                "contra_pergunta": "",
                "resumo": obter_resumo_por_id(int(resumo_id)),
                "estacoes": listar_estacoes_resumo(int(resumo_id)),
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": sinais_progresso,
            }

        # 3B. OPERAÇÃO 13 (A1) — ORQUESTRAÇÃO SOCRÁTICA AGÊNTICA (SOBERANIA HUMANA SOBRE IA)
        if etapa == "agencia":
            desafio_ag = trilha.get("desafio_agentico") or {}
            v_ag = verificar_orquestracao_agentica(
                texto_aluno,
                desafio_agentico=desafio_ag,
                tempo_reflexao_seg=tempo_seg,
            )
            if not v_ag["aprovado"]:
                return {
                    "ok": True,
                    "aprovado_fet": False,
                    "feedback_socratico": v_ag["feedback_socratico"],
                    "contra_pergunta": v_ag["contra_pergunta_socratica"],
                    "gabarito_auditoria": "",
                    "resumo": resumo,
                    "estacoes": resumo.get("estacoes_prisma", []),
                    "perfil_prisma": obter_perfil_prisma(),
                    "sinais_progresso": [],
                }

            fet_scores["agencia"] = 100
            fet_scores["comando_agentico_aluno"] = texto_aluno.strip()[:1000]
            conn.execute(
                "UPDATE resumos_antipdf SET fet_scores_json = ? WHERE id = ?;",
                (json.dumps(fet_scores, ensure_ascii=False), int(resumo_id)),
            )
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(
                    conn, disc_id, "A1", "autonomo", "estudar", int(resumo_id), transferivel=True
                )
            )
            sinais_progresso.append(
                registrar_evento_progresso_prisma(
                    conn=conn,
                    origem_modulo="estudar",
                    referencia_id=int(resumo_id),
                    disciplina_id=disc_id,
                    tipo_sinal="SOBERANIA_AGENTICA",
                    fase="agencia",
                    funcao_cognitiva="A1",
                    nivel_anterior=0,
                    nivel_novo=1,
                    score_delta=int(v_ag.get("score_agencia", 100)),
                    titulo_sinal="Soberania Agêntica (A1) · IA Auditada e Comandada pelo Engenheiro",
                    detalhe_evidencia=(
                        f"Você detectou a falha técnica na saída simulada de IA em '{resumo['titulo']}' "
                        f"e emitiu comando corretivo soberano."
                    ),
                )
            )
            conn.commit()
            return {
                "ok": True,
                "aprovado_fet": True,
                "feedback_socratico": v_ag["feedback_socratico"],
                "contra_pergunta": "",
                "gabarito_auditoria": v_ag["gabarito_auditoria"],
                "resumo": obter_resumo_por_id(int(resumo_id)),
                "estacoes": listar_estacoes_resumo(int(resumo_id)),
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": sinais_progresso,
            }

        # 4. ETAPA 3 — VERIFICAÇÃO & DECISÃO (Estação 0, 1 ou 2 — Trava Pré-Cálculo + Avaliação + Remediação)
        estacao_idx = max(0, min(2, int(payload.get("estacao_idx", 0) or 0)))
        checks = payload.get("checks_pre_saida")
        if not isinstance(checks, list) or len(checks) < 3:
            checks = [False, False, False]
        checks_bool = [bool(c) for c in checks[:3]]
        avaliacao = int(payload.get("avaliacao_aluno", 0) or 0)
        fase_gargalo = str(payload.get("fase_gargalo") or "").strip().lower()
        resposta_remediacao = str(payload.get("resposta_remediacao") or "").strip()

        _garantir_estacoes_persistidas_conn(conn, int(resumo_id), trilha_prisma=trilha)
        estacoes_atuais = listar_estacoes_resumo(int(resumo_id), conn=conn)
        est_atual = estacoes_atuais[estacao_idx]
        func_est = str(est_atual.get("funcao_cognitiva") or "O2")
        estacoes_meta = trilha.get("estacoes_output") or []
        func_sec = str(estacoes_meta[estacao_idx].get("funcao_secundaria", "O2")) if estacao_idx < len(estacoes_meta) else "O2"

        # Valida Trava Pré-Cálculo PRISMA (exige 3 gates + engajamento real, pistas NÃO liberam)
        termos_alvo = (trilha.get("desafio_input") or {}).get("termos_alvo") or []
        prop_resumo = str(resumo.get("intencao_proposito") or "").strip()
        v_eng = verificar_engajamento_construtivo(
            texto_aluno,
            {
                "etapa": "output_estacao",
                "termos_alvo": termos_alvo,
                "exigir_gates": True,
                "checks_pre_saida": checks_bool,
                "modo_vestibular_alternativas": bool(
                    trilha.get("modo_vestibular_alternativas") or prop_resumo == "simulado_vestibular"
                ),
                "modo_redacao_enem": bool(
                    trilha.get("modo_redacao_enem") or prop_resumo == "redacao_enem"
                ),
            },
            tempo_reflexao_seg=tempo_seg,
        )
        if not v_eng["aprovado"]:
            return {
                "ok": True,
                "aprovado_fet": False,
                "motivo_pedagogico": v_eng.get("motivo_pedagogico", ""),
                "elementos_faltantes": v_eng.get("elementos_faltantes", []),
                "feedback_socratico": v_eng["feedback_socratico"],
                "contra_pergunta": v_eng["contra_pergunta_socratica"],
                "resumo": resumo,
                "estacoes": estacoes_atuais,
                "perfil_prisma": obter_perfil_prisma(),
                "sinais_progresso": [],
            }

        # Persiste rascunho, gates, pista e avaliação (sem duplicar linhas — UNIQUE(resumo_id, estacao_idx))
        nota_final = avaliacao if avaliacao in (50, 80, 100) else int(est_atual.get("avaliacao_aluno", 0))
        if nota_final == 100 and nivel_pista > 0:
            nota_final = 80  # Crédito diferenciado: com pistas = Nível Orientado (80)

        conn.execute(
            """
            UPDATE prisma_estacoes_estudo
            SET rascunho_aluno = ?, checks_pre_saida_json = ?, nivel_pista_usado = MAX(nivel_pista_usado, ?),
                avaliacao_aluno = ?, fase_gargalo = ?, resposta_remediacao = ?,
                tempo_reflexao_seg = ?, atualizado_em = ?
            WHERE resumo_id = ? AND estacao_idx = ?;
            """,
            (
                texto_aluno[:4000],
                json.dumps(checks_bool),
                nivel_pista,
                nota_final,
                fase_gargalo if fase_gargalo in ("input", "elaboracao", "saida") else "",
                resposta_remediacao[:1500],
                tempo_seg,
                agora,
                int(resumo_id),
                estacao_idx,
            ),
        )

        # Atualiza maturidade cognitiva apenas quando há avaliação submetida
        if avaliacao in (50, 80, 100):
            if nota_final == 100:
                sinais_progresso.extend(
                    _atualizar_funcao_em_conexao(conn, disc_id, func_est, "autonomo", "estudar", int(resumo_id))
                )
                sinais_progresso.extend(
                    _atualizar_funcao_em_conexao(conn, disc_id, func_sec, "autonomo", "estudar", int(resumo_id))
                )
            elif nota_final == 80:
                sinais_progresso.extend(
                    _atualizar_funcao_em_conexao(conn, disc_id, func_est, "mediado", "estudar", int(resumo_id))
                )
                sinais_progresso.extend(
                    _atualizar_funcao_em_conexao(conn, disc_id, func_sec, "mediado", "estudar", int(resumo_id))
                )
            else:  # 50 = em construção / gargalo
                mapa_gargalo_func = {"input": "I3", "elaboracao": "E1", "saida": "O2"}
                func_g = mapa_gargalo_func.get(fase_gargalo, func_est)
                sinais_progresso.extend(
                    _atualizar_funcao_em_conexao(conn, disc_id, func_g, "gargalo", "estudar", int(resumo_id))
                )
                if len(resposta_remediacao) >= 12:
                    sinais_progresso.extend(
                        _atualizar_funcao_em_conexao(conn, disc_id, func_g, "remediacao", "estudar", int(resumo_id))
                    )

        estacoes_pos = listar_estacoes_resumo(int(resumo_id), conn=conn)
        novo_dominio = calcular_dominio_estudo_prisma(fet_scores, estacoes_pos)
        todas_3_avaliadas = all(int(e.get("avaliacao_aluno", 0)) > 0 for e in estacoes_pos)
        nova_fase = 4 if todas_3_avaliadas else max(fase_atual, 3)
        revisado_flag = 1 if (todas_3_avaliadas and novo_dominio >= 70) else int(resumo.get("revisado", 0))

        conn.execute(
            """
            UPDATE resumos_antipdf
            SET dominio_pct = ?, fase_prisma_atual = ?, revisado = ?
            WHERE id = ?;
            """,
            (novo_dominio, nova_fase, revisado_flag, int(resumo_id)),
        )

        if todas_3_avaliadas and fase_atual < 4:
            sinais_progresso.append(
                registrar_evento_progresso_prisma(
                    conn=conn,
                    origem_modulo="estudar",
                    referencia_id=int(resumo_id),
                    disciplina_id=disc_id,
                    tipo_sinal="TRANSICAO_FASE",
                    fase="saida",
                    funcao_cognitiva=func_sec,
                    nivel_anterior=3,
                    nivel_novo=4,
                    score_delta=novo_dominio,
                    titulo_sinal="Ciclo Integral PRISMA Concluído · Leitura -> Modelagem -> Verificação",
                    detalhe_evidencia=(
                        f"Todas as 3 estações de '{resumo['titulo']}' foram concluídas e persistidas. "
                        f"Domínio real do estudo: {novo_dominio}%."
                    ),
                )
            )
        conn.commit()
        retorno_estacao: Dict[str, Any] = {
            "ok": True,
            "aprovado_fet": True,
            "feedback_socratico": v_eng["feedback_socratico"],
            "contra_pergunta": "",
            "resumo": obter_resumo_por_id(int(resumo_id)),
            "estacoes": listar_estacoes_resumo(int(resumo_id)),
            "perfil_prisma": obter_perfil_prisma(),
            "sinais_progresso": sinais_progresso,
        }
        if avaliacao == 50 or fase_gargalo in ("input", "elaboracao", "saida"):
            from .catalogos import sugerir_revisao_base_gargalo

            todas_disc_est = _listar_disciplinas_em_conexao(conn)
            alvo_disc: Any = next(
                (d for d in todas_disc_est if disc_id and int(d["id"]) == int(disc_id)),
                str(resumo.get("disciplina_nome") or ""),
            )
            retorno_estacao["sugestao_revisao_base"] = sugerir_revisao_base_gargalo(
                alvo_disc,
                fase_gargalo=fase_gargalo if fase_gargalo in ("input", "elaboracao", "saida") else "elaboracao",
                disciplinas_cadastradas=todas_disc_est,
            )
        return retorno_estacao
    finally:
        conn.close()


def atualizar_fonte_resumo(
    resumo_id: int,
    texto_corrigido: str,
    titulo: Optional[str],
    resultado_estudo: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Atualiza o texto base/OCR corrigido pelo aluno, reprocessa síntese/trilha PRISMA
    e credita progresso em `I2 · Precisão Simbólica` com sinal `PRECISAO_INSTRUMENTAL_OCR` (FURO-12).
    """
    resumo_antes = obter_resumo_por_id(int(resumo_id))
    if not resumo_antes:
        raise ValueError("Estudo não encontrado.")

    trecho = str(texto_corrigido or "").strip()[:60000]
    novo_titulo = str(titulo or resumo_antes["titulo"]).strip() or resumo_antes["titulo"]
    trilha_prisma = resultado_estudo.get("trilha_prisma") or {}
    disc_id = resumo_antes.get("disciplina_id")
    sinais_progresso: List[Dict[str, Any]] = []

    conn = obter_conexao()
    try:
        conn.execute(
            """
            UPDATE resumos_antipdf
            SET titulo = ?, texto_original_trecho = ?, resumo_direto = ?, mapa_mental = ?,
                formulas_obra = ?, perguntas_fixacao = ?, orientacao_prisma = ?,
                trilha_prisma_json = ?
            WHERE id = ?;
            """,
            (
                novo_titulo,
                trecho,
                json.dumps(resultado_estudo["resumo_direto"], ensure_ascii=False),
                resultado_estudo["mapa_mental"],
                json.dumps(resultado_estudo["formulas_obra"], ensure_ascii=False),
                json.dumps(resultado_estudo["perguntas_fixacao"], ensure_ascii=False),
                json.dumps(resultado_estudo.get("orientacao_prisma", {}), ensure_ascii=False),
                json.dumps(trilha_prisma, ensure_ascii=False),
                int(resumo_id),
            ),
        )
        sinais_progresso.extend(
            _atualizar_funcao_em_conexao(conn, disc_id, "I2", "autonomo", "lousa_ocr", int(resumo_id))
        )
        sinais_progresso.append(
            registrar_evento_progresso_prisma(
                conn=conn,
                origem_modulo="lousa_ocr",
                referencia_id=int(resumo_id),
                disciplina_id=disc_id,
                tipo_sinal="PRECISAO_INSTRUMENTAL_OCR",
                fase="input",
                funcao_cognitiva="I2",
                nivel_anterior=0,
                nivel_novo=1,
                score_delta=10,
                titulo_sinal="Precisão Instrumental · Transcrição/OCR Auditada (I2)",
                detalhe_evidencia=(
                    f"Você refinou manualmente o texto-fonte de '{novo_titulo}' e reprocessou a trilha PRISMA."
                ),
            )
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "resumo": obter_resumo_por_id(int(resumo_id)),
        "perfil_prisma": obter_perfil_prisma(),
        "sinais_progresso": sinais_progresso,
    }


def mediar_item_ferias(
    item_id: int,
    reflexao_aluno: str,
    criar_estudo_biblioteca: bool = False,
    tempo_reflexao_seg: float = 10.0,
) -> Dict[str, Any]:
    """Micro-mediação PRISMA na aba Férias: valida reflexão socrática + transferência e sinaliza progresso."""
    from .agente_estudo import gerar_estudo_antipdf
    from .motor_prisma import verificar_engajamento_construtivo, verificar_transferencia_invariante

    conn = obter_conexao()
    try:
        row = conn.execute("SELECT * FROM trilha_ferias WHERE id = ?;", (int(item_id),)).fetchone()
        if not row:
            raise ValueError("Item de férias não encontrado.")
        item = dict(row)
    finally:
        conn.close()

    texto = str(reflexao_aluno or "").strip()
    v_eng = verificar_engajamento_construtivo(texto, {"etapa": "elaboracao"}, tempo_reflexao_seg=tempo_reflexao_seg)
    v_tr = verificar_transferencia_invariante(texto, disciplina_atual=item["materia"])

    if not v_eng["aprovado"]:
        return {
            "ok": True,
            "aprovado_fet": False,
            "feedback_socratico": v_eng["feedback_socratico"],
            "contra_pergunta": v_eng["contra_pergunta_socratica"],
            "item": item,
            "resumo_criado": None,
            "perfil_prisma": obter_perfil_prisma(),
            "sinais_progresso": [],
        }

    sinais_progresso: List[Dict[str, Any]] = []
    conn = obter_conexao()
    try:
        conn.execute(
            "UPDATE trilha_ferias SET concluido = 1, mediado = 1, reflexao_prisma = ? WHERE id = ?;",
            (texto[:2000], int(item_id)),
        )
        disc_row = conn.execute(
            "SELECT id FROM disciplinas WHERE LOWER(nome) LIKE ? LIMIT 1;",
            (f"%{item['materia'].split()[0].lower()}%",),
        ).fetchone()
        disc_id = int(disc_row["id"]) if disc_row else None

        sinais_progresso.extend(
            _atualizar_funcao_em_conexao(conn, disc_id, "E1", "autonomo", "ferias", int(item_id), transferivel=v_tr["aprovado"])
        )
        if v_tr["aprovado"]:
            sinais_progresso.append(
                registrar_evento_progresso_prisma(
                    conn=conn,
                    origem_modulo="ferias",
                    referencia_id=int(item_id),
                    disciplina_id=disc_id,
                    tipo_sinal="VETOR_FET_COMPLETO",
                    fase="transferencia",
                    funcao_cognitiva="E4",
                    nivel_anterior=0,
                    nivel_novo=1,
                    score_delta=v_tr["score_transferencia"],
                    titulo_sinal="Curadoria Mediada (Férias) · Vetor FET Concluído",
                    detalhe_evidencia=f"Reflexão socrática validada em '{item['titulo']}' conectando a {v_tr['alvo_detectado']}.",
                )
            )
        conn.commit()
        item_atualizado = dict(conn.execute("SELECT * FROM trilha_ferias WHERE id = ?;", (int(item_id),)).fetchone())
    finally:
        conn.close()

    resumo_criado = None
    if criar_estudo_biblioteca:
        texto_base = (
            f"Curadoria Mediada de Férias — {item['materia']}\n"
            f"Título: {item['titulo']} ({item['canal_ou_autor']})\n"
            f"Contexto: {item['motivo_ferias']}\n\n"
            f"Síntese e Conexão PRISMA do Estudante:\n{texto}"
        )
        estudo_gerado = gerar_estudo_antipdf(texto_base, titulo=f"Férias · {item['titulo']}", disciplina_nome=item["materia"])
        resumo_criado = salvar_resumo_antipdf(
            disciplina_id=disc_id,
            titulo=f"Férias · {item['titulo']}",
            origem_arquivo="Modo Férias (PRISMA)",
            texto_original=texto_base,
            resultado_estudo=estudo_gerado,
        )

    return {
        "ok": True,
        "aprovado_fet": True,
        "feedback_socratico": v_tr["feedback_socratico"] if v_tr["aprovado"] else v_eng["feedback_socratico"],
        "contra_pergunta": "",
        "item": item_atualizado,
        "resumo_criado": resumo_criado,
        "perfil_prisma": obter_perfil_prisma(),
        "sinais_progresso": sinais_progresso,
    }


def mediar_tarefa_prisma(
    tarefa_id: int,
    modo: str,
    intencao_cognitiva: str = "",
    fase_destaque: str = "elaboracao",
    reflexao_fechamento: str = "",
) -> Dict[str, Any]:
    """Planejamento intencional ou debrief socrático ao concluir tarefa/prova no Cronograma (FURO-10)."""
    modo_norm = str(modo or "planejar").strip().lower()
    if modo_norm not in ("planejar", "concluir"):
        raise ValueError("Modo inválido. Use 'planejar' ou 'concluir'.")

    conn = obter_conexao()
    sinais_progresso: List[Dict[str, Any]] = []
    try:
        row = conn.execute("SELECT * FROM tarefas WHERE id = ?;", (int(tarefa_id),)).fetchone()
        if not row:
            raise ValueError("Tarefa não encontrada.")
        tarefa_antes = dict(row)
        disc_id = int(tarefa_antes["disciplina_id"])

        if modo_norm == "planejar":
            conn.execute(
                "UPDATE tarefas SET intencao_cognitiva = ? WHERE id = ?;",
                (str(intencao_cognitiva or "").strip()[:500], int(tarefa_id)),
            )
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(conn, disc_id, "O1", "mediado", "cronograma", int(tarefa_id))
            )
        else:
            refl = str(reflexao_fechamento or "").strip()[:1000]
            conn.execute(
                "UPDATE tarefas SET reflexao_fechamento = ? WHERE id = ?;",
                (refl, int(tarefa_id)),
            )
            mapa_fase = {"input": "I1", "elaboracao": "E1", "saida": "O4"}
            func_c = mapa_fase.get(str(fase_destaque or "").lower(), "O4")
            sinais_progresso.extend(
                _atualizar_funcao_em_conexao(conn, disc_id, func_c, "autonomo", "cronograma", int(tarefa_id))
            )
        conn.commit()
        row_pos = conn.execute(
            """
            SELECT t.*, d.nome AS disciplina_nome, d.cor AS disciplina_cor,
                   d.pct_teoria AS disciplina_pct_teoria, d.pct_calculo AS disciplina_pct_calculo
            FROM tarefas t
            JOIN disciplinas d ON d.id = t.disciplina_id
            WHERE t.id = ?;
            """,
            (int(tarefa_id),),
        ).fetchone()
        tarefa_pos = dict(row_pos)
    finally:
        conn.close()

    return {
        "ok": True,
        "tarefa": tarefa_pos,
        "perfil_prisma": obter_perfil_prisma(),
        "sinais_progresso": sinais_progresso,
    }


def registrar_transicao_timer_prisma(
    disciplina_id: int,
    minutos: float,
    fase_concluida: str,
    principio_fisico_aluno: str,
) -> Dict[str, Any]:
    """Credita minutos estudados no Timer Socrático e registra a transição Teoria -> Cálculo (FURO-10)."""
    from .motor_prisma import verificar_engajamento_construtivo

    mins = max(1.0, min(240.0, float(minutos or 15.0)))
    principio = str(principio_fisico_aluno or "").strip()
    disc = registrar_horas_estudo(int(disciplina_id), mins)
    if not disc:
        raise ValueError("Disciplina não encontrada.")

    v_eng = verificar_engajamento_construtivo(principio, {"etapa": "elaboracao"}, tempo_reflexao_seg=8.0) if principio else {"aprovado": False}
    sinais_progresso: List[Dict[str, Any]] = []

    conn = obter_conexao()
    try:
        modo_acao = "autonomo" if v_eng.get("aprovado") else "mediado"
        sinais_progresso.extend(
            _atualizar_funcao_em_conexao(conn, int(disciplina_id), "O1", modo_acao, "timer", int(disciplina_id))
        )
        sinais_progresso.append(
            registrar_evento_progresso_prisma(
                conn=conn,
                origem_modulo="timer",
                referencia_id=int(disciplina_id),
                disciplina_id=int(disciplina_id),
                tipo_sinal="TRANSICAO_FASE",
                fase="elaboracao",
                funcao_cognitiva="O1",
                nivel_anterior=1,
                nivel_novo=2,
                score_delta=int(mins),
                titulo_sinal=f"Timer Socrático · {int(round(mins))} min creditados em {disc['nome']}",
                detalhe_evidencia=(
                    f"Bloco de {fase_concluida or 'Teoria'} concluído com autorregulação."
                    + (f" Princípio registrado: \"{principio[:140]}\"." if principio else "")
                ),
            )
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "ok": True,
        "disciplina": disc,
        "feedback_socratico": (
            f"{int(round(mins))} min creditados em {disc['nome']}. "
            + ("Princípio físico validado para o bloco de Cálculo!" if v_eng.get("aprovado") else "Siga para o bloco de Cálculo mantendo foco nas unidades SI.")
        ),
        "perfil_prisma": obter_perfil_prisma(),
        "sinais_progresso": sinais_progresso,
    }


def exportar_backup_v3() -> Dict[str, Any]:
    """Exporta backup JSON v3.0 completo (todas as tabelas de domínio e cognição, SEM hashes/sessões — FURO-14)."""
    perfil_pub = obter_perfil_aluno()
    conn = obter_conexao()
    try:
        estacoes = [dict(r) for r in conn.execute("SELECT * FROM prisma_estacoes_estudo ORDER BY id ASC;").fetchall()]
        eventos = [dict(r) for r in conn.execute("SELECT * FROM prisma_eventos_progresso ORDER BY id ASC;").fetchall()]
        funcoes = [dict(r) for r in conn.execute("SELECT * FROM prisma_funcoes_estado ORDER BY escopo_chave ASC;").fetchall()]
        ferias = [dict(r) for r in conn.execute("SELECT * FROM trilha_ferias ORDER BY id ASC;").fetchall()]
        sugestoes = [dict(r) for r in conn.execute("SELECT * FROM sugestoes_melhoria ORDER BY id ASC;").fetchall()]
        configs_db = {
            str(r["chave"]): str(r["valor"])
            for r in conn.execute("SELECT chave, valor FROM configuracoes;").fetchall()
            if str(r["chave"]) in (
                "nome_aluno",
                "email_aluno",
                "instituicao_aluno",
                "unidade_aluno",
                "ra_turma_aluno",
                "objetivo_aluno",
                "periodo_ativo",
                "aceite_lgpd_perfil",
                "ferias_offset_semana",
                "sisu_calibrador_json",
            )
        }
    finally:
        conn.close()

    configs: Dict[str, str] = {**perfil_pub}
    if "ferias_offset_semana" in configs_db:
        configs["ferias_offset_semana"] = configs_db["ferias_offset_semana"]
    if "sisu_calibrador_json" in configs_db:
        configs["sisu_calibrador_json"] = configs_db["sisu_calibrador_json"]

    return {
        "app": "Prancheta Civil",
        "aplicacao": "Prancheta Civil — Jornada Engenharia Civil P0–P10 (PRISMA)",
        "versao": "3.0",
        "versao_schema": "3.0",
        "exportado_em": _agora_str(),
        "disciplinas": listar_disciplinas(),
        "tarefas": listar_tarefas(),
        "resumos": listar_resumos_antipdf(),
        "prisma_estacoes_estudo": estacoes,
        "prisma_eventos_progresso": eventos,
        "prisma_funcoes_estado": funcoes,
        "trilha_ferias": ferias,
        "sugestoes_melhoria": sugestoes,
        "configuracoes_publicas": configs,
    }


def restaurar_backup_v3(pacote: Dict[str, Any], modo: str = "mesclar") -> Dict[str, Any]:
    """
    Restaura backup JSON v2.2 ou v3.0 em transação atômica (FURO-14).
    Nunca altera as tabelas `usuarios` ou `sessoes`.
    """
    if not isinstance(pacote, dict):
        raise ValueError("Pacote de backup inválido.")
    modo_norm = str(modo or "mesclar").strip().lower()
    if modo_norm not in ("mesclar", "substituir"):
        raise ValueError("Modo de restauração inválido. Use 'mesclar' ou 'substituir'.")

    disciplinas = pacote.get("disciplinas") or []
    tarefas = pacote.get("tarefas") or []
    resumos = pacote.get("resumos") or []
    estacoes = pacote.get("prisma_estacoes_estudo") or []
    eventos = pacote.get("prisma_eventos_progresso") or []
    funcoes = pacote.get("prisma_funcoes_estado") or []
    ferias = pacote.get("trilha_ferias") or []
    sugestoes = pacote.get("sugestoes_melhoria") or []
    configs = pacote.get("configuracoes_publicas") or {}

    if not isinstance(disciplinas, list) or not isinstance(tarefas, list) or not isinstance(resumos, list):
        raise ValueError("Estrutura de backup inválida (disciplinas/tarefas/resumos devem ser listas).")

    contadores = {
        "disciplinas": 0,
        "tarefas": 0,
        "resumos": 0,
        "estacoes": 0,
        "eventos": 0,
        "funcoes": 0,
        "sugestoes": 0,
    }
    conn = obter_conexao()
    try:
        conn.execute("BEGIN IMMEDIATE;")
        if modo_norm == "substituir":
            conn.execute("DELETE FROM prisma_estacoes_estudo;")
            conn.execute("DELETE FROM prisma_eventos_progresso;")
            conn.execute("DELETE FROM prisma_funcoes_estado;")
            conn.execute("DELETE FROM sugestoes_melhoria;")
            conn.execute("DELETE FROM tarefas;")
            conn.execute("DELETE FROM resumos_antipdf;")
            conn.execute("DELETE FROM disciplinas;")

        mapa_disc_id: Dict[int, int] = {}
        for d in disciplinas:
            if not isinstance(d, dict) or not str(d.get("nome") or "").strip():
                continue
            nome = str(d["nome"]).strip()[:120]
            prof_nome_d = str(d.get("professor_nome") or "").strip().replace("\r", " ").replace("\n", " ")[:120]
            prof_email_cand = str(d.get("professor_email") or "").strip()[:140]
            prof_email_d = (
                prof_email_cand
                if (prof_email_cand and "\r" not in prof_email_cand and "\n" not in prof_email_cand and _EMAIL_PROFESSOR_RE.match(prof_email_cand))
                else ""
            )
            existente = conn.execute(
                "SELECT id, professor_nome, professor_email FROM disciplinas WHERE LOWER(nome) = LOWER(?);",
                (nome,),
            ).fetchone()
            if existente:
                novo_did = int(existente["id"])
                if (prof_nome_d and not str(existente["professor_nome"] or "").strip()) or (
                    prof_email_d and not str(existente["professor_email"] or "").strip()
                ):
                    conn.execute(
                        """
                        UPDATE disciplinas
                        SET professor_nome = CASE WHEN professor_nome = '' THEN ? ELSE professor_nome END,
                            professor_email = CASE WHEN professor_email = '' THEN ? ELSE professor_email END
                        WHERE id = ?;
                        """,
                        (prof_nome_d, prof_email_d, novo_did),
                    )
            else:
                pct_t = max(5, min(95, int(d.get("pct_teoria", 30) or 30)))
                sem_d = str(d.get("semestre") or "5º Semestre")[:40]
                raw_pcod = str(d.get("periodo_codigo") or "").strip().upper()
                p_cod_d = (
                    raw_pcod
                    if raw_pcod in PERIODOS_DISCIPLINA_VALIDOS
                    else inferir_periodo_codigo(sem_d, default="P5")
                )
                raw_st = str(d.get("status_grade") or "").strip().lower()
                st_d = raw_st if raw_st in STATUS_GRADE_VALIDOS else "cursando"

                if isinstance(d.get("prerequisitos"), list):
                    pre_list = [str(x).strip()[:120] for x in d["prerequisitos"] if str(x).strip()]
                elif isinstance(d.get("prerequisitos_json"), str):
                    try:
                        parsed_pre = json.loads(d["prerequisitos_json"])
                        pre_list = (
                            [str(x).strip()[:120] for x in parsed_pre if str(x).strip()]
                            if isinstance(parsed_pre, list)
                            else []
                        )
                    except Exception:
                        pre_list = []
                else:
                    pre_list = obter_prerequisitos_dcn(nome)
                pre_json_d = json.dumps(pre_list, ensure_ascii=False)

                cur = conn.execute(
                    """
                    INSERT INTO disciplinas (
                        nome, semestre, eixo, pct_teoria, pct_calculo, cor,
                        horas_estudadas, periodo_codigo, status_grade, prerequisitos_json,
                        professor_nome, professor_email
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        nome,
                        sem_d,
                        str(d.get("eixo") or "Engenharia Civil")[:60],
                        pct_t,
                        100 - pct_t,
                        str(d.get("cor") or "#2563eb")[:20],
                        float(d.get("horas_estudadas", 0.0) or 0.0),
                        p_cod_d,
                        st_d,
                        pre_json_d,
                        prof_nome_d,
                        prof_email_d,
                    ),
                )
                novo_did = int(cur.lastrowid)
                contadores["disciplinas"] += 1
            if d.get("id") is not None:
                mapa_disc_id[int(d["id"])] = novo_did

        fallback_disc = conn.execute("SELECT id FROM disciplinas ORDER BY id ASC LIMIT 1;").fetchone()
        fallback_did = int(fallback_disc["id"]) if fallback_disc else None

        for t in tarefas:
            if not isinstance(t, dict) or not str(t.get("titulo") or "").strip():
                continue
            did = mapa_disc_id.get(int(t.get("disciplina_id") or 0), fallback_did)
            if not did:
                continue
            titulo_t = str(t["titulo"]).strip()[:180]
            prazo_t = str(t.get("prazo") or date.today().isoformat())[:20]
            dup = conn.execute(
                "SELECT id FROM tarefas WHERE disciplina_id = ? AND titulo = ? AND prazo = ?;",
                (did, titulo_t, prazo_t),
            ).fetchone()
            if dup and modo_norm == "mesclar":
                continue
            conn.execute(
                """
                INSERT INTO tarefas (
                    disciplina_id, titulo, tipo, prazo, prioridade, tempo_estimado_min,
                    concluida, criada_em, intencao_cognitiva, reflexao_fechamento
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    did,
                    titulo_t,
                    str(t.get("tipo") or "Estudo")[:40],
                    prazo_t,
                    str(t.get("prioridade") or "Média")[:20],
                    max(10, min(600, int(t.get("tempo_estimado_min", 60) or 60))),
                    1 if t.get("concluida") else 0,
                    str(t.get("criada_em") or _agora_str())[:30],
                    str(t.get("intencao_cognitiva") or "")[:500],
                    str(t.get("reflexao_fechamento") or "")[:1000],
                ),
            )
            contadores["tarefas"] += 1

        mapa_res_id: Dict[int, int] = {}
        for r in resumos:
            if not isinstance(r, dict) or not str(r.get("titulo") or "").strip():
                continue
            did = mapa_disc_id.get(int(r.get("disciplina_id") or 0)) if r.get("disciplina_id") else None
            titulo_r = str(r["titulo"]).strip()[:200]
            criado_r = str(r.get("criado_em") or _agora_str())[:30]
            dup = conn.execute(
                "SELECT id FROM resumos_antipdf WHERE titulo = ? AND criado_em = ?;",
                (titulo_r, criado_r),
            ).fetchone()
            if dup and modo_norm == "mesclar":
                if r.get("id") is not None:
                    mapa_res_id[int(r["id"])] = int(dup["id"])
                continue
            resumo_dir = _normalizar_json_campo_ingestao(r.get("resumo_direto"), [])
            formulas = r.get("formulas_obra") if isinstance(r.get("formulas_obra"), str) else json.dumps(r.get("formulas_obra") or [], ensure_ascii=False)
            pergs = _normalizar_json_campo_ingestao(r.get("perguntas_fixacao"), [])
            orient_raw = r.get("orientacao_prisma")
            if orient_raw is None:
                orient_raw = next((r[k] for k in r if str(k).startswith("mediacao_f")), {})
            orient_j = _normalizar_json_campo_ingestao(orient_raw, {}, tipo_campo="orientacao")
            ocr_m = r.get("ocr_meta") if isinstance(r.get("ocr_meta"), str) else json.dumps(r.get("ocr_meta") or {}, ensure_ascii=False)
            fet_raw = r.get("fet_scores_json") or r.get("fet_scores") or r.get("irt_scores_json") or r.get("irt_scores") or {}
            fet_j = fet_raw if isinstance(fet_raw, str) else json.dumps(fet_raw, ensure_ascii=False)
            trilha_fonte = r.get("trilha_prisma_json") if isinstance(r.get("trilha_prisma_json"), str) else (r.get("trilha_prisma") or r.get("trilha_prisma_json") or {})
            trilha_j = _normalizar_json_campo_ingestao(trilha_fonte, {}, tipo_campo="trilha")

            cur = conn.execute(
                """
                INSERT INTO resumos_antipdf (
                    disciplina_id, titulo, origem_arquivo, texto_original_trecho,
                    resumo_direto, mapa_mental, formulas_obra, perguntas_fixacao,
                    orientacao_prisma, modo_geracao, revisado, criado_em,
                    tipo_fonte, url_imagem, ocr_meta, flag_prova, dominio_pct,
                    anotacoes_aluno, hipotese_inicial, ponte_aluno,
                    intencao_proposito, intencao_meta, resposta_input_aluno,
                    resposta_elaboracao_aluno, fase_prisma_atual, consulta_rapida_usada,
                    fet_scores_json, trilha_prisma_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    did,
                    titulo_r,
                    str(r.get("origem_arquivo") or "Backup")[:160],
                    str(r.get("texto_original_trecho") or "")[:60000],
                    resumo_dir,
                    str(r.get("mapa_mental") or ""),
                    formulas,
                    pergs,
                    orient_j,
                    str(r.get("modo_geracao") or "Backup PRISMA")[:80],
                    1 if r.get("revisado") else 0,
                    criado_r,
                    str(r.get("tipo_fonte") or "pdf_txt")[:20],
                    "",  # Fotos físicas não vêm no JSON; mantém vazio com segurança
                    ocr_m,
                    1 if r.get("flag_prova") else 0,
                    max(0, min(100, int(r.get("dominio_pct", 0) or 0))),
                    str(r.get("anotacoes_aluno") or "")[:8000],
                    str(r.get("hipotese_inicial") or "")[:2000],
                    str(r.get("ponte_aluno") or "")[:2000],
                    str(r.get("intencao_proposito") or "")[:40],
                    str(r.get("intencao_meta") or "")[:120],
                    str(r.get("resposta_input_aluno") or "")[:3000],
                    str(r.get("resposta_elaboracao_aluno") or "")[:3000],
                    max(1, min(4, int(r.get("fase_prisma_atual", 1) or 1))),
                    1 if r.get("consulta_rapida_usada") else 0,
                    fet_j,
                    trilha_j,
                ),
            )
            novo_rid = int(cur.lastrowid)
            _garantir_estacoes_persistidas_conn(conn, novo_rid)
            if r.get("id") is not None:
                mapa_res_id[int(r["id"])] = novo_rid
            contadores["resumos"] += 1

        for e in estacoes:
            if not isinstance(e, dict):
                continue
            rid = mapa_res_id.get(int(e.get("resumo_id") or 0))
            if not rid:
                continue
            checks_j = e.get("checks_pre_saida_json") if isinstance(e.get("checks_pre_saida_json"), str) else json.dumps(e.get("checks_pre_saida") or [False, False, False])
            conn.execute(
                """
                INSERT INTO prisma_estacoes_estudo (
                    resumo_id, estacao_idx, fase_foco, funcao_cognitiva,
                    rascunho_aluno, checks_pre_saida_json, nivel_pista_usado,
                    avaliacao_aluno, fase_gargalo, resposta_remediacao,
                    tempo_reflexao_seg, atualizado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(resumo_id, estacao_idx) DO UPDATE SET
                    rascunho_aluno = excluded.rascunho_aluno,
                    checks_pre_saida_json = excluded.checks_pre_saida_json,
                    nivel_pista_usado = excluded.nivel_pista_usado,
                    avaliacao_aluno = excluded.avaliacao_aluno,
                    fase_gargalo = excluded.fase_gargalo,
                    resposta_remediacao = excluded.resposta_remediacao,
                    atualizado_em = excluded.atualizado_em;
                """,
                (
                    rid,
                    max(0, min(2, int(e.get("estacao_idx", 0) or 0))),
                    str(e.get("fase_foco") or "input")[:20],
                    str(e.get("funcao_cognitiva") or "I3")[:10],
                    str(e.get("rascunho_aluno") or "")[:4000],
                    checks_j,
                    max(0, min(3, int(e.get("nivel_pista_usado", 0) or 0))),
                    max(0, min(100, int(e.get("avaliacao_aluno", 0) or 0))),
                    str(e.get("fase_gargalo") or "")[:20],
                    str(e.get("resposta_remediacao") or "")[:1500],
                    float(e.get("tempo_reflexao_seg", 0.0) or 0.0),
                    str(e.get("atualizado_em") or _agora_str())[:30],
                ),
            )
            contadores["estacoes"] += 1

        for f in funcoes:
            if not isinstance(f, dict) or not str(f.get("funcao_codigo") or "").strip():
                continue
            cod = str(f["funcao_codigo"]).strip().upper()[:10]
            orig_did = int(f.get("disciplina_id", 0) or 0)
            novo_did = mapa_disc_id.get(orig_did, 0) if orig_did > 0 else 0
            escopo = f"global:{cod}" if novo_did == 0 else f"disc_{novo_did}:{cod}"
            conn.execute(
                """
                INSERT INTO prisma_funcoes_estado (
                    escopo_chave, disciplina_id, funcao_codigo, fase,
                    maturidade_pct, nivel_atual, acertos_autonomos, acertos_mediados,
                    gargalos_registrados, gargalos_superados, atualizado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(escopo_chave) DO UPDATE SET
                    maturidade_pct = MAX(maturidade_pct, excluded.maturidade_pct),
                    nivel_atual = MAX(nivel_atual, excluded.nivel_atual),
                    acertos_autonomos = MAX(acertos_autonomos, excluded.acertos_autonomos),
                    acertos_mediados = MAX(acertos_mediados, excluded.acertos_mediados),
                    gargalos_registrados = MAX(gargalos_registrados, excluded.gargalos_registrados),
                    gargalos_superados = MAX(gargalos_superados, excluded.gargalos_superados),
                    atualizado_em = excluded.atualizado_em;
                """,
                (
                    escopo,
                    novo_did,
                    cod,
                    str(f.get("fase") or "input")[:20],
                    max(0, min(100, int(f.get("maturidade_pct", 0) or 0))),
                    max(0, min(4, int(f.get("nivel_atual", 0) or 0))),
                    max(0, int(f.get("acertos_autonomos", 0) or 0)),
                    max(0, int(f.get("acertos_mediados", 0) or 0)),
                    max(0, int(f.get("gargalos_registrados", 0) or 0)),
                    max(0, int(f.get("gargalos_superados", 0) or 0)),
                    str(f.get("atualizado_em") or _agora_str())[:30],
                ),
            )
            contadores["funcoes"] += 1

        for ev in eventos[:500]:
            if not isinstance(ev, dict) or not str(ev.get("titulo_sinal") or "").strip():
                continue
            did = mapa_disc_id.get(int(ev.get("disciplina_id") or 0)) if ev.get("disciplina_id") else None
            conn.execute(
                """
                INSERT INTO prisma_eventos_progresso (
                    origem_modulo, referencia_id, disciplina_id, tipo_sinal, fase,
                    funcao_cognitiva, nivel_anterior, nivel_novo, score_delta,
                    titulo_sinal, detalhe_evidencia, criado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(ev.get("origem_modulo") or "backup")[:30],
                    mapa_res_id.get(int(ev.get("referencia_id") or 0)) if ev.get("referencia_id") else None,
                    did,
                    str(ev.get("tipo_sinal") or "TRANSICAO_FASE")[:40],
                    str(ev.get("fase") or "input")[:20],
                    str(ev.get("funcao_cognitiva") or "")[:10],
                    int(ev.get("nivel_anterior", 0) or 0),
                    int(ev.get("nivel_novo", 0) or 0),
                    int(ev.get("score_delta", 0) or 0),
                    str(ev.get("titulo_sinal") or "")[:180],
                    str(ev.get("detalhe_evidencia") or "")[:500],
                    str(ev.get("criado_em") or _agora_str())[:30],
                ),
            )
            contadores["eventos"] += 1

        if isinstance(ferias, list):
            for fi in ferias:
                if not isinstance(fi, dict) or not str(fi.get("titulo") or "").strip():
                    continue
                conn.execute(
                    """
                    UPDATE trilha_ferias
                    SET concluido = ?, mediado = ?, reflexao_prisma = ?
                    WHERE titulo = ?;
                    """,
                    (
                        1 if fi.get("concluido") else 0,
                        1 if fi.get("mediado") else 0,
                        str(fi.get("reflexao_prisma") or "")[:2000],
                        str(fi["titulo"]).strip(),
                    ),
                )

        if isinstance(sugestoes, list):
            for sg in sugestoes[:500]:
                if not isinstance(sg, dict) or not str(sg.get("relato") or "").strip():
                    continue
                rel_sg = str(sg.get("relato") or "").strip()[:2000]
                if len(rel_sg) < 10:
                    continue
                cat_sg = str(sg.get("categoria") or "ideia_funcionalidade").strip().lower()
                if cat_sg not in CATEGORIAS_SUGESTAO_VALIDAS:
                    cat_sg = "ideia_funcionalidade"
                imp_sg = str(sg.get("impacto") or "semanal").strip().lower()
                if imp_sg not in IMPACTOS_SUGESTAO_VALIDOS:
                    imp_sg = "semanal"
                per_sg = str(sg.get("periodo_ativo") or "P5").strip().upper()
                if per_sg not in PERIODOS_ATIVOS_VALIDOS:
                    per_sg = "P5"
                obj_sg = str(sg.get("objetivo_aluno") or "").strip().lower()
                if obj_sg not in OBJETIVOS_ALUNO_VALIDOS:
                    obj_sg = ""
                faixa_sg = str(sg.get("faixa_uso_estudos") or "0").strip()
                if faixa_sg not in FAIXAS_USO_ESTUDOS_VALIDAS:
                    faixa_sg = "0"
                criado_sg = str(sg.get("criado_em") or _agora_str())[:30]
                if modo_norm == "mesclar":
                    dup_sg = conn.execute(
                        """
                        SELECT id FROM sugestoes_melhoria
                        WHERE criado_em = ? AND categoria = ? AND relato = ?;
                        """,
                        (criado_sg, cat_sg, rel_sg),
                    ).fetchone()
                    if dup_sg:
                        continue
                conn.execute(
                    """
                    INSERT INTO sugestoes_melhoria (
                        usuario_sessao, nome_aluno, email_aluno, instituicao_aluno, unidade_aluno,
                        objetivo_aluno, periodo_ativo, categoria, area_app, disciplina_nome,
                        relato, impacto, aceita_retorno, contexto_aba, tema_visual,
                        dispositivo_viewport, faixa_uso_estudos, versao_app, criado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        str(sg.get("usuario_sessao") or "backup")[:80],
                        str(sg.get("nome_aluno") or "")[:120],
                        str(sg.get("email_aluno") or "")[:120],
                        str(sg.get("instituicao_aluno") or "")[:140],
                        str(sg.get("unidade_aluno") or "")[:120],
                        obj_sg,
                        per_sg,
                        cat_sg,
                        str(sg.get("area_app") or "")[:80],
                        str(sg.get("disciplina_nome") or "")[:120],
                        rel_sg,
                        imp_sg,
                        1 if sg.get("aceita_retorno") else 0,
                        str(sg.get("contexto_aba") or "")[:60],
                        str(sg.get("tema_visual") or "")[:40],
                        str(sg.get("dispositivo_viewport") or "")[:40],
                        faixa_sg,
                        str(sg.get("versao_app") or "3.0.0-prisma")[:30],
                        criado_sg,
                    ),
                )
                contadores["sugestoes"] += 1

        if isinstance(configs, dict):
            for k in (
                "nome_aluno",
                "email_aluno",
                "instituicao_aluno",
                "unidade_aluno",
                "ra_turma_aluno",
                "objetivo_aluno",
                "aceite_lgpd_perfil",
                "ferias_offset_semana",
                "periodo_ativo",
                "sisu_calibrador_json",
            ):
                if k in configs:
                    if k == "sisu_calibrador_json":
                        teto_k = 4000
                    elif k == "instituicao_aluno":
                        teto_k = 140
                    elif k == "ra_turma_aluno":
                        teto_k = 60
                    else:
                        teto_k = 120
                    val_cfg = str(configs[k] or "").replace("\r", " ").replace("\n", " ").strip()[:teto_k] if k == "ra_turma_aluno" else str(configs[k] or "").strip()[:teto_k]
                    if k == "periodo_ativo":
                        val_up = val_cfg.upper()
                        val_cfg = val_up if val_up in PERIODOS_ATIVOS_VALIDOS else "P5"
                    elif k == "objetivo_aluno":
                        val_low = val_cfg.lower()
                        val_cfg = val_low if val_low in OBJETIVOS_ALUNO_VALIDOS else ""
                    elif k == "aceite_lgpd_perfil":
                        val_cfg = _normalizar_flag_zero_um(configs[k])
                    conn.execute(
                        """
                        INSERT INTO configuracoes (chave, valor) VALUES (?, ?)
                        ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
                        """,
                        (k, val_cfg),
                    )

        conn.commit()
        return {"ok": True, "resumo_importacao": contadores}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ==============================================================================
# IMP-019: VIRADA DE SEMESTRE, RAIO-X DE PRÉ-REQUISITOS & DELTA-MERGE SYNC v3.1
# ==============================================================================


def executar_virada_semestre(
    proximo_periodo: str,
    concluir_cursando_atual: bool = True,
) -> Dict[str, Any]:
    """
    Executa a Virada Guiada de Semestre de forma aditiva e não-destrutiva:
    1. Opcionalmente marca como 'concluida' as disciplinas atualmente 'cursando' fora do novo período;
    2. Define `proximo_periodo` ('P0'..'P10') como `periodo_ativo`, insere matérias DCN ausentes
       como 'cursando' e promove matérias 'planejada' daquele período para 'cursando';
    3. Preserva 100% dos estudos, fotos de lousa, horas, tarefas e histórico PRISMA.
    """
    alvo = str(proximo_periodo or "").strip().upper()
    if alvo not in GRADE_JORNADA_ENG_CIVIL:
        raise ValueError("Próximo período inválido para virada de semestre. Use P0 a P10.")

    periodo_anterior = obter_periodo_ativo()
    concluidas: List[str] = []
    agora_utc = _agora_utc_iso()

    if concluir_cursando_atual:
        conn = obter_conexao()
        try:
            rows_cursando = conn.execute(
                """
                SELECT id, nome FROM disciplinas
                WHERE LOWER(TRIM(status_grade)) = 'cursando'
                  AND UPPER(TRIM(periodo_codigo)) != ?;
                """,
                (alvo,),
            ).fetchall()
            if rows_cursando:
                ids_c = [int(r["id"]) for r in rows_cursando]
                concluidas = [str(r["nome"]) for r in rows_cursando]
                placeholders = ",".join("?" for _ in ids_c)
                conn.execute(
                    f"UPDATE disciplinas SET status_grade = 'concluida', atualizado_em = ? WHERE id IN ({placeholders});",
                    [agora_utc, *ids_c],
                )
                conn.commit()
        finally:
            conn.close()

    res_grade = aplicar_grade_periodo(alvo, definir_como_ativo=True)
    return {
        "ok": True,
        "periodo_anterior": periodo_anterior,
        "periodo_ativo": alvo,
        "periodo_novo": alvo,
        "concluidas": concluidas,
        "total_concluidas": len(concluidas),
        "adicionadas": res_grade.get("adicionadas", []),
        "promovidas_cursando": res_grade.get("promovidas_cursando", []),
        "disciplinas": listar_disciplinas(),
    }


def obter_grafo_prerequisitos_grade() -> Dict[str, Any]:
    """
    Constrói o Raio-X determinístico do Grafo de Pré-Requisitos (`P0..P10`),
    cruzando as disciplinas cadastradas na grade local com a matriz DCN MEC e
    sinalizando alertas de matérias 'cursando' com pré-requisitos ainda não concluídos.
    """
    periodo_ativo = obter_periodo_ativo()
    cadastradas = listar_disciplinas()
    por_nome_cad: Dict[str, Dict[str, Any]] = {
        str(d["nome"]).strip().lower(): d for d in cadastradas
    }

    nos: List[Dict[str, Any]] = []
    vistos_norm: set = set()

    for cod in PERIODOS_VALIDOS:
        info_p = GRADE_JORNADA_ENG_CIVIL[cod]
        for nome_m, sem_m, p_cod_m, eixo_m, _pct_t, cor_m, prereqs_m in info_p["materias"]:
            chave = str(nome_m).strip().lower()
            cad = por_nome_cad.get(chave)
            if cad:
                prereqs_no = cad.get("prerequisitos") if isinstance(cad.get("prerequisitos"), list) else list(prereqs_m)
                nos.append(
                    {
                        "id": int(cad["id"]),
                        "nome": str(cad["nome"]),
                        "periodo_codigo": str(cad.get("periodo_codigo") or p_cod_m).upper(),
                        "semestre": str(cad.get("semestre") or sem_m),
                        "eixo": str(cad.get("eixo") or eixo_m),
                        "cor": str(cad.get("cor") or cor_m),
                        "status_grade": str(cad.get("status_grade") or "cursando").lower(),
                        "cadastrada": True,
                        "horas_estudadas": float(cad.get("horas_estudadas", 0.0) or 0.0),
                        "prerequisitos": list(prereqs_no),
                    }
                )
            else:
                nos.append(
                    {
                        "id": None,
                        "nome": str(nome_m),
                        "periodo_codigo": str(p_cod_m).upper(),
                        "semestre": str(sem_m),
                        "eixo": str(eixo_m),
                        "cor": str(cor_m),
                        "status_grade": "nao_cadastrada",
                        "cadastrada": False,
                        "horas_estudadas": 0.0,
                        "prerequisitos": list(prereqs_m),
                    }
                )
            vistos_norm.add(chave)

    for cad in cadastradas:
        chave = str(cad["nome"]).strip().lower()
        if chave in vistos_norm:
            continue
        nos.append(
            {
                "id": int(cad["id"]),
                "nome": str(cad["nome"]),
                "periodo_codigo": str(cad.get("periodo_codigo") or "P5").upper(),
                "semestre": str(cad.get("semestre") or "5º Semestre"),
                "eixo": str(cad.get("eixo") or "Engenharia Civil"),
                "cor": str(cad.get("cor") or "#2563eb"),
                "status_grade": str(cad.get("status_grade") or "cursando").lower(),
                "cadastrada": True,
                "horas_estudadas": float(cad.get("horas_estudadas", 0.0) or 0.0),
                "prerequisitos": list(cad.get("prerequisitos") or []),
            }
        )
        vistos_norm.add(chave)

    mapa_nos: Dict[str, Dict[str, Any]] = {
        str(n["nome"]).strip().lower(): n for n in nos
    }

    arestas: List[Dict[str, Any]] = []
    alertas: List[Dict[str, Any]] = []

    for no in nos:
        pendentes_no: List[str] = []
        for pre in no.get("prerequisitos") or []:
            pre_str = str(pre).strip()
            if not pre_str:
                continue
            orig = mapa_nos.get(pre_str.lower())
            st_orig = str(orig["status_grade"]) if orig else "nao_cadastrada"
            st_dest = str(no["status_grade"])
            bloqueada = bool(no["cadastrada"] and st_dest == "cursando" and st_orig != "concluida")
            arestas.append(
                {
                    "origem": pre_str,
                    "periodo_origem": str(orig["periodo_codigo"]) if orig else "BASE",
                    "destino": no["nome"],
                    "periodo_destino": no["periodo_codigo"],
                    "status_origem": st_orig,
                    "status_destino": st_dest,
                    "bloqueada": bloqueada,
                }
            )
            if bloqueada:
                pendentes_no.append(pre_str)

        if pendentes_no:
            alertas.append(
                {
                    "disciplina_id": no["id"],
                    "disciplina": no["nome"],
                    "periodo_codigo": no["periodo_codigo"],
                    "prerequisitos_pendentes": pendentes_no,
                    "mensagem": (
                        f"{no['nome']} ({no['periodo_codigo']}) está em curso com pré-requisito(s) ainda não concluído(s): "
                        f"{', '.join(pendentes_no)}."
                    ),
                }
            )

    return {
        "ok": True,
        "periodo_ativo": periodo_ativo,
        "nos": nos,
        "arestas": arestas,
        "alertas": alertas,
        "resumo": {
            "total_nos": len(nos),
            "total_cadastradas": len(cadastradas),
            "total_arestas": len(arestas),
            "total_alertas": len(alertas),
        },
    }


def exportar_pacote_sync_v31() -> Dict[str, Any]:
    """
    Exporta o pacote `.prancheta-sync.json` (`versao_schema: "3.1"`) completo para
    sincronização assíncrona bidirecional Computador <-> Celular (100% offline / zero nuvem).
    Jamais inclui `usuarios`, `sessoes` ou hashes de senha.
    """
    from .glossario_dados import obter_pacote_guia_glossario

    conn = obter_conexao()
    try:
        _backfill_sync_metadata(conn)
        estacoes_raw = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM prisma_estacoes_estudo ORDER BY resumo_id ASC, estacao_idx ASC;"
            ).fetchall()
        ]
        configs_db = {
            str(r["chave"]): str(r["valor"])
            for r in conn.execute("SELECT chave, valor FROM configuracoes;").fetchall()
            if str(r["chave"])
            in (
                "periodo_ativo",
                "ferias_offset_semana",
                "sisu_calibrador_json",
            )
        }
    finally:
        conn.close()

    disciplinas = listar_disciplinas()
    tarefas = listar_tarefas()
    resumos = listar_resumos_antipdf()
    tombstones = listar_sync_tombstones()
    perfil_aluno = obter_perfil_aluno()
    ferias = listar_trilha_ferias_todos_ciclos()

    mapa_res_uuid = {int(r["id"]): str(r.get("sync_uuid") or "") for r in resumos}
    estacoes_v31: List[Dict[str, Any]] = []
    for e in estacoes_raw:
        rid = int(e.get("resumo_id") or 0)
        ruuid = mapa_res_uuid.get(rid, "")
        su_est = str(e.get("sync_uuid") or "").strip() or _uuid_deterministico_sync(
            "estacao", f"{ruuid or rid}:{e.get('estacao_idx', 0)}"
        )
        estacoes_v31.append(
            {
                **e,
                "sync_uuid": su_est,
                "resumo_sync_uuid": ruuid,
                "atualizado_em": _normalizar_ts_utc(e.get("atualizado_em")),
            }
        )

    pacote_gloss = obter_pacote_guia_glossario()
    glossario_compacto = [
        {
            "termo": str(g.get("termo") or ""),
            "categoria": str(g.get("categoria") or ""),
            "ciclos": list(g.get("ciclos") or []),
            "definicao": str(g.get("definicao") or ""),
            "na_obra": str(g.get("na_obra") or ""),
        }
        for g in (pacote_gloss.get("glossario") or [])
    ]

    configuracoes_pub = {
        **perfil_aluno,
        **configs_db,
    }

    return {
        "app": "Prancheta Civil",
        "aplicacao": "Prancheta Civil — Sync Bidirecional Offline v3.1 (PRISMA)",
        "versao": "3.1",
        "versao_schema": "3.1",
        "exportado_em": _agora_utc_iso(),
        "tombstones": tombstones,
        "disciplinas": disciplinas,
        "tarefas": tarefas,
        "resumos_antipdf": resumos,
        "resumos": resumos,
        "estacoes_prisma": estacoes_v31,
        "prisma_estacoes_estudo": estacoes_v31,
        "trilha_ferias": ferias,
        "configuracoes": configuracoes_pub,
        "configuracoes_publicas": configuracoes_pub,
        "perfil_aluno": perfil_aluno,
        "glossario": glossario_compacto,
        "outbox_lousas": [],
    }


def _mensagem_amigavel_falha_lousa(exc: BaseException) -> str:
    """Mapeia falhas de processamento de foto para mensagem amigável ao aluno, sem detalhes técnicos."""
    if isinstance(exc, ValueError):
        txt = str(exc).lower()
        if (
            "pouco texto legível" in txt
            or "pouco texto legivel" in txt
            or "nenhum texto legível" in txt
            or "nenhum texto legivel" in txt
            or "muito curto" in txt
        ):
            return "Não foi possível ler texto suficiente nesta foto da lousa. Ela continua na fila do celular."
        if "limite de 18 mb" in txt or "acima do limite" in txt or "limite de segurança" in txt:
            return "A foto excede o tamanho máximo permitido. Ela continua na fila do celular."
        if "cota de " in txt:
            return "O espaço local de fotos está cheio. Libere estudos antigos e tente sincronizar novamente."
        if "não suportado" in txt or "inválido ou corrompido" in txt:
            return "Formato de imagem inválido ou arquivo corrompido. Verifique a foto na fila do celular."
    return "Não foi possível processar esta foto agora. Ela foi mantida na fila do celular para nova tentativa."


def _processar_lousa_outbox_padrao(item_lousa: Dict[str, Any], img_bytes: bytes) -> Dict[str, Any]:
    """Processador padrão via RapidOCR local + Motor PRISMA para fotos vindas do `outbox_lousas` móvel."""
    from .agente_estudo import processar_material_antipdf
    from .leitor_arquivos import inferir_titulo_automatico_material
    from .ocr_lousa import obter_diretorio_lousas, salvar_e_processar_foto_lousa

    item_lousa["_usa_rastreador_arquivo_exato"] = True
    item_lousa["_arquivo_criado_lousa"] = ""
    nome_orig = str(item_lousa.get("nome_arquivo") or "lousa_celular.jpg").strip()
    ocr_res = salvar_e_processar_foto_lousa(
        nome_original=nome_orig,
        conteudo_bytes=img_bytes,
        motor_preferido="rapidocr",
    )
    arq_salvo_nome = Path(str(ocr_res.get("arquivo_salvo") or "")).name
    if arq_salvo_nome:
        item_lousa["_arquivo_criado_lousa"] = arq_salvo_nome
    caminho_criado = (obter_diretorio_lousas() / arq_salvo_nome) if arq_salvo_nome else None
    try:
        texto_ocr = ocr_res["texto"]
        disc_id_local = item_lousa.get("_disciplina_id_local")
        disc_nome_alvo = str(item_lousa.get("disciplina_nome") or "Engenharia Civil").strip()
        if disc_id_local:
            d_obj = obter_disciplina_por_id(int(disc_id_local))
            if d_obj:
                disc_nome_alvo = str(d_obj.get("nome") or disc_nome_alvo)
        titulo_raw = str(item_lousa.get("titulo") or "").strip()
        titulo_final = titulo_raw or inferir_titulo_automatico_material(
            texto_ocr,
            arquivo_nome=nome_orig,
            tipo_fonte="lousa",
            disciplina_nome=disc_nome_alvo,
        )
        estudo_proc = processar_material_antipdf(
            texto=texto_ocr,
            disciplina_nome=disc_nome_alvo,
            titulo=titulo_final,
            pins_ocr=ocr_res.get("pins") or [],
            periodo_codigo=obter_periodo_ativo(),
        )
        ocr_meta = {
            "confianca_media": ocr_res.get("confianca_media", 0.0),
            "total_linhas": ocr_res.get("total_linhas", 0),
            "total_quadros": ocr_res.get("total_quadros", 1),
            "motor": ocr_res.get("motor", "RapidOCR"),
            "pins": ocr_res.get("pins") or [],
            "origem_sync_mobile": True,
        }
        return salvar_resumo_antipdf(
            disciplina_id=int(disc_id_local) if disc_id_local else None,
            titulo=titulo_final,
            origem_arquivo=nome_orig,
            texto_original=texto_ocr,
            resultado_estudo=estudo_proc,
            tipo_fonte="lousa",
            url_imagem=ocr_res.get("url_imagem", ""),
            ocr_meta=ocr_meta,
            flag_prova=1 if item_lousa.get("flag_prova") else 0,
            sync_uuid_override=str(item_lousa.get("sync_uuid") or "").strip() or None,
            anotacoes_iniciais=str(item_lousa.get("anotacoes_aluno") or ""),
        )
    except Exception:
        if caminho_criado is not None and caminho_criado.is_file():
            try:
                caminho_criado.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def mesclar_pacote_sincronizacao_v31(
    pacote_remoto: Dict[str, Any],
    processador_lousa_fn: Optional[Callable[[Dict[str, Any], bytes], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Motor de Delta-Merge Bidirecional `Computador <-> Celular` (`v3.1`, retrocompatível com `v3.0`):
    - Une entidades por `sync_uuid` (derivando UUIDv5 determinístico em pacotes `v3.0` sem `sync_uuid`);
    - Vence `atualizado_em` UTC mais recente preservando progresso cognitivo (`MAX` de domínio/avaliações);
    - Aplica `tombstones` (`{entidade, sync_uuid, apagado_em}`) sem ressuscitar itens excluídos;
    - Processa `outbox_lousas` (`base64`) pelo `RapidOCR` local respeitando o buffer FIFO;
    - Nunca toca `usuarios` ou `sessoes`.
    """
    import base64

    if not isinstance(pacote_remoto, dict):
        raise ValueError("Pacote de sincronização inválido (esperado objeto JSON).")

    versao_in = str(pacote_remoto.get("versao_schema") or pacote_remoto.get("versao") or "3.1").strip()
    if versao_in not in ("2.2", "3.0", "3.1"):
        raise ValueError(f"Versão de pacote não suportada ('{versao_in}'). Use v3.0 ou v3.1.")

    rem_tombstones = pacote_remoto.get("tombstones") or []
    rem_disciplinas = pacote_remoto.get("disciplinas") or []
    rem_tarefas = pacote_remoto.get("tarefas") or []
    rem_resumos = (
        pacote_remoto.get("resumos_antipdf")
        if isinstance(pacote_remoto.get("resumos_antipdf"), list)
        else (pacote_remoto.get("resumos") or [])
    )
    rem_estacoes = (
        pacote_remoto.get("estacoes_prisma")
        if isinstance(pacote_remoto.get("estacoes_prisma"), list)
        else (pacote_remoto.get("prisma_estacoes_estudo") or [])
    )
    rem_ferias = pacote_remoto.get("trilha_ferias") or []
    rem_outbox = pacote_remoto.get("outbox_lousas") or []

    if (
        not isinstance(rem_disciplinas, list)
        or not isinstance(rem_tarefas, list)
        or not isinstance(rem_resumos, list)
        or not isinstance(rem_tombstones, list)
        or not isinstance(rem_outbox, list)
    ):
        raise ValueError("Estrutura inválida no pacote de sincronização (listas esperadas).")

    if len(rem_outbox) > 15:
        raise ValueError("O lote de sincronização permite no máximo 15 fotos no outbox_lousas por vez.")

    criados = 0
    atualizados = 0
    ignorados = 0
    removidos_tombstone = 0
    lousas_ocr_processadas = 0
    lousas_com_falha: List[Dict[str, str]] = []

    conn = obter_conexao()
    mapa_disc_uuid_id: Dict[str, int] = {}
    mapa_disc_nome_id: Dict[str, int] = {}
    tombstones_efetivos: Dict[Tuple[str, str], str] = {}
    uuids_resumos_existentes: set = set()

    try:
        _backfill_sync_metadata(conn)
        conn.execute("BEGIN IMMEDIATE;")

        # 1. Consolida tombstones locais + remotos e aplica exclusões vencidas
        loc_tomb_row = conn.execute(
            "SELECT valor FROM configuracoes WHERE chave = 'sync_tombstones_json';"
        ).fetchone()
        lista_tomb_base: List[Dict[str, Any]] = []
        if loc_tomb_row and loc_tomb_row["valor"]:
            try:
                parsed_lt = json.loads(str(loc_tomb_row["valor"]))
                if isinstance(parsed_lt, list):
                    lista_tomb_base.extend(x for x in parsed_lt if isinstance(x, dict))
            except Exception:
                pass
        for tb in rem_tombstones:
            if isinstance(tb, dict):
                lista_tomb_base.append(tb)

        novos_tomb_tuplas: List[Tuple[str, str]] = []
        for tb in lista_tomb_base:
            ent = str(tb.get("entidade") or "").strip().lower()
            if ent in ("disciplinas", "disciplina"):
                ent = "disciplina"
            elif ent in ("tarefas", "tarefa"):
                ent = "tarefa"
            elif ent in ("resumos", "resumos_antipdf", "resumo"):
                ent = "resumo"
            elif ent in ("estacoes", "estacoes_prisma", "prisma_estacoes_estudo", "estacao"):
                ent = "estacao"
            else:
                continue
            su = str(tb.get("sync_uuid") or "").strip()
            if not su:
                continue
            ts_ap = _normalizar_ts_utc(tb.get("apagado_em"), _agora_utc_iso())
            chave = (ent, su)
            if chave not in tombstones_efetivos or ts_ap > tombstones_efetivos[chave]:
                tombstones_efetivos[chave] = ts_ap

        # Persiste tombstones consolidados
        ordenados_tb = sorted(
            [{"entidade": k[0], "sync_uuid": k[1], "apagado_em": v} for k, v in tombstones_efetivos.items()],
            key=lambda x: (x["apagado_em"], x["entidade"], x["sync_uuid"]),
        )[-1000:]
        conn.execute(
            """
            INSERT INTO configuracoes (chave, valor) VALUES ('sync_tombstones_json', ?)
            ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor;
            """,
            (json.dumps(ordenados_tb, ensure_ascii=False),),
        )

        # Aplica tombstones sobre registros locais mais antigos ou iguais a apagado_em
        for (ent_tb, su_tb), ts_ap in tombstones_efetivos.items():
            if ent_tb == "tarefa":
                row_loc = conn.execute(
                    "SELECT id, atualizado_em FROM tarefas WHERE sync_uuid = ?;",
                    (su_tb,),
                ).fetchone()
                if row_loc and _normalizar_ts_utc(row_loc["atualizado_em"]) <= ts_ap:
                    conn.execute("DELETE FROM tarefas WHERE id = ?;", (int(row_loc["id"]),))
                    removidos_tombstone += 1
            elif ent_tb == "resumo":
                row_loc = conn.execute(
                    "SELECT id, atualizado_em FROM resumos_antipdf WHERE sync_uuid = ?;",
                    (su_tb,),
                ).fetchone()
                if row_loc and _normalizar_ts_utc(row_loc["atualizado_em"]) <= ts_ap:
                    conn.execute("DELETE FROM resumos_antipdf WHERE id = ?;", (int(row_loc["id"]),))
                    removidos_tombstone += 1
            elif ent_tb == "disciplina":
                total_d = int(conn.execute("SELECT COUNT(*) AS c FROM disciplinas;").fetchone()["c"])
                row_loc = conn.execute(
                    "SELECT id, atualizado_em FROM disciplinas WHERE sync_uuid = ?;",
                    (su_tb,),
                ).fetchone()
                if total_d > 1 and row_loc and _normalizar_ts_utc(row_loc["atualizado_em"]) <= ts_ap:
                    conn.execute("DELETE FROM disciplinas WHERE id = ?;", (int(row_loc["id"]),))
                    removidos_tombstone += 1

        # 2. Delta-Merge de Disciplinas
        mapa_disc_old_id: Dict[int, int] = {}
        for r_d in conn.execute("SELECT id, nome, sync_uuid FROM disciplinas;").fetchall():
            mapa_disc_uuid_id[str(r_d["sync_uuid"])] = int(r_d["id"])
            mapa_disc_nome_id[str(r_d["nome"]).strip().lower()] = int(r_d["id"])

        for d in rem_disciplinas:
            if not isinstance(d, dict) or not str(d.get("nome") or "").strip():
                continue
            nome_d = str(d["nome"]).strip()[:120]
            su_d = str(d.get("sync_uuid") or "").strip() or _uuid_deterministico_sync("disciplina", nome_d)
            ts_d = _normalizar_ts_utc(d.get("atualizado_em"), "2026-01-01T00:00:00Z")

            ts_tb_d = tombstones_efetivos.get(("disciplina", su_d))
            if ts_tb_d and ts_d <= ts_tb_d:
                ignorados += 1
                continue

            loc_d = conn.execute(
                "SELECT * FROM disciplinas WHERE sync_uuid = ? OR LOWER(nome) = LOWER(?) LIMIT 1;",
                (su_d, nome_d),
            ).fetchone()

            pct_t = max(5, min(95, int(d.get("pct_teoria", 30) or 30)))
            sem_d = str(d.get("semestre") or "5º Semestre")[:40]
            raw_pcod = str(d.get("periodo_codigo") or "").strip().upper()
            p_cod_d = (
                raw_pcod
                if raw_pcod in PERIODOS_DISCIPLINA_VALIDOS
                else inferir_periodo_codigo(sem_d, default="P5")
            )
            raw_st = str(d.get("status_grade") or "").strip().lower()
            st_d = raw_st if raw_st in STATUS_GRADE_VALIDOS else "cursando"
            if isinstance(d.get("prerequisitos"), list):
                pre_list = [str(x).strip()[:120] for x in d["prerequisitos"] if str(x).strip()]
            else:
                pre_list = obter_prerequisitos_dcn(nome_d)
            pre_json_d = json.dumps(pre_list, ensure_ascii=False)
            prof_nome_d = str(d.get("professor_nome") or "").strip().replace("\r", " ").replace("\n", " ")[:120]
            prof_email_cand = str(d.get("professor_email") or "").strip()[:140]
            prof_email_d = (
                prof_email_cand
                if (prof_email_cand and "\r" not in prof_email_cand and "\n" not in prof_email_cand and _EMAIL_PROFESSOR_RE.match(prof_email_cand))
                else ""
            )

            if not loc_d:
                cur = conn.execute(
                    """
                    INSERT INTO disciplinas (
                        nome, semestre, eixo, pct_teoria, pct_calculo, cor,
                        horas_estudadas, periodo_codigo, status_grade, prerequisitos_json,
                        professor_nome, professor_email, sync_uuid, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        nome_d,
                        sem_d,
                        str(d.get("eixo") or "Engenharia Civil")[:60],
                        pct_t,
                        100 - pct_t,
                        str(d.get("cor") or "#2563eb")[:20],
                        max(0.0, float(d.get("horas_estudadas", 0.0) or 0.0)),
                        p_cod_d,
                        st_d,
                        pre_json_d,
                        prof_nome_d,
                        prof_email_d,
                        su_d,
                        ts_d,
                    ),
                )
                did_final = int(cur.lastrowid)
                criados += 1
            else:
                did_final = int(loc_d["id"])
                ts_loc = _normalizar_ts_utc(loc_d["atualizado_em"])
                if ts_d > ts_loc:
                    conn.execute(
                        """
                        UPDATE disciplinas
                        SET nome = ?, semestre = ?, eixo = ?, pct_teoria = ?, pct_calculo = ?, cor = ?,
                            horas_estudadas = ?, periodo_codigo = ?, status_grade = ?, prerequisitos_json = ?,
                            professor_nome = ?, professor_email = ?, atualizado_em = ?
                        WHERE id = ?;
                        """,
                        (
                            nome_d,
                            sem_d,
                            str(d.get("eixo") or loc_d["eixo"] or "Engenharia Civil")[:60],
                            pct_t,
                            100 - pct_t,
                            str(d.get("cor") or loc_d["cor"] or "#2563eb")[:20],
                            max(0.0, float(d.get("horas_estudadas", loc_d["horas_estudadas"]) or 0.0)),
                            p_cod_d,
                            st_d,
                            pre_json_d,
                            prof_nome_d or str(loc_d["professor_nome"] or ""),
                            prof_email_d or str(loc_d["professor_email"] or ""),
                            ts_d,
                            did_final,
                        ),
                    )
                    atualizados += 1
                else:
                    ignorados += 1

            mapa_disc_uuid_id[su_d] = did_final
            mapa_disc_nome_id[nome_d.lower()] = did_final
            if d.get("id") is not None:
                try:
                    mapa_disc_old_id[int(d["id"])] = did_final
                except (TypeError, ValueError):
                    pass

        fb_row = conn.execute("SELECT id FROM disciplinas ORDER BY id ASC LIMIT 1;").fetchone()
        fallback_did = int(fb_row["id"]) if fb_row else None

        # 3. Delta-Merge de Tarefas
        for t in rem_tarefas:
            if not isinstance(t, dict) or not str(t.get("titulo") or "").strip():
                continue
            titulo_t = str(t["titulo"]).strip()[:180]
            prazo_t = str(t.get("prazo") or date.today().isoformat())[:20]
            criada_t = str(t.get("criada_em") or _agora_str())[:30]
            su_t = str(t.get("sync_uuid") or "").strip() or _uuid_deterministico_sync(
                "tarefa", f"{t.get('disciplina_id', 0)}:{titulo_t}:{prazo_t}:{criada_t}"
            )
            ts_t = _normalizar_ts_utc(t.get("atualizado_em") or t.get("criada_em"), "2026-01-01T00:00:00Z")

            ts_tb_t = tombstones_efetivos.get(("tarefa", su_t))
            if ts_tb_t and ts_t <= ts_tb_t:
                ignorados += 1
                continue

            did_t = None
            d_su_ref = str(t.get("disciplina_sync_uuid") or "").strip()
            if d_su_ref and d_su_ref in mapa_disc_uuid_id:
                did_t = mapa_disc_uuid_id[d_su_ref]
            elif t.get("disciplina_nome") and str(t["disciplina_nome"]).strip().lower() in mapa_disc_nome_id:
                did_t = mapa_disc_nome_id[str(t["disciplina_nome"]).strip().lower()]
            elif t.get("disciplina_id") is not None:
                try:
                    did_t = mapa_disc_old_id.get(int(t["disciplina_id"]))
                except (TypeError, ValueError):
                    did_t = None
            did_t = did_t or fallback_did
            if not did_t:
                continue

            loc_t = conn.execute("SELECT * FROM tarefas WHERE sync_uuid = ? LIMIT 1;", (su_t,)).fetchone()
            if not loc_t and not str(t.get("sync_uuid") or "").strip():
                loc_t = conn.execute(
                    "SELECT * FROM tarefas WHERE disciplina_id = ? AND titulo = ? AND prazo = ? LIMIT 1;",
                    (did_t, titulo_t, prazo_t),
                ).fetchone()

            if not loc_t:
                conn.execute(
                    """
                    INSERT INTO tarefas (
                        disciplina_id, titulo, tipo, prazo, prioridade, tempo_estimado_min,
                        concluida, criada_em, intencao_cognitiva, reflexao_fechamento,
                        sync_uuid, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        did_t,
                        titulo_t,
                        str(t.get("tipo") or "Estudo")[:40],
                        prazo_t,
                        str(t.get("prioridade") or "Média")[:20],
                        max(10, min(600, int(t.get("tempo_estimado_min", 60) or 60))),
                        1 if t.get("concluida") else 0,
                        criada_t,
                        str(t.get("intencao_cognitiva") or "")[:500],
                        str(t.get("reflexao_fechamento") or "")[:1000],
                        su_t,
                        ts_t,
                    ),
                )
                criados += 1
            else:
                ts_loc_t = _normalizar_ts_utc(loc_t["atualizado_em"])
                if ts_t > ts_loc_t:
                    conn.execute(
                        """
                        UPDATE tarefas
                        SET disciplina_id = ?, titulo = ?, tipo = ?, prazo = ?, prioridade = ?,
                            tempo_estimado_min = ?, concluida = ?, intencao_cognitiva = ?,
                            reflexao_fechamento = ?, atualizado_em = ?
                        WHERE id = ?;
                        """,
                        (
                            did_t,
                            titulo_t,
                            str(t.get("tipo") or loc_t["tipo"] or "Estudo")[:40],
                            prazo_t,
                            str(t.get("prioridade") or loc_t["prioridade"] or "Média")[:20],
                            max(10, min(600, int(t.get("tempo_estimado_min", loc_t["tempo_estimado_min"]) or 60))),
                            1 if t.get("concluida") else 0,
                            str(t.get("intencao_cognitiva") if t.get("intencao_cognitiva") is not None else loc_t["intencao_cognitiva"])[:500],
                            str(t.get("reflexao_fechamento") if t.get("reflexao_fechamento") is not None else loc_t["reflexao_fechamento"])[:1000],
                            ts_t,
                            int(loc_t["id"]),
                        ),
                    )
                    atualizados += 1
                else:
                    ignorados += 1

        # 4. Delta-Merge de Estudos / Resumos PRISMA
        mapa_res_uuid_id: Dict[str, int] = {}
        mapa_res_old_id: Dict[int, int] = {}
        for r_ex in conn.execute("SELECT id, sync_uuid FROM resumos_antipdf;").fetchall():
            mapa_res_uuid_id[str(r_ex["sync_uuid"])] = int(r_ex["id"])

        for r in rem_resumos:
            if not isinstance(r, dict) or not str(r.get("titulo") or "").strip():
                continue
            titulo_r = str(r["titulo"]).strip()[:200]
            criado_r = str(r.get("criado_em") or _agora_str())[:30]
            su_r = str(r.get("sync_uuid") or "").strip() or _uuid_deterministico_sync(
                "resumo", f"{titulo_r}:{criado_r}:{r.get('id', 0)}"
            )
            ts_r = _normalizar_ts_utc(r.get("atualizado_em") or r.get("criado_em"), "2026-01-01T00:00:00Z")

            ts_tb_r = tombstones_efetivos.get(("resumo", su_r))
            if ts_tb_r and ts_r <= ts_tb_r:
                ignorados += 1
                continue

            did_r = None
            d_su_r = str(r.get("disciplina_sync_uuid") or "").strip()
            if d_su_r and d_su_r in mapa_disc_uuid_id:
                did_r = mapa_disc_uuid_id[d_su_r]
            elif r.get("disciplina_nome") and str(r["disciplina_nome"]).strip().lower() in mapa_disc_nome_id:
                did_r = mapa_disc_nome_id[str(r["disciplina_nome"]).strip().lower()]
            elif r.get("disciplina_id") is not None:
                try:
                    did_r = mapa_disc_old_id.get(int(r["disciplina_id"]))
                except (TypeError, ValueError):
                    did_r = None

            loc_r = conn.execute("SELECT * FROM resumos_antipdf WHERE sync_uuid = ? LIMIT 1;", (su_r,)).fetchone()
            if not loc_r and not str(r.get("sync_uuid") or "").strip():
                loc_r = conn.execute(
                    "SELECT * FROM resumos_antipdf WHERE titulo = ? AND criado_em = ? LIMIT 1;",
                    (titulo_r, criado_r),
                ).fetchone()

            if not loc_r:
                resumo_dir = _normalizar_json_campo_ingestao(r.get("resumo_direto"), [])
                formulas = r.get("formulas_obra") if isinstance(r.get("formulas_obra"), str) else json.dumps(r.get("formulas_obra") or [], ensure_ascii=False)
                pergs = _normalizar_json_campo_ingestao(r.get("perguntas_fixacao"), [])
                orient_j = _normalizar_json_campo_ingestao(r.get("orientacao_prisma"), {}, tipo_campo="orientacao")
                ocr_m = r.get("ocr_meta") if isinstance(r.get("ocr_meta"), str) else json.dumps(r.get("ocr_meta") or {}, ensure_ascii=False)
                fet_raw = r.get("fet_scores_json") or r.get("fet_scores") or {}
                fet_j = fet_raw if isinstance(fet_raw, str) else json.dumps(fet_raw, ensure_ascii=False)
                trilha_raw = r.get("trilha_prisma") or r.get("trilha_prisma_json") or {}
                trilha_j = _normalizar_json_campo_ingestao(trilha_raw, {}, tipo_campo="trilha")

                cur_r = conn.execute(
                    """
                    INSERT INTO resumos_antipdf (
                        disciplina_id, titulo, origem_arquivo, texto_original_trecho,
                        resumo_direto, mapa_mental, formulas_obra, perguntas_fixacao,
                        orientacao_prisma, modo_geracao, revisado, criado_em,
                        tipo_fonte, url_imagem, ocr_meta, flag_prova, dominio_pct,
                        anotacoes_aluno, hipotese_inicial, ponte_aluno,
                        intencao_proposito, intencao_meta, resposta_input_aluno,
                        resposta_elaboracao_aluno, fase_prisma_atual, consulta_rapida_usada,
                        fet_scores_json, trilha_prisma_json, sync_uuid, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        did_r,
                        titulo_r,
                        str(r.get("origem_arquivo") or "Sync v3.1")[:160],
                        str(r.get("texto_original_trecho") or "")[:60000],
                        resumo_dir,
                        str(r.get("mapa_mental") or ""),
                        formulas,
                        pergs,
                        orient_j,
                        str(r.get("modo_geracao") or "Sync PRISMA v3.1")[:80],
                        1 if r.get("revisado") else 0,
                        criado_r,
                        str(r.get("tipo_fonte") or "pdf_txt")[:20],
                        "",
                        ocr_m,
                        1 if r.get("flag_prova") else 0,
                        max(0, min(100, int(r.get("dominio_pct", 0) or 0))),
                        str(r.get("anotacoes_aluno") or "")[:8000],
                        str(r.get("hipotese_inicial") or "")[:2000],
                        str(r.get("ponte_aluno") or "")[:2000],
                        str(r.get("intencao_proposito") or "")[:40],
                        str(r.get("intencao_meta") or "")[:120],
                        str(r.get("resposta_input_aluno") or "")[:3000],
                        str(r.get("resposta_elaboracao_aluno") or "")[:3000],
                        max(1, min(4, int(r.get("fase_prisma_atual", 1) or 1))),
                        1 if r.get("consulta_rapida_usada") else 0,
                        fet_j,
                        trilha_j,
                        su_r,
                        ts_r,
                    ),
                )
                rid_final = int(cur_r.lastrowid)
                for idx_pad, fase_pad, func_pad in ((0, "input", "I3"), (1, "elaboracao", "E1"), (2, "saida", "E3")):
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO prisma_estacoes_estudo (
                            resumo_id, estacao_idx, fase_foco, funcao_cognitiva,
                            rascunho_aluno, checks_pre_saida_json, nivel_pista_usado,
                            avaliacao_aluno, fase_gargalo, resposta_remediacao,
                            tempo_reflexao_seg, sync_uuid, atualizado_em
                        )
                        VALUES (?, ?, ?, ?, '', '[false,false,false]', 0, 0, '', '', 0.0, ?, ?);
                        """,
                        (
                            rid_final,
                            idx_pad,
                            fase_pad,
                            func_pad,
                            _uuid_deterministico_sync("estacao", f"{su_r}:{idx_pad}"),
                            ts_r,
                        ),
                    )
                criados += 1
            else:
                rid_final = int(loc_r["id"])
                ts_loc_r = _normalizar_ts_utc(loc_r["atualizado_em"])
                if ts_r > ts_loc_r:
                    dom_preservado = max(
                        int(loc_r["dominio_pct"] or 0),
                        max(0, min(100, int(r.get("dominio_pct", 0) or 0))),
                    )
                    fase_preservada = max(
                        int(loc_r["fase_prisma_atual"] or 1),
                        max(1, min(4, int(r.get("fase_prisma_atual", 1) or 1))),
                    )
                    conn.execute(
                        """
                        UPDATE resumos_antipdf
                        SET titulo = ?, revisado = ?, flag_prova = ?, dominio_pct = ?,
                            anotacoes_aluno = ?, hipotese_inicial = ?, ponte_aluno = ?,
                            intencao_proposito = ?, intencao_meta = ?,
                            resposta_input_aluno = ?, resposta_elaboracao_aluno = ?,
                            fase_prisma_atual = ?, atualizado_em = ?
                        WHERE id = ?;
                        """,
                        (
                            titulo_r,
                            1 if (r.get("revisado") or loc_r["revisado"]) else 0,
                            1 if r.get("flag_prova", loc_r["flag_prova"]) else 0,
                            dom_preservado,
                            str(r.get("anotacoes_aluno") if r.get("anotacoes_aluno") is not None else loc_r["anotacoes_aluno"])[:8000],
                            str(r.get("hipotese_inicial") if r.get("hipotese_inicial") is not None else loc_r["hipotese_inicial"])[:2000],
                            str(r.get("ponte_aluno") if r.get("ponte_aluno") is not None else loc_r["ponte_aluno"])[:2000],
                            str(r.get("intencao_proposito") or loc_r["intencao_proposito"] or "")[:40],
                            str(r.get("intencao_meta") or loc_r["intencao_meta"] or "")[:120],
                            str(r.get("resposta_input_aluno") or loc_r["resposta_input_aluno"] or "")[:3000],
                            str(r.get("resposta_elaboracao_aluno") or loc_r["resposta_elaboracao_aluno"] or "")[:3000],
                            fase_preservada,
                            ts_r,
                            rid_final,
                        ),
                    )
                    atualizados += 1
                else:
                    ignorados += 1

            mapa_res_uuid_id[su_r] = rid_final
            if r.get("id") is not None:
                try:
                    mapa_res_old_id[int(r["id"])] = rid_final
                except (TypeError, ValueError):
                    pass

        # 5. Delta-Merge de Estações PRISMA (preservando progresso cognitivo MAX)
        for e in rem_estacoes:
            if not isinstance(e, dict):
                continue
            rid_e = None
            r_su_e = str(e.get("resumo_sync_uuid") or "").strip()
            if r_su_e and r_su_e in mapa_res_uuid_id:
                rid_e = mapa_res_uuid_id[r_su_e]
            elif e.get("resumo_id") is not None:
                try:
                    rid_e = mapa_res_old_id.get(int(e["resumo_id"]))
                except (TypeError, ValueError):
                    rid_e = None
            if not rid_e:
                continue

            idx_e = max(0, min(2, int(e.get("estacao_idx", 0) or 0)))
            ts_e = _normalizar_ts_utc(e.get("atualizado_em"), "2026-01-01T00:00:00Z")
            su_e = str(e.get("sync_uuid") or "").strip() or _uuid_deterministico_sync(
                "estacao", f"{r_su_e or rid_e}:{idx_e}"
            )
            loc_e = conn.execute(
                "SELECT * FROM prisma_estacoes_estudo WHERE resumo_id = ? AND estacao_idx = ?;",
                (rid_e, idx_e),
            ).fetchone()
            checks_j = (
                e.get("checks_pre_saida_json")
                if isinstance(e.get("checks_pre_saida_json"), str)
                else json.dumps(e.get("checks_pre_saida") or [False, False, False])
            )
            if not loc_e:
                conn.execute(
                    """
                    INSERT INTO prisma_estacoes_estudo (
                        resumo_id, estacao_idx, fase_foco, funcao_cognitiva,
                        rascunho_aluno, checks_pre_saida_json, nivel_pista_usado,
                        avaliacao_aluno, fase_gargalo, resposta_remediacao,
                        tempo_reflexao_seg, sync_uuid, atualizado_em
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        rid_e,
                        idx_e,
                        str(e.get("fase_foco") or "input")[:20],
                        str(e.get("funcao_cognitiva") or "I3")[:10],
                        str(e.get("rascunho_aluno") or "")[:4000],
                        checks_j,
                        max(0, min(3, int(e.get("nivel_pista_usado", 0) or 0))),
                        max(0, min(100, int(e.get("avaliacao_aluno", 0) or 0))),
                        str(e.get("fase_gargalo") or "")[:20],
                        str(e.get("resposta_remediacao") or "")[:1500],
                        float(e.get("tempo_reflexao_seg", 0.0) or 0.0),
                        su_e,
                        ts_e,
                    ),
                )
                criados += 1
            else:
                if ts_e > _normalizar_ts_utc(loc_e["atualizado_em"]):
                    conn.execute(
                        """
                        UPDATE prisma_estacoes_estudo
                        SET rascunho_aluno = ?, checks_pre_saida_json = ?,
                            nivel_pista_usado = MAX(nivel_pista_usado, ?),
                            avaliacao_aluno = MAX(avaliacao_aluno, ?),
                            fase_gargalo = ?, resposta_remediacao = ?,
                            atualizado_em = ?
                        WHERE id = ?;
                        """,
                        (
                            str(e.get("rascunho_aluno") or loc_e["rascunho_aluno"] or "")[:4000],
                            checks_j,
                            max(0, min(3, int(e.get("nivel_pista_usado", 0) or 0))),
                            max(0, min(100, int(e.get("avaliacao_aluno", 0) or 0))),
                            str(e.get("fase_gargalo") if e.get("fase_gargalo") is not None else loc_e["fase_gargalo"])[:20],
                            str(e.get("resposta_remediacao") if e.get("resposta_remediacao") is not None else loc_e["resposta_remediacao"])[:1500],
                            ts_e,
                            int(loc_e["id"]),
                        ),
                    )
                    atualizados += 1
                else:
                    ignorados += 1

        if isinstance(rem_ferias, list):
            for fi in rem_ferias:
                if not isinstance(fi, dict) or not str(fi.get("titulo") or "").strip():
                    continue
                if fi.get("concluido") or fi.get("mediado"):
                    conn.execute(
                        """
                        UPDATE trilha_ferias
                        SET concluido = MAX(concluido, ?),
                            mediado = MAX(mediado, ?),
                            reflexao_prisma = CASE WHEN reflexao_prisma = '' THEN ? ELSE reflexao_prisma END
                        WHERE titulo = ?;
                        """,
                        (
                            1 if fi.get("concluido") else 0,
                            1 if fi.get("mediado") else 0,
                            str(fi.get("reflexao_prisma") or "")[:2000],
                            str(fi["titulo"]).strip(),
                        ),
                    )

        uuids_resumos_existentes = set(mapa_res_uuid_id.keys())
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    # 6. Processamento da fila offline de fotos de lousa (outbox_lousas) via RapidOCR local + FIFO
    proc_fn = processador_lousa_fn or _processar_lousa_outbox_padrao
    for item_l in rem_outbox:
        if not isinstance(item_l, dict):
            continue
        b64_raw = str(item_l.get("imagem_base64") or "").strip()
        if not b64_raw:
            continue
        su_l = str(item_l.get("sync_uuid") or "").strip() or str(uuid.uuid4())
        if ("resumo", su_l) in tombstones_efetivos or su_l in uuids_resumos_existentes:
            ignorados += 1
            continue
        if "," in b64_raw and b64_raw.lower().startswith("data:image/"):
            b64_raw = b64_raw.split(",", 1)[1].strip()
        try:
            img_bytes = base64.b64decode(b64_raw, validate=False)
        except Exception as exc_b64:
            raise ValueError("Imagem em base64 inválida em outbox_lousas.") from exc_b64
        if not img_bytes:
            raise ValueError("Imagem vazia em outbox_lousas.")

        did_l = None
        d_su_l = str(item_l.get("disciplina_sync_uuid") or "").strip()
        if d_su_l and d_su_l in mapa_disc_uuid_id:
            did_l = mapa_disc_uuid_id[d_su_l]
        elif item_l.get("disciplina_nome") and str(item_l["disciplina_nome"]).strip().lower() in mapa_disc_nome_id:
            did_l = mapa_disc_nome_id[str(item_l["disciplina_nome"]).strip().lower()]

        item_enriquecido = {
            **{k: v for k, v in item_l.items() if not str(k).startswith("_")},
            "sync_uuid": su_l,
            "_disciplina_id_local": did_l,
            "_usa_rastreador_arquivo_exato": False,
            "_arquivo_criado_lousa": "",
        }
        lousas_dir = obter_diretorio_dados() / "lousas"
        arqs_antes = (
            {p.resolve() for p in lousas_dir.iterdir() if p.is_file()}
            if lousas_dir.is_dir()
            else set()
        )
        try:
            proc_fn(item_enriquecido, img_bytes)
        except Exception as exc_foto:
            if item_enriquecido.get("_usa_rastreador_arquivo_exato"):
                arq_exato = Path(str(item_enriquecido.get("_arquivo_criado_lousa") or "")).name
                if arq_exato:
                    alvo_exato = lousas_dir / arq_exato
                    if alvo_exato.is_file() and alvo_exato.resolve() not in arqs_antes:
                        try:
                            alvo_exato.unlink(missing_ok=True)
                        except OSError:
                            pass
            elif lousas_dir.is_dir():
                for p_novo in list(lousas_dir.iterdir()):
                    if p_novo.is_file() and p_novo.resolve() not in arqs_antes:
                        try:
                            p_novo.unlink(missing_ok=True)
                        except OSError:
                            pass
            lousas_com_falha.append(
                {
                    "sync_uuid": su_l,
                    "mensagem": _mensagem_amigavel_falha_lousa(exc_foto),
                }
            )
            continue
        uuids_resumos_existentes.add(su_l)
        lousas_ocr_processadas += 1
        criados += 1

    return {
        "ok": True,
        "versao_schema": "3.1",
        "criados": criados,
        "atualizados": atualizados,
        "ignorados": ignorados,
        "removidos_tombstone": removidos_tombstone,
        "lousas_ocr_processadas": lousas_ocr_processadas,
        "lousas_com_falha": lousas_com_falha,
        "pacote_atualizado": exportar_pacote_sync_v31(),
    }
