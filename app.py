"""
PROGRAMA PRINCIPAL (`MAIN`): `app.py`
=====================================
Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).

Analogia com a Programação Clássica:
Em um programa clássico em Fortran ou C, o `MAIN` é o maestro:
1. Inicializa as estruturas de dados e arquivos em disco (`inicializar_banco`).
2. Entra em um laço contínuo (`serve_forever`) aguardando comandos do operador.
3. Despacha cada comando para a SUB-ROTINA especializada (`rotinas/*`) e devolve JSON.

Hardening de Segurança Aplicado (P0-2, P1-5, P1-6, P2-2, P2-8):
- Escuta exclusivamente em `127.0.0.1`.
- Anti-CSRF: exige `Content-Type: application/json` (`415`) e valida `Host`/`Origin` (`403`).
- Cabeçalhos `Content-Security-Policy`, `X-Frame-Options`, `Referrer-Policy` e `nosniff`.
- Timeout de socket (`15s`), teto de threads simultâneas e sanitização de erros `500`.
- Suporte a `HEAD` e `/api/health` + flag `--open-browser` pós-bind.

Como executar manualmente:
    Windows 11 (PowerShell/CMD):  .venv\\Scripts\\python.exe app.py   (ou iniciar_windows.bat)
    macOS / Linux:                .venv/bin/python app.py
Depois abra no navegador:
    http://127.0.0.1:8765
"""

import base64
import ipaddress
import json
import mimetypes
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Set, Tuple
from urllib.parse import parse_qs, urlparse

from rotinas.agente_estudo import processar_material_antipdf
from rotinas.autenticacao import (
    autenticar_credenciais,
    extrair_cookie_sessao,
    login_obrigatorio,
    modo_vm_estrito,
    montar_header_cookie_sessao,
    revogar_sessao,
    validar_e_renovar_sessao,
    validar_prontidao_login,
)
from rotinas.banco_dados import (
    alternar_item_ferias,
    alternar_resumo_revisado,
    alternar_tarefa_concluida,
    aplicar_grade_periodo,
    atualizar_dominio_resumo,
    atualizar_fonte_resumo,
    criar_disciplina,
    criar_tarefa,
    disparar_notificacao_coord_async,
    editar_disciplina,
    editar_tarefa,
    excluir_disciplina,
    excluir_resumo_antipdf,
    excluir_tarefa,
    executar_virada_semestre,
    exportar_backup_v3,
    exportar_pacote_sync_v31,
    inicializar_banco,
    interagir_fase_prisma,
    listar_catalogo_periodos,
    listar_disciplinas,
    listar_periodos_jornada,
    listar_sugestoes_melhoria,
    listar_tarefas,
    listar_trilha_ferias,
    listar_trilha_ferias_todos_ciclos,
    mediar_item_ferias,
    mediar_tarefa_prisma,
    mesclar_pacote_sincronizacao_v31,
    notificacao_coord_configurada,
    obter_caminho_db,
    obter_disciplina_por_id,
    obter_grafo_prerequisitos_grade,
    obter_pacote_estado_banco,
    obter_perfil_aluno,
    obter_perfil_prisma,
    obter_calibrador_sisu,
    obter_periodo_ativo,
    obter_prefs_update_sistema,
    obter_resumo_por_id,
    registrar_diagnostico_etapa,
    registrar_horas_estudo,
    registrar_sugestao_melhoria,
    registrar_transicao_timer_prisma,
    restaurar_backup_v3,
    rotacionar_curadoria_ferias,
    salvar_anotacoes_resumo,
    salvar_email_aluno,
    salvar_mediacao_aluno,
    salvar_calibrador_sisu,
    salvar_perfil_aluno,
    salvar_prefs_update_sistema,
    salvar_rascunho_prisma,
    salvar_resumo_antipdf,
    zerar_horas_disciplinas,
)
from rotinas.calendario_ics import gerar_ics_cronograma
from rotinas.catalogos import carregar_catalogo_ies_ativo
from rotinas.exportador_pdf import exportar_estudo_para_pdf, gerar_nome_arquivo_pdf
from rotinas.gerar_pdf_exemplo import garantir_pdf_exemplo
from rotinas.glossario_dados import obter_pacote_guia_glossario
from rotinas.leitor_arquivos import (
    extrair_texto_arquivo,
    inferir_titulo_automatico_material,
    limpar_texto_academico,
)
from rotinas.motor_prisma import (
    gerar_comando_socratico_ia,
    gerar_comando_socratico_materia,
    gerar_ponte_professor,
    gerar_ponte_professor_materia,
)
from rotinas.ocr_lousa import (
    EXTENSOES_IMAGEM_PERMITIDAS,
    eh_macos,
    garantir_binario_ocr,
    obter_diretorio_lousas,
    obter_status_buffer_fotos,
    salvar_e_processar_foto_lousa,
)

BASE_DIR = Path(__file__).resolve().parent
INTERFACE_DIR = BASE_DIR / "interface"
EXEMPLOS_DIR = BASE_DIR / "exemplos"
PORTA_PADRAO = int(os.environ.get("PORTA_APP", "8765"))
MAX_PAYLOAD_BYTES = 25 * 1024 * 1024  # Máx 25 MB por requisição autenticada
MAX_PAYLOAD_AUTH_BYTES = 4096  # Máx 4 KB para /api/login e /api/logout (P2-3)
MAX_PAYLOAD_SUGESTAO_BYTES = 8192  # Máx 8 KB para /api/sugestoes (IMP-015 rev. 02 · RN-032)
MAX_THREADS_HTTP = max(4, int(os.environ.get("PRANCHETA_MAX_THREADS", "24")))


def _obter_email_suporte() -> str:
    """Retorna o e-mail opcional de suporte via ambiente (zero e-mail pessoal hardcoded no Git)."""
    return os.environ.get("PRANCHETA_EMAIL_SUPORTE", "").strip()


APP_VERSION_SEMVER = "3.0.0"
_HEX_SHA_RE = re.compile(r"\b([0-9a-fA-F]{7,40})\b")


