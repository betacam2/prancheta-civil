"""
SUB-ROTINA DE AUTENTICAÇÃO E SESSÕES: `autenticacao.py`
=======================================================
Autenticação própria do Prancheta Civil (P0-1) usando exclusivamente a biblioteca
padrão do Python (`hashlib.scrypt`, `secrets`, `hmac`, `sqlite3`, `threading`):
- Senhas com mínimo de 10 caracteres, hash `scrypt` com salt aleatório de 16 bytes
  e parâmetros armazenados no próprio hash (`scrypt$N$r$p$salt_b64$dk_b64`).
- Sessões por token aleatório de 32 bytes (`secrets.token_urlsafe(32)`), gravadas
  no SQLite apenas como digest SHA-256, com expiração de 12 h e renovação deslizante.
- Proteção contra força bruta com atraso crescente e bloqueio temporário por usuário
  e por IP após 5 falhas consecutivas, tempo de resposta semelhante entre usuário
  inexistente e senha incorreta, e mensagem genérica sem enumeração de contas.
- Modo obrigatório quando `PRANCHETA_REQUIRE_LOGIN=1`, `PRANCHETA_DENY_IFRAME=1`
  ou quando o host não for loopback; opcional (padrão desligado) em `127.0.0.1`.
"""

import base64
import hashlib
import hmac
import os
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from rotinas.banco_dados import obter_conexao

NOME_COOKIE_SESSAO_LOCAL = "prancheta_sessao"
NOME_COOKIE_SESSAO_VM = "__Host-prancheta_sessao"
NOME_COOKIE_SESSAO = NOME_COOKIE_SESSAO_LOCAL  # Alias de compatibilidade
DURACAO_SESSAO_SEG = 12 * 3600  # 12 horas (deslizante)
DURACAO_MAXIMA_SESSAO_SEG = 7 * 24 * 3600  # Teto absoluto de 7 dias (P2-5)
SENHA_MIN_CHARS = 10

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SCRYPT_MAXMEM = 32 * 1024 * 1024
PBKDF2_ITERATIONS = 310000  # Fallback stdlib apenas em builds Python/LibreSSL sem hashlib.scrypt

MAX_TENTATIVAS_LOGIN = 5
JANELA_FALHAS_SEG = 900  # 15 minutos
BLOQUEIO_TEMPORARIO_SEG = 300  # 5 minutos

REGEX_USUARIO = re.compile(r"^[a-z0-9._-]{3,64}$")

MENSAGEM_ERRO_LOGIN = "Usuário ou senha inválidos."

_TEM_SCRYPT = hasattr(hashlib, "scrypt")


def _derivar_kdf_padrao(senha_bytes: bytes, salt: bytes) -> str:
    """Usa `hashlib.scrypt` como padrão; cai para `pbkdf2_hmac` apenas em LibreSSL sem scrypt."""
    salt_b64 = base64.b64encode(salt).decode("ascii")
    if _TEM_SCRYPT:
        dk = hashlib.scrypt(
            senha_bytes,
            salt=salt,
            n=SCRYPT_N,
            r=SCRYPT_R,
            p=SCRYPT_P,
            maxmem=SCRYPT_MAXMEM,
            dklen=SCRYPT_DKLEN,
        )
        dk_b64 = base64.b64encode(dk).decode("ascii")
        return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_b64}${dk_b64}"
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        senha_bytes,
        salt,
        PBKDF2_ITERATIONS,
        dklen=SCRYPT_DKLEN,
    )
    dk_b64 = base64.b64encode(dk).decode("ascii")
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_b64}${dk_b64}"


# Hash fictício gerado com os mesmos parâmetros KDF para equalizar o tempo de resposta
# quando o usuário não existe no banco (mitigação contra enumeração por tempo).
_DUMMY_SALT = b"prancheta_dummy!"
_DUMMY_HASH = _derivar_kdf_padrao(b"senha-ficticia-constante", _DUMMY_SALT)


# ==============================================================================
# POLÍTICA DE MODO OBRIGATÓRIO vs. LOCAL
# ==============================================================================

def eh_host_loopback(host: str) -> bool:
    """Retorna True somente se o endereço de bind for estritamente loopback."""
    limpo = (host or "").strip().lower()
    return limpo in ("127.0.0.1", "localhost", "::1", "[::1]")


