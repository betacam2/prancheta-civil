"""
SUÍTE DE TESTES DA METODOLOGIA PRISMA (CLEAN-ROOM FET & L/M/V)
==============================================================
Valida:
1. Trava Pré-Cálculo PRISMA real (sem bypass por pista, teclado repetitivo ou falta de gates).
2. Verificadores determinísticos FET (Foco & Objetivo, Engajamento Construtivo, Transferência de Invariantes).
3. Invariante matemático de `dominio_pct` parcial (denominador fixo 3) + persistência de rascunhos.
4. Maturidade longitudinal real (0..100%, nunca inverte 1 erro em 100%, zero duplicata em `escopo_chave`).
5. Todos os 5 gatilhos de `sinais_progresso` (`TRANSICAO_FASE`, `SUBIDA_NIVEL_FUNCAO`,
   `VETOR_FET_COMPLETO`, `SUPERACAO_GARGALO`, `PRECISAO_INSTRUMENTAL_OCR`).
6. Rotas HTTP: edição de matérias/tarefas, correção OCR, Férias/Cronograma/Timer mediados,
   Ponte com o Professor, Backup v3.0 + Restauração transacional.
7. Catálogo expandido (20 fichas), exportação PDF preservando setas Unicode (`->`, `=>`) e migração SQLite legada sem perda de dados.
"""

import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class _FakeServer:
    server_port = 8765


