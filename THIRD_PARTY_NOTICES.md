# Avisos de Software e Dados Abertos de Terceiros (`THIRD_PARTY_NOTICES.md`)

**Projeto:** Prancheta Civil 3.0 — Metodologia PRISMA
**Licença do Projeto (Modelo B):** `PolyForm-Noncommercial-1.0.0` (código-fonte executável) e `CC-BY-NC-ND-4.0` (Metodologia PRISMA, arquitetura `4+4+4+1`, fichas técnicas e conteúdo textual/pedagógico).

Required Notice: Copyright (c) 2026 Guy Leite Junior — Prancheta Civil 3.0 (Metodologia PRISMA). Uso estritamente não-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).

---

## 1. Cláusula de Não-Redistribuição de Binários/Wheels e Transparência de Dependências

1. **Distribuição Exclusiva de Código-Fonte Autoral:** o repositório oficial do **Prancheta Civil 3.0** e seus pacotes de código **não embarcam nem redistribuem** arquivos binários pré-compilados (`.whl`), pastas `.venv`, bibliotecas nativas compartilhadas (`.dll`, `.so`, `.dylib`) ou pesos binários pré-treinados de terceiros.
2. **Instalação Local pelo Usuário via PyPI:** o ambiente Python local (`.venv`) é montado diretamente na máquina do próprio usuário a partir do índice oficial PyPI (`pip install -r requirements.txt`), utilizando a biblioteca-padrão do Python (`PSF-2.0`) e os **19 pacotes Python** abaixo, cujos códigos Python de topo possuem licenças permissivas ou compatíveis (`MIT`, `MIT-CMU`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `MPL-2.0 AND MIT` e `PSF-2.0`), sem dependências `GPL` ou `AGPL`.
3. **Avisos Específicos sobre *Wheels* Pré-Compiladas do PyPI e Modelos Embutidos:** quando o usuário instala *wheels* binárias pré-compiladas do PyPI em sua `.venv` local, alguns pacotes de terceiros empacotam bibliotecas nativas C/C++ ou modelos sob licenças próprias que permanecem regidas pelos seus respectivos titulares:
   - **`opencv-python` (`Apache-2.0` no código OpenCV / wrapper):** as *wheels* binárias distribuídas no PyPI incluem bibliotecas dinâmicas **FFmpeg** compiladas sem codecs GPL, licenciadas sob **`LGPL-2.1-or-later` (`LGPL-2.1+`)** (`https://ffmpeg.org/legal.html`).
   - **`Shapely` (`BSD-3-Clause`):** as *wheels* binárias do PyPI vinculam a biblioteca geométrica **GEOS (*Geometry Engine, Open Source*)**, licenciada sob **`LGPL-2.1-only`** (`https://libgeos.org/`).
   - **`pyclipper` (`MIT` no wrapper Cython):** encapsula a biblioteca C++ **Clipper** de Angus Johnson, licenciada sob a **Boost Software License 1.0 (`BSL-1.0`)** (`https://www.boost.org/LICENSE_1_0.txt`).
   - **`rapidocr-onnxruntime` (`Apache-2.0`):** utiliza modelos ONNX convertidos da suíte **PaddleOCR (`PP-OCRv4`)**, desenvolvida por **Baidu, Inc. / PaddlePaddle Authors** sob **`Apache-2.0`** (`Copyright (c) 2020 PaddlePaddle Authors. All Rights Reserved.`).
   - **`onnxruntime` (`MIT`, Microsoft Corporation):** as *wheels* binárias incluem componentes auxiliares de terceiros cujos avisos integrais acompanham a instalação local no arquivo **`onnxruntime/ThirdPartyNotices.txt`**.

> **Orientação para Redistribuidores Não-Comerciais:** caso qualquer instituição educacional deseje redistribuir um instalador congelado contendo a `.venv` pré-instalada (em vez apenas deste código-fonte), deverá cumprir integralmente as obrigações de oferta de código-fonte/religação da `LGPL-2.1` referentes às bibliotecas nativas `FFmpeg` e `GEOS` contidas nas respectivas *wheels*.

---

## 2. Inventário Completo das 19 Dependências Python (`requirements.txt`)

