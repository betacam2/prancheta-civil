"""
SUB-ROTINA DE SAÍDA & EXPORTAÇÃO: `exportador_pdf.py`
=====================================================
Gera documentos `.pdf` multipágina nativos (padrão PDF 1.4 com `WinAnsiEncoding`,
preservando 100% da acentuação em português e ², ³) sem exigir bibliotecas pesadas
de renderização externa — 100% compatível com Windows 10 / 11, Linux, macOS, Android e iOS.
Inclui exportação de estudos PRISMA e geração do `MANUAL_INSTALACAO.pdf` oficial (2 páginas A4).
"""

import argparse
from pathlib import Path
import re
import textwrap
import unicodedata
from typing import Any, Dict, List, Optional, Tuple, Union

MAPA_SIMBOLOS_ENGENHARIA = {
    "δ": "delta",
    "Δ": "Delta",
    "τ": "tau",
    "φ": "phi",
    "γ": "gamma",
    "ρ": "rho",
    "θ": "theta",
    "ε": "epsilon",
    "λ": "lambda",
    "π": "pi",
    "μ": "mu",
    "σ": "sigma",
    "ω": "omega",
    "Ω": "Ohm",
    "α": "alpha",
    "β": "beta",
    "ν": "nu",
    "η": "eta",
    "χ": "chi",
    "∑": "Soma",
    "Σ": "Soma",
    "∫": "Integral",
    "√": "sqrt",
    "≈": "~=",
    "≠": "!=",
    "≤": "<=",
    "≥": ">=",
    "±": "+/-",
    "×": "x",
    "·": ".",
    "‰": " por mil",
    "∞": "inf",
    "∝": "prop.",
    "•": "-",
    "—": "-",
    "–": "-",
    "“": '"',
    "”": '"',
    "‘": "'",
    "’": "'",
    "…": "...",
    "₀": "0",
    "₁": "1",
    "₂": "2",
    "₃": "3",
    "₄": "4",
    "₅": "5",
    "₆": "6",
    "₇": "7",
    "₈": "8",
    "₉": "9",
    "⁰": "^0",
    "¹": "^1",
    "⁴": "^4",
    "⁵": "^5",
    "⁶": "^6",
    "⁷": "^7",
    "⁸": "^8",
    "⁹": "^9",
    "→": "->",
    "←": "<-",
    "⇒": "=>",
    "↔": "<->",
    "↑": "^",
    "↓": "v",
    "✓": "[OK]",
    "✗": "[X]",
    "①": "(1)",
    "②": "(2)",
    "③": "(3)",
    "├": "+",
    "└": "\\",
    "─": "-",
    "│": "|",
    "►": ">",
}


def _sanitizar_winansi(texto: str) -> str:
    """Converte símbolos matemáticos/gregas para texto compatível com PDF WinAnsi (CP1252)."""
    s = str(texto or "")
    for orig, dest in MAPA_SIMBOLOS_ENGENHARIA.items():
        s = s.replace(orig, dest)
    # Remove caracteres fora do intervalo CP1252 preservando acentos do português (á, ã, ç, º, ², ³)
    resultado = []
    for ch in s:
        try:
            ch.encode("cp1252")
            resultado.append(ch)
        except UnicodeEncodeError:
            continue
    return "".join(resultado)


def _escapar_operador_pdf(texto: str) -> str:
    limpo = _sanitizar_winansi(texto)
    return limpo.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def gerar_nome_arquivo_pdf(titulo: str) -> str:
    """Gera nome ASCII seguro via NFKD sem truncar nem quebrar letras acentuadas (ex.: Flexão -> Flexao)."""
    texto_simbolos = _sanitizar_winansi(str(titulo or "")).strip()
    decomposicao = unicodedata.normalize("NFKD", texto_simbolos)
    sem_acentos = "".join(ch for ch in decomposicao if not unicodedata.combining(ch))
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos).strip("_")[:48] or "Estudo"
    return f"Prancheta_Civil_{slug}.pdf"


