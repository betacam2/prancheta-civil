# Prancheta Civil 3.0 — Metodologia PRISMA (Engenharia Civil · Vestibular `P0` ao 10º Semestre `P1..P10`)

`Versão 3.0.0` · `Código Público Gratuito sob Licença Educacional Não-Comercial (Modelo B)` · `100% Offline & Zero-Cloud (LGPD)` · `13 Operações PRISMA (4+4+4+1)` · `Jornada P0 + P1..P10 (DCNs MEC)` · `Sync Assíncrono PC <-> Celular v3.1` · `6 Temas de Alto Contraste`

Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).

Aplicativo **100% local e offline** (Python 3.10–3.12 + SQLite WAL + RapidOCR) distribuído como **Código Público Gratuito sob Licença Educacional Não-Comercial** para organizar a jornada de estudos de **Engenharia Civil desde o Vestibular (`P0`) até o 10º semestre (`P1..P10` — DCNs MEC)** e transformar fotos de lousa, PDFs e apostilas em modelagem física própria — sem chaves de API externas, sem nuvem para dados do estudante e compatível com **Windows 10 / 11**, **macOS**, **Linux** e **Caderno Móvel Offline (Android & iPhone PWA)**.

---

## 1. Metodologia PRISMA
**PRISMA — Protocolo de Instrumentação Socrática e Modelagem Autônoma** opera como um **instrumento óptico para o raciocínio de Engenharia**, valorizando a mediação humana do professor:
- **Etapa 1 · Leitura & Dados (`I1–I4`):** Contrato de **Foco & Objetivo** (incluindo `Simulado / Questão de Vestibular`, `Redação Dissertativo-Argumentativa ENEM` e `Revisão de Base Pré-Engenharia P0`) + **Véu Socrático** protegendo a síntese até o levantamento de grandezas e unidades SI (com `Modo Consulta Rápida` sem crédito cognitivo para emergências).
- **Etapa 2 · Modelagem Física (`E1–E4`):** Perguntas socráticas sobre fenômeno físico e sensibilidade não-linear (`L⁴`, `h³`, `D⁵`), catálogo auditado de **66 fichas técnicas** (`12` do Vestibular `P0` + `17` do Ciclo Básico `P1–P4` + `22` do Ciclo Profissionalizante `P5–P7` + `15` do Ciclo Avançado & Obra `P8–P10`, com seção dedicada *"Onde vira obra"*) e **Transferência de Invariantes (`FET`)**.
- **Etapa 3 · Verificação & Decisão (`O1–O4`):** 3 Estações Socráticas com **Escada Maiêutica de 3 Pistas**, **Trava Pré-Cálculo PRISMA**, **Trava Anti-Chute (`A..E`)**, **Trava Socrática de Redação ENEM (Competência V)** e sugestão automática de revisão de base via **Grafo de Pré-Requisitos**.
- **Operação 13 · Regência Agêntica (`A1`):** Auditoria socrática de respostas simuladas de IA/software com falhas físicas ou normativas + gerador de **Comando Socrático p/ IA Externa** com cláusula anti-gabarito pronto.
- **Ponte com o Professor v2:** Protocolo editável por estudo ou direto pela matéria (`mailto:`, WhatsApp ou cópia), com identificação acadêmica opcional sob controle LGPD.

> **Declaração de Independência Metodológica:** A Metodologia PRISMA é uma arquitetura pedagógica original fundamentada em literatura científica aberta e domínio público (Sócrates, George Pólya, Vygotsky, Rabardel, Zimmerman, Chi e Perkins & Salomon), sem vínculo, afiliação ou uso de instrumentos proprietários de fundações ou programas clínicos de terceiros.

---

