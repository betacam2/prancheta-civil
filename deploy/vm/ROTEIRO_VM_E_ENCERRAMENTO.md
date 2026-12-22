# Roteiro Proposto de Subida Temporária na VM e Encerramento (P0 / P1 / P2)

> **Status:** `PROPOSTA NO PAPEL` (Template de referência operacional — nenhuma ação é executada automaticamente; depende de revisão técnica e autorização formal por hash do administrador da instância).

---

## 1. Arquitetura de Acesso (`P0-1` / `P2-2` / `P2-6`)

1. **Opção A (Mais segura — Risco mínimo de exposição):** Manter a porta `8765` exclusivamente em `127.0.0.1` e expor apenas dentro da rede privada (`Tailscale Serve` HTTPS na tailnet), sem abrir porta pública na internet.
2. **Opção B (HTTPS Público Temporário para o estudante):**
   - `app.py` continua escutando **apenas em `127.0.0.1:8765`**, com `PRANCHETA_DENY_IFRAME=1` e `PRANCHETA_REQUIRE_LOGIN=1`.
   - Autenticação feita pelo **próprio login do app** (`scrypt` + cookie `__Host-prancheta_sessao` `HttpOnly; SameSite=Strict; Secure` + teto absoluto de 7 dias), evitando dois logins empilhados (`P2-6`).
   - Proxy reverso (`Caddyfile.example`) termina TLS 1.2+/1.3 na porta `443`, limita `max_size 20MB` e sobrescreve explicitamente `header_up X-Forwarded-For {remote_host}` (`P2-2`).

---

## 2. Isolamento, Variáveis, Primeiro Usuário & OpenCV Headless (`P0-4` / `P1-3` / `P1-D` / `P2-8`)

1. **Criar usuário dedicado sem login e diretórios isolados:**
   ```bash
   sudo useradd --system --no-create-home --shell /usr/sbin/nologin prancheta
   sudo mkdir -p /opt/prancheta-civil /var/lib/prancheta-civil/dados /var/backups/prancheta-civil /etc/prancheta-civil
   sudo chown -R prancheta:prancheta /var/lib/prancheta-civil /var/backups/prancheta-civil
   sudo chmod 700 /var/lib/prancheta-civil/dados /var/backups/prancheta-civil
   ```

2. **Criar `/etc/prancheta-civil/allowed_origins.env` (`P1-D`, obrigatório pela unidade systemd):**
   ```bash
   sudo tee /etc/prancheta-civil/allowed_origins.env >/dev/null <<'EOF'
   PRANCHETA_ALLOWED_HOSTS=subdominio.seudominio.com
   PRANCHETA_ALLOWED_ORIGINS=https://subdominio.seudominio.com
   # Opcional: e-mail pessoal entregue somente apos autenticacao (nunca em arquivos publicos)
   # PRANCHETA_EMAIL_ALUNO=seu_email@exemplo.com
   # Opcional: notificacao SMTP TLS para coordenacao (perfil com aceite LGPD e sugestoes)
   # PRANCHETA_NOTIFY_EMAIL=coordenacao@exemplo.org
   # PRANCHETA_SMTP_HOST=smtp.exemplo.org
   # PRANCHETA_SMTP_PORT=587
   # PRANCHETA_SMTP_USER=notificador@exemplo.org
   # PRANCHETA_SMTP_PASS=<SENHA_DE_APP_SMTP>
   # PRANCHETA_SMTP_FROM=notificador@exemplo.org
   # Opcional: URL HTTPS de Dados Abertos MEC/INEP para sync semestral (15/jan e 15/jul)
   # PRANCHETA_MEC_IES_URL=https://dadosabertos.mec.gov.br/caminho/cursos_eng_civil.csv
   EOF
   sudo chown root:prancheta /etc/prancheta-civil/allowed_origins.env
   sudo chmod 640 /etc/prancheta-civil/allowed_origins.env
   ```

