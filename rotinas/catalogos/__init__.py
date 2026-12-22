"""
SUBPACOTE MODULAR DE CATÁLOGOS E GRADES DCN: `rotinas/catalogos/__init__.py`
============================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Unifica:
- `CATALOGO_ENGENHARIA_3_ANO` / `CATALOGO_ENGENHARIA_CIVIL` (66 fichas auditadas
  particionadas em Vestibular P0, Básico P1–P4, Profissionalizante P5–P7 e Avançado P8–P10,
  preservando identidade de objeto `CATALOGO_ENGENHARIA_CIVIL is CATALOGO_ENGENHARIA_3_ANO`);
- `PERIODOS_VALIDOS` e `GRADE_JORNADA_ENG_CIVIL` (`P0` Vestibular + `P1..P10` DCNs MEC);
- `obter_catalogo_por_periodo` e `rotear_fichas_catalogo`.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .ciclo_avancado import FICHAS_CICLO_AVANCADO
from .ciclo_basico import FICHAS_CICLO_BASICO
from .ciclo_profissionalizante import FICHAS_CICLO_PROFISSIONALIZANTE
from .p0_vestibular import (
    FICHAS_P0_VESTIBULAR,
    PESOS_SISU_PRESETS,
    calcular_simulacao_sisu,
)
from .grades_dcn import (
    GRADE_JORNADA_ENG_CIVIL,
    ORDEM_PERIODOS,
    PERIODOS_ATIVOS_VALIDOS,
    PERIODOS_DISCIPLINA_VALIDOS,
    PERIODOS_VALIDOS,
    STATUS_GRADE_VALIDOS,
    calcular_status_grade_relativo,
    inferir_periodo_codigo,
    obter_cadeia_prerequisitos,
    obter_prerequisitos_dcn,
    sugerir_revisao_base_gargalo,
)
from .ies_brasil import (
    CATALOGO_IES_ENG_CIVIL_BRASIL,
    UFS_BRASIL,
    carregar_catalogo_ies_ativo,
    obter_caminho_cache_ies,
    validar_registro_ies,
)
from .roteador import rotear_fichas_catalogo

CATALOGO_ENGENHARIA_3_ANO: List[Dict[str, Any]] = (
    list(FICHAS_CICLO_PROFISSIONALIZANTE)
    + list(FICHAS_CICLO_BASICO)
    + list(FICHAS_CICLO_AVANCADO)
    + list(FICHAS_P0_VESTIBULAR)
)

CATALOGO_ENGENHARIA_CIVIL = CATALOGO_ENGENHARIA_3_ANO


def obter_catalogo_por_periodo(
    periodo_codigo: str = "",
    incluir_base: bool = False,
) -> List[Dict[str, Any]]:
    """
    Retorna as fichas associadas a um `periodo_codigo` ('P0'..'P10') ou macro-ciclo
    ('basico', 'profissionalizante', 'avancado'). Para '', 'TODOS' ou 'ELETIVA',
    devolve a cópia integral de `CATALOGO_ENGENHARIA_CIVIL`.
    """
    chave_raw = str(periodo_codigo or "").strip()
    if not chave_raw:
        return list(CATALOGO_ENGENHARIA_CIVIL)

    low = chave_raw.lower()
    if low == "vestibular":
        return list(FICHAS_P0_VESTIBULAR)
    if low == "basico":
        return list(FICHAS_CICLO_BASICO)
    if low == "profissionalizante":
        return list(FICHAS_CICLO_PROFISSIONALIZANTE)
    if low == "avancado":
        return list(FICHAS_CICLO_AVANCADO)

    up = chave_raw.upper()
    if up in ("TODOS", "ELETIVA"):
        return list(CATALOGO_ENGENHARIA_CIVIL)
    if up not in ORDEM_PERIODOS:
        raise ValueError(
            f"Período inválido '{periodo_codigo}'. Use P0..P10, ELETIVA, TODOS ou basico/profissionalizante/avancado."
        )

    ord_alvo = ORDEM_PERIODOS[up]
    selecionadas: List[Dict[str, Any]] = []
    for ficha in CATALOGO_ENGENHARIA_CIVIL:
        periodos_ficha = [str(p).upper() for p in (ficha.get("periodos") or [])]
        if up in periodos_ficha:
            selecionadas.append(ficha)
        elif incluir_base and any(
            ORDEM_PERIODOS.get(p, 99) <= ord_alvo for p in periodos_ficha
        ):
            selecionadas.append(ficha)
    return selecionadas


__all__ = [
    "CATALOGO_ENGENHARIA_3_ANO",
    "CATALOGO_ENGENHARIA_CIVIL",
    "FICHAS_CICLO_BASICO",
    "FICHAS_CICLO_PROFISSIONALIZANTE",
    "FICHAS_CICLO_AVANCADO",
    "FICHAS_P0_VESTIBULAR",
    "PESOS_SISU_PRESETS",
    "calcular_simulacao_sisu",
    "PERIODOS_VALIDOS",
    "PERIODOS_DISCIPLINA_VALIDOS",
    "PERIODOS_ATIVOS_VALIDOS",
    "STATUS_GRADE_VALIDOS",
    "GRADE_JORNADA_ENG_CIVIL",
    "CATALOGO_IES_ENG_CIVIL_BRASIL",
    "UFS_BRASIL",
    "carregar_catalogo_ies_ativo",
    "obter_caminho_cache_ies",
    "validar_registro_ies",
    "calcular_status_grade_relativo",
    "inferir_periodo_codigo",
    "obter_cadeia_prerequisitos",
    "obter_prerequisitos_dcn",
    "sugerir_revisao_base_gargalo",
    "obter_catalogo_por_periodo",
    "rotear_fichas_catalogo",
]
