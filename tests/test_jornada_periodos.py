"""
SUÍTE DA FUNDAÇÃO JORNADA `P0 + P1..P10` (`IMP-014` · `@SCN-024`): `test_jornada_periodos.py`
=============================================================================================
Valida em `PRANCHETA_DADOS_DIR` temporário (100% isolado de `dados/`):
1. Migração SQLite aditiva sobre tabela `disciplinas` legada de 8 colunas sem perda de dados,
   horas, tarefas ou estudos Anti-PDF, com inferência de `periodo_codigo` e backfill DCN.
2. Matriz `GRADE_JORNADA_ENG_CIVIL`: `P0` (6 matérias-base Vestibular Clean-Room) + `P1..P10`
   (52 disciplinas DCNs MEC) e idempotência HTTP por período individual e macro-ciclo legado,
   incluindo cálculo de `status_grade` relativo a `periodo_ativo`.
3. Persistência de `periodo_ativo` em `/api/configuracoes`, `/api/estado` e Backup/Restore
   `v3.0` (com fallback seguro para pacotes legados sem colunas de jornada).
4. Desempate ponderado determinístico de `rotear_fichas_catalogo` por período, disciplina e
   unidades/normas sem bloquear base interdisciplinar.
"""

from __future__ import annotations

import http.client
import json
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import MaestroRequisicoesHandler  # noqa: E402
from rotinas.agente_estudo import (  # noqa: E402
    CATALOGO_ENGENHARIA_3_ANO,
    CATALOGO_ENGENHARIA_CIVIL,
    extrair_formulas_e_obra,
    gerar_estudo_antipdf,
    processar_material_antipdf,
)
from rotinas.banco_dados import (  # noqa: E402
    inicializar_banco,
    listar_disciplinas,
    obter_conexao,
    obter_disciplina_por_id,
    obter_periodo_ativo,
    salvar_periodo_ativo,
)
from rotinas.catalogos import (  # noqa: E402
    CATALOGO_IES_ENG_CIVIL_BRASIL,
    GRADE_JORNADA_ENG_CIVIL,
    PERIODOS_VALIDOS,
    UFS_BRASIL,
    carregar_catalogo_ies_ativo,
    obter_catalogo_por_periodo,
    rotear_fichas_catalogo,
)


class _FakeServerJornada:
    server_port = 8765
    server_address = ("127.0.0.1", 8765)


