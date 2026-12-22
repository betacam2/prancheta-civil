# Política de Privacidade e Soberania de Dados (`PRIVACY.md`)

**Conformidade Legal:** Lei Geral de Proteção de Dados Pessoais — **LGPD (Lei Federal nº 13.709/2018)**
**Arquitetura:** **100% Local / Zero-Cloud por Padrão**

Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).

---

## 1. Princípio Arquitetural Zero-Cloud (Minimização & Soberania Local)

O **Prancheta Civil 3.0** foi projetado para que estudantes e docentes de Engenharia Civil mantenham controle físico integral sobre seus estudos, fotos de lousa, anotações e progresso cognitivo:

1. **No Computador (Windows 10 / 11, macOS e Linux):**
   - O servidor local escuta exclusivamente na interface de loopback **`127.0.0.1:8765`** (inacessível a outros aparelhos na mesma rede Wi-Fi ou internet).
   - Todos os registros acadêmicos, tarefas, rascunhos PRISMA e fotos de lousa permanecem gravados localmente na pasta `dados/` do próprio computador (`dados/estudos_civil.db` em SQLite WAL e `dados/lousas/`).
   - O reconhecimento óptico (**RapidOCR / ONNX Runtime**) e o motor socrático **PRISMA** rodam 100% na CPU local, sem enviar textos, PDFs ou imagens a provedores de nuvem ou APIs externas de IA.
2. **No Celular (Caderno Móvel Offline — `portal/mobile/`):**
   - Opera como *Progressive Web App* (PWA) 100% estático sobre HTTPS com `Service Worker` e banco local **`IndexedDB` (`prancheta_local_v31`)** dentro do navegador do próprio aparelho (Android Chrome ou iPhone Safari).
   - Não realiza chamadas remotas a servidores de banco de dados; a sincronização `Computador <-> Celular` ocorre por arquivo local **`.prancheta-sync.json`** transferido diretamente pelo estudante.

---

## 2. Ausência de Rastreamento, Cookies Publicitários e Telemetria Silenciosa

- **Zero rastreadores:** o aplicativo não utiliza Google Analytics, pixels de terceiros, SDKs de telemetria comercial ou cookies de rastreamento.
- **Cookies técnicos estritos:** quando o modo de autenticação local/hospedado está ativo, utiliza exclusivamente um único cookie de sessão técnica (`HttpOnly`, `SameSite=Strict`, hash `SHA-256` efêmero) indispensável ao controle de acesso.
- **Verificação de atualização *opt-in*:** nenhuma requisição de rede ocorre na inicialização do aplicativo. A consulta a um manifesto estático `versao.json` (`POST /api/sistema/verificar-atualizacao`) só é executada mediante clique explícito do usuário (ou ativação voluntária da chave semanal) e não transmite dados pessoais ou telemetria.

---

## 3. Base Legal LGPD para Recursos Opcionais (*Opt-In* Estrito — Art. 7º, I)

Todos os campos de identificação acadêmica (`Nome`, `E-mail`, `Instituição`, `Unidade/Campus` e `RA / Turma`) são **opcionais** e permanecem armazenados apenas no banco SQLite local do dispositivo:

- **Ponte com o Professor (`mailto:` / WhatsApp / Copiar):** a inclusão da assinatura acadêmica na mensagem destinada ao docente da disciplina é controlada por caixa de seleção visível (`#chk-ph-identificacao`) antes de qualquer envio pelo aplicativo de e-mail ou mensageria do próprio usuário.
- **Sugestões de Melhoria e Instâncias Hospedadas (Art. 7º, inciso I, e Art. 8º, § 4º, da Lei nº 13.709/2018):** o envio opcional de perfil ou de sugestões por e-mail SMTP à coordenação acadêmica somente ocorre se a instância possuir canal SMTP explicitamente configurado pelo administrador **e** mediante consentimento livre, informado e inequívoco (*opt-in* desmarcado por padrão em `#perfil-aceite-lgpd` e `#sugestao-aceita-retorno`). Quando `#sugestao-aceita-retorno` permanece desmarcado, a sugestão é gravada apenas no SQLite local e **nenhum disparo SMTP externo é efetuado**.

---

## 4. Direitos do Titular (Art. 18 da LGPD)

Como os dados residem diretamente nos aparelhos do estudante, o titular exerce a qualquer momento e sem intermediários:
- **Acesso e Portabilidade:** exportação integral em formato aberto JSON (`Backup v3.0` e pacote `.prancheta-sync.json` `v3.1`) e exportação em PDF/ICS.
- **Correção e Eliminação Imediata:** edição ou exclusão definitiva de estudos, fotos de lousa, disciplinas, horas registradas ou remoção completa da pasta local `dados/` e dos dados do site no navegador móvel.

---

## 5. Delimitação de Agentes de Tratamento e Alocação de Controlador LGPD

Para fins de segurança jurídica sob a **Lei Federal nº 13.709/2018 (LGPD)**, a responsabilidade pelo tratamento de dados varia conforme a modalidade de execução escolhida pelo usuário ou instituição:

1. **Execução Local Standalone (`127.0.0.1` e `IndexedDB` — LGPD, art. 4º, inciso I):**
   Quando o estudante ou docente executa o **Prancheta Civil 3.0** localmente em seu computador pessoal (`127.0.0.1:8765`) ou utiliza o Caderno Móvel Offline (`IndexedDB` `prancheta_local_v31`), o tratamento de dados é realizado por pessoa natural para fins exclusivamente particulares, acadêmicos e não econômicos (art. 4º, inciso I, da LGPD). O autor do código-fonte (**Guy Leite Junior**) não opera infraestrutura em nuvem centralizada, não possui acesso remoto aos arquivos locais (`dados/estudos_civil.db` ou `.prancheta-sync.json`) e **não figura como Controlador nem Operador** desses dados.
2. **Instância Auto-Hospedada em Servidor ou VM por Terceiro (LGPD, art. 5º, inciso VI, e art. 41):**
   Caso uma instituição de ensino sem fins lucrativos, laboratório universitário, diretório acadêmico ou administrador terceiro implante uma instância própria do software em servidor ou máquina virtual (modo `PRANCHETA_DENY_IFRAME=1` / `PRANCHETA_REQUIRE_LOGIN=1`), **o Controlador exclusivo dos dados pessoais ali tratados (art. 5º, inciso VI, da LGPD) é a respectiva instituição ou administrador da instância**, a quem compete exclusivamente gerir o banco de dados, configurar eventuais variáveis SMTP/TLS, colher os consentimentos aplicáveis e indicar o respectivo Encarregado pelo Tratamento de Dados Pessoais / DPO (art. 41 da LGPD).
3. **Dados Opcionais de Docentes na Grade Local (`professor_nome` e `professor_email`):**
   Eventuais nomes e endereços institucionais de professores cadastrados opcionalmente pelo estudante em sua grade local para endereçamento da *Ponte Humana* (`mailto:`) permanecem sob **guarda e responsabilidade exclusiva do próprio estudante** em seu dispositivo, sem indexação pública ou transmissão automática.