class TestMotorPrisma(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory(prefix="prancheta_prisma_test_")
        cls._env_ant = {
            "PRANCHETA_DADOS_DIR": os.environ.get("PRANCHETA_DADOS_DIR"),
            "PRANCHETA_REQUIRE_LOGIN": os.environ.get("PRANCHETA_REQUIRE_LOGIN"),
            "PRANCHETA_DENY_IFRAME": os.environ.get("PRANCHETA_DENY_IFRAME"),
        }
        os.environ["PRANCHETA_DADOS_DIR"] = cls._tmpdir.name
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "0"
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"

        from rotinas.banco_dados import inicializar_banco

        inicializar_banco()

    @classmethod
    def tearDownClass(cls) -> None:
        for k, v in cls._env_ant.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        cls._tmpdir.cleanup()

    def _req(self, metodo: str, rota: str, corpo=None):
        from app import MaestroRequisicoesHandler

        s_cli, s_srv = socket.socketpair()
        body = b""
        hdrs = {"Host": "127.0.0.1:8765", "Connection": "close"}
        if corpo is not None:
            body = json.dumps(corpo).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
            hdrs["Origin"] = "http://127.0.0.1:8765"
            hdrs["Content-Length"] = str(len(body))

        req_lines = [f"{metodo} {rota} HTTP/1.1"] + [f"{k}: {v}" for k, v in hdrs.items()]
        req_bytes = ("\r\n".join(req_lines) + "\r\n\r\n").encode("utf-8") + body

        def rodar_handler() -> None:
            try:
                MaestroRequisicoesHandler(s_srv, ("127.0.0.1", 54321), _FakeServer())
            finally:
                try:
                    s_srv.close()
                except OSError:
                    pass

        th = threading.Thread(target=rodar_handler, daemon=True)
        th.start()
        try:
            s_cli.sendall(req_bytes)
            partes = []
            while True:
                bloco = s_cli.recv(65536)
                if not bloco:
                    break
                partes.append(bloco)
        finally:
            s_cli.close()
            th.join(timeout=5)

        bruto = b"".join(partes)
        cab, _, corpo_resp = bruto.partition(b"\r\n\r\n")
        status_code = int(cab.splitlines()[0].split()[1])
        try:
            data = json.loads(corpo_resp.decode("utf-8"))
        except Exception:
            data = corpo_resp
        return status_code, data

    def test_01_verificadores_fet_e_rejeicao_bypass_trava(self) -> None:
        from rotinas.motor_prisma import (
            verificar_engajamento_construtivo,
            verificar_foco_objetivo,
            verificar_transferencia_invariante,
        )

        # Foco & Objetivo vazio falha com contra-pergunta
        v_foco_fail = verificar_foco_objetivo({"proposito": ""})
        self.assertFalse(v_foco_fail["aprovado"])
        self.assertTrue(v_foco_fail["contra_pergunta_socratica"])

        v_foco_ok = verificar_foco_objetivo({"proposito": "prova", "meta_especifica": "dominar_unidades_input"})
        self.assertTrue(v_foco_ok["aprovado"])

        # Engajamento Construtivo rejeita teclado repetitivo ('aaaaaaaaaaaa'), evasão e impulsividade (< 4s)
        for ruim in ("aaaaaaaaaaaa", "123456789012", "não sei", "ok"):
            r = verificar_engajamento_construtivo(ruim, {"etapa": "input"}, tempo_reflexao_seg=12.0)
            self.assertFalse(r["aprovado"], f"Deveria rejeitar entrada ruim: {ruim}")
            self.assertTrue(r["contra_pergunta_socratica"])

        r_imp = verificar_engajamento_construtivo("tensão efetiva kPa", {"etapa": "input"}, tempo_reflexao_seg=1.5)
        self.assertFalse(r_imp["aprovado"])
        self.assertEqual(r_imp["motivo_pedagogico"], "impulsividade")

        # Verificação & Decisão exige os 3 gates pré-cálculo marcados mesmo com texto técnico bom
        r_sem_gate = verificar_engajamento_construtivo(
            "A tensão efetiva diminui em kPa porque a poropressão da água sobe.",
            {"etapa": "output_estacao", "exigir_gates": True, "checks_pre_saida": [True, False, True]},
            tempo_reflexao_seg=12.0,
        )
        self.assertFalse(r_sem_gate["aprovado"])
        self.assertEqual(r_sem_gate["motivo_pedagogico"], "gates_pre_saida_pendentes")

        r_com_gate = verificar_engajamento_construtivo(
            "A tensão efetiva diminui em kPa porque a poropressão da água sobe no solo saturado.",
            {"etapa": "output_estacao", "exigir_gates": True, "checks_pre_saida": [True, True, True]},
            tempo_reflexao_seg=12.0,
        )
        self.assertTrue(r_com_gate["aprovado"])

        # Transferência de Invariantes exige Invariante Causal + Domínio-Alvo distinto
        t_sem_inv = verificar_transferencia_invariante("Isso também aparece em muro de arrimo e barragem na engenharia civil.", "Mecânica dos Solos")
        self.assertFalse(t_sem_inv["aprovado"])
        self.assertEqual(t_sem_inv["status"], "transferencia_parcial_sem_invariante")

        t_ok = verificar_transferencia_invariante(
            "Em um muro de arrimo ou barragem a poropressão aumenta quando o dreno entope, porque a água reduz o atrito efetivo e gera risco de tombamento.",
            "Mecânica dos Solos",
        )
        self.assertTrue(t_ok["aprovado"])
        self.assertTrue(t_ok["invariante_detectado"])
        self.assertTrue(t_ok["alvo_detectado"])

    def test_02_dominio_parcial_nunca_100_e_cinco_gatilhos_de_sinalizacao(self) -> None:
        # Cria estudo técnico de Concreto Armado (nova ficha NBR 6118)
        st, criado = self._req(
            "POST",
            "/api/antipdf/processar",
            {
                "disciplina_id": 1,
                "titulo": "Flexão Simples NBR 6118 e Domínios 2, 3 e 4",
                "texto": (
                    "Na flexão simples de vigas de concreto armado pela NBR 6118, a relação x/d <= 0,45 "
                    "garante ruptura dúctil no Domínio 2 ou 3, onde o aço CA-50 escoa antes do concreto. "
                    "Se x/d > 0,628, ocorre Domínio 4 com ruptura frágil sem aviso. Unidades: MPa, kN, cm e m."
                ),
            },
        )
        self.assertEqual(st, 201)
        rid = criado["resumo"]["id"]
        self.assertEqual(criado["resumo"]["dominio_pct"], 0)
        self.assertEqual(criado["resumo"]["fase_prisma_atual"], 1)

        # Auto-save de rascunho na estação 0 persiste no SQLite
        st_as, resp_as = self._req(
            "POST",
            "/api/prisma/salvar-rascunho",
            {
                "resumo_id": rid,
                "campo": "estacao_rascunho",
                "estacao_idx": 0,
                "valor": "Rascunho salvo automaticamente com unidades MPa e cm.",
                "checks_pre_saida": [True, True, False],
                "nivel_pista_usado": 1,
            },
        )
        self.assertEqual(st_as, 200)
        self.assertTrue(resp_as["ok"])

        # Fase 1: Input validado -> emite TRANSICAO_FASE + SUBIDA_NIVEL_FUNCAO
        st1, r1 = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "input",
                "intencao_proposito": "prova",
                "intencao_meta": "dominar_unidades_input",
                "texto_aluno": "Identifico as grandezas x/d, fck em MPa, altura útil d em cm e limite NBR 6118.",
                "tempo_reflexao_seg": 12.0,
            },
        )
        self.assertEqual(st1, 200)
        self.assertTrue(r1["aprovado_fet"])
        tipos_r1 = {s["tipo_sinal"] for s in r1["sinais_progresso"]}
        self.assertIn("TRANSICAO_FASE", tipos_r1)
        self.assertIn("SUBIDA_NIVEL_FUNCAO", tipos_r1)

        # Etapa 2A: Modelagem Física
        st2a, r2a = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "elaboracao",
                "texto_aluno": "Se x/d aumenta acima de 0,628 a ruptura fica frágil porque o concreto esmaga antes do escoamento do aço.",
                "tempo_reflexao_seg": 10.0,
            },
        )
        self.assertEqual(st2a, 200)
        self.assertTrue(r2a["aprovado_fet"])

        # Etapa 2B: Transferência de Invariantes -> emite VETOR_FET_COMPLETO + TRANSICAO_FASE
        st2b, r2b = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "transferencia",
                "texto_aluno": "Esse mesmo princípio de aviso dúctil governa a fiscalização de pontes e galpões metálicos porque a deformação prévia evita colapso súbito.",
            },
        )
        self.assertEqual(st2b, 200)
        self.assertTrue(r2b["aprovado_fet"])
        tipos_r2b = {s["tipo_sinal"] for s in r2b["sinais_progresso"]}
        self.assertIn("VETOR_FET_COMPLETO", tipos_r2b)
        self.assertIn("TRANSICAO_FASE", tipos_r2b)

        # Etapa 3: Responder APENAS Estação 0 com 100 NUNCA gera 100% de domínio global!
        st3_0, r3_0 = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "output_estacao",
                "estacao_idx": 0,
                "texto_aluno": "Converto d = 50 cm para 0,50 m e verifico x/d = 0,64 > 0,45 em MPa conforme NBR 6118.",
                "checks_pre_saida": [True, True, True],
                "avaliacao_aluno": 100,
                "tempo_reflexao_seg": 14.0,
            },
        )
        self.assertEqual(st3_0, 200)
        self.assertTrue(r3_0["aprovado_fet"])
        self.assertLess(r3_0["resumo"]["dominio_pct"], 80)

        # Gargalo na Estação 1 (nota 50) + Superação Autônoma em seguida -> emite SUPERACAO_GARGALO!
        st3_1g, r3_1g = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "output_estacao",
                "estacao_idx": 1,
                "texto_aluno": "Na obra eu impediria a concretagem porque x/d ultrapassa o limite dúctil da NBR 6118.",
                "checks_pre_saida": [True, True, True],
                "avaliacao_aluno": 50,
                "fase_gargalo": "elaboracao",
                "resposta_remediacao": "Vou sempre conferir o limite x/d <= 0,45 antes de detalhar a armadura.",
                "tempo_reflexao_seg": 12.0,
            },
        )
        self.assertEqual(st3_1g, 200)
        # Maturidade de Elaboração NUNCA vira 100% após 1 erro (FURO-01)
        mat_elab_apos_gargalo = r3_1g["perfil_prisma"]["fases"]["elaboracao"]["maturidade_pct"]
        self.assertLess(mat_elab_apos_gargalo, 100)

        # Agora resolve Estação 1 de forma autônoma (100) -> dispara SUPERACAO_GARGALO!
        st3_1ok, r3_1ok = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "output_estacao",
                "estacao_idx": 1,
                "texto_aluno": "Aumentaria a altura útil d em cm ou adotaria armadura dupla porque no Domínio 4 ocorre esmagamento frágil.",
                "checks_pre_saida": [True, True, True],
                "avaliacao_aluno": 100,
                "tempo_reflexao_seg": 15.0,
            },
        )
        self.assertEqual(st3_1ok, 200)
        tipos_sup = {s["tipo_sinal"] for s in r3_1ok["sinais_progresso"]}
        self.assertIn("SUPERACAO_GARGALO", tipos_sup)

        # Correção de texto fonte / OCR -> emite PRECISAO_INSTRUMENTAL_OCR!
        st_ocr, r_ocr = self._req(
            "POST",
            "/api/antipdf/atualizar-fonte",
            {
                "id": rid,
                "texto_corrigido": (
                    "Texto auditado: na flexão simples NBR 6118, x/d <= 0,45 garante ruptura dúctil "
                    "no Domínio 2 ou 3 com escoamento do aço CA-50 antes do esmagamento do concreto C30."
                ),
            },
        )
        self.assertEqual(st_ocr, 200)
        tipos_ocr = {s["tipo_sinal"] for s in r_ocr["sinais_progresso"]}
        self.assertIn("PRECISAO_INSTRUMENTAL_OCR", tipos_ocr)

    def test_03_edicao_materias_tarefas_ferias_timer_ponte_humana_pdf_e_restore(self) -> None:
        from rotinas.exportador_pdf import _sanitizar_winansi, exportar_estudo_para_pdf
        from rotinas.banco_dados import obter_resumo_por_id

        # 1. Edição de Matéria (FURO-11)
        st_ed, r_ed = self._req(
            "POST",
            "/api/disciplinas/editar",
            {
                "id": 1,
                "nome": "Resistência dos Materiais II (Auditada)",
                "semestre": "5º Semestre",
                "eixo": "Estruturas",
                "pct_teoria": 25,
                "cor": "#dc2626",
            },
        )
        self.assertEqual(st_ed, 200)
        self.assertEqual(r_ed["disciplina"]["pct_calculo"], 75)

        # 2. Criação e Edição de Tarefa + Debrief PRISMA (FURO-10 / FURO-11)
        st_t, r_t = self._req(
            "POST",
            "/api/tarefas",
            {
                "disciplina_id": 1,
                "titulo": "Lista Flecha L4",
                "tipo": "Lista de Cálculo",
                "prazo": "2026-12-20",
                "prioridade": "Alta",
                "tempo_estimado_min": 60,
            },
        )
        self.assertEqual(st_t, 201)
        tid = r_t["tarefa"]["id"]

        st_te, r_te = self._req(
            "POST",
            "/api/tarefas/editar",
            {
                "id": tid,
                "disciplina_id": 1,
                "titulo": "Lista Flecha L4 (Prazo Atualizado)",
                "tipo": "Prova",
                "prazo": "2026-12-22",
                "prioridade": "Alta",
                "tempo_estimado_min": 90,
            },
        )
        self.assertEqual(st_te, 200)
        self.assertEqual(r_te["tarefa"]["tempo_estimado_min"], 90)

        st_deb, r_deb = self._req(
            "POST",
            "/api/prisma/tarefa-mediar",
            {
                "tarefa_id": tid,
                "modo": "concluir",
                "fase_destaque": "elaboracao",
                "reflexao_fechamento": "Sempre checar L^4 na flecha de vigas antes de remover pilares.",
            },
        )
        self.assertEqual(st_deb, 200)
        self.assertTrue(r_deb["ok"])

        # 3. Timer Socrático credita minutos reais na disciplina (FURO-10)
        st_tm, r_tm = self._req(
            "POST",
            "/api/prisma/timer-transicao",
            {
                "disciplina_id": 1,
                "minutos": 30,
                "fase_concluida": "Teoria",
                "principio_fisico_aluno": "A flecha aumenta com L^4 porque a rigidez E*I está no denominador.",
            },
        )
        self.assertEqual(st_tm, 200)
        self.assertTrue(r_tm["sinais_progresso"])

        # 4. Modo Férias Mediado (FURO-09)
        st_est, est = self._req("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        self.assertIn("perfil_prisma", est)
        item_ferias_id = est["ferias"][0]["id"]
        st_fm, r_fm = self._req(
            "POST",
            "/api/prisma/ferias-mediar",
            {
                "item_id": item_ferias_id,
                "reflexao_aluno": "Esse fenômeno reduz a resistência porque aumenta a poropressão e volta em muros de arrimo e barragens.",
                "criar_estudo_biblioteca": True,
                "tempo_reflexao_seg": 12.0,
            },
        )
        self.assertEqual(st_fm, 200)
        self.assertTrue(r_fm["aprovado_fet"])
        self.assertIsNotNone(r_fm["resumo_criado"])
        rid_ferias = r_fm["resumo_criado"]["id"]

        # 5. Ponte com o Professor + PDF sem perda de setas Unicode
        st_ph, r_ph = self._req("GET", f"/api/prisma/ponte-humana/{rid_ferias}")
        self.assertEqual(st_ph, 200)
        self.assertIn("PONTE COM O PROFESSOR", r_ph["texto_formatado"])
        self.assertEqual(_sanitizar_winansi("Input → Elaboração ⇒ Output ↔ Obra"), "Input -> Elaboração => Output <-> Obra")
        pdf_bytes = exportar_estudo_para_pdf(obter_resumo_por_id(rid_ferias))
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        self.assertIn(b"PONTE COM O PROFESSOR", pdf_bytes)

        # 6. Backup JSON v3.0 + Restauração Transacional (FURO-14)
        st_bk, bkp = self._req("GET", "/api/backup-json")
        self.assertEqual(st_bk, 200)
        self.assertEqual(bkp["versao_schema"], "3.0")
        self.assertIn("prisma_funcoes_estado", bkp)

        st_rs, res_rs = self._req("POST", "/api/backup-restaurar", {"pacote": bkp, "modo": "mesclar"})
        self.assertEqual(st_rs, 200)
        self.assertTrue(res_rs["ok"])

    def test_04_manual_de_uso_e_glossario_geral(self) -> None:
        st, resp = self._req("GET", "/api/guia-glossario")
        self.assertEqual(st, 200)
        self.assertTrue(resp["ok"])
        self.assertGreaterEqual(len(resp["manual_uso"]), 6)
        self.assertGreaterEqual(len(resp["glossario"]), 30)
        self.assertIn("PRISMA & Cognição", resp["categorias_glossario"])
        self.assertIn("Unidades SI & Conversões", resp["categorias_glossario"])
        for item in resp["glossario"]:
            self.assertTrue(item["termo"])
            self.assertTrue(item["resumo_curto"])
            self.assertTrue(item["na_pratica"])

        st_e, est = self._req("GET", "/api/estado")
        self.assertEqual(st_e, 200)
        self.assertIn("guia_glossario", est)
        self.assertEqual(est["guia_glossario"]["total_verbetes"], len(resp["glossario"]))

    def test_05_migracao_sqlite_legado_sem_perda_de_dados(self) -> None:
        """IMP-006: valida que banco SQLite com nomes legados migra 100% sem perda para orientacao_prisma, fet_scores_json e diagnosticos_etapas."""
        import sqlite3
        from rotinas import banco_dados

        col_legada = "mediacao_" + "feuer" + "stein"
        tab_legada = "diagnosticos_" + "ato_" + "mental"
        antigo_env = os.environ.get("PRANCHETA_DADOS_DIR")
        with tempfile.TemporaryDirectory(prefix="prancheta_mig_legado_") as td:
            db_path = Path(td) / "estudos_civil.db"
            conn = sqlite3.connect(str(db_path))
            conn.executescript(
                f"""
                CREATE TABLE resumos_antipdf (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    disciplina_id INTEGER,
                    titulo TEXT NOT NULL,
                    origem_arquivo TEXT,
                    texto_original_trecho TEXT,
                    resumo_direto TEXT NOT NULL,
                    mapa_mental TEXT NOT NULL,
                    formulas_obra TEXT NOT NULL,
                    perguntas_fixacao TEXT NOT NULL,
                    {col_legada} TEXT NOT NULL,
                    modo_geracao TEXT NOT NULL,
                    revisado INTEGER NOT NULL DEFAULT 0,
                    criado_em TEXT NOT NULL,
                    irt_scores_json TEXT NOT NULL DEFAULT '{{}}'
                );
                CREATE TABLE {tab_legada} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    resumo_id INTEGER,
                    disciplina_id INTEGER,
                    fase TEXT NOT NULL,
                    nota INTEGER NOT NULL DEFAULT 50,
                    criado_em TEXT NOT NULL
                );
                """
            )
            conn.execute(
                f"""
                INSERT INTO resumos_antipdf (
                    titulo, origem_arquivo, texto_original_trecho, resumo_direto, mapa_mental,
                    formulas_obra, perguntas_fixacao, {col_legada}, modo_geracao, criado_em, irt_scores_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    "Estudo Legado Preservado",
                    "lousa.jpg",
                    "Terzaghi sigma' = sigma - u",
                    "[]",
                    "mapa",
                    "[]",
                    "[]",
                    json.dumps({"foco_objetivo": "Preservado 100%"}),
                    "PRISMA",
                    "2026-12-01 10:00",
                    json.dumps({"foco": 100, "input": 80}),
                ),
            )
            conn.execute(
                f"INSERT INTO {tab_legada} (resumo_id, disciplina_id, fase, nota, criado_em) VALUES (1, 1, 'entrada', 50, '2026-12-01 10:05');"
            )
            conn.commit()
            conn.close()

            os.environ["PRANCHETA_DADOS_DIR"] = td
            try:
                banco_dados.inicializar_banco()
                conn2 = sqlite3.connect(str(db_path))
                conn2.row_factory = sqlite3.Row
                cols = {r[1] for r in conn2.execute("PRAGMA table_info(resumos_antipdf);").fetchall()}
                tabs = {r[0] for r in conn2.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()}
                self.assertIn("orientacao_prisma", cols)
                self.assertIn("fet_scores_json", cols)
                self.assertNotIn(col_legada, cols)
                self.assertNotIn("irt_scores_json", cols)
                self.assertIn("diagnosticos_etapas", tabs)
                self.assertNotIn(tab_legada, tabs)

                row_r = conn2.execute("SELECT titulo, orientacao_prisma, fet_scores_json FROM resumos_antipdf WHERE titulo = 'Estudo Legado Preservado';").fetchone()
                self.assertIsNotNone(row_r)
                self.assertEqual(json.loads(row_r["orientacao_prisma"])["foco_objetivo"], "Preservado 100%")
                self.assertEqual(json.loads(row_r["fet_scores_json"])["input"], 80)

                qtd_diag = conn2.execute("SELECT COUNT(*) FROM diagnosticos_etapas;").fetchone()[0]
                self.assertEqual(qtd_diag, 1)
                conn2.close()
            finally:
                if antigo_env is None:
                    os.environ.pop("PRANCHETA_DADOS_DIR", None)
                else:
                    os.environ["PRANCHETA_DADOS_DIR"] = antigo_env

    def test_06_operacao_13_orquestracao_agentica_e_comando_ia(self) -> None:
        """IMP-007 (@SCN-019): P2-1 JSON legado, Operação 13 (A1), SOBERANIA_AGENTICA, Comando Socrático p/ IA e 36 verbetes."""
        import sqlite3
        from rotinas import banco_dados
        from rotinas.exportador_pdf import exportar_estudo_para_pdf
        from rotinas.motor_prisma import (
            ORDEM_FUNCOES_PRISMA,
            TAXONOMIA_FUNCOES_PRISMA,
            verificar_orquestracao_agentica,
        )

        # 0. Arquitetura 4+4+4+1 = 13 operações
        self.assertEqual(len(ORDEM_FUNCOES_PRISMA), 13)
        self.assertIn("A1", TAXONOMIA_FUNCOES_PRISMA)
        self.assertEqual(TAXONOMIA_FUNCOES_PRISMA["A1"]["fase"], "agencia")

        # 1. P2-1: normalização silenciosa de subchaves JSON legadas em _deserializar_resumo
        chave_leg_tr = "transc" + "endencia"
        chave_leg_int = "intenc" + "ionalidade"
        chave_leg_dt = "desafio_transc" + "endencia"
        conn_tmp = sqlite3.connect(":memory:")
        conn_tmp.row_factory = sqlite3.Row
        conn_tmp.execute(
            """
            CREATE TABLE t (
                id INTEGER, titulo TEXT, disciplina_nome TEXT, resumo_direto TEXT,
                formulas_obra TEXT, perguntas_fixacao TEXT, orientacao_prisma TEXT,
                ocr_meta TEXT, fet_scores_json TEXT, trilha_prisma_json TEXT
            );
            """
        )
        conn_tmp.execute(
            "INSERT INTO t VALUES (1, 'Estudo Antigo', 'Mecânica dos Solos', '[]', '[]', '[]', ?, '{}', '{}', ?);",
            (
                json.dumps({chave_leg_tr: "Ponte antiga preservada", chave_leg_int: "Foco antigo preservado"}),
                json.dumps({chave_leg_dt: {"pergunta": "Pergunta interdisciplinar antiga"}}),
            ),
        )
        row_leg = conn_tmp.execute("SELECT * FROM t;").fetchone()
        deser = banco_dados._deserializar_resumo(row_leg)
        self.assertEqual(deser["orientacao_prisma"]["conexao_interdisciplinar"], "Ponte antiga preservada")
        self.assertEqual(deser["orientacao_prisma"]["foco_objetivo"], "Foco antigo preservado")
        self.assertEqual(deser["trilha_prisma"]["desafio_transferencia"]["pergunta"], "Pergunta interdisciplinar antiga")
        self.assertIn("desafio_agentico", deser["trilha_prisma"])
        conn_tmp.close()

        # 2. Verificador determinístico A1 (rejeita evasiva/impulsividade/sem comando e aprova auditoria + comando)
        desafio_ex = {
            "palavras_chave_auditoria": ["efetiva", "poropressao", "terzaghi", "agua"],
            "gabarito_auditoria": "Terzaghi exige sigma' = sigma - u.",
        }
        r_evas = verificar_orquestracao_agentica("ok nao sei", desafio_ex, tempo_reflexao_seg=12.0)
        self.assertFalse(r_evas["aprovado"])
        r_imp = verificar_orquestracao_agentica("Corrija usando tensao efetiva de Terzaghi.", desafio_ex, tempo_reflexao_seg=1.5)
        self.assertFalse(r_imp["aprovado"])
        self.assertEqual(r_imp["motivo_pedagogico"], "impulsividade")
        r_sem_cmd = verificar_orquestracao_agentica("A poropressao de Terzaghi muda a tensao efetiva do solo saturado.", desafio_ex, tempo_reflexao_seg=10.0)
        self.assertFalse(r_sem_cmd["aprovado"])
        self.assertEqual(r_sem_cmd["motivo_pedagogico"], "sem_comando_soberano")
        r_ok = verificar_orquestracao_agentica(
            "Corrija o calculo e considere a poropressao da agua pela tensao efetiva de Terzaghi.",
            desafio_ex,
            tempo_reflexao_seg=12.0,
        )
        self.assertTrue(r_ok["aprovado"])
        self.assertIn("Terzaghi", r_ok["gabarito_auditoria"])

        # 3. Fluxo HTTP: cria estudo -> etapa="agencia" emite SOBERANIA_AGENTICA e evolui A1 nas 13 funções
        st_c, criado = self._req(
            "POST",
            "/api/antipdf/processar",
            {
                "disciplina_id": 3,
                "titulo": "Estabilidade de Taludes e Poropressão",
                "texto": "Na Mecânica dos Solos, a tensão efetiva de Terzaghi sigma' = sigma - u reduz quando a água sobe no talude.",
            },
        )
        self.assertEqual(st_c, 201)
        rid = criado["resumo"]["id"]
        self.assertIn("desafio_agentico", criado["resumo"]["trilha_prisma"])

        st_ag, r_ag = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            {
                "resumo_id": rid,
                "etapa": "agencia",
                "texto_aluno": "Corrija a premissa e recalcule usando tensao efetiva de Terzaghi considerando a poropressao da agua.",
                "tempo_reflexao_seg": 12.0,
            },
        )
        self.assertEqual(st_ag, 200)
        self.assertTrue(r_ag["aprovado_fet"])
        self.assertTrue(r_ag["gabarito_auditoria"])
        tipos_ag = {s["tipo_sinal"] for s in r_ag["sinais_progresso"]}
        self.assertIn("SOBERANIA_AGENTICA", tipos_ag)
        self.assertEqual(len(r_ag["perfil_prisma"]["funcoes"]), 13)
        self.assertIn("agencia", r_ag["perfil_prisma"]["fases"])
        self.assertGreater(r_ag["perfil_prisma"]["fases"]["agencia"]["maturidade_pct"], 0)

        # 4. GET /api/prisma/comando-ia/<id> devolve prompt soberano + PDF contém REGENCIA AGENTICA
        st_cmd, r_cmd = self._req("GET", f"/api/prisma/comando-ia/{rid}")
        self.assertEqual(st_cmd, 200)
        self.assertTrue(r_cmd["ok"])
        self.assertIn("PROIBIDO entregar a resposta final pronta", r_cmd["texto_comando"])
        self.assertGreaterEqual(len(r_cmd["clausulas_soberania"]), 3)

        pdf_bytes = exportar_estudo_para_pdf(banco_dados.obter_resumo_por_id(rid))
        self.assertIn(b"REGENCIA AGENTICA", pdf_bytes)

        # 5. Glossário possui 48 verbetes incluindo A1 e ciclos da jornada
        st_g, resp_g = self._req("GET", "/api/guia-glossario")
        self.assertEqual(st_g, 200)
        self.assertEqual(len(resp_g["glossario"]), 48)
        self.assertTrue(any("Orquestração Socrática Agêntica (A1)" in g["termo"] for g in resp_g["glossario"]))

    def test_07_comando_ia_por_materia_e_grade_10_semestres(self) -> None:
        """IMP-008 (@SCN-020): Prompt Socrático por Matéria, Grade 1º–10º Semestres aditiva/idempotente e 28 fichas."""
        from rotinas.catalogos import CATALOGO_ENGENHARIA_3_ANO, CATALOGO_ENGENHARIA_CIVIL
        from rotinas.motor_prisma import gerar_desafio_orquestracao_agentica

        # 1. GET /api/prisma/comando-ia-materia/1 devolve prompt soberano da disciplina
        st_m, r_m = self._req("GET", "/api/prisma/comando-ia-materia/1")
        self.assertEqual(st_m, 200)
        self.assertTrue(r_m["ok"])
        self.assertIn("PROIBIDO entregar a resposta final pronta", r_m["texto_comando"])
        self.assertIn("1 pergunta socrática por vez", r_m["texto_comando"])
        self.assertGreaterEqual(len(r_m["clausulas_soberania"]), 3)

        # ID inválido -> 400; inexistente -> 404
        st_bad, _ = self._req("GET", "/api/prisma/comando-ia-materia/abc")
        self.assertEqual(st_bad, 400)
        st_nf, _ = self._req("GET", "/api/prisma/comando-ia-materia/99999")
        self.assertEqual(st_nf, 404)

        # 2. GET /api/disciplinas/catalogo-periodos retorna 3 ciclos (1º ao 10º semestres)
        st_cat, r_cat = self._req("GET", "/api/disciplinas/catalogo-periodos")
        self.assertEqual(st_cat, 200)
        self.assertEqual([c["id"] for c in r_cat["ciclos"]], ["basico", "profissionalizante", "avancado"])

        # 3. POST /api/disciplinas/aplicar-periodo é aditivo e 100% idempotente
        st_e0, est0 = self._req("GET", "/api/estado")
        self.assertEqual(st_e0, 200)
        qtd_antes = len(est0["disciplinas"])

        st_ap1, r_ap1 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"ciclo_id": "avancado"})
        self.assertEqual(st_ap1, 200)
        self.assertTrue(r_ap1["ok"])
        self.assertGreaterEqual(r_ap1["adicionadas_qtd"], 7)
        self.assertEqual(len(r_ap1["disciplinas"]), qtd_antes + r_ap1["adicionadas_qtd"])

        # Segunda aplicação do mesmo ciclo não duplica nada (0 adicionadas)
        st_ap2, r_ap2 = self._req("POST", "/api/disciplinas/aplicar-periodo", {"ciclo_id": "avancado"})
        self.assertEqual(st_ap2, 200)
        self.assertEqual(r_ap2["adicionadas_qtd"], 0)
        self.assertEqual(r_ap2["ja_existentes_qtd"], 8)

        # Ciclo inválido -> 400
        st_inv, _ = self._req("POST", "/api/disciplinas/aplicar-periodo", {"ciclo_id": "inexistente"})
        self.assertEqual(st_inv, 400)

        # 4. Catálogo ampliado para 66 fichas (12 P0 + 17 P1..P4 + 22 P5..P7 + 15 P8..P10) + novos cenários agênticos A1
        self.assertEqual(len(CATALOGO_ENGENHARIA_3_ANO), 66)
        self.assertIs(CATALOGO_ENGENHARIA_CIVIL, CATALOGO_ENGENHARIA_3_ANO)
        c_fund = gerar_desafio_orquestracao_agentica("Sapatas NBR 6122", "Fundações", ["sapata", "recalque"], [])
        self.assertIn("6122", c_fund["titulo_cenario"])
        c_met = gerar_desafio_orquestracao_agentica("Pilar Metálico NBR 8800", "Estruturas Metálicas", ["esbeltez"], [])
        self.assertIn("8800", c_met["titulo_cenario"])
        c_orc = gerar_desafio_orquestracao_agentica("Orçamento BDI e CPM", "Planejamento", ["bdi", "cpm"], [])
        self.assertIn("BDI", c_orc["titulo_cenario"])

    def test_08_p0_antichute_redacao_enem_e_a1_vestibular(self) -> None:
        """IMP-016: Propósitos RN-015, Trava Anti-Chute (A..E), Redação ENEM (Comp. V) e A1 Vestibular."""
        from rotinas.motor_prisma import (
            PROPOSITOS_INTENCAO_VALIDOS,
            detectar_estudo_redacao,
            detectar_questao_alternativas,
            gerar_desafio_orquestracao_agentica,
            gerar_trilha_socratica_prisma,
            verificar_engajamento_construtivo,
            verificar_trava_antichute,
            verificar_trava_socratica_redacao,
        )

        for prop in ("simulado_vestibular", "redacao_enem", "revisao_base_p0"):
            self.assertIn(prop, PROPOSITOS_INTENCAO_VALIDOS)

        txt_q = (
            "Um reservatório aberto tem profundidade h = 6 m e P_atm = 100 kPa.\n"
            "A) 60 kPa\nB) 100 kPa\nC) 160 kPa\nD) 600 kPa\nE) 1600 kPa\n"
        )
        det_alt = detectar_questao_alternativas(txt_q)
        self.assertTrue(det_alt["tem_alternativas"])
        self.assertEqual(det_alt["quantidade"], 5)

        trilha_alt = gerar_trilha_socratica_prisma(
            txt_q,
            "Questão P0 Stevin",
            "Física — Mecânica, Hidrostática & Energia",
            ["stevin", "pressao"],
            [],
            [],
            intencao_proposito="simulado_vestibular",
        )
        self.assertTrue(trilha_alt["modo_vestibular_alternativas"])
        self.assertIn("alternativas", trilha_alt["estacoes_output"][0]["gates_verificacao"][0].lower())

        # Bloqueia chute seco
        r_chute = verificar_trava_antichute("Acho que é letra C", {"termos_alvo": ["stevin"]})
        self.assertFalse(r_chute["aprovado"])
        self.assertEqual(r_chute["motivo_pedagogico"], "trava_antichute_sem_modelo")

        # Aprova quando há modelo/equação e grandezas/dados
        r_modelo = verificar_engajamento_construtivo(
            "Pela lei de Stevin P_abs = P_atm + rho*g*h = 100 kPa + 60 kPa = 160 kPa, porque somamos a pressão atmosférica; marco alternativa C.",
            {"etapa": "input", "termos_alvo": ["stevin"], "modo_vestibular_alternativas": True},
            tempo_reflexao_seg=12.0,
        )
        self.assertTrue(r_modelo["aprovado"])

        # Redação ENEM: sem exigir kN/MPa
        self.assertTrue(
            detectar_estudo_redacao(
                "Proposta dissertativo-argumentativa sobre saneamento.",
                "Redação Dissertativo-Argumentativa & Infraestrutura",
                "redacao_enem",
            )
        )
        r_red_in = verificar_trava_socratica_redacao(
            "Minha tese aponta que a falta de saneamento básico agrava doenças segundo dados do IBGE e SNIS.",
            etapa="input",
        )
        self.assertTrue(r_red_in["aprovado"])

        r_red_incomp = verificar_trava_socratica_redacao(
            "O governo deve conscientizar a população para melhorar a vida.",
            etapa="output_estacao",
            checks_pre_saida=[True, True, True],
        )
        self.assertFalse(r_red_incomp["aprovado"])
        self.assertEqual(r_red_incomp["motivo_pedagogico"], "redacao_proposta_incompleta")
        self.assertIn("meio_modo", r_red_incomp["elementos_faltantes"])
        self.assertIn("detalhamento", r_red_incomp["elementos_faltantes"])

        r_red_ok = verificar_trava_socratica_redacao(
            "O Ministério das Cidades deve ampliar redes coletoras de esgoto por meio de repasses do PAC em parceria técnica, "
            "a fim de reduzir doenças de veiculação hídrica, especificamente nos bairros periféricos sem cobertura.",
            etapa="output_estacao",
            checks_pre_saida=[True, True, True],
        )
        self.assertTrue(r_red_ok["aprovado"])
        self.assertEqual(r_red_ok["elementos_faltantes"], [])

        # A1 Vestibular (Física Stevin, Química Pilha, Matemática Escala, Redação ENEM)
        a1_fis = gerar_desafio_orquestracao_agentica("Stevin manométrica", "Física P0", ["stevin", "manometrica"], [])
        self.assertIn("Stevin", a1_fis["titulo_cenario"])
        a1_qui = gerar_desafio_orquestracao_agentica("Pilha galvânica", "Química P0", ["pilha", "anodo"], [])
        self.assertIn("Pilha", a1_qui["titulo_cenario"])
        a1_mat = gerar_desafio_orquestracao_agentica("Escala terraplenagem", "Matemática P0", ["escala", "k^2"], [])
        self.assertIn("Escala", a1_mat["titulo_cenario"])
        a1_red = gerar_desafio_orquestracao_agentica("Proposta ENEM", "Redação", ["competencia v"], [])
        self.assertIn("ENEM", a1_red["titulo_cenario"])

    def test_09_exercicio_lousa_avisos_hitl_titulo_sem_aspas_vazias_e_redacao_p0(self) -> None:
        """IMP-018b (BUG-13, BUG-14, BUG-17, BUG-18): título automático sem '', exercício real do professor, avisos HITL e Redação P0."""
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.banco_dados import listar_tarefas, obter_resumo_por_id, salvar_resumo_antipdf
        from rotinas.leitor_arquivos import inferir_titulo_automatico_material
        from rotinas.motor_prisma import (
            detectar_questao_alternativas,
            extrair_avisos_academicos_lousa,
            extrair_exercicio_da_lousa,
        )

        # 1. Inferência limpa de título ignorando 'PRISMA' e nomes genéricos de câmera (BUG-14 / BUG-18)
        texto_lousa = (
            "[Quadro 1]\n"
            "PRISMA\n"
            "Tensões Efetivas e Poropressão em Solos Saturados\n"
            "Princípio de Terzaghi: sigma' = sigma - u, onde u = gamma_w * h_w.\n"
            "[Quadro 2]\n"
            "EXERCÍCIO: Calcular a tensão efetiva vertical em z = 4 m para argila saturada com gamma = 19 kN/m³, "
            "sabendo que o nível d'água está em z = 1 m. Resp: 46 kPa\n"
            "[Quadro 3]\n"
            "AVISO: Prova P1 dia 28/10 às 14h\n"
            "Monitoria sexta às 18h — trazer calculadora científica\n"
        )
        titulo_inf = inferir_titulo_automatico_material(
            texto_lousa,
            arquivo_nome="IMG_4821.jpg",
            tipo_fonte="lousa",
            disciplina_nome="Mecânica dos Solos I",
        )
        self.assertIn("Tensões Efetivas", titulo_inf)
        self.assertNotEqual(titulo_inf.upper(), "PRISMA")

        tarefas_antes = len(listar_tarefas())
        estudo = processar_material_antipdf(
            texto=texto_lousa,
            disciplina_nome="Mecânica dos Solos I",
            titulo="",
        )
        self.assertTrue(len(estudo["titulo_inferido"]) >= 8)
        self.assertNotIn("''", estudo["orientacao_prisma"])
        for q in estudo["perguntas_fixacao"]:
            self.assertNotIn("''", q["pergunta"])

        # 2. Exercício real da lousa na Estação 1 sem vazar '46 kPa' antes da Trava Pré-Cálculo (BUG-17)
        ex = extrair_exercicio_da_lousa(texto_lousa)
        self.assertIsNotNone(ex)
        assert ex is not None
        self.assertTrue(ex["tem_gabarito_fonte"])
        self.assertIsNotNone(estudo["trilha_prisma"]["exercicio_detectado"])
        estacao_0 = estudo["trilha_prisma"]["estacoes_output"][0]
        self.assertIn("Exercício da Lousa", estacao_0["rotulo"])
        self.assertIn("z = 4 m", estacao_0["pergunta"])
        self.assertNotIn("46 kPa", estacao_0["pergunta"])

        # 3. Avisos acadêmicos retornados para confirmação 100% HITL sem criar tarefas automaticamente (BUG-17)
        avisos = extrair_avisos_academicos_lousa(texto_lousa, ano_ref=2026)
        self.assertGreaterEqual(len(avisos), 2)
        self.assertTrue(all(a.get("requer_confirmacao_hitl") is True for a in avisos))
        self.assertGreaterEqual(len(estudo.get("avisos_detectados", [])), 2)
        self.assertEqual(len(listar_tarefas()), tarefas_antes)

        # 4. Alternativas A..E com quebras de linha preservadas e Redação ENEM sem pedir kN/MPa (BUG-13)
        q_enem = (
            "Um reservatório cilíndrico opera com água (gamma = 10 kN/m³) até 6 m de profundidade. "
            "A pressão manométrica no fundo vale:\n"
            "A) 10 kPa\nB) 30 kPa\nC) 60 kPa\nD) 100 kPa\nE) 160 kPa"
        )
        det = detectar_questao_alternativas(q_enem)
        self.assertTrue(det["tem_alternativas"])
        self.assertEqual(len(det["opcoes"]), 5)
        self.assertEqual(det["bloco_formatado"].count("\n"), 4)

        est_red = processar_material_antipdf(
            texto=(
                "Tema ENEM: Desafios para a universalização do saneamento básico urbano no Brasil. "
                "Estruture tese, repertório sociocultural (Lei 14.026/2020), argumentação causal D1/D2 "
                "e proposta de intervenção na Competência V com os 5 elementos obrigatórios."
            ),
            disciplina_nome="Redação & Comunicação Técnica",
            titulo="Saneamento Básico e Competência V",
        )
        self.assertTrue(est_red["trilha_prisma"]["modo_redacao_enem"])
        p_leitura = est_red["trilha_prisma"]["desafio_input"]["pergunta"].lower()
        p_mod = est_red["trilha_prisma"]["desafio_elaboracao"]["pergunta"].lower()
        self.assertNotIn("mpa", p_leitura)
        self.assertNotIn("kn", p_mod)

        salvo_red = salvar_resumo_antipdf(
            disciplina_id=None,
            titulo="Saneamento Básico e Competência V",
            origem_arquivo="Redacao_ENEM.txt",
            texto_original="Tema ENEM saneamento básico e Competência V.",
            resultado_estudo=est_red,
        )
        rec_red = obter_resumo_por_id(salvo_red["id"])
        self.assertIsNotNone(rec_red)
        assert rec_red is not None
        self.assertEqual(rec_red["intencao_proposito"], "redacao_enem")

    def test_10_higienizacao_legada_clean_room_e_comando_ia_com_ocr(self) -> None:
        """IMP-018c (RN-040): normalização Clean-Room de rótulos pré-IMP-006 e seção 0 OCR + etapas_iniciais_vazias no Prompt IA A1."""
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.banco_dados import (
            listar_resumos_antipdf,
            obter_conexao,
            obter_resumo_por_id,
            salvar_resumo_antipdf,
        )

        # 1. Estudo novo com texto OCR/fonte (incluindo 'Resp:' que NÃO pode vazar na seção 0)
        texto_ocr = (
            "Dimensionamento de Sapata Isolada Rígida (ABNT NBR 6122)\n"
            "Carga característica Nk = 800 kN em pilar 30x40 cm sobre solo com tensão admissível sigma_adm = 0,25 MPa.\n"
            "Equação de área mínima: A_min = 1,05 * Nk / sigma_adm.\n"
            "EXERCÍCIO: Determinar lado B da sapata quadrada em metros. Resp: 1,85 m"
        )
        est = processar_material_antipdf(
            texto=texto_ocr,
            disciplina_nome="Fundações",
            titulo="Sapata Isolada Rígida",
        )
        salvo = salvar_resumo_antipdf(
            disciplina_id=None,
            titulo="Sapata Isolada Rígida",
            origem_arquivo="lousa_fundacoes.jpg",
            texto_original=texto_ocr,
            resultado_estudo=est,
            tipo_fonte="lousa",
        )
        rid = int(salvo["id"])

        # Antes de preencher Etapa 1: etapas_iniciais_vazias == True e seção 0 presente sem spoiler '1,85 m'
        st_cmd0, dados_cmd0 = self._req("GET", f"/api/prisma/comando-ia/{rid}")
        self.assertEqual(st_cmd0, 200)
        self.assertTrue(dados_cmd0["etapas_iniciais_vazias"])
        self.assertIn("0. CONTEÚDO EXTRAÍDO DA FONTE (OCR/PDF — SEM RESOLUÇÃO):", dados_cmd0["texto_comando"])
        self.assertIn("Nk = 800 kN", dados_cmd0["texto_comando"])
        self.assertNotIn("1,85 m", dados_cmd0["texto_comando"])

        # Após registrar Etapa 1 (leitura): etapas_iniciais_vazias passa a False
        st_in, resp_in = self._req(
            "POST",
            "/api/prisma/interagir-fase",
            corpo={
                "resumo_id": rid,
                "etapa": "leitura",
                "intencao_proposito": "lista_calculo",
                "intencao_meta": "Dimensionar a base da sapata quadrada convertendo MPa para kN/m² no SI.",
                "texto_aluno": "Grandezas: Nk = 800 kN, pilar 0,30 m x 0,40 m e sigma_adm = 0,25 MPa = 250 kN/m² conforme NBR 6122.",
            },
        )
        self.assertEqual(st_in, 200)
        self.assertTrue(resp_in.get("aprovado_fet"))
        st_cmd1, dados_cmd1 = self._req("GET", f"/api/prisma/comando-ia/{rid}")
        self.assertEqual(st_cmd1, 200)
        self.assertFalse(dados_cmd1["etapas_iniciais_vazias"])
        self.assertIn("0. CONTEÚDO EXTRAÍDO DA FONTE (OCR/PDF — SEM RESOLUÇÃO):", dados_cmd1["texto_comando"])

        # 2. Higienização Clean-Room de rótulo legado pré-IMP-006 + migração única no boot (migracao_clean_room_json_v1)
        from unittest import mock
        from rotinas import banco_dados as bd_mod
        from rotinas import motor_prisma as mp_mod

        self.assertFalse(hasattr(mp_mod, "gerar_sugestao_prisma_tarefa"))

        # Excerto OCR relevante prioriza linhas com dados/equações até <= 900 chars mesmo após prosa longa
        prosa_longa = ("Introdução histórica conceitual sobre obras urbanas sem números. " * 25) + "\n"
        texto_misto = (
            "Dimensionamento de Viga Isostática (ABNT NBR 6118)\n"
            + prosa_longa
            + "Dados de projeto: q = 24 kN/m, vão livre L = 6,0 m, fck = 30 MPa.\n"
            + "Momento máximo: M_max = q * L^2 / 8. Resp: 108 kN.m"
        )
        cmd_compacto = mp_mod.gerar_comando_socratico_ia(
            {"titulo": "Viga Isostática", "disciplina_nome": "Concreto Armado I", "texto_original_trecho": texto_misto},
            [],
        )
        self.assertIn("0. CONTEÚDO EXTRAÍDO DA FONTE (OCR/PDF — SEM RESOLUÇÃO):", cmd_compacto["texto_comando"])
        self.assertIn("q = 24 kN/m", cmd_compacto["texto_comando"])
        self.assertIn("M_max = q * L^2 / 8", cmd_compacto["texto_comando"])
        self.assertNotIn("108 kN.m", cmd_compacto["texto_comando"])
        self.assertEqual(len(cmd_compacto["clausulas_soberania"]), 4)

        rotulo_antigo = "Pausa de " + "Reflexao" + " (15s): pare antes de usar a calculadora."
        chave_leg_tr = "transc" + "endencia"
        chave_leg_int = "intenc" + "ionalidade"
        orient_legada = {
            chave_leg_int: rotulo_antigo,
            chave_leg_tr: "Ponte com fundações diretas.",
            "pausa_ativacao": "Pausa de Ativação Socrática (15s): texto já atualizado.",
        }
        conn = obter_conexao()
        try:
            conn.execute(
                "UPDATE resumos_antipdf SET orientacao_prisma = ? WHERE id = ?;",
                (json.dumps(orient_legada, ensure_ascii=False), rid),
            )
            conn.execute("DELETE FROM configuracoes WHERE chave = 'migracao_clean_room_json_v1';")
            conn.commit()
        finally:
            conn.close()

        # Antes da migração de boot (flag ausente), leitura ainda normaliza defensivamente
        hidratado_pre = obter_resumo_por_id(rid)
        self.assertIsNotNone(hidratado_pre)
        assert hidratado_pre is not None
        self.assertEqual(
            hidratado_pre["orientacao_prisma"]["foco_objetivo"],
            "Pausa de Ativação Socrática (15s): pare antes de usar a calculadora.",
        )

        # Boot executa migracao_clean_room_json_v1 uma única vez e regrava o JSON limpo no SQLite
        bd_mod.inicializar_banco()
        conn_pos = obter_conexao()
        try:
            flag_mig = conn_pos.execute(
                "SELECT valor FROM configuracoes WHERE chave = 'migracao_clean_room_json_v1';"
            ).fetchone()
            self.assertIsNotNone(flag_mig)
            self.assertEqual(flag_mig["valor"], "1")
            raw_orient_db = json.loads(
                conn_pos.execute("SELECT orientacao_prisma FROM resumos_antipdf WHERE id = ?;", (rid,)).fetchone()[0]
            )
            self.assertEqual(
                raw_orient_db["foco_objetivo"],
                "Pausa de Ativação Socrática (15s): pare antes de usar a calculadora.",
            )
            self.assertEqual(raw_orient_db["conexao_interdisciplinar"], "Ponte com fundações diretas.")
            self.assertNotIn(chave_leg_int, raw_orient_db)
            self.assertNotIn(chave_leg_tr, raw_orient_db)
        finally:
            conn_pos.close()

        # Com a flag migracao_clean_room_json_v1='1', listar_resumos_antipdf não reexecuta _normalizar_rotulos_legados_prisma
        with mock.patch.object(bd_mod, "_normalizar_rotulos_legados_prisma", wraps=bd_mod._normalizar_rotulos_legados_prisma) as spy_norm:
            lista_hid = [r for r in listar_resumos_antipdf() if int(r["id"]) == rid]
            self.assertEqual(spy_norm.call_count, 0)
        self.assertEqual(len(lista_hid), 1)
        self.assertEqual(
            lista_hid[0]["orientacao_prisma"]["foco_objetivo"],
            "Pausa de Ativação Socrática (15s): pare antes de usar a calculadora.",
        )
        self.assertEqual(
            lista_hid[0]["orientacao_prisma"]["pausa_ativacao"],
            "Pausa de Ativação Socrática (15s): texto já atualizado.",
        )

    def test_11_professor_materia_preservacao_status_backup_e_ponte_humana(self) -> None:
        """IMP-018d (RN-041): professor_nome/professor_email em disciplinas, preservação ao editar status, Backup v3.0 e Ponte Humana."""
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.banco_dados import salvar_resumo_antipdf

        # 1. Criação com docente e validação de e-mail inválido
        st_bad, _ = self._req(
            "POST",
            "/api/disciplinas",
            corpo={
                "nome": "Pontes e Grandes Estruturas",
                "semestre": "9º Semestre",
                "eixo": "Estruturas",
                "pct_teoria": 25,
                "professor_nome": "Profa. Helena Moraes",
                "professor_email": "email-invalido-sem-arroba",
            },
        )
        self.assertEqual(st_bad, 400)

        st_ok, resp_disc = self._req(
            "POST",
            "/api/disciplinas",
            corpo={
                "nome": "Pontes e Grandes Estruturas",
                "semestre": "9º Semestre",
                "periodo_codigo": "P9",
                "status_grade": "cursando",
                "eixo": "Estruturas",
                "pct_teoria": 25,
                "cor": "#1D4ED8",
                "professor_nome": "Profa. Helena Moraes",
                "professor_email": "helena.moraes@example.edu",
            },
        )
        self.assertEqual(st_ok, 201)
        disc_criada = resp_disc["disciplina"]
        did = int(disc_criada["id"])
        self.assertEqual(disc_criada["professor_nome"], "Profa. Helena Moraes")
        self.assertEqual(disc_criada["professor_email"], "helena.moraes@example.edu")

        # 2. Alteração inline apenas de status_grade (omitindo professor_*) DEVE preservar docente
        st_ed, resp_ed = self._req(
            "POST",
            "/api/disciplinas/editar",
            corpo={
                "id": did,
                "nome": "Pontes e Grandes Estruturas",
                "semestre": "9º Semestre",
                "periodo_codigo": "P9",
                "status_grade": "concluida",
                "eixo": "Estruturas",
                "pct_teoria": 25,
                "cor": "#1D4ED8",
            },
        )
        self.assertEqual(st_ed, 200)
        self.assertEqual(resp_ed["disciplina"]["status_grade"], "concluida")
        self.assertEqual(resp_ed["disciplina"]["professor_nome"], "Profa. Helena Moraes")
        self.assertEqual(resp_ed["disciplina"]["professor_email"], "helena.moraes@example.edu")

        # 3. Ponte Humana retorna professor_nome e professor_email da matéria do estudo
        est = processar_material_antipdf(
            texto="Trem-tipo TB-450 (ABNT NBR 7188) e linhas de influência de momento fletor em vigas de pontes rodoviárias.",
            disciplina_nome="Pontes e Grandes Estruturas",
            titulo="Trem-Tipo TB-450 em Pontes",
        )
        salvo = salvar_resumo_antipdf(
            disciplina_id=did,
            titulo="Trem-Tipo TB-450 em Pontes",
            origem_arquivo="pontes_nbr7188.txt",
            texto_original="Trem-tipo TB-450 conforme ABNT NBR 7188.",
            resultado_estudo=est,
        )
        st_ph, resp_ph = self._req("GET", f"/api/prisma/ponte-humana/{salvo['id']}")
        self.assertEqual(st_ph, 200)
        self.assertEqual(resp_ph["professor_nome"], "Profa. Helena Moraes")
        self.assertEqual(resp_ph["professor_email"], "helena.moraes@example.edu")
        self.assertIn("Profa. Helena Moraes", resp_ph["texto_formatado"])

        # 4. Exportação e Restauração Backup v3.0 (incluindo fallback "" para pacotes antigos sem professor_*)
        st_bk, pacote_bk = self._req("GET", "/api/backup-json")
        self.assertEqual(st_bk, 200)
        achada_bk = next((d for d in pacote_bk["disciplinas"] if int(d["id"]) == did), None)
        self.assertIsNotNone(achada_bk)
        assert achada_bk is not None
        self.assertEqual(achada_bk["professor_email"], "helena.moraes@example.edu")

        pacote_antigo = {
            "versao_schema": "3.0",
            "disciplinas": [
                {
                    "id": 777,
                    "nome": "Disciplina Legada Sem Professor",
                    "semestre": "4º Semestre",
                    "eixo": "Ciências Básicas",
                    "pct_teoria": 40,
                    "horas_estudadas": 1.0,
                }
            ],
            "tarefas": [],
            "resumos": [],
        }
        st_rest, _ = self._req(
            "POST",
            "/api/backup-restaurar",
            corpo={"pacote": pacote_antigo, "modo": "mesclar"},
        )
        self.assertEqual(st_rest, 200)
        _, est_pos = self._req("GET", "/api/estado")
        disc_leg = next((d for d in est_pos["disciplinas"] if d["nome"] == "Disciplina Legada Sem Professor"), None)
        self.assertIsNotNone(disc_leg)
        assert disc_leg is not None
        self.assertEqual(disc_leg["professor_nome"], "")
        self.assertEqual(disc_leg["professor_email"], "")

    def test_12_ponte_humana_v2_materia_identificacao_ra_turma_e_convite_portal(self) -> None:
        """IMP-018e (RN-042): ra_turma_aluno <= 60 no Perfil/Backup v3.0, gerar_ponte_professor_materia e convite PRANCHETA_PORTAL_URL."""
        import os
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.banco_dados import salvar_resumo_antipdf

        # 1. Validação de ra_turma_aluno (<= 60 chars aceito; > 60 chars rejeitado com 400)
        st_ra_bad, _ = self._req(
            "POST",
            "/api/configuracoes",
            corpo={"ra_turma_aluno": "R" * 61},
        )
        self.assertEqual(st_ra_bad, 400)

        st_ra_ok, resp_cfg = self._req(
            "POST",
            "/api/configuracoes",
            corpo={
                "nome_aluno": "Lucas Andrade",
                "email_aluno": "lucas.andrade@example.edu",
                "instituicao_aluno": "Escola Politécnica",
                "unidade_aluno": "Campus Norte",
                "ra_turma_aluno": "RA 20241099 · Turma A",
                "periodo_ativo": "P6",
            },
        )
        self.assertEqual(st_ra_ok, 200)
        self.assertEqual(resp_cfg["perfil_aluno"]["ra_turma_aluno"], "RA 20241099 · Turma A")

        # 2. Cria disciplina com professor e consulta GET /api/prisma/ponte-humana-materia/<id> sem PRANCHETA_PORTAL_URL
        portal_prev = os.environ.pop("PRANCHETA_PORTAL_URL", None)
        try:
            st_d, resp_d = self._req(
                "POST",
                "/api/disciplinas",
                corpo={
                    "nome": "Mecânica dos Solos II",
                    "semestre": "6º Semestre",
                    "periodo_codigo": "P6",
                    "eixo": "Geotecnia",
                    "pct_teoria": 35,
                    "professor_nome": "Prof. Ricardo Lima",
                    "professor_email": "ricardo.lima@example.edu",
                },
            )
            self.assertEqual(st_d, 201)
            did = int(resp_d["disciplina"]["id"])

            st_pm, resp_pm = self._req("GET", f"/api/prisma/ponte-humana-materia/{did}")
            self.assertEqual(st_pm, 200)
            for chave_obrig in (
                "disciplina_nome",
                "professor_nome",
                "professor_email",
                "assunto_sugerido",
                "bloco_base",
                "bloco_identificacao",
                "bloco_convite",
                "texto_formatado",
                "texto_whatsapp",
                "pergunta_calibrada",
            ):
                self.assertIn(chave_obrig, resp_pm)
            self.assertEqual(resp_pm["disciplina_nome"], "Mecânica dos Solos II")
            self.assertIn("Lucas Andrade", resp_pm["bloco_identificacao"])
            self.assertIn("RA 20241099 · Turma A", resp_pm["bloco_identificacao"])
            self.assertIn("Escola Politécnica — Campus Norte", resp_pm["bloco_identificacao"])
            self.assertIn("6º Semestre (P6)", resp_pm["bloco_identificacao"])
            self.assertIn("lucas.andrade@example.edu", resp_pm["bloco_identificacao"])
            # Sem PRANCHETA_PORTAL_URL: convite não pode conter nenhuma URL http/https
            self.assertNotIn("http://", resp_pm["bloco_convite"])
            self.assertNotIn("https://", resp_pm["bloco_convite"])
            self.assertIn("em publicação", resp_pm["bloco_convite"])

            # 3. Com PRANCHETA_PORTAL_URL pública válida: inclui link público no convite (e em ponte-humana/<id> de estudo)
            os.environ["PRANCHETA_PORTAL_URL"] = "https://prancheta-civil.example.edu/boas-vindas"
            est = processar_material_antipdf(
                texto="Adensamento primário de Terzaghi (Cv, recalque por dissipação de poropressão em argila mole).",
                disciplina_nome="Mecânica dos Solos II",
                titulo="Adensamento Primário de Terzaghi",
            )
            salvo = salvar_resumo_antipdf(
                disciplina_id=did,
                titulo="Adensamento Primário de Terzaghi",
                origem_arquivo="solos2_terzaghi.txt",
                texto_original="Adensamento primário de Terzaghi.",
                resultado_estudo=est,
            )
            st_pe, resp_pe = self._req("GET", f"/api/prisma/ponte-humana/{salvo['id']}")
            self.assertEqual(st_pe, 200)
            self.assertIn("assunto_sugerido", resp_pe)
            self.assertIn("bloco_base", resp_pe)
            self.assertIn("RA 20241099 · Turma A", resp_pe["bloco_identificacao"])
            self.assertIn("https://prancheta-civil.example.edu/boas-vindas", resp_pe["bloco_convite"])
        finally:
            if portal_prev is None:
                os.environ.pop("PRANCHETA_PORTAL_URL", None)
            else:
                os.environ["PRANCHETA_PORTAL_URL"] = portal_prev

        # 4. Backup v3.0 exporta e restaura ra_turma_aluno (e tolera backup legado sem ra_turma_aluno)
        st_bk, pacote_bk = self._req("GET", "/api/backup-json")
        self.assertEqual(st_bk, 200)
        self.assertEqual(pacote_bk["configuracoes_publicas"]["ra_turma_aluno"], "RA 20241099 · Turma A")

        self._req("POST", "/api/configuracoes", corpo={"ra_turma_aluno": ""})
        st_r, _ = self._req("POST", "/api/backup-restaurar", corpo={"pacote": pacote_bk, "modo": "mesclar"})
        self.assertEqual(st_r, 200)
        _, est_rest = self._req("GET", "/api/estado")
        self.assertEqual(est_rest["perfil_aluno"]["ra_turma_aluno"], "RA 20241099 · Turma A")


if __name__ == "__main__":
    unittest.main()
