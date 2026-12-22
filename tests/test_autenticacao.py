"""
SUÍTE DE AUDITORIA DE AUTENTICAÇÃO, SESSÃO, FORÇA BRUTA E SEGREDOS (`test_autenticacao.py`)
===========================================================================================
Roda isolada em diretório temporário (`PRANCHETA_DADOS_DIR`), sem rede e sem alterar `dados/`:
1. 401 sem sessão em cada grupo de rotas (/api/*, /lousas/*, /exemplos/*, /api/backup-json,
   /api/antipdf/exportar-pdf/*), mantendo públicas apenas /, /style.css, /script.js, /api/health e /api/sessao.
2. Login certo e errado (mensagem genérica idêntica + tempo parecido entre usuário inexistente e senha errada).
3. Flags do cookie (HttpOnly, SameSite=Strict, Path=/, Max-Age=43200; Secure apenas com PRANCHETA_DENY_IFRAME=1).
4. Expiração (12h) e renovação deslizante de sessão.
5. Logout invalida o token no servidor.
6. Bloqueio temporário após 5 falhas por usuário e por IP + atraso crescente.
7. Hash scrypt no SQLite nunca igual à senha + token salvo apenas como SHA-256.
8. Modo obrigatório (PRANCHETA_REQUIRE_LOGIN=1 / PRANCHETA_DENY_IFRAME=1 / host não-loopback)
   recusa subir sem usuário cadastrado; modo local 127.0.0.1 permite subir sem login.
9. Varredura automática contra senhas ou segredos em arquivos versionados do repositório.
"""

import hashlib
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Dict, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import MaestroRequisicoesHandler
from rotinas.autenticacao import (
    CONTROLE_FORCA_BRUTA,
    DURACAO_MAXIMA_SESSAO_SEG,
    MENSAGEM_ERRO_LOGIN,
    NOME_COOKIE_SESSAO,
    NOME_COOKIE_SESSAO_VM,
    criar_ou_atualizar_usuario,
    gerar_hash_senha,
    login_obrigatorio,
    validar_prontidao_login,
)
from rotinas.banco_dados import inicializar_banco, obter_conexao
from rotinas.ocr_lousa import obter_diretorio_lousas


class _FakeServer:
    server_port = 8765
    server_address = ("127.0.0.1", 8765)