def modo_vm_estrito() -> bool:
    """Indica modo VM (`PRANCHETA_DENY_IFRAME=1`), onde o cookie leva Secure."""
    return os.environ.get("PRANCHETA_DENY_IFRAME", "0").strip() == "1"


def login_obrigatorio(host: str = "127.0.0.1") -> bool:
    """
    Login obrigatório quando:
    - `PRANCHETA_REQUIRE_LOGIN=1`, OU
    - `PRANCHETA_DENY_IFRAME=1` (VM), OU
    - `host` não for loopback.
    No uso local em `127.0.0.1`, fica desligado por padrão (Windows 10 / 11, macOS e Linux).
    """
    if os.environ.get("PRANCHETA_REQUIRE_LOGIN", "0").strip() == "1":
        return True
    if modo_vm_estrito():
        return True
    if not eh_host_loopback(host):
        return True
    return False


def contar_usuarios() -> int:
    """Retorna quantos usuários estão cadastrados no SQLite."""
    conn = obter_conexao()
    try:
        row = conn.execute("SELECT COUNT(*) AS total FROM usuarios;").fetchone()
        return int(row["total"]) if row else 0
    finally:
        conn.close()


def validar_prontidao_login(host: str = "127.0.0.1") -> None:
    """Impede o servidor de subir em modo login obrigatório sem ao menos 1 usuário."""
    if login_obrigatorio(host) and contar_usuarios() == 0:
        raise RuntimeError(
            "Login obrigatório ativo (PRANCHETA_REQUIRE_LOGIN=1, PRANCHETA_DENY_IFRAME=1 ou host não-loopback), "
            "mas nenhum usuário está cadastrado. Execute `python criar_usuario.py` antes de iniciar o servidor."
        )


# ==============================================================================
# HASH DE SENHA (SCRYPT) & GESTÃO DE USUÁRIOS
# ==============================================================================

def normalizar_usuario(usuario: str) -> str:
    return (usuario or "").strip().lower()


def gerar_hash_senha(senha: str) -> str:
    """Gera hash scrypt (ou pbkdf2_sha256 em LibreSSL sem scrypt) com salt aleatório de 16 bytes."""
    if not isinstance(senha, str) or len(senha) < SENHA_MIN_CHARS:
        raise ValueError(f"A senha deve ter pelo menos {SENHA_MIN_CHARS} caracteres.")
    salt = secrets.token_bytes(16)
    return _derivar_kdf_padrao(senha.encode("utf-8"), salt)


def verificar_hash_senha(senha: str, hash_armazenado: str) -> bool:
    """Verifica senha contra hash `scrypt$N$r$p$salt$dk` ou `pbkdf2_sha256$it$salt$dk` em tempo constante."""
    try:
        partes = (hash_armazenado or "").split("$")
        if len(partes) == 6 and partes[0] == "scrypt" and hasattr(hashlib, "scrypt"):
            n = int(partes[1])
            r = int(partes[2])
            p = int(partes[3])
            salt = base64.b64decode(partes[4].encode("ascii"))
            esperado = base64.b64decode(partes[5].encode("ascii"))
            derivado = hashlib.scrypt(
                (senha or "").encode("utf-8"),
                salt=salt,
                n=n,
                r=r,
                p=p,
                maxmem=max(SCRYPT_MAXMEM, 256 * n * r),
                dklen=len(esperado),
            )
            return hmac.compare_digest(derivado, esperado)

        if len(partes) == 4 and partes[0] == "pbkdf2_sha256":
            iteracoes = int(partes[1])
            salt = base64.b64decode(partes[2].encode("ascii"))
            esperado = base64.b64decode(partes[3].encode("ascii"))
            derivado = hashlib.pbkdf2_hmac(
                "sha256",
                (senha or "").encode("utf-8"),
                salt,
                iteracoes,
                dklen=len(esperado),
            )
            return hmac.compare_digest(derivado, esperado)

        return False
    except Exception:
        return False


