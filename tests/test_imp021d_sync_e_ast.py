"""
SUÍTE ADVERSARIAL TDD — `IMP-021d` (`@SCN-040` / `RN-047`)
==========================================================
Valida comportamentalmente os 2 defeitos reportados na ordem `IMP-021d`:
- Defeito 1 (T1..T4): foto do celular sem título em `outbox_lousas` (via função padrão e
  via HTTP `POST /api/sync/mesclar`), isolamento de falhas por foto em lote (`lousas_com_falha`
  amigável sem detalhes técnicos, zero arquivos órfãos em `lousas/`, aviso na UI e retenção
  para nova tentativa sem duplicar as fotos já processadas, mantendo erro em base64 inválido).
- Defeito 2 (T5..T7): potência encadeada (`P = 9^9^9^9`) em `extrair_variaveis_e_equacoes`
  e no servidor HTTP em subprocesso (`POST /api/antipdf/processar` -> `201` + `GET /api/health`
  `< 2s`), extração `ast.parse` preservando `y = a*x^2 + b` -> `['a', 'b', 'x']`, ignorando
  nomes de funções chamadas e expressões inválidas e incluindo `E` e `I` como variáveis.
"""

from __future__ import annotations

import base64
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from app import BoundedThreadingHTTPServer, MaestroRequisicoesHandler
from rotinas.banco_dados import (
    inicializar_banco,
    listar_resumos_antipdf,
    mesclar_pacote_sincronizacao_v31,
)
from rotinas.motor_prisma import extrair_variaveis_e_equacoes
from rotinas.ocr_lousa import obter_diretorio_lousas

RAIZ_REPO = Path(__file__).resolve().parent.parent
FOTO_EXEMPLO_BYTES = (RAIZ_REPO / "exemplos" / "foto_lousa_solos.png").read_bytes()
FOTO_EXEMPLO_B64 = base64.b64encode(FOTO_EXEMPLO_BYTES).decode("ascii")


