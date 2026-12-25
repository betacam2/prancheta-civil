"""
SUÍTE DE AUDITORIA DE SEGURANÇA HTTP, CSRF, BOMBA DE PIXELS E PDF (`test_hardening_http.py`)
============================================================================================
Exercita o `MaestroRequisicoesHandler` real (protocolo HTTP/1.1 completo) via `socket.socketpair()`
(funciona em Windows 11, Linux, macOS e sandboxes sem rede) sobre `PRANCHETA_DADOS_DIR` temporário:
- P0-2: HTTP 415 em `Content-Type: text/plain`; HTTP 403 em `Origin` ou `Host` forjados; CSP.
- P0-3 / P2-6: HTTP 400 em PNG de 12000x12000 (144 MP) sem estourar RAM e com zero órfãos.
- P1-4: Confirmação de `journal_mode = wal` no SQLite.
- P1-6 / P2-8: `HEAD /api/health` e `GET /api/health` retornando 200 + erros 500 sanitizados.
- Exportação PDF (`GET /api/antipdf/exportar-pdf/<id>`), Anotações e Backup JSON.
"""

import base64
import http.client
import io
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Dict, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from PIL import Image  # type: ignore

from app import MaestroRequisicoesHandler
from rotinas.banco_dados import inicializar_banco, obter_conexao
from rotinas.ocr_lousa import obter_diretorio_lousas


class _FakeServer:
    server_port = 8765


class TestHardeningHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._env_ant = os.environ.get("PRANCHETA_DADOS_DIR")
        cls._tmp = tempfile.TemporaryDirectory()
        os.environ["PRANCHETA_DADOS_DIR"] = cls._tmp.name
        inicializar_banco()

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._env_ant is None:
            os.environ.pop("PRANCHETA_DADOS_DIR", None)
        else:
            os.environ["PRANCHETA_DADOS_DIR"] = cls._env_ant
        cls._tmp.cleanup()

    def _requisicao_http(
        self,
        metodo: str,
        rota: str,
        corpo: bytes = b"",
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Envia uma requisição HTTP/1.1 real ao MaestroRequisicoesHandler via socketpair."""
        s_cli, s_srv = socket.socketpair()
        hdrs = {"Host": "127.0.0.1:8765", "Connection": "close"}
        if corpo:
            hdrs["Content-Length"] = str(len(corpo))
        if headers:
            hdrs.update(headers)

        linhas_req = [f"{metodo} {rota} HTTP/1.1"]
        for k, v in hdrs.items():
            linhas_req.append(f"{k}: {v}")
        cabecalho_bytes = ("\r\n".join(linhas_req) + "\r\n\r\n").encode("utf-8")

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
            s_cli.sendall(cabecalho_bytes + corpo)
            resp = http.client.HTTPResponse(s_cli, method=metodo)
            resp.begin()
            dados_resp = resp.read()
            mapa_headers = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, mapa_headers, dados_resp
        finally:
            s_cli.close()
            th.join(timeout=5)

    def test_01_sqlite_modo_wal_ativo(self) -> None:
        conn = obter_conexao()
        try:
            modo = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            self.assertEqual(str(modo).lower(), "wal")
        finally:
            conn.close()

    def test_02_csrf_415_em_text_plain(self) -> None:
        corpo = b'{"disciplina_id":1,"titulo":"CSRF","tipo":"Prova","prazo":"2026-12-30"}'
        status, _, _ = self._requisicao_http(
            "POST",
            "/api/tarefas",
            corpo=corpo,
            headers={"Content-Type": "text/plain"},
        )
        self.assertEqual(status, 415)

    def test_03_csrf_403_em_origin_e_host_externos(self) -> None:
        corpo = json.dumps(
            {"disciplina_id": 1, "titulo": "CSRF2", "tipo": "Prova", "prazo": "2026-12-30"}
        ).encode("utf-8")
        st_origin, _, _ = self._requisicao_http(
            "POST",
            "/api/tarefas",
            corpo=corpo,
            headers={"Content-Type": "application/json", "Origin": "http://evil.example"},
        )
        self.assertEqual(st_origin, 403)

        st_host, _, _ = self._requisicao_http(
            "GET",
            "/api/estado",
            headers={"Host": "evil.example"},
        )
        self.assertEqual(st_host, 403)

    def test_04_head_healthcheck_e_headers_csp(self) -> None:
        status, hdrs, corpo = self._requisicao_http("HEAD", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(corpo, b"")
        self.assertIn("default-src 'self'", hdrs.get("content-security-policy", ""))
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")

    def test_05_bomba_pixels_144mp_retorna_400_sem_arquivo_orfao(self) -> None:
        lousas_dir = obter_diretorio_lousas()
        qtd_antes = len(list(lousas_dir.glob("*"))) if lousas_dir.exists() else 0

        buf = io.BytesIO()
        img_gigante = Image.new("L", (12000, 12000), color=255)
        img_gigante.save(buf, format="PNG", compress_level=9)
        del img_gigante
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")

        payload = json.dumps(
            {
                "disciplina_id": 1,
                "titulo": "Bomba 144MP",
                "arquivo_nome": "bomba_144mp.png",
                "arquivo_base64": b64,
            }
        ).encode("utf-8")

        status, _, raw = self._requisicao_http(
            "POST",
            "/api/antipdf/processar",
            corpo=payload,
            headers={"Content-Type": "application/json"},
        )
        dados = json.loads(raw.decode("utf-8"))
        self.assertEqual(status, 400)
        self.assertIn("MP", dados.get("erro", ""))

        qtd_depois = len(list(lousas_dir.glob("*"))) if lousas_dir.exists() else 0
        self.assertEqual(qtd_antes, qtd_depois, "Zero arquivos órfãos após falha 400")

    def test_06_fluxo_completo_anotacoes_pdf_e_backup(self) -> None:
        payload = json.dumps(
            {
                "disciplina_id": 3,
                "titulo": "Estudo HTTP PDF",
                "texto": (
                    "O princípio das tensões efetivas de Terzaghi estabelece que sigma' = sigma - u, "
                    "governando a resistência ao cisalhamento de Mohr-Coulomb nos solos saturados."
                ),
            }
        ).encode("utf-8")
        st_post, _, raw_post = self._requisicao_http(
            "POST",
            "/api/antipdf/processar",
            corpo=payload,
            headers={
                "Content-Type": "application/json",
                "Origin": "http://127.0.0.1:8765",
            },
        )
        self.assertEqual(st_post, 201)
        resumo_id = json.loads(raw_post.decode("utf-8"))["resumo"]["id"]

        # Salva anotação pessoal da aula
        st_nota, _, raw_nota = self._requisicao_http(
            "POST",
            "/api/antipdf/anotacoes",
            corpo=json.dumps({"id": resumo_id, "anotacoes": "Dica oral do prof.: NA na cota -1m!"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_nota, 200)
        self.assertIn("NA na cota -1m", json.loads(raw_nota.decode("utf-8"))["resumo"]["anotacoes_aluno"])

        # Exporta PDF incluindo anotação
        st_pdf, hdrs_pdf, pdf_bytes = self._requisicao_http(
            "GET", f"/api/antipdf/exportar-pdf/{resumo_id}"
        )
        self.assertEqual(st_pdf, 200)
        self.assertEqual(hdrs_pdf.get("content-type"), "application/pdf")
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))

        # Backup JSON
        st_bkp, _, raw_bkp = self._requisicao_http("GET", "/api/backup-json")
        self.assertEqual(st_bkp, 200)
        bkp = json.loads(raw_bkp.decode("utf-8"))
        self.assertEqual(bkp["app"], "Prancheta Civil")

    def test_07_modo_ferias_e_exclusao_de_materia(self) -> None:
        st_est, _, raw_est = self._requisicao_http("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        estado = json.loads(raw_est.decode("utf-8"))
        self.assertGreaterEqual(len(estado["ferias"]), 10)

        primeiro_id = estado["ferias"][0]["id"]
        st_fer, _, raw_fer = self._requisicao_http(
            "POST",
            "/api/ferias/alternar",
            corpo=json.dumps({"id": primeiro_id}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_fer, 200)
        self.assertEqual(json.loads(raw_fer.decode("utf-8"))["item"]["concluido"], 1)

        # Cria e exclui matéria
        st_nova, _, raw_nova = self._requisicao_http(
            "POST",
            "/api/disciplinas",
            corpo=json.dumps(
                {"nome": "Optativa Pontes", "semestre": "6º Semestre", "eixo": "Estruturas", "pct_teoria": 25}
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_nova, 201)
        disc_id = json.loads(raw_nova.decode("utf-8"))["disciplina"]["id"]

        st_del, _, raw_del = self._requisicao_http(
            "POST",
            "/api/disciplinas/excluir",
            corpo=json.dumps({"id": disc_id}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_del, 200)
        self.assertTrue(json.loads(raw_del.decode("utf-8"))["ok"])

    def test_08_exportacao_calendario_ics_com_feriados_e_tarefas(self) -> None:
        from rotinas.calendario_ics import gerar_ics_cronograma

        st_ics, hdrs_ics, raw_ics = self._requisicao_http("GET", "/api/cronograma/calendario.ics")
        self.assertEqual(st_ics, 200)
        self.assertIn("text/calendar", hdrs_ics.get("content-type", ""))
        texto = raw_ics.decode("utf-8")
        # Desdobra linhas RFC 5545 para conferir rótulos e conteúdo
        desdobrado = texto.replace("\r\n ", "")
        self.assertIn("BEGIN:VCALENDAR", desdobrado)
        self.assertIn("Feriado: Natal", desdobrado)
        self.assertIn("Feriado: Independência do Brasil", desdobrado)
        self.assertIn("Feriado: Dia da Consciência Negra", desdobrado)
        self.assertIn("Ponto Facultativo: Carnaval (Ponto Facultativo)", desdobrado)
        self.assertIn("Ponto Facultativo: Corpus Christi (Ponto Facultativo)", desdobrado)
        self.assertIn("Prova P1:", desdobrado)
        self.assertIn("END:VCALENDAR", desdobrado)

        # P2-2: todas as linhas do .ics devem ter <= 75 octetos UTF-8
        for linha in texto.split("\r\n"):
            self.assertLessEqual(
                len(linha.encode("utf-8")),
                75,
                f"Linha .ics excedeu 75 octetos: {linha!r}",
            )

        # P2-2: quebras Unicode/controle (\r, \n, U+2028, U+2029, U+0085) não podem injetar propriedades
        ics_mal = gerar_ics_cronograma(
            [
                {
                    "id": 999,
                    "prazo": "2026-12-15",
                    "titulo": "Prova\rX-INJ1:1\nX-INJ2:2\u2028X-LS:3\u2029X-PS:4\u0085X-NEL:5 " + ("A" * 100),
                    "disciplina_nome": "Solos",
                    "tipo": "Prova",
                    "prioridade": "Alta",
                    "tempo_estimado_min": 90,
                    "concluida": 0,
                }
            ],
            ano_base=2026,
        ).decode("utf-8")
        for linha_raw in ics_mal.splitlines():
            self.assertFalse(linha_raw.startswith("X-INJ1:"))
            self.assertFalse(linha_raw.startswith("X-INJ2:"))
            self.assertFalse(linha_raw.startswith("X-LS:"))
            self.assertFalse(linha_raw.startswith("X-PS:"))
            self.assertFalse(linha_raw.startswith("X-NEL:"))
            self.assertLessEqual(len(linha_raw.encode("utf-8")), 75)

    def test_09_curadoria_ferias_renova_semanalmente_e_por_botao(self) -> None:
        from datetime import date, timedelta
        from rotinas.banco_dados import listar_trilha_ferias, obter_meta_curadoria_ferias

        d1 = date(2026, 12, 7)  # Segunda-feira
        d2 = d1 + timedelta(days=7)  # Próxima segunda-feira
        m1 = obter_meta_curadoria_ferias(d1)
        m2 = obter_meta_curadoria_ferias(d2)
        self.assertNotEqual(m1["ciclo_atual"], m2["ciclo_atual"])
        l1 = listar_trilha_ferias(d1)
        l2 = listar_trilha_ferias(d2)
        self.assertEqual(len(l1), 10)
        self.assertEqual(len(l2), 10)
        self.assertNotEqual({x["titulo"] for x in l1}, {x["titulo"] for x in l2})

        # Rotação manual via POST /api/ferias/rotacionar
        st_rot, _, raw_rot = self._requisicao_http(
            "POST",
            "/api/ferias/rotacionar",
            corpo=b"{}",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_rot, 200)
        dados_rot = json.loads(raw_rot.decode("utf-8"))
        self.assertEqual(len(dados_rot["ferias"]), 10)
        self.assertIn("tema_semana", dados_rot["ferias_meta"])

    def test_10_orientacao_prisma_e_diagnostico_etapas(self) -> None:
        # 1. Cria estudo e salva hipótese inicial (Engajamento) e Transferência
        payload = json.dumps(
            {
                "disciplina_id": 3,
                "titulo": "Estudo PRISMA Terzaghi",
                "texto": "Tensões efetivas de Terzaghi governam o cisalhamento em solos saturados.",
            }
        ).encode("utf-8")
        st_p, _, raw_p = self._requisicao_http(
            "POST",
            "/api/antipdf/processar",
            corpo=payload,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_p, 201)
        rid = json.loads(raw_p.decode("utf-8"))["resumo"]["id"]

        st_med, _, raw_med = self._requisicao_http(
            "POST",
            "/api/antipdf/mediacao",
            corpo=json.dumps(
                {
                    "id": rid,
                    "hipotese_inicial": "A água nos poros reduz o atrito entre grãos.",
                    "ponte_aluno": "Mesmo princípio aparece em barragens de terra e muros de arrimo.",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_med, 200)
        res_med = json.loads(raw_med.decode("utf-8"))["resumo"]
        self.assertIn("atrito entre grãos", res_med["hipotese_inicial"])
        self.assertIn("barragens de terra", res_med["ponte_aluno"])

        # 2. Registra diagnósticos de etapas (Entrada, Entrada, Elaboração)
        for fase in ("entrada", "entrada", "elaboracao"):
            st_a, _, raw_a = self._requisicao_http(
                "POST",
                "/api/antipdf/diagnostico-etapa",
                corpo=json.dumps({"resumo_id": rid, "disciplina_id": 3, "fase": fase, "nota": 50}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            self.assertEqual(st_a, 200)

        # Fase inválida -> 400
        st_inv, _, _ = self._requisicao_http(
            "POST",
            "/api/antipdf/diagnostico-etapa",
            corpo=json.dumps({"resumo_id": rid, "fase": "invalida"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_inv, 400)

        # GET /api/estado retorna perfil_etapas com fase dominante = entrada
        st_est, _, raw_est = self._requisicao_http("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        perfil = json.loads(raw_est.decode("utf-8"))["perfil_etapas"]
        self.assertEqual(perfil["total"], 3)
        self.assertEqual(perfil["fase_dominante"], "entrada")
        self.assertEqual(perfil["entrada"]["pct"], 67)

    def test_11_sistema_6_temas_apple_hig_e_simetria_senha_login(self) -> None:
        """IMP-010 (@SCN-022 / RN-028): 6 temas Apple HIG (AG Midnight exato), simetria #login-senha e CSP limpa."""
        st_html, _, raw_html = self._requisicao_http("GET", "/")
        st_css, _, raw_css = self._requisicao_http("GET", "/style.css")
        st_js, _, raw_js = self._requisicao_http("GET", "/script.js")
        self.assertEqual(st_html, 200)
        self.assertEqual(st_css, 200)
        self.assertEqual(st_js, 200)

        html = raw_html.decode("utf-8")
        css = raw_css.decode("utf-8")
        js = raw_js.decode("utf-8")

        temas_esperados = (
            "dark-ag",
            "dark-graphite",
            "dark-oled",
            "light-blueprint",
            "light-cupertino",
            "light-ivory",
        )
        for tema in temas_esperados:
            self.assertIn(f'[data-theme="{tema}"]', css, f"Bloco CSS ausente para o tema {tema}")
            self.assertIn(f'data-set-theme="{tema}"', html, f"Swatch HTML ausente para o tema {tema}")
            self.assertIn(f'"{tema}"', js, f"Entrada JS ausente para o tema {tema}")

        # Paleta exata AG Midnight extraída da UI do Antigravity + contraste AAA secundário (IMP-012)
        for token_ag in ("#03031D", "#0D0D27", "#11112B", "#50BBFF", "#F8FAFC", "#9DA0BE"):
            self.assertIn(token_ag, css, f"Token exato AG Midnight ausente: {token_ag}")

        # Simetria completa entre input[type="text"] e input[type="password"] + autofill + Edge + Apple Calendar Puro (IMP-011) + Axial/Picker (IMP-012)
        for seletor_obrigatorio in (
            'input[type="password"]',
            "input:-webkit-autofill",
            "::-ms-reveal",
            "::-ms-clear",
            "-webkit-appearance: none;",
            "select::picker-icon",
            "max-width: 1220px;",
            "color-scheme: dark;",
            "color-scheme: light;",
            "--shadow-sm:",
            "--holiday-pill-bg:",
            "--prisma-elab-border:",
            "text-decoration: none;",
            ".theme-popover",
            "88dvh",
            "tabular-nums",
        ):
            self.assertIn(seletor_obrigatorio, css, f"Regra CSS obrigatória ausente: {seletor_obrigatorio}")

        # Zero fundo marrom-terra de célula inteira em feriados, zero overrides legados e zero fratura axial / sub-11px (IMP-012)
        self.assertNotIn("--holiday-bg:", css)
        self.assertNotIn("text-transform: capitalize;", css)
        self.assertNotIn('[data-theme="dark"] .', css)
        self.assertNotIn('[data-theme="dark"] #', css)
        self.assertNotIn("font-size: 9.5px", css)
        self.assertNotIn("font-size: 10.5px", css)
        bloco_study_home = css.split(".study-home {", 1)[1].split("}", 1)[0]
        self.assertNotIn("max-width: 860px", bloco_study_home)
        self.assertIn("max-width: 100%", bloco_study_home)

        # Popover e atributos acessíveis no HTML sem violar CSP estrita
        self.assertIn('data-theme="dark-ag"', html)
        self.assertIn('id="meta-theme-color"', html)
        self.assertIn('id="theme-popover"', html)
        for inline_proibido in ("onclick=", "onsubmit=", "onchange="):
            self.assertNotIn(inline_proibido, html.lower())

        # Retrocompatibilidade, sincronismo e delegação única de [data-set-theme] no JS (fecho P2-1)
        for simbolo_js in ("CATALOGO_TEMAS", "normalizarTemaSalvo", "alternarPopoverTema", "fecharPopoverTema"):
            self.assertIn(simbolo_js, js)
        self.assertEqual(js.count('closest("[data-set-theme]")'), 1)

    def test_12_arquitetura_ux_v3_sidebar_mediador_hitl_e_mobile(self) -> None:
        """IMP-013 (@SCN-023 / RN-029): Presets sem 'AG', Sidebar retrátil, sub-visões, Mediador 380px HITL e Mobile 5 destinos."""
        import re

        st_html, _, raw_html = self._requisicao_http("GET", "/")
        st_css, _, raw_css = self._requisicao_http("GET", "/style.css")
        st_js, _, raw_js = self._requisicao_http("GET", "/script.js")
        self.assertEqual(st_html, 200)
        self.assertEqual(st_css, 200)
        self.assertEqual(st_js, 200)

        html = raw_html.decode("utf-8")
        css = raw_css.decode("utf-8")
        js = raw_js.decode("utf-8")

        # 1. Presets limpos sem sigla "AG" nos rótulos visíveis (mantendo dark-ag internamente)
        self.assertNotIn("AG Midnight", html)
        self.assertNotIn('"AG Midnight"', js)
        for rotulo in ("Midnight", "Graphite", "OLED", "Claro Clássico", "Blueprint", "Papel"):
            self.assertIn(rotulo, html, f"Rótulo de tema ausente no HTML: {rotulo}")
            self.assertIn(f'"{rotulo}"', js, f"Rótulo de tema ausente no JS: {rotulo}")

        # 2. Preservação integral das 5 abas canônicas + sub-visões hoje/estudio/biblioteca
        for tab_id in ("tab-antipdf", "tab-ferias", "tab-cronograma", "tab-disciplinas", "tab-guia"):
            self.assertIn(f'id="{tab_id}"', html)
        for attr_sub in ('data-subview="hoje"', 'data-nav-view="hoje"', 'data-nav-view="estudio"', 'data-nav-view="biblioteca"'):
            self.assertIn(attr_sub, html)

        # 3. Sidebar retrátil, Topbar enxuta Cmd+K, Saúde & Buffer, Mediador PRISMA 380px HITL e Mobile 5 destinos
        for id_v3 in (
            'id="app-sidebar"',
            'id="btn-toggle-sidebar"',
            'id="sidebar-tarefas-badge"',
            'id="btn-sistema-saude"',
            'id="health-popover"',
            'id="btn-sistema-conta"',
            'id="conta-popover"',
            'id="btn-busca-rapida"',
            'id="modal-busca-rapida"',
            'id="btn-notificacoes"',
            'id="btn-topbar-novo-estudo"',
            'id="btn-toggle-mediador"',
            'id="mediador-drawer"',
            'id="btn-mediador-stop-tts"',
            'id="btn-mediador-config"',
            'id="mediador-settings-pane"',
            'id="mediador-voice-select"',
            'id="btn-mediador-ouvir-amostra"',
            'id="btn-mediador-historico"',
            'id="mobile-tab-bar"',
            'id="mobile-mais-sheet"',
            'role="switch"',
        ):
            self.assertIn(id_v3, html, f"Elemento v3.0 ausente no HTML: {id_v3}")

        # 4. Mobile Bottom Tab Bar com exatamente 5 destinos
        destinos_mobile = re.findall(r'data-mobile-nav="([^"]+)"', html)
        self.assertEqual(destinos_mobile, ["hoje", "biblioteca", "captura", "mediador", "mais"])

        # 5. Regras CSS obrigatórias do Shell v3.0, Mediador 380px, HITL e .ios-toggle
        for regra_css in (
            ".app-sidebar",
            "width: 228px;",
            "width: 64px;",
            ".mediador-drawer",
            "width: 380px;",
            ".hitl-draft-card",
            ".ios-toggle",
            ".mobile-tab-bar",
            '#tab-antipdf[data-subview="estudio"]',
        ):
            self.assertIn(regra_css, css, f"Regra CSS v3.0 ausente: {regra_css}")

        # 6. HITL e Mediador offline no JS
        for simbolo_v3 in ("inicializarShellV3", "confirmarRascunhoHitl", "hitl-draft-card", "gerarRespostaSocraticaOffline"):
            self.assertIn(simbolo_v3, js, f"Símbolo JS v3.0 ausente: {simbolo_v3}")

        # 7. Zero emojis literais na UI renderizada e zero handlers inline (CSP estrita)
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        self.assertEqual(emoji_re.findall(html), [], "HTML não deve conter emojis literais")
        self.assertEqual(emoji_re.findall(js), [], "JS não deve conter emojis literais")
        for inline_proibido in ("onclick=", "onsubmit=", "onchange="):
            self.assertNotIn(inline_proibido, html.lower())

    def test_13_carta_editorial_origem_autoria_e_clean_room(self) -> None:
        """IMP-016b (@SCN-029 / RN-036): Carta Editorial nas 2 superfícies, assinatura nominal, >= 44px e Clean-Room."""
        import re
        import sys
        from pathlib import Path

        st_html, _, raw_html = self._requisicao_http("GET", "/")
        st_css, _, raw_css = self._requisicao_http("GET", "/style.css")
        self.assertEqual(st_html, 200)
        self.assertEqual(st_css, 200)

        html = raw_html.decode("utf-8")
        css = raw_css.decode("utf-8")

        titulo_carta = "Quem criou o Prancheta Civil — e por que ele existe"

        # 1. Superfície 1 (#modal-perfil-sugestoes -> <details id="perfil-carta-editorial"> fechado por padrão)
        idx_modal = html.index('id="modal-perfil-sugestoes"')
        idx_details = html.index('<details id="perfil-carta-editorial" class="editorial-origin-disclosure">')
        idx_sec_perfil = html.index('<section class="perfil-sugestoes-section"', idx_modal)
        self.assertGreater(idx_details, idx_modal)
        self.assertLess(idx_details, idx_sec_perfil)
        tag_details = html[idx_details : html.index(">", idx_details) + 1]
        self.assertNotIn(" open", tag_details)

        # 2. Superfície 2 (#tab-guia -> <article id="guia-carta-editorial"> entre #guia-license-banner e #guia-painel-manual)
        idx_banner_guia = html.index('id="guia-license-banner"')
        idx_article_guia = html.index(
            '<article id="guia-carta-editorial" class="surface-card editorial-origin-card" aria-labelledby="guia-carta-editorial-titulo">'
        )
        idx_manual_guia = html.index('id="guia-painel-manual"')
        self.assertGreater(idx_article_guia, idx_banner_guia)
        self.assertLess(idx_article_guia, idx_manual_guia)
        self.assertIn("Origem &amp; Propósito · Metodologia PRISMA", html)
        self.assertIn('id="guia-carta-editorial-titulo"', html)

        # Título, relato de origem familiar sem nome de terceiros e assinatura nominal nas duas superfícies + 5 abas canônicas intactas
        self.assertGreaterEqual(html.count(titulo_carta), 2)
        self.assertGreaterEqual(html.count("meu irmão, estudante de Engenharia Civil"), 2)
        self.assertGreaterEqual(html.count("— Guy Leite Junior"), 2)
        self.assertIn("Guy Leite Junior", html)
        abas_html = re.findall(r'<section\s+id="(tab-[a-z0-9-]+)"', html)
        self.assertEqual(len(abas_html), 5)

        # 3. Regras CSS Apple HIG v3.0 (.editorial-origin-summary >= 44px e .editorial-origin-card 74ch)
        bloco_summary = css.split(".editorial-origin-summary {", 1)[1].split("}", 1)[0]
        self.assertIn("min-height: 44px;", bloco_summary)
        self.assertIn("display: flex;", bloco_summary)
        self.assertIn("align-items: center;", bloco_summary)
        self.assertIn(".editorial-origin-card", css)
        self.assertIn("max-width: 74ch;", css)

        # 4. Zero emojis literais, zero JS inline, zero violações Clean-Room IP e zero vazamento privado
        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        self.assertEqual(emoji_re.findall(html), [])
        for inline_proibido in ("onclick=", "onsubmit=", "onchange="):
            self.assertNotIn(inline_proibido, html.lower())

        raiz_repo = Path(__file__).resolve().parent.parent
        scripts_dir = raiz_repo / "scripts"
        if (scripts_dir / "sdd_cli.py").is_file() and (scripts_dir / "exportar_github_limpo.py").is_file():
            if str(scripts_dir) not in sys.path:
                sys.path.insert(0, str(scripts_dir))
            import exportar_github_limpo
            import sdd_cli

            self.assertEqual(sdd_cli.auditar_blindagem_ip_clean_room(raiz_repo), [])
            self.assertEqual(exportar_github_limpo.auditar_vazamento_privado(raiz_repo), [])
        else:
            # Execução standalone no snapshot público exportado (onde scripts/ é excluído por design)
            self.assertNotIn("AG Midnight", html)

    def test_14_saneamento_e2e_mobile_pdf_zero_emoji_e_anti_referenceerror(self) -> None:
        """IMP-018b (@SCN-032): saneamento E2E BUG-01..BUG-19 (PDF gregas/NFKD/zero gabarito prematuro, Mobile 390x844, zero-emoji .py/.js/.html)."""
        import re
        from pypdf import PdfReader  # type: ignore
        from rotinas.banco_dados import criar_disciplina
        from rotinas.exportador_pdf import _sanitizar_winansi, gerar_nome_arquivo_pdf

        raiz_repo = Path(__file__).resolve().parent.parent

        # 1. BUG-08 & BUG-10: tabela completa de símbolos de Engenharia + nome de arquivo PDF via NFKD
        amostra_simbolos = "δ Δ τ φ γ ρ θ ε λ π μ σ ω ∑ ∫ √ ≤ ≥ ≠ ± × ·"
        conv = _sanitizar_winansi(amostra_simbolos)
        for esperado in (
            "delta", "Delta", "tau", "phi", "gamma", "rho", "theta", "epsilon",
            "lambda", "pi", "mu", "sigma", "omega", "Soma", "Integral", "sqrt",
            "<=", ">=", "!=", "+/-", "x", ".",
        ):
            self.assertIn(esperado, conv)
        nome_pdf = gerar_nome_arquivo_pdf("Flexão Simples & Torção em Vigas")
        self.assertEqual(nome_pdf, "Prancheta_Civil_Flexao_Simples_Torcao_em_Vigas.pdf")
        self.assertNotIn("Flex_o", nome_pdf)

        # 2. BUG-09, BUG-10 & BUG-14: upload sem título (ignorando 'PRISMA'), cabeçalho com período real e zero gabarito prematuro
        disc_p5 = criar_disciplina(
            nome="Concreto Armado I (E2E P5)",
            semestre="5º Semestre",
            eixo="Estruturas",
            pct_teoria=35,
            cor="#2563EB",
            periodo_codigo="P5",
        )
        texto_viga = (
            "PRISMA\n"
            "Dimensionamento à Flexão Simples no Domínio 3 (ABNT NBR 6118)\n"
            "Em vigas retangulares de concreto armado com fck = 30 MPa, largura bw = 20 cm e altura útil d = 45 cm, "
            "a linha neutra x/d <= 0,45 garante aviso dúctil por escoamento da armadura tracionada As antes do "
            "esmagamento do concreto comprimido (epsilon_cu = 3,5 por mil). Equação: Md = 0,68 * bw * x * fcd * (d - 0,4 * x)."
        )
        st_up, _, body_up = self._requisicao_http(
            "POST",
            "/api/antipdf/processar",
            corpo=json.dumps(
                {
                    "disciplina_id": disc_p5["id"],
                    "titulo": "",
                    "arquivo_nome": "Flexão_Simples_Domínio3.txt",
                    "arquivo_base64": base64.b64encode(texto_viga.encode("utf-8")).decode("ascii"),
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_up, 201)
        estudo_criado = json.loads(body_up.decode("utf-8"))["resumo"]
        resumo_id = estudo_criado["id"]
        self.assertNotEqual(estudo_criado["titulo"].upper(), "PRISMA")
        self.assertIn("Flexão", estudo_criado["titulo"])

        # Exporta PDF com Domínio 0% (nenhuma estação concluída): proibido vazar 'Gabarito Comentado:'
        st_pdf0, hdr_pdf0, bytes_pdf0 = self._requisicao_http("GET", f"/api/antipdf/exportar-pdf/{resumo_id}")
        self.assertEqual(st_pdf0, 200)
        self.assertIn("Flexao_Simples", hdr_pdf0.get("content-disposition", ""))
        leitor0 = PdfReader(io.BytesIO(bytes_pdf0))
        texto_pdf0 = "\n".join((p.extract_text() or "") for p in leitor0.pages)
        self.assertNotIn("3o ANO", texto_pdf0)
        self.assertIn("P5", texto_pdf0)
        self.assertIn("MEMORIAL SOCRATICO DO ESTUDANTE", texto_pdf0)
        self.assertIn("TRAVA PRE-CALCULO PRISMA", texto_pdf0)
        self.assertNotIn("Gabarito Comentado:", texto_pdf0)

        # Conclui apenas a Estação 1 (índice 0) com nota 100 e reexporta: libera gabarito só da Estação 1
        self._requisicao_http(
            "POST",
            "/api/prisma/interagir-fase",
            corpo=json.dumps(
                {
                    "resumo_id": resumo_id,
                    "etapa": "leitura",
                    "texto_aluno": "Dados: fck = 30 MPa, bw = 0,20 m, d = 0,45 m (convertidos para m e MPa no SI), verificação no Domínio 3 da NBR 6118.",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self._requisicao_http(
            "POST",
            "/api/prisma/interagir-fase",
            corpo=json.dumps(
                {
                    "resumo_id": resumo_id,
                    "etapa": "modelagem",
                    "texto_aluno": "Equilíbrio de forças normais Rcc = Rst e momento resistente Md proporcional ao braço de alavanca z = d - 0,4x; se d dobrar, a capacidade resistente cresce de forma quadrática.",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        st_av, _, body_av = self._requisicao_http(
            "POST",
            "/api/prisma/interagir-fase",
            corpo=json.dumps(
                {
                    "resumo_id": resumo_id,
                    "etapa": "output_estacao",
                    "estacao_idx": 0,
                    "avaliacao_aluno": 100,
                    "texto_aluno": "Convertendo bw = 0,20 m e d = 0,45 m no SI, porque x/d <= 0,45 no Domínio 3 da NBR 6118 garante escoamento dúctil do aço antes da ruptura do concreto, obtemos Md coerente em kN.m.",
                    "checks_pre_saida": [True, True, True],
                    "tempo_reflexao_seg": 15.0,
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_av, 200)
        self.assertTrue(json.loads(body_av.decode("utf-8")).get("aprovado_fet"))

        st_pdf1, _, bytes_pdf1 = self._requisicao_http("GET", f"/api/antipdf/exportar-pdf/{resumo_id}")
        self.assertEqual(st_pdf1, 200)
        leitor1 = PdfReader(io.BytesIO(bytes_pdf1))
        texto_pdf1 = "\n".join((p.extract_text() or "") for p in leitor1.pages)
        self.assertEqual(texto_pdf1.count("Gabarito Comentado:"), 1)
        self.assertGreaterEqual(texto_pdf1.count("TRAVA PRE-CALCULO PRISMA"), 1)

        # 3. BUG-15: zero emojis pictóricos (\U0001F300-\U0001FAFF) em app.py, rotinas/**/*.py e interface/
        emoji_pic_re = re.compile(r"[\U0001F300-\U0001FAFF]")
        alvos_zero_emoji = [
            raiz_repo / "app.py",
            raiz_repo / "interface" / "index.html",
            raiz_repo / "interface" / "script.js",
            *sorted((raiz_repo / "rotinas").rglob("*.py")),
        ]
        for arq in alvos_zero_emoji:
            achados = emoji_pic_re.findall(arq.read_text(encoding="utf-8"))
            self.assertEqual(achados, [], f"Emoji pictórico proibido encontrado em {arq.name}: {achados}")

        # 4. BUG-01..07 & BUG-11..13: invariantes Mobile 390x844, HITL, Anti-Chute A..E e anti-ReferenceError
        html = (raiz_repo / "interface" / "index.html").read_text(encoding="utf-8")
        css = (raiz_repo / "interface" / "style.css").read_text(encoding="utf-8")
        js = (raiz_repo / "interface" / "script.js").read_text(encoding="utf-8")

        for id_obrig in (
            'id="btn-mobile-toggle-fonte"',
            'id="estudio-avisos-hitl-box"',
            'id="quiz-alternativas-bar"',
            'id="reader-acoes-secundarias"',
            'id="btn-fechar-theme-popover"',
        ):
            self.assertIn(id_obrig, html)
        self.assertIn("<span>Biblioteca</span>", html)
        self.assertNotIn("← Biblioteca", html)
        self.assertIn("bottom: calc(78px", css)
        self.assertIn("@media (hover: none), (pointer: coarse)", css)
        self.assertIn("min-height: 44px;", css)
        self.assertIn("min-width: 44px;", css)
        self.assertNotIn("escapeHtml(", js)
        self.assertNotIn("renderizarJornadaPeriodos(", js)
        self.assertIn("buf.usadas", js)
        self.assertIn("buf.limite", js)

    def test_15_container_queries_boxes_kpis_tutor_prisma_e_carrossel_lousas(self) -> None:
        """IMP-018c (@SCN-033 / RN-040): Container Queries, contenção global de boxes, 3 KPIs clicáveis, Tutor PRISMA e Galeria Carrossel."""
        import re

        raiz_repo = Path(__file__).resolve().parent.parent
        html = (raiz_repo / "interface" / "index.html").read_text(encoding="utf-8")
        css = (raiz_repo / "interface" / "style.css").read_text(encoding="utf-8")
        js = (raiz_repo / "interface" / "script.js").read_text(encoding="utf-8")

        # 1. Container Queries no Estúdio (studio-stage) e Matérias (materias-stage) + Stepper sem recorte
        self.assertIn("container-name: studio-stage;", css)
        self.assertIn("@container studio-stage (max-width: 880px)", css)
        self.assertIn("container-name: materias-stage;", css)
        self.assertIn("@container materias-stage (max-width: 920px)", css)
        bloco_seg_full = css.split(".segmented-full {", 1)[1].split("}", 1)[0]
        self.assertIn("display: flex;", bloco_seg_full)
        self.assertIn("flex-wrap: wrap;", bloco_seg_full)
        bloco_step_btn = css.split(".step-btn {", 1)[1].split("}", 1)[0]
        self.assertIn("white-space: normal;", bloco_step_btn)

        # 2. Ações do Estúdio visíveis no Desktop + fim da seta dupla (< ← Biblioteca)
        self.assertIn("<span>Biblioteca</span>", html)
        self.assertNotIn("← Biblioteca", html)
        bloco_reader_actions = html.split('<div class="reader-actions">', 1)[1].split('<div class="reader-title-block">', 1)[0]
        idx_toggle_split = bloco_reader_actions.index('id="btn-toggle-fonte-split"')
        idx_details_sec = bloco_reader_actions.index('id="reader-acoes-secundarias"')
        self.assertLess(idx_toggle_split, idx_details_sec)
        bloco_sec_summary = css.split(".reader-secondary-summary {", 1)[1].split("}", 1)[0]
        self.assertNotIn("display: none", bloco_sec_summary)
        self.assertIn("min-height: 44px;", bloco_sec_summary)

        # 3. Contenção global de boxes (.subject-card, .library-card, .prisma-func-card) + #sidebar-data-curta
        for seletor in (".subject-card {", ".library-card {", ".prisma-func-card {"):
            trecho_box = css.split(seletor, 1)[1].split("}", 1)[0]
            self.assertIn("min-width: 0;", trecho_box)
        self.assertIn("minmax(290px, 1fr)", css)
        self.assertIn("overflow-wrap: anywhere;", css.split(".library-card-title {", 1)[1].split("}", 1)[0])
        self.assertIn("overflow-wrap: anywhere;", css.split(".prisma-func-name {", 1)[1].split("}", 1)[0])
        self.assertIn("text-overflow: ellipsis;", css.split(".sidebar-date-sub {", 1)[1].split("}", 1)[0])
        self.assertIn("${codPeriodo} · ${diaMes}", js)

        # 4. 3 KPIs do Hoje clicáveis (>= 44px)
        for kpi_id in ("kpi-card-horas", "kpi-card-pendencias", "kpi-card-maturidade"):
            self.assertRegex(html, rf'<button\s+type="button"\s+id="{kpi_id}"[^>]*hoje-kpi-clickable')
        self.assertIn("min-height: 44px;", css.split(".hoje-kpi-clickable {", 1)[1].split("}", 1)[0])
        self.assertIn('navegarParaVisaoV3("materias")', js)
        self.assertIn('navegarParaVisaoV3("cronograma")', js)
        self.assertIn("details.prisma-details-disclosure", js)

        # 5. Renomeação Clean-Room visível -> Tutor PRISMA preservando 100% dos IDs internos
        for rotulo_tutor in ("Tutor PRISMA", "Abrir Tutor PRISMA", "Testar Tutor", "<span>Tutor</span>"):
            self.assertIn(rotulo_tutor, html)
        self.assertNotIn("Mediador PRISMA", html)
        self.assertIn("Iniciar Estudo PRISMA", js)
        self.assertNotIn("Iniciar Estudo Mediado", js)
        for id_interno in (
            'id="mediador-drawer"',
            'id="btn-toggle-mediador"',
            'id="btn-hoje-abrir-mediador"',
            'id="mediador-settings-pane"',
            'id="btn-mediador-enviar"',
        ):
            self.assertIn(id_interno, html)
        self.assertIn("const estadoMediador =", js)
        self.assertIn("prancheta_mediador_prefs", js)

        # 6. Galeria Carrossel Animado de Lousas na Biblioteca (sem 6ª aba, >= 44px, prefers-reduced-motion)
        abas_html = re.findall(r'<section\s+id="(tab-[a-z0-9-]+)"', html)
        self.assertEqual(len(abas_html), 5)
        for id_carr in (
            'id="galeria-lousas-carrossel"',
            'id="carrossel-lousas-contador"',
            'id="carrossel-lousas-track"',
            'id="carrossel-lousas-dots"',
            'id="btn-carrossel-prev"',
            'id="btn-carrossel-next"',
            'id="btn-carrossel-autoplay"',
            'id="comando-ia-aviso-etapas"',
        ):
            self.assertIn(id_carr, html)
        self.assertIn("cubic-bezier(0.22, 1, 0.36, 1)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("data-carrossel-idx", js)
        self.assertIn("data-carrossel-abrir-id", js)
        self.assertIn("4500", js)

    def test_16_banco_horas_professor_ponte_versao_build_update_e_lightbox_lousas(self) -> None:
        """IMP-018d (@SCN-034 / RN-041): Banco de Horas reset, /api/health mínimo, sistema_build, update anti-SSRF e Lightbox."""
        from unittest.mock import patch

        raiz_repo = Path(__file__).resolve().parent.parent
        html = (raiz_repo / "interface" / "index.html").read_text(encoding="utf-8")
        css = (raiz_repo / "interface" / "style.css").read_text(encoding="utf-8")
        js = (raiz_repo / "interface" / "script.js").read_text(encoding="utf-8")

        # 1. /api/health permanece estritamente mínimo (RN-007: sem vazar build/versão em rota pública)
        st_h, _, body_h = self._requisicao_http("GET", "/api/health")
        self.assertEqual(st_h, 200)
        self.assertEqual(json.loads(body_h.decode("utf-8")), {"ok": True, "status": "healthy"})

        # 2. GET /api/estado expõe sistema_build offline
        st_est, _, body_est = self._requisicao_http("GET", "/api/estado")
        self.assertEqual(st_est, 200)
        dados_est = json.loads(body_est.decode("utf-8"))
        sb = dados_est.get("sistema_build") or {}
        self.assertEqual(sb.get("versao"), "3.0.0")
        self.assertTrue(len(str(sb.get("build") or "")) >= 5)
        self.assertIn(sb.get("modo_instalacao"), ("standalone", "vm"))
        self.assertEqual(sb.get("verificar_update_semanal"), "0")

        # 3. 401 sem sessão nas novas rotas quando PRANCHETA_REQUIRE_LOGIN=1
        req_ant = os.environ.get("PRANCHETA_REQUIRE_LOGIN")
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
        try:
            st_z_401, _, _ = self._requisicao_http(
                "POST",
                "/api/disciplinas/zerar-horas",
                corpo=json.dumps({"confirmar": True}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8765"},
            )
            self.assertEqual(st_z_401, 401)
            st_u_401, _, _ = self._requisicao_http(
                "POST",
                "/api/sistema/verificar-atualizacao",
                corpo=b"{}",
                headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8765"},
            )
            self.assertEqual(st_u_401, 401)
        finally:
            if req_ant is None:
                os.environ.pop("PRANCHETA_REQUIRE_LOGIN", None)
            else:
                os.environ["PRANCHETA_REQUIRE_LOGIN"] = req_ant

        # 4. POST /api/disciplinas/zerar-horas exige {"confirmar": true} (400 sem confirmação, 404 ID inválido, 200 válido)
        st_z_400, _, _ = self._requisicao_http(
            "POST",
            "/api/disciplinas/zerar-horas",
            corpo=json.dumps({"confirmar": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_z_400, 400)

        st_z_404, _, _ = self._requisicao_http(
            "POST",
            "/api/disciplinas/zerar-horas",
            corpo=json.dumps({"confirmar": True, "disciplina_id": 999999}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_z_404, 404)

        st_z_200, _, body_z200 = self._requisicao_http(
            "POST",
            "/api/disciplinas/zerar-horas",
            corpo=json.dumps({"confirmar": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_z_200, 200)
        self.assertEqual(json.loads(body_z200.decode("utf-8"))["escopo"], "todas")

        # 5. POST /api/sistema/verificar-atualizacao: nao_configurado, anti-SSRF (400) e mock version.json
        upd_ant = os.environ.pop("PRANCHETA_UPDATE_URL", None)
        try:
            st_nc, _, body_nc = self._requisicao_http(
                "POST",
                "/api/sistema/verificar-atualizacao",
                corpo=b"{}",
                headers={"Content-Type": "application/json"},
            )
            self.assertEqual(st_nc, 200)
            self.assertEqual(json.loads(body_nc.decode("utf-8"))["status"], "nao_configurado")

            for url_insegura in (
                "http://updates.example.org/version.json",
                "https://127.0.0.1/version.json",
                "https://10.0.0.8/version.json",
                "https://192.168.1.10/version.json",
                "https://localhost/version.json",
                "https://updates.example.org:8443/version.json",
            ):
                st_ssrf, _, _ = self._requisicao_http(
                    "POST",
                    "/api/sistema/verificar-atualizacao",
                    corpo=json.dumps({"url": url_insegura}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                self.assertEqual(st_ssrf, 400, f"Deveria bloquear URL insegura: {url_insegura}")

            class _FakeHTTPResp:
                def __init__(self, payload_bytes: bytes) -> None:
                    self._buf = io.BytesIO(payload_bytes)

                def read(self, n: int = -1) -> bytes:
                    return self._buf.read(n)

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb) -> bool:
                    return False

            remoto_novo = json.dumps(
                {
                    "version": "3.1.0",
                    "build": "abcdef1",
                    "download_url": "https://releases.example.org/prancheta-v3.1.0.zip",
                    "notes": "Banco de Horas e Lightbox de Lousas",
                }
            ).encode("utf-8")
            with patch("urllib.request.urlopen", return_value=_FakeHTTPResp(remoto_novo)):
                st_disp, _, body_disp = self._requisicao_http(
                    "POST",
                    "/api/sistema/verificar-atualizacao",
                    corpo=json.dumps({"url": "https://releases.example.org/version.json"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
            self.assertEqual(st_disp, 200)
            resp_disp = json.loads(body_disp.decode("utf-8"))
            self.assertEqual(resp_disp["status"], "disponivel")
            self.assertEqual(resp_disp["versao_remota"], "3.1.0")
            self.assertEqual(resp_disp["url_download"], "https://releases.example.org/prancheta-v3.1.0.zip")

            remoto_igual = json.dumps(
                {
                    "version": sb["versao"],
                    "build": sb["build"],
                }
            ).encode("utf-8")
            with patch("urllib.request.urlopen", return_value=_FakeHTTPResp(remoto_igual)):
                st_at, _, body_at = self._requisicao_http(
                    "POST",
                    "/api/sistema/verificar-atualizacao",
                    corpo=json.dumps({"url": "https://releases.example.org/version.json"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
            self.assertEqual(st_at, 200)
            self.assertEqual(json.loads(body_at.decode("utf-8"))["status"], "atualizado")
        finally:
            if upd_ant is not None:
                os.environ["PRANCHETA_UPDATE_URL"] = upd_ant

        # 6. Persistência de verificar_update_semanal em POST /api/configuracoes sem apagar email_aluno
        st_cfg, _, body_cfg = self._requisicao_http(
            "POST",
            "/api/configuracoes",
            corpo=json.dumps({"verificar_update_semanal": "1"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_cfg, 200)
        self.assertEqual(json.loads(body_cfg.decode("utf-8"))["prefs_update"]["verificar_update_semanal"], "1")

        # 7. Elementos DOM, CSS e JS de Banco de Horas, Professor/Ponte, Versão+Build e Lightbox 100%-300%
        for id_obrig in (
            'id="modal-banco-horas"',
            'id="btn-materias-banco-horas"',
            'id="btn-zerar-todas-horas"',
            'id="disc-professor-nome"',
            'id="disc-professor-email"',
            'id="ponte-humana-destinatario"',
            'id="btn-ph-email"',
            'id="badge-versao-build"',
            'id="btn-verificar-update"',
            'id="update-check-status"',
            'id="toggle-update-semanal"',
            'id="modal-lightbox-lousa"',
            'id="lightbox-lousa-stage"',
            'id="btn-lightbox-zoom-out"',
            'id="btn-lightbox-zoom-reset"',
            'id="btn-lightbox-zoom-in"',
            'id="btn-lightbox-prev"',
            'id="btn-lightbox-next"',
            'id="btn-lightbox-abrir-estudo"',
            'id="btn-lightbox-excluir"',
            'id="btn-lightbox-fechar"',
        ):
            self.assertIn(id_obrig, html)
        self.assertIn(".lightbox-lousa-stage", css)
        self.assertIn(".banco-horas-modal", css)
        self.assertIn("data-carrossel-ampliar-id", js)
        self.assertIn("data-carrossel-excluir-id", js)
        self.assertIn("edit-disc-professor-nome", js)
        self.assertIn("edit-disc-professor-email", js)
        self.assertIn("mailto:", js)

    def test_17_ponte_humana_v2_duvida_editavel_atalho_materias_ra_turma_e_portal_url(self) -> None:
        """@SCN-035 (IMP-018e / RN-042): Ponte Humana v2, rota ponte-humana-materia (200/400/404/401), anti-vazamento PRANCHETA_PORTAL_URL e UI editável."""
        import re
        import subprocess
        from app import _obter_portal_url
        from rotinas.autenticacao import criar_ou_atualizar_usuario

        raiz = Path(__file__).resolve().parent.parent
        html = (raiz / "interface" / "index.html").read_text(encoding="utf-8")
        css = (raiz / "interface" / "style.css").read_text(encoding="utf-8")
        js = (raiz / "interface" / "script.js").read_text(encoding="utf-8")

        # 1. GET /api/prisma/ponte-humana-materia/<id>: 400 inválido, 404 inexistente, 200 válido e 401 sem login
        st_400, _, _ = self._requisicao_http("GET", "/api/prisma/ponte-humana-materia/abc")
        self.assertEqual(st_400, 400)

        st_404, _, _ = self._requisicao_http("GET", "/api/prisma/ponte-humana-materia/999999")
        self.assertEqual(st_404, 404)

        _, _, body_est0 = self._requisicao_http("GET", "/api/estado")
        est0 = json.loads(body_est0.decode("utf-8"))
        did0 = int(est0["disciplinas"][0]["id"])
        st_200, _, body_pm = self._requisicao_http("GET", f"/api/prisma/ponte-humana-materia/{did0}")
        self.assertEqual(st_200, 200)
        pm_json = json.loads(body_pm.decode("utf-8"))
        self.assertTrue(pm_json["ok"])
        self.assertIn("bloco_base", pm_json)
        self.assertIn("bloco_identificacao", pm_json)
        self.assertIn("bloco_convite", pm_json)

        req_login_prev = os.environ.get("PRANCHETA_REQUIRE_LOGIN")
        try:
            criar_ou_atualizar_usuario("aluno_ph_gate", "SenhaForte#2026")
            os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
            st_401, _, _ = self._requisicao_http("GET", f"/api/prisma/ponte-humana-materia/{did0}")
            self.assertEqual(st_401, 401)
        finally:
            if req_login_prev is None:
                os.environ.pop("PRANCHETA_REQUIRE_LOGIN", None)
            else:
                os.environ["PRANCHETA_REQUIRE_LOGIN"] = req_login_prev

        # 2. _obter_portal_url() rejeita domínios curingas de IP, IPs privados/loopback e HTTP; /api/health nunca vaza portal_publico_url
        portal_prev = os.environ.pop("PRANCHETA_PORTAL_URL", None)
        try:
            self.assertEqual(_obter_portal_url(), "")
            dominio_curinga = "https://app.198-51-100-10." + "sslip" + ".io"
            for url_bloqueada in (
                dominio_curinga,
                "https://" + "sslip" + ".io/portal",
                "http://prancheta.example.edu/boas-vindas",
                "https://127.0.0.1/boas-vindas",
                "https://10.0.0.5/boas-vindas",
                "https://192.168.0.10/boas-vindas",
                "https://localhost/boas-vindas",
                "https://prancheta.example.edu:8443/boas-vindas",
            ):
                os.environ["PRANCHETA_PORTAL_URL"] = url_bloqueada
                self.assertEqual(_obter_portal_url(), "", f"Deveria rejeitar PRANCHETA_PORTAL_URL insegura/privada: {url_bloqueada}")

            os.environ["PRANCHETA_PORTAL_URL"] = "https://prancheta.example.edu/boas-vindas"
            self.assertEqual(_obter_portal_url(), "https://prancheta.example.edu/boas-vindas")

            _, _, body_health = self._requisicao_http("GET", "/api/health")
            health_json = json.loads(body_health.decode("utf-8"))
            self.assertNotIn("portal_publico_url", health_json)

            _, _, body_est1 = self._requisicao_http("GET", "/api/estado")
            est1 = json.loads(body_est1.decode("utf-8"))
            self.assertEqual(est1["portal_publico_url"], "https://prancheta.example.edu/boas-vindas")
        finally:
            if portal_prev is None:
                os.environ.pop("PRANCHETA_PORTAL_URL", None)
            else:
                os.environ["PRANCHETA_PORTAL_URL"] = portal_prev

        # 3. DOM, CSS, JS e sintaxe JSC de Ponte Humana v2 + RA/Turma
        for marcador_html in (
            'id="ponte-humana-duvida-input"',
            'id="chk-ph-identificacao"',
            'id="chk-ph-convite-docente"',
            'id="ponte-humana-texto"',
            'id="perfil-ra-turma-aluno"',
        ):
            self.assertIn(marcador_html, html)

        m_ta_ph = re.search(r'<textarea[^>]*id="ponte-humana-texto"[^>]*>', html)
        self.assertIsNotNone(m_ta_ph)
        assert m_ta_ph is not None
        self.assertNotIn("readonly", m_ta_ph.group(0).lower())

        self.assertIn(".ponte-humana-check-row", css)
        self.assertIn('data-action="ponte-humana-materia"', js)
        self.assertIn("/api/prisma/ponte-humana-materia/", js)
        self.assertIn("recomporTextoPonteHumanaUI", js)
        self.assertIn("prancheta_ph_convite_docente", js)

        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if jsc_bin.is_file():
            js_path_esc = str(raiz / "interface" / "script.js").replace("\\", "\\\\").replace("'", "\\'")
            proc_jsc = subprocess.run(
                [str(jsc_bin), "-e", f"new Function(readFile('{js_path_esc}'));"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_jsc.returncode, 0, f"Erro de sintaxe JS em script.js: {proc_jsc.stderr or proc_jsc.stdout}")

    def test_18_delta_merge_v31_pwa_mobile_offline_virada_raiox_e_loopback_estrito(self) -> None:
        """@SCN-036 (IMP-019 / RN-043): rotas Sync v3.1/Virada/Raio-X (200/401), bind 127.0.0.1 estrito, PWA portal/mobile/ e .btn-link-inline 44px."""
        import re
        import subprocess
        from rotinas.autenticacao import criar_ou_atualizar_usuario

        raiz = Path(__file__).resolve().parent.parent
        app_py = (raiz / "app.py").read_text(encoding="utf-8")
        html = (raiz / "interface" / "index.html").read_text(encoding="utf-8")
        css = (raiz / "interface" / "style.css").read_text(encoding="utf-8")

        # 1. Bind loopback 127.0.0.1 estrito em app.py (PROIBIDO abrir servidor em 0.0.0.0 na LAN)
        self.assertIn('BoundedThreadingHTTPServer(("127.0.0.1", porta)', app_py)
        self.assertNotIn('BoundedThreadingHTTPServer(("0.0.0.0"', app_py)
        self.assertNotIn("ThreadingHTTPServer(('0.0.0.0'", app_py)

        # 2. Portão 401 sem sessão nas 4 novas rotas autenticadas quando PRANCHETA_REQUIRE_LOGIN=1
        req_login_prev = os.environ.get("PRANCHETA_REQUIRE_LOGIN")
        try:
            criar_ou_atualizar_usuario("aluno_imp019_gate", "SenhaForte#2026")
            os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
            for metodo, rota_p, corpo_p in (
                ("GET", "/api/sync/exportar", b""),
                ("GET", "/api/disciplinas/grafo-prerequisitos", b""),
                ("POST", "/api/sync/mesclar", b"{}"),
                ("POST", "/api/disciplinas/virada-semestre", b'{"confirmar":true,"proximo_periodo":"P6"}'),
            ):
                hdrs_p = {"Content-Type": "application/json"} if metodo == "POST" else None
                st_401, _, _ = self._requisicao_http(metodo, rota_p, corpo=corpo_p, headers=hdrs_p)
                self.assertEqual(st_401, 401, f"Esperado 401 sem login em {metodo} {rota_p}")
        finally:
            if req_login_prev is None:
                os.environ.pop("PRANCHETA_REQUIRE_LOGIN", None)
            else:
                os.environ["PRANCHETA_REQUIRE_LOGIN"] = req_login_prev

        # 3. Roundtrip HTTP local GET /api/sync/exportar -> POST /api/sync/mesclar
        st_exp, hdrs_exp, body_exp = self._requisicao_http("GET", "/api/sync/exportar")
        self.assertEqual(st_exp, 200)
        self.assertIn(".prancheta-sync.json", hdrs_exp.get("content-disposition", ""))
        pacote_v31 = json.loads(body_exp.decode("utf-8"))
        self.assertEqual(pacote_v31["versao_schema"], "3.1")
        self.assertIn("tombstones", pacote_v31)

        st_mes, _, body_mes = self._requisicao_http(
            "POST",
            "/api/sync/mesclar",
            corpo=json.dumps({"pacote": pacote_v31}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st_mes, 200)
        resp_mes = json.loads(body_mes.decode("utf-8"))
        self.assertTrue(resp_mes["ok"])
        self.assertIn("pacote_atualizado", resp_mes)

        # 4. Auditoria integral do Caderno Móvel Offline (portal/mobile/*): 0 /api/, 0 JS inline, 0 emojis e JSC válido
        dir_mob = raiz / "portal" / "mobile"
        arqs_mob = ("index.html", "style.css", "app.js", "manifest.json", "sw.js")
        re_emoji = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        for nome_m in arqs_mob:
            arq_m = dir_mob / nome_m
            self.assertTrue(arq_m.is_file() and arq_m.stat().st_size > 0, f"Ausente ou vazio: portal/mobile/{nome_m}")
            txt_m = arq_m.read_text(encoding="utf-8")
            self.assertNotIn("/api/", txt_m, f"Chamada remota /api/ proibida em portal/mobile/{nome_m}")
            self.assertEqual(re_emoji.findall(txt_m), [], f"Emoji detectado em portal/mobile/{nome_m}")

        mob_html = (dir_mob / "index.html").read_text(encoding="utf-8")
        mob_js = (dir_mob / "app.js").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"\bon(?:click|submit|change|input|keyup|keydown)\s*=", mob_html, re.IGNORECASE)
        )
        self.assertIn('capture="environment"', mob_html)
        self.assertIn("prancheta_local_v31", mob_js)
        self.assertIn("navigator.storage.persist", mob_js)
        self.assertIn("serviceWorker.register", mob_js)

        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if jsc_bin.is_file():
            for js_alvo in (
                raiz / "interface" / "script.js",
                dir_mob / "app.js",
                dir_mob / "sw.js",
            ):
                esc = str(js_alvo).replace("\\", "\\\\").replace("'", "\\'")
                proc_j = subprocess.run(
                    [str(jsc_bin), "-e", f"new Function(readFile('{esc}'));"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc_j.returncode, 0, f"Erro JSC em {js_alvo.name}: {proc_j.stderr or proc_j.stdout}")

        # 5. UI principal: modais IMP-019 e .btn-link-inline >= 44px em @media (max-width: 900px)
        for id_ui in (
            'id="modal-sync-offline"',
            'id="btn-conta-sync-offline"',
            'id="btn-sync-exportar-pacote"',
            'id="input-sync-importar"',
            'id="btn-sync-importar-pacote"',
            'id="sync-resultado-box"',
            'id="btn-abrir-virada-semestre"',
            'id="modal-virada-semestre"',
            'id="btn-abrir-raiox-prereq"',
            'id="modal-raiox-prereq"',
        ):
            self.assertIn(id_ui, html)

        bloco_mobile_css = css.split("@media (max-width: 900px)", 1)[-1]
        self.assertIn(".btn-link-inline", bloco_mobile_css)
        self.assertIn("min-height: 44px;", bloco_mobile_css)

    def test_19_pacote_juridico_portal_boas_vindas_manual_pdf_e_aviso_autonomia_local(self) -> None:
        """@SCN-037 (IMP-020 / RN-044): Required Notice PolyForm, CONFEA/CREA/ABNT, portal/* sem JS inline/emoji, fix P3 mobile e invariantes."""
        import re
        import subprocess
        from rotinas.banco_dados import obter_conexao

        raiz = Path(__file__).resolve().parent.parent
        required_notice = (
            "Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 "
            "(Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0)."
        )

        # 1. Required Notice literal em app.py, interface/index.html, portal/index.html, README.md e LICENSE
        for rel_notice in ("app.py", "interface/index.html", "portal/index.html", "README.md", "LICENSE"):
            conteudo_n = (raiz / rel_notice).read_text(encoding="utf-8")
            self.assertIn(required_notice, conteudo_n, f"Required Notice ausente em {rel_notice}")

        # 2. Disclaimer CONFEA/CREA (Lei 5.194/1966) & ABNT + Termo de Autonomia Local
        for rel_legal in ("LICENSE", "README.md", "portal/index.html"):
            txt_l = (raiz / rel_legal).read_text(encoding="utf-8")
            self.assertIn("5.194/1966", txt_l, f"Lei 5.194/1966 ausente em {rel_legal}")
            self.assertIn("CONFEA/CREA", txt_l, f"CONFEA/CREA ausente em {rel_legal}")
            self.assertIn("ABNT", txt_l, f"ABNT ausente em {rel_legal}")

        readme_txt = (raiz / "README.md").read_text(encoding="utf-8")
        self.assertIn("Código Público Gratuito sob Licença Educacional Não-Comercial", readme_txt)
        for plat_termo in ("Windows 10 / 11", "macOS", "Linux", "Android", "iPhone", "SmartScreen", "Gatekeeper"):
            self.assertIn(plat_termo, readme_txt)
        self.assertNotIn("idea" + "pad", readme_txt.lower())
        self.assertNotIn("sdd_cli.py", readme_txt)

        # 3. Higienização de templates deploy/vm preservando 100% das diretivas systemd
        svc_txt = (raiz / "deploy" / "vm" / "prancheta-civil.service").read_text(encoding="utf-8")
        roteiro_txt = (raiz / "deploy" / "vm" / "ROTEIRO_VM_E_ENCERRAMENTO.md").read_text(encoding="utf-8")
        for diretiva_systemd in (
            "User=prancheta",
            "WorkingDirectory=/opt/prancheta-civil",
            'Environment="PORTA_APP=8765"',
            "ProtectSystem=strict",
            "NoNewPrivileges=yes",
            "MemoryMax=1536M",
        ):
            self.assertIn(diretiva_systemd, svc_txt)
        for doc_vm in (svc_txt, roteiro_txt):
            self.assertIsNone(re.search(r"\bclau" + r"de\b", doc_vm, re.IGNORECASE))
            self.assertNotIn("ok " + "vermelho", doc_vm.lower())

        # 4. Portal Estático de Boas-Vindas (portal/index.html, portal/style.css, portal/versao.json) + fechamento P3 mobile
        portal_html = (raiz / "portal" / "index.html").read_text(encoding="utf-8")
        portal_css = (raiz / "portal" / "style.css").read_text(encoding="utf-8")
        portal_versao = json.loads((raiz / "portal" / "versao.json").read_text(encoding="utf-8"))
        self.assertEqual(portal_versao["version"], "3.0.0")
        self.assertIn(
            portal_versao["download_url"],
            ("", "https://github.com/betacam2/prancheta-civil/releases/latest"),
        )
        self.assertNotIn("sslip." + "io", json.dumps(portal_versao).lower())

        re_emoji = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        self.assertEqual(re_emoji.findall(portal_html), [])
        self.assertEqual(re_emoji.findall(portal_css), [])
        self.assertNotIn("<script", portal_html.lower())
        self.assertIsNone(
            re.search(r"\b(?:on(?:click|submit|change|input|load)|style)\s*=", portal_html, re.IGNORECASE)
        )
        for link_portal in (
            'href="./mobile/"',
            'href="./MANUAL_INSTALACAO.pdf"',
            'id="video-guia"',
            "https://youtu.be/vrJRwl-u-OE",
            "https://www.youtube-nocookie.com/embed/vrJRwl-u-OE?rel=0",
            "SmartScreen",
            "Gatekeeper",
            "IndexedDB",
            ".prancheta-sync.json",
        ):
            self.assertIn(link_portal, portal_html)
        self.assertIn("scroll-margin-top:", portal_css)
        self.assertIn(":root:has(#portal-theme-toggle:checked)", portal_css)

        bloco_portal_btn = portal_css.split(".portal-btn {", 1)[1].split("}", 1)[0]
        self.assertIn("min-height: 44px;", bloco_portal_btn)
        self.assertIn("min-width: 44px;", bloco_portal_btn)

        # P3 da IMP-019 fechado: zero style= inline em portal/mobile/app.js
        mob_app_js = (raiz / "portal" / "mobile" / "app.js").read_text(encoding="utf-8")
        mob_style_css = (raiz / "portal" / "mobile" / "style.css").read_text(encoding="utf-8")
        self.assertNotIn("style=", mob_app_js)
        self.assertIn("mob-field-spaced", mob_app_js)
        self.assertIn(".mob-field-spaced", mob_style_css)

        # 5. Aviso discreto dispensável de 1º acesso local na UI principal + invariantes estruturais 12 / 10 / 5
        ui_html = (raiz / "interface" / "index.html").read_text(encoding="utf-8")
        ui_css = (raiz / "interface" / "style.css").read_text(encoding="utf-8")
        ui_js = (raiz / "interface" / "script.js").read_text(encoding="utf-8")
        self.assertIn('id="banner-autonomia-local"', ui_html)
        self.assertIn('id="btn-dispensar-autonomia-local"', ui_html)
        bloco_autonomia_btn = ui_css.split(".local-autonomy-btn {", 1)[1].split("}", 1)[0]
        self.assertIn("min-height: 44px;", bloco_autonomia_btn)
        self.assertIn("min-width: 44px;", bloco_autonomia_btn)
        self.assertIn("prancheta_termo_autonomia_v30", ui_js)
        self.assertIn("inicializarBannerAutonomiaLocalUI", ui_js)

        modulos_rotinas = sorted(
            p.name for p in (raiz / "rotinas").glob("*.py") if p.name != "__init__.py"
        )
        self.assertEqual(len(modulos_rotinas), 10, f"Invariante rotinas_modules == 10 violada: {modulos_rotinas}")
        abas_ui = re.findall(r'<section\s+id="(tab-[a-z0-9-]+)"', ui_html)
        self.assertEqual(len(abas_ui), 5)

        conn_chk = obter_conexao()
        try:
            tabelas_sqlite = [
                r[0]
                for r in conn_chk.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
                ).fetchall()
            ]
        finally:
            conn_chk.close()
        self.assertEqual(len(tabelas_sqlite), 12)

        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if jsc_bin.is_file():
            for js_alvo in (
                raiz / "interface" / "script.js",
                raiz / "portal" / "mobile" / "app.js",
                raiz / "portal" / "mobile" / "sw.js",
            ):
                esc = str(js_alvo).replace("\\", "\\\\").replace("'", "\\'")
                proc_j = subprocess.run(
                    [str(jsc_bin), "-e", f"new Function(readFile('{esc}'));"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc_j.returncode, 0, f"Erro JSC em {js_alvo.name}: {proc_j.stderr or proc_j.stdout}")

    def test_20_estado_leve_zero_escrita_get_hidratacao_resumo_e_dead_code(self) -> None:
        """@SCN-039 (IMP-020c / RN-046): 0 escrita SQLite + 1 conexão em GET, /api/estado?leve=1 (-75%+), /api/antipdf/resumo/<id> e 0 dead code."""
        import ast
        import sqlite3
        import subprocess
        from unittest import mock

        from rotinas import agente_estudo as ag_mod
        from rotinas import banco_dados as bd_mod
        from rotinas.agente_estudo import processar_material_antipdf
        from rotinas.autenticacao import criar_ou_atualizar_usuario
        from rotinas.banco_dados import obter_conexao, salvar_resumo_antipdf

        raiz = Path(__file__).resolve().parent.parent

        # 1. Cria 10 estudos de ~20 KB cada + simula 1 estudo sem linhas em prisma_estacoes_estudo
        bloco_base = (
            "Dimensionamento geotécnico e estrutural (ABNT NBR 6118 / NBR 6122): "
            "q = 32,5 kN/m, L = 7,2 m, sigma_adm = 0,28 MPa, recalque diferencial controlado.\n"
        )
        texto_20kb = (bloco_base * ((20480 // len(bloco_base)) + 2))[:20480]
        self.assertEqual(len(texto_20kb), 20480)

        ids_criados = []
        for idx in range(10):
            est = processar_material_antipdf(
                texto=f"Estudo #{idx + 1}\n{texto_20kb}",
                disciplina_nome="Concreto Armado I",
                titulo=f"Memorial Viga #{idx + 1}",
            )
            salvo = salvar_resumo_antipdf(
                disciplina_id=1,
                titulo=f"Memorial Viga #{idx + 1}",
                origem_arquivo=f"memorial_{idx + 1}.txt",
                texto_original=texto_20kb,
                resultado_estudo=est,
            )
            ids_criados.append(int(salvo["id"]))

        id_alvo = ids_criados[0]
        conn_prep = obter_conexao()
        try:
            # Remove estações de 1 estudo para provar que GET devolve padrão em memória SEM fazer INSERT!
            conn_prep.execute("DELETE FROM prisma_estacoes_estudo WHERE resumo_id = ?;", (id_alvo,))
            conn_prep.commit()
        finally:
            conn_prep.close()

        # 2. Instrumenta SQLite com authorizer read-only estrito + contador de conexões e total_changes
        acoes_escrita_proibidas = {
            sqlite3.SQLITE_INSERT,
            sqlite3.SQLITE_UPDATE,
            sqlite3.SQLITE_DELETE,
            sqlite3.SQLITE_CREATE_TABLE,
            sqlite3.SQLITE_DROP_TABLE,
            sqlite3.SQLITE_ALTER_TABLE,
        }
        tentativas_escrita: list[tuple[int, str, str]] = []
        conexoes_por_chamada: list[int] = []
        changes_por_chamada: list[int] = []
        orig_obter_conexao = bd_mod.obter_conexao

        def _conexao_auditada_somente_leitura() -> sqlite3.Connection:
            c = orig_obter_conexao()

            def _auth(action: int, arg1: str | None, arg2: str | None, dbname: str | None, source: str | None) -> int:
                if action in acoes_escrita_proibidas:
                    tentativas_escrita.append((action, str(arg1), str(arg2)))
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK

            c.set_authorizer(_auth)
            conexoes_por_chamada.append(1)
            return c

        with mock.patch.object(bd_mod, "obter_conexao", side_effect=_conexao_auditada_somente_leitura):
            # 2a. GET /api/estado completo: 1 única conexão SQLite e 0 escritas
            conexoes_por_chamada.clear()
            st_full, _, raw_full = self._requisicao_http("GET", "/api/estado")
            self.assertEqual(st_full, 200)
            self.assertEqual(len(conexoes_por_chamada), 1, "GET /api/estado deve abrir exatamente 1 conexão SQLite")
            self.assertEqual(tentativas_escrita, [], f"Escrita indevida detectada em GET /api/estado: {tentativas_escrita}")

            # 2b. GET /api/estado?leve=1: 1 única conexão SQLite e 0 escritas
            conexoes_por_chamada.clear()
            st_leve, _, raw_leve = self._requisicao_http("GET", "/api/estado?leve=1")
            self.assertEqual(st_leve, 200)
            self.assertEqual(len(conexoes_por_chamada), 1, "GET /api/estado?leve=1 deve abrir exatamente 1 conexão SQLite")
            self.assertEqual(tentativas_escrita, [], f"Escrita indevida detectada em GET /api/estado?leve=1: {tentativas_escrita}")

            # 2c. GET /api/antipdf/resumo/<id>: 1 única conexão SQLite e 0 escritas
            conexoes_por_chamada.clear()
            st_res, _, raw_res = self._requisicao_http("GET", f"/api/antipdf/resumo/{id_alvo}")
            self.assertEqual(st_res, 200)
            self.assertEqual(len(conexoes_por_chamada), 1)
            self.assertEqual(tentativas_escrita, [])

        # Verifica no banco físico que o estudo sem estações continuou com 0 linhas persistidas após os 3 GETs
        conn_ver = obter_conexao()
        try:
            self.assertEqual(conn_ver.total_changes, 0)
            qtd_est_alvo = conn_ver.execute(
                "SELECT COUNT(*) FROM prisma_estacoes_estudo WHERE resumo_id = ?;",
                (id_alvo,),
            ).fetchone()[0]
            self.assertEqual(qtd_est_alvo, 0, "GET jamais pode gravar linhas retroativas em prisma_estacoes_estudo")
            changes_por_chamada.append(conn_ver.total_changes)
        finally:
            conn_ver.close()
        self.assertEqual(changes_por_chamada, [0])

        # 3. Redução >= 75% em /api/estado?leve=1 + eliminação de chaves brutas duplicadas
        self.assertLessEqual(
            len(raw_leve),
            int(0.25 * len(raw_full)),
            f"Esperada redução >= 75%: leve={len(raw_leve)} B vs full={len(raw_full)} B",
        )
        dados_full = json.loads(raw_full.decode("utf-8"))
        dados_leve = json.loads(raw_leve.decode("utf-8"))
        for cat_estatico in ("guia_glossario", "catalogo_ies", "periodos_jornada", "ferias_todos_ciclos", "exemplos"):
            self.assertIn(cat_estatico, dados_full)
            self.assertNotIn(cat_estatico, dados_leve)

        self.assertGreaterEqual(len(dados_full["resumos"]), 10)
        self.assertEqual(len(dados_full["resumos"]), len(dados_leve["resumos"]))
        for r_f in dados_full["resumos"]:
            self.assertIn("texto_original_trecho", r_f)
            self.assertIn("trilha_prisma", r_f)
            self.assertIn("fet_scores", r_f)
            self.assertNotIn("trilha_prisma_json", r_f)
            self.assertNotIn("fet_scores_json", r_f)
            self.assertEqual(len(r_f["estacoes_prisma"]), 3)

        ids_criados_set = set(ids_criados)
        for r_l in dados_leve["resumos"]:
            self.assertNotIn("texto_original_trecho", r_l)
            self.assertTrue(r_l.get("texto_original_omitido"))
            if int(r_l["id"]) in ids_criados_set:
                self.assertEqual(int(r_l.get("texto_original_chars", 0)), 20480)
            self.assertNotIn("trilha_prisma_json", r_l)
            self.assertNotIn("fet_scores_json", r_l)

        # 4. Hidratação sob demanda GET /api/antipdf/resumo/<id>: 200, 400, 404 e 401
        dados_res = json.loads(raw_res.decode("utf-8"))
        self.assertTrue(dados_res["ok"])
        self.assertEqual(dados_res["resumo"]["id"], id_alvo)
        self.assertEqual(dados_res["resumo"]["texto_original_trecho"], texto_20kb)
        self.assertEqual(len(dados_res["resumo"]["estacoes_prisma"]), 3)
        self.assertNotIn("trilha_prisma_json", dados_res["resumo"])
        self.assertNotIn("fet_scores_json", dados_res["resumo"])

        st_400, _, _ = self._requisicao_http("GET", "/api/antipdf/resumo/abc")
        self.assertEqual(st_400, 400)
        st_404, _, _ = self._requisicao_http("GET", "/api/antipdf/resumo/999999")
        self.assertEqual(st_404, 404)

        req_login_prev = os.environ.get("PRANCHETA_REQUIRE_LOGIN")
        try:
            criar_ou_atualizar_usuario("aluno_imp020c_gate", "SenhaForte#2026")
            os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
            st_401_res, _, _ = self._requisicao_http("GET", f"/api/antipdf/resumo/{id_alvo}")
            self.assertEqual(st_401_res, 401)
            st_401_leve, _, _ = self._requisicao_http("GET", "/api/estado?leve=1")
            self.assertEqual(st_401_leve, 401)
        finally:
            if req_login_prev is None:
                os.environ.pop("PRANCHETA_REQUIRE_LOGIN", None)
            else:
                os.environ["PRANCHETA_REQUIRE_LOGIN"] = req_login_prev

        # 5. Zero dead code / imports não usados / classes CSS órfãs + orçamento _sdd/03 + JSC 3 arquivos
        app_txt = (raiz / "app.py").read_text(encoding="utf-8")
        ag_txt = (raiz / "rotinas" / "agente_estudo.py").read_text(encoding="utf-8")
        mp_txt = (raiz / "rotinas" / "motor_prisma.py").read_text(encoding="utf-8")
        js_txt = (raiz / "interface" / "script.js").read_text(encoding="utf-8")
        css_txt = (raiz / "interface" / "style.css").read_text(encoding="utf-8")

        for texto_fonte in (app_txt, ag_txt, mp_txt, js_txt):
            self.assertNotIn("gerar_sugestao_prisma_tarefa", texto_fonte)
            self.assertNotIn("gerarRetornoMediadorHipotese", texto_fonte)

        imports_app = {
            al.asname or al.name
            for node in ast.walk(ast.parse(app_txt))
            if isinstance(node, ast.ImportFrom)
            for al in node.names
        }
        self.assertNotIn("salvar_periodo_ativo", imports_app)

        imports_ag = {
            al.asname or al.name
            for node in ast.walk(ast.parse(ag_txt))
            if isinstance(node, ast.ImportFrom)
            for al in node.names
        }
        self.assertNotIn("CATALOGO_ENGENHARIA_CIVIL", imports_ag)
        self.assertIs(getattr(ag_mod, "CATALOGO_ENGENHARIA_CIVIL"), ag_mod.CATALOGO_ENGENHARIA_3_ANO)

        for cls_orfa in (".brand-divider", ".brand-subtitle", ".perfil-save-row", ".task-item"):
            self.assertNotIn(cls_orfa, css_txt)

        self.assertIn("/api/estado?leve=1", js_txt)
        self.assertIn("/api/antipdf/resumo/", js_txt)
        self.assertIn("_cacheTextoOriginal", js_txt)
        self.assertIn("_abasSujas", js_txt)

        sdd03_path = raiz / "_sdd" / "03_DETECTIVE_RULES_ADRS.md"
        if sdd03_path.is_file():
            sdd03_txt = sdd03_path.read_text(encoding="utf-8")
            self.assertLessEqual(sdd03_path.stat().st_size, 20480)
            self.assertLessEqual(max(len(ln) for ln in sdd03_txt.splitlines()), 260)
            for idx_rn in range(1, 47):
                self.assertIn(f"RN-{idx_rn:03d}", sdd03_txt)
            for idx_adr in range(1, 10):
                self.assertIn(f"ADR-{idx_adr:03d}", sdd03_txt)

        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if jsc_bin.is_file():
            for js_alvo in (
                raiz / "interface" / "script.js",
                raiz / "portal" / "mobile" / "app.js",
                raiz / "portal" / "mobile" / "sw.js",
            ):
                esc = str(js_alvo).replace("\\", "\\\\").replace("'", "\\'")
                proc_j = subprocess.run(
                    [str(jsc_bin), "-e", f"new Function(readFile('{esc}'));"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc_j.returncode, 0, f"Erro JSC em {js_alvo.name}: {proc_j.stderr or proc_j.stdout}")


if __name__ == "__main__":
    unittest.main()