def criar_ou_atualizar_usuario(usuario: str, senha: str, atualizar_existente: bool = False) -> Dict[str, str]:
    """Cadastra (ou atualiza) um usuário no SQLite com senha validada e hash scrypt."""
    usuario_norm = normalizar_usuario(usuario)
    if not REGEX_USUARIO.match(usuario_norm):
        raise ValueError(
            "Nome de usuário inválido. Use 3 a 64 caracteres: letras minúsculas, números, '.', '_' ou '-'."
        )
    hash_senha = gerar_hash_senha(senha)
    criado_em = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    conn = obter_conexao()
    try:
        existente = conn.execute(
            "SELECT id FROM usuarios WHERE usuario = ?;", (usuario_norm,)
        ).fetchone()
        if existente:
            if not atualizar_existente:
                raise ValueError(f"O usuário '{usuario_norm}' já existe.")
            conn.execute(
                "UPDATE usuarios SET hash = ?, criado_em = ? WHERE usuario = ?;",
                (hash_senha, criado_em, usuario_norm),
            )
            # Invalida sessões antigas ao trocar a senha
            conn.execute("DELETE FROM sessoes WHERE usuario = ?;", (usuario_norm,))
        else:
            conn.execute(
                "INSERT INTO usuarios (usuario, hash, criado_em) VALUES (?, ?, ?);",
                (usuario_norm, hash_senha, criado_em),
            )
        conn.commit()
        return {"usuario": usuario_norm, "criado_em": criado_em}
    finally:
        conn.close()