def _porta_livre_loopback() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class TestImp021dSyncEAst(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="prancheta_imp021d_")
        self._env_ant_dados = os.environ.get("PRANCHETA_DADOS_DIR")
        self._env_ant_login = os.environ.get("PRANCHETA_REQUIRE_LOGIN")
        os.environ["PRANCHETA_DADOS_DIR"] = self._tmp.name
        os.environ["PRANCHETA_REQUIRE_LOGIN"] = "0"
        inicializar_banco()

    def tearDown(self) -> None:
        if self._env_ant_dados is None:
            os.environ.pop("PRANCHETA_DADOS_DIR", None)
        else:
            os.environ["PRANCHETA_DADOS_DIR"] = self._env_ant_dados
        if self._env_ant_login is None:
            os.environ.pop("PRANCHETA_REQUIRE_LOGIN", None)
        else:
            os.environ["PRANCHETA_REQUIRE_LOGIN"] = self._env_ant_login
        self._tmp.cleanup()

    def test_t1_sync_foto_sem_titulo_funcao_padrao(self) -> None:
        """T1: Sync com foto sem título pela função padrão cria estudo com título não vazio."""
        pacote = {
            "versao_schema": "3.1",
            "disciplinas": [],
            "tarefas": [],
            "resumos_antipdf": [],
            "tombstones": [],
            "outbox_lousas": [
                {
                    "sync_uuid": "t1-lousa-sem-titulo-0001",
                    "nome_arquivo": "quadro_aula_avulsa.png",
                    "imagem_base64": FOTO_EXEMPLO_B64,
                    "disciplina_nome": "Mecânica dos Solos I",
                    "titulo": "",
                    "anotacoes_aluno": "Foto tirada no celular sem digitar título.",
                }
            ],
        }
        resp = mesclar_pacote_sincronizacao_v31(pacote)
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["lousas_ocr_processadas"], 1)
        self.assertEqual(resp.get("lousas_com_falha"), [])

        resumos = {r["sync_uuid"]: r for r in listar_resumos_antipdf()}
        self.assertIn("t1-lousa-sem-titulo-0001", resumos)
        criado = resumos["t1-lousa-sem-titulo-0001"]
        self.assertEqual(criado["tipo_fonte"], "lousa")
        titulo_gerado = str(criado["titulo"]).strip()
        self.assertTrue(bool(titulo_gerado), "Título inferido não pode ser vazio")
        # Com tipo_fonte='lousa', prioriza a 1ª linha do OCR da lousa em vez do nome do arquivo
        self.assertNotEqual(titulo_gerado, "Quadro Aula Avulsa")

    def test_t2_sync_foto_sem_titulo_http_post_mesclar(self) -> None:
        """T2: Mesmo caso por HTTP em POST /api/sync/mesclar responde 200 e cria o estudo (cobre app.py)."""
        porta = _porta_livre_loopback()
        srv = BoundedThreadingHTTPServer(("127.0.0.1", porta), MaestroRequisicoesHandler)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            pacote = {
                "versao_schema": "3.1",
                "disciplinas": [],
                "tarefas": [],
                "resumos_antipdf": [],
                "tombstones": [],
                "outbox_lousas": [
                    {
                        "sync_uuid": "t2-http-sem-titulo-0002",
                        "nome_arquivo": "quadro_http_avulso.png",
                        "imagem_base64": FOTO_EXEMPLO_B64,
                        "disciplina_nome": "Mecânica dos Solos I",
                        "titulo": "   ",
                    }
                ],
            }
            corpo = json.dumps({"pacote": pacote}).encode("utf-8")
            conn = http.client.HTTPConnection("127.0.0.1", porta, timeout=20)
            try:
                conn.request(
                    "POST",
                    "/api/sync/mesclar",
                    body=corpo,
                    headers={
                        "Content-Type": "application/json",
                        "Host": f"127.0.0.1:{porta}",
                        "Origin": f"http://127.0.0.1:{porta}",
                    },
                )
                http_resp = conn.getresponse()
                status = http_resp.status
                raw = http_resp.read().decode("utf-8")
            finally:
                conn.close()

            self.assertEqual(status, 200, f"Esperado 200 em POST /api/sync/mesclar, veio {status}: {raw}")
            dados = json.loads(raw)
            self.assertTrue(dados["ok"])
            self.assertEqual(dados["lousas_ocr_processadas"], 1)
            self.assertEqual(dados.get("lousas_com_falha"), [])

            resumos = {r["sync_uuid"]: r for r in listar_resumos_antipdf()}
            self.assertIn("t2-http-sem-titulo-0002", resumos)
            titulo_t2 = str(resumos["t2-http-sem-titulo-0002"]["titulo"]).strip()
            self.assertTrue(bool(titulo_t2))
            self.assertNotEqual(titulo_t2, "Quadro Http Avulso")
        finally:
            srv.shutdown()
            srv.server_close()

    def _executar_lote_t3_com_falha_na_segunda(self) -> tuple[dict, dict, Path]:
        import rotinas.agente_estudo as ag_mod

        lousas_dir = obter_diretorio_lousas()
        lousas_dir.mkdir(parents=True, exist_ok=True)
        arq_preexistente = lousas_dir / "preexistente_intocavel.jpg"
        arq_preexistente.write_bytes(b"preexistente")

        lote = {
            "versao_schema": "3.1",
            "disciplinas": [],
            "tarefas": [],
            "resumos_antipdf": [],
            "tombstones": [],
            "outbox_lousas": [
                {
                    "sync_uuid": "t3-foto-01",
                    "nome_arquivo": "lousa_01.png",
                    "imagem_base64": FOTO_EXEMPLO_B64,
                    "disciplina_nome": "Mecânica dos Solos I",
                    "titulo": "",
                },
                {
                    "sync_uuid": "t3-foto-02-falha",
                    "nome_arquivo": "lousa_02_falha.png",
                    "imagem_base64": FOTO_EXEMPLO_B64,
                    "disciplina_nome": "Mecânica dos Solos I",
                    "titulo": "",
                },
                {
                    "sync_uuid": "t3-foto-03",
                    "nome_arquivo": "lousa_03.png",
                    "imagem_base64": FOTO_EXEMPLO_B64,
                    "disciplina_nome": "Mecânica dos Solos I",
                    "titulo": "",
                },
            ],
        }

        orig_proc = ag_mod.processar_material_antipdf
        chamadas = {"n": 0}

        def _proc_falha_na_segunda(*args: object, **kwargs: object) -> dict:
            chamadas["n"] += 1
            if chamadas["n"] == 2:
                # Neste ponto salvar_e_processar_foto_lousa JÁ gravou a imagem da 2ª foto em lousas/!
                raise RuntimeError("Falha interna simulada /var/lib/segredo_sql traceback")
            return orig_proc(*args, **kwargs)  # type: ignore[arg-type]

        with mock.patch.object(ag_mod, "processar_material_antipdf", side_effect=_proc_falha_na_segunda):
            resp_t3 = mesclar_pacote_sincronizacao_v31(lote)

        return lote, resp_t3, lousas_dir

    def test_t3_lote_3_fotos_falha_isolada_sem_orfao(self) -> None:
        """T3: Lote de 3 fotos em que a 2ª falha: 1ª e 3ª processadas, 2ª em lousas_com_falha amigável e sem arquivo órfão."""
        _lote, resp_t3, lousas_dir = self._executar_lote_t3_com_falha_na_segunda()

        self.assertTrue(resp_t3["ok"])
        self.assertEqual(resp_t3["lousas_ocr_processadas"], 2)
        self.assertIn("lousas_com_falha", resp_t3)
        self.assertEqual(len(resp_t3["lousas_com_falha"]), 1)
        falha_item = resp_t3["lousas_com_falha"][0]
        self.assertEqual(falha_item["sync_uuid"], "t3-foto-02-falha")
        msg_amigavel = str(falha_item.get("mensagem") or "")
        self.assertTrue(len(msg_amigavel) >= 15)
        for vazamento_tecnico in ("RuntimeError", "/var/lib", "segredo_sql", "traceback", "TypeError"):
            self.assertNotIn(vazamento_tecnico.lower(), msg_amigavel.lower())

        resumos_t3 = {r["sync_uuid"]: r for r in listar_resumos_antipdf()}
        self.assertIn("t3-foto-01", resumos_t3)
        self.assertNotIn("t3-foto-02-falha", resumos_t3)
        self.assertIn("t3-foto-03", resumos_t3)

        # A 2ª foto NÃO entra em pacote_atualizado.resumos_antipdf, logo permanece na outbox_lousas do celular!
        uuids_pacote_retorno = {
            r["sync_uuid"] for r in (resp_t3["pacote_atualizado"].get("resumos_antipdf") or [])
        }
        self.assertIn("t3-foto-01", uuids_pacote_retorno)
        self.assertIn("t3-foto-03", uuids_pacote_retorno)
        self.assertNotIn("t3-foto-02-falha", uuids_pacote_retorno)

        # Verifica disco em lousas/: preexistente + foto 1 + foto 3 intactas; ZERO órfão da foto 2!
        arquivos_disco_t3 = {p.name for p in lousas_dir.iterdir() if p.is_file()}
        self.assertIn("preexistente_intocavel.jpg", arquivos_disco_t3)
        arquivos_esperados_t3 = {
            "preexistente_intocavel.jpg",
            Path(resumos_t3["t3-foto-01"]["url_imagem"]).name,
            Path(resumos_t3["t3-foto-03"]["url_imagem"]).name,
        }
        self.assertEqual(
            arquivos_disco_t3,
            arquivos_esperados_t3,
            f"Arquivo órfão deixado em lousas/ após falha da 2ª foto: {arquivos_disco_t3 - arquivos_esperados_t3}",
        )

        # Base64 inválido (padding incorreto e vazio) continua levantando ValueError
        for b64_invalido in ("abc", "%%%===!"):
            with self.assertRaises(ValueError):
                mesclar_pacote_sincronizacao_v31(
                    {
                        "versao_schema": "3.1",
                        "outbox_lousas": [{"sync_uuid": "b64-ruido", "imagem_base64": b64_invalido}],
                    }
                )

        # Processador customizado que grava em lousas/ e falha também tem somente seu arquivo removido
        def _proc_custom_orfao(_item: dict, raw: bytes) -> dict:
            (lousas_dir / "orfao_custom_tentativa.jpg").write_bytes(raw[:64])
            raise OSError("disco temporariamente indisponivel /tmp/privado")

        resp_custom = mesclar_pacote_sincronizacao_v31(
            {
                "versao_schema": "3.1",
                "outbox_lousas": [
                    {
                        "sync_uuid": "t3-custom-orfao",
                        "nome_arquivo": "custom.png",
                        "imagem_base64": FOTO_EXEMPLO_B64,
                    }
                ],
            },
            processador_lousa_fn=_proc_custom_orfao,
        )
        self.assertEqual(len(resp_custom["lousas_com_falha"]), 1)
        self.assertFalse((lousas_dir / "orfao_custom_tentativa.jpg").exists())
        self.assertTrue((lousas_dir / "preexistente_intocavel.jpg").exists())
        self.assertNotIn("/tmp/privado", resp_custom["lousas_com_falha"][0]["mensagem"])

        # Execução comportamental real da função da UI (formatarAvisoResultadoSync) via JavaScriptCore quando presente
        jsc_bin = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")
        if jsc_bin.is_file():
            harness_js = (
                "var window = {localStorage: {getItem: function(){return null;}, setItem: function(){}}, "
                "addEventListener: function(){}, matchMedia: function(){return {matches:false, addEventListener:function(){}};}};\n"
                "var document = {addEventListener: function(){}, getElementById: function(){return null;}, "
                "querySelector: function(){return null;}, querySelectorAll: function(){return [];}, "
                "documentElement: {setAttribute: function(){}, removeAttribute: function(){}}, body: {classList: {add:function(){}, remove:function(){}}}};\n"
                "var navigator = {};\n"
                f"load({str(RAIZ_REPO / 'interface' / 'script.js')!r});\n"
                f"var r1 = formatarAvisoResultadoSync({json.dumps({'criados': 2, 'lousas_ocr_processadas': 2, 'lousas_com_falha': resp_t3['lousas_com_falha']})});\n"
                "var r2 = formatarAvisoResultadoSync({criados: 1, lousas_ocr_processadas: 1, lousas_com_falha: [{sync_uuid:'a', mensagem:'m1'}, {sync_uuid:'b', mensagem:'m2'}]});\n"
                "var r0 = formatarAvisoResultadoSync({criados: 1, lousas_ocr_processadas: 1, lousas_com_falha: []});\n"
                "print(JSON.stringify({r1: r1, r2: r2, r0: r0}));\n"
            )
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf_js:
                tf_js.write(harness_js)
                caminho_harness = Path(tf_js.name)
            try:
                proc_js = subprocess.run(
                    [str(jsc_bin), str(caminho_harness)],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                    check=True,
                )
                res_ui = json.loads(proc_js.stdout.strip().splitlines()[-1])
                self.assertEqual(res_ui["r1"]["qtdFalhas"], 1)
                self.assertIn("1 foto falhou", res_ui["r1"]["textoBox"])
                self.assertIn("1 foto falhou", res_ui["r1"]["textoToast"])
                self.assertEqual(res_ui["r2"]["qtdFalhas"], 2)
                self.assertIn("2 fotos falharam", res_ui["r2"]["textoBox"])
                self.assertIn("2 fotos falharam", res_ui["r2"]["textoToast"])
                self.assertEqual(res_ui["r0"]["qtdFalhas"], 0)
            finally:
                caminho_harness.unlink(missing_ok=True)

    def test_t4_reenvio_lote_t3_processa_so_segunda_sem_duplicar(self) -> None:
        """T4: Reenvio do lote do T3 com a causa da falha removida processa só a 2ª foto, sem duplicar as outras."""
        lote, resp_t3, _lousas_dir = self._executar_lote_t3_com_falha_na_segunda()
        self.assertEqual(resp_t3["lousas_ocr_processadas"], 2)
        self.assertEqual(len(resp_t3["lousas_com_falha"]), 1)

        resp_t4 = mesclar_pacote_sincronizacao_v31(lote)
        self.assertTrue(resp_t4["ok"])
        self.assertEqual(resp_t4["lousas_ocr_processadas"], 1)
        self.assertEqual(resp_t4["criados"], 1)
        self.assertEqual(resp_t4["ignorados"], 2)
        self.assertEqual(resp_t4["lousas_com_falha"], [])

        todos_resumos = listar_resumos_antipdf()
        contagem_por_uuid = [
            r["sync_uuid"]
            for r in todos_resumos
            if r["sync_uuid"] in {"t3-foto-01", "t3-foto-02-falha", "t3-foto-03"}
        ]
        self.assertEqual(sorted(contagem_por_uuid), ["t3-foto-01", "t3-foto-02-falha", "t3-foto-03"])

    def test_t5_potencia_encadeada_9_9_9_9_em_subprocesso_timeout_5s(self) -> None:
        """T5: 'P = 9^9^9^9' em extrair_variaveis_e_equacoes em subprocesso com timeout de 5s termina no prazo."""
        codigo = (
            "import json, sys; "
            f"sys.path.insert(0, {str(RAIZ_REPO)!r}); "
            "from rotinas.motor_prisma import extrair_variaveis_e_equacoes; "
            "res = extrair_variaveis_e_equacoes('Aula de cargas:\\nP = 9^9^9^9\\n'); "
            "print(json.dumps(res))"
        )
        t0 = time.monotonic()
        proc = subprocess.run(
            [sys.executable, "-c", codigo],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=True,
        )
        dt = time.monotonic() - t0
        self.assertLess(dt, 5.0)
        saida = json.loads(proc.stdout.strip())
        self.assertEqual(saida["equacoes"], ["P = 9^9^9^9"])
        self.assertEqual(saida["variaveis_simbolicas"], [])

    def test_t6_servidor_subprocesso_post_antipdf_processar_9_9_9_9_e_health_2s(self) -> None:
        """T6: Servidor em subprocesso: POST /api/antipdf/processar com 'P = 9^9^9^9' responde 201 e /api/health < 2s."""
        porta = _porta_livre_loopback()
        env_srv = os.environ.copy()
        env_srv["PRANCHETA_DADOS_DIR"] = self._tmp.name
        env_srv["PRANCHETA_REQUIRE_LOGIN"] = "0"
        env_srv["PORTA_APP"] = str(porta)

        codigo_srv = (
            f"import sys; sys.path.insert(0, {str(RAIZ_REPO)!r}); "
            "from app import iniciar_servidor; "
            f"iniciar_servidor(porta={porta}, abrir_navegador=False)"
        )
        proc_srv = subprocess.Popen(
            [sys.executable, "-c", codigo_srv],
            env=env_srv,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            # Aguarda servidor subir em loopback
            pronto = False
            for _ in range(40):
                try:
                    c_boot = http.client.HTTPConnection("127.0.0.1", porta, timeout=0.5)
                    c_boot.request("GET", "/api/health", headers={"Host": f"127.0.0.1:{porta}"})
                    r_boot = c_boot.getresponse()
                    r_boot.read()
                    c_boot.close()
                    if r_boot.status == 200:
                        pronto = True
                        break
                except Exception:
                    time.sleep(0.1)
            self.assertTrue(pronto, "Servidor em subprocesso não subiu a tempo")

            texto_aula = (
                "Dimensionamento de Pilares em Concreto Armado (ABNT NBR 6118)\n"
                "Expressão adversarial no quadro: P = 9^9^9^9\n"
                "Carga normal solicitante N_d = 1450 kN, f_ck = 30 MPa, seção 30 cm x 50 cm.\n"
            )
            payload = json.dumps(
                {
                    "disciplina_id": 1,
                    "titulo": "Aula Pilares Potência Encadeada",
                    "texto": texto_aula,
                    "arquivo_nome": "",
                    "arquivo_base64": "",
                }
            ).encode("utf-8")

            c_post = http.client.HTTPConnection("127.0.0.1", porta, timeout=5.0)
            try:
                c_post.request(
                    "POST",
                    "/api/antipdf/processar",
                    body=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Host": f"127.0.0.1:{porta}",
                        "Origin": f"http://127.0.0.1:{porta}",
                    },
                )
                r_post = c_post.getresponse()
                st_post = r_post.status
                r_post.read()
            finally:
                c_post.close()
            self.assertEqual(st_post, 201)

            t_h0 = time.monotonic()
            c_health = http.client.HTTPConnection("127.0.0.1", porta, timeout=2.0)
            try:
                c_health.request("GET", "/api/health", headers={"Host": f"127.0.0.1:{porta}"})
                r_health = c_health.getresponse()
                st_health = r_health.status
                r_health.read()
            finally:
                c_health.close()
            dt_health = time.monotonic() - t_h0
            self.assertEqual(st_health, 200)
            self.assertLess(dt_health, 2.0)
        finally:
            proc_srv.terminate()
            try:
                proc_srv.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                proc_srv.kill()
                proc_srv.wait(timeout=2.0)

    def test_t7_equacao_quadratica_a_b_x_engenharia_e_i_funcoes_e_invalidas(self) -> None:
        """T7: 'y = a*x^2 + b' continua retornando ['a', 'b', 'x'] + E/I, funções excluídas, teto 6 e inválida ignorada."""
        res_quad = extrair_variaveis_e_equacoes("Equação da linha elástica:\ny = a*x^2 + b\n")
        self.assertEqual(res_quad["variaveis_simbolicas"], ["a", "b", "x"])

        # E e I aparecem como variáveis de engenharia; nomes de funções chamadas (sin, cos) não entram
        res_viga = extrair_variaveis_e_equacoes("Flecha elástica:\ndelta = (5*q*L^4)/(384*E*I) + sin(theta)\n")
        self.assertEqual(res_viga["variaveis_simbolicas"], ["E", "I", "L", "q", "theta"])

        # Limite de 6 variáveis em ordem alfabética
        res_sete = extrair_variaveis_e_equacoes("Soma:\nR = g + f + e + d + c + b + a\n")
        self.assertEqual(res_sete["variaveis_simbolicas"], ["a", "b", "c", "d", "e", "f"])

        # Expressão inválida segue ignorada sem erro para o aluno
        res_inv = extrair_variaveis_e_equacoes("Rascunho incompleto:\ny = a * (x + \n")
        self.assertEqual(res_inv["variaveis_simbolicas"], [])

    def test_t8_injecao_chaves_internas_outbox_nao_apaga_arquivo_preexistente_nem_burla_limpeza(self) -> None:
        """T8 (P1-1 + P2-UX-1): chaves internas '_' do cliente são descartadas, órfão é limpo e texto curto dá mensagem amigável."""
        import rotinas.ocr_lousa as ocr_mod

        lousas_dir = obter_diretorio_lousas()
        lousas_dir.mkdir(parents=True, exist_ok=True)
        arq_preexistente = lousas_dir / "preexistente_intocavel.jpg"
        arq_preexistente.write_bytes(b"conteudo-original-intocavel")

        # Vetor 1: HTTP real POST /api/sync/mesclar com foto inválida (.bmp) tentando injetar _arquivo_criado_lousa
        porta = _porta_livre_loopback()
        srv = BoundedThreadingHTTPServer(("127.0.0.1", porta), MaestroRequisicoesHandler)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            pacote_http = {
                "versao_schema": "3.1",
                "disciplinas": [],
                "tarefas": [],
                "resumos_antipdf": [],
                "tombstones": [],
                "outbox_lousas": [
                    {
                        "sync_uuid": "t8-http-injecao-bmp-0001",
                        "nome_arquivo": "ataque.bmp",
                        "imagem_base64": base64.b64encode(b"BMfake-bmp-bytes").decode("ascii"),
                        "disciplina_nome": "Mecânica dos Solos I",
                        "titulo": "",
                        "_arquivo_criado_lousa": "preexistente_intocavel.jpg",
                        "_usa_rastreador_arquivo_exato": True,
                    }
                ],
            }
            corpo = json.dumps({"pacote": pacote_http}).encode("utf-8")
            conn = http.client.HTTPConnection("127.0.0.1", porta, timeout=15)
            try:
                conn.request(
                    "POST",
                    "/api/sync/mesclar",
                    body=corpo,
                    headers={
                        "Content-Type": "application/json",
                        "Host": f"127.0.0.1:{porta}",
                        "Origin": f"http://127.0.0.1:{porta}",
                    },
                )
                http_resp = conn.getresponse()
                status = http_resp.status
                raw = http_resp.read().decode("utf-8")
            finally:
                conn.close()

            self.assertEqual(status, 200, f"Esperado 200, veio {status}: {raw}")
            dados_http = json.loads(raw)
            self.assertTrue(dados_http["ok"])
            self.assertEqual(dados_http["lousas_ocr_processadas"], 0)
            self.assertEqual(len(dados_http["lousas_com_falha"]), 1)
            msg_http = str(dados_http["lousas_com_falha"][0]["mensagem"])
            for proibido in ("ValueError", "preexistente_intocavel", "traceback", "/tmp", "/var"):
                self.assertNotIn(proibido.lower(), msg_http.lower())
            self.assertTrue(arq_preexistente.is_file())
            self.assertEqual(arq_preexistente.read_bytes(), b"conteudo-original-intocavel")
        finally:
            srv.shutdown()
            srv.server_close()

        # Vetor 2: processador customizado com cliente tentando injetar _usa_rastreador_arquivo_exato + _arquivo_criado_lousa
        def _proc_custom_grava_e_falha(_item: dict, raw_bytes: bytes) -> dict:
            (lousas_dir / "orfao_custom_t8.png").write_bytes(raw_bytes[:64])
            raise RuntimeError("falha customizada /tmp/segredo_t8")

        resp_v2 = mesclar_pacote_sincronizacao_v31(
            {
                "versao_schema": "3.1",
                "outbox_lousas": [
                    {
                        "sync_uuid": "t8-custom-injecao-0002",
                        "nome_arquivo": "custom_t8.png",
                        "imagem_base64": FOTO_EXEMPLO_B64,
                        "_usa_rastreador_arquivo_exato": True,
                        "_arquivo_criado_lousa": "preexistente_intocavel.jpg",
                    }
                ],
            },
            processador_lousa_fn=_proc_custom_grava_e_falha,
        )
        self.assertTrue(resp_v2["ok"])
        self.assertEqual(len(resp_v2["lousas_com_falha"]), 1)
        self.assertFalse((lousas_dir / "orfao_custom_t8.png").exists())
        self.assertTrue(arq_preexistente.is_file())
        self.assertEqual(arq_preexistente.read_bytes(), b"conteudo-original-intocavel")
        self.assertNotIn("segredo_t8", resp_v2["lousas_com_falha"][0]["mensagem"])

        # Vetor 3: OCR retorna 24 chars (passa OCR >= 20, falha processar_material_antipdf < 40) -> zero órfão + msg P2-UX-1
        ocr_curto = {
            "ok": True,
            "texto_completo": "Viga biapoiada L = 4,0 m",
            "confianca_media": 0.94,
            "total_linhas": 1,
            "total_quadros": 1,
            "motor": "RapidOCR (PP-OCRv4 ONNX)",
            "linhas": [{"texto": "Viga biapoiada L = 4,0 m", "confianca": 0.94, "x": 20.0, "y": 20.0}],
        }
        with mock.patch.object(ocr_mod, "_executar_rapidocr_bytes", return_value=ocr_curto):
            resp_v3 = mesclar_pacote_sincronizacao_v31(
                {
                    "versao_schema": "3.1",
                    "outbox_lousas": [
                        {
                            "sync_uuid": "t8-ocr-curto-0003",
                            "nome_arquivo": "lousa_curta.png",
                            "imagem_base64": FOTO_EXEMPLO_B64,
                            "disciplina_nome": "Mecânica dos Solos I",
                            "titulo": "",
                        }
                    ],
                }
            )
        self.assertTrue(resp_v3["ok"])
        self.assertEqual(resp_v3["lousas_ocr_processadas"], 0)
        self.assertEqual(len(resp_v3["lousas_com_falha"]), 1)
        self.assertEqual(
            resp_v3["lousas_com_falha"][0]["mensagem"],
            "Não foi possível ler texto suficiente nesta foto da lousa. Ela continua na fila do celular.",
        )
        self.assertEqual(
            {p.name for p in lousas_dir.iterdir() if p.is_file()},
            {"preexistente_intocavel.jpg"},
        )


if __name__ == "__main__":
    unittest.main()