3. **Criar `.venv` com Python 3.12 (`< 3.13`), instalar dependências e trocar para OpenCV headless (`P1-3` / `P2-8`):**
   ```bash
   python3.12 -m venv /opt/prancheta-civil/.venv
   /opt/prancheta-civil/.venv/bin/python -m pip install -r /opt/prancheta-civil/requirements.txt
   /opt/prancheta-civil/.venv/bin/python -m pip uninstall -y opencv-python
   /opt/prancheta-civil/.venv/bin/python -m pip install --no-deps "opencv-python-headless>=4.10.0.84,<5.0.0"
   ```

4. **Cadastrar o primeiro usuário antes de subir o serviço (`P1-D`):**
   > A senha é digitada diretamente no terminal da VM via `getpass` (mínimo 10 caracteres) — **nunca** vai em chat, ponte, histórico de comando ou arquivo.
   ```bash
   sudo -u prancheta PRANCHETA_DADOS_DIR=/var/lib/prancheta-civil/dados \
     /opt/prancheta-civil/.venv/bin/python /opt/prancheta-civil/criar_usuario.py
   ```

5. **Critérios obrigatórios de aceite na VM antes de liberar ao estudante (`P1-A` / `P1-3`):**
   - **Smoke test de imports e suíte completa (em pasta temporária):**
     ```bash
     /opt/prancheta-civil/.venv/bin/python -c "import cv2, hashlib, rapidocr_onnxruntime; assert hasattr(hashlib, 'scrypt'); print('cv2:', cv2.__version__)"
     PRANCHETA_DADOS_DIR=/tmp/prancheta-smoke /opt/prancheta-civil/.venv/bin/python -m unittest discover -s /opt/prancheta-civil/tests -v
     rm -rf /tmp/prancheta-smoke
     ```
   - **Medição real de memória do OCR na VM (`P1-A`):**
     Medir o pico de RSS com `/usr/bin/time -v` (ou `systemd-cgtop` sob `prancheta-civil.service`) processando `exemplos/foto_lousa_solos.png` e uma foto real/sintética de **20 MP**. Confirmar que:
     1. O serviço conclui o OCR sem `OOM` (`MemoryMax` ajustado com folga conforme RAM livre da VM, e/ou redução de `PRANCHETA_MAX_OCR_DIM` / `PRANCHETA_MAX_IMAGE_PIXELS` se necessário);
     2. Os demais serviços da VM permanecem intactos e responsivos.

---

## 3. Operação, Privacidade e Encerramento (`P1-7` / `P2-7`)

- **Aviso prévio ao estudante:** Informar que resumos, tarefas e fotos de lousa enviados durante os dias de teste ficam gravados temporariamente em `/var/lib/prancheta-civil/dados` na VM.
- **Backup diário (`P2-7`):** Agendar `backup_sqlite.sh` (faz `.backup` do SQLite removendo a tabela `sessoes` da cópia + `tar.gz` `chmod 600` da pasta `lousas/`).
- **Atualização semestral do catálogo de IES MEC/INEP (`IMP-015b`):** Instalar opcionalmente `prancheta-sync-ies.service` + `prancheta-sync-ies.timer` (`OnCalendar=*-01,07-15 03:30:00`, `Persistent=true` — executa em `15/jan` e `15/jul` como `User=prancheta` gravando atomicamente `/var/lib/prancheta-civil/dados/ies_brasil_cache.json`).
- **Procedimento de Encerramento (ação destrutiva — exige confirmação formal do administrador antes de apagar dados reais):**
  1. Exportar backup final de `/var/lib/prancheta-civil/dados` (banco `.backup` + `lousas/` + PDFs exportados) para entrega ao estudante.
  2. Parar e desabilitar `prancheta-civil.service` e remover o bloco do proxy HTTPS.
  3. Somente após confirmação do administrador de que o backup do estudante está salvo: remover `/var/lib/prancheta-civil/dados`, `/var/backups/prancheta-civil`, `/etc/prancheta-civil`, `/opt/prancheta-civil` e o usuário `prancheta`.