def _resolver_rotulo_etapa_pdf(resumo: Dict[str, Any]) -> str:
    cod = str(
        resumo.get("disciplina_periodo_codigo")
        or resumo.get("periodo_codigo")
        or ""
    ).strip().upper()
    sem = str(resumo.get("disciplina_semestre") or "").strip()
    if cod and sem:
        return sem if cod in sem.upper() else f"{sem} ({cod})"
    if cod:
        return "Vestibular (P0)" if cod == "P0" else f"Etapa {cod}"
    if sem:
        return sem
    return "Jornada Engenharia Civil"


def exportar_estudo_para_pdf(resumo: Dict[str, Any]) -> bytes:
    """
    Recebe um dicionário de estudo salvo (`obter_resumo_por_id`) e gera os bytes
    completos de um arquivo `.pdf` multipágina formatado, sem gabarito prematuro (`BUG-09`).
    """
    # Cada item da fila é uma tupla: (fonte_id, tamanho_pt, espaco_extra_antes, texto)
    # Fontes: F1 = Helvetica (normal), F2 = Helvetica-Bold, F3 = Courier (fórmulas/mapa)
    linhas_layout: List[Tuple[str, int, int, str]] = []

    titulo = str(resumo.get("titulo") or "Estudo de Engenharia Civil").strip() or "Estudo de Engenharia Civil"
    disciplina = str(resumo.get("disciplina_nome") or "Engenharia Civil").strip() or "Engenharia Civil"
    etapa_rotulo = _resolver_rotulo_etapa_pdf(resumo)
    criado_em = str(resumo.get("criado_em") or "")
    dominio = int(resumo.get("dominio_pct") or 0)
    flag_prova = bool(resumo.get("flag_prova"))

    # Cabeçalho do documento com o período real da disciplina/etapa (BUG-10)
    linhas_layout.append(
        ("F2", 10, 0, f"PRANCHETA CIVIL  |  CADERNO DE ESTUDO ATIVO  |  {etapa_rotulo.upper()}")
    )
    for l_tit in textwrap.wrap(_sanitizar_winansi(titulo), width=62) or [titulo]:
        linhas_layout.append(("F2", 16, 6, l_tit))

    meta_str = f"Disciplina: {disciplina}   |   Etapa: {etapa_rotulo}   |   Data: {criado_em}   |   Dominio: {dominio}%"
    if flag_prova:
        meta_str += "   |   [MARCADO PARA PROVA]"
    linhas_layout.append(("F1", 9, 4, meta_str))
    linhas_layout.append(("F1", 9, 4, "_" * 88))

    # 1. Síntese Direta ao Ponto
    linhas_layout.append(("F2", 12, 12, "1. SINTESE DIRETA AO PONTO"))
    for item in resumo.get("resumo_direto") or []:
        envoltos = textwrap.wrap(_sanitizar_winansi(item), width=84)
        for idx, sub in enumerate(envoltos):
            pref = "- " if idx == 0 else "  "
            linhas_layout.append(("F1", 10, 3 if idx == 0 else 1, pref + sub))

    # 2. Mapa Estrutural
    mapa = str(resumo.get("mapa_mental") or "").strip()
    if mapa:
        linhas_layout.append(("F2", 12, 14, "2. MAPA ESTRUTURAL"))
        for linha_m in mapa.split("\n"):
            for sub in textwrap.wrap(_sanitizar_winansi(linha_m), width=88, drop_whitespace=False) or [""]:
                linhas_layout.append(("F3", 8, 1, sub))

    # 3. Fórmulas, Prática de Obra e Onde Vira Obra
    formulas = resumo.get("formulas_obra") or []
    if formulas:
        linhas_layout.append(("F2", 12, 14, "3. FORMULAS & APLICACAO NA PRATICA DE OBRA"))
        for f in formulas:
            linhas_layout.append(("F2", 10, 7, f"* {f.get('conceito', '')}"))
            for sub_eq in textwrap.wrap(_sanitizar_winansi(f"Equacao: {f.get('formula', '')}"), width=82):
                linhas_layout.append(("F3", 9, 2, "  " + sub_eq))
            for sub_ob in textwrap.wrap(_sanitizar_winansi(f"Na obra: {f.get('pratica_obra', '')}"), width=84):
                linhas_layout.append(("F1", 10, 2, "  " + sub_ob))
            onde_obra = str(f.get("onde_vira_obra") or "").strip()
            if onde_obra:
                for sub_ov in textwrap.wrap(_sanitizar_winansi(f"Onde vira obra: {onde_obra}"), width=84):
                    linhas_layout.append(("F1", 10, 2, "  " + sub_ov))

    # Memorial Socrático do Estudante (Etapas L/M/V + Vetor FET + Auditoria A1 + Ponte com o Professor — BUG-09)
    from .motor_prisma import gerar_comando_socratico_ia, gerar_ponte_professor

    orient = resumo.get("orientacao_prisma") or {}
    fet_scores = resumo.get("fet_scores") or resumo.get("fet_scores_json") or {}
    if isinstance(fet_scores, str):
        try:
            fet_scores = json.loads(fet_scores)
        except Exception:
            fet_scores = {}
    conexao_inter = str(orient.get("conexao_interdisciplinar") or "").strip()
    resp_input = str(resumo.get("resposta_input_aluno") or resumo.get("hipotese_inicial") or "").strip()
    resp_elab = str(resumo.get("resposta_elaboracao_aluno") or "").strip()
    ponte_aluno = str(resumo.get("ponte_aluno") or "").strip()
    resp_agentica = str(fet_scores.get("comando_agentico_aluno") or fet_scores.get("auditoria_agentica") or "").strip()
    estacoes_persistidas = resumo.get("estacoes_prisma") or []
    mapa_est_persistidas = {
        int(e.get("estacao_idx", idx)): e
        for idx, e in enumerate(estacoes_persistidas)
        if isinstance(e, dict)
    }

    linhas_layout.append(("F2", 12, 14, "MEMORIAL SOCRATICO DO ESTUDANTE (PRISMA)"))
    tem_registro_autoral = bool(
        resp_input
        or resp_elab
        or ponte_aluno
        or resp_agentica
        or fet_scores.get("agencia")
        or any(str(e.get("rascunho_aluno") or "").strip() for e in estacoes_persistidas if isinstance(e, dict))
    )
    if not tem_registro_autoral:
        linhas_layout.append(
            (
                "F1",
                9,
                3,
                "Nenhum registro autoral concluido ainda neste estudo (Dominio atual: "
                f"{dominio}%). Conclua as etapas no Estudio para popular seu memorial.",
            )
        )
    else:
        if resp_input:
            linhas_layout.append(("F2", 10, 6, "Etapa 1 - Hipotese / Leitura & Dados:"))
            for sub in textwrap.wrap(_sanitizar_winansi(resp_input), width=84):
                linhas_layout.append(("F1", 10, 2, "  " + sub))
        if resp_elab:
            linhas_layout.append(("F2", 10, 6, "Etapa 2 - Modelagem Fisica & Causalidade:"))
            for sub in textwrap.wrap(_sanitizar_winansi(resp_elab), width=84):
                linhas_layout.append(("F1", 10, 2, "  " + sub))
        if ponte_aluno:
            linhas_layout.append(("F2", 10, 6, "Vetor FET - Transferencia de Invariantes:"))
            for sub in textwrap.wrap(_sanitizar_winansi(ponte_aluno), width=84):
                linhas_layout.append(("F1", 10, 2, "  " + sub))
        if resp_agentica or fet_scores.get("soberania_agentica"):
            txt_a1 = resp_agentica or "Auditoria Socratica de IA (Operacao 13 - A1) validada pelo estudante."
            linhas_layout.append(("F2", 10, 6, "Operacao 13 (A1) - Auditoria & Regencia Agentica:"))
            for sub in textwrap.wrap(_sanitizar_winansi(txt_a1), width=84):
                linhas_layout.append(("F1", 10, 2, "  " + sub))

    if conexao_inter:
        linhas_layout.append(("F2", 11, 10, "PRISMA - CONEXAO INTERDISCIPLINAR"))
        for sub in textwrap.wrap(_sanitizar_winansi(conexao_inter), width=86):
            linhas_layout.append(("F1", 10, 2, sub))

    # Protocolo de Ponte com o Professor (Pergunta calibrada para Professor / Monitor)
    ponte_prof = gerar_ponte_professor(resumo, estacoes_persistidas)
    if ponte_prof.get("pergunta_calibrada"):
        linhas_layout.append(("F2", 11, 12, "PONTE COM O PROFESSOR - PERGUNTA SOCRATICA CALIBRADA"))
        for sub in textwrap.wrap(_sanitizar_winansi(ponte_prof["pergunta_calibrada"]), width=86):
            linhas_layout.append(("F1", 10, 2, sub))

    # Regência Agêntica (Operação 13 · A1 — Comando Socrático p/ IA Externa)
    cmd_ia = gerar_comando_socratico_ia(resumo, estacoes_persistidas)
    if cmd_ia.get("texto_comando"):
        linhas_layout.append(("F2", 11, 12, "REGENCIA AGENTICA - COMANDO SOCRATICO P/ IA"))
        for parag_ia in cmd_ia["texto_comando"].split("\n"):
            if not parag_ia.strip():
                continue
            for sub_ia in textwrap.wrap(_sanitizar_winansi(parag_ia), width=86):
                linhas_layout.append(("F1", 9, 2, sub_ia))

    # 4. Estações de Prática (Anti-Gabarito Prematuro — BUG-09)
    trilha = resumo.get("trilha_prisma") or resumo.get("trilha_prisma_json") or {}
    if isinstance(trilha, str):
        try:
            trilha = json.loads(trilha)
        except Exception:
            trilha = {}
    estacoes_trilha = trilha.get("estacoes_output") or []
    perguntas = resumo.get("perguntas_fixacao") or []
    total_estacoes = max(len(estacoes_trilha), len(perguntas))
    if total_estacoes > 0:
        linhas_layout.append(("F2", 12, 14, "4. ESTACOES DE PRATICA & VERIFICACAO PRISMA"))
        for idx_zero in range(total_estacoes):
            i = idx_zero + 1
            meta_est = estacoes_trilha[idx_zero] if idx_zero < len(estacoes_trilha) else {}
            q_leg = perguntas[idx_zero] if idx_zero < len(perguntas) else {}
            foco = meta_est.get("rotulo") or q_leg.get("foco") or f"Estacao {i}"
            enunciado = meta_est.get("pergunta") or q_leg.get("pergunta") or ""
            gabarito = meta_est.get("referencia_comentada") or q_leg.get("gabarito") or ""

            est_p = mapa_est_persistidas.get(idx_zero) or {}
            avaliacao_est = int(est_p.get("avaliacao_aluno") or 0)
            rascunho_est = str(est_p.get("rascunho_aluno") or "").strip()
            checks_est = est_p.get("checks_pre_saida") or []
            concluida_est = avaliacao_est > 0 or (
                dominio >= 95 and bool(rascunho_est) and len(checks_est) >= 3 and all(checks_est[:3])
            )

            linhas_layout.append(("F2", 10, 8, f"Q{i} ({foco})"))
            for linha_enun in str(enunciado).split("\n"):
                if not linha_enun.strip():
                    continue
                for sub_p in textwrap.wrap(_sanitizar_winansi(linha_enun), width=84):
                    linhas_layout.append(("F1", 10, 2, "  " + sub_p))

            if rascunho_est:
                for sub_r in textwrap.wrap(_sanitizar_winansi(f"Seu rascunho: {rascunho_est}"), width=84):
                    linhas_layout.append(("F1", 9, 2, "  " + sub_r))

            if concluida_est and gabarito:
                for sub_g in textwrap.wrap(_sanitizar_winansi(f"Gabarito Comentado: {gabarito}"), width=84):
                    linhas_layout.append(("F1", 9, 2, "  " + sub_g))
            else:
                aviso_trava = (
                    "[TRAVA PRE-CALCULO PRISMA: Gabarito oculto na impressao ate a conclusao desta estacao "
                    "(rascunho autoral + 3 gates no Estudio).]"
                )
                for sub_t in textwrap.wrap(aviso_trava, width=84):
                    linhas_layout.append(("F3", 8, 2, "  " + sub_t))

    # 5. Anotações Pessoais da Aula (se houver)
    anotacoes = str(resumo.get("anotacoes_aluno") or "").strip()
    if anotacoes:
        linhas_layout.append(("F2", 12, 14, "5. MINHAS ANOTACOES DA AULA"))
        for parag in anotacoes.split("\n"):
            for sub_a in textwrap.wrap(_sanitizar_winansi(parag), width=84) or [""]:
                linhas_layout.append(("F1", 10, 2, sub_a))

    # Disclaimer Acadêmico CONFEA/CREA (Lei nº 5.194/1966) & Normas ABNT NBR + Modelo B
    linhas_layout.append(("F1", 8, 10, "_" * 92))
    aviso_legal_estudo = (
        "AVISO ACADEMICO (LEI N. 5.194/1966 - CONFEA/CREA & ABNT NBR): Material estritamente educacional "
        "(Modelo B Nao-Comercial). Nao substitui as normas vigentes da ABNT nem calculo, revisao ou ART "
        "de profissional legalmente habilitado no Sistema CONFEA/CREA."
    )
    for sub_leg in textwrap.wrap(_sanitizar_winansi(aviso_legal_estudo), width=94):
        linhas_layout.append(("F1", 8, 2, sub_leg))

    return _montar_pdf_a4_winansi(
        linhas_layout,
        rodape_prefixo=f"Prancheta Civil - {etapa_rotulo} | Uso Educacional (Nao substitui ART/CREA Lei 5.194/66 nem ABNT)",
    )


