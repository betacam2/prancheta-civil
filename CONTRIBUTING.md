# Contribuindo com o Prancheta Civil 3.0 (Metodologia PRISMA)

Obrigado pelo interesse em contribuir com o **Prancheta Civil 3.0** — software de *Código Público Gratuito sob Licença Educacional Não-Comercial*, **100% local e offline** para estudantes e docentes de Engenharia Civil (Vestibular `P0` ao 10º semestre `P1..P10`).

Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).

---

## 1. Como Rodar Localmente e Executar os Testes

Pré-requisito: **Python 3.10, 3.11 ou 3.12** (não usar 3.13+ devido ao `rapidocr-onnxruntime==1.4.4`).

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# Rodar a suíte completa de testes automatizados (isolada em pasta temporária)
.venv/bin/python -m unittest discover -s tests -v

# Iniciar o servidor local estritamente em 127.0.0.1:8765
.venv/bin/python app.py
```

---

## 2. Como Propor Novas Fichas de Engenharia Civil (`rotinas/catalogos/`)

As fichas técnicas modulares ficam organizadas por etapa em `rotinas/catalogos/` (reexportadas em `CATALOGO_ENGENHARIA_CIVIL`):
- `rotinas/catalogos/p0_vestibular.py` — Física, Matemática, Química e Redação com ponte para Engenharia Civil (`P0`);
- `rotinas/catalogos/ciclo_basico.py` — Cálculo, Álgebra Linear, Física, Desenho/BIM, Topografia, Estática e Fenômenos de Transporte (`P1–P4`);
- `rotinas/catalogos/ciclo_profissionalizante.py` — Resistência dos Materiais, Análise Estrutural, Solos, Hidráulica, Materiais, Concreto I, Hidrologia, Fundações e Estradas (`P5–P7`);
- `rotinas/catalogos/ciclo_avancado.py` — Concreto II/Protendido, Metálicas, Madeira, Instalações Elétricas, Saneamento, Pontes, Planejamento/BIM, Patologia, NR-18, Ética/CREA e TCC (`P8–P10`).

Ao propor uma nova ficha:
1. Preencha `gatilhos`, `periodos`, `disciplinas_alvo`, `conceito`, `formula`, `pratica_obra`, `onde_vira_obra`, `pergunta_obra` e `gabarito_obra` com redação **100% original (*Clean-Room*)**.
2. **Vedação Estrita a Plágio Acadêmico e Cópia Normativa:** é terminantemente proibido submeter enunciados ou gabaritos copiados/parafraseados de **cursinhos preparatórios privados**, bancos comerciais de questões, livros didáticos protegidos ou **transcrições literais/tabelas protegidas de normas técnicas ABNT NBR**. Utilize apenas leis físicas e relações matemáticas universais (Lei nº 9.610/1998 — LDA, art. 8º, I, II e IV) com referência nominativa ao número da norma oficial (ex.: *ABNT NBR 6118*) para consulta direta pelo estudante na fonte oficial.
3. Utilize **unidades homogêneas no SI** (`kN`, `m`, `kPa`, `MPa`, `m³/s`) e adicione a prova matemática determinística em `tests/test_auditoria_matematica.py`.

---

## 3. DCO 1.1, CLA Simplificado ao Titular e Licenciamento Público (`Inbound = Outbound`)

Ao submeter um *Pull Request*, patch, issue com código, ficha técnica ou contribuição textual a este repositório, o contribuidor adere cumulativamente às três regras abaixo:

1. **Developer Certificate of Origin (`DCO 1.1` — `https://developercertificate.org/`):**
   Todo commit de contribuição externa deve ser assinado pelo autor (`git commit -s` / linha `Signed-off-by:`), certificando sob o **DCO 1.1** que a contribuição foi criada integralmente pelo próprio autor (sem violar direitos autorais, patentes, segredos de negócio ou contratos de trabalho/bolsa) e que o registro público da contribuição e da assinatura é permanente.
2. **CLA Simplificado de Outorga ao Titular (Preservação de *Dual-Licensing*):**
   Mantendo a titularidade moral e autoral sobre sua criação original, o contribuidor outorga ao titular do projeto (**Guy Leite Junior**) licença mundial, perpétua, irrevogável, gratuita, não exclusiva e sublicenciável (Lei nº 9.609/1998 e Lei nº 9.610/1998, arts. 29 e 49) para reproduzir, revisar, modificar, integrar, distribuir e **relicenciar sob quaisquer modalidades (inclusive *dual-licensing* futuro)** a contribuição — tanto de código quanto textual/pedagógica — como parte do **Prancheta Civil**.
3. **Distribuição Pública Não-Comercial (`Inbound = Outbound` para Terceiros):**
   Perante terceiros que obtenham o repositório público, toda contribuição aceita passa a ser distribuída sob o regime público não-comercial Modelo B de `LICENSE`: código-fonte executável sob **`PolyForm-Noncommercial-1.0.0`** e conteúdo textual/pedagógico/fichas sob **`CC-BY-NC-ND-4.0`** (vedada a derivação de textos/fichas e qualquer exploração comercial ou por EdTechs por terceiros sem licença escrita do titular).

---

## 4. Regras Arquiteturais Invioláveis

- **100% Offline, Loopback `127.0.0.1` & Zero-Cloud:** proibido adicionar chamadas a APIs de nuvem, telemetria silenciosa, abertura de portas LAN (`0.0.0.0`) ou envio de dados sem *opt-in* explícito (consulte `PRIVACY.md`).
- **Dependências e Não-Redistribuição de Binários:** qualquer biblioteca sugerida em `requirements.txt` deve possuir licença compatível auditada em `THIRD_PARTY_NOTICES.md`, sendo proibida a inclusão de binários pré-compilados (`.whl`, `.so`, `.dll`, `.dylib`) no repositório Git.
- **Blindagem Clean-Room & Segurança:** mantenha CSP estrita `script-src 'self'` (zero handlers JS ou `style=` inline, zero emojis na UI) e jamais inclua senhas, chaves, IPs privados ou dados pessoais em arquivos versionados.
