"""
UTILITÁRIO CLI DE CADASTRO DE USUÁRIO: `criar_usuario.py`
=========================================================
Cadastra ou atualiza um usuário no banco SQLite do Prancheta Civil usando
`hashlib.scrypt` com salt aleatório. A senha é lida EXCLUSIVAMENTE via
`getpass.getpass()` — nunca aceita senha em argumentos de linha de comando.

Uso:
    .venv/bin/python criar_usuario.py
    .venv/bin/python criar_usuario.py --usuario estudante
    PRANCHETA_DADOS_DIR=/var/lib/prancheta-civil/dados .venv/bin/python criar_usuario.py
"""

import argparse
import getpass
import sys

from rotinas.autenticacao import (
    SENHA_MIN_CHARS,
    buscar_usuario,
    criar_ou_atualizar_usuario,
    normalizar_usuario,
)
from rotinas.banco_dados import inicializar_banco, obter_caminho_db


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Cadastra ou atualiza um usuário do Prancheta Civil. "
            "A senha é solicitada de forma oculta (getpass) e nunca aceita por argumento."
        )
    )
    parser.add_argument(
        "--usuario",
        help="Nome do usuário (3 a 64 caracteres: letras, números, '.', '_' ou '-').",
        default="",
    )
    args = parser.parse_args(argv)

    inicializar_banco()
    print(f"Banco SQLite ativo: {obter_caminho_db()}")

    usuario = normalizar_usuario(args.usuario)
    if not usuario:
        try:
            usuario = normalizar_usuario(input("Usuário: "))
        except EOFError:
            sys.stderr.write("Entrada encerrada sem informar o usuário.\n")
            return 1

    if not usuario:
        sys.stderr.write("Erro: informe um nome de usuário válido.\n")
        return 1

    atualizar = False
    if buscar_usuario(usuario) is not None:
        try:
            resp = input(f"Usuário '{usuario}' já existe. Atualizar senha? [s/N]: ").strip().lower()
        except EOFError:
            return 1
        if resp not in ("s", "sim", "y", "yes"):
            print("Operação cancelada.")
            return 0
        atualizar = True

    try:
        senha = getpass.getpass(f"Senha (mínimo {SENHA_MIN_CHARS} caracteres): ")
        confirmacao = getpass.getpass("Confirmar senha: ")
    except (EOFError, KeyboardInterrupt):
        print("\nOperação cancelada.")
        return 1

    if senha != confirmacao:
        sys.stderr.write("Erro: as senhas informadas não coincidem.\n")
        return 1

    try:
        resultado = criar_ou_atualizar_usuario(
            usuario=usuario,
            senha=senha,
            atualizar_existente=atualizar,
        )
    except ValueError as exc:
        sys.stderr.write(f"Erro: {exc}\n")
        return 1

    acao = "atualizado" if atualizar else "cadastrado"
    print(f"[OK] Usuário '{resultado['usuario']}' {acao} com sucesso (hash scrypt salvo).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