class TestJornadaPeriodos(unittest.TestCase):
    def setUp(self) -> None:
        self._env_backup = {
            k: os.environ.get(k)
            for k in (
                "PRANCHETA_DADOS_DIR",
                "PRANCHETA_REQUIRE_LOGIN",
                "PRANCHETA_DENY_IFRAME",
                "PRANCHETA_EMAIL_SUPORTE",
                "PRANCHETA_NOTIFY_EMAIL",
                "PRANCHETA_SMTP_HOST",
                "PRANCHETA_SMTP_PORT",
                "PRANCHETA_SMTP_USER",
                "PRANCHETA_SMTP_PASS",
                "PRANCHETA_SMTP_FROM",
                "PRANCHETA_MEC_IES_URL",
            )
        }
        self._tmp = tempfile.TemporaryDirectory(prefix="prancheta_jornada_test_")
        os.environ["PRANCHETA_DADOS_DIR"] = self._tmp.name
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "0"
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"
        for k_opt in (
            "PRANCHETA_EMAIL_SUPORTE",
            "PRANCHETA_NOTIFY_EMAIL",
            "PRANCHETA_SMTP_HOST",
            "PRANCHETA_SMTP_PORT",
            "PRANCHETA_SMTP_USER",
            "PRANCHETA_SMTP_PASS",
            "PRANCHETA_SMTP_FROM",
            "PRANCHETA_MEC_IES_URL",
        ):
            os.environ.pop(k_opt, None)

    def tearDown(self) -> None:
        for k, v in self._env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmp.cleanup()

    def _req(
        self,
        metodo: str,
        rota: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        s_cli, s_srv = socket.socketpair()
        corpo = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else b""
        hdrs = {"Host": "127.0.0.1:8765", "Connection": "close"}
        if metodo == "POST":
            hdrs["Content-Type"] = "application/json"
            hdrs["Origin"] = "http://127.0.0.1:8765"
            hdrs["Content-Length"] = str(len(corpo))

        linhas = [f"{metodo} {rota} HTTP/1.1"] + [f"{k}: {v}" for k, v in hdrs.items()]
        cab = ("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8")

        def rodar() -> None:
            try:
                MaestroRequisicoesHandler(s_srv, ("127.0.0.1", 55123), _FakeServerJornada())
            finally:
                try:
                    s_srv.close()
                except OSError:
                    pass

        th = threading.Thread(target=rodar, daemon=True)
        th.start()
        try:
            s_cli.sendall(cab + corpo)
            resp = http.client.HTTPResponse(s_cli, method=metodo)
            resp.begin()
            raw = resp.read()
            return resp.status, json.loads(raw.decode("utf-8"))
        finally:
            s_cli.close()
            th.join(timeout=5)

    def test_01_migracao_aditiva_disciplinas_legadas_sem_perda(self) -> None:
        """@SCN-024 (a): tabela `disciplinas` legada de 8 colunas migra sem perder horas, tarefas ou resumos."""
        db_path = Path(self._tmp.name) / "estudos_civil.db"
        conn = sqlite3.connect(str(db_path))
        conn.executescript(
            """
            CREATE TABLE disciplinas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                semestre TEXT NOT NULL,
                eixo TEXT NOT NULL,
                pct_teoria INTEGER NOT NULL DEFAULT 30,
                pct_calculo INTEGER NOT NULL DEFAULT 70,
                cor TEXT NOT NULL DEFAULT '#2563eb',
                horas_estudadas REAL NOT NULL DEFAULT 0.0
            );
            CREATE TABLE tarefas (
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
            CREATE TABLE resumos_antipdf (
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
        registros_legados = [
            ("Física — Mecânica, Hidrostática & Energia", "Vestibular", "Base Vestibular", 30, 70, "#0284c7", 4.5),
            ("Cálculo Diferencial e Integral I–III", "1º–3º Semestres", "Ciências Básicas", 20, 80, "#2563eb", 9.25),
            ("Topografia e Geoprocessamento", "4º Semestre", "Infraestrutura", 35, 65, "#16a34a", 3.0),
            ("Estruturas de Concreto Armado I", "6º Semestre", "Estruturas", 25, 75, "#7c3aed", 14.75),
            ("Saneamento Básico (Água e Esgoto)", "8º Semestre", "Hidráulica", 35, 65, "#0891b2", 2.0),
            ("Trabalho de Conclusão de Curso (TCC)", "10º Semestre", "Projeto Final", 50, 50, "#1d4ed8", 1.5),
        ]
        conn.executemany(
            """
            INSERT INTO disciplinas (nome, semestre, eixo, pct_teoria, pct_calculo, cor, horas_estudadas)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            registros_legados,
        )
        conn.execute(
            """
            INSERT INTO tarefas (disciplina_id, titulo, tipo, prazo, prioridade, tempo_estimado_min, concluida, criada_em)
            VALUES (4, 'Prova Vigas NBR 6118', 'Prova', '2026-12-28', 'Alta', 120, 0, '2026-12-20 10:00');
            """
        )
        conn.execute(
            """
            INSERT INTO resumos_antipdf (
                disciplina_id, titulo, origem_arquivo, texto_original_trecho, resumo_direto,
                mapa_mental, formulas_obra, perguntas_fixacao, modo_geracao, revisado, criado_em
            )
            VALUES (4, 'Domínios NBR 6118', 'aula.pdf', 'x/d <= 0.45', '["síntese"]', 'mapa', '[]', '[]', 'PRISMA', 1, '2026-12-20 10:05');
            """
        )
        conn.commit()
        conn.close()

        # Executa migração aditiva idempotente
        inicializar_banco()

        conn_pos = obter_conexao()
        try:
            tabelas = [
                r["name"]
                for r in conn_pos.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
                ).fetchall()
            ]
            self.assertEqual(len(tabelas), 12)
            self.assertIn("sugestoes_melhoria", tabelas)
            cols_disc = {r["name"] for r in conn_pos.execute("PRAGMA table_info(disciplinas);").fetchall()}
            self.assertIn("periodo_codigo", cols_disc)
            self.assertIn("status_grade", cols_disc)
            self.assertIn("prerequisitos_json", cols_disc)

            qtd_tarefas = conn_pos.execute("SELECT COUNT(*) AS c FROM tarefas;").fetchone()["c"]
            qtd_resumos = conn_pos.execute("SELECT COUNT(*) AS c FROM resumos_antipdf;").fetchone()["c"]
            self.assertEqual(qtd_tarefas, 1)
            self.assertEqual(qtd_resumos, 1)
        finally:
            conn_pos.close()

        self.assertEqual(obter_periodo_ativo(), "P5")
        por_nome = {d["nome"]: d for d in listar_disciplinas()}
        self.assertEqual(por_nome["Física — Mecânica, Hidrostática & Energia"]["periodo_codigo"], "P0")
        self.assertEqual(por_nome["Cálculo Diferencial e Integral I–III"]["periodo_codigo"], "P1")
        self.assertEqual(por_nome["Topografia e Geoprocessamento"]["periodo_codigo"], "P4")
        self.assertEqual(por_nome["Estruturas de Concreto Armado I"]["periodo_codigo"], "P6")
        self.assertEqual(por_nome["Saneamento Básico (Água e Esgoto)"]["periodo_codigo"], "P8")
        self.assertEqual(por_nome["Trabalho de Conclusão de Curso (TCC)"]["periodo_codigo"], "P10")

        # Horas e pré-requisitos DCN preservados/preenchidos
        concreto = obter_disciplina_por_id(por_nome["Estruturas de Concreto Armado I"]["id"])
        self.assertIsNotNone(concreto)
        self.assertEqual(concreto["horas_estudadas"], 14.75)
        self.assertEqual(concreto["status_grade"], "cursando")
        self.assertIn("Resistência dos Materiais II", concreto["prerequisitos"])
        self.assertIsInstance(concreto["prerequisitos"], list)

        # Segunda inicialização é idempotente e não sobrescreve pré-requisito customizado não-vazio
        conn_custom = obter_conexao()
        try:
            conn_custom.execute(
                "UPDATE disciplinas SET prerequisitos_json = ? WHERE id = ?;",
                (json.dumps(["Pré-requisito Customizado"]), concreto["id"]),
            )
            conn_custom.commit()
        finally:
            conn_custom.close()

        inicializar_banco()
        concreto_re = obter_disciplina_por_id(concreto["id"])
        self.assertEqual(concreto_re["prerequisitos"], ["Pré-requisito Customizado"])
        self.assertEqual(concreto_re["horas_estudadas"], 14.75)

    def test_02_grade_p0_e_p1_p10_dcns_e_idempotencia_http(self) -> None:
        """@SCN-024 (b): valida P0 (6 matérias) + P1..P10 (52 disciplinas DCNs) e idempotência HTTP."""
        inicializar_banco()

        self.assertEqual(
            PERIODOS_VALIDOS,
            ("P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10"),
        )
        self.assertEqual(len(GRADE_JORNADA_ENG_CIVIL["P0"]["materias"]), 6)

        nomes_acumulados = {m[0] for m in GRADE_JORNADA_ENG_CIVIL["P0"]["materias"]}
        total_graduacao = 0
        for idx in range(1, 11):
            cod = f"P{idx}"
            materias_p = GRADE_JORNADA_ENG_CIVIL[cod]["materias"]
            self.assertGreaterEqual(len(materias_p), 5)
            self.assertLessEqual(len(materias_p), 6)
            total_graduacao += len(materias_p)
            for nome, semestre, p_cod, eixo, pct_t, cor, prereqs in materias_p:
                self.assertEqual(p_cod, cod)
                self.assertTrue(nome and semestre and eixo and cor.startswith("#"))
                self.assertTrue(5 <= pct_t <= 95)
                for pre in prereqs:
                    self.assertIn(
                        pre,
                        nomes_acumulados,
                        f"Pré-requisito '{pre}' de '{nome}' ({cod}) deve pertencer a período anterior",
                    )
            nomes_acumulados.update(m[0] for m in materias_p)

        self.assertEqual(total_graduacao, 52)

        # GET /api/disciplinas/catalogo-periodos devolve ciclos legados + 11 períodos + periodo_ativo
        st_cat, r_cat = self._req("GET", "/api/disciplinas/catalogo-periodos")
        self.assertEqual(st_cat, 200)
        self.assertTrue(r_cat["ok"])
        self.assertEqual([c["id"] for c in r_cat["ciclos"]], ["basico", "profissionalizante", "avancado"])
        self.assertEqual([p["codigo"] for p in r_cat["periodos"]], list(PERIODOS_VALIDOS))
        self.assertEqual(r_cat["periodo_ativo"], "P5")

        # Com periodo_ativo = P5: P0 entra como 'concluida', P5 como 'cursando', P8 como 'planejada'
        st_p0_1, r_p0_1 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"periodo_codigo": "P0"})
        self.assertEqual(st_p0_1, 200)
        self.assertEqual(r_p0_1["adicionadas_qtd"], 6)
        self.assertEqual(r_p0_1["ja_existentes_qtd"], 0)
        por_nome = {d["nome"]: d for d in r_p0_1["disciplinas"]}
        self.assertEqual(por_nome["Matemática & Geometria para Engenharia"]["status_grade"], "concluida")

        st_p0_2, r_p0_2 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"periodo_codigo": "P0"})
        self.assertEqual(st_p0_2, 200)
        self.assertEqual(r_p0_2["adicionadas_qtd"], 0)
        self.assertEqual(r_p0_2["ja_existentes_qtd"], 6)

        st_p5, r_p5 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"periodo_codigo": "P5"})
        self.assertEqual(st_p5, 200)
        self.assertGreaterEqual(r_p5["adicionadas_qtd"], 1)
        por_nome_p5 = {d["nome"]: d for d in r_p5["disciplinas"]}
        for nome_add in r_p5["adicionadas"]:
            self.assertEqual(por_nome_p5[nome_add]["status_grade"], "cursando")

        st_p8, r_p8 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"periodo_codigo": "P8"})
        self.assertEqual(st_p8, 200)
        self.assertEqual(r_p8["adicionadas_qtd"], 5)
        por_nome_p8 = {d["nome"]: d for d in r_p8["disciplinas"]}
        self.assertEqual(por_nome_p8["Concreto Protendido"]["status_grade"], "planejada")

        # Retrocompatibilidade exata com macro-ciclo 'avancado' (2ª aplicação -> ja_existentes_qtd == 8)
        st_av1, _ = self._req("POST", "/api/disciplinas/aplicar-periodo", {"ciclo_id": "avancado"})
        self.assertEqual(st_av1, 200)
        st_av2, r_av2 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"ciclo_id": "avancado"})
        self.assertEqual(st_av2, 200)
        self.assertEqual(r_av2["adicionadas_qtd"], 0)
        self.assertEqual(r_av2["ja_existentes_qtd"], 8)

        # POST /api/disciplinas e /api/disciplinas/editar com metadados opcionais
        st_cr, r_cr = self._req(
            "POST",
            "/api/disciplinas",
            {
                "nome": "Tópicos de Pontes Estaiadas",
                "semestre": "Optativa",
                "eixo": "Estruturas",
                "pct_teoria": 30,
                "periodo_codigo": "ELETIVA",
                "status_grade": "planejada",
                "prerequisitos": ["Pontes e Obras de Arte Especiais"],
            },
        )
        self.assertEqual(st_cr, 201)
        disc_nova = r_cr["disciplina"]
        self.assertEqual(disc_nova["periodo_codigo"], "ELETIVA")
        self.assertEqual(disc_nova["status_grade"], "planejada")
        self.assertEqual(disc_nova["prerequisitos"], ["Pontes e Obras de Arte Especiais"])

        st_ed, r_ed = self._req(
            "POST",
            "/api/disciplinas/editar",
            {
                "id": disc_nova["id"],
                "nome": "Tópicos de Pontes Estaiadas",
                "semestre": "10º Semestre",
                "eixo": "Estruturas",
                "pct_teoria": 35,
                "periodo_codigo": "P10",
                "status_grade": "cursando",
            },
        )
        self.assertEqual(st_ed, 200)
        self.assertEqual(r_ed["disciplina"]["periodo_codigo"], "P10")
        self.assertEqual(r_ed["disciplina"]["status_grade"], "cursando")
        self.assertEqual(r_ed["disciplina"]["prerequisitos"], ["Pontes e Obras de Arte Especiais"])

        st_bad, _ = self._req(
            "POST",
            "/api/disciplinas",
            {"nome": "Inválida", "periodo_codigo": "P99"},
        )
        self.assertEqual(st_bad, 400)

    def test_03_persistencia_periodo_ativo_configuracoes_estado_e_backup_v3(self) -> None:
        """@SCN-024 (c): valida `periodo_ativo` em /api/configuracoes, /api/estado e backup/restore v3.0."""
        inicializar_banco()

        st_e0, est0 = self._req("GET", "/api/estado")
        self.assertEqual(st_e0, 200)
        self.assertEqual(est0["periodo_ativo"], "P5")

        # Atualiza email_aluno e depois atualiza apenas periodo_ativo sem apagar email_aluno
        st_c1, r_c1 = self._req(
            "POST",
            "/api/configuracoes",
            {"email_aluno": "estudante.civil@exemplo.org"},
        )
        self.assertEqual(st_c1, 200)
        self.assertEqual(r_c1["email_aluno"], "estudante.civil@exemplo.org")
        self.assertEqual(r_c1["periodo_ativo"], "P5")

        st_c2, r_c2 = self._req("POST", "/api/configuracoes", {"periodo_ativo": "P0"})
        self.assertEqual(st_c2, 200)
        self.assertEqual(r_c2["periodo_ativo"], "P0")
        self.assertEqual(r_c2["email_aluno"], "estudante.civil@exemplo.org")

        for dom_ok in ("P10", "ELETIVA", "TODOS", "P3"):
            self.assertEqual(salvar_periodo_ativo(dom_ok), dom_ok)

        with self.assertRaises(ValueError):
            salvar_periodo_ativo("P11")
        st_c_err, _ = self._req("POST", "/api/configuracoes", {"periodo_ativo": "INVALIDO"})
        self.assertEqual(st_c_err, 400)

        # Exporta backup v3.0 com periodo_ativo = P3 e uma matéria P3 concluída
        self._req(
            "POST",
            "/api/disciplinas",
            {
                "nome": "Geologia de Engenharia",
                "semestre": "3º Semestre",
                "eixo": "Geotecnia",
                "pct_teoria": 55,
                "periodo_codigo": "P3",
                "status_grade": "concluida",
                "prerequisitos": ["Química Tecnológica Aplicada"],
            },
        )
        st_bk, pacote_bkp = self._req("GET", "/api/backup-json")
        self.assertEqual(st_bk, 200)
        self.assertEqual(pacote_bkp["configuracoes_publicas"]["periodo_ativo"], "P3")

        # Muda estado local e restaura o backup em modo substituir
        salvar_periodo_ativo("P9")
        st_rs, r_rs = self._req(
            "POST",
            "/api/backup-restaurar",
            {"pacote": pacote_bkp, "modo": "substituir"},
        )
        self.assertEqual(st_rs, 200)
        self.assertTrue(r_rs["ok"])
        self.assertEqual(obter_periodo_ativo(), "P3")
        geo = next(d for d in listar_disciplinas() if d["nome"] == "Geologia de Engenharia")
        self.assertEqual(geo["periodo_codigo"], "P3")
        self.assertEqual(geo["status_grade"], "concluida")
        self.assertEqual(geo["prerequisitos"], ["Química Tecnológica Aplicada"])

        # Fallback seguro para pacote legado (sem periodo_codigo/status_grade/prerequisitos_json)
        pacote_legado = {
            "versao_schema": "2.2",
            "disciplinas": [
                {
                    "id": 1,
                    "nome": "Estruturas de Concreto Armado I",
                    "semestre": "6º Semestre",
                    "eixo": "Estruturas",
                    "pct_teoria": 25,
                    "cor": "#7c3aed",
                    "horas_estudadas": 5.5,
                }
            ],
            "tarefas": [],
            "resumos": [],
            "configuracoes_publicas": {"periodo_ativo": "FORA_DOMINIO"},
        }
        st_leg, r_leg = self._req(
            "POST",
            "/api/backup-restaurar",
            {"pacote": pacote_legado, "modo": "substituir"},
        )
        self.assertEqual(st_leg, 200)
        self.assertTrue(r_leg["ok"])
        self.assertEqual(obter_periodo_ativo(), "P5")
        conc_leg = listar_disciplinas()[0]
        self.assertEqual(conc_leg["periodo_codigo"], "P6")
        self.assertEqual(conc_leg["status_grade"], "cursando")
        self.assertIn("Resistência dos Materiais II", conc_leg["prerequisitos"])

    def test_04_roteador_ponderado_desempate_por_periodo_disciplina_e_unidades(self) -> None:
        """@SCN-024 (d): valida partição de 66 fichas (54 P1..P10 + 12 P0) e desempate ponderado de `rotear_fichas_catalogo`."""
        self.assertIs(CATALOGO_ENGENHARIA_CIVIL, CATALOGO_ENGENHARIA_3_ANO)
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)
        self.assertEqual(len(obter_catalogo_por_periodo("vestibular")), 12)
        self.assertEqual(len(obter_catalogo_por_periodo("basico")), 17)
        self.assertEqual(len(obter_catalogo_por_periodo("profissionalizante")), 22)
        self.assertEqual(len(obter_catalogo_por_periodo("avancado")), 15)
        self.assertEqual(
            len(obter_catalogo_por_periodo("basico"))
            + len(obter_catalogo_por_periodo("profissionalizante"))
            + len(obter_catalogo_por_periodo("avancado")),
            54,
        )
        self.assertEqual(
            len(obter_catalogo_por_periodo("vestibular"))
            + len(obter_catalogo_por_periodo("basico"))
            + len(obter_catalogo_por_periodo("profissionalizante"))
            + len(obter_catalogo_por_periodo("avancado")),
            66,
        )
        for ficha in CATALOGO_ENGENHARIA_CIVIL:
            self.assertTrue(ficha.get("eixo"))
            self.assertIsInstance(ficha.get("periodos"), list)
            self.assertGreater(len(ficha["periodos"]), 0)
            self.assertIsInstance(ficha.get("disciplinas_alvo"), list)
            self.assertIsInstance(ficha.get("unidades_chave"), list)

        # 1. Desempate do gatilho compartilhado "esbeltez": P5/ResMat II (Euler) vs P8/Metálicas (NBR 8800)
        texto_esbeltez = "Cálculo do índice de esbeltez limite em barra comprimida axialmente."
        top_p5 = rotear_fichas_catalogo(
            texto_esbeltez,
            disciplina_nome="Resistência dos Materiais II",
            periodo_codigo="P5",
            top_k=2,
        )
        top_p8 = rotear_fichas_catalogo(
            texto_esbeltez,
            disciplina_nome="Estruturas Metálicas",
            periodo_codigo="P8",
            top_k=2,
        )
        self.assertIn("Euler", top_p5[0]["conceito"])
        self.assertIn("NBR 8800", top_p8[0]["conceito"])

        # Desempate exclusivamente por norma/unidade no texto (sem período ou disciplina)
        top_norma = rotear_fichas_catalogo(
            "Verificação do índice de esbeltez e fator f_y segundo NBR 8800 em cm e MPa.",
            top_k=2,
        )
        self.assertIn("NBR 8800", top_norma[0]["conceito"])

        # 2. Desempate "cobrimento e corrosão": P6/Concreto I vs P9/Patologia (NBR 15575)
        texto_cobrimento = "Avaliação do cobrimento nominal contra corrosão das armaduras de concreto."
        r_p6 = rotear_fichas_catalogo(
            texto_cobrimento,
            disciplina_nome="Estruturas de Concreto Armado I",
            periodo_codigo="P6",
            top_k=2,
        )
        r_p9 = rotear_fichas_catalogo(
            texto_cobrimento + " Vida útil de 50 anos pela NBR 15575.",
            disciplina_nome="Patologia e Recuperação das Estruturas",
            periodo_codigo="P9",
            top_k=2,
        )
        self.assertIn("Ancoragem", r_p6[0]["conceito"])
        self.assertIn("Patologia", r_p9[0]["conceito"])

        # 3. Não bloqueia base interdisciplinar: aluno no P9 estudando Bernoulli/perda de carga (P0/P4/P5)
        r_inter = rotear_fichas_catalogo(
            "Equação de Bernoulli e perda de carga contínua de Darcy-Weisbach na tubulação.",
            disciplina_nome="Saneamento Básico (Água e Esgoto)",
            periodo_codigo="P9",
            top_k=3,
        )
        self.assertTrue(any("Bernoulli" in f["conceito"] for f in r_inter))

        # 4. Integração com extrair_formulas_e_obra, processar_material_antipdf e gerar_estudo_antipdf
        _, fichas_ext = extrair_formulas_e_obra(
            texto_esbeltez + " Dimensionamento de perfis comprimidos.",
            disciplina_nome="Estruturas Metálicas",
            periodo_codigo="P8",
        )
        self.assertIn("NBR 8800", fichas_ext[0]["conceito"])

        estudo = gerar_estudo_antipdf(
            texto=(
                "Na verificação de barras comprimidas de aço, o índice de esbeltez governa a flambagem "
                "global e o fator redutor de resistência conforme limites normativos de projeto."
            ),
            titulo="Esbeltez em Perfis Comprimidos",
            disciplina_nome="Estruturas Metálicas",
            periodo_codigo="P8",
        )
        self.assertTrue(any("NBR 8800" in c["conceito"] for c in estudo["formulas_obra"]))
        estudo_proc = processar_material_antipdf(
            texto=(
                "Na verificação de barras comprimidas, o índice de esbeltez governa a carga crítica "
                "elástica da coluna biarticulada no laboratório estrutural."
            ),
            titulo="Esbeltez de Colunas",
            disciplina_nome="Resistência dos Materiais II",
            periodo_codigo="P5",
        )
        self.assertTrue(any("Euler" in c["conceito"] for c in estudo_proc["formulas_obra"]))

    def test_05_jornada_visual_escolha_semestre_definir_ativo_e_ui_hig(self) -> None:
        """@SCN-025: valida periodos_jornada em /api/estado, definir_como_ativo=True, edição status_grade e UI Apple HIG v3.0."""
        inicializar_banco()

        # (a) GET /api/estado hidrata periodo_ativo + periodos_jornada (11 períodos P0..P10) em 1 roundtrip
        st_est0, est0 = self._req("GET", "/api/estado")
        self.assertEqual(st_est0, 200)
        self.assertEqual(est0["periodo_ativo"], "P5")
        self.assertIn("periodos_jornada", est0)
        periodos = est0["periodos_jornada"]
        self.assertEqual(len(periodos), 11)
        self.assertEqual([p["codigo"] for p in periodos], list(PERIODOS_VALIDOS))
        self.assertEqual(len(periodos[0]["materias"]), 6)
        self.assertTrue(all("prerequisitos" in m for m in periodos[5]["materias"]))

        # Cria 1 estudo salvo na Biblioteca vinculado a uma disciplina do P5 (nunca pode sumir ao trocar de etapa)
        disc_p5 = est0["disciplinas"][0]
        st_res, resp_res = self._req(
            "POST",
            "/api/antipdf/processar",
            {
                "disciplina_id": disc_p5["id"],
                "titulo": "Estudo Flambagem P5",
                "texto": (
                    "Análise de flambagem elástica de Euler em pilares biarticulados sob compressão axial "
                    "com verificação do índice de esbeltez e raio de giração da seção transversal em kN e cm."
                ),
            },
        )
        self.assertIn(st_res, (200, 201))
        resumo_p5_id = resp_res["resumo"]["id"]

        # (b) POST /api/disciplinas/aplicar-periodo com definir_como_ativo=True -> muda para P0 e carrega como 'cursando'
        st_ap0, r_ap0 = self._req(
            "POST",
            "/api/disciplinas/aplicar-periodo",
            {"periodo_codigo": "P0", "definir_como_ativo": True},
        )
        self.assertEqual(st_ap0, 200)
        self.assertTrue(r_ap0["ok"])
        self.assertTrue(r_ap0["definir_como_ativo"])
        self.assertEqual(r_ap0["periodo_ativo"], "P0")
        self.assertEqual(r_ap0["adicionadas_qtd"], 6)
        por_nome_p0 = {d["nome"]: d for d in r_ap0["disciplinas"]}
        for nome_p0 in r_ap0["adicionadas"]:
            self.assertEqual(por_nome_p0[nome_p0]["status_grade"], "cursando")
            self.assertEqual(por_nome_p0[nome_p0]["periodo_codigo"], "P0")

        # Com periodo_ativo == P0, carrega P3 sem ativar (definir_como_ativo=False) -> matérias P3 entram como 'planejada'
        st_p3_plan, r_p3_plan = self._req(
            "POST",
            "/api/disciplinas/aplicar-periodo",
            {"periodo_codigo": "P3", "definir_como_ativo": False},
        )
        self.assertEqual(st_p3_plan, 200)
        self.assertEqual(r_p3_plan["periodo_ativo"], "P0")
        qtd_p3 = len(GRADE_JORNADA_ENG_CIVIL["P3"]["materias"])
        self.assertEqual(r_p3_plan["adicionadas_qtd"], qtd_p3)
        por_nome_plan = {d["nome"]: d for d in r_p3_plan["disciplinas"]}
        estatica = por_nome_plan["Mecânica Geral (Estática)"]
        self.assertEqual(estatica["status_grade"], "planejada")

        # (c) Edição de status_grade via POST /api/disciplinas/editar: marca 'Mecânica Geral (Estática)' como 'concluida'
        self._req("POST", "/api/disciplinas/horas", {"disciplina_id": estatica["id"], "minutos": 45})
        st_ed_conc, r_ed_conc = self._req(
            "POST",
            "/api/disciplinas/editar",
            {
                "id": estatica["id"],
                "nome": estatica["nome"],
                "semestre": estatica["semestre"],
                "eixo": estatica["eixo"],
                "pct_teoria": estatica["pct_teoria"],
                "cor": estatica["cor"],
                "periodo_codigo": estatica["periodo_codigo"],
                "status_grade": "concluida",
                "prerequisitos": estatica["prerequisitos"],
            },
        )
        self.assertEqual(st_ed_conc, 200)
        self.assertEqual(r_ed_conc["disciplina"]["status_grade"], "concluida")
        self.assertEqual(r_ed_conc["disciplina"]["horas_estudadas"], 0.75)

        # Agora define P3 como semestre ativo (definir_como_ativo=True):
        # - persiste periodo_ativo = P3
        # - promove as demais P3 de 'planejada' -> 'cursando'
        # - NÃO regride 'Mecânica Geral (Estática)' que já estava 'concluida'
        # - preserva integralmente matérias anteriores e o estudo salvo do P5 na Biblioteca
        st_ap3, r_ap3 = self._req(
            "POST",
            "/api/disciplinas/aplicar-periodo",
            {"periodo_codigo": "P3", "definir_como_ativo": True},
        )
        self.assertEqual(st_ap3, 200)
        self.assertEqual(r_ap3["periodo_ativo"], "P3")
        self.assertEqual(r_ap3["adicionadas_qtd"], 0)
        self.assertEqual(r_ap3["ja_existentes_qtd"], qtd_p3)
        self.assertEqual(r_ap3["promovidas_cursando_qtd"], qtd_p3 - 1)

        st_est_pos, est_pos = self._req("GET", "/api/estado")
        self.assertEqual(st_est_pos, 200)
        self.assertEqual(est_pos["periodo_ativo"], "P3")
        self.assertTrue(any(r["id"] == resumo_p5_id for r in est_pos["resumos"]))
        por_nome_pos = {d["nome"]: d for d in est_pos["disciplinas"]}
        self.assertEqual(por_nome_pos["Mecânica Geral (Estática)"]["status_grade"], "concluida")
        self.assertEqual(por_nome_pos["Mecânica Geral (Estática)"]["horas_estudadas"], 0.75)
        for m_p3 in GRADE_JORNADA_ENG_CIVIL["P3"]["materias"]:
            nome_m = m_p3[0]
            if nome_m != "Mecânica Geral (Estática)":
                self.assertEqual(por_nome_pos[nome_m]["status_grade"], "cursando")

        # (d) Auditoria estática de index.html, style.css e script.js (Apple HIG v3.0, zero emojis, zero inline JS)
        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        css = (BASE_DIR / "interface" / "style.css").read_text(encoding="utf-8")
        js = (BASE_DIR / "interface" / "script.js").read_text(encoding="utf-8")

        for dom_id in (
            'id="btn-hoje-trocar-etapa"',
            'id="painel-jornada-periodos"',
            'id="regua-periodos-jornada"',
            'id="previa-periodo-box"',
            'id="btn-definir-periodo-e-carregar"',
            'id="btn-apenas-definir-periodo"',
            'id="barra-filtro-grade"',
            'id="filtro-escopo-grade"',
            'id="filtro-status-grade"',
            'id="disc-status-grade"',
            'id="select-ciclo-grade"',
            'id="btn-aplicar-ciclo-grade"',
        ):
            self.assertIn(dom_id, html)

        self.assertIn("Minha Etapa da Jornada (P0 ao 10º)", html)
        for bloco_label in (
            "Ingresso P0",
            "Ciclo Básico P1–P4",
            "Profissionalizante P5–P7",
            "Avançado & Obra P8–P10",
            "data-periodo-filtro-todas",
        ):
            self.assertIn(bloco_label, js)

        # Priorização com <optgroup> em popularSelectsDisciplinas e Biblioteca intacta
        m_pop = re.search(
            r"function\s+popularSelectsDisciplinas\s*\(\)\s*\{(?P<corpo>[\s\S]*?)\n\}",
            js,
        )
        self.assertIsNotNone(m_pop)
        self.assertIn("<optgroup", m_pop.group("corpo"))

        m_bib = re.search(
            r"function\s+renderizarHistoricoResumos\s*\(\)\s*\{(?P<corpo>[\s\S]*?)\n\}",
            js,
        )
        self.assertIsNotNone(m_bib)
        self.assertNotIn("periodoAtivo", m_bib.group("corpo"))
        self.assertNotIn("periodo_ativo", m_bib.group("corpo"))

        # Alvos de toque >= 44px, zero emojis literais e zero handlers JS inline
        self.assertIn(".periodo-chip-btn", css)
        self.assertIn(".hoje-stage-pill", css)
        re_emoji = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        self.assertEqual(re_emoji.findall(html), [])
        self.assertEqual(re_emoji.findall(js), [])
        self.assertIsNone(
            re.search(r"\bon(?:click|submit|change|input|keyup|keydown)\s*=", html, re.IGNORECASE)
        )

    def test_06_perfil_aluno_sugestoes_melhoria_limite_8kb_e_mailto_condicional(self) -> None:
        """@SCN-026: valida perfil_aluno pós-login, sugestoes_melhoria (201/400/413 > 8KB), Backup v3.0 e mailto condicional."""
        inicializar_banco()

        # 1. Sem PRANCHETA_EMAIL_SUPORTE: email_suporte vem vazio (zero e-mail hardcoded)
        st_e0, est0 = self._req("GET", "/api/estado")
        self.assertEqual(st_e0, 200)
        self.assertEqual(est0["email_suporte"], "")
        self.assertEqual(
            set(est0["perfil_aluno"].keys()),
            {
                "nome_aluno",
                "email_aluno",
                "instituicao_aluno",
                "unidade_aluno",
                "ra_turma_aluno",
                "objetivo_aluno",
                "periodo_ativo",
                "aceite_lgpd_perfil",
            },
        )

        # 2. Atualização parcial não-destrutiva de perfil_aluno em POST /api/configuracoes
        st_cfg1, r_cfg1 = self._req(
            "POST",
            "/api/configuracoes",
            {
                "nome_aluno": "Marina Costa",
                "email_aluno": "marina.civil@universidade.edu.br",
                "instituicao_aluno": "Escola de Engenharia Civil",
                "objetivo_aluno": "calculo_projetos",
                "periodo_ativo": "P6",
            },
        )
        self.assertEqual(st_cfg1, 200)
        self.assertEqual(r_cfg1["perfil_aluno"]["nome_aluno"], "Marina Costa")
        self.assertEqual(r_cfg1["perfil_aluno"]["objetivo_aluno"], "calculo_projetos")
        self.assertEqual(r_cfg1["periodo_ativo"], "P6")

        # Atualiza apenas periodo_ativo -> preserva todas as demais chaves do perfil
        st_cfg2, r_cfg2 = self._req("POST", "/api/configuracoes", {"periodo_ativo": "P7"})
        self.assertEqual(st_cfg2, 200)
        self.assertEqual(r_cfg2["perfil_aluno"]["nome_aluno"], "Marina Costa")
        self.assertEqual(r_cfg2["perfil_aluno"]["email_aluno"], "marina.civil@universidade.edu.br")
        self.assertEqual(r_cfg2["perfil_aluno"]["instituicao_aluno"], "Escola de Engenharia Civil")
        self.assertEqual(r_cfg2["perfil_aluno"]["objetivo_aluno"], "calculo_projetos")
        self.assertEqual(r_cfg2["perfil_aluno"]["periodo_ativo"], "P7")

        # Domínios/limites inválidos em perfil -> 400
        st_bad_obj, _ = self._req("POST", "/api/configuracoes", {"objetivo_aluno": "invalido"})
        self.assertEqual(st_bad_obj, 400)
        st_bad_nome, _ = self._req("POST", "/api/configuracoes", {"nome_aluno": "A" * 121})
        self.assertEqual(st_bad_nome, 400)

        # 3. POST /api/sugestoes -> 201 com persistência das 19 colunas + texto_formatado + telemetria
        st_sug, r_sug = self._req(
            "POST",
            "/api/sugestoes",
            {
                "categoria": "conteudo_materia_nbr",
                "impacto": "essencial_provas",
                "area_app": "Estúdio & Lousas (PRISMA)",
                "disciplina_nome": "Fundações e Obras de Terra",
                "relato": "Seria excelente incluir uma ficha comentada de capacidade de carga de estacas pela NBR 6122.",
                "aceita_retorno": True,
                "contexto_aba": "tab-antipdf:estudio",
                "tema_visual": "dark-ag",
                "dispositivo_viewport": "desktop-1280x800",
            },
        )
        self.assertEqual(st_sug, 201)
        self.assertTrue(r_sug["ok"])
        sug_obj = r_sug["sugestao"]
        self.assertEqual(sug_obj["nome_aluno"], "Marina Costa")
        self.assertEqual(sug_obj["periodo_ativo"], "P7")
        self.assertEqual(sug_obj["aceita_retorno"], 1)
        self.assertEqual(sug_obj["faixa_uso_estudos"], "0")
        self.assertIn("NBR 6122", r_sug["texto_formatado"])
        self.assertIn("Diagnóstico Local Automático", r_sug["texto_formatado"])

        # Validações 400 em POST /api/sugestoes (categoria, impacto, relato curto < 10 e longo > 2000)
        for bad_payload in (
            {"categoria": "fora_dominio", "relato": "Relato válido com mais de dez caracteres."},
            {"categoria": "elogio", "impacto": "urgente", "relato": "Relato válido com mais de dez caracteres."},
            {"categoria": "elogio", "relato": "   curto  "},
            {"categoria": "elogio", "relato": "X" * 2001},
        ):
            st_b, _ = self._req("POST", "/api/sugestoes", bad_payload)
            self.assertEqual(st_b, 400)

        # Teto estrito <= 8192 bytes -> 413 Payload Too Large
        st_413, _ = self._req(
            "POST",
            "/api/sugestoes",
            {"categoria": "ideia_funcionalidade", "relato": "R" * 8300},
        )
        self.assertEqual(st_413, 413)

        # 4. GET /api/sugestoes e PRANCHETA_EMAIL_SUPORTE condicional
        os.environ["PRANCHETA_EMAIL_SUPORTE"] = "suporte.academico@exemplo.org"
        st_ls, r_ls = self._req("GET", "/api/sugestoes")
        self.assertEqual(st_ls, 200)
        self.assertEqual(len(r_ls["sugestoes"]), 1)
        self.assertEqual(r_ls["email_suporte"], "suporte.academico@exemplo.org")
        self.assertIn("NBR 6122", r_ls["sugestoes"][0]["texto_formatado"])

        # Rotas públicas nunca expõem perfil ou sugestões (RN-007 / RN-032)
        for rota_pub in ("/api/health", "/api/sessao"):
            st_p, r_p = self._req("GET", rota_pub)
            self.assertEqual(st_p, 200)
            dump_pub = json.dumps(r_p, ensure_ascii=False)
            self.assertNotIn("Marina Costa", dump_pub)
            self.assertNotIn("marina.civil@universidade.edu.br", dump_pub)
            self.assertNotIn("NBR 6122", dump_pub)

        # 5. Backup & Restore v3.0 inclui as 5 chaves de perfil e sugestoes_melhoria
        st_bkp, pac = self._req("GET", "/api/backup-json")
        self.assertEqual(st_bkp, 200)
        self.assertEqual(pac["configuracoes_publicas"]["nome_aluno"], "Marina Costa")
        self.assertEqual(pac["configuracoes_publicas"]["instituicao_aluno"], "Escola de Engenharia Civil")
        self.assertEqual(pac["configuracoes_publicas"]["objetivo_aluno"], "calculo_projetos")
        self.assertEqual(len(pac["sugestoes_melhoria"]), 1)

        self._req("POST", "/api/configuracoes", {"nome_aluno": "Outro Nome", "periodo_ativo": "P1"})
        st_rst, r_rst = self._req("POST", "/api/backup-restaurar", {"pacote": pac, "modo": "substituir"})
        self.assertEqual(st_rst, 200)
        self.assertEqual(r_rst["resumo_importacao"]["sugestoes"], 1)
        _, est_rst = self._req("GET", "/api/estado")
        self.assertEqual(est_rst["perfil_aluno"]["nome_aluno"], "Marina Costa")
        self.assertEqual(est_rst["periodo_ativo"], "P7")

        # 6. Auditoria estática do Modal Apple HIG e mailto condicional (zero e-mail hardcoded)
        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        js = (BASE_DIR / "interface" / "script.js").read_text(encoding="utf-8")
        for req_html in (
            'id="modal-perfil-sugestoes"',
            'id="btn-sistema-perfil-sugestoes"',
            'id="btn-hoje-perfil-sugestoes"',
            'data-mais-action="perfil-sugestoes"',
            'id="btn-copiar-sugestao-formatada"',
            'id="link-mailto-sugestao"',
        ):
            self.assertIn(req_html, html)
        self.assertIn("mailto:", js)
        self.assertIn("estado.emailSuporte", js)

    def test_07_catalogo_ies_mec_unidade_smtp_lgpd_e_licenca_modelo_b(self) -> None:
        """@SCN-027: migração 19->20 cols sugestoes_melhoria, catálogo IES 27 UFs + sync MEC, SMTP TLS LGPD e Modelo B."""
        from unittest import mock

        # (a) Migração ALTER TABLE de sugestoes_melhoria (19 -> 20 colunas com unidade_aluno) sem perda
        db_path = Path(self._tmp.name) / "estudos_civil.db"
        conn_leg = sqlite3.connect(str(db_path))
        conn_leg.executescript(
            """
            CREATE TABLE sugestoes_melhoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_sessao TEXT NOT NULL DEFAULT '',
                nome_aluno TEXT NOT NULL DEFAULT '',
                email_aluno TEXT NOT NULL DEFAULT '',
                instituicao_aluno TEXT NOT NULL DEFAULT '',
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
            INSERT INTO sugestoes_melhoria (
                usuario_sessao, nome_aluno, email_aluno, instituicao_aluno, objetivo_aluno,
                periodo_ativo, categoria, area_app, disciplina_nome, relato, impacto,
                aceita_retorno, contexto_aba, tema_visual, dispositivo_viewport,
                faixa_uso_estudos, versao_app, criado_em
            )
            VALUES (
                'local', 'Lucas', 'lucas@exemplo.edu.br', 'USP', 'calculo_projetos',
                'P5', 'elogio', 'Estúdio', 'ResMat II', 'Registro prévio de 19 colunas intacto.',
                'semanal', 0, 'tab-antipdf', 'dark-ag', 'desktop', '1-5', '3.0.0-prisma', '2026-12-20 12:00'
            );
            """
        )
        conn_leg.commit()
        conn_leg.close()

        inicializar_banco()

        conn_pos = obter_conexao()
        try:
            cols_sug = [r["name"] for r in conn_pos.execute("PRAGMA table_info(sugestoes_melhoria);").fetchall()]
            self.assertEqual(len(cols_sug), 20)
            self.assertIn("unidade_aluno", cols_sug)
            row_prev = conn_pos.execute("SELECT * FROM sugestoes_melhoria WHERE id = 1;").fetchone()
            self.assertEqual(row_prev["nome_aluno"], "Lucas")
            self.assertEqual(row_prev["unidade_aluno"], "")
        finally:
            conn_pos.close()

        # (b) Catálogo IES Brasil cobre todas as 27 UFs + geração atômica e fallback de ies_brasil_cache.json
        ufs_cobertas = {item["uf"] for item in CATALOGO_IES_ENG_CIVIL_BRASIL}
        self.assertEqual(ufs_cobertas, set(UFS_BRASIL))
        categorias_cobertas = {item["categoria"] for item in CATALOGO_IES_ENG_CIVIL_BRASIL}
        self.assertIn("Pública Federal", categorias_cobertas)
        self.assertIn("Privada", categorias_cobertas)

        cache_path = Path(self._tmp.name) / "ies_brasil_cache.json"
        script_mec = BASE_DIR / "scripts" / "atualizar_ies_mec.py"
        if script_mec.is_file():
            import importlib.util

            spec = importlib.util.spec_from_file_location("atualizar_ies_mec", str(script_mec))
            mod_mec = importlib.util.module_from_spec(spec)
            assert spec and spec.loader
            spec.loader.exec_module(mod_mec)

            csv_sample = Path(self._tmp.name) / "censo_mec_amostra.csv"
            csv_sample.write_text(
                "NO_CURSO;SG_IES;NO_IES;SG_UF_IES;TP_CATEGORIA_ADMINISTRATIVA;NO_MUNICIPIO_CURSO\n"
                "Engenharia Civil;FAENG-TESTE;Faculdade Experimental de Engenharia;SP;4;Ribeirão Preto\n"
                "Engenharia Civil;FAENG-TESTE;Faculdade Experimental de Engenharia;SP;4;São Carlos\n"
                "Direito;FAD-IGNORAR;Faculdade de Direito Isolada;RJ;4;Niterói\n",
                encoding="utf-8",
            )
            res_sync = mod_mec.atualizar_cache_ies(
                from_file=str(csv_sample),
                dados_dir=Path(self._tmp.name),
            )
            self.assertTrue(res_sync["ok"])
            self.assertEqual(res_sync["total_ies"], 1)
            self.assertTrue(cache_path.is_file())
        else:
            cache_path.write_text(
                json.dumps(
                    {
                        "ies": [
                            {
                                "sigla": "FAENG-TESTE",
                                "nome": "Faculdade Experimental de Engenharia",
                                "uf": "SP",
                                "categoria": "Privada",
                                "unidades": ["Ribeirão Preto", "São Carlos"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

        st_est_ies, est_ies = self._req("GET", "/api/estado")
        self.assertEqual(st_est_ies, 200)
        self.assertFalse(est_ies["notificacao_coord_ativa"])
        faeng = next((i for i in est_ies["catalogo_ies"] if i["sigla"] == "FAENG-TESTE"), None)
        self.assertIsNotNone(faeng)
        self.assertEqual(faeng["unidades"], ["Ribeirão Preto", "São Carlos"])
        self.assertFalse(any(i["sigla"] == "FAD-IGNORAR" for i in est_ies["catalogo_ies"]))

        # Cache corrompido faz fallback silencioso para o catálogo base das 27 UFs
        cache_path.write_text("{json_corrompido_invalido", encoding="utf-8")
        cat_fallback = carregar_catalogo_ies_ativo()
        self.assertGreaterEqual(len(cat_fallback), len(CATALOGO_IES_ENG_CIVIL_BRASIL))
        cache_path.unlink(missing_ok=True)

        # (c) Notificação SMTP TLS assíncrona com mock (inerte sem env/LGPD, ativa com env + LGPD, resiliente a falha)
        enviadas = []
        evento_envio = threading.Event()

        class _FakeSMTP:
            def __init__(self, host: str, port: int, timeout: int = 8) -> None:
                self.host = host
                self.port = port
                self.timeout = timeout
                self.tls_ok = False

            def __enter__(self) -> "_FakeSMTP":
                return self

            def __exit__(self, *args: Any) -> None:
                return None

            def ehlo(self) -> None:
                return None

            def starttls(self, context: Any = None) -> None:
                self.tls_ok = True

            def login(self, user: str, pwd: str) -> None:
                return None

            def send_message(self, msg: Any) -> None:
                enviadas.append((self.host, self.port, self.tls_ok, msg))
                evento_envio.set()

        with mock.patch("rotinas.banco_dados.smtplib.SMTP", _FakeSMTP):
            # 1. Sem variáveis SMTP -> zero disparos
            st_c0, _ = self._req(
                "POST",
                "/api/configuracoes",
                {
                    "nome_aluno": "Helena Rocha",
                    "email_aluno": "helena@exemplo.edu.br",
                    "instituicao_aluno": "USP — Universidade de São Paulo (SP)",
                    "unidade_aluno": "São Carlos (EESC)",
                    "aceite_lgpd_perfil": True,
                },
            )
            self.assertEqual(st_c0, 200)
            self.assertEqual(len(enviadas), 0)

            # 2. Com SMTP configurado, porém aceite_lgpd_perfil = False -> zero disparos de perfil
            os.environ["PRANCHETA_NOTIFY_EMAIL"] = "coordenacao.teste@exemplo.org"
            os.environ["PRANCHETA_SMTP_HOST"] = "smtp.exemplo.org"
            os.environ["PRANCHETA_SMTP_PORT"] = "587"

            _, est_smtp = self._req("GET", "/api/estado")
            self.assertTrue(est_smtp["notificacao_coord_ativa"])
            self.assertNotIn("coordenacao.teste@exemplo.org", json.dumps(est_smtp, ensure_ascii=False))

            st_c_sem_lgpd, _ = self._req(
                "POST",
                "/api/configuracoes",
                {"unidade_aluno": "São Paulo (Escola Politécnica)", "aceite_lgpd_perfil": False},
            )
            self.assertEqual(st_c_sem_lgpd, 200)
            self.assertEqual(len(enviadas), 0)

            # 3. Com SMTP configurado + aceite_lgpd_perfil = True -> dispara em background via STARTTLS
            evento_envio.clear()
            st_c_ok, r_c_ok = self._req(
                "POST",
                "/api/configuracoes",
                {
                    "instituicao_aluno": "USP — Universidade de São Paulo (SP)",
                    "unidade_aluno": "São Carlos (EESC)",
                    "aceite_lgpd_perfil": True,
                },
            )
            self.assertEqual(st_c_ok, 200)
            self.assertEqual(r_c_ok["perfil_aluno"]["unidade_aluno"], "São Carlos (EESC)")
            self.assertEqual(r_c_ok["perfil_aluno"]["aceite_lgpd_perfil"], "1")
            self.assertTrue(evento_envio.wait(timeout=3.0))
            self.assertEqual(len(enviadas), 1)
            self.assertTrue(enviadas[0][2])  # starttls executado
            corpo_perfil = enviadas[0][3].get_content()
            self.assertIn("São Carlos (EESC)", corpo_perfil)

            # 4. Sugestão com aceita_retorno = False NÃO dispara SMTP (P0-1 LGPD Art. 7º, I); com aceita_retorno = True dispara
            evento_envio.clear()
            st_s_anon, r_s_anon = self._req(
                "POST",
                "/api/sugestoes",
                {
                    "categoria": "ideia_funcionalidade",
                    "impacto": "semanal",
                    "unidade_aluno": "São Carlos (EESC)",
                    "relato": "Adicionar atalho para comparar flecha imediata e diferida em vigas.",
                    "aceita_retorno": False,
                },
            )
            self.assertEqual(st_s_anon, 201)
            self.assertEqual(r_s_anon["sugestao"]["unidade_aluno"], "São Carlos (EESC)")
            self.assertIn("São Carlos (EESC)", r_s_anon["texto_formatado"])
            self.assertFalse(evento_envio.wait(timeout=0.25))
            self.assertEqual(len(enviadas), 1)

            evento_envio.clear()
            st_s_optin, r_s_optin = self._req(
                "POST",
                "/api/sugestoes",
                {
                    "categoria": "ideia_funcionalidade",
                    "impacto": "semanal",
                    "email_aluno": "helena@exemplo.edu.br",
                    "unidade_aluno": "São Carlos (EESC)",
                    "relato": "Incluir exemplo comparativo de flecha diferida na NBR 6118 com retorno autorizado.",
                    "aceita_retorno": True,
                },
            )
            self.assertEqual(st_s_optin, 201)
            self.assertEqual(r_s_optin["sugestao"]["aceita_retorno"], 1)
            self.assertTrue(evento_envio.wait(timeout=3.0))
            self.assertEqual(len(enviadas), 2)
            corpo_sug_optin = enviadas[1][3].get_content()
            self.assertIn("helena@exemplo.edu.br", corpo_sug_optin)

        # 5. Exceção SMTP jamais quebra 200 / 201 do estudante
        with mock.patch("rotinas.banco_dados.smtplib.SMTP", side_effect=OSError("Falha de rede SMTP simulada")):
            st_resil_cfg, _ = self._req(
                "POST",
                "/api/configuracoes",
                {"nome_aluno": "Helena Rocha", "aceite_lgpd_perfil": True},
            )
            self.assertEqual(st_resil_cfg, 200)
            st_resil_sug, _ = self._req(
                "POST",
                "/api/sugestoes",
                {"categoria": "elogio", "relato": "Mesmo sem rede SMTP o salvamento local funciona 100%."},
            )
            self.assertEqual(st_resil_sug, 201)

        # Backup/Restore v3.0 preserva unidade_aluno e aceite_lgpd_perfil + fallback para backup sem unidade_aluno
        _, pac_bkp = self._req("GET", "/api/backup-json")
        self.assertEqual(pac_bkp["configuracoes_publicas"]["unidade_aluno"], "São Carlos (EESC)")
        self.assertEqual(pac_bkp["configuracoes_publicas"]["aceite_lgpd_perfil"], "1")
        pac_bkp["sugestoes_melhoria"][0].pop("unidade_aluno", None)
        st_rb, _ = self._req("POST", "/api/backup-restaurar", {"pacote": pac_bkp, "modo": "substituir"})
        self.assertEqual(st_rb, 200)

        # (d) Licença Modelo B (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0), zero AGPL residual e Statement nas 3 superfícies
        statement_oficial = (
            "Uso 100% gratuito por estudantes, professores e pesquisa acadêmica sem fins lucrativos. "
            "É expressamente proibido qualquer uso comercial, oferta SaaS, adaptação corporativa ou "
            "exploração do código e da Metodologia PRISMA por EdTechs, plataformas comerciais de ensino "
            "e empresas sem licença comercial prévia e por escrito do titular."
        )
        lic_texto = (BASE_DIR / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("PolyForm-Noncommercial-1.0.0", lic_texto)
        self.assertIn("CC-BY-NC-ND-4.0", lic_texto)
        self.assertIn(statement_oficial, lic_texto)

        termo_antigo = ("ag" + "pl-3.0").lower()
        pastas_ignorar = {".git", ".venv", "venv", "dados", "dist", "__pycache__"}
        for arq in BASE_DIR.rglob("*"):
            if not arq.is_file():
                continue
            if any(p in pastas_ignorar for p in arq.relative_to(BASE_DIR).parts):
                continue
            if arq.suffix.lower() not in {".py", ".md", ".cff", ".html", ".js", ".css", ""}:
                continue
            txt_arq = arq.read_text(encoding="utf-8", errors="ignore").lower()
            self.assertNotIn(
                termo_antigo,
                txt_arq,
                f"Referência residual antiga encontrada em {arq.relative_to(BASE_DIR)}",
            )

        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        self.assertGreaterEqual(html.count(statement_oficial), 3)
        for id_obrig in (
            'id="auth-license-statement"',
            'id="guia-license-banner"',
            'id="modal-perfil-license-statement"',
            'id="datalist-ies-brasil"',
            'id="datalist-unidades-ies"',
            'id="perfil-unidade-aluno"',
            'id="perfil-aceite-lgpd"',
        ):
            self.assertIn(id_obrig, html)

    def test_08_modulo_p0_vestibular_sisu_e_exemplo_clean_room(self) -> None:
        """@SCN-028 (IMP-016): Catálogo P0 (40 fichas), Calibrador SiSU em configuracoes, Backup v3.0 e /api/exemplo-texto/p0_vestibular."""
        from rotinas.banco_dados import (
            exportar_backup_v3,
            obter_calibrador_sisu,
            obter_email_aluno,
            restaurar_backup_v3,
            salvar_email_aluno,
        )
        from rotinas.catalogos import (
            CATALOGO_ENGENHARIA_3_ANO,
            FICHAS_P0_VESTIBULAR,
            PESOS_SISU_PRESETS,
            calcular_simulacao_sisu,
            obter_catalogo_por_periodo,
        )

        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)
        self.assertEqual(len(FICHAS_P0_VESTIBULAR), 12)
        self.assertEqual(len(obter_catalogo_por_periodo("vestibular")), 12)

        sim = calcular_simulacao_sisu(
            {"matematica": 800, "natureza": 750, "redacao": 900, "linguagens": 650, "humanas": 700},
            PESOS_SISU_PRESETS["padrao_eng_civil"],
            nota_corte_ref=740.0,
        )
        self.assertEqual(sim["media_ponderada"], 780.0)
        self.assertEqual(sim["delta_corte"], 40.0)
        self.assertTrue(sim["acima_corte"])
        self.assertIn("Matemática & Geometria para Engenharia", sim["disciplinas_p0_prioritarias"])

        with self.assertRaises(ValueError):
            calcular_simulacao_sisu({"matematica": 1200}, PESOS_SISU_PRESETS["padrao_eng_civil"])
        with self.assertRaises(ValueError):
            calcular_simulacao_sisu({"matematica": 700}, {"matematica": 0.1})

        # Preserva email_aluno ao salvar calibrador_sisu via POST /api/configuracoes
        inicializar_banco()
        salvar_email_aluno("vestibulando@exemplo.edu.br")
        st_cfg, res_cfg = self._req(
            "POST",
            "/api/configuracoes",
            {
                "calibrador_sisu": {
                    "preset": "foco_exatas_pesado",
                    "notas": {"matematica": 820, "natureza": 760, "redacao": 880, "linguagens": 640, "humanas": 660},
                    "pesos": PESOS_SISU_PRESETS["foco_exatas_pesado"],
                    "nota_corte_ref": 750.0,
                }
            },
        )
        self.assertEqual(st_cfg, 200)
        self.assertEqual(obter_email_aluno(), "vestibulando@exemplo.edu.br")
        self.assertEqual(res_cfg["calibrador_sisu"]["preset"], "foco_exatas_pesado")

        st_est, est = self._req("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        self.assertIn("calibrador_sisu", est)
        self.assertEqual(est["calibrador_sisu"]["nota_corte_ref"], 750.0)

        # Backup v3.0 preserva sisu_calibrador_json
        bkp = exportar_backup_v3()
        self.assertIn("sisu_calibrador_json", bkp["configuracoes_publicas"])
        restaurar_backup_v3(bkp, modo="mesclar")
        self.assertEqual(obter_calibrador_sisu()["nota_corte_ref"], 750.0)

        # Exemplo P0 Clean-Room
        st_ex, ex = self._req("GET", "/api/exemplo-texto/p0_vestibular")
        self.assertEqual(st_ex, 200)
        self.assertIn("A)", ex["texto"])
        self.assertIn("E)", ex["texto"])

        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        for id_ui in (
            'id="painel-calibrador-sisu"',
            'id="sisu-preset-pesos"',
            'id="sisu-nota-corte"',
            'id="sisu-resultado-box"',
            'id="btn-salvar-sisu"',
            'id="btn-exemplo-p0-vestibular"',
        ):
            self.assertIn(id_ui, html)

    def test_09_ciclo_basico_p1_p4_onde_vira_obra_e_grafo_prerequisitos_gargalo(self) -> None:
        """@SCN-030 (IMP-017): 54 fichas (17 P1..P4 com onde_vira_obra), grafo de pré-requisitos anti-ciclo e revisão de base em gargalos."""
        from rotinas.catalogos import (
            FICHAS_CICLO_BASICO,
            FICHAS_P0_VESTIBULAR,
            obter_cadeia_prerequisitos,
            sugerir_revisao_base_gargalo,
        )

        inicializar_banco()

        # 1. Contagens canônicas e propagação de onde_vira_obra em extrair_formulas_e_obra / processar_material_antipdf
        self.assertEqual(len(FICHAS_CICLO_BASICO), 17)
        self.assertEqual(len(FICHAS_P0_VESTIBULAR), 12)
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)
        self.assertTrue(all(f.get("onde_vira_obra") and f.get("pratica_obra") for f in FICHAS_CICLO_BASICO))

        est_p3 = processar_material_antipdf(
            texto=(
                "Na verificação estatística de lotes de concreto estrutural segundo a NBR 12655, "
                "o quantil 5% determina o f_ck a partir da média e do desvio padrão dos corpos de prova."
            ),
            titulo="Controle Tecnológico C30",
            disciplina_nome="Probabilidade e Estatística Aplicada",
            periodo_codigo="P3",
        )
        self.assertTrue(
            any(c.get("onde_vira_obra") for c in est_p3["formulas_obra"]),
            "extrair_formulas_e_obra deve propagar onde_vira_obra para fichas do Ciclo Básico",
        )

        # 2. Grafo de pré-requisitos: DAG diamante sem falso ciclo vs. ciclo real contido por visited
        cad_hiper = obter_cadeia_prerequisitos("Análise Estrutural II (Hiperestática)", profundidade_max=3)
        self.assertFalse(cad_hiper["ciclo_detectado"])
        self.assertIn("Análise Estrutural I (Isostática)", cad_hiper["diretos"])
        self.assertIn("Resistência dos Materiais II", cad_hiper["diretos"])
        self.assertIn("Resistência dos Materiais I", cad_hiper["indiretos"])
        self.assertEqual(len(cad_hiper["todos"]), len(set(cad_hiper["todos"])))

        # Ciclo artificial 2-nós (Cálculo I -> Cálculo II -> Cálculo I) e auto-laço
        cad_ciclo = obter_cadeia_prerequisitos(
            "Cálculo Diferencial e Integral I",
            prerequisitos_diretos=["Cálculo Diferencial e Integral II"],
            profundidade_max=3,
        )
        self.assertTrue(cad_ciclo["ciclo_detectado"])
        self.assertIn("Cálculo Diferencial e Integral II", cad_ciclo["diretos"])
        self.assertNotIn("Cálculo Diferencial e Integral I", cad_ciclo["todos"])

        cad_self = obter_cadeia_prerequisitos(
            "Disciplina Teste",
            prerequisitos_diretos=["Disciplina Teste"],
            profundidade_max=3,
        )
        self.assertTrue(cad_self["ciclo_detectado"])
        self.assertEqual(cad_self["todos"], [])

        # 3. sugerir_revisao_base_gargalo direto
        discs_db = listar_disciplinas()
        resmat2 = next(d for d in discs_db if "Resistência dos Materiais II" in d["nome"])
        sug = sugerir_revisao_base_gargalo(resmat2, fase_gargalo="elaboracao", disciplinas_cadastradas=discs_db)
        self.assertTrue(sug["tem_sugestao"])
        self.assertEqual(sug["disciplina_origem"], resmat2["nome"])
        self.assertIn("Resistência dos Materiais I", sug["prerequisitos_diretos"])
        self.assertIn("Mecânica Geral (Estática)", sug["prerequisitos_indiretos"])
        self.assertGreaterEqual(len(sug["fichas_base_recomendadas"]), 1)
        self.assertLessEqual(len(sug["fichas_base_recomendadas"]), 3)
        self.assertTrue(all(f.get("onde_vira_obra") for f in sug["fichas_base_recomendadas"]))
        self.assertIn("Resistência dos Materiais I", sug["mensagem_socratica"])

        # 4. Integração HTTP: POST /api/antipdf/processar + POST /api/prisma/interagir-fase (avaliacao_aluno=50) + GET /api/estado
        st_proc, r_proc = self._req(
            "POST",
            "/api/antipdf/processar",
            {
                "disciplina_id": resmat2["id"],
                "titulo": "Flexão e Flambagem em Vigas-Coluna",
                "texto": (
                    "Em Resistência dos Materiais II, a tensão normal de flexão sigma = M * y / I e a carga crítica "
                    "de flambagem de Euler exigem momento de inércia em m^4 e compatibilidade de unidades kN e MPa."
                ),
            },
        )
        self.assertEqual(st_proc, 201)
        rid = r_proc["resumo"]["id"]

        st_int, r_int = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "output_estacao",
                "estacao_idx": 0,
                "texto_aluno": (
                    "Converti as grandezas para kN e m, apliquei a equação sigma = M * y / I porque a inércia governa "
                    "a rigidez à flexão, mas travei na passagem da deformação axial de base em MPa."
                ),
                "checks_pre_saida": [True, True, True],
                "nivel_pista_usado": 1,
                "avaliacao_aluno": 50,
                "fase_gargalo": "elaboracao",
                "resposta_remediacao": "Vou revisar a Lei de Hooke e o cálculo de inércia antes de refazer.",
                "tempo_reflexao_seg": 14.0,
            },
        )
        self.assertEqual(st_int, 200)
        self.assertTrue(r_int["aprovado_fet"])
        self.assertIn("sugestao_revisao_base", r_int)
        self.assertTrue(r_int["sugestao_revisao_base"]["tem_sugestao"])
        self.assertIn("Resistência dos Materiais I", r_int["sugestao_revisao_base"]["prerequisitos_diretos"])

        st_est, est = self._req("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        sug_lista = est["perfil_prisma"].get("sugestoes_revisao_base")
        self.assertIsInstance(sug_lista, list)
        self.assertGreaterEqual(len(sug_lista), 1)
        self.assertLessEqual(len(sug_lista), 4)
        self.assertTrue(any(s["disciplina_id"] == resmat2["id"] for s in sug_lista))

        # 5. Superfícies UI Apple HIG v3.0 e alvo >= 44px sem violar CSP ou emojis
        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        css = (BASE_DIR / "interface" / "style.css").read_text(encoding="utf-8")
        js = (BASE_DIR / "interface" / "script.js").read_text(encoding="utf-8")
        self.assertIn('id="box-revisao-base-prereq"', html)
        self.assertIn('id="prisma-revisao-base-box"', html)
        self.assertIn(".formula-onde-vira-obra", css)
        self.assertIn("min-height: 44px;", css.split(".btn-ir-prereq-materia {", 1)[1].split("}", 1)[0])
        self.assertIn("Onde vira obra", js)
        self.assertIn("data-ir-prereq-materia", js)
        self.assertEqual(js.count("else if (notaNum !== 50)"), 1)
        # Garante que toda referência a notaNum resida estritamente em avaliarCompetenciaQuestao / submeterAvaliacaoEstacaoPrisma
        idx_ini_nota = js.index("async function avaliarCompetenciaQuestao")
        idx_fim_nota = js.index("function registrarFaseAtoMentalUI")
        for match_nota in re.finditer(r"\bnotaNum\b", js):
            self.assertGreaterEqual(match_nota.start(), idx_ini_nota)
            self.assertLess(match_nota.start(), idx_fim_nota)

    def test_10_profundidade_p5_p10_e_filtros_ciclo_glossario_ferias(self) -> None:
        """@SCN-031 (IMP-018): 66 fichas (P6..P10 com onde_vira_obra), Glossário 48 verbetes e Férias 58 itens por ciclo + 0 rótulos 3º Ano."""
        from datetime import date
        from rotinas.banco_dados import (
            listar_trilha_ferias,
            listar_trilha_ferias_todos_ciclos,
        )
        from rotinas.catalogos import (
            CATALOGO_ENGENHARIA_3_ANO,
            CATALOGO_ENGENHARIA_CIVIL,
            FICHAS_CICLO_AVANCADO,
            FICHAS_CICLO_BASICO,
            FICHAS_CICLO_PROFISSIONALIZANTE,
            FICHAS_P0_VESTIBULAR,
        )
        from rotinas.glossario_dados import (
            CICLOS_JORNADA_FILTRO,
            GLOSSARIO_GERAL,
            mapear_periodo_para_ciclo_jornada,
            obter_pacote_guia_glossario,
        )

        inicializar_banco()

        # 1. Partição canônica 12 + 17 + 22 + 15 = 66 fichas e onde_vira_obra em P1..P10
        self.assertIs(CATALOGO_ENGENHARIA_CIVIL, CATALOGO_ENGENHARIA_3_ANO)
        self.assertEqual(len(FICHAS_P0_VESTIBULAR), 12)
        self.assertEqual(len(FICHAS_CICLO_BASICO), 17)
        self.assertEqual(len(FICHAS_CICLO_PROFISSIONALIZANTE), 22)
        self.assertEqual(len(FICHAS_CICLO_AVANCADO), 15)
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)
        for ficha_grad in FICHAS_CICLO_BASICO + FICHAS_CICLO_PROFISSIONALIZANTE + FICHAS_CICLO_AVANCADO:
            self.assertTrue(str(ficha_grad.get("onde_vira_obra") or "").strip())
            self.assertTrue(str(ficha_grad.get("pratica_obra") or "").strip())

        # Roteamento real P7 (NBR 5410) e P8/P9 (Madeira NBR 7190 e Pontes NBR 7188) propagando onde_vira_obra
        est_elet = processar_material_antipdf(
            texto="Dimensionamento de circuito monofásico pela NBR 5410 com corrente de projeto, queda de tensão e disjuntor.",
            titulo="Quadro de Distribuição QDC",
            disciplina_nome="Instalações Elétricas Prediais",
            periodo_codigo="P7",
        )
        self.assertTrue(any("5410" in c["conceito"] and c.get("onde_vira_obra") for c in est_elet["formulas_obra"]))

        est_ponte = processar_material_antipdf(
            texto="Análise de ponte rodoviária sob trem-tipo TB-450, coeficiente de impacto vertical CIV e linha de influência pela NBR 7188.",
            titulo="Longarina Ponte Rodoviária",
            disciplina_nome="Pontes e Obras de Arte Especiais",
            periodo_codigo="P9",
        )
        self.assertTrue(any("7188" in c["conceito"] and c.get("onde_vira_obra") for c in est_ponte["formulas_obra"]))

        # 2. Glossário Geral: 48 verbetes, 100% com ciclos válidos e CICLOS_JORNADA_FILTRO
        ciclos_validos = {"ingresso", "basico", "profissionalizante", "avancado"}
        self.assertEqual(len(GLOSSARIO_GERAL), 48)
        self.assertEqual([c["id"] for c in CICLOS_JORNADA_FILTRO], ["todos", "ingresso", "basico", "profissionalizante", "avancado"])
        for verb in GLOSSARIO_GERAL:
            self.assertIsInstance(verb.get("ciclos"), list)
            self.assertGreaterEqual(len(verb["ciclos"]), 1)
            self.assertTrue(set(verb["ciclos"]).issubset(ciclos_validos))
        for cid in ciclos_validos:
            self.assertGreaterEqual(sum(1 for v in GLOSSARIO_GERAL if cid in v["ciclos"]), 4)
        self.assertEqual(mapear_periodo_para_ciclo_jornada("P0"), "ingresso")
        self.assertEqual(mapear_periodo_para_ciclo_jornada("P3"), "basico")
        self.assertEqual(mapear_periodo_para_ciclo_jornada("P6"), "profissionalizante")
        self.assertEqual(mapear_periodo_para_ciclo_jornada("P10"), "avancado")

        pac_glo = obter_pacote_guia_glossario()
        self.assertEqual(pac_glo["total_verbetes"], 48)
        self.assertEqual(pac_glo["ciclos_glossario"], CICLOS_JORNADA_FILTRO)

        # 3. Modo Férias por Ciclo: preserva 10 itens semanais + 58 totais (40 semanais + 18 semana_ciclo = 0)
        d_ref = date(2026, 12, 7)
        sem_padrao = listar_trilha_ferias(d_ref)
        self.assertEqual(len(sem_padrao), 10)
        self.assertEqual(len(listar_trilha_ferias(d_ref, ciclo_jornada="semana")), 10)

        todos_ferias = listar_trilha_ferias_todos_ciclos()
        self.assertEqual(len(todos_ferias), 58)
        extras_zero = [f for f in todos_ferias if int(f["semana_ciclo"]) == 0]
        self.assertEqual(len(extras_zero), 18)
        self.assertEqual(len(listar_trilha_ferias(ciclo_jornada="ingresso")), 6)
        self.assertGreaterEqual(len(listar_trilha_ferias(ciclo_jornada="basico")), 6)
        self.assertGreaterEqual(len(listar_trilha_ferias(ciclo_jornada="profissionalizante")), 30)
        self.assertGreaterEqual(len(listar_trilha_ferias(ciclo_jornada="avancado")), 6)
        self.assertTrue(all(f.get("lente_prisma") and f.get("ciclo_jornada") in ciclos_validos for f in todos_ferias))

        # Alternar 'Já vi' e micro-mediação PRISMA funcionam também nos itens semana_ciclo = 0 (ex.: ingresso P0)
        item_p0 = listar_trilha_ferias(ciclo_jornada="ingresso")[0]
        st_alt, r_alt = self._req("POST", "/api/ferias/alternar", {"id": item_p0["id"]})
        self.assertEqual(st_alt, 200)
        self.assertEqual(r_alt["item"]["concluido"], 1)

        st_est, est = self._req("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        self.assertEqual(len(est["ferias"]), 10)
        self.assertEqual(len(est["ferias_todos_ciclos"]), 58)
        self.assertEqual(est["guia_glossario"]["total_verbetes"], 48)
        self.assertIn("ciclos_glossario", est["guia_glossario"])

        st_rot, r_rot = self._req("POST", "/api/ferias/rotacionar", {})
        self.assertEqual(st_rot, 200)
        self.assertEqual(len(r_rot["ferias"]), 10)
        self.assertEqual(len(r_rot["ferias_todos_ciclos"]), 58)

        # 4. UI Apple HIG >= 44px e ZERO ocorrências de "3º Ano" / "3º ano" / "3o Ano" nos 10 arquivos auditados
        html = (BASE_DIR / "interface" / "index.html").read_text(encoding="utf-8")
        css = (BASE_DIR / "interface" / "style.css").read_text(encoding="utf-8")
        js = (BASE_DIR / "interface" / "script.js").read_text(encoding="utf-8")
        self.assertIn('id="glossario-ciclos-bar"', html)
        self.assertIn('id="ferias-ciclos-bar"', html)
        self.assertIn('id="guia-etapa-badge"', html)
        self.assertIn("data-gloss-ciclo", js)
        self.assertIn("data-ferias-ciclo", js)
        self.assertIn("obterRotuloEtapaAtivaUI", js)
        bloco_chip_css = css.split(".glossario-chip {", 1)[1].split("}", 1)[0]
        self.assertIn("min-height: 44px;", bloco_chip_css)

        padrao_legado = re.compile(r"3(?:º|o)\s*ano", flags=re.IGNORECASE)
        arquivos_sem_rotulo_fixo = (
            BASE_DIR / "app.py",
            BASE_DIR / "interface" / "index.html",
            BASE_DIR / "interface" / "script.js",
            BASE_DIR / "interface" / "manifest.json",
            BASE_DIR / "rotinas" / "agente_estudo.py",
            BASE_DIR / "rotinas" / "banco_dados.py",
            BASE_DIR / "rotinas" / "calendario_ics.py",
            BASE_DIR / "rotinas" / "exportador_pdf.py",
            BASE_DIR / "rotinas" / "glossario_dados.py",
            BASE_DIR / "rotinas" / "motor_prisma.py",
        )
        for arq in arquivos_sem_rotulo_fixo:
            conteudo = arq.read_text(encoding="utf-8")
            achado = padrao_legado.search(conteudo)
            self.assertIsNone(
                achado,
                f"Rótulo legado fixo encontrado em {arq.relative_to(BASE_DIR)}: {achado.group(0) if achado else ''}",
            )

    def test_11_virada_semestre_guiada_e_raiox_grafo_prerequisitos(self) -> None:
        """IMP-019 (RN-043): Virada Guiada de Semestre (confirmar: true, preservando estudos/horas) e Raio-X de Pré-Requisitos."""
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.banco_dados import salvar_resumo_antipdf

        inicializar_banco()

        # 1. Sem confirmar=True retorna 400; período inválido retorna 400
        st_sem_conf, _ = self._req(
            "POST",
            "/api/disciplinas/virada-semestre",
            {"confirmar": False, "proximo_periodo": "P6"},
        )
        self.assertEqual(st_sem_conf, 400)

        st_per_inv, _ = self._req(
            "POST",
            "/api/disciplinas/virada-semestre",
            {"confirmar": True, "proximo_periodo": "P99"},
        )
        self.assertEqual(st_per_inv, 400)

        # Registra horas e estudo antes da virada P5 -> P6 para provar preservação 100%
        _, est_ini = self._req("GET", "/api/estado")
        d_p5 = est_ini["disciplinas"][0]
        st_hr, _ = self._req("POST", "/api/disciplinas/horas", {"disciplina_id": d_p5["id"], "minutos": 120})
        self.assertEqual(st_hr, 200)
        est_proc = processar_material_antipdf(
            texto="Linha elástica e deflexão máxima em vigas isostáticas sob carregamento uniforme.",
            disciplina_nome=d_p5["nome"],
            titulo="Deflexão em Vigas Antes da Virada",
        )
        salvo_antes = salvar_resumo_antipdf(
            disciplina_id=int(d_p5["id"]),
            titulo="Deflexão em Vigas Antes da Virada",
            origem_arquivo="viga_virada.txt",
            texto_original="Linha elástica.",
            resultado_estudo=est_proc,
        )

        # 2. Executa Virada Guiada para P6 com concluir_cursando_atual=True
        st_vir, r_vir = self._req(
            "POST",
            "/api/disciplinas/virada-semestre",
            {
                "confirmar": True,
                "proximo_periodo": "P6",
                "concluir_cursando_atual": True,
            },
        )
        self.assertEqual(st_vir, 200)
        self.assertTrue(r_vir["ok"])
        self.assertEqual(r_vir["periodo_novo"], "P6")
        self.assertGreaterEqual(r_vir["total_concluidas"], 1)

        _, est_pos = self._req("GET", "/api/estado")
        self.assertEqual(est_pos["periodo_ativo"], "P6")
        d_p5_pos = next(d for d in est_pos["disciplinas"] if int(d["id"]) == int(d_p5["id"]))
        self.assertEqual(d_p5_pos["status_grade"], "concluida")
        self.assertEqual(float(d_p5_pos["horas_estudadas"]), 2.0)
        self.assertTrue(any(int(r["id"]) == int(salvo_antes["id"]) for r in est_pos["resumos"]))
        self.assertTrue(
            any(d["periodo_codigo"] == "P6" and d["status_grade"] == "cursando" for d in est_pos["disciplinas"])
        )

        # 3. Raio-X do Grafo de Pré-Requisitos (GET /api/disciplinas/grafo-prerequisitos)
        # Cria matéria avançada cursando com pré-requisito não concluído para acionar alerta
        self._req(
            "POST",
            "/api/disciplinas",
            {
                "nome": "Pontes Especiais Teste Raio-X",
                "semestre": "9º Semestre",
                "periodo_codigo": "P9",
                "status_grade": "cursando",
                "eixo": "Estruturas",
                "pct_teoria": 25,
                "prerequisitos": ["Pré-Requisito Pendente Teste"],
            },
        )
        st_rx, rx = self._req("GET", "/api/disciplinas/grafo-prerequisitos")
        self.assertEqual(st_rx, 200)
        self.assertTrue(rx["ok"])
        self.assertGreaterEqual(rx["resumo"]["total_nos"], 52)
        self.assertGreaterEqual(rx["resumo"]["total_arestas"], 20)
        self.assertTrue(
            any(a["disciplina"] == "Pontes Especiais Teste Raio-X" for a in rx["alertas"])
        )


if __name__ == "__main__":
    unittest.main()