| # | Pacote | Versão Fixada | Licença do Pacote Python | Detentor de Copyright / Observações de Subcomponentes |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `coloredlogs` | `15.0.1` | `MIT` | Copyright (c) Peter Odding |
| 2 | `flatbuffers` | `25.12.19` | `Apache-2.0` | Copyright (c) Google Inc. |
| 3 | `humanfriendly` | `10.1` | `MIT` | Copyright (c) Peter Odding |
| 4 | `mpmath` | `1.3.0` | `BSD-3-Clause` | Copyright (c) Fredrik Johansson and mpmath contributors |
| 5 | `numpy` | `2.0.2` | `BSD-3-Clause` | Copyright (c) 2005–2024 NumPy Developers |
| 6 | `onnxruntime` | `1.19.2` | `MIT` | Copyright (c) Microsoft Corporation (ver `ThirdPartyNotices.txt` na wheel) |
| 7 | `opencv-python` | `5.1.0.95` | `Apache-2.0` | Copyright (c) OpenCV Team (wheels PyPI incluem binários FFmpeg sob `LGPL-2.1+`) |
| 8 | `packaging` | `26.3` | `Apache-2.0 OR BSD-2-Clause` | Copyright (c) Donald Stufft and individual contributors |
| 9 | `Pillow` | `11.3.0` | `MIT-CMU` | Copyright (c) Secret Labs AB, Fredrik Lundh, Jeffrey A. Clark and contributors |
| 10 | `protobuf` | `6.33.6` | `BSD-3-Clause` | Copyright (c) Google LLC / Protocol Buffers Contributors |
| 11 | `pyclipper` | `1.3.0.post6` | `MIT` | Copyright (c) Maxime Chalton et al.; Clipper C++ por Angus Johnson (`BSL-1.0`) |
| 12 | `pypdf` | `6.21.4` | `BSD-3-Clause` | Copyright (c) Mathieu Fenniak and pypdf contributors |
| 13 | `PyYAML` | `6.0.3` | `MIT` | Copyright (c) Kirill Simonov |
| 14 | `rapidocr-onnxruntime` | `1.4.4` | `Apache-2.0` | Copyright (c) SWHL / RapidAI; modelos PP-OCRv4 Copyright (c) Baidu, Inc. (`Apache-2.0`) |
| 15 | `Shapely` | `2.0.7` | `BSD-3-Clause` | Copyright (c) Sean Gillies and contributors (wheels PyPI incluem GEOS sob `LGPL-2.1-only`) |
| 16 | `six` | `1.17.0` | `MIT` | Copyright (c) 2010–2024 Benjamin Peterson |
| 17 | `sympy` | `1.14.0` | `BSD-3-Clause` | Copyright (c) SymPy Development Team |
| 18 | `tqdm` | `4.70.1` | `MPL-2.0 AND MIT` | Copyright (c) Noam Yorav-Raphael and tqdm developers |
| 19 | `typing_extensions` | `4.16.0` | `PSF-2.0` | Copyright (c) Python Software Foundation |

---

## 3. Resumo dos Termos das Famílias de Licenças de Software

- **MIT / MIT-CMU & Boost Software License 1.0 (`BSL-1.0`):** permitem uso, cópia, modificação e distribuição, preservados os avisos de copyright e a isenção de garantias (*AS IS*).
- **Apache License 2.0 (`Apache-2.0` — `https://www.apache.org/licenses/LICENSE-2.0`):** concede licença de copyright e patentes dos contribuidores (incluindo OpenCV, RapidOCR e modelos Baidu PaddleOCR / `PP-OCRv4`), exigindo preservação dos avisos de atribuição e `NOTICE`.
- **BSD 2-Clause & BSD 3-Clause:** permitem uso e redistribuição preservando avisos de copyright e isenção de responsabilidade, sem uso promocional não autorizado do nome dos autores originais.
- **Mozilla Public License 2.0 combinada com MIT (`tqdm`):** utilizado sem modificação de seus arquivos-fonte.
- **GNU Lesser General Public License v2.1 (`LGPL-2.1-only` / `LGPL-2.1+` — subcomponentes nativos `GEOS` e `FFmpeg` em *wheels* PyPI):** aplicável exclusivamente às bibliotecas compartilhadas pré-compiladas baixadas do PyPI pelo usuário final, não havendo redistribuição desses binários neste repositório.
- **Python Software Foundation License 2.0 (`PSF-2.0`):** aplicável a `typing_extensions` e à biblioteca-padrão do Python.

---

## 4. Fontes Governamentais e Dados Abertos Públicos (MEC / INEP / CNE)

- **Catálogo de Instituições de Ensino Superior (`rotinas/catalogos/ies_brasil.py` e `scripts/atualizar_ies_mec.py`):** estruturado de forma autoral a partir de bases públicas oficiais do **Ministério da Educação (MEC)** e do **Instituto Nacional de Estudos e Pesquisas Educacionais Anísio Teixeira (INEP — Censo da Educação Superior / e-MEC)**, sob a **Política de Dados Abertos do Poder Executivo Federal (Decreto Federal nº 8.777, de 11 de maio de 2016)** e art. 8º, IV, da Lei nº 9.610/1998.
- **Organização Curricular de Referência (`rotinas/catalogos/grades_dcn.py`):** modelagem autoral alinhada às competências e conteúdos estruturantes das **Diretrizes Curriculares Nacionais do Curso de Graduação em Engenharia — Resolução CNE/CES nº 2, de 24 de abril de 2019** (ato normativo público federal).
