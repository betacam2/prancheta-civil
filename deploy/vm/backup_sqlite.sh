#!/usr/bin/env bash
# Backup seguro online do SQLite em modo WAL + fotos de lousas (P1-4 / P2-7)
# Remove linhas da tabela `sessoes` da copia de backup para nao arquivar hashes de sessao ativa.
# Uso sugerido via cron/systemd-timer do usuario prancheta na VM.
set -euo pipefail

DADOS_DIR="${PRANCHETA_DADOS_DIR:-/var/lib/prancheta-civil/dados}"
DB_ORIGEM="${DADOS_DIR}/estudos_civil.db"
LOUSAS_ORIGEM="${DADOS_DIR}/lousas"
BACKUP_DIR="${PRANCHETA_BACKUP_DIR:-/var/backups/prancheta-civil}"

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

STAMP="$(date +%Y%m%d_%H%M%S)"

if [[ -f "${DB_ORIGEM}" ]]; then
    DEST_DB="${BACKUP_DIR}/estudos_civil_${STAMP}.db"
    sqlite3 "${DB_ORIGEM}" ".backup '${DEST_DB}'"
    # P2-7: remove sessoes ativas da copia de backup (nao altera o banco de producao)
    sqlite3 "${DEST_DB}" "DELETE FROM sessoes;"
    chmod 600 "${DEST_DB}"
    # Mantem os ultimos 14 snapshots do banco
    ls -1t "${BACKUP_DIR}"/estudos_civil_*.db 2>/dev/null | tail -n +15 | xargs -r rm -f
fi

if [[ -d "${LOUSAS_ORIGEM}" ]]; then
    DEST_LOUSAS="${BACKUP_DIR}/lousas_${STAMP}.tar.gz"
    tar -czf "${DEST_LOUSAS}" -C "${DADOS_DIR}" lousas
    chmod 600 "${DEST_LOUSAS}"
    # Mantem os ultimos 14 arquivos de lousas
    ls -1t "${BACKUP_DIR}"/lousas_*.tar.gz 2>/dev/null | tail -n +15 | xargs -r rm -f
fi