## 2. As 5 Abas do Aplicativo + Caderno Móvel Offline
1. **Estudar (`tab-antipdf`):** Dashboard `Hoje` com KPIs clicáveis, captura de lousa via **RapidOCR multi-colunas (`[Quadro 1..N]`)**, Estúdio PRISMA lado a lado com `Tutor PRISMA` (HITL), Galeria Carrossel de Lousas com Lightbox (`100%–300%`), exportação PDF nativa anti-gabarito prematuro, Backup `v3.0` e **Sync Offline `PC <-> Celular` (`v3.1`)**.
2. **Férias (`tab-ferias`):** Curadoria semanal rotativa (`40` itens) + `18` recomendações por ciclo (`58` itens filtráveis por etapa da formação) com micro-mediação PRISMA.
3. **Cronograma (`tab-cronograma`):** Calendário mensal com feriados nacionais, exportação `.ics` (padrão RFC 5545 compatível com agendas digitais), lista de tarefas/provas, Debrief Socrático e **Timer Socrático** (Teoria <-> Cálculo).
4. **Matérias (`tab-disciplinas`):** Régua visual `P0..P10` (DCNs MEC), **Virada Guiada de Semestre**, **Raio-X do Grafo de Pré-Requisitos**, **Calibrador de Pesos SiSU**, Banco de Horas com reset seguro, cadastro opcional de docente, botões **`Dúvida ao Professor`** e **`Prompt IA`**.
5. **Guia (`tab-guia`):** Carta Editorial de Origem & Autoria, Manual de Uso PRISMA em 6 capítulos e **Glossário Geral** offline com **48 verbetes** filtráveis por categoria e ciclo.
6. **Caderno Móvel Offline (`portal/mobile/`):** PWA 100% estático HTTPS com `Service Worker` e `IndexedDB` (`prancheta_local_v31`) para Android e iPhone — consulta estudos/glossário, roda Timer, gerencia tarefas e fotografa lousas offline para processamento `RapidOCR` no computador via arquivo `.prancheta-sync.json`.

---

## 3. Guia de Instalação Multiplataforma (100% Local · `127.0.0.1:8765`)

Pré-requisito no computador: **Python 3.10, 3.11 ou 3.12** instalado (não utilizar Python 3.13+ devido ao `rapidocr-onnxruntime==1.4.4`). Consulte também o guia ilustrado de 2 páginas em [MANUAL_INSTALACAO.pdf](MANUAL_INSTALACAO.pdf).

### 3.1. Windows 10 / 11
1. Extraia a pasta do aplicativo e dê duplo-clique em **`iniciar_windows.bat`** (ou execute `.\iniciar_windows.ps1` no PowerShell).
2. Na primeira execução, o script cria automaticamente a `.venv`, instala `requirements.txt`, grava `.venv\.instalado_ok` e abre **`http://127.0.0.1:8765`**.

### 3.2. macOS (Apple Silicon & Intel)
1. Dê duplo-clique em **`iniciar_mac.command`** (ou no Terminal: `./iniciar_mac.command`).
2. Na primeira execução, caso o Gatekeeper exiba aviso de script não assinado comercialmente, clique com o **botão direito em `iniciar_mac.command` -> Abrir -> Abrir**. O script configura a `.venv` e abre **`http://127.0.0.1:8765`**.

### 3.3. Linux (Ubuntu / Debian / Fedora)
```bash
chmod +x iniciar_linux.sh
./iniciar_linux.sh
```

### 3.4. Android (Chrome) & iPhone (Safari) — Caderno Móvel Offline
1. Acesse a pasta estática `portal/mobile/` publicada em HTTPS e toque em **Instalar aplicativo / Adicionar à Tela de Início**.
2. No computador, clique em **`Sync PC <-> Celular` -> `Baixar Pacote .prancheta-sync.json (v3.1)`** e importe o arquivo no celular. Quando fotografar lousas offline no celular, exporte o pacote de volta e mescle no computador para rodar o `RapidOCR`.

### 3.5. Empacotamento Standalone (`.zip`)
```bash
.venv/bin/python empacotar_windows.py                # Gera pacote .zip Windows 10 / 11 em dist/
.venv/bin/python empacotar_windows.py --macos-linux  # Gera pacote .zip macOS / Linux em dist/
```

