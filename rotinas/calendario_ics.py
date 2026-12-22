"""
SUB-ROTINA DE CALENDÁRIO & FERIADOS NACIONAIS (RFC 5545 `.ics`): `calendario_ics.py`
====================================================================================
Gera arquivos `.ics` estritamente compatíveis com RFC 5545 (Google Agenda / Gmail,
Apple Calendar e Outlook) sem nenhuma dependência externa (apenas biblioteca padrão):
- Calcula automaticamente feriados nacionais brasileiros e pontos facultativos oficiais
  (fixos e móveis via algoritmo de Páscoa Meeus/Jones/Butcher, incluindo Consciência Negra).
- Sanitiza todas as quebras de linha Unicode (`\r`, `\n`, `U+2028`, `U+2029`, `U+0085`)
  e caracteres de controle, e dobra linhas longas em 75 octetos UTF-8 (RFC 5545 §3.1).
"""

import re
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List

_REGEX_CTRL_ICS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def calcular_pascoa(ano: int) -> date:
    """Calcula a data da Páscoa gregoriana pelo algoritmo de Meeus/Jones/Butcher."""
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    mes = (h + el - 7 * m + 114) // 31
    dia = ((h + el - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


def listar_feriados_nacionais_br(ano: int) -> List[Dict[str, str]]:
    """
    Retorna os feriados nacionais oficiais e pontos facultativos do Brasil (ISO YYYY-MM-DD).
    Carnaval e Corpus Christi são rotulados explicitamente como Ponto Facultativo (P2-3).
    """
    pascoa = calcular_pascoa(ano)
    carnaval_seg = pascoa - timedelta(days=48)
    carnaval_ter = pascoa - timedelta(days=47)
    sexta_santa = pascoa - timedelta(days=2)
    corpus_christi = pascoa + timedelta(days=60)

    itens = [
        (date(ano, 1, 1), "Confraternização Universal", "feriado"),
        (carnaval_seg, "Carnaval (Ponto Facultativo)", "facultativo"),
        (carnaval_ter, "Carnaval (Ponto Facultativo)", "facultativo"),
        (sexta_santa, "Sexta-Feira Santa", "feriado"),
        (pascoa, "Páscoa", "feriado"),
        (date(ano, 4, 21), "Tiradentes", "feriado"),
        (date(ano, 5, 1), "Dia do Trabalho", "feriado"),
        (corpus_christi, "Corpus Christi (Ponto Facultativo)", "facultativo"),
        (date(ano, 9, 7), "Independência do Brasil", "feriado"),
        (date(ano, 10, 12), "Nossa Senhora Aparecida", "feriado"),
        (date(ano, 11, 2), "Finados", "feriado"),
        (date(ano, 11, 15), "Proclamação da República", "feriado"),
        (date(ano, 11, 20), "Dia da Consciência Negra", "feriado"),
        (date(ano, 12, 25), "Natal", "feriado"),
    ]
    itens.sort(key=lambda t: t[0])
    return [{"data": dt.isoformat(), "nome": nome, "tipo": tipo} for dt, nome, tipo in itens]


def _escapar_ics(texto: str) -> str:
    """Escapa caracteres especiais e todas as quebras de linha Unicode/controle (P2-2)."""
    s = str(texto or "")
    s = (
        s.replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\u2028", "\n")
        .replace("\u2029", "\n")
        .replace("\u0085", "\n")
    )
    s = _REGEX_CTRL_ICS.sub(" ", s)
    return (
        s.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _dobrar_linha_ics(linha: str, max_octetos: int = 75) -> str:
    """Dobra linhas longas em no máximo 75 octetos UTF-8 com CRLF + espaço (RFC 5545 §3.1)."""
    if len(linha.encode("utf-8")) <= max_octetos:
        return linha
    partes: List[str] = []
    atual: List[str] = []
    bytes_atual = 0
    limite = max_octetos
    for ch in linha:
        ch_bytes = len(ch.encode("utf-8"))
        if bytes_atual + ch_bytes > limite and atual:
            partes.append("".join(atual))
            atual = [ch]
            bytes_atual = ch_bytes
            limite = max_octetos - 1  # linhas dobradas levam 1 espaço inicial (1 octeto)
        else:
            atual.append(ch)
            bytes_atual += ch_bytes
    if atual:
        partes.append("".join(atual))
    return "\r\n ".join(partes)


def gerar_ics_cronograma(tarefas: List[Dict[str, object]], ano_base: int = 0) -> bytes:
    """Monta um arquivo `.ics` (RFC 5545) com todas as tarefas e feriados/pontos facultativos do ano."""
    ano = ano_base or date.today().year
    dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    linhas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Prancheta Civil//Cronograma Jornada Engenharia Civil//PT-BR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Prancheta Civil — Cronograma",
        "X-WR-TIMEZONE:America/Sao_Paulo",
    ]

    # 1. Tarefas, provas e listas do cronograma
    anos_presentes = {ano}
    for t in tarefas:
        prazo_str = str(t.get("prazo") or "").strip()
        if len(prazo_str) < 10:
            continue
        try:
            dt_ini = date.fromisoformat(prazo_str[:10])
        except ValueError:
            continue
        anos_presentes.add(dt_ini.year)
        dt_fim = dt_ini + timedelta(days=1)

        tid = t.get("id", 0)
        titulo = str(t.get("titulo") or "Tarefa de Estudo")
        disc = str(t.get("disciplina_nome") or "Engenharia Civil")
        tipo = str(t.get("tipo") or "Estudo")
        prioridade = str(t.get("prioridade") or "Média")
        tempo = int(t.get("tempo_estimado_min") or 60)
        status_txt = "Concluída" if int(t.get("concluida") or 0) == 1 else "Pendente"

        resumo_ev = f"[{tipo}] {titulo}"
        desc_ev = (
            f"Matéria: {disc}\n"
            f"Prioridade: {prioridade}\n"
            f"Duração estimada: {tempo} min\n"
            f"Status: {status_txt}"
        )

        linhas.extend(
            [
                "BEGIN:VEVENT",
                f"UID:prancheta-tarefa-{tid}@prancheta.local",
                f"DTSTAMP:{dtstamp}",
                f"DTSTART;VALUE=DATE:{dt_ini.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{dt_fim.strftime('%Y%m%d')}",
                f"SUMMARY:{_escapar_ics(resumo_ev)}",
                f"DESCRIPTION:{_escapar_ics(desc_ev)}",
                f"CATEGORIES:{_escapar_ics(disc)}",
                "END:VEVENT",
            ]
        )

    # 2. Feriados nacionais e pontos facultativos brasileiros
    for ano_fer in sorted(anos_presentes):
        for fer in listar_feriados_nacionais_br(ano_fer):
            dt_f = date.fromisoformat(fer["data"])
            dt_f_fim = dt_f + timedelta(days=1)
            eh_fac = fer.get("tipo") == "facultativo"
            prefixo = "Ponto Facultativo: " if eh_fac else "Feriado: "
            categoria = "Ponto Facultativo" if eh_fac else "Feriado Nacional"
            linhas.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:prancheta-feriado-{fer['data']}@prancheta.local",
                    f"DTSTAMP:{dtstamp}",
                    f"DTSTART;VALUE=DATE:{dt_f.strftime('%Y%m%d')}",
                    f"DTEND;VALUE=DATE:{dt_f_fim.strftime('%Y%m%d')}",
                    f"SUMMARY:{_escapar_ics(prefixo + fer['nome'])}",
                    f"CATEGORIES:{categoria}",
                    "TRANSP:TRANSPARENT",
                    "END:VEVENT",
                ]
            )

    linhas.append("END:VCALENDAR")
    linhas_dobradas = [_dobrar_linha_ics(ln) for ln in linhas]
    return ("\r\n".join(linhas_dobradas) + "\r\n").encode("utf-8")
