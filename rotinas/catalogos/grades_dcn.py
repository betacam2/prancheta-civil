"""
MATRIZ CURRICULAR INDIVIDUALIZADA `P0 + P1..P10`: `rotinas/catalogos/grades_dcn.py`
===================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, 100% autoral Clean-Room).
Fundamentação pública:
- `P0` (Vestibular Engenharia Civil): matriz pública de referência INEP/MEC para
  Ciências da Natureza, Matemática, Linguagens e Redação aplicadas à Engenharia.
- `P1..P10` (Graduação em Engenharia Civil): Diretrizes Curriculares Nacionais
  do MEC para Engenharia (Resolução CNE/CES nº 2/2019), organizadas em 52
  disciplinas individualizadas (5 a 6 por semestre) com grafo de pré-requisitos.

Formato canônico de cada tupla em `materias`:
    (nome, semestre, periodo_codigo, eixo, pct_teoria, cor, prerequisitos)
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import deque
from typing import Any, Dict, List, Optional, Set, Tuple

PERIODOS_VALIDOS: Tuple[str, ...] = (
    "P0",
    "P1",
    "P2",
    "P3",
    "P4",
    "P5",
    "P6",
    "P7",
    "P8",
    "P9",
    "P10",
)

PERIODOS_DISCIPLINA_VALIDOS: Tuple[str, ...] = PERIODOS_VALIDOS + ("ELETIVA",)
PERIODOS_ATIVOS_VALIDOS: Tuple[str, ...] = PERIODOS_VALIDOS + ("ELETIVA", "TODOS")
STATUS_GRADE_VALIDOS: Tuple[str, ...] = ("cursando", "concluida", "planejada")

ORDEM_PERIODOS: Dict[str, int] = {cod: idx for idx, cod in enumerate(PERIODOS_VALIDOS)}

MateriaJornadaTuple = Tuple[str, str, str, str, int, str, List[str]]

GRADE_JORNADA_ENG_CIVIL: Dict[str, Dict[str, Any]] = {
    "P0": {
        "codigo": "P0",
        "id": "P0",
        "titulo": "P0 · Vestibular & Base Pré-Engenharia Civil",
        "semestre": "Vestibular (P0)",
        "ciclo": "vestibular",
        "descricao": "Fundamentos de Matemática, Física, Química, Redação e Modelagem Gráfica focados no ingresso em Engenharia Civil.",
        "materias": [
            (
                "Matemática & Geometria para Engenharia",
                "Vestibular (P0)",
                "P0",
                "Base Vestibular",
                25,
                "#2563eb",
                [],
            ),
            (
                "Física — Mecânica, Hidrostática & Energia",
                "Vestibular (P0)",
                "P0",
                "Base Vestibular",
                30,
                "#0284c7",
                [],
            ),
            (
                "Física — Termologia, Ondas & Eletricidade",
                "Vestibular (P0)",
                "P0",
                "Base Vestibular",
                35,
                "#0891b2",
                [],
            ),
            (
                "Química Geral, Materiais & Eletroquímica",
                "Vestibular (P0)",
                "P0",
                "Base Vestibular",
                40,
                "#059669",
                [],
            ),
            (
                "Redação Dissertativo-Argumentativa & Infraestrutura",
                "Vestibular (P0)",
                "P0",
                "Linguagens & Sociedade",
                60,
                "#7c3aed",
                [],
            ),
            (
                "Interpretação Técnica, Gráficos & Modelagem",
                "Vestibular (P0)",
                "P0",
                "Linguagens & Modelagem",
                45,
                "#4f46e5",
                [],
            ),
        ],
    },
    "P1": {
        "codigo": "P1",
        "id": "P1",
        "titulo": "P1 · 1º Semestre (Ciclo Básico I)",
        "semestre": "1º Semestre",
        "ciclo": "basico",
        "descricao": "Cálculo de uma variável, vetores no espaço, mecânica newtoniana, química tecnológica e expressão gráfica.",
        "materias": [
            (
                "Cálculo Diferencial e Integral I",
                "1º Semestre",
                "P1",
                "Ciências Básicas",
                20,
                "#2563eb",
                [],
            ),
            (
                "Geometria Analítica",
                "1º Semestre",
                "P1",
                "Ciências Básicas",
                25,
                "#3b82f6",
                [],
            ),
            (
                "Física Geral e Experimental I",
                "1º Semestre",
                "P1",
                "Ciências Básicas",
                30,
                "#0284c7",
                [],
            ),
            (
                "Química Tecnológica Aplicada",
                "1º Semestre",
                "P1",
                "Construção & Materiais",
                40,
                "#059669",
                [],
            ),
            (
                "Desenho Técnico & Geometria Descritiva",
                "1º Semestre",
                "P1",
                "Representação & BIM",
                35,
                "#0d9488",
                [],
            ),
        ],
    },
    "P2": {
        "codigo": "P2",
        "id": "P2",
        "titulo": "P2 · 2º Semestre (Ciclo Básico II)",
        "semestre": "2º Semestre",
        "ciclo": "basico",
        "descricao": "Integrais múltiplas, sistemas lineares, ondas/termodinâmica, algoritmos científicos e modelagem CAD/BIM.",
        "materias": [
            (
                "Cálculo Diferencial e Integral II",
                "2º Semestre",
                "P2",
                "Ciências Básicas",
                20,
                "#1d4ed8",
                ["Cálculo Diferencial e Integral I", "Geometria Analítica"],
            ),
            (
                "Álgebra Linear Aplicada",
                "2º Semestre",
                "P2",
                "Ciências Básicas",
                25,
                "#4f46e5",
                ["Geometria Analítica"],
            ),
            (
                "Física Geral e Experimental II",
                "2º Semestre",
                "P2",
                "Ciências Básicas",
                30,
                "#0369a1",
                ["Física Geral e Experimental I", "Cálculo Diferencial e Integral I"],
            ),
            (
                "Algoritmos e Programação Científica",
                "2º Semestre",
                "P2",
                "Computação & Modelagem",
                25,
                "#7c3aed",
                [],
            ),
            (
                "Modelagem da Informação da Construção (CAD/BIM)",
                "2º Semestre",
                "P2",
                "Representação & BIM",
                35,
                "#0f766e",
                ["Desenho Técnico & Geometria Descritiva"],
            ),
        ],
    },
    "P3": {
        "codigo": "P3",
        "id": "P3",
        "titulo": "P3 · 3º Semestre (Ciclo Básico III)",
        "semestre": "3º Semestre",
        "ciclo": "basico",
        "descricao": "Cálculo vetorial, eletromagnetismo, estática dos corpos rígidos, estatística, métodos numéricos e geologia.",
        "materias": [
            (
                "Cálculo Diferencial e Integral III",
                "3º Semestre",
                "P3",
                "Ciências Básicas",
                20,
                "#2563eb",
                ["Cálculo Diferencial e Integral II"],
            ),
            (
                "Física Geral e Experimental III",
                "3º Semestre",
                "P3",
                "Ciências Básicas",
                30,
                "#0284c7",
                ["Física Geral e Experimental II"],
            ),
            (
                "Mecânica Geral (Estática)",
                "3º Semestre",
                "P3",
                "Estruturas",
                20,
                "#4338ca",
                ["Física Geral e Experimental I", "Cálculo Diferencial e Integral I"],
            ),
            (
                "Probabilidade e Estatística Aplicada",
                "3º Semestre",
                "P3",
                "Ciências Básicas",
                30,
                "#6366f1",
                ["Cálculo Diferencial e Integral I"],
            ),
            (
                "Cálculo Numérico para Engenharia",
                "3º Semestre",
                "P3",
                "Computação & Modelagem",
                20,
                "#6d28d9",
                [
                    "Algoritmos e Programação Científica",
                    "Álgebra Linear Aplicada",
                    "Cálculo Diferencial e Integral II",
                ],
            ),
            (
                "Geologia de Engenharia",
                "3º Semestre",
                "P3",
                "Geotecnia",
                55,
                "#b45309",
                ["Química Tecnológica Aplicada"],
            ),
        ],
    },
    "P4": {
        "codigo": "P4",
        "id": "P4",
        "titulo": "P4 · 4º Semestre (Transição Básico-Profissionalizante)",
        "semestre": "4º Semestre",
        "ciclo": "basico",
        "descricao": "Equações diferenciais, esforços internos em barras, mecânica dos fluidos, materiais básicos e topografia.",
        "materias": [
            (
                "Cálculo IV & Equações Diferenciais (EDO)",
                "4º Semestre",
                "P4",
                "Ciências Básicas",
                20,
                "#1e40af",
                ["Cálculo Diferencial e Integral II", "Álgebra Linear Aplicada"],
            ),
            (
                "Resistência dos Materiais I",
                "4º Semestre",
                "P4",
                "Estruturas",
                20,
                "#dc2626",
                ["Mecânica Geral (Estática)", "Cálculo Diferencial e Integral II"],
            ),
            (
                "Fenômenos de Transporte",
                "4º Semestre",
                "P4",
                "Hidráulica & Saneamento",
                25,
                "#0891b2",
                ["Física Geral e Experimental II", "Cálculo Diferencial e Integral III"],
            ),
            (
                "Materiais de Construção Civil I",
                "4º Semestre",
                "P4",
                "Construção & Materiais",
                50,
                "#059669",
                ["Química Tecnológica Aplicada"],
            ),
            (
                "Topografia e Geoprocessamento",
                "4º Semestre",
                "P4",
                "Infraestrutura & Transportes",
                35,
                "#16a34a",
                ["Desenho Técnico & Geometria Descritiva", "Geometria Analítica"],
            ),
        ],
    },
    "P5": {
        "codigo": "P5",
        "id": "P5",
        "titulo": "P5 · 5º Semestre (Ciclo Profissionalizante I)",
        "semestre": "5º Semestre",
        "ciclo": "profissionalizante",
        "descricao": "Flexão/flambagem/Mohr, estruturas isostáticas, física dos solos, condutos forçados/livres e concreto fresco/endurecido.",
        "materias": [
            (
                "Resistência dos Materiais II",
                "5º Semestre",
                "P5",
                "Estruturas",
                20,
                "#dc2626",
                ["Resistência dos Materiais I"],
            ),
            (
                "Análise Estrutural I (Isostática)",
                "5º Semestre",
                "P5",
                "Estruturas",
                20,
                "#ea580c",
                ["Mecânica Geral (Estática)", "Resistência dos Materiais I"],
            ),
            (
                "Mecânica dos Solos I",
                "5º Semestre",
                "P5",
                "Geotecnia",
                35,
                "#b45309",
                ["Geologia de Engenharia", "Resistência dos Materiais I"],
            ),
            (
                "Hidráulica Geral e Condutos",
                "5º Semestre",
                "P5",
                "Hidráulica & Saneamento",
                30,
                "#0284c7",
                ["Fenômenos de Transporte"],
            ),
            (
                "Materiais de Construção Civil II",
                "5º Semestre",
                "P5",
                "Construção & Materiais",
                55,
                "#059669",
                ["Materiais de Construção Civil I"],
            ),
        ],
    },
    "P6": {
        "codigo": "P6",
        "id": "P6",
        "titulo": "P6 · 6º Semestre (Ciclo Profissionalizante II)",
        "semestre": "6º Semestre",
        "ciclo": "profissionalizante",
        "descricao": "Hiperestática, dimensionamento de vigas/lajes em concreto armado, resistência/adensamento de solos, hidrologia e instalações.",
        "materias": [
            (
                "Análise Estrutural II (Hiperestática)",
                "6º Semestre",
                "P6",
                "Estruturas",
                20,
                "#ea580c",
                ["Análise Estrutural I (Isostática)", "Resistência dos Materiais II"],
            ),
            (
                "Estruturas de Concreto Armado I",
                "6º Semestre",
                "P6",
                "Estruturas",
                25,
                "#7c3aed",
                ["Resistência dos Materiais II", "Materiais de Construção Civil II"],
            ),
            (
                "Mecânica dos Solos II",
                "6º Semestre",
                "P6",
                "Geotecnia",
                30,
                "#d97706",
                ["Mecânica dos Solos I"],
            ),
            (
                "Hidrologia e Drenagem Urbana",
                "6º Semestre",
                "P6",
                "Hidráulica & Saneamento",
                30,
                "#0284c7",
                ["Hidráulica Geral e Condutos", "Probabilidade e Estatística Aplicada"],
            ),
            (
                "Tecnologia da Construção Civil I",
                "6º Semestre",
                "P6",
                "Construção & Materiais",
                50,
                "#0d9488",
                [
                    "Materiais de Construção Civil II",
                    "Modelagem da Informação da Construção (CAD/BIM)",
                ],
            ),
            (
                "Instalações Hidrossanitárias Prediais",
                "6º Semestre",
                "P6",
                "Hidráulica & Saneamento",
                35,
                "#0891b2",
                ["Hidráulica Geral e Condutos"],
            ),
        ],
    },
    "P7": {
        "codigo": "P7",
        "id": "P7",
        "titulo": "P7 · 7º Semestre (Ciclo Profissionalizante III)",
        "semestre": "7º Semestre",
        "ciclo": "profissionalizante",
        "descricao": "Pilares/fundações em concreto, sapatas/estacas/arrimos, projeto geométrico viário, vedações/acabamentos e elétrica predial.",
        "materias": [
            (
                "Estruturas de Concreto Armado II",
                "7º Semestre",
                "P7",
                "Estruturas",
                20,
                "#dc2626",
                ["Estruturas de Concreto Armado I", "Análise Estrutural II (Hiperestática)"],
            ),
            (
                "Fundações e Obras de Contenção",
                "7º Semestre",
                "P7",
                "Geotecnia",
                25,
                "#b45309",
                ["Mecânica dos Solos II", "Estruturas de Concreto Armado I"],
            ),
            (
                "Estradas e Projeto Geométrico de Transportes",
                "7º Semestre",
                "P7",
                "Infraestrutura & Transportes",
                35,
                "#65a30d",
                ["Topografia e Geoprocessamento", "Mecânica dos Solos I"],
            ),
            (
                "Tecnologia da Construção Civil II",
                "7º Semestre",
                "P7",
                "Construção & Materiais",
                50,
                "#0f766e",
                ["Tecnologia da Construção Civil I"],
            ),
            (
                "Instalações Elétricas Prediais",
                "7º Semestre",
                "P7",
                "Construção & Materiais",
                35,
                "#ca8a04",
                [
                    "Física Geral e Experimental III",
                    "Modelagem da Informação da Construção (CAD/BIM)",
                ],
            ),
        ],
    },
    "P8": {
        "codigo": "P8",
        "id": "P8",
        "titulo": "P8 · 8º Semestre (Ciclo Avançado & Obra I)",
        "semestre": "8º Semestre",
        "ciclo": "avancado",
        "descricao": "Pavimentos rodoviários, abastecimento de água e esgotamento sanitário, aço, madeira e concreto protendido.",
        "materias": [
            (
                "Pavimentação Rodoviária e Urbana",
                "8º Semestre",
                "P8",
                "Infraestrutura & Transportes",
                30,
                "#4d7c0f",
                ["Estradas e Projeto Geométrico de Transportes", "Mecânica dos Solos II"],
            ),
            (
                "Saneamento Básico (Água e Esgoto)",
                "8º Semestre",
                "P8",
                "Hidráulica & Saneamento",
                35,
                "#0891b2",
                ["Hidráulica Geral e Condutos", "Hidrologia e Drenagem Urbana"],
            ),
            (
                "Estruturas Metálicas",
                "8º Semestre",
                "P8",
                "Estruturas",
                25,
                "#475569",
                ["Resistência dos Materiais II", "Análise Estrutural II (Hiperestática)"],
            ),
            (
                "Estruturas de Madeira",
                "8º Semestre",
                "P8",
                "Estruturas",
                30,
                "#92400e",
                ["Resistência dos Materiais II", "Análise Estrutural I (Isostática)"],
            ),
            (
                "Concreto Protendido",
                "8º Semestre",
                "P8",
                "Estruturas",
                20,
                "#9333ea",
                ["Estruturas de Concreto Armado II"],
            ),
        ],
    },
    "P9": {
        "codigo": "P9",
        "id": "P9",
        "titulo": "P9 · 9º Semestre (Ciclo Avançado & Obra II)",
        "semestre": "9º Semestre",
        "ciclo": "avancado",
        "descricao": "Pontes e OAE, planejamento/orçamento (SINAPI/BDI/CPM), patologia das construções, NR-18 e engenharia de avaliações.",
        "materias": [
            (
                "Pontes e Obras de Arte Especiais",
                "9º Semestre",
                "P9",
                "Estruturas",
                25,
                "#7c3aed",
                ["Concreto Protendido", "Fundações e Obras de Contenção"],
            ),
            (
                "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
                "9º Semestre",
                "P9",
                "Gestão & Obra",
                40,
                "#0d9488",
                ["Tecnologia da Construção Civil II"],
            ),
            (
                "Patologia e Recuperação das Estruturas",
                "9º Semestre",
                "P9",
                "Construção & Materiais",
                45,
                "#ea580c",
                ["Estruturas de Concreto Armado II", "Materiais de Construção Civil II"],
            ),
            (
                "Gestão de Canteiro e Segurança do Trabalho (NR-18)",
                "9º Semestre",
                "P9",
                "Gestão & Obra",
                55,
                "#16a34a",
                ["Tecnologia da Construção Civil II"],
            ),
            (
                "Perícias de Engenharia e Avaliações de Imóveis",
                "9º Semestre",
                "P9",
                "Gestão & Obra",
                50,
                "#1e3a8a",
                ["Probabilidade e Estatística Aplicada", "Tecnologia da Construção Civil II"],
            ),
        ],
    },
    "P10": {
        "codigo": "P10",
        "id": "P10",
        "titulo": "P10 · 10º Semestre (Síntese Profissional & TCC)",
        "semestre": "10º Semestre",
        "ciclo": "avancado",
        "descricao": "Gestão ambiental, legislação profissional, gerenciamento integrado BIM 4D/5D, estágio supervisionado e TCC.",
        "materias": [
            (
                "Gestão Ambiental, Sustentabilidade e Licenciamento",
                "10º Semestre",
                "P10",
                "Gestão & Obra",
                60,
                "#15803d",
                ["Saneamento Básico (Água e Esgoto)"],
            ),
            (
                "Ética Profissional, Legislação e Responsabilidade Técnica",
                "10º Semestre",
                "P10",
                "Gestão & Obra",
                70,
                "#4338ca",
                [],
            ),
            (
                "Gerenciamento Integrado de Empreendimentos e BIM 4D/5D",
                "10º Semestre",
                "P10",
                "Gestão & Obra",
                45,
                "#0284c7",
                [
                    "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
                    "Modelagem da Informação da Construção (CAD/BIM)",
                ],
            ),
            (
                "Estágio Supervisionado em Engenharia Civil",
                "10º Semestre",
                "P10",
                "Projeto Final",
                50,
                "#0f766e",
                ["Gestão de Canteiro e Segurança do Trabalho (NR-18)"],
            ),
            (
                "Trabalho de Conclusão de Curso (TCC)",
                "10º Semestre",
                "P10",
                "Projeto Final",
                50,
                "#1d4ed8",
                [
                    "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
                    "Fundações e Obras de Contenção",
                ],
            ),
        ],
    },
}


def _normalizar_chave_nome(texto: str) -> str:
    sem_acentos = "".join(
        ch
        for ch in unicodedata.normalize("NFD", str(texto or ""))
        if unicodedata.category(ch) != "Mn"
    )
    return re.sub(r"\s+", " ", sem_acentos.strip().lower())


def _construir_mapa_prerequisitos() -> Dict[str, List[str]]:
    mapa: Dict[str, List[str]] = {}
    for info in GRADE_JORNADA_ENG_CIVIL.values():
        for item in info["materias"]:
            nome, _, _, _, _, _, prereqs = item
            mapa[_normalizar_chave_nome(nome)] = list(prereqs)

    # Aliases para disciplinas compostas do boot legado e dos 3 macro-ciclos (IMP-008)
    aliases_legados: Dict[str, List[str]] = {
        "analise estrutural / hiperestatica": [
            "Análise Estrutural I (Isostática)",
            "Resistência dos Materiais II",
        ],
        "mecanica dos solos i e ii": [
            "Geologia de Engenharia",
            "Resistência dos Materiais I",
        ],
        "hidraulica geral e aplicada": ["Fenômenos de Transporte"],
        "topografia e geotecnia aplicada": [
            "Desenho Técnico & Geometria Descritiva",
            "Geometria Analítica",
        ],
        "topografia & geoprocessamento": [
            "Desenho Técnico & Geometria Descritiva",
            "Geometria Analítica",
        ],
        "materiais de construcao civil": ["Materiais de Construção Civil I"],
        "concreto armado i": [
            "Resistência dos Materiais II",
            "Materiais de Construção Civil II",
        ],
        "hidrologia & drenagem urbana": [
            "Hidráulica Geral e Condutos",
            "Probabilidade e Estatística Aplicada",
        ],
        "fundacoes e obras de terra": [
            "Mecânica dos Solos II",
            "Estruturas de Concreto Armado I",
        ],
        "estradas, transportes & pavimentacao": [
            "Topografia e Geoprocessamento",
            "Mecânica dos Solos I",
        ],
        "concreto armado ii & protendido": [
            "Estruturas de Concreto Armado I",
            "Análise Estrutural II (Hiperestática)",
        ],
        "estruturas metalicas & de madeira": [
            "Resistência dos Materiais II",
            "Análise Estrutural II (Hiperestática)",
        ],
        "saneamento basico (agua & esgoto)": [
            "Hidráulica Geral e Condutos",
            "Hidrologia e Drenagem Urbana",
        ],
        "pontes & obras de arte especiais": [
            "Concreto Protendido",
            "Fundações e Obras de Contenção",
        ],
        "planejamento, orcamento & bim 4d/5d": ["Tecnologia da Construção Civil II"],
        "patologia & recuperacao das estruturas": [
            "Estruturas de Concreto Armado II",
            "Materiais de Construção Civil II",
        ],
        "gestao de canteiro & seguranca (nr-18)": ["Tecnologia da Construção Civil II"],
        "tcc / projeto integrador de engenharia civil": [
            "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
            "Fundações e Obras de Contenção",
        ],
        "estatistica & probabilidade": ["Cálculo Diferencial e Integral I"],
    }
    for alias, prereqs in aliases_legados.items():
        mapa.setdefault(_normalizar_chave_nome(alias), list(prereqs))
    return mapa


_MAPA_PREREQUISITOS_DCN: Dict[str, List[str]] = _construir_mapa_prerequisitos()


def inferir_periodo_codigo(semestre: str, default: str = "P5") -> str:
    """
    Infere `periodo_codigo` ('P0'..'P10' ou 'ELETIVA') a partir do campo textual `semestre`.
    Exemplos:
      - '6º Semestre' -> 'P6'
      - '1º–3º Semestres' -> 'P1'
      - '4º Semestre' -> 'P4'
      - '10º Semestre' -> 'P10'
      - 'Vestibular' / 'P0' -> 'P0'
      - 'Eletiva' / 'Optativa' -> 'ELETIVA'
    """
    bruto = str(semestre or "").strip()
    if not bruto:
        return default

    upper = bruto.upper()
    if upper in PERIODOS_DISCIPLINA_VALIDOS:
        return upper

    norm = _normalizar_chave_nome(bruto)
    if "vestibular" in norm or "enem" in norm or "pre-engenharia" in norm:
        return "P0"
    if "eletiv" in norm or "optativ" in norm:
        return "ELETIVA"

    m_cod = re.search(r"\bP(10|[0-9])\b", upper)
    if m_cod:
        return f"P{int(m_cod.group(1))}"

    numeros = [int(n) for n in re.findall(r"\d+", bruto)]
    for num in numeros:
        if 0 <= num <= 10:
            return f"P{num}"

    return default


def calcular_status_grade_relativo(periodo_disciplina: str, periodo_ativo: str) -> str:
    """
    Calcula `status_grade` relativo ao `periodo_ativo` do estudante:
      - periodo_disciplina < periodo_ativo -> 'concluida'
      - periodo_disciplina == periodo_ativo -> 'cursando'
      - periodo_disciplina > periodo_ativo -> 'planejada'
    Se `periodo_ativo` for 'TODOS'/'ELETIVA' ou fora da escala ordinal, retorna 'cursando'.
    """
    p_disc = str(periodo_disciplina or "").strip().upper()
    p_ativo = str(periodo_ativo or "").strip().upper()
    if p_disc in ORDEM_PERIODOS and p_ativo in ORDEM_PERIODOS:
        ord_d = ORDEM_PERIODOS[p_disc]
        ord_a = ORDEM_PERIODOS[p_ativo]
        if ord_d < ord_a:
            return "concluida"
        if ord_d > ord_a:
            return "planejada"
        return "cursando"
    return "cursando"


def obter_prerequisitos_dcn(nome_disciplina: str) -> List[str]:
    """Retorna a lista canônica de pré-requisitos DCN MEC para `nome_disciplina` (ou `[]`)."""
    chave = _normalizar_chave_nome(nome_disciplina)
    if not chave:
        return []
    return list(_MAPA_PREREQUISITOS_DCN.get(chave, []))


def _construir_mapa_periodo_dcn() -> Dict[str, str]:
    mapa_p: Dict[str, str] = {}
    for cod_p, info in GRADE_JORNADA_ENG_CIVIL.items():
        for item in info["materias"]:
            nome_m, _, p_cod, _, _, _, _ = item
            mapa_p[_normalizar_chave_nome(nome_m)] = str(p_cod)
    return mapa_p


_MAPA_PERIODO_DCN: Dict[str, str] = _construir_mapa_periodo_dcn()


def _extrair_lista_prerequisitos_registro(reg: Dict[str, Any]) -> List[str]:
    bruto = reg.get("prerequisitos")
    if isinstance(bruto, list):
        return [str(x).strip() for x in bruto if str(x or "").strip()]
    raw_json = reg.get("prerequisitos_json")
    if isinstance(raw_json, str) and raw_json.strip():
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x or "").strip()]
        except Exception:
            return []
    return []


def obter_cadeia_prerequisitos(
    nome_disciplina: str,
    prerequisitos_diretos: Optional[List[str]] = None,
    profundidade_max: int = 3,
    mapa_extra: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, Any]:
    """
    Percorre deterministicamente (BFS por nível + detecção DFS de ciclo real) a cadeia
    de pré-requisitos de `nome_disciplina` até `profundidade_max`, protegida por `visited`
    contra ciclos (`A -> A` ou `A -> B -> A`) sem confundir grafos diamante (DAG) com ciclos.
    """
    nome_limpo = str(nome_disciplina or "").strip()
    chave_raiz = _normalizar_chave_nome(nome_limpo)
    if not chave_raiz or int(profundidade_max or 0) <= 0:
        return {
            "disciplina": nome_limpo,
            "diretos": [],
            "indiretos": [],
            "todos": [],
            "ciclo_detectado": False,
        }

    limite = max(1, int(profundidade_max or 3))
    mapa_norm_extra: Dict[str, List[str]] = {}
    if isinstance(mapa_extra, dict):
        for k_ex, v_ex in mapa_extra.items():
            kn = _normalizar_chave_nome(str(k_ex))
            if kn and isinstance(v_ex, list):
                mapa_norm_extra[kn] = [str(x).strip() for x in v_ex if str(x or "").strip()]

    def _vizinhos(nome_no: str, eh_raiz: bool = False) -> List[str]:
        if eh_raiz and prerequisitos_diretos is not None:
            return [str(x).strip() for x in prerequisitos_diretos if str(x or "").strip()]
        ch = _normalizar_chave_nome(nome_no)
        if ch in mapa_norm_extra:
            return list(mapa_norm_extra[ch])
        return obter_prerequisitos_dcn(nome_no)

    # 1. Detecção formal de ciclo direcionado (aresta de retorno para ancestral na pilha ativa)
    cor_dfs: Dict[str, int] = {}  # 1 = cinza (na pilha), 2 = preto (fechado)
    ciclo_detectado = False

    def _dfs_ciclo(nome_no: str, prof: int, eh_raiz: bool = False) -> None:
        nonlocal ciclo_detectado
        ch = _normalizar_chave_nome(nome_no)
        if not ch or prof > limite + 2:
            return
        cor_dfs[ch] = 1
        for viz in _vizinhos(nome_no, eh_raiz=eh_raiz):
            ch_v = _normalizar_chave_nome(viz)
            if not ch_v:
                continue
            est_v = cor_dfs.get(ch_v, 0)
            if est_v == 1:
                ciclo_detectado = True
                continue
            if est_v == 0:
                _dfs_ciclo(viz, prof + 1, eh_raiz=False)
        cor_dfs[ch] = 2

    _dfs_ciclo(nome_limpo, 0, eh_raiz=True)

    # 2. Travessia BFS determinística por distância mínima com proteção anti-ciclo `visited`
    visited: Set[str] = {chave_raiz}
    diretos: List[str] = []
    indiretos: List[str] = []
    fila: deque[Tuple[str, int]] = deque()

    for pre_1 in _vizinhos(nome_limpo, eh_raiz=True):
        ch_1 = _normalizar_chave_nome(pre_1)
        if not ch_1 or ch_1 in visited:
            continue
        visited.add(ch_1)
        diretos.append(pre_1)
        if limite >= 2:
            fila.append((pre_1, 1))

    while fila:
        atual_nome, nivel_atual = fila.popleft()
        prox_nivel = nivel_atual + 1
        if prox_nivel > limite:
            continue
        for pre_n in _vizinhos(atual_nome, eh_raiz=False):
            ch_n = _normalizar_chave_nome(pre_n)
            if not ch_n or ch_n in visited:
                continue
            visited.add(ch_n)
            indiretos.append(pre_n)
            if prox_nivel < limite:
                fila.append((pre_n, prox_nivel))

    return {
        "disciplina": nome_limpo,
        "diretos": diretos,
        "indiretos": indiretos,
        "todos": diretos + indiretos,
        "ciclo_detectado": ciclo_detectado,
    }


def sugerir_revisao_base_gargalo(
    disciplina: Any,
    fase_gargalo: str = "",
    disciplinas_cadastradas: Optional[List[Dict[str, Any]]] = None,
    catalogo: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Cruza `prerequisitos_json` + grafo DCN MEC com disciplinas cadastradas e fichas de base
    (`P0..P4`) do catálogo para sugerir revisão socrática focalizada ao detectar gargalo.
    """
    fase_norm = str(fase_gargalo or "").strip().lower()
    if fase_norm not in ("input", "elaboracao", "saida"):
        fase_norm = "elaboracao" if fase_gargalo else ""

    lista_cad = list(disciplinas_cadastradas or [])
    mapa_cad_por_nome: Dict[str, Dict[str, Any]] = {}
    mapa_prereqs_extra: Dict[str, List[str]] = {}

    for d_cad in lista_cad:
        if not isinstance(d_cad, dict):
            continue
        nm = str(d_cad.get("nome") or "").strip()
        ch_nm = _normalizar_chave_nome(nm)
        if not ch_nm:
            continue
        mapa_cad_por_nome[ch_nm] = d_cad
        pr_cad = _extrair_lista_prerequisitos_registro(d_cad)
        if pr_cad:
            mapa_prereqs_extra[ch_nm] = pr_cad

    prereqs_diretos_custom: Optional[List[str]] = None
    if isinstance(disciplina, dict):
        nome_origem = str(disciplina.get("nome") or "").strip()
        periodo_origem = str(
            disciplina.get("periodo_codigo")
            or inferir_periodo_codigo(str(disciplina.get("semestre") or ""), default="P5")
        ).strip().upper()
        pr_proprios = _extrair_lista_prerequisitos_registro(disciplina)
        pr_dcn = obter_prerequisitos_dcn(nome_origem)
        if pr_proprios:
            vistos_p = {_normalizar_chave_nome(x) for x in pr_proprios}
            combinados = list(pr_proprios) + [
                x for x in pr_dcn if _normalizar_chave_nome(x) not in vistos_p
            ]
            prereqs_diretos_custom = combinados
        elif pr_dcn:
            prereqs_diretos_custom = pr_dcn
        else:
            prereqs_diretos_custom = []
    else:
        nome_origem = str(disciplina or "").strip()
        ch_orig = _normalizar_chave_nome(nome_origem)
        reg_cad = mapa_cad_por_nome.get(ch_orig)
        if reg_cad:
            periodo_origem = str(
                reg_cad.get("periodo_codigo")
                or inferir_periodo_codigo(str(reg_cad.get("semestre") or ""), default="P5")
            ).strip().upper()
            pr_cad_orig = _extrair_lista_prerequisitos_registro(reg_cad)
            pr_dcn = obter_prerequisitos_dcn(nome_origem)
            if pr_cad_orig:
                vistos_p = {_normalizar_chave_nome(x) for x in pr_cad_orig}
                prereqs_diretos_custom = list(pr_cad_orig) + [
                    x for x in pr_dcn if _normalizar_chave_nome(x) not in vistos_p
                ]
            else:
                prereqs_diretos_custom = pr_dcn
        else:
            periodo_origem = _MAPA_PERIODO_DCN.get(ch_orig, "P5")
            prereqs_diretos_custom = None

    cadeia = obter_cadeia_prerequisitos(
        nome_origem,
        prerequisitos_diretos=prereqs_diretos_custom,
        profundidade_max=3,
        mapa_extra=mapa_prereqs_extra,
    )
    diretos = cadeia["diretos"]
    indiretos = cadeia["indiretos"]
    todos = cadeia["todos"]

    if not todos:
        return {
            "tem_sugestao": False,
            "disciplina_origem": nome_origem,
            "periodo_origem": periodo_origem,
            "fase_gargalo": fase_norm,
            "prerequisitos_diretos": [],
            "prerequisitos_indiretos": [],
            "prerequisitos_cadastrados": [],
            "ciclo_detectado": cadeia["ciclo_detectado"],
            "fichas_base_recomendadas": [],
            "mensagem_socratica": "",
        }

    prereqs_cadastrados: List[Dict[str, Any]] = []
    for idx_p, nome_pre in enumerate(todos):
        ch_pre = _normalizar_chave_nome(nome_pre)
        reg = mapa_cad_por_nome.get(ch_pre)
        p_cod_pre = (
            str(reg.get("periodo_codigo") or "").strip().upper()
            if reg
            else _MAPA_PERIODO_DCN.get(ch_pre, "P1")
        )
        prereqs_cadastrados.append(
            {
                "nome": nome_pre,
                "tipo": "direto" if idx_p < len(diretos) else "indireto",
                "periodo_codigo": p_cod_pre or "P1",
                "cadastrada": bool(reg),
                "disciplina_id": int(reg["id"]) if (reg and reg.get("id") is not None) else None,
                "status_grade": str(reg.get("status_grade") or "planejada") if reg else "nao_carregada",
            }
        )

    if catalogo is None:
        from . import CATALOGO_ENGENHARIA_CIVIL

        acervo = CATALOGO_ENGENHARIA_CIVIL
    else:
        acervo = catalogo

    periodos_base_set = {"P0", "P1", "P2", "P3", "P4"}
    chaves_diretos = {_normalizar_chave_nome(d) for d in diretos}
    chaves_indiretos = {_normalizar_chave_nome(d) for d in indiretos}
    tokens_todos = {
        tok
        for d in todos
        for tok in re.findall(r"[a-z]{5,}", _normalizar_chave_nome(d))
        if tok not in {"engenharia", "civil", "geral", "experimental", "aplicada", "diferencial"}
    }

    termos_fase = {
        "input": ("escala", "unidade", "vetor", "desenho", "granulometria", "rqd", "cota"),
        "elaboracao": ("derivada", "integral", "equilibrio", "hooke", "rigidez", "edo", "reynolds", "hidratacao"),
        "saida": ("estatistica", "f_ck", "trapezios", "steiner", "empolamento", "nega"),
    }.get(fase_norm, ())

    pontuadas: List[Tuple[float, int, Dict[str, Any]]] = []
    for idx_f, ficha in enumerate(acervo):
        periodos_f = {str(p).strip().upper() for p in (ficha.get("periodos") or [])}
        if not periodos_f.intersection(periodos_base_set):
            continue

        alvos_norm = [_normalizar_chave_nome(a) for a in (ficha.get("disciplinas_alvo") or []) if a]
        eixo_norm = _normalizar_chave_nome(str(ficha.get("eixo") or ""))
        conceito_norm = _normalizar_chave_nome(str(ficha.get("conceito") or ""))
        gatilhos_norm = " ".join(_normalizar_chave_nome(g) for g in (ficha.get("gatilhos") or []))
        bloco_ficha = f"{eixo_norm} {conceito_norm} {gatilhos_norm} {' '.join(alvos_norm)}"

        score = 0.0
        for a_norm in alvos_norm:
            if a_norm in chaves_diretos or any(
                len(cd) >= 5 and (cd in a_norm or a_norm in cd) for cd in chaves_diretos
            ):
                score += 4.5
            elif a_norm in chaves_indiretos or any(
                len(ci) >= 5 and (ci in a_norm or a_norm in ci) for ci in chaves_indiretos
            ):
                score += 2.8

        hits_tok = sum(1 for tk in tokens_todos if tk in bloco_ficha)
        score += min(hits_tok * 0.9, 2.7)

        if score <= 0.0:
            continue

        if ficha.get("onde_vira_obra"):
            score += 1.2
        if termos_fase and any(tf in bloco_ficha for tf in termos_fase):
            score += 0.8

        pontuadas.append((round(score, 6), -idx_f, ficha))

    # Fallback determinístico caso pré-requisito customizado do aluno não tenha match lexical direto
    if not pontuadas:
        for idx_f, ficha in enumerate(acervo):
            periodos_f = {str(p).strip().upper() for p in (ficha.get("periodos") or [])}
            if periodos_f.intersection({"P1", "P2", "P3", "P4"}):
                bonus = 1.0 if ficha.get("onde_vira_obra") else 0.0
                pontuadas.append((bonus, -idx_f, ficha))
                if len(pontuadas) >= 3:
                    break

    pontuadas.sort(key=lambda t: (t[0], t[1]), reverse=True)
    fichas_recomendadas: List[Dict[str, Any]] = []
    for _, _, f_sel in pontuadas[:3]:
        fichas_recomendadas.append(
            {
                "conceito": str(f_sel.get("conceito") or ""),
                "formula": str(f_sel.get("formula") or ""),
                "eixo": str(f_sel.get("eixo") or ""),
                "periodos": list(f_sel.get("periodos") or []),
                "disciplinas_alvo": list(f_sel.get("disciplinas_alvo") or []),
                "pratica_obra": str(f_sel.get("pratica_obra") or ""),
                "onde_vira_obra": str(f_sel.get("onde_vira_obra") or f_sel.get("pratica_obra") or ""),
            }
        )

    rotulo_fase = {
        "input": "1. Leitura & Dados (grandezas e unidades SI)",
        "elaboracao": "2. Modelagem Física (equações e hipóteses)",
        "saida": "3. Verificação & Decisão (ordem de grandeza e memorial)",
    }.get(fase_norm, "resolução da estação")

    pre_foco = diretos[0]
    extra_ind = f" (apoiada em {', '.join(indiretos[:2])})" if indiretos else ""
    mensagem_socratica = (
        f"Gargalo identificado em {nome_origem} ({periodo_origem}) na etapa de {rotulo_fase}: "
        f"antes de repetir a conta, revise a base estruturante em {pre_foco}{extra_ind} "
        f"e verifique como esse fundamento vira critério real de projeto e obra."
    )

    return {
        "tem_sugestao": True,
        "disciplina_origem": nome_origem,
        "periodo_origem": periodo_origem,
        "fase_gargalo": fase_norm,
        "prerequisitos_diretos": diretos,
        "prerequisitos_indiretos": indiretos,
        "prerequisitos_cadastrados": prereqs_cadastrados,
        "ciclo_detectado": cadeia["ciclo_detectado"],
        "fichas_base_recomendadas": fichas_recomendadas,
        "mensagem_socratica": mensagem_socratica,
    }
