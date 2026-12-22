"""
ROTEADOR DETERMINÍSTICO PONDERADO DE CATÁLOGOS: `rotinas/catalogos/roteador.py`
===============================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Seleciona as fichas técnicas mais relevantes combinando deterministicamente:
1. Hits de `gatilhos` no texto e contexto da disciplina;
2. Afinidade com `disciplinas_alvo` e `eixo`;
3. Bônus contextual de `periodo_codigo` (sem bloquear base interdisciplinar);
4. Presença de `unidades_chave` e normas técnicas (`ABNT NBR`) no texto.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Optional, Set, Tuple

from .grades_dcn import ORDEM_PERIODOS


def _normalizar_texto(texto: str) -> str:
    sem_acentos = "".join(
        ch
        for ch in unicodedata.normalize("NFD", str(texto or ""))
        if unicodedata.category(ch) != "Mn"
    )
    return sem_acentos.lower()


def _contem_unidade_ou_norma(texto_bruto: str, texto_norm: str, unidade: str) -> Tuple[bool, bool]:
    """Retorna `(encontrou, eh_norma_nbr)` para um item de `unidades_chave`."""
    u_raw = str(unidade or "").strip()
    if not u_raw:
        return False, False
    u_norm = _normalizar_texto(u_raw)

    if u_norm.startswith("nbr"):
        num = re.sub(r"\D+", "", u_norm)
        if num and re.search(rf"\bnbr\s*0*{re.escape(num)}\b", texto_norm):
            return True, True
        return False, True

    # Símbolos curtos ou unidades SI: exige fronteira de palavra quando alfanumérico puro
    if re.fullmatch(r"[a-z0-9_]+", u_norm):
        if len(u_norm) <= 1:
            return False, False
        return bool(re.search(rf"\b{re.escape(u_norm)}\b", texto_norm)), False

    return (u_raw.lower() in texto_bruto.lower() or u_norm in texto_norm), False


def rotear_fichas_catalogo(
    texto: str,
    disciplina_nome: str = "",
    periodo_codigo: str = "",
    top_k: int = 3,
    catalogo: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Roteia e ordena até `top_k` fichas do catálogo técnico de Engenharia Civil.
    Nunca bloqueia fichas de períodos anteriores (transferência interdisciplinar):
    `periodo_codigo` atua como bônus contextual e critério de desempate.
    """
    if catalogo is None:
        from . import CATALOGO_ENGENHARIA_CIVIL

        fichas = CATALOGO_ENGENHARIA_CIVIL
    else:
        fichas = catalogo

    limite = max(1, int(top_k or 3))
    texto_str = str(texto or "")
    disc_str = str(disciplina_nome or "")
    periodo_up = str(periodo_codigo or "").strip().upper()

    texto_only_norm = _normalizar_texto(texto_str)
    disc_norm = _normalizar_texto(disc_str)
    combinado_lower = (texto_str + " " + disc_str).lower()
    combinado_norm = _normalizar_texto(combinado_lower)

    candidatos: List[Tuple[float, int, int, Dict[str, Any]]] = []

    for idx, item in enumerate(fichas):
        gatilhos = item.get("gatilhos") or []
        vistos_norm: Set[str] = set()
        hits_combinado = 0
        hits_texto_direto = 0

        for g in gatilhos:
            g_str = str(g or "").strip().lower()
            g_norm = _normalizar_texto(g_str)
            if not g_norm or g_norm in vistos_norm:
                continue
            if g_str in combinado_lower or g_norm in combinado_norm:
                vistos_norm.add(g_norm)
                hits_combinado += 1
                if g_str in texto_str.lower() or g_norm in texto_only_norm:
                    hits_texto_direto += 1

        if hits_combinado == 0:
            continue

        # (1) Pontuação base de gatilhos (priorizando match direto no texto do material)
        score = (hits_combinado * 3.0) + (hits_texto_direto * 1.0)

        # (2) Afinidade com `disciplinas_alvo` e `eixo`
        if disc_norm:
            alvos = [_normalizar_texto(a) for a in (item.get("disciplinas_alvo") or []) if a]
            eixo_norm = _normalizar_texto(str(item.get("eixo") or ""))
            bateu_alvo = any(
                len(a) >= 4 and (a in disc_norm or disc_norm in a)
                for a in alvos
            )
            if bateu_alvo:
                score += 2.6
            elif eixo_norm and len(eixo_norm) >= 4 and (
                eixo_norm in disc_norm or disc_norm in eixo_norm
            ):
                score += 1.6
            else:
                tokens_disc = {t for t in re.findall(r"[a-z]{5,}", disc_norm) if t not in {"engenharia", "civil", "semestre"}}
                tokens_item = set(re.findall(r"[a-z]{5,}", " ".join(alvos) + " " + eixo_norm))
                if tokens_disc and tokens_disc.intersection(tokens_item):
                    score += 1.0

        # (3) Bônus contextual de `periodo_codigo` (sem penalizar base interdisciplinar)
        periodos_item = [str(p).strip().upper() for p in (item.get("periodos") or [])]
        if periodo_up in ORDEM_PERIODOS and periodos_item:
            if periodo_up in periodos_item:
                score += 2.2
            else:
                ord_atual = ORDEM_PERIODOS[periodo_up]
                dist_min = min(
                    (abs(ord_atual - ORDEM_PERIODOS[p]) for p in periodos_item if p in ORDEM_PERIODOS),
                    default=99,
                )
                if dist_min == 1:
                    score += 0.8

        # (4) Presença de `unidades_chave` e normas técnicas no texto
        bonus_unidades = 0.0
        for unid in item.get("unidades_chave") or []:
            achou, eh_nbr = _contem_unidade_ou_norma(texto_str, texto_only_norm, str(unid))
            if achou:
                bonus_unidades += 1.4 if eh_nbr else 0.55
        score += min(bonus_unidades, 2.8)

        # Ordenação determinística: maior score, mais gatilhos, menor índice original
        candidatos.append((round(score, 6), hits_combinado, -idx, item))

    candidatos.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    return [item for _, _, _, item in candidatos[:limite]]