def buscar_usuario(usuario: str) -> Optional[Dict[str, str]]:
    usuario_norm = normalizar_usuario(usuario)
    if not usuario_norm:
        return None
    conn = obter_conexao()
    try:
        row = conn.execute(
            "SELECT id, usuario, hash, criado_em FROM usuarios WHERE usuario = ?;",
            (usuario_norm,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ==============================================================================
# SESSÕES (TOKEN 32 BYTES -> APENAS SHA-256 NO SQLITE, EXPIRAÇÃO 12H + RENOVAÇÃO)
# ==============================================================================

def _hash_token(token: str) -> str:
    return hashlib.sha256((token or "").encode("utf-8")).hexdigest()


def criar_sessao(usuario: str, duracao_seg: int = DURACAO_SESSAO_SEG) -> Tuple[str, float]:
    """Cria token aleatório de 32 bytes e grava apenas o hash SHA-256 no SQLite."""
    usuario_norm = normalizar_usuario(usuario)
    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    agora = time.time()
    expira_em = agora + duracao_seg

    conn = obter_conexao()
    try:
        conn.execute("DELETE FROM sessoes WHERE expira_em <= ?;", (agora,))
        conn.execute(
            "INSERT INTO sessoes (usuario, token_hash, criado_em, expira_em) VALUES (?, ?, ?, ?);",
            (usuario_norm, token_hash, agora, expira_em),
        )
        conn.commit()
        return token, expira_em
    finally:
        conn.close()


def obter_nome_cookie_sessao() -> str:
    """Usa prefixo `__Host-` no modo VM (`Secure` + `Path=/`), e nome simples em HTTP local (P2-5)."""
    return NOME_COOKIE_SESSAO_VM if modo_vm_estrito() else NOME_COOKIE_SESSAO_LOCAL


def validar_e_renovar_sessao(
    token: str,
    renovar: bool = True,
    duracao_seg: int = DURACAO_SESSAO_SEG,
) -> Optional[Dict[str, object]]:
    """
    Valida o token da sessão comparando o digest SHA-256 no SQLite.
    Aplica teto absoluto de 7 dias (`DURACAO_MAXIMA_SESSAO_SEG`) e renovação deslizante de 12 h (P2-5).
    """
    if not token or len(token) < 20:
        return None
    token_hash = _hash_token(token)
    agora = time.time()

    conn = obter_conexao()
    try:
        row = conn.execute(
            "SELECT id, usuario, token_hash, criado_em, expira_em FROM sessoes WHERE token_hash = ?;",
            (token_hash,),
        ).fetchone()
        if not row:
            return None
        if not hmac.compare_digest(str(row["token_hash"]), token_hash):
            return None

        criado_em = float(row["criado_em"])
        teto_absoluto = criado_em + DURACAO_MAXIMA_SESSAO_SEG
        if float(row["expira_em"]) <= agora or teto_absoluto <= agora:
            conn.execute("DELETE FROM sessoes WHERE id = ?;", (row["id"],))
            conn.commit()
            return None

        novo_expira = min(float(row["expira_em"]), teto_absoluto)
        renovada = False
        if renovar:
            novo_expira = min(agora + duracao_seg, teto_absoluto)
            conn.execute(
                "UPDATE sessoes SET expira_em = ? WHERE id = ?;",
                (novo_expira, row["id"]),
            )
            conn.commit()
            renovada = True

        return {
            "usuario": str(row["usuario"]),
            "criado_em": criado_em,
            "expira_em": novo_expira,
            "renovada": renovada,
        }
    finally:
        conn.close()


def revogar_sessao(token: str) -> bool:
    """Remove a sessão do SQLite (logout)."""
    if not token:
        return False
    token_hash = _hash_token(token)
    conn = obter_conexao()
    try:
        cur = conn.execute("DELETE FROM sessoes WHERE token_hash = ?;", (token_hash,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def montar_header_cookie_sessao(token: str, limpar: bool = False, max_age: Optional[int] = None) -> str:
    """
    Monta o cabeçalho Set-Cookie com HttpOnly, SameSite=Strict e
    Secure + prefixo `__Host-` quando PRANCHETA_DENY_IFRAME=1 (VM).
    """
    nome_cookie = obter_nome_cookie_sessao()
    idade = 0 if limpar else max(1, int(DURACAO_SESSAO_SEG if max_age is None else max_age))
    partes = [
        f"{nome_cookie}={'' if limpar else token}",
        "Path=/",
        "HttpOnly",
        "SameSite=Strict",
        f"Max-Age={idade}",
    ]
    if modo_vm_estrito():
        partes.append("Secure")
    return "; ".join(partes)


def extrair_cookie_sessao(header_cookie: str) -> str:
    """Extrai o valor do cookie de sessão ativo (`__Host-prancheta_sessao` na VM ou `prancheta_sessao` local)."""
    if not header_cookie:
        return ""
    alvo = obter_nome_cookie_sessao()
    for pedaco in header_cookie.split(";"):
        if "=" not in pedaco:
            continue
        nome, valor = pedaco.split("=", 1)
        if nome.strip() == alvo:
            return valor.strip()
    return ""


# ==============================================================================
# PROTEÇÃO CONTRA FORÇA BRUTA (ATRASO CRESCENTE + BLOQUEIO POR IP E PAR USUÁRIO+IP)
# ==============================================================================

class ControleForcaBruta:
    """
    Rastreia falhas de login por IP e por par (usuário, IP) com atraso crescente e bloqueio
    temporário após 5 falhas — evita travamento global de conta alheia por outro IP (P2-1).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._falhas_ip: Dict[str, List[float]] = {}
        self._falhas_par: Dict[Tuple[str, str], List[float]] = {}
        self._falhas_user_global: Dict[str, List[float]] = {}  # P2-2: só atraso, nunca trava conta
        self._bloqueio_ip: Dict[str, float] = {}
        self._bloqueio_par: Dict[Tuple[str, str], float] = {}

    def resetar(self) -> None:
        with self._lock:
            self._falhas_ip.clear()
            self._falhas_par.clear()
            self._falhas_user_global.clear()
            self._bloqueio_ip.clear()
            self._bloqueio_par.clear()

    def _podar(self, lista: List[float], agora: float) -> List[float]:
        limite = agora - JANELA_FALHAS_SEG
        return [ts for ts in lista if ts >= limite]

    def verificar_bloqueio(self, ip: str, usuario: str) -> int:
        """Retorna segundos restantes de bloqueio para o IP ou par (usuário, IP) (0 se liberado)."""
        agora = time.time()
        ip_k = (ip or "desconhecido").strip()
        user_k = normalizar_usuario(usuario)
        par_k = (user_k, ip_k)

        with self._lock:
            restante = 0.0
            ate_ip = self._bloqueio_ip.get(ip_k, 0.0)
            if ate_ip > agora:
                restante = max(restante, ate_ip - agora)
            elif ip_k in self._bloqueio_ip:
                del self._bloqueio_ip[ip_k]

            if user_k:
                ate_p = self._bloqueio_par.get(par_k, 0.0)
                if ate_p > agora:
                    restante = max(restante, ate_p - agora)
                elif par_k in self._bloqueio_par:
                    del self._bloqueio_par[par_k]

            return int(restante) + (1 if restante > int(restante) else 0) if restante > 0 else 0

    def registrar_falha(self, ip: str, usuario: str) -> Tuple[int, float, int]:
        """
        Registra uma falha de login para IP e par (usuário, IP).
        Retorna `(max_falhas, atraso_seg, bloqueado_seg)`.
        """
        agora = time.time()
        ip_k = (ip or "desconhecido").strip()
        user_k = normalizar_usuario(usuario)
        par_k = (user_k, ip_k)

        with self._lock:
            hist_ip = self._podar(self._falhas_ip.get(ip_k, []), agora)
            hist_ip.append(agora)
            self._falhas_ip[ip_k] = hist_ip

            hist_p: List[float] = []
            hist_u_global: List[float] = []
            if user_k:
                hist_p = self._podar(self._falhas_par.get(par_k, []), agora)
                hist_p.append(agora)
                self._falhas_par[par_k] = hist_p

                hist_u_global = self._podar(self._falhas_user_global.get(user_k, []), agora)
                hist_u_global.append(agora)
                self._falhas_user_global[user_k] = hist_u_global

            max_falhas = max(len(hist_ip), len(hist_p), len(hist_u_global))
            bloqueado_seg = 0

            if len(hist_ip) >= MAX_TENTATIVAS_LOGIN:
                self._bloqueio_ip[ip_k] = agora + BLOQUEIO_TEMPORARIO_SEG
                bloqueado_seg = BLOQUEIO_TEMPORARIO_SEG
            if user_k and len(hist_p) >= MAX_TENTATIVAS_LOGIN:
                self._bloqueio_par[par_k] = agora + BLOQUEIO_TEMPORARIO_SEG
                bloqueado_seg = BLOQUEIO_TEMPORARIO_SEG

            base = float(os.environ.get("PRANCHETA_LOGIN_DELAY_BASE", "0.25"))
            atraso = min(4.0, base * (2 ** max(0, max_falhas - 1)))
            return max_falhas, atraso, bloqueado_seg

    def registrar_sucesso(self, ip: str, usuario: str) -> None:
        ip_k = (ip or "desconhecido").strip()
        user_k = normalizar_usuario(usuario)
        par_k = (user_k, ip_k)
        with self._lock:
            self._falhas_ip.pop(ip_k, None)
            self._bloqueio_ip.pop(ip_k, None)
            if user_k:
                self._falhas_par.pop(par_k, None)
                self._bloqueio_par.pop(par_k, None)


CONTROLE_FORCA_BRUTA = ControleForcaBruta()


def autenticar_credenciais(usuario: str, senha: str, ip: str) -> Tuple[int, Dict[str, object], Optional[str]]:
    """
    Executa autenticação completa com proteção anti-força-bruta e tempo constante.
    Retorna `(http_status, payload_json, token_sessao_ou_None)`.
    """
    usuario_norm = normalizar_usuario(usuario)
    bloqueado_seg = CONTROLE_FORCA_BRUTA.verificar_bloqueio(ip, usuario_norm)
    if bloqueado_seg > 0:
        return (
            429,
            {
                "erro": "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.",
                "bloqueado_segundos": bloqueado_seg,
            },
            None,
        )

    reg = buscar_usuario(usuario_norm)
    if reg is not None:
        valido = verificar_hash_senha(senha, str(reg["hash"]))
    else:
        # Executa scrypt equivalente no hash fictício para manter tempo semelhante
        verificar_hash_senha(senha, _DUMMY_HASH)
        valido = False

    if not valido:
        _, atraso, bloq_novo = CONTROLE_FORCA_BRUTA.registrar_falha(ip, usuario_norm)
        # P2-1 (parecer bdc3808): nunca dormir na thread do servidor (evita esgotar pool de 24 threads).
        # O custo do scrypt ja limita taxa no servidor e o atraso sugerido e retornado sem bloquear threads.
        if bloq_novo > 0:
            return (
                429,
                {
                    "erro": "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.",
                    "bloqueado_segundos": bloq_novo,
                },
                None,
            )
        return 401, {"erro": MENSAGEM_ERRO_LOGIN, "atraso_sugerido_seg": round(atraso, 2)}, None

    CONTROLE_FORCA_BRUTA.registrar_sucesso(ip, usuario_norm)
    token, _ = criar_sessao(usuario_norm)
    return (
        200,
        {
            "ok": True,
            "autenticado": True,
            "usuario": usuario_norm,
        },
        token,
    )