def _montar_pdf_a4_winansi(
    linhas_layout: List[Tuple[str, int, int, str]],
    rodape_prefixo: str,
) -> bytes:
    """Renderiza fila `(fonte, tam_pt, espaco_antes, texto)` em bytes PDF 1.4 A4 (`WinAnsiEncoding`)."""
    paginas_streams: List[bytes] = []
    y_atual = 792
    comandos_pag: List[str] = []

    def fechar_pagina(num_pag: int) -> None:
        rodape = _escapar_operador_pdf(f"{rodape_prefixo} - Pagina {num_pag}")
        comandos_pag.append(f"BT /F1 7.5 Tf 48 32 Td ({rodape}) Tj ET")
        paginas_streams.append("\n".join(comandos_pag).encode("cp1252", errors="replace"))

    for fonte, tam, extra_y, txt in linhas_layout:
        if fonte == "__PAGE_BREAK__":
            if comandos_pag:
                fechar_pagina(len(paginas_streams) + 1)
                comandos_pag = []
                y_atual = 792
            continue
        altura_linha = tam + 4 + extra_y
        if y_atual - altura_linha < 54 and comandos_pag:
            fechar_pagina(len(paginas_streams) + 1)
            comandos_pag = []
            y_atual = 792

        y_atual -= (tam + 3 + extra_y)
        esc = _escapar_operador_pdf(txt)
        comandos_pag.append(f"BT /{fonte} {tam} Tf 48 {y_atual} Td ({esc}) Tj ET")

    if comandos_pag or not paginas_streams:
        fechar_pagina(len(paginas_streams) + 1)

    objetos: List[bytes] = []
    qtd_pags = len(paginas_streams)
    primeiro_id_pag = 6
    kids_refs = " ".join(f"{primeiro_id_pag + i * 2} 0 R" for i in range(qtd_pags))

    objetos.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objetos.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids_refs}] /Count {qtd_pags} >>\nendobj\n".encode("ascii")
    )
    objetos.append(
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n"
    )
    objetos.append(
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n"
    )
    objetos.append(
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>\nendobj\n"
    )

    for i, stream_bytes in enumerate(paginas_streams):
        id_pag = primeiro_id_pag + i * 2
        id_conteudo = id_pag + 1
        obj_pag = (
            f"{id_pag} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            f"/Contents {id_conteudo} 0 R >>\nendobj\n"
        ).encode("ascii")
        obj_cont = (
            f"{id_conteudo} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objetos.append(obj_pag)
        objetos.append(obj_cont)

    buffer = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objetos:
        offsets.append(len(buffer))
        buffer.extend(obj)

    xref_pos = len(buffer)
    buffer.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buffer.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buffer.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buffer.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buffer)


