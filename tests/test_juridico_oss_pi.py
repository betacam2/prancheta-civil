"""
SUÍTE ADVERSARIAL JURÍDICA OSS / PI / MARCAS / LGPD (`IMP-020b` — `@SCN-038` / `RN-045`)
=========================================================================================
Valida comportamental e estruturalmente todos os fechamentos do Parecer Jurídico pré-v3.0.0:
1. `P0-1` (LGPD Art. 7º, I): bloqueio real de envio SMTP sem opt-in (`aceita_retorno=False/0/"0"/None`)
   via HTTP real + persistência SQLite intacta, e disparo exclusivamente com `aceita_retorno=True`.
2. `P1-1` (`LICENSE`): `Required Notice:` do projeto no topo fora do corpo da PolyForm, linha 47
   *verbatim* (`Copyright Yoyodyne, Inc.`), links Legal Code `CC-BY-NC-ND-4.0` e separação híbrida `.py`.
3. `P1-2` (`CONTRIBUTING.md` & `CITATION.cff`): DCO 1.1, CLA Simplificado preservando dual-licensing
   futuro do titular, vedação a cursinhos/cópia literal ABNT e licença dual em YAML válido.
4. `P1-3` & `P2-4` (`THIRD_PARTY_NOTICES.md`): Cláusula de Não-Redistribuição de Binários/Wheels
   (FFmpeg `LGPL-2.1+`, GEOS `LGPL-2.1-only`, Clipper `BSL-1.0`, Baidu `PP-OCRv4`, `ThirdPartyNotices.txt`)
   + créditos aos Dados Abertos MEC/INEP (`Decreto nº 8.777/2016`) e `Resolução CNE/CES nº 2/2019`.
5. `P1-4` & `P2-3` (Marcas de Terceiros): zero `"Cupertino"` ou `"Apple HIG"` nas superfícies visíveis,
   rótulo `"Claro Clássico"` com chave retrocompatível `light-cupertino` e Nota de Marcas `LPI art. 132`.
6. `P1-5` & `P2-5` (`PRIVACY.md` & `portal/`): Seção 5 de delimitação de Controlador LGPD (`art. 4º, I`,
   `art. 5º, VI` e `art. 41`), links legais em `portal/index.html` e rodapé `#mob-legal-footer` em `portal/mobile/`.
"""

from __future__ import annotations

import html
from html.parser import HTMLParser
import http.client
import json
import os
from pathlib import Path
import re
import socket
import tempfile
import threading
import unittest
from unittest import mock

import yaml  # type: ignore

from app import MaestroRequisicoesHandler
from rotinas.banco_dados import (
    disparar_notificacao_coord_async,
    inicializar_banco,
    listar_sugestoes_melhoria,
)

RAIZ_REPO = Path(__file__).resolve().parent.parent


class _ExtratorTextoVisivelHTML(HTMLParser):
    """Extrai exclusivamente texto visível ao usuário final (ignorando comentários, <script> e <style>)."""

    def __init__(self) -> None:
        super().__init__()
        self._ignorar_profundidade = 0
        self.partes: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in ("script", "style"):
            self._ignorar_profundidade += 1
        for k, v in attrs:
            if k.lower() in ("title", "placeholder", "aria-label") and v:
                self.partes.append(v)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style") and self._ignorar_profundidade > 0:
            self._ignorar_profundidade -= 1

    def handle_data(self, data: str) -> None:
        if self._ignorar_profundidade == 0 and data.strip():
            self.partes.append(data.strip())

    def texto_completo(self) -> str:
        return "\n".join(self.partes)


def _extrair_texto_visivel_html(conteudo_html: str) -> str:
    parser = _ExtratorTextoVisivelHTML()
    parser.feed(conteudo_html)
    return parser.texto_completo()


class _FakeServer:
    server_port = 8765