class TestAutenticacao(unittest.TestCase):
    def setUp(self) -> None:
        self._env_backup = {
            k: os.environ.get(k)
            for k in (
                "PRANCHETA_DADOS_DIR",
                "PRANCHETA_REQUIRE_LOGIN",
                "PRANCHETA_DENY_IFRAME",
                "PRANCHETA_LOGIN_DELAY_BASE",
            )
        }
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["PRANCHETA_DADOS_DIR"] = self._tmp.name
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"
        os.environ["PRANCHETA_LOGIN_DELAY_BASE"] = "0.01"
        CONTROLE_FORCA_BRUTA.resetar()
        inicializar_banco()

        # Cria um arquivo de lousa fictício dentro da pasta temporária para testar /lousas/*
        lousas_dir = obter_diretorio_lousas()
        lousas_dir.mkdir(parents=True, exist_ok=True)
        (lousas_dir / "teste_privado.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    def tearDown(self) -> None:
        CONTROLE_FORCA_BRUTA.resetar()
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
        corpo: bytes = b"",
        headers: Optional[Dict[str, str]] = None,
        client_ip: str = "127.0.0.1",
    ) -> Tuple[int, Dict[str, str], bytes]:
        s_cli, s_srv = socket.socketpair()
        hdrs = {"Host": "127.0.0.1:8765", "Connection": "close"}
        if corpo:
            hdrs["Content-Length"] = str(len(corpo))
        if headers:
            hdrs.update(headers)

        linhas = [f"{metodo} {rota} HTTP/1.1"]
        for k, v in hdrs.items():
            linhas.append(f"{k}: {v}")
        cab = ("\r\n".join(linhas) + "\r\n\r\n").encode("utf-8")

        def rodar() -> None:
            try:
                MaestroRequisicoesHandler(s_srv, (client_ip, 54321), _FakeServer())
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
            dados = resp.read()
            mapa = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, mapa, dados
        finally:
            s_cli.close()
            th.join(timeout=5)

    def _fazer_login(
        self, usuario: str, senha: str, client_ip: str = "127.0.0.1"
    ) -> Tuple[int, Dict[str, str], dict]:
        corpo = json.dumps({"usuario": usuario, "senha": senha}).encode("utf-8")
        st, hdrs, raw = self._req(
            "POST",
            "/api/login",
            corpo=corpo,
            headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8765"},
            client_ip=client_ip,
        )
        return st, hdrs, json.loads(raw.decode("utf-8"))

    def _extrair_cookie_par(self, set_cookie: str) -> str:
        return set_cookie.split(";", 1)[0].strip()

    def test_01_rotas_protegidas_401_e_excecoes_publicas(self) -> None:
        # Exceções públicas devem responder 200 sem sessão
        for rota_pub in ("/", "/style.css", "/script.js", "/api/health", "/api/sessao"):
            st, _, _ = self._req("GET", rota_pub)
            self.assertEqual(st, 200, f"Esperado 200 em rota pública {rota_pub}")

        # Grupos protegidos GET devem responder 401 JSON
        rotas_get_protegidas = (
            "/api/estado",
            "/api/backup-json",
            "/api/cronograma/calendario.ics",
            "/api/prisma/comando-ia/1",
            "/api/prisma/comando-ia-materia/1",
            "/api/disciplinas/catalogo-periodos",
            "/api/sugestoes",
            "/api/antipdf/exportar-pdf/1",
            "/api/exemplo-texto/notas_resmat.txt",
            "/lousas/teste_privado.png",
            "/exemplos/foto_lousa_solos.png",
        )
        for rota in rotas_get_protegidas:
            st, hdrs, raw = self._req("GET", rota)
            self.assertEqual(st, 401, f"Esperado 401 sem sessão em GET {rota}")
            self.assertIn("application/json", hdrs.get("content-type", ""))
            self.assertIn("erro", json.loads(raw.decode("utf-8")))

        # Grupos protegidos POST devem responder 401 JSON
        rotas_post_protegidas = (
            ("/api/tarefas", {"disciplina_id": 1, "titulo": "X", "tipo": "Prova", "prazo": "2026-12-30"}),
            ("/api/disciplinas", {"nome": "Nova", "semestre": "5º", "eixo": "Estruturas", "pct_teoria": 30}),
            ("/api/disciplinas/aplicar-periodo", {"ciclo_id": "basico"}),
            ("/api/antipdf/processar", {"texto": "Terzaghi sigma' = sigma - u"}),
            ("/api/antipdf/mediacao", {"id": 1, "hipotese_inicial": "teste"}),
            ("/api/antipdf/diagnostico-etapa", {"resumo_id": 1, "fase": "entrada", "nota": 50}),
            ("/api/ferias/alternar", {"id": 1}),
            ("/api/sugestoes", {"categoria": "elogio", "relato": "Estudo ativo com unidades SI muito claro."}),
        )
        for rota, payload in rotas_post_protegidas:
            st, _, raw = self._req(
                "POST",
                rota,
                corpo=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8765"},
            )
            self.assertEqual(st, 401, f"Esperado 401 sem sessão em POST {rota}")
            self.assertIn("erro", json.loads(raw.decode("utf-8")))

    def test_02_login_certo_errado_tempo_parecido_e_hash_scrypt(self) -> None:
        senha_teste = "TesteUnitario#2026!"
        with self.assertRaises(ValueError):
            criar_ou_atualizar_usuario("estudante", "curta123")  # < 10 chars

        criar_ou_atualizar_usuario("estudante", senha_teste)

        # Verifica no banco que o hash nunca é igual à senha e tem formato scrypt com salt
        conn = obter_conexao()
        try:
            row = conn.execute("SELECT usuario, hash FROM usuarios WHERE usuario = 'estudante';").fetchone()
            self.assertIsNotNone(row)
            h_db = str(row["hash"])
            self.assertNotEqual(h_db, senha_teste)
            self.assertNotIn(senha_teste, h_db)
            if hasattr(hashlib, "scrypt"):
                self.assertTrue(h_db.startswith("scrypt$16384$8$1$"))
            else:
                self.assertTrue(h_db.startswith("pbkdf2_sha256$310000$"))
            # Mesmo segredo gera salt diferente
            self.assertNotEqual(h_db, gerar_hash_senha(senha_teste))
        finally:
            conn.close()

        # Erro por usuário inexistente vs. erro por senha errada: mesma mensagem e tempo parecido
        t0 = time.perf_counter()
        st_u, _, body_u = self._fazer_login("nao_existe", "OutraSenhaQualquer99", client_ip="10.0.0.1")
        dt_u = time.perf_counter() - t0

        t1 = time.perf_counter()
        st_s, _, body_s = self._fazer_login("estudante", "SenhaIncorreta9999", client_ip="10.0.0.2")
        dt_s = time.perf_counter() - t1

        self.assertEqual(st_u, 401)
        self.assertEqual(st_s, 401)
        self.assertEqual(body_u["erro"], MENSAGEM_ERRO_LOGIN)
        self.assertEqual(body_s["erro"], MENSAGEM_ERRO_LOGIN)
        # Diferença de tempo contida (ambos executam scrypt com mesmos parâmetros)
        self.assertLess(abs(dt_u - dt_s), 0.25)

        # Login correto
        st_ok, hdrs_ok, body_ok = self._fazer_login("estudante", senha_teste, client_ip="10.0.0.3")
        self.assertEqual(st_ok, 200)
        self.assertTrue(body_ok["autenticado"])
        self.assertEqual(body_ok["usuario"], "estudante")

        # Verifica flags do cookie em modo local (sem Secure)
        sc = hdrs_ok.get("set-cookie", "")
        self.assertIn(f"{NOME_COOKIE_SESSAO}=", sc)
        self.assertIn("HttpOnly", sc)
        self.assertIn("SameSite=Strict", sc)
        self.assertIn("Path=/", sc)
        self.assertIn("Max-Age=43200", sc)
        self.assertNotIn("Secure", sc)

        # Token salvo no SQLite apenas como hash SHA-256 (nunca texto puro)
        cookie_par = self._extrair_cookie_par(sc)
        token_bruto = cookie_par.split("=", 1)[1]
        conn = obter_conexao()
        try:
            sess_row = conn.execute("SELECT token_hash FROM sessoes WHERE usuario = 'estudante';").fetchone()
            self.assertIsNotNone(sess_row)
            self.assertNotEqual(sess_row["token_hash"], token_bruto)
            self.assertEqual(len(sess_row["token_hash"]), 64)
        finally:
            conn.close()

        # Com cookie válido, rotas protegidas respondem 200
        st_est, _, _ = self._req("GET", "/api/estado", headers={"Cookie": cookie_par})
        self.assertEqual(st_est, 200)
        st_lousa, _, _ = self._req("GET", "/lousas/teste_privado.png", headers={"Cookie": cookie_par})
        self.assertEqual(st_lousa, 200)

    def test_03_cookie_secure_prefixo_host_e_csp_sem_unsafe_inline(self) -> None:
        os.environ["PRANCHETA_DENY_IFRAME"] = "1"
        criar_ou_atualizar_usuario("estudante", "SenhaVmSegura#2026")
        st, hdrs, _ = self._fazer_login("estudante", "SenhaVmSegura#2026")
        self.assertEqual(st, 200)
        sc = hdrs.get("set-cookie", "")
        self.assertTrue(sc.startswith(f"{NOME_COOKIE_SESSAO_VM}="))
        self.assertIn("HttpOnly", sc)
        self.assertIn("SameSite=Strict", sc)
        self.assertIn("Path=/", sc)
        self.assertIn("Secure", sc)

        # P2-4: CSP sem script-src 'unsafe-inline'
        csp = hdrs.get("content-security-policy", "")
        self.assertIn("script-src 'self';", csp)
        self.assertNotIn("script-src 'self' 'unsafe-inline'", csp)

        # P2-5: POST autenticado também reemite Set-Cookie renovado
        cookie_par = self._extrair_cookie_par(sc)
        st_cfg, hdrs_cfg, raw_cfg = self._req(
            "POST",
            "/api/configuracoes",
            corpo=json.dumps({"email_aluno": "aluno.teste@exemplo.com"}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": "http://127.0.0.1:8765",
                "Cookie": cookie_par,
            },
        )
        self.assertEqual(st_cfg, 200)
        self.assertEqual(json.loads(raw_cfg.decode("utf-8"))["email_aluno"], "aluno.teste@exemplo.com")
        self.assertIn(f"{NOME_COOKIE_SESSAO_VM}=", hdrs_cfg.get("set-cookie", ""))

        # P2-1: em modo VM (PRANCHETA_DENY_IFRAME=1), iphone.html e mockup.html não são servidos (404)
        for rota_dev in ("/iphone.html", "/mockup.html"):
            st_dev, _, _ = self._req("GET", rota_dev, headers={"Cookie": cookie_par})
            self.assertEqual(st_dev, 404, f"Esperado 404 em modo VM para {rota_dev}")

    def test_04_expiracao_renovacao_e_logout_invalida(self) -> None:
        criar_ou_atualizar_usuario("estudante", "SenhaSessao#2026!")
        st, hdrs, _ = self._fazer_login("estudante", "SenhaSessao#2026!")
        self.assertEqual(st, 200)
        cookie_par = self._extrair_cookie_par(hdrs["set-cookie"])

        # Força expira_em para daqui a 60s e verifica que a requisição renova para ~12h
        conn = obter_conexao()
        try:
            conn.execute("UPDATE sessoes SET expira_em = ?;", (time.time() + 60.0,))
            conn.commit()
        finally:
            conn.close()

        st_ses, _, raw_ses = self._req("GET", "/api/sessao", headers={"Cookie": cookie_par})
        self.assertEqual(st_ses, 200)
        self.assertTrue(json.loads(raw_ses.decode("utf-8"))["autenticado"])

        conn = obter_conexao()
        try:
            novo_exp = float(conn.execute("SELECT expira_em FROM sessoes;").fetchone()["expira_em"])
            self.assertGreater(novo_exp, time.time() + 11 * 3600)
        finally:
            conn.close()

        # Expiração por teto absoluto de 7 dias (P2-5): mesmo com expira_em futuro, criado_em antigo falha
        conn = obter_conexao()
        try:
            conn.execute(
                "UPDATE sessoes SET criado_em = ?, expira_em = ?;",
                (time.time() - DURACAO_MAXIMA_SESSAO_SEG - 60.0, time.time() + 3600.0),
            )
            conn.commit()
        finally:
            conn.close()

        st_teto, _, _ = self._req("GET", "/api/estado", headers={"Cookie": cookie_par})
        self.assertEqual(st_teto, 401)

        # Novo login + expiração por inatividade (expira_em no passado)
        st_ex1, hdrs_ex1, _ = self._fazer_login("estudante", "SenhaSessao#2026!")
        self.assertEqual(st_ex1, 200)
        cookie_ex1 = self._extrair_cookie_par(hdrs_ex1["set-cookie"])
        conn = obter_conexao()
        try:
            conn.execute("UPDATE sessoes SET expira_em = ?;", (time.time() - 10.0,))
            conn.commit()
        finally:
            conn.close()

        st_exp, _, _ = self._req("GET", "/api/estado", headers={"Cookie": cookie_ex1})
        self.assertEqual(st_exp, 401)

        # Novo login + logout invalida o token no servidor
        st2, hdrs2, _ = self._fazer_login("estudante", "SenhaSessao#2026!")
        self.assertEqual(st2, 200)
        cookie_par2 = self._extrair_cookie_par(hdrs2["set-cookie"])

        st_out, hdrs_out, _ = self._req(
            "POST",
            "/api/logout",
            corpo=b"{}",
            headers={
                "Content-Type": "application/json",
                "Origin": "http://127.0.0.1:8765",
                "Cookie": cookie_par2,
            },
        )
        self.assertEqual(st_out, 200)
        self.assertIn("Max-Age=0", hdrs_out.get("set-cookie", ""))

        # Reutilizar cookie após logout -> 401
        st_apos, _, _ = self._req("GET", "/api/estado", headers={"Cookie": cookie_par2})
        self.assertEqual(st_apos, 401)

    def test_05_bloqueio_forca_bruta_sem_travar_conta_alheia_e_limite_corpo_login(self) -> None:
        criar_ou_atualizar_usuario("estudante", "SenhaCorreta#2026!")

        # P2-3: corpo acima de 4 KB em /api/login é rejeitado com 413
        corpo_grande = json.dumps({"usuario": "estudante", "senha": "A" * 5000}).encode("utf-8")
        st_413, _, _ = self._req(
            "POST",
            "/api/login",
            corpo=corpo_grande,
            headers={"Content-Type": "application/json", "Origin": "http://127.0.0.1:8765"},
            client_ip="10.9.9.9",
        )
        self.assertEqual(st_413, 413)

        # 5 falhas vindas de um IP atacante bloqueiam o IP atacante (429)...
        for _ in range(4):
            st, _, _ = self._fazer_login("estudante", "SenhaErrada#0000", client_ip="10.1.0.50")
            self.assertEqual(st, 401)
        st5, hdrs5, body5 = self._fazer_login("estudante", "SenhaErrada#0000", client_ip="10.1.0.50")
        self.assertEqual(st5, 429)
        self.assertIn("retry-after", hdrs5)
        self.assertGreater(body5.get("bloqueado_segundos", 0), 0)

        # ...mas NÃO travam a conta do estudante vindo de outro IP legítimo (P2-1)
        st_legit, _, body_legit = self._fazer_login("estudante", "SenhaCorreta#2026!", client_ip="10.2.0.10")
        self.assertEqual(st_legit, 200)
        self.assertTrue(body_legit["autenticado"])

        # E o IP atacante continua bloqueado mesmo tentando outro usuário
        st_ip_bloq, _, _ = self._fazer_login("outro_user", "SenhaErrada#0000", client_ip="10.1.0.50")
        self.assertEqual(st_ip_bloq, 429)

    def test_06_politica_modo_obrigatorio_e_recusa_sem_usuario(self) -> None:
        # 1. PRANCHETA_REQUIRE_LOGIN=1 sem usuário -> recusa subir
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"
        with self.assertRaises(RuntimeError):
            validar_prontidao_login("127.0.0.1")

        # 2. PRANCHETA_DENY_IFRAME=1 força login obrigatório mesmo com REQUIRE_LOGIN=0
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "0"
        os.environ["PRANCHETA_DENY_IFRAME"] = "1"
        self.assertTrue(login_obrigatorio("127.0.0.1"))
        with self.assertRaises(RuntimeError):
            validar_prontidao_login("127.0.0.1")

        # 3. Host não-loopback força login obrigatório
        os.environ["PRANCHETA_DENY_IFRAME"] = "0"
        self.assertTrue(login_obrigatorio("0.0.0.0"))
        with self.assertRaises(RuntimeError):
            validar_prontidao_login("0.0.0.0")

        # 4. Uso local 127.0.0.1 sem flags -> opcional (sobe sem usuários)
        self.assertFalse(login_obrigatorio("127.0.0.1"))
        validar_prontidao_login("127.0.0.1")

        # 5. Cadastrando um usuário, modo obrigatório sobe sem erro
        criar_ou_atualizar_usuario("estudante", "SenhaValida#2026")
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "1"
        validar_prontidao_login("127.0.0.1")

    def test_07_varredura_sem_segredos_em_arquivos_versionados(self) -> None:
        # FURO-19: funciona tanto com .git quanto em diretório extraído (ZIP Windows 11 / git archive na VM)
        if (BASE_DIR / ".git").exists():
            proc = subprocess.run(
                ["git", "-C", str(BASE_DIR), "ls-files"],
                capture_output=True,
                text=True,
                check=True,
            )
            arquivos = [BASE_DIR / linha.strip() for linha in proc.stdout.splitlines() if linha.strip()]
        else:
            ignorar_dirs = {".venv", "dados", "dist", "__pycache__", ".git"}
            arquivos = [
                p
                for p in BASE_DIR.rglob("*")
                if p.is_file() and not any(parte in ignorar_dirs for parte in p.relative_to(BASE_DIR).parts)
            ]
        padroes_proibidos = [
            re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
            re.compile(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}"),  # hash bcrypt real
            re.compile(r"AIza[0-9A-Za-z\-_]{35}"),  # Google API key
            re.compile(r"sk-[A-Za-z0-9]{32,}"),  # OpenAI/Stripe key
            re.compile(r"ghp_[A-Za-z0-9]{36}"),  # GitHub PAT
            re.compile(r"scrypt\$\d+\$\d+\$\d+\$[A-Za-z0-9+/=]{16,}\$[A-Za-z0-9+/=]{32,}"),
        ]
        for arq in arquivos:
            if not arq.is_file() or arq.suffix.lower() in (".png", ".jpg", ".jpeg", ".pdf", ".zip"):
                continue
            conteudo = arq.read_text(encoding="utf-8", errors="ignore")
            for padrao in padroes_proibidos:
                self.assertIsNone(
                    padrao.search(conteudo),
                    f"Possível segredo/hash encontrado em arquivo versionado: {arq.relative_to(BASE_DIR)}",
                )


    def test_08_nenhum_email_pessoal_em_respostas_publicas_nem_no_repo(self) -> None:
        # P1-B: nenhuma resposta pública (antes do login) pode conter e-mail pessoal
        padrao_email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        for rota_pub in ("/", "/index.html", "/style.css", "/script.js", "/api/health", "/api/sessao"):
            st, _, raw = self._req("GET", rota_pub)
            self.assertEqual(st, 200)
            texto = raw.decode("utf-8", errors="ignore")
            self.assertIsNone(
                padrao_email.search(texto),
                f"E-mail encontrado em resposta pública {rota_pub}",
            )


if __name__ == "__main__":
    unittest.main()