def gerar_manual_instalacao_pdf(destino_path: Optional[Union[str, Path]] = None) -> bytes:
    """
    Gera o `MANUAL_INSTALACAO.pdf` oficial (2 páginas A4 legíveis no WhatsApp e desktop),
    cobrindo Windows 10/11 (SmartScreen), macOS (Gatekeeper), Linux, Celular PWA (`IndexedDB`),
    Sync Zero-Cloud (`.prancheta-sync.json` v3.1), Permissões Locais, Modelo B e CONFEA/CREA/ABNT.
    """
    linhas: List[Tuple[str, int, int, str]] = []

    def add_paragrafo(texto: str, fonte: str = "F1", tam: int = 10, espaco: int = 3, largura: int = 86) -> None:
        partes = textwrap.wrap(_sanitizar_winansi(texto), width=largura) or [""]
        for idx, sub in enumerate(partes):
            linhas.append((fonte, tam, espaco if idx == 0 else 1, sub))

    # ================= PÁGINA 1: INSTALAÇÃO DESKTOP (WINDOWS, MACOS E LINUX) =================
    linhas.append(("F2", 10, 0, "PRANCHETA CIVIL 3.0  |  METODOLOGIA PRISMA  |  GUIA RAPIDO MULTIPLATAFORMA"))
    linhas.append(("F2", 16, 6, "Manual de Instalacao Local, Celular PWA e Autonomia Zero-Cloud"))
    add_paragrafo(
        "Required Notice: Copyright (c) 2026 Guy Leite Junior - Prancheta Civil 3.0 (Metodologia PRISMA). "
        "Uso estritamente nao-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).",
        fonte="F3",
        tam=8,
        espaco=4,
        largura=92,
    )
    linhas.append(("F1", 9, 3, "_" * 88))

    linhas.append(("F2", 12, 10, "1. WINDOWS 10 / 11 (ESTACAO COMPLETA COM RAPIDOCR OFFLINE)"))
    add_paragrafo(
        "- Passo 1 (Python 3.10 a 3.12): instale Python 3.12 em python.org e marque a opcao 'Add Python to PATH' "
        "(Python 3.13+ ainda nao e suportado pelo motor offline rapidocr-onnxruntime==1.4.4)."
    )
    add_paragrafo(
        "- Passo 2 (Extrair pacote): extraia o arquivo .zip em uma pasta local do seu computador "
        "(ex.: Documentos\\prancheta-civil). Evite executar de dentro do .zip sem descompactar."
    )
    add_paragrafo(
        "- Passo 3 (Iniciar em 1 clique): de duplo clique em iniciar_windows.bat (ou execute iniciar_windows.ps1). "
        "Na primeira abertura, o script cria .venv, instala os pacotes verificados, grava .venv\\.instalado_ok e abre "
        "http://127.0.0.1:8765 no navegador padrao."
    )
    add_paragrafo(
        "- Aviso Windows Defender SmartScreen: como o projeto e Codigo Publico Gratuito sob Licenca Educacional "
        "Nao-Comercial (sem certificado corporativo pago), o Windows pode exibir alerta de editor desconhecido. "
        "Clique em 'Mais informacoes' -> 'Executar assim mesmo'."
    )

    linhas.append(("F2", 12, 10, "2. MACOS (APPLE SILICON M1-M4 E INTEL)"))
    add_paragrafo(
        "- Passo 1: tenha Python 3.10, 3.11 ou 3.12 instalado (python.org ou 'brew install python@3.12')."
    )
    add_paragrafo(
        "- Passo 2 (Aviso Apple Gatekeeper): na primeira execucao, clique com o botao direito (Control + Clique) "
        "sobre iniciar_mac.command e escolha 'Abrir' -> 'Abrir'. Pelo Terminal: chmod +x iniciar_mac.command && ./iniciar_mac.command."
    )
    add_paragrafo(
        "- Passo 3: aguarde a preparacao automatica da .venv local; o navegador abrira em http://127.0.0.1:8765."
    )

    linhas.append(("F2", 12, 10, "3. LINUX (UBUNTU, DEBIAN, FEDORA E DERIVADOS)"))
    add_paragrafo(
        "- Passo 1: instale Python 3.10-3.12 com suporte a venv (ex.: sudo apt install python3.12 python3.12-venv)."
    )
    add_paragrafo(
        "- Passo 2: no terminal da pasta extraida, rode: chmod +x iniciar_linux.sh && ./iniciar_linux.sh."
    )
    add_paragrafo(
        "- Passo 3: o servidor sobe estritamente em loopback local (http://127.0.0.1:8765), sem expor portas na rede Wi-Fi."
    )

    # Quebra determinística para Página 2 (leitura confortável em tela de celular / WhatsApp)
    linhas.append(("__PAGE_BREAK__", 0, 0, ""))

    # ================= PÁGINA 2: CELULAR PWA, SYNC v3.1, PERMISSÕES E CREA/ABNT =================
    linhas.append(("F2", 10, 0, "PRANCHETA CIVIL 3.0  |  CADERNO MOVEL PWA, SYNC ZERO-CLOUD & TERMOS LEGAIS"))
    linhas.append(("F1", 9, 3, "_" * 88))

    linhas.append(("F2", 12, 10, "4. ANDROID E IPHONE (CADERNO MOVEL OFFLINE PWA - SEM SERVIDOR NA REDE)"))
    add_paragrafo(
        "- Acesse a pagina estatica portal/mobile/ pelo Chrome (Android) ou Safari (iPhone) e toque em "
        "'Adicionar a Tela de Inicio' para instalar o aplicativo offline no celular."
    )
    add_paragrafo(
        "- Todo o caderno movel roda com Service Worker e banco local IndexedDB (prancheta_local_v31), funcionando "
        "100% sem sinal de internet na sala de aula, no onibus ou no canteiro de obras."
    )
    add_paragrafo(
        "- Fotografe quadros de aula com o botao de camera: as imagens ficam na fila local outbox_lousas ate a sincronizacao."
    )

    linhas.append(("F2", 12, 10, "5. SINCRONIZACAO DELTA-MERGE ZERO-CLOUD (.prancheta-sync.json v3.1)"))
    add_paragrafo(
        "- Para levar dados entre Computador e Celular (ou entre dois PCs) sem nuvem de terceiros e sem abrir porta 0.0.0.0:"
    )
    add_paragrafo(
        "  1) No PC (http://127.0.0.1:8765), abra 'Sistema -> Backup & Conta -> Sync Celular / Outro PC' e exporte o arquivo .prancheta-sync.json."
    )
    add_paragrafo(
        "  2) Envie o arquivo para voce mesmo (cabo USB, AirDrop, pasta local ou mensagem pessoal) e importe no Caderno Movel."
    )
    add_paragrafo(
        "  3) Na volta ao PC, exporte o pacote do celular e clique em 'Mesclar no SQLite + Processar Fotos (RapidOCR)': "
        "o Delta-Merge preserva seu maior dominio cognitivo, respeita exclusoes (tombstones) e transcreve as lousas."
    )

    linhas.append(("F2", 12, 10, "6. TERMO DE AUTONOMIA LOCAL, PERMISSOES DO DISPOSITIVO E LGPD"))
    add_paragrafo(
        "- Zero-Cloud & LGPD (Lei n. 13.709/2018): banco SQLite (dados/estudos_civil.db), fotos de lousa e IndexedDB "
        "permanecem exclusivamente nos seus aparelhos. Nao ha coleta oculta, cookies de rastreio nem telemetria."
    )
    add_paragrafo(
        "- Permissoes sob comando humano: Camera e Seletor de Arquivos (.pdf, .png, .jpg, .prancheta-sync.json) so sao "
        "acionados quando voce clica nos botoes correspondentes. A verificacao de nova versao HTTPS e 100% opt-in."
    )

    linhas.append(("F2", 12, 10, "7. DISCLAIMER CONFEA/CREA (LEI N. 5.194/1966), NORMAS ABNT E MODELO B"))
    add_paragrafo(
        "- Finalidade Estritamente Educacional: o Prancheta Civil apoia o estudo universitario da jornada de Engenharia "
        "Civil (Vestibular P0 ao 10o Semestre). NAO constitui software comercial de dimensionamento estrutural, geotecnico "
        "ou hidraulico certificado para projetos executivos."
    )
    add_paragrafo(
        "- Responsabilidade Tecnica e ABNT: exemplos e expressoes sao didaticos e NAO substituem a leitura integral das "
        "normas vigentes da ABNT (NBR 6118, NBR 6122, NBR 8800, NBR 6123 e demais) nem calculo, conferencia e emissao de "
        "ART por profissional legalmente habilitado no Sistema CONFEA/CREA (Lei Federal n. 5.194/1966)."
    )
    add_paragrafo(
        "- Licenca Modelo B Anti-EdTech: gratuito para estudantes, docentes e pesquisa sem fins lucrativos; vedado uso "
        "comercial, SaaS ou exploracao corporativa por EdTechs sem licenca comercial escrita do autor."
    )

    pdf_bytes = _montar_pdf_a4_winansi(
        linhas,
        rodape_prefixo="Prancheta Civil 3.0 - Manual Oficial | Uso Educacional (Nao substitui ART/CREA Lei 5.194/66 nem ABNT)",
    )
    if destino_path is not None:
        alvo = Path(destino_path)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(pdf_bytes)
    return pdf_bytes


def _main_cli(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Utilitario PDF nativo do Prancheta Civil 3.0.")
    parser.add_argument(
        "--manual",
        action="store_true",
        help="Gera MANUAL_INSTALACAO.pdf na raiz e copia identica em portal/MANUAL_INSTALACAO.pdf.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Caminho opcional de saida para --manual.",
    )
    args = parser.parse_args(argv)
    if not args.manual:
        parser.print_help()
        return 0

    raiz = Path(__file__).resolve().parent.parent
    if args.output is not None:
        gerar_manual_instalacao_pdf(args.output)
        print(f"[OK] Manual PDF gerado em: {args.output}")
        return 0

    destino_raiz = raiz / "MANUAL_INSTALACAO.pdf"
    destino_portal = raiz / "portal" / "MANUAL_INSTALACAO.pdf"
    dados_pdf = gerar_manual_instalacao_pdf(destino_raiz)
    destino_portal.parent.mkdir(parents=True, exist_ok=True)
    destino_portal.write_bytes(dados_pdf)
    print(f"[OK] MANUAL_INSTALACAO.pdf gerado ({len(dados_pdf)} bytes) e espelhado em portal/MANUAL_INSTALACAO.pdf")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main_cli())