class TestJuridicoOssPi(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="prancheta_juridico_")
        self._env_backup = {
            k: os.environ.get(k)
            for k in (
                "PRANCHETA_DADOS_DIR",
                "PRANCHETA_REQUIRE_LOGIN",
                "PRANCHETA_DENY_IFRAME",
                "PRANCHETA_NOTIFY_EMAIL",
                "PRANCHETA_SMTP_HOST",
                "PRANCHETA_SMTP_PORT",
                "PRANCHETA_SMTP_USER",
                "PRANCHETA_SMTP_PASS",
            )
        }
        os.environ["PRANCHETA_DADOS_DIR"] = self._tmpdir.name
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "0"
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"
        inicializar_banco()

    def tearDown(self) -> None:
        for k, v in self._env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmpdir.cleanup()

    def _req_json(self, metodo: str, rota: str, payload: dict | None = None) -> tuple[int, dict]:
        s_cli, s_srv = socket.socketpair()
        corpo = json.dumps(payload).encode("utf-8") if payload is not None else b""
        hdrs = {"Host": "127.0.0.1:8765", "Connection": "close"}
        if corpo:
            hdrs["Content-Length"] = str(len(corpo))
        if metodo == "POST":
            hdrs["Content-Type"] = "application/json"
            hdrs["Origin"] = "http://127.0.0.1:8765"

        linhas_req = [f"{metodo} {rota} HTTP/1.1"] + [f"{k}: {v}" for k, v in hdrs.items()]
        pacote_bytes = ("\r\n".join(linhas_req) + "\r\n\r\n").encode("utf-8") + corpo

        def _rodar() -> None:
            try:
                MaestroRequisicoesHandler(s_srv, ("127.0.0.1", 54321), _FakeServer())
            finally:
                try:
                    s_srv.close()
                except OSError:
                    pass

        th = threading.Thread(target=_rodar, daemon=True)
        th.start()
        try:
            s_cli.sendall(pacote_bytes)
            resp = http.client.HTTPResponse(s_cli, method=metodo)
            resp.begin()
            dados = json.loads(resp.read().decode("utf-8"))
            return resp.status, dados
        finally:
            try:
                s_cli.close()
            except OSError:
                pass
            th.join(timeout=3.0)

    def test_01_bloqueio_smtp_optin_real_sugestoes_p0_1(self) -> None:
        """@SCN-038 (P0-1 LGPD Art. 7º, I): 0 disparos SMTP em casos hostis sem opt-in; 1 disparo apenas com opt-in explícito."""
        os.environ["PRANCHETA_NOTIFY_EMAIL"] = "coord@instituicao.edu.br"
        os.environ["PRANCHETA_SMTP_HOST"] = "smtp.instituicao.edu.br"
        os.environ["PRANCHETA_SMTP_PORT"] = "587"

        enviadas: list[object] = []
        ev_smtp = threading.Event()

        class _FakeSMTP:
            def __init__(self, host: str, port: int, timeout: int = 8) -> None:
                self.host = host
                self.port = port

            def __enter__(self) -> "_FakeSMTP":
                return self

            def __exit__(self, *exc: object) -> bool:
                return False

            def ehlo(self) -> None:
                pass

            def starttls(self, context: object = None) -> None:
                pass

            def login(self, user: str, pwd: str) -> None:
                pass

            def send_message(self, msg: object) -> None:
                enviadas.append(msg)
                ev_smtp.set()

        with mock.patch("rotinas.banco_dados.smtplib.SMTP", _FakeSMTP):
            # Casos hostis de ausência/negação de opt-in (False, 0, "0", "", None, chave omitida)
            casos_sem_optin: list[dict[str, object]] = [
                {"aceita_retorno": False},
                {"aceita_retorno": 0},
                {"aceita_retorno": "0"},
                {"aceita_retorno": "nao"},
                {"aceita_retorno": ""},
                {},
            ]
            for idx, extra in enumerate(casos_sem_optin):
                payload = {
                    "categoria": "ideia_funcionalidade",
                    "impacto": "semanal",
                    "nome_aluno": "Estudante Sem OptIn",
                    "email_aluno": "privado@estudante.edu.br",
                    "instituicao_aluno": "UFMG",
                    "unidade_aluno": "Escola de Engenharia",
                    "relato": f"Sugestão estritamente local sem autorização de envio externo #{idx}.",
                    **extra,
                }
                st, resp = self._req_json("POST", "/api/sugestoes", payload)
                self.assertEqual(st, 201)
                self.assertEqual(resp["sugestao"]["aceita_retorno"], 0)

            # Chamada direta ao despachante com aceita_retorno falso/0 também retorna False imediatamente
            self.assertFalse(
                disparar_notificacao_coord_async(
                    "sugestao",
                    {"categoria": "elogio", "relato": "Teste direto sem opt-in.", "aceita_retorno": 0},
                )
            )
            self.assertFalse(
                disparar_notificacao_coord_async(
                    "sugestao",
                    {"categoria": "elogio", "relato": "Teste string zero sem opt-in.", "aceita_retorno": "0"},
                )
            )
            self.assertFalse(ev_smtp.wait(timeout=0.25))
            self.assertEqual(len(enviadas), 0, "Nenhum e-mail SMTP pode sair sem opt-in explícito LGPD!")

            # Persistência local intacta para todas as 6 sugestões sem opt-in
            salvas_local = listar_sugestoes_melhoria()
            self.assertEqual(len(salvas_local), 6)

            # Caso positivo: opt-in explícito aceita_retorno=True -> dispara exatamente 1 mensagem SMTP
            ev_smtp.clear()
            st_ok, resp_ok = self._req_json(
                "POST",
                "/api/sugestoes",
                {
                    "categoria": "conteudo_materia_nbr",
                    "impacto": "essencial_provas",
                    "nome_aluno": "Estudante Com OptIn",
                    "email_aluno": "optin@estudante.edu.br",
                    "relato": "Sugestão com autorização expressa para envio por e-mail à coordenação.",
                    "aceita_retorno": True,
                },
            )
            self.assertEqual(st_ok, 201)
            self.assertEqual(resp_ok["sugestao"]["aceita_retorno"], 1)
            self.assertTrue(ev_smtp.wait(timeout=3.0))
            self.assertEqual(len(enviadas), 1)

        # Rótulo de #sugestao-aceita-retorno na UI informa explicitamente o envio por e-mail à coordenação
        ui_html = (RAIZ_REPO / "interface" / "index.html").read_text(encoding="utf-8")
        m_chk = re.search(
            r'for="sugestao-aceita-retorno"[\s\S]{0,260}?<span>([\s\S]*?)</span>',
            ui_html,
        )
        self.assertIsNotNone(m_chk)
        assert m_chk is not None
        rotulo_chk = m_chk.group(1)
        self.assertIn("envio desta sugestão por e-mail", rotulo_chk)
        self.assertIn("LGPD", rotulo_chk)

    def test_02_license_polyform_verbatim_separacao_hibrida_e_legalcode_p1_1(self) -> None:
        """P1-1: Required Notice do projeto fora do corpo PolyForm, Yoyodyne verbatim na Parte I e links Legal Code CC."""
        lic = (RAIZ_REPO / "LICENSE").read_text(encoding="utf-8")
        marcador_parte_1 = "PARTE I — POLYFORM NONCOMMERCIAL LICENSE 1.0.0"
        marcador_parte_2 = "PARTE II — METODOLOGIA PRISMA, FICHAS E TEXTOS"
        self.assertIn(marcador_parte_1, lic)
        self.assertIn(marcador_parte_2, lic)

        cabecalho, resto = lic.split(marcador_parte_1, 1)
        corpo_polyform, parte_2_e_3 = resto.split(marcador_parte_2, 1)

        notice_projeto = (
            "Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 "
            "(Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0)."
        )
        self.assertIn(notice_projeto, cabecalho)
        self.assertNotIn(notice_projeto, corpo_polyform)
        self.assertIn("Required Notice: Copyright Yoyodyne, Inc. (http://example.com)", corpo_polyform)

        # Separação híbrida .py e links Legal Code PT/EN
        self.assertIn("rotinas/catalogos/*.py", cabecalho)
        self.assertIn("https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode.pt", parte_2_e_3)
        self.assertIn("https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode", parte_2_e_3)

    def test_03_contributing_dco_cla_dual_licensing_e_citation_dual_p1_2(self) -> None:
        """P1-2: DCO 1.1 + CLA Simplificado ao Titular (dual-licensing) em CONTRIBUTING.md e ambas as licenças em CITATION.cff."""
        contrib = (RAIZ_REPO / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for termo_obrig in (
            "DCO 1.1",
            "Signed-off-by:",
            "CLA Simplificado",
            "dual-licensing",
            "Guy Leite Junior",
            "cursinhos preparatórios privados",
            "ABNT NBR",
        ):
            self.assertIn(termo_obrig, contrib)
        # Não pode conter a redação antiga contraditória que misturava CC-BY-NC-ND-4.0 com "integrar, adaptar" sem CLA
        self.assertNotIn("integrar, adaptar e distribuir a contribuição dentro do ecossistema", contrib)

        cff_dados = yaml.safe_load((RAIZ_REPO / "CITATION.cff").read_text(encoding="utf-8"))
        self.assertIsInstance(cff_dados, dict)
        self.assertEqual(
            cff_dados.get("license"),
            ["PolyForm-Noncommercial-1.0.0", "CC-BY-NC-ND-4.0"],
        )

    def test_04_third_party_notices_clausula_wheels_lgpl_bsl_baidu_e_mec_p1_3_p2_4(self) -> None:
        """P1-3 & P2-4: Cláusula de não-redistribuição de wheels PyPI (FFmpeg/GEOS/Clipper/Baidu/ONNX) + créditos MEC/INEP."""
        notices = (RAIZ_REPO / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        self.assertNotIn("Zero LGPL", notices)
        self.assertNotIn("nenhuma dependência listada em `requirements.txt` utiliza licenças `GPL`, `AGPL` ou `LGPL`", notices)

        for termo_wheel_mec in (
            "Não-Redistribuição de Binários/Wheels",
            "FFmpeg",
            "LGPL-2.1+",
            "GEOS",
            "LGPL-2.1-only",
            "Clipper",
            "BSL-1.0",
            "Baidu, Inc.",
            "PaddleOCR",
            "PP-OCRv4",
            "ThirdPartyNotices.txt",
            "8.777",
            "Resolução CNE/CES nº 2",
        ):
            self.assertIn(termo_wheel_mec, notices, f"Aviso obrigatório ausente em THIRD_PARTY_NOTICES.md: {termo_wheel_mec}")

    def test_05_higienizacao_marcas_terceiros_zero_cupertino_e_apple_hig_p1_4_p2_3(self) -> None:
        """P1-4 & P2-3: zero 'Cupertino' ou 'Apple HIG' visíveis, rótulo 'Claro Clássico' (chave light-cupertino) e LPI art. 132."""
        marca_hig = "apple " + "hig"
        marca_cup = "cuper" + "tino"

        for rel_html in ("interface/index.html", "portal/mobile/index.html", "portal/index.html"):
            bruto = (RAIZ_REPO / rel_html).read_text(encoding="utf-8")
            visivel = _extrair_texto_visivel_html(bruto)
            self.assertNotIn(marca_hig, bruto.lower(), f"Marca '{marca_hig}' encontrada em {rel_html}")
            self.assertNotIn(marca_cup, visivel.lower(), f"Rótulo visível '{marca_cup}' encontrado em {rel_html}")

        readme = (RAIZ_REPO / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(marca_hig, readme.lower())
        self.assertNotIn(marca_cup, readme.lower())
        for termo_readme in ("9.279/1996", "art. 132", "8.777/2016", "Resolução CNE/CES nº 2/2019"):
            self.assertIn(termo_readme, readme)

        # Chave técnica light-cupertino preservada para retrocompatibilidade, mas com rótulo "Claro Clássico"
        ui_html = (RAIZ_REPO / "interface" / "index.html").read_text(encoding="utf-8")
        ui_js = (RAIZ_REPO / "interface" / "script.js").read_text(encoding="utf-8")
        mob_html = (RAIZ_REPO / "portal" / "mobile" / "index.html").read_text(encoding="utf-8")

        self.assertIn('data-set-theme="light-cupertino"', ui_html)
        self.assertIn("Claro Clássico", ui_html)
        self.assertIn('"light-cupertino": { rotulo: "Claro Clássico"', ui_js)
        self.assertNotIn(marca_hig, ui_js.lower())
        self.assertIn('data-mob-theme="light-cupertino">Claro Clássico<', mob_html)

    def test_06_privacy_controlador_lgpd_secao_5_e_rodape_legal_portais_p1_5_p2_5(self) -> None:
        """P1-5 & P2-5: Seção 5 Controlador LGPD em PRIVACY.md, links legais em portal/index.html e rodapé em portal/mobile/."""
        priv = (RAIZ_REPO / "PRIVACY.md").read_text(encoding="utf-8")
        for termo_lgpd in (
            "## 5. Delimitação de Agentes de Tratamento e Alocação de Controlador LGPD",
            "art. 4º, inciso I",
            "não figura como Controlador nem Operador",
            "art. 5º, inciso VI",
            "art. 41",
            "guarda e responsabilidade exclusiva do próprio estudante",
        ):
            self.assertIn(termo_lgpd, priv)

        portal_html = (RAIZ_REPO / "portal" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('href="../', portal_html, "Nenhum link do portal pode escapar de portal/ (404 no deploy --assets=portal)")
        mapa_docs_portal = {
            "LICENSE": "license.html",
            "PRIVACY.md": "privacy.html",
            "THIRD_PARTY_NOTICES.md": "third-party-notices.html",
        }
        re_emoji_doc = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        for doc_orig, doc_html in mapa_docs_portal.items():
            self.assertIn(f'href="./{doc_html}"', portal_html)
            arq_doc_portal = RAIZ_REPO / "portal" / doc_html
            self.assertTrue(arq_doc_portal.is_file(), f"Página legal do portal ausente: portal/{doc_html}")
            conteudo_html = arq_doc_portal.read_text(encoding="utf-8")
            self.assertNotIn("<script", conteudo_html.lower())
            self.assertNotIn("style=", conteudo_html.lower())
            self.assertEqual(re_emoji_doc.findall(conteudo_html), [])
            texto_raiz = (RAIZ_REPO / doc_orig).read_text(encoding="utf-8").strip()
            self.assertIn(texto_raiz[:180], html.unescape(conteudo_html))
            self.assertIn(texto_raiz[-180:], html.unescape(conteudo_html))

        mob_html = (RAIZ_REPO / "portal" / "mobile" / "index.html").read_text(encoding="utf-8")
        mob_css = (RAIZ_REPO / "portal" / "mobile" / "style.css").read_text(encoding="utf-8")
        self.assertIn('id="mob-legal-footer"', mob_html)
        self.assertIn(".mob-legal-footer", mob_css)
        for termo_mob in ("5.194/1966", "6.496/1977", "CONFEA/CREA", "ABNT", "art. 132", "PolyForm-Noncommercial-1.0.0"):
            self.assertIn(termo_mob, mob_html)

        re_emoji = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF]")
        self.assertEqual(re_emoji.findall(mob_html), [])
        self.assertNotIn("style=", mob_html.lower())
        self.assertIsNone(
            re.search(r"\bon(?:click|submit|change|input|load)\s*=", mob_html, re.IGNORECASE)
        )


if __name__ == "__main__":
    unittest.main()