---

## 4. Termo de Autonomia Local e Permissões do Dispositivo
- **Execução Local (`127.0.0.1`):** por tratar-se de software educacional gratuito sem certificado comercial EV pago, o **Windows SmartScreen** (*"Mais informações -> Executar assim mesmo"*) ou o **macOS Gatekeeper** (*"Clique direito -> Abrir"*) podem solicitar confirmação manual no primeiro uso.
- **Permissões Locais:** o acesso à **Câmera** (para fotografar lousas), **Arquivos Locais** (importação/exportação de PDFs, backups e `.prancheta-sync.json`) e **Armazenamento Persistente (`IndexedDB` / SQLite)** ocorre estritamente no aparelho do próprio usuário, sem envio para nuvem.
- **Login Opcional / Modo Protegido:** no computador pessoal (`127.0.0.1`), o login vem desligado por padrão para agilidade; para habilitar senha local com `scrypt`, cadastre um usuário com `.venv/bin/python criar_usuario.py --usuario estudante` e defina `PRANCHETA_REQUIRE_LOGIN=1`.

---

## 5. Avisos Legais, Dados Abertos MEC/INEP, Marcas de Terceiros e Testes

- **Licença Modelo B (100% Não-Comercial):** código-fonte sob **`PolyForm-Noncommercial-1.0.0`** e Metodologia PRISMA / fichas / textos sob **`CC-BY-NC-ND-4.0`** com reserva de marca — leia [LICENSE](LICENSE), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), [PRIVACY.md](PRIVACY.md), [CONTRIBUTING.md](CONTRIBUTING.md) e [CITATION.cff](CITATION.cff).
  > *"Uso 100% gratuito por estudantes, professores e pesquisa acadêmica sem fins lucrativos. É expressamente proibido qualquer uso comercial, oferta SaaS, adaptação corporativa ou exploração do código e da Metodologia PRISMA por EdTechs, plataformas comerciais de ensino e empresas sem licença comercial prévia e por escrito do titular."*
- **Aviso Técnico CONFEA/CREA (Lei nº 5.194/1966) & ABNT NBR:** ferramenta estritamente educacional e de apoio ao estudo acadêmico. Não substitui a consulta às normas oficiais vigentes da ABNT, o projeto/dimensionamento por profissional legalmente habilitado no Sistema CONFEA/CREA nem a emissão obrigatória de ART (Lei nº 6.496/1977).
- **Crédito de Dados Abertos Públicos (MEC / INEP / CNE):** o catálogo offline de Instituições de Ensino Superior (`rotinas/catalogos/ies_brasil.py`) baseia-se nos **Dados Abertos do MEC/INEP** sob a Política de Dados Abertos do Poder Executivo Federal (**Decreto nº 8.777/2016**), e a organização curricular de referência (`rotinas/catalogos/grades_dcn.py`) segue as Diretrizes Curriculares Nacionais de Engenharia (**Resolução CNE/CES nº 2/2019**).
- **Nota de Marcas de Terceiros (Lei nº 9.279/1996 — LPI, art. 132, incisos I e II):** todas as menções a sistemas operacionais, navegadores, plataformas, formatos ou órgãos (incluindo Windows, SmartScreen, macOS, Gatekeeper, iPhone, Safari, Android, Chrome, Linux, Ubuntu, Debian, Fedora, GitHub, WhatsApp, Python, ABNT, CONFEA, CREA, ENEM, SiSU, MEC e INEP) possuem finalidade estritamente nominativa e descritiva de compatibilidade técnica ou referência institucional, pertencendo aos seus respectivos titulares, sem implicar afiliação, patrocínio ou endosso oficial.
- **Execução da Suíte Automatizada de Testes:**
  ```bash
  .venv/bin/python -m unittest discover -s tests -v
  ```