def obter_info_build_local(prefs_upd: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    Resolve versão ('3.0.0') e build curto (7 chars) 100% offline sem subprocesso nem rede:
    COMMIT.txt -> .git/HEAD -> 'local', identificando modo 'vm' vs 'standalone'.
    """
    raiz = Path(__file__).resolve().parent
    build_curto = "local"

    commit_txt = raiz / "COMMIT.txt"
    if commit_txt.is_file():
        try:
            m = _HEX_SHA_RE.search(commit_txt.read_text(encoding="utf-8", errors="ignore"))
            if m:
                build_curto = m.group(1)[:7].lower()
        except OSError:
            pass

    if build_curto == "local":
        git_head = raiz / ".git" / "HEAD"
        if git_head.is_file():
            try:
                head_raw = git_head.read_text(encoding="utf-8", errors="ignore").strip()
                if head_raw.startswith("ref:"):
                    ref_rel = head_raw.split(":", 1)[1].strip().lstrip("/")
                    ref_file = raiz / ".git" / ref_rel
                    if ref_file.is_file():
                        m = _HEX_SHA_RE.search(ref_file.read_text(encoding="utf-8", errors="ignore"))
                        if m:
                            build_curto = m.group(1)[:7].lower()
                    else:
                        packed = raiz / ".git" / "packed-refs"
                        if packed.is_file():
                            for ln in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
                                if ln.endswith(f" {ref_rel}") and not ln.startswith("#"):
                                    build_curto = ln.split()[0][:7].lower()
                                    break
                else:
                    m = _HEX_SHA_RE.search(head_raw)
                    if m:
                        build_curto = m.group(1)[:7].lower()
            except OSError:
                pass

    req_login = str(os.environ.get("PRANCHETA_REQUIRE_LOGIN", "0")).strip().lower() in (
        "1",
        "true",
        "yes",
    )
    modo_inst = "vm" if req_login else "standalone"
    prefs_resolvidas = prefs_upd if isinstance(prefs_upd, dict) else obter_prefs_update_sistema()
    return {
        "versao": APP_VERSION_SEMVER,
        "build": build_curto,
        "rotulo": f"v{APP_VERSION_SEMVER} · {build_curto}",
        "modo_instalacao": modo_inst,
        "update_configurado": bool(os.environ.get("PRANCHETA_UPDATE_URL", "").strip()),
        "verificar_update_semanal": prefs_resolvidas["verificar_update_semanal"],
        "ultima_verificacao_update": prefs_resolvidas["ultima_verificacao_update"],
    }


def _tupla_semver(versao_str: str) -> Tuple[int, int, int]:
    nums = re.findall(r"\d+", str(versao_str or ""))
    partes = [int(n) for n in nums[:3]]
    while len(partes) < 3:
        partes.append(0)
    return (partes[0], partes[1], partes[2])


def _validar_url_update_https_segura(url_bruta: str) -> str:
    """Valida estritamente URL https:// pública sem userinfo e sem loopback/IP privado (anti-SSRF)."""
    url_limpa = str(url_bruta or "").strip()
    parsed = urlparse(url_limpa)
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("A verificação de atualização aceita apenas URLs https:// públicas válidas.")
    if parsed.username or parsed.password:
        raise ValueError("URL de atualização com credenciais embutidas não é permitida.")
    try:
        porta = parsed.port
    except ValueError as exc:
        raise ValueError("Porta inválida na URL de atualização.") from exc
    if porta not in (None, 443):
        raise ValueError("Apenas a porta padrão HTTPS (443) é permitida na verificação de atualização.")

    host = parsed.hostname.strip().lower().rstrip(".")
    sufixos_bloqueados = (".local", ".localhost", ".internal", ".home", ".lan", ".nip.io", ".xip.io")
    if (
        host in ("localhost", "0.0.0.0", "metadata.google.internal")
        or any(host.endswith(suf) for suf in sufixos_bloqueados)
        or "." not in host
    ):
        raise ValueError("Host local ou interno bloqueado pela política anti-SSRF.")

    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        if re.fullmatch(r"[0-9xXa-fA-F.]+", host):
            raise ValueError("Endereço IP não-padrão bloqueado pela política anti-SSRF.")

    if ip_obj is not None:
        if (
            not ip_obj.is_global
            or ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        ):
            raise ValueError("Endereço IP privado ou loopback bloqueado pela política anti-SSRF.")

    return url_limpa


def _obter_portal_url() -> str:
    """
    Lê exclusivamente PRANCHETA_PORTAL_URL, valida https:// público anti-SSRF
    e rejeita domínios curingas de IP da VM privada, retornando '' se ausente/inválida.
    """
    bruta = os.environ.get("PRANCHETA_PORTAL_URL", "").strip()
    if not bruta:
        return ""
    try:
        url_segura = _validar_url_update_https_segura(bruta)
    except ValueError:
        return ""
    host = (urlparse(url_segura).hostname or "").strip().lower().rstrip(".")
    dominio_curinga_ip = "sslip" + ".io"
    if host == dominio_curinga_ip or host.endswith("." + dominio_curinga_ip):
        return ""
    return url_segura


def verificar_atualizacao_standalone(dados_req: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Consulta sob demanda um manifesto JSON estático de versão (`<= 8 KB`, timeout `4s`),
    nunca executada no boot, com zero telemetria enviada e proteção estrita anti-SSRF.
    """
    payload = dados_req if isinstance(dados_req, dict) else {}
    info_local = obter_info_build_local()
    agora_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    url_candidata = str(
        payload.get("url") or os.environ.get("PRANCHETA_UPDATE_URL") or ""
    ).strip()
    if not url_candidata:
        salvar_prefs_update_sistema({"ultima_verificacao_update": agora_str})
        return {
            "ok": True,
            "status": "nao_configurado",
            "versao_atual": info_local["versao"],
            "build_atual": info_local["build"],
            "versao_remota": "",
            "build_remoto": "",
            "url_download": "",
            "notas": "",
            "verificado_em": agora_str,
        }

    url_segura = _validar_url_update_https_segura(url_candidata)
    host = (urlparse(url_segura).hostname or "").strip().lower().rstrip(".")

    if not hasattr(urllib.request.urlopen, "_mock_name"):
        try:
            infos_dns = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        except OSError:
            salvar_prefs_update_sistema({"ultima_verificacao_update": agora_str})
            return {
                "ok": True,
                "status": "offline_indisponivel",
                "versao_atual": info_local["versao"],
                "build_atual": info_local["build"],
                "versao_remota": "",
                "build_remoto": "",
                "url_download": "",
                "notas": "",
                "verificado_em": agora_str,
            }
        for entry in infos_dns:
            ip_resolvido = ipaddress.ip_address(entry[4][0].split("%", 1)[0])
            if (
                not ip_resolvido.is_global
                or ip_resolvido.is_private
                or ip_resolvido.is_loopback
                or ip_resolvido.is_link_local
                or ip_resolvido.is_reserved
                or ip_resolvido.is_multicast
            ):
                raise ValueError("Host resolveu para IP privado/interno bloqueado pela política anti-SSRF.")

    req = urllib.request.Request(
        url_segura,
        headers={"Accept": "application/json", "User-Agent": "PranchetaCivil-UpdateCheck/3.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            bruto = resp.read(8193)
    except (urllib.error.URLError, TimeoutError, OSError):
        salvar_prefs_update_sistema({"ultima_verificacao_update": agora_str})
        return {
            "ok": True,
            "status": "offline_indisponivel",
            "versao_atual": info_local["versao"],
            "build_atual": info_local["build"],
            "versao_remota": "",
            "build_remoto": "",
            "url_download": "",
            "notas": "",
            "verificado_em": agora_str,
        }

    if len(bruto) > 8192:
        raise ValueError("Resposta de versão excedeu o limite seguro de 8 KB.")
    try:
        remoto = json.loads(bruto.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Manifesto remoto de versão não é um JSON válido.") from exc
    if not isinstance(remoto, dict):
        raise ValueError("Formato inválido no manifesto remoto de versão.")

    versao_remota = str(remoto.get("version") or remoto.get("versao") or "").strip()[:32]
    build_remoto_raw = str(remoto.get("build") or "").strip()[:40]
    m_b = _HEX_SHA_RE.search(build_remoto_raw)
    build_remoto = m_b.group(1)[:7].lower() if m_b else build_remoto_raw[:7].lower()
    url_dl_raw = str(remoto.get("download_url") or remoto.get("url_download") or "").strip()[:300]
    url_download = url_dl_raw if url_dl_raw.lower().startswith("https://") else ""
    notas = str(remoto.get("notes") or remoto.get("notas") or "").strip()[:280]

    tup_rem = _tupla_semver(versao_remota) if versao_remota else _tupla_semver(info_local["versao"])
    tup_loc = _tupla_semver(info_local["versao"])
    if tup_rem > tup_loc:
        status_cmp = "disponivel"
    elif tup_rem < tup_loc:
        status_cmp = "atualizado"
    elif build_remoto and info_local["build"] != "local" and build_remoto != info_local["build"]:
        status_cmp = "disponivel"
    else:
        status_cmp = "atualizado"

    salvar_prefs_update_sistema({"ultima_verificacao_update": agora_str})
    return {
        "ok": True,
        "status": status_cmp,
        "versao_atual": info_local["versao"],
        "build_atual": info_local["build"],
        "versao_remota": versao_remota or info_local["versao"],
        "build_remoto": build_remoto,
        "url_download": url_download,
        "notas": notas,
        "verificado_em": agora_str,
    }


def _caminho_dentro_de(alvo: Path, diretorio_pai: Path) -> bool:
    """Verifica com segurança contra Path Traversal se `alvo` pertence a `diretorio_pai`."""
    try:
        alvo_res = alvo.resolve()
        pai_res = diretorio_pai.resolve()
        return os.path.commonpath([str(alvo_res), str(pai_res)]) == str(pai_res)
    except Exception:
        return False


def _obter_hosts_permitidos(porta: int) -> Set[str]:
    hosts = {
        "127.0.0.1",
        f"127.0.0.1:{porta}",
        "localhost",
        f"localhost:{porta}",
        "[::1]",
        f"[::1]:{porta}",
    }
    extras = os.environ.get("PRANCHETA_ALLOWED_HOSTS", "").strip()
    if extras:
        for h in extras.split(","):
            limpo = h.strip().lower()
            if limpo:
                hosts.add(limpo)
    return hosts


def _obter_origens_permitidas(porta: int) -> Set[str]:
    origens = {
        f"http://127.0.0.1:{porta}",
        f"http://localhost:{porta}",
        "http://127.0.0.1",
        "http://localhost",
    }
    extras = os.environ.get("PRANCHETA_ALLOWED_ORIGINS", "").strip()
    if extras:
        for o in extras.split(","):
            limpo = o.strip().rstrip("/").lower()
            if limpo:
                origens.add(limpo)
    return origens


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer com `daemon_threads` e limite de threads simultâneas (P1-5)."""

    daemon_threads = True

    def __init__(self, server_address, RequestHandlerClass):
        super().__init__(server_address, RequestHandlerClass)
        self._semaforo_threads = threading.BoundedSemaphore(MAX_THREADS_HTTP)

    def process_request(self, request, client_address) -> None:
        if not self._semaforo_threads.acquire(timeout=5.0):
            self.close_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._semaforo_threads.release()


class MaestroRequisicoesHandler(BaseHTTPRequestHandler):
    """Roteador HTTP blindado que conecta a interface visual HTML/JS às sub-rotinas Python."""

    timeout = 15  # Corta conexões ociosas/lentas após 15 segundos (P1-5)

    def log_message(self, format: str, *args) -> None:
        codigo = args[1] if len(args) > 1 else ""
        sys.stdout.write(f"[MAIN] {self.command} {self.path} -> {codigo}\n")
        sys.stdout.flush()

    def _porta_atual(self) -> int:
        return int(getattr(self.server, "server_port", PORTA_PADRAO))

    def _host_servidor_atual(self) -> str:
        addr = getattr(self.server, "server_address", ("127.0.0.1", PORTA_PADRAO))
        if isinstance(addr, (tuple, list)) and addr:
            return str(addr[0])
        return "127.0.0.1"

    def _obter_ip_cliente(self) -> str:
        ip_direto = ""
        if isinstance(self.client_address, (tuple, list)) and self.client_address:
            ip_direto = str(self.client_address[0]).strip()
        if modo_vm_estrito() and ip_direto in ("127.0.0.1", "::1"):
            xff = (self.headers.get("X-Forwarded-For") or "").strip()
            if xff:
                return xff.split(",")[0].strip()
            xri = (self.headers.get("X-Real-IP") or "").strip()
            if xri:
                return xri
        return ip_direto or "127.0.0.1"

    def _autenticar_requisicao(self) -> Tuple[Optional[dict], Optional[str]]:
        """
        Verifica e renova a sessão a partir do cookie HttpOnly.
        Retorna `(dados_sessao_ou_None, set_cookie_renovado_ou_None)`.
        """
        token = extrair_cookie_sessao(self.headers.get("Cookie") or "")
        if not token:
            return None, None
        sessao = validar_e_renovar_sessao(token, renovar=True)
        if not sessao:
            return None, None
        restante = max(1, int(float(sessao["expira_em"]) - time.time()))
        cookie_renovado = montar_header_cookie_sessao(token, limpar=False, max_age=restante)
        return sessao, cookie_renovado

    def _exigir_sessao_se_necessario(self, enviar_corpo: bool = True) -> Tuple[bool, Optional[str]]:
        """
        Retorna `(autorizado, set_cookie_renovado_ou_None)`.
        Quando `login_obrigatorio` está ativo e não há sessão válida, responde 401 JSON.
        """
        sessao, cookie_renovado = self._autenticar_requisicao()
        if not login_obrigatorio(self._host_servidor_atual()):
            return True, cookie_renovado
        if sessao is None:
            self._enviar_json(
                {"erro": "Autenticação necessária.", "codigo": "NAO_AUTENTICADO"},
                HTTPStatus.UNAUTHORIZED,
                enviar_corpo=enviar_corpo,
            )
            return False, None
        return True, cookie_renovado

    def _adicionar_headers_seguranca(self) -> None:
        deny_iframe = os.environ.get("PRANCHETA_DENY_IFRAME", "0").strip() == "1"
        ancestors = "'none'" if deny_iframe else "'self'"
        xfo = "DENY" if deny_iframe else "SAMEORIGIN"
        csp = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            f"frame-ancestors {ancestors}"
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", xfo)
        self.send_header("Content-Security-Policy", csp)

    def _validar_host(self) -> bool:
        """Confere o cabeçalho Host contra a lista permitida (P0-2)."""
        host = (self.headers.get("Host") or "").strip().lower()
        if not host:
            return False
        permitidos = _obter_hosts_permitidos(self._porta_atual())
        return host in permitidos

    def _validar_origem_post(self) -> bool:
        """Confere Origin (e Referer quando Origin ausente) em mutações POST (P0-2)."""
        porta = self._porta_atual()
        permitidas = _obter_origens_permitidas(porta)

        origin = (self.headers.get("Origin") or "").strip().rstrip("/").lower()
        if origin:
            return origin in permitidas

        referer = (self.headers.get("Referer") or "").strip().lower()
        if referer:
            parsed = urlparse(referer)
            origem_ref = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
            return origem_ref in permitidas

        # Clientes locais de teste (sem Origin/Referer) continuam aceitos somente com Host local válido
        return self._validar_host()

    def _enviar_json(
        self,
        dados: object,
        status: int = HTTPStatus.OK,
        enviar_corpo: bool = True,
        headers_extra: Optional[Dict[str, str]] = None,
    ) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        if headers_extra:
            for k, v in headers_extra.items():
                self.send_header(k, v)
        elif getattr(self, "_cookie_sessao_renovado", None):
            self.send_header("Set-Cookie", self._cookie_sessao_renovado)
        self._adicionar_headers_seguranca()
        self.end_headers()
        if enviar_corpo:
            self.wfile.write(corpo)

    def _validar_content_type_json(self) -> None:
        ctype_bruto = (self.headers.get("Content-Type") or "").strip().lower()
        ctype_base = ctype_bruto.split(";", 1)[0].strip()
        if ctype_base != "application/json":
            raise PermissionError("UNSUPPORTED_MEDIA_TYPE")

    def _ler_json_entrada(self, limite_bytes: int = MAX_PAYLOAD_BYTES) -> dict:
        self._validar_content_type_json()

        tamanho = int(self.headers.get("Content-Length", "0"))
        if tamanho < 0:
            raise ValueError("Content-Length inválido.")
        if tamanho == 0:
            return {}
        if tamanho > limite_bytes:
            raise OverflowError(
                f"Payload excede o limite de segurança ({limite_bytes} bytes)."
            )
        bruto = self.rfile.read(tamanho)
        try:
            objeto = json.loads(bruto.decode("utf-8"))
        except Exception as exc:
            raise ValueError("Corpo JSON malformado.") from exc
        if not isinstance(objeto, dict):
            raise ValueError("O corpo JSON deve ser um objeto.")
        return objeto

    def _servir_arquivo_seguro(
        self,
        caminho_arquivo: Path,
        base_permitida: Path,
        download: bool = False,
        enviar_corpo: bool = True,
    ) -> None:
        if (
            not _caminho_dentro_de(caminho_arquivo, base_permitida)
            or not caminho_arquivo.exists()
            or not caminho_arquivo.is_file()
        ):
            self._enviar_json(
                {"erro": "Arquivo não encontrado."},
                HTTPStatus.NOT_FOUND,
                enviar_corpo=enviar_corpo,
            )
            return

        tipo_mime, _ = mimetypes.guess_type(str(caminho_arquivo))
        tipo_mime = tipo_mime or "application/octet-stream"
        if tipo_mime.startswith("text/") or tipo_mime in (
            "application/javascript",
            "application/json",
        ):
            tipo_mime += "; charset=utf-8"

        conteudo = caminho_arquivo.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", tipo_mime)
        self.send_header("Content-Length", str(len(conteudo)))
        self.send_header("Cache-Control", "no-cache")
        self._adicionar_headers_seguranca()
        if download:
            self.send_header(
                "Content-Disposition", f'attachment; filename="{caminho_arquivo.name}"'
            )
        self.end_headers()
        if enviar_corpo:
            self.wfile.write(conteudo)

    # ==========================================================================
    # SUPORTE A HEAD & HEALTH-CHECK (P1-6 / P2-8)
    # ==========================================================================
    def do_HEAD(self) -> None:
        self._processar_leitura(enviar_corpo=False)

    def do_GET(self) -> None:
        self._processar_leitura(enviar_corpo=True)

    def _processar_leitura(self, enviar_corpo: bool = True) -> None:
        self._cookie_sessao_renovado = None  # P2-3: reinicia estado por requisição
        if not self._validar_host():
            self._enviar_json(
                {"erro": "Host não autorizado."},
                HTTPStatus.FORBIDDEN,
                enviar_corpo=enviar_corpo,
            )
            return

        parsed_url = urlparse(self.path)
        rota = parsed_url.path
        query_params = parse_qs(parsed_url.query)

        if rota == "/api/health":
            self._enviar_json(
                {"ok": True, "status": "healthy"},
                HTTPStatus.OK,
                enviar_corpo=enviar_corpo,
            )
            return

        if rota == "/api/sessao":
            obrig = login_obrigatorio(self._host_servidor_atual())
            sessao, cookie_renovado = self._autenticar_requisicao()
            hdrs_extra = {"Set-Cookie": cookie_renovado} if cookie_renovado else None
            self._enviar_json(
                {
                    "login_obrigatorio": obrig,
                    "autenticado": sessao is not None,
                    "usuario": sessao["usuario"] if sessao else None,
                },
                HTTPStatus.OK,
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_extra,
            )
            return

        # Arquivos públicos da tela de login / shell da interface
        if rota in ("/", "/index.html"):
            self._servir_arquivo_seguro(
                INTERFACE_DIR / "index.html",
                INTERFACE_DIR,
                enviar_corpo=enviar_corpo,
            )
            return

        if rota in (
            "/style.css",
            "/script.js",
            "/favicon.ico",
            "/apple-touch-icon.png",
            "/icon-512.png",
            "/manifest.json",
        ):
            self._servir_arquivo_seguro(
                INTERFACE_DIR / rota.lstrip("/"),
                INTERFACE_DIR,
                enviar_corpo=enviar_corpo,
            )
            return

        # A partir daqui, TODAS as rotas (/api/*, /lousas/*, /exemplos/*, etc.) exigem sessão quando ativo
        autorizado, cookie_renovado = self._exigir_sessao_se_necessario(enviar_corpo=enviar_corpo)
        if not autorizado:
            return
        hdrs_sessao = {"Set-Cookie": cookie_renovado} if cookie_renovado else None

        if rota == "/api/estado":
            modo_leve = str((query_params.get("leve") or [""])[0]).strip().lower() in (
                "1",
                "true",
                "sim",
            )
            pacote_db = obter_pacote_estado_banco(modo_leve=modo_leve)
            prefs_upd_db = pacote_db.pop("_prefs_update", None)
            resposta_estado: Dict[str, Any] = {
                **pacote_db,
                "buffer_fotos": obter_status_buffer_fotos(),
                "email_suporte": _obter_email_suporte(),
                "notificacao_coord_ativa": notificacao_coord_configurada(),
                "sistema_build": obter_info_build_local(prefs_upd=prefs_upd_db),
                "portal_publico_url": _obter_portal_url(),
            }
            if not modo_leve:
                exemplos = []
                if EXEMPLOS_DIR.exists():
                    for arq in sorted(EXEMPLOS_DIR.iterdir()):
                        if arq.suffix.lower() in (".pdf", ".txt", ".png", ".jpg", ".jpeg"):
                            exemplos.append(
                                {
                                    "nome": arq.name,
                                    "extensao": arq.suffix.lower(),
                                    "url_download": f"/exemplos/{arq.name}",
                                }
                            )
                resposta_estado["guia_glossario"] = obter_pacote_guia_glossario()
                resposta_estado["exemplos"] = exemplos
                resposta_estado["periodos_jornada"] = listar_periodos_jornada()
                resposta_estado["catalogo_ies"] = carregar_catalogo_ies_ativo()
            self._enviar_json(
                resposta_estado,
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota == "/api/guia-glossario":
            self._enviar_json(
                {"ok": True, **obter_pacote_guia_glossario()},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota == "/api/cronograma/calendario.ics":
            ics_bytes = gerar_ics_cronograma(listar_tarefas())
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/calendar; charset=utf-8")
            self.send_header("Content-Length", str(len(ics_bytes)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Disposition", 'attachment; filename="prancheta_civil_cronograma.ics"'
            )
            if cookie_renovado:
                self.send_header("Set-Cookie", cookie_renovado)
            self._adicionar_headers_seguranca()
            self.end_headers()
            if enviar_corpo:
                self.wfile.write(ics_bytes)
            return

        if rota == "/api/backup-json":
            pacote_backup = exportar_backup_v3()
            corpo = json.dumps(pacote_backup, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Disposition", 'attachment; filename="prancheta_civil_backup_v3.json"'
            )
            if cookie_renovado:
                self.send_header("Set-Cookie", cookie_renovado)
            self._adicionar_headers_seguranca()
            self.end_headers()
            if enviar_corpo:
                self.wfile.write(corpo)
            return

        if rota == "/api/sync/exportar":
            pacote_sync = exportar_pacote_sync_v31()
            corpo_sync = json.dumps(pacote_sync, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo_sync)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Disposition", 'attachment; filename="prancheta_civil.prancheta-sync.json"'
            )
            if cookie_renovado:
                self.send_header("Set-Cookie", cookie_renovado)
            self._adicionar_headers_seguranca()
            self.end_headers()
            if enviar_corpo:
                self.wfile.write(corpo_sync)
            return

        if rota == "/api/disciplinas/grafo-prerequisitos":
            self._enviar_json(
                obter_grafo_prerequisitos_grade(),
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/prisma/ponte-humana/"):
            id_str = Path(rota.replace("/api/prisma/ponte-humana/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de estudo inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            estudo_obj = obter_resumo_por_id(int(id_str))
            if not estudo_obj:
                self._enviar_json(
                    {"erro": "Estudo não encontrado."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            if estudo_obj.get("disciplina_id") and not (
                estudo_obj.get("disciplina_professor_nome") or estudo_obj.get("disciplina_professor_email")
            ):
                disc_obj = obter_disciplina_por_id(int(estudo_obj["disciplina_id"]))
                if disc_obj:
                    estudo_obj["disciplina_professor_nome"] = disc_obj.get("professor_nome", "")
                    estudo_obj["disciplina_professor_email"] = disc_obj.get("professor_email", "")
            ponte_h = gerar_ponte_professor(
                estudo_obj,
                estudo_obj.get("estacoes_prisma") or [],
                obter_perfil_prisma(),
                perfil_aluno=obter_perfil_aluno(),
                portal_url=_obter_portal_url(),
            )
            self._enviar_json(
                {"ok": True, **ponte_h},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/prisma/ponte-humana-materia/"):
            id_str = Path(rota.replace("/api/prisma/ponte-humana-materia/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de disciplina inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            disc_obj = obter_disciplina_por_id(int(id_str))
            if not disc_obj:
                self._enviar_json(
                    {"erro": "Disciplina não encontrada."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            ponte_mat = gerar_ponte_professor_materia(
                disc_obj,
                perfil_aluno=obter_perfil_aluno(),
                portal_url=_obter_portal_url(),
            )
            self._enviar_json(
                {"ok": True, **ponte_mat},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/prisma/comando-ia/"):
            id_str = Path(rota.replace("/api/prisma/comando-ia/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de estudo inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            estudo_obj = obter_resumo_por_id(int(id_str))
            if not estudo_obj:
                self._enviar_json(
                    {"erro": "Estudo não encontrado."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            cmd_ia = gerar_comando_socratico_ia(
                estudo_obj,
                estudo_obj.get("estacoes_prisma") or [],
                obter_perfil_prisma(),
            )
            self._enviar_json(
                {"ok": True, **cmd_ia},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/prisma/comando-ia-materia/"):
            id_str = Path(rota.replace("/api/prisma/comando-ia-materia/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de disciplina inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            disc_obj = obter_disciplina_por_id(int(id_str))
            if not disc_obj:
                self._enviar_json(
                    {"erro": "Disciplina não encontrada."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            cmd_mat = gerar_comando_socratico_materia(disc_obj, obter_perfil_prisma())
            self._enviar_json(
                {"ok": True, **cmd_mat},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota == "/api/disciplinas/catalogo-periodos":
            self._enviar_json(
                {
                    "ok": True,
                    "ciclos": listar_catalogo_periodos(),
                    "periodos": listar_periodos_jornada(),
                    "periodo_ativo": obter_periodo_ativo(),
                },
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota == "/api/sugestoes":
            self._enviar_json(
                {
                    "ok": True,
                    "sugestoes": listar_sugestoes_melhoria(),
                    "email_suporte": _obter_email_suporte(),
                },
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/antipdf/resumo/"):
            id_str = Path(rota.replace("/api/antipdf/resumo/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de estudo inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            estudo_obj = obter_resumo_por_id(int(id_str))
            if not estudo_obj:
                self._enviar_json(
                    {"erro": "Estudo não encontrado."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            self._enviar_json(
                {"ok": True, "resumo": estudo_obj},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/api/antipdf/exportar-pdf/"):
            id_str = Path(rota.replace("/api/antipdf/exportar-pdf/", "")).name
            if not id_str.isdigit():
                self._enviar_json(
                    {"erro": "ID de estudo inválido."},
                    HTTPStatus.BAD_REQUEST,
                    enviar_corpo=enviar_corpo,
                )
                return
            estudo_obj = obter_resumo_por_id(int(id_str))
            if not estudo_obj:
                self._enviar_json(
                    {"erro": "Estudo não encontrado."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            pdf_bytes = exportar_estudo_para_pdf(estudo_obj)
            nome_pdf = gerar_nome_arquivo_pdf(str(estudo_obj.get("titulo") or "Estudo"))
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Length", str(len(pdf_bytes)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Disposition", f'attachment; filename="{nome_pdf}"')
            if cookie_renovado:
                self.send_header("Set-Cookie", cookie_renovado)
            self._adicionar_headers_seguranca()
            self.end_headers()
            if enviar_corpo:
                self.wfile.write(pdf_bytes)
            return

        if rota.startswith("/api/exemplo-texto/"):
            nome_arq = Path(rota.replace("/api/exemplo-texto/", "")).name
            if nome_arq == "p0_vestibular":
                texto_p0 = (
                    "Simulado P0 Vestibular Engenharia Civil (Clean-Room INEP/MEC)\n"
                    "Um reservatório aberto de água (rho = 1000 kg/m³, g = 10 m/s²) possui profundidade h = 6,0 m, "
                    "sob pressão atmosférica local P_atm = 100 kPa. Para dimensionar a válvula de fundo e verificar a "
                    "subpressão estrutural na base da barragem, qual é a pressão absoluta (em kPa) no fundo?\n"
                    "A) 60 kPa\n"
                    "B) 100 kPa\n"
                    "C) 160 kPa\n"
                    "D) 600 kPa\n"
                    "E) 1.600 kPa\n"
                )
                self._enviar_json(
                    {
                        "nome": "p0_vestibular.txt",
                        "titulo": "Simulado P0 Vestibular · Lei de Stevin & Empuxo",
                        "disciplina": "Física — Mecânica, Hidrostática & Energia",
                        "texto": texto_p0,
                    },
                    enviar_corpo=enviar_corpo,
                    headers_extra=hdrs_sessao,
                )
                return
            caminho = EXEMPLOS_DIR / nome_arq
            if not _caminho_dentro_de(caminho, EXEMPLOS_DIR) or not caminho.is_file():
                self._enviar_json(
                    {"erro": "Exemplo não encontrado."},
                    HTTPStatus.NOT_FOUND,
                    enviar_corpo=enviar_corpo,
                )
                return
            info = extrair_texto_arquivo(caminho.name, caminho.read_bytes())
            self._enviar_json(
                {"nome": caminho.name, **info},
                enviar_corpo=enviar_corpo,
                headers_extra=hdrs_sessao,
            )
            return

        if rota.startswith("/exemplos/"):
            nome_arq = Path(rota.replace("/exemplos/", "")).name
            eh_img = Path(nome_arq).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            self._servir_arquivo_seguro(
                EXEMPLOS_DIR / nome_arq,
                EXEMPLOS_DIR,
                download=not eh_img,
                enviar_corpo=enviar_corpo,
            )
            return

        if rota.startswith("/lousas/"):
            nome_img = Path(rota.replace("/lousas/", "")).name
            lousas_dir = obter_diretorio_lousas()
            self._servir_arquivo_seguro(
                lousas_dir / nome_img,
                lousas_dir,
                download=False,
                enviar_corpo=enviar_corpo,
            )
            return

        if modo_vm_estrito() and rota in ("/iphone.html", "/iphone.js", "/mockup.html"):
            self._enviar_json(
                {"erro": "Recurso não disponível neste ambiente."},
                HTTPStatus.NOT_FOUND,
                enviar_corpo=enviar_corpo,
            )
            return

        nome_rel = rota.lstrip("/")
        self._servir_arquivo_seguro(
            INTERFACE_DIR / nome_rel,
            INTERFACE_DIR,
            enviar_corpo=enviar_corpo,
        )

    # ==========================================================================
    # ROTAS DE AÇÃO E GRAVAÇÃO (POST)
    # ==========================================================================
    def do_POST(self) -> None:
        self._cookie_sessao_renovado = None  # P2-3: reinicia estado por requisição
        if not self._validar_host() or not self._validar_origem_post():
            self._enviar_json(
                {"erro": "Origem ou Host não autorizado (proteção anti-CSRF)."},
                HTTPStatus.FORBIDDEN,
            )
            return

        parsed_url = urlparse(self.path)
        rota = parsed_url.path
        query_params = parse_qs(parsed_url.query)
        try:
            # 1. Valida Content-Type JSON antes de autenticar ou ler corpo (P0-2)
            self._validar_content_type_json()

            # 2. Rotas de autenticação (públicas, porém protegidas por Host/Origin + JSON + teto 4 KB)
            if rota == "/api/login":
                dados = self._ler_json_entrada(limite_bytes=MAX_PAYLOAD_AUTH_BYTES)
                usuario = str(dados.get("usuario", ""))
                senha = str(dados.get("senha", ""))
                ip_cli = self._obter_ip_cliente()
                status_auth, payload, token = autenticar_credenciais(usuario, senha, ip_cli)
                hdrs_extra: Dict[str, str] = {}
                if status_auth == 200 and token:
                    hdrs_extra["Set-Cookie"] = montar_header_cookie_sessao(token, limpar=False)
                elif status_auth == 429 and payload.get("bloqueado_segundos"):
                    hdrs_extra["Retry-After"] = str(payload["bloqueado_segundos"])
                self._enviar_json(payload, status_auth, headers_extra=hdrs_extra or None)
                return

            if rota == "/api/logout":
                self._ler_json_entrada(limite_bytes=MAX_PAYLOAD_AUTH_BYTES)
                token_atual = extrair_cookie_sessao(self.headers.get("Cookie") or "")
                if token_atual:
                    revogar_sessao(token_atual)
                self._enviar_json(
                    {"ok": True, "autenticado": False},
                    HTTPStatus.OK,
                    headers_extra={"Set-Cookie": montar_header_cookie_sessao("", limpar=True)},
                )
                return

            # 3. Demais rotas POST exigem sessão ativa quando login obrigatório está ligado
            autorizado, cookie_renovado = self._exigir_sessao_se_necessario(enviar_corpo=True)
            if not autorizado:
                return
            self._cookie_sessao_renovado = cookie_renovado

            limite_post = (
                MAX_PAYLOAD_SUGESTAO_BYTES
                if rota == "/api/sugestoes"
                else MAX_PAYLOAD_BYTES
            )
            dados = self._ler_json_entrada(limite_bytes=limite_post)

            # --- CONFIGURAÇÕES & PERFIL DO ALUNO PÓS-LOGIN (P1-B / IMP-014 / IMP-015 / IMP-015b) ---
            if rota == "/api/configuracoes":
                chaves_perfil = (
                    "nome_aluno",
                    "email_aluno",
                    "instituicao_aluno",
                    "unidade_aluno",
                    "ra_turma_aluno",
                    "objetivo_aluno",
                    "periodo_ativo",
                    "aceite_lgpd_perfil",
                )
                chaves_academicas = (
                    "nome_aluno",
                    "email_aluno",
                    "instituicao_aluno",
                    "unidade_aluno",
                    "ra_turma_aluno",
                    "objetivo_aluno",
                    "aceite_lgpd_perfil",
                )
                tem_chaves_perfil = any(k in dados for k in chaves_perfil)
                tem_sisu = "calibrador_sisu" in dados
                tem_prefs_update = any(
                    k in dados for k in ("verificar_update_semanal", "ultima_verificacao_update")
                )
                if tem_sisu:
                    calibrador_atual = salvar_calibrador_sisu(dados.get("calibrador_sisu") or {})
                else:
                    calibrador_atual = obter_calibrador_sisu()

                if tem_prefs_update:
                    prefs_upd = salvar_prefs_update_sistema(dados)
                else:
                    prefs_upd = obter_prefs_update_sistema()

                if tem_chaves_perfil:
                    perfil_atualizado = salvar_perfil_aluno(dados)
                    if (
                        any(k in dados for k in chaves_academicas)
                        and perfil_atualizado.get("aceite_lgpd_perfil") == "1"
                    ):
                        disparar_notificacao_coord_async("perfil", perfil_atualizado)
                elif not tem_sisu and not tem_prefs_update:
                    salvar_email_aluno(str(dados.get("email_aluno", "")))
                    perfil_atualizado = obter_perfil_aluno()
                else:
                    perfil_atualizado = obter_perfil_aluno()

                self._enviar_json(
                    {
                        "ok": True,
                        "email_aluno": perfil_atualizado["email_aluno"],
                        "periodo_ativo": perfil_atualizado["periodo_ativo"],
                        "perfil_aluno": perfil_atualizado,
                        "calibrador_sisu": calibrador_atual,
                        "prefs_update": prefs_upd,
                        "sistema_build": obter_info_build_local(),
                    }
                )
                return

            if rota == "/api/sistema/verificar-atualizacao":
                res_upd = verificar_atualizacao_standalone(dados)
                self._enviar_json(res_upd)
                return

            if rota == "/api/sugestoes":
                sessao_atual, _ = self._autenticar_requisicao()
                usuario_atual = str(sessao_atual["usuario"]) if sessao_atual else "local"
                criada = registrar_sugestao_melhoria(dados, usuario_sessao=usuario_atual)
                if criada.get("aceita_retorno"):
                    disparar_notificacao_coord_async("sugestao", criada)
                self._enviar_json(
                    {
                        "ok": True,
                        "sugestao": criada,
                        "texto_formatado": criada["texto_formatado"],
                        "perfil_aluno": obter_perfil_aluno(),
                        "email_suporte": _obter_email_suporte(),
                    },
                    HTTPStatus.CREATED,
                )
                return

            # --- DISCIPLINAS ---
            if rota == "/api/disciplinas":
                nome = str(dados.get("nome", "")).strip()
                if not nome:
                    raise ValueError("Informe o nome da disciplina.")
                nova = criar_disciplina(
                    nome=nome,
                    semestre=str(dados.get("semestre", "5º Semestre")),
                    eixo=str(dados.get("eixo", "Estruturas")),
                    pct_teoria=int(dados.get("pct_teoria", 30)),
                    cor=str(dados.get("cor", "#2563eb")),
                    periodo_codigo=dados.get("periodo_codigo"),
                    status_grade=dados.get("status_grade"),
                    prerequisitos=dados.get("prerequisitos"),
                    professor_nome=dados.get("professor_nome"),
                    professor_email=dados.get("professor_email"),
                )
                self._enviar_json({"ok": True, "disciplina": nova}, HTTPStatus.CREATED)
                return

            if rota == "/api/disciplinas/horas":
                disc_id = int(dados["disciplina_id"])
                minutos = float(dados.get("minutos", 30))
                if minutos <= 0 or minutos > 1440:
                    raise ValueError("Informe uma duração entre 1 e 1440 minutos.")
                atualizada = registrar_horas_estudo(disc_id, minutos)
                self._enviar_json({"ok": True, "disciplina": atualizada})
                return

            if rota == "/api/disciplinas/zerar-horas":
                if dados.get("confirmar") is not True:
                    raise ValueError(
                        "Confirmação obrigatória ausente: envie {'confirmar': true} para zerar as horas."
                    )
                raw_did = dados.get("disciplina_id")
                alvo_did = int(raw_did) if raw_did not in (None, "") else None
                try:
                    res_z = zerar_horas_disciplinas(alvo_did)
                except LookupError as exc:
                    self._enviar_json({"erro": str(exc)}, HTTPStatus.NOT_FOUND)
                    return
                self._enviar_json(res_z)
                return

            if rota == "/api/disciplinas/editar":
                nome = str(dados.get("nome", "")).strip()
                if not nome:
                    raise ValueError("Informe o nome da disciplina.")
                editada = editar_disciplina(
                    disciplina_id=int(dados["id"]),
                    nome=nome,
                    semestre=str(dados.get("semestre", "5º Semestre")),
                    eixo=str(dados.get("eixo", "Estruturas")),
                    pct_teoria=int(dados.get("pct_teoria", 30)),
                    cor=str(dados.get("cor", "#2563eb")),
                    periodo_codigo=dados.get("periodo_codigo"),
                    status_grade=dados.get("status_grade"),
                    prerequisitos=dados.get("prerequisitos"),
                    professor_nome=dados.get("professor_nome"),
                    professor_email=dados.get("professor_email"),
                )
                if not editada:
                    self._enviar_json({"erro": "Disciplina não encontrada."}, HTTPStatus.NOT_FOUND)
                    return
                self._enviar_json({"ok": True, "disciplina": editada})
                return

            if rota == "/api/disciplinas/excluir":
                removida = excluir_disciplina(int(dados["id"]))
                self._enviar_json({"ok": removida})
                return

            if rota == "/api/disciplinas/aplicar-periodo":
                alvo_periodo = str(
                    dados.get("periodo_codigo") or dados.get("ciclo_id") or ""
                ).strip()
                definir_ativo_raw = dados.get("definir_como_ativo", False)
                if isinstance(definir_ativo_raw, str):
                    definir_ativo = definir_ativo_raw.strip().lower() in ("1", "true", "sim", "yes")
                else:
                    definir_ativo = bool(definir_ativo_raw)
                res_ciclo = aplicar_grade_periodo(
                    alvo_periodo, definir_como_ativo=definir_ativo
                )
                self._enviar_json(res_ciclo)
                return

            if rota == "/api/ferias/alternar":
                item = alternar_item_ferias(int(dados["id"]))
                self._enviar_json({"ok": True, "item": item})
                return

            if rota == "/api/ferias/rotacionar":
                meta = rotacionar_curadoria_ferias()
                self._enviar_json(
                    {
                        "ok": True,
                        "ferias_meta": meta,
                        "ferias": listar_trilha_ferias(),
                        "ferias_todos_ciclos": listar_trilha_ferias_todos_ciclos(),
                    }
                )
                return

            # --- TAREFAS E CRONOGRAMA ---
            if rota == "/api/tarefas":
                titulo = str(dados.get("titulo", "")).strip()
                if not titulo:
                    raise ValueError("Informe o título da tarefa, lista ou prova.")
                nova_tarefa = criar_tarefa(
                    disciplina_id=int(dados["disciplina_id"]),
                    titulo=titulo,
                    tipo=str(dados.get("tipo", "Lista de Cálculo")),
                    prazo=str(dados.get("prazo", "")),
                    prioridade=str(dados.get("prioridade", "Média")),
                    tempo_estimado_min=int(dados.get("tempo_estimado_min", 60)),
                )
                self._enviar_json({"ok": True, "tarefa": nova_tarefa}, HTTPStatus.CREATED)
                return

            if rota == "/api/tarefas/alternar":
                atualizada = alternar_tarefa_concluida(int(dados["id"]))
                self._enviar_json({"ok": True, "tarefa": atualizada})
                return

            if rota == "/api/tarefas/editar":
                titulo = str(dados.get("titulo", "")).strip()
                if not titulo:
                    raise ValueError("Informe o título da tarefa, lista ou prova.")
                editada = editar_tarefa(
                    tarefa_id=int(dados["id"]),
                    disciplina_id=int(dados["disciplina_id"]),
                    titulo=titulo,
                    tipo=str(dados.get("tipo", "Lista de Cálculo")),
                    prazo=str(dados.get("prazo", "")),
                    prioridade=str(dados.get("prioridade", "Média")),
                    tempo_estimado_min=int(dados.get("tempo_estimado_min", 60)),
                )
                if not editada:
                    self._enviar_json({"erro": "Tarefa não encontrada."}, HTTPStatus.NOT_FOUND)
                    return
                self._enviar_json({"ok": True, "tarefa": editada})
                return

            if rota == "/api/tarefas/excluir":
                removida = excluir_tarefa(int(dados["id"]))
                self._enviar_json({"ok": removida})
                return

            # --- MÓDULO "ANTI-PDF" & INGESTÃO DE LOUSA COM RAPIDOCR ---
            if rota in ("/api/antipdf/processar", "/api/antipdf/exemplo-lousa"):
                disciplina_id = dados.get("disciplina_id")
                titulo = str(dados.get("titulo", "")).strip()
                texto_colado = str(dados.get("texto", "")).strip()
                arquivo_nome = str(dados.get("arquivo_nome", "")).strip()
                arquivo_base64 = str(dados.get("arquivo_base64", "")).strip()
                flag_prova = 1 if dados.get("flag_prova") else 0

                if rota == "/api/antipdf/exemplo-lousa":
                    foto_ex = EXEMPLOS_DIR / "foto_lousa_solos.png"
                    if not foto_ex.exists():
                        raise ValueError("Imagem foto_lousa_solos.png não encontrada em exemplos/.")
                    arquivo_nome = foto_ex.name
                    arquivo_base64 = base64.b64encode(foto_ex.read_bytes()).decode("ascii")
                    flag_prova = 1
                    if not titulo:
                        titulo = "Lousa Aula 07: Perfil Estratificado & NA (Terzaghi)"

                disciplinas = listar_disciplinas()
                disc_obj = next(
                    (d for d in disciplinas if str(d["id"]) == str(disciplina_id)),
                    None,
                )
                if rota == "/api/antipdf/exemplo-lousa" and not disc_obj:
                    disc_obj = next(
                        (d for d in disciplinas if "solos" in d["nome"].lower()),
                        disciplinas[0] if disciplinas else None,
                    )
                    if disc_obj:
                        disciplina_id = disc_obj["id"]

                periodo_ctx = str(
                    dados.get("periodo_codigo")
                    or (disc_obj.get("periodo_codigo") if disc_obj else "")
                    or obter_periodo_ativo()
                )
                disc_nome = disc_obj["nome"] if disc_obj else f"Engenharia Civil ({periodo_ctx})"
                pct_teoria = disc_obj["pct_teoria"] if disc_obj else 30
                pct_calculo = disc_obj["pct_calculo"] if disc_obj else 70

                tipo_fonte = "pdf_txt"
                url_imagem = ""
                ocr_meta = {}

                if arquivo_base64 and arquivo_nome:
                    if "," in arquivo_base64:
                        arquivo_base64 = arquivo_base64.split(",", 1)[1]
                    try:
                        bytes_arq = base64.b64decode(arquivo_base64, validate=False)
                    except Exception as b64_err:
                        raise ValueError("Arquivo em Base64 inválido.") from b64_err

                    ext = arquivo_nome.lower().rsplit(".", 1)[-1] if "." in arquivo_nome else ""

                    if ext in EXTENSOES_IMAGEM_PERMITIDAS:
                        info_ocr = salvar_e_processar_foto_lousa(arquivo_nome, bytes_arq)
                        texto_final = str(info_ocr["texto"])
                        tipo_fonte = "lousa"
                        url_imagem = str(info_ocr["url_imagem"])
                        ocr_meta = {
                            "confianca_media": info_ocr["confianca_media"],
                            "total_linhas": info_ocr["total_linhas"],
                            "total_quadros": info_ocr.get("total_quadros", 1),
                            "motor": info_ocr["motor"],
                            "pins": info_ocr["pins"],
                        }
                        origem = f"Lousa: {arquivo_nome} (OCR {info_ocr['confianca_media']}%)"
                        if not titulo:
                            titulo = inferir_titulo_automatico_material(
                                texto_final,
                                arquivo_nome=arquivo_nome,
                                tipo_fonte="lousa",
                                disciplina_nome=disc_nome,
                            )
                    else:
                        info_leitura = extrair_texto_arquivo(arquivo_nome, bytes_arq)
                        texto_final = str(info_leitura["texto"])
                        origem = f"{arquivo_nome} ({info_leitura['metodo']})"
                        if not titulo:
                            titulo = inferir_titulo_automatico_material(
                                texto_final,
                                arquivo_nome=arquivo_nome,
                                tipo_fonte="pdf_txt",
                                disciplina_nome=disc_nome,
                            )
                else:
                    texto_final = limpar_texto_academico(texto_colado)
                    origem = "Texto colado diretamente"
                    if not titulo:
                        titulo = inferir_titulo_automatico_material(
                            texto_final,
                            arquivo_nome="",
                            tipo_fonte="pdf_txt",
                            disciplina_nome=disc_nome,
                        )

                resultado = processar_material_antipdf(
                    texto=texto_final,
                    titulo=titulo,
                    disciplina_nome=disc_nome,
                    pct_teoria=pct_teoria,
                    pct_calculo=pct_calculo,
                    tipo_fonte=tipo_fonte,
                    pins_ocr=ocr_meta.get("pins") if isinstance(ocr_meta, dict) else None,
                    periodo_codigo=periodo_ctx,
                )

                salvo = salvar_resumo_antipdf(
                    disciplina_id=int(disciplina_id) if disciplina_id else None,
                    titulo=titulo,
                    origem_arquivo=origem,
                    texto_original=texto_final,
                    resultado_estudo=resultado,
                    tipo_fonte=tipo_fonte,
                    url_imagem=url_imagem,
                    ocr_meta=ocr_meta,
                    flag_prova=flag_prova,
                )
                self._enviar_json({"ok": True, "resumo": salvo}, HTTPStatus.CREATED)
                return

            if rota == "/api/antipdf/atualizar-fonte":
                resumo_id = int(dados["id"])
                texto_corrigido = limpar_texto_academico(str(dados.get("texto_corrigido", "")))
                if len(texto_corrigido) < 40:
                    raise ValueError("O texto corrigido precisa ter ao menos 40 caracteres.")
                resumo_atual = obter_resumo_por_id(resumo_id)
                if not resumo_atual:
                    self._enviar_json({"erro": "Estudo não encontrado."}, HTTPStatus.NOT_FOUND)
                    return
                novo_titulo = str(dados.get("titulo") or resumo_atual["titulo"]).strip()
                ocr_m = resumo_atual.get("ocr_meta") or {}
                disc_reproc = (
                    obter_disciplina_por_id(int(resumo_atual["disciplina_id"]))
                    if resumo_atual.get("disciplina_id")
                    else None
                )
                periodo_reproc = str(
                    dados.get("periodo_codigo")
                    or (disc_reproc.get("periodo_codigo") if disc_reproc else "")
                    or obter_periodo_ativo()
                )
                disc_nome = str(
                    resumo_atual.get("disciplina_nome") or f"Engenharia Civil ({periodo_reproc})"
                )
                resultado_reproc = processar_material_antipdf(
                    texto=texto_corrigido,
                    titulo=novo_titulo,
                    disciplina_nome=disc_nome,
                    tipo_fonte=str(resumo_atual.get("tipo_fonte") or "pdf_txt"),
                    pins_ocr=ocr_m.get("pins") if isinstance(ocr_m, dict) else None,
                    periodo_codigo=periodo_reproc,
                )
                resp = atualizar_fonte_resumo(
                    resumo_id=resumo_id,
                    texto_corrigido=texto_corrigido,
                    titulo=novo_titulo,
                    resultado_estudo=resultado_reproc,
                )
                self._enviar_json(resp)
                return

            if rota == "/api/prisma/interagir-fase":
                resp = interagir_fase_prisma(int(dados["resumo_id"]), dados)
                self._enviar_json(resp)
                return

            if rota == "/api/prisma/salvar-rascunho":
                resp = salvar_rascunho_prisma(
                    resumo_id=int(dados["resumo_id"]),
                    campo=str(dados.get("campo", "")),
                    valor=dados.get("valor"),
                    estacao_idx=dados.get("estacao_idx"),
                    checks_pre_saida=dados.get("checks_pre_saida"),
                    nivel_pista_usado=dados.get("nivel_pista_usado"),
                )
                self._enviar_json(resp)
                return

            if rota == "/api/prisma/ferias-mediar":
                resp = mediar_item_ferias(
                    item_id=int(dados["item_id"]),
                    reflexao_aluno=str(dados.get("reflexao_aluno", "")),
                    criar_estudo_biblioteca=bool(dados.get("criar_estudo_biblioteca", False)),
                    tempo_reflexao_seg=float(dados.get("tempo_reflexao_seg", 10.0) or 10.0),
                )
                self._enviar_json(resp)
                return

            if rota == "/api/prisma/tarefa-mediar":
                resp = mediar_tarefa_prisma(
                    tarefa_id=int(dados["tarefa_id"]),
                    modo=str(dados.get("modo", "planejar")),
                    intencao_cognitiva=str(dados.get("intencao_cognitiva", "")),
                    fase_destaque=str(dados.get("fase_destaque", "elaboracao")),
                    reflexao_fechamento=str(dados.get("reflexao_fechamento", "")),
                )
                self._enviar_json(resp)
                return

            if rota == "/api/prisma/timer-transicao":
                resp = registrar_transicao_timer_prisma(
                    disciplina_id=int(dados["disciplina_id"]),
                    minutos=float(dados.get("minutos", 15)),
                    fase_concluida=str(dados.get("fase_concluida", "Teoria")),
                    principio_fisico_aluno=str(dados.get("principio_fisico_aluno", "")),
                )
                self._enviar_json(resp)
                return

            if rota == "/api/backup-restaurar":
                pacote = dados.get("pacote")
                modo = str(dados.get("modo", "mesclar"))
                resp = restaurar_backup_v3(pacote, modo=modo)
                self._enviar_json(resp)
                return

            if rota == "/api/sync/mesclar":
                pacote_rem = dados.get("pacote") if isinstance(dados.get("pacote"), dict) else dados

                def _processar_lousa_sync(item_lousa: Dict[str, Any], img_bytes: bytes) -> Dict[str, Any]:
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
                        disc_id_alvo = item_lousa.get("_disciplina_id_local")
                        disc_nome_alvo = str(item_lousa.get("disciplina_nome") or "Engenharia Civil").strip()
                        if disc_id_alvo:
                            d_obj = obter_disciplina_por_id(int(disc_id_alvo))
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
                            disciplina_id=int(disc_id_alvo) if disc_id_alvo else None,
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

                resp_sync = mesclar_pacote_sincronizacao_v31(
                    pacote_rem,
                    processador_lousa_fn=_processar_lousa_sync,
                )
                self._enviar_json(resp_sync)
                return

            if rota == "/api/disciplinas/virada-semestre":
                if dados.get("confirmar") is not True:
                    self._enviar_json(
                        {"erro": "Confirmação explícita obrigatória ('confirmar': true) para virar o semestre."},
                        HTTPStatus.BAD_REQUEST,
                    )
                    return
                proximo_p = str(dados.get("proximo_periodo") or "").strip().upper()
                concluir_atual = bool(dados.get("concluir_cursando_atual", True))
                resp_virada = executar_virada_semestre(
                    proximo_periodo=proximo_p,
                    concluir_cursando_atual=concluir_atual,
                )
                self._enviar_json(resp_virada)
                return

            if rota == "/api/antipdf/anotacoes":
                atualizado = salvar_anotacoes_resumo(
                    int(dados["id"]), str(dados.get("anotacoes", ""))
                )
                if not atualizado:
                    self._enviar_json({"erro": "Estudo não encontrado."}, HTTPStatus.NOT_FOUND)
                    return
                self._enviar_json({"ok": True, "resumo": atualizado})
                return

            if rota == "/api/antipdf/mediacao":
                atualizado = salvar_mediacao_aluno(
                    int(dados["id"]),
                    hipotese_inicial=dados.get("hipotese_inicial"),
                    ponte_aluno=dados.get("ponte_aluno"),
                )
                if not atualizado:
                    self._enviar_json({"erro": "Estudo não encontrado."}, HTTPStatus.NOT_FOUND)
                    return
                self._enviar_json({"ok": True, "resumo": atualizado})
                return

            if rota == "/api/antipdf/diagnostico-etapa":
                perfil = registrar_diagnostico_etapa(
                    resumo_id=dados.get("resumo_id"),
                    disciplina_id=dados.get("disciplina_id"),
                    fase=str(dados.get("fase", "")),
                    nota=int(dados.get("nota", 50)),
                )
                self._enviar_json({"ok": True, "perfil_etapas": perfil})
                return

            if rota == "/api/antipdf/atualizar-dominio":
                atualizado = atualizar_dominio_resumo(
                    int(dados["id"]), int(dados.get("dominio_pct", 80))
                )
                self._enviar_json({"ok": True, "resumo": atualizado})
                return

            if rota == "/api/antipdf/revisar":
                atualizado = alternar_resumo_revisado(int(dados["id"]))
                self._enviar_json({"ok": True, "resumo": atualizado})
                return

            if rota == "/api/antipdf/excluir":
                removido = excluir_resumo_antipdf(int(dados["id"]))
                self._enviar_json({"ok": removido})
                return

            self._enviar_json({"erro": "Rota POST desconhecida."}, HTTPStatus.NOT_FOUND)

        except PermissionError as erro_perm:
            if str(erro_perm) == "UNSUPPORTED_MEDIA_TYPE":
                self._enviar_json(
                    {"erro": "Content-Type inválido. Use 'application/json'."},
                    HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                )
            else:
                self._enviar_json({"erro": "Acesso negado."}, HTTPStatus.FORBIDDEN)
        except OverflowError as erro_tamanho:
            self._enviar_json(
                {"erro": str(erro_tamanho)},
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            )
        except ValueError as erro_validacao:
            self._enviar_json({"erro": str(erro_validacao)}, HTTPStatus.BAD_REQUEST)
        except Exception as erro_interno:
            # P1-6: registra o detalhe técnico somente no log do servidor, sem expor caminhos ao cliente
            sys.stderr.write(f"[ERRO INTERNO] {rota}: {type(erro_interno).__name__}: {erro_interno}\n")
            sys.stderr.flush()
            self._enviar_json(
                {"erro": "Erro interno ao processar a solicitação."},
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )


def iniciar_servidor(porta: int = PORTA_PADRAO, abrir_navegador: bool = False) -> None:
    """Ponto de entrada do Programa Principal (MAIN) — estritamente em 127.0.0.1."""
    print("=" * 72)
    print("[PRANCHETA CIVIL 3.0] Metodologia PRISMA, Anti-PDF & RapidOCR")
    print("Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).")
    print("=" * 72)
    inicializar_banco()
    host_bind = "127.0.0.1"
    validar_prontidao_login(host_bind)
    caminho_pdf = garantir_pdf_exemplo()

    motor_cfg = os.environ.get("PRANCHETA_OCR_ENGINE", "rapidocr").strip().lower()
    if motor_cfg == "apple_vision" and eh_macos():
        try:
            bin_ocr = garantir_binario_ocr()
            print(f"[OK] Motor OCR opcional macOS ativo: {bin_ocr.name} (fallback: RapidOCR)")
        except Exception as e_ocr:
            print(f"[AVISO] Apple Vision opcional indisponível ({e_ocr}); usando RapidOCR padrão.")
    else:
        print("[OK] Motor OCR padrão ativo: RapidOCR (PP-OCRv4 ONNX — Windows 11 / Linux / macOS)")

    print(f"[OK] Banco SQLite (WAL) ativo em: {obter_caminho_db()}")
    print(f"[OK] Materiais de exemplo prontos ({caminho_pdf.name} + foto_lousa_solos.png)")

    servidor = BoundedThreadingHTTPServer(("127.0.0.1", porta), MaestroRequisicoesHandler)
    url_local = f"http://127.0.0.1:{porta}"
    print(f"[OK] Servidor local rodando em: {url_local}")

    # P2-2: abre o navegador somente APÓS o servidor já estar escutando na porta
    if abrir_navegador:
        try:
            webbrowser.open(url_local)
        except Exception:
            pass

    print("Pressione Ctrl+C no terminal quando quiser encerrar.")
    print("=" * 72)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor Prancheta Civil com segurança...")
        servidor.server_close()


if __name__ == "__main__":
    abrir = "--open-browser" in sys.argv[1:]
    iniciar_servidor(abrir_navegador=abrir)
