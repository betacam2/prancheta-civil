"""
SUB-ROTINA DE ENGENHARIA COGNITIVA: `motor_prisma.py`
=====================================================
Implementa a Metodologia PRISMA — Protocolo de Instrumentação Socrática
e Modelagem Autônoma (100% local, offline, determinístico e auditável).

Fundamentos (ciência cognitiva aberta e domínio público):
- Maiêutica Socrática (Sócrates / Paul & Elder) & Heurística de Engenharia (George Pólya).
- Gênese Instrumental (Pierre Rabardel) & Instrumentos Simbólicos (Lev Vygotsky).
- Autorregulação (Zimmerman), ICAP & Autoexplicação (Michelene Chi) e Transferência (Perkins & Salomon).
- Vetor FET (Foco & Objetivo, Engajamento Construtivo, Transferência de Invariantes) verificado.
- 12 Funções Cognitivas de Engenharia Civil (Etapa 1 Leitura I1..I4, Etapa 2 Modelagem E1..E4, Etapa 3 Verificação O1..O4).
- Ponte com o Professor: prepara perguntas calibradas para diálogo com professores e colegas reais.
"""

from __future__ import annotations

import ast
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# 1. TAXONOMIA DAS 12 FUNÇÕES COGNITIVAS PRISMA (INPUT · ELABORAÇÃO · OUTPUT)
# ==============================================================================

NIVEIS_FUNCAO_PRISMA: Dict[int, str] = {
    0: "Latente",
    1: "Despertada",
    2: "Articulada",
    3: "Autônoma",
    4: "Transferível",
}

PROPOSITOS_INTENCAO_VALIDOS: Dict[str, str] = {
    "prova": "Preparação para Prova",
    "lista_calculo": "Resolução de Lista de Cálculo",
    "duvida_aula": "Compreensão de Aula / Lousa",
    "canteiro_obra": "Aplicação em Canteiro / Estágio",
    "aquecimento_ferias": "Aquecimento de Férias",
    "simulado_vestibular": "Simulado / Questão de Vestibular",
    "redacao_enem": "Redação Dissertativo-Argumentativa ENEM",
    "revisao_base_p0": "Revisão de Base Pré-Engenharia P0",
}

METAS_FOCO_VALIDAS: Dict[str, str] = {
    "dominar_unidades_input": "Dominar leitura de dados e unidades SI (Input)",
    "entender_fenomeno_elaboracao": "Entender fenômeno físico e equações (Elaboração)",
    "treinar_execucao_output": "Treinar freio metacognitivo e memorial (Output)",
    "": "Ciclo integral PRISMA (Input -> Elaboração -> Output)",
}

TAXONOMIA_FUNCOES_PRISMA: Dict[str, Dict[str, str]] = {
    "I1": {
        "codigo": "I1",
        "fase": "input",
        "nome": "Exploração Sistemática de Dados e Contorno",
        "alvo_correcao": "Percepção borrada ou apressada do enunciado",
        "operacao_engenharia": "Levantar todas as grandezas fornecidas, geometria, apoios e restrições normativas antes de escolher equação.",
        "pergunta_tipo": "Antes de pensar em fórmulas: quais grandezas o material entrega explicitamente e qual condição de apoio, drenagem ou contorno limita este sistema?",
    },
    "I2": {
        "codigo": "I2",
        "fase": "input",
        "nome": "Precisão Simbólica e Lexical",
        "alvo_correcao": "Confusão entre conceitos ou símbolos vizinhos",
        "operacao_engenharia": "Diferenciar tensão total de efetiva, força (kN) de carga distribuída (kN/m) ou tensão (MPa), índice de vazios e porosidade.",
        "pergunta_tipo": "Olhe os símbolos deste trecho/quadro: qual é a diferença física exata entre as grandezas principais e o que mudaria se você trocasse uma pela outra?",
    },
    "I3": {
        "codigo": "I3",
        "fase": "input",
        "nome": "Homogeneidade Dimensional e Referencial Espacial (SI)",
        "alvo_correcao": "Cegueira de unidades e convenção de sinais",
        "operacao_engenharia": "Converter entradas para base coerente (kN, m, s, kPa, MPa) e fixar eixo/cota de referência antes de calcular.",
        "pergunta_tipo": "Quais unidades precisam ser convertidas agora para não misturar MPa com kN ou cm com m, e onde está a origem do seu referencial?",
    },
    "I4": {
        "codigo": "I4",
        "fase": "input",
        "nome": "Coordenação de Múltiplas Fontes",
        "alvo_correcao": "Leitura unilateral (só texto ou só desenho)",
        "operacao_engenharia": "Cruzar simultaneamente esquema/lousa (Pins), texto teórico e exigência normativa ABNT NBR.",
        "pergunta_tipo": "Compare o esquema/lousa com a condição descrita no texto: qual dado aparece em uma fonte e complementa ou restringe a outra?",
    },
    "E1": {
        "codigo": "E1",
        "fase": "elaboracao",
        "nome": "Definição do Fenômeno Governante",
        "alvo_correcao": "Caça-fórmulas aleatória sem modelo físico",
        "operacao_engenharia": "Identificar qual lei de conservação, equilíbrio ou ruptura governa o problema antes de manipular números.",
        "pergunta_tipo": "Qual fenômeno físico está tentando levar este sistema à falha (solicitação) e qual mecanismo interno está resistindo a ele?",
    },
    "E2": {
        "codigo": "E2",
        "fase": "elaboracao",
        "nome": "Filtragem de Relevância",
        "alvo_correcao": "Sobrecarga ou omissão de parâmetros críticos",
        "operacao_engenharia": "Distinguir variáveis estruturalmente determinantes de informações descritivas acessórias.",
        "pergunta_tipo": "Dentre os dados levantados no Input, qual variável governa diretamente o estado-limite crítico aqui e qual dado é apenas contextual?",
    },
    "E3": {
        "codigo": "E3",
        "fase": "elaboracao",
        "nome": "Pensamento Hipotético-Inferencial e Sensibilidade Não-Linear",
        "alvo_correcao": "Substituição numérica cega na calculadora",
        "operacao_engenharia": "Analisar expoentes (h³, Le², L⁴, D⁵) e denominadores para prever o comportamento físico em cenários extremos.",
        "pergunta_tipo": "Sem usar calculadora: se a principal dimensão geométrica variar pela metade ou dobrar, a resposta muda linearmente ou dispara por causa de um expoente/denominador? Por quê?",
    },
    "E4": {
        "codigo": "E4",
        "fase": "elaboracao",
        "nome": "Comportamento Comparativo e Evidência Lógica",
        "alvo_correcao": "Visão episódica isolada sem comparação de regimes",
        "operacao_engenharia": "Contrastar dois estados ou materiais (curto vs. longo prazo, Domínio 3 dúctil vs. Domínio 4 frágil, ativo vs. passivo).",
        "pergunta_tipo": "O que muda fisicamente no comportamento da estrutura/maciço ao trocar a condição A pela condição B, e qual evidência lógica sustenta essa diferença?",
    },
    "O1": {
        "codigo": "O1",
        "fase": "saida",
        "nome": "Autorregulação e Contenção da Impulsividade",
        "alvo_correcao": "Resposta por ensaio-e-erro ou chute apressado",
        "operacao_engenharia": "Explicitar rota de resolução e previsão de sinal/grandeza antes de aceitar ou revelar resultados.",
        "pergunta_tipo": "Pare 10 segundos antes de fechar a conta: qual sinal e qual faixa de valor físico você espera encontrar se o seu modelo estiver coerente?",
    },
    "O2": {
        "codigo": "O2",
        "fase": "saida",
        "nome": "Auditoria de Ordem de Grandeza e Plausibilidade Física",
        "alvo_correcao": "Aceitação passiva de absurdos numéricos de 10³ ou 10⁶",
        "operacao_engenharia": "Confrontar o valor calculado com a realidade física de obra para detectar erros de conversão ou sinal.",
        "pergunta_tipo": "Esse resultado faz sentido físico real em um canteiro de obras ou denuncia um erro de fator 10³ na conversão de unidades?",
    },
    "O3": {
        "codigo": "O3",
        "fase": "saida",
        "nome": "Comunicação Técnica Descentralizada",
        "alvo_correcao": "Resposta egocêntrica, sem unidade ou incompleta",
        "operacao_engenharia": "Expressar resposta completa (grandeza + valor + unidade SI + justificativa física) legível por outro engenheiro.",
        "pergunta_tipo": "Se outro engenheiro ou professor ler apenas a sua resposta final, ela contém grandeza, unidade SI e justificativa física clara sem ambiguidade?",
    },
    "O4": {
        "codigo": "O4",
        "fase": "saida",
        "nome": "Projeção Executiva e Decisão de Engenharia",
        "alvo_correcao": "Divórcio entre o cálculo de sala e a prática de obra",
        "operacao_engenharia": "Converter o diagnóstico em decisão executiva, inspeção normativa (ABNT NBR / NR-18) ou pergunta técnica para discussão humana.",
        "pergunta_tipo": "Diante desse diagnóstico técnico, qual decisão concreta você tomaria na fiscalização da obra — ou qual pergunta exata levaria ao professor?",
    },
    "A1": {
        "codigo": "A1",
        "fase": "agencia",
        "nome": "Orquestração Socrática Agêntica (Soberania Humana sobre IA & Software)",
        "alvo_correcao": "Aceitação passiva de respostas prontas ou alucinações de IA/software sem auditoria física e normativa",
        "operacao_engenharia": "Inverter o vetor socrático: auditar premissas, unidades SI e normas (ABNT NBR) em saídas de IA/software e emitir diretrizes corretivas soberanas.",
        "pergunta_tipo": "A IA ou software entregou uma resposta pronta. Qual hipótese física, unidade SI ou norma ABNT ela violou ou omitiu — e qual comando corretivo você dá para ela?",
    },
}

ORDEM_FUNCOES_PRISMA: List[str] = [
    "I1", "I2", "I3", "I4",
    "E1", "E2", "E3", "E4",
    "O1", "O2", "O3", "O4",
    "A1",
]

FASES_PRISMA_LABEL: Dict[str, str] = {
    "input": "Leitura & Dados",
    "leitura": "Leitura & Dados",
    "elaboracao": "Modelagem Física",
    "modelagem": "Modelagem Física",
    "saida": "Verificação & Decisão",
    "verificacao": "Verificação & Decisão",
    "transferencia": "Transferência FET",
    "agencia": "Regência Agêntica",
}


# ==============================================================================
# 2. UTILITÁRIOS LINGUÍSTICOS E EXTRATOR SOCRÁTICO ESTRUTURAL DINÂMICO
# ==============================================================================

def _normalizar_ascii(texto: str) -> str:
    """Remove acentos e converte para minúsculas para comparações determinísticas."""
    nfkd = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def _palavras_reais(texto: str) -> List[str]:
    return re.findall(r"[a-z0-9]{2,}", _normalizar_ascii(texto))


UNIDADES_ENGENHARIA_RE = re.compile(
    r"(?:\b(?:kN|MN|N|MPa|kPa|GPa|Pa|cm|mm|km|m2|m3|m4|cm2|cm4|mm2|kN/m|kN/m2|kN/m3|N/mm2|m/s|L/s|m3/s|kg/m3|rad|graus|SPT|NSPT|NBR|NR-?18|SI)\b"
    r"|[0-9]+(?:[.,][0-9]+)?\s*(?:kN|MPa|kPa|GPa|m|cm|mm|s|%|°|kg|t)\b"
    r"|[σστγφΔπλμε²³⁴])",
    re.IGNORECASE,
)

TERMOS_INPUT_ENGENHARIA = {
    "unidade", "unidades", "si", "kn", "mpa", "kpa", "gpa", "metro", "metros", "cm", "mm",
    "forca", "carga", "tensao", "pressao", "poropressao", "apoio", "engaste", "vao", "comprimento",
    "altura", "largura", "espessura", "diametro", "area", "inercia", "modulo", "elasticidade",
    "solo", "argila", "areia", "agua", "lencol", "cota", "profundidade", "vazao", "velocidade",
    "declividade", "rugosidade", "concreto", "aco", "armadura", "cobrimento", "fck", "fyk",
    "momento", "cortante", "normal", "flecha", "torcao", "empuxo", "coesao", "atrito", "spt",
    "norma", "nbr", "esquema", "geometria", "contorno", "referencial", "sinal", "simbolo",
    "efetiva", "total", "saturado", "seco", "tracao", "compressao", "flexao", "cisalhamento",
    "dados", "variavel", "variaveis", "parametro", "parametros", "coeficiente", "taxa",
}

CONECTORES_CAUSAIS_ELABORACAO = {
    "porque", "pois", "aumenta", "diminui", "cai", "sobe", "reduz", "cresce", "maior", "menor",
    "inversamente", "proporcional", "quadrado", "cubo", "quarta", "expoente", "potencia",
    "denominador", "numerador", "equilibrio", "resiste", "resistencia", "rompe", "ruptura",
    "drena", "drenagem", "evita", "impede", "causa", "gera", "provoca", "logo", "portanto",
    "entao", "assim", "enquanto", "diferente", "contrario", "comparado", "dobra", "quadruplica",
    "metade", "limite", "escoamento", "flambagem", "cisalhamento", "tracao", "compressao",
    "depende", "governa", "domina", "leva", "altera", "muda", "afeta", "conserva", "perde",
    "ganha", "alivia", "sobrecarrega", "estabiliza", "desestabiliza", "fragil", "ductil",
    "fissura", "recalque", "aviso", "seguranca", "fator", "relacao", "funcao", "quando", "se",
}

RESPOSTAS_EVASIVAS_EXATAS = {
    "nao sei", "sei la", "ok", "nada", "qualquer coisa", "tanto faz", "teste", "testando",
    "bla", "blabla", "bla bla", "sim", "nao", "talvez", "entendi", "certo", "beleza",
    "legal", "legal demais", "muito bom", "otimo", "bom", "ruim", "dificil", "facil",
    "n sei", "sla", "idk", "none", "null", "asdf", "qwerty", "123456",
}

DOMINIOS_TRANSFERENCIA_ENGENHARIA: List[Tuple[str, Tuple[str, ...]]] = [
    ("Fundações e Contenções", ("fundacao", "fundacoes", "sapata", "estaca", "tubulao", "muro", "arrimo", "cortina", "contencao", "talude", "escavacao", "recalque", "spt")),
    ("Estruturas de Concreto e Aço", ("pilar", "viga", "laje", "concreto", "armado", "armadura", "estribo", "protendido", "metalica", "trelica", "galpao", "ponte", "viaduto", "edificio", "predio", "flambagem", "fissura", "flecha", "cobrimento")),
    ("Hidráulica, Barragens e Drenagem", ("barragem", "drenagem", "bueiro", "galeria", "tubulacao", "adutora", "bomba", "recalque hidraulico", "canal", "esgoto", "enchente", "alagamento", "reservatorio", "dreno", "barbacas", "chuva", "hidrologia")),
    ("Geotecnia e Terraplenagem", ("aterro", "compactacao", "estrada", "rodovia", "pavimento", "pavimentacao", "solo", "argila", "areia", "lencol", "percolacao", "deslizamento", "geotecnia", "macico")),
    ("Canteiro de Obras, Materiais e Normas", ("canteiro", "obra", "fiscalizacao", "inspecao", "execucao", "cura", "forma", "escoramento", "desforma", "concretagem", "patologia", "corrosao", "laudo", "orcamento", "planejamento", "nbr", "nr-18", "nr18", "seguranca")),
    ("Análise Estrutural e Estabilidade", ("hiperestatica", "isostatica", "diagrama", "momento fletor", "cortante", "rigidez", "inercia", "resmat", "resistencia dos materiais", "torcao", "deformacao")),
]


def _extrair_variaveis_ast_expressao(expr_ascii: str) -> List[str]:
    """
    Extrai nomes de variáveis algébricas via `ast.parse(..., mode='eval')` sem calcular a expressão:
    - Imune a explosão de CPU/memória em potências encadeadas (ex.: `9^9^9^9`); zero `eval` e zero `sympify`.
    - Exclui nomes de funções chamadas (`sin(theta)` -> `theta`) e bases de atributos chamados.
    - Trata `E` e `I` como variáveis de engenharia (módulo de elasticidade e momento de inércia).
    - Retorna até 6 variáveis únicas em ordem alfabética, ou `[]` se a sintaxe for inválida.
    """
    try:
        arvore = ast.parse(expr_ascii, mode="eval")
    except (SyntaxError, ValueError, TypeError, RecursionError, MemoryError):
        return []

    ids_chamados = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Call):
            alvo = no.func
            while isinstance(alvo, ast.Attribute):
                alvo = alvo.value
            if isinstance(alvo, ast.Name):
                ids_chamados.add(id(alvo))

    nomes = {
        no.id
        for no in ast.walk(arvore)
        if isinstance(no, ast.Name)
        and id(no) not in ids_chamados
        and no.id not in {"True", "False", "None"}
    }
    return sorted(nomes)[:6]


def extrair_variaveis_e_equacoes(texto: str) -> Dict[str, Any]:
    """
    Extrator Socrático Estrutural Dinâmico (FURO-16 / RN-047):
    Analisa equações, expoentes, denominadores, unidades SI e normas em qualquer texto inédito.
    Usa `ast.parse(..., mode='eval')` puro para coletar nomes de variáveis sem avaliar expressões.
    """
    texto_str = str(texto or "")
    unidades = sorted(set(m.group(0).strip() for m in UNIDADES_ENGENHARIA_RE.finditer(texto_str)))[:12]
    normas = sorted(set(re.findall(r"\b(?:ABNT\s+)?(?:NBR|NR)[-\s]?\d{2,5}\b", texto_str, re.IGNORECASE)))[:6]

    # Captura equações curtas com "="
    equacoes: List[str] = []
    for linha in texto_str.splitlines():
        l = linha.strip()
        if "=" in l and 4 <= len(l) <= 110:
            # Ignora URLs ou pares chave=valor de HTML
            if "http" in l.lower() or "class=" in l.lower():
                continue
            if re.search(r"[A-Za-zσστγφΔδ]\s*['’]?\s*[A-Za-z0-9_]*\s*=", l):
                equacoes.append(l)
        if len(equacoes) >= 6:
            break

    # Detecta expoentes e denominadores sensíveis
    sensibilidades: List[str] = []
    for eq in equacoes:
        exp_matches = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:\^([2-9])|([²³⁴]))", eq)
        for var, p_num, p_uni in exp_matches:
            pot = p_num or {"²": "2", "³": "3", "⁴": "4"}.get(p_uni, "2")
            sensibilidades.append(f"{var}^{pot} (sensibilidade não-linear de ordem {pot})")
        den_matches = re.findall(r"/\s*\(?([A-Za-z0-9_.*^²³⁴\s]{1,22})\)?", eq)
        for den in den_matches:
            den_limpo = den.strip()
            if den_limpo and re.search(r"[A-Za-z]", den_limpo):
                sensibilidades.append(f"denominador ({den_limpo}) inversamente proporcional")

    # Extração sintática segura via ast.parse sem calcular a expressão (RN-047)
    variaveis_ast: List[str] = []
    if equacoes:
        for eq in equacoes[:2]:
            lado_dir = eq.split("=", 1)[1].strip()
            lado_ascii = (
                lado_dir.replace("²", "**2")
                .replace("³", "**3")
                .replace("⁴", "**4")
                .replace("^", "**")
                .replace("·", "*")
                .replace("×", "*")
            )
            if re.fullmatch(r"[A-Za-z0-9_+\-*/(),.\s]+", lado_ascii) and len(lado_ascii) <= 110:
                variaveis_ast = _extrair_variaveis_ast_expressao(lado_ascii)
                if variaveis_ast:
                    break

    return {
        "equacoes": equacoes,
        "unidades": unidades,
        "normas": normas,
        "sensibilidades": list(dict.fromkeys(sensibilidades))[:6],
        "variaveis_simbolicas": variaveis_ast,
    }


# ==============================================================================
# 3. GERADOR DE TRILHAS SOCRÁTICAS PRISMA (3 FASES + ESCADA DE 3 PISTAS)
# ==============================================================================

def _sugerir_dominios_contraste(disciplina_nome: str) -> List[str]:
    disc_norm = _normalizar_ascii(disciplina_nome)
    sugestoes: List[str] = []
    if "solo" in disc_norm or "geotec" in disc_norm:
        sugestoes = ["Fundações e Muros de Arrimo", "Hidráulica / Barragens e Drenagem", "Estradas e Terraplenagem"]
    elif "hidraul" in disc_norm or "hidrol" in disc_norm:
        sugestoes = ["Drenagem de Taludes e Contenções (Geotecnia)", "Saneamento e Redes de Abastecimento", "Canteiro de Obras e Drenagem Pluvial"]
    elif "concreto" in disc_norm:
        sugestoes = ["Resistência dos Materiais (Flexão/Inércia)", "Fundações (Sapatas/Blocos)", "Fiscalização de Obra e Durabilidade (NBR 6118)"]
    elif "resist" in disc_norm or "analise" in disc_norm or "hiper" in disc_norm:
        sugestoes = ["Concreto Armado (Vigas e Pilares)", "Estruturas Metálicas / Galpões", "Pontes, Viadutos e Patologias Estruturais"]
    elif "materiais" in disc_norm:
        sugestoes = ["Durabilidade em Concreto Armado", "Controle Tecnológico em Canteiro", "Orçamento e Patologias de Edificações"]
    else:
        sugestoes = ["Estruturas (Vigas/Pilares)", "Geotecnia / Fundações", "Hidráulica / Drenagem e Fiscalização de Obra"]
    return sugestoes


def detectar_questao_alternativas(texto: str) -> Dict[str, Any]:
    """
    Detecta se o texto-fonte contém >= 4 alternativas de múltipla escolha
    (ex.: A)..E), (A)..(E), A - .. E -) e extrai cada opção preservando quebras de linha.
    """
    bruto = str(texto or "")
    padrao = re.compile(
        r"(?:^|\n|\s)(?:\(([A-E])\)|([A-E])\)|([A-E])\s*[-–:])\s+([^\n]+)",
        re.MULTILINE,
    )
    letras: List[str] = []
    opcoes: List[Dict[str, str]] = []
    posicoes: List[Tuple[str, int, int]] = []
    padrao_marcador = re.compile(
        r"(?:^|\n|\s)(?:\(([A-E])\)|([A-E])\)|([A-E])\s*[-–:])\s+",
        re.MULTILINE,
    )
    for m in padrao_marcador.finditer(bruto):
        letra = (m.group(1) or m.group(2) or m.group(3) or "").upper()
        if letra and letra not in letras:
            letras.append(letra)
            posicoes.append((letra, m.start(), m.end()))

    if len(posicoes) >= 4:
        for idx, (letra, _, ini_txt) in enumerate(posicoes):
            fim_txt = posicoes[idx + 1][1] if idx + 1 < len(posicoes) else len(bruto)
            trecho_op = bruto[ini_txt:fim_txt].split("\n\n", 1)[0].strip()
            trecho_op = re.sub(r"\s+", " ", trecho_op)[:180]
            if trecho_op:
                opcoes.append({"letra": letra, "texto": trecho_op})
    else:
        for m in padrao.finditer(bruto):
            letra = (m.group(1) or m.group(2) or m.group(3) or "").upper()
            if letra and any(o["letra"] == letra for o in opcoes):
                continue
            opcoes.append({"letra": letra, "texto": m.group(4).strip()[:180]})

    tem_alt = len(letras) >= 4
    bloco_formatado = (
        "\n".join(f"{op['letra']}) {op['texto']}" for op in opcoes) if tem_alt else ""
    )
    return {
        "tem_alternativas": tem_alt,
        "letras": letras,
        "quantidade": len(letras),
        "opcoes": opcoes if tem_alt else [],
        "bloco_formatado": bloco_formatado,
    }


_CABECALHO_EXERCICIO_LOUSA_RE = re.compile(
    r"^\s*(?:\[Quadro\s*\d+\]\s*)?(?:EXERC[ÍI]CIO(?:S)?|EXEMPLO|PROBLEMA|QUEST[ÃA]O|CALCULAR|CALCULE|DETERMINE)\b[:\s\-–]*(.*)$",
    re.IGNORECASE,
)

_AVISO_GATILHO_RE = re.compile(
    r"\b(?:PROVA|P1|P2|P3|SUB|EXAME|MONITORIA|ENTREGA|TRABALHO|LISTA|TRAZER|LABORAT[ÓO]RIO|VISITA\s+T[ÉE]CNICA)\b",
    re.IGNORECASE,
)

_AVISO_FALSO_POSITIVO_RE = re.compile(
    r"\b(?:corpos?\s+de\s+prova|prova\s+de\s+carga)\b",
    re.IGNORECASE,
)

_DATA_CURTA_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
_HORA_SINAL_RE = re.compile(
    r"\b(?:\d{1,2}\s*h(?:\s*\d{2})?|\d{1,2}:\d{2}|segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|amanh[ãa]|dia\s+\d{1,2})\b",
    re.IGNORECASE,
)


def extrair_exercicio_da_lousa(texto: str) -> Optional[Dict[str, Any]]:
    """
    Detecta blocos como `EXERCÍCIO`, `EXEMPLO`, `CALCULAR` ou `PROBLEMA` no texto OCR/fonte
    e isola os dados reais escritos pelo professor sem vazar eventual gabarito final (`Resp:`).
    """
    linhas = str(texto or "").splitlines()
    for idx, linha in enumerate(linhas):
        m = _CABECALHO_EXERCICIO_LOUSA_RE.match(linha.strip())
        if not m:
            continue
        coletadas = [linha.strip()]
        for prox in linhas[idx + 1 : idx + 7]:
            p_str = prox.strip()
            if not p_str:
                if len(coletadas) >= 2:
                    break
                continue
            if re.match(r"^\[Quadro\s*\d+\]$", p_str, flags=re.IGNORECASE):
                break
            if _AVISO_GATILHO_RE.search(p_str) and (_DATA_CURTA_RE.search(p_str) or _HORA_SINAL_RE.search(p_str)):
                break
            coletadas.append(p_str)

        bruto_bloco = " ".join(coletadas)
        # Separa eventual gabarito anotado pelo professor ("Resp:", "Resposta:", "Gabarito:")
        partes_spoiler = re.split(
            r"\b(?:resp(?:osta)?|gabarito)\s*[:=]",
            bruto_bloco,
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        enunciado_sem_spoiler = re.sub(r"\s{2,}", " ", partes_spoiler[0]).strip()[:380]
        gabarito_anotado = partes_spoiler[1].strip()[:220] if len(partes_spoiler) > 1 else ""
        if len(enunciado_sem_spoiler) < 12:
            continue

        dados_num = re.findall(
            r"\b[A-Za-zÀ-ÿ_']+\s*=\s*[-+]?\d+(?:[.,]\d+)?(?:\s*[A-Za-z²³°/%·]+)?|\b\d+(?:[.,]\d+)?\s*(?:kN/m³|kN/m²|kN/m|kN·m|kN|MPa|GPa|kPa|Pa|mca|mm²|cm⁴|cm²|m³/s|L/s|m²|m³|cm|mm|m|kg|°C)\b",
            enunciado_sem_spoiler,
        )
        dados_unicos: List[str] = []
        for d in dados_num:
            d_limpo = d.strip()
            if d_limpo and d_limpo not in dados_unicos:
                dados_unicos.append(d_limpo)

        return {
            "enunciado": enunciado_sem_spoiler,
            "dados_professor": dados_unicos[:8],
            "tem_gabarito_fonte": bool(gabarito_anotado),
            "gabarito_fonte": gabarito_anotado,
        }
    return None


def extrair_avisos_academicos_lousa(
    texto: str,
    ano_ref: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Detecta avisos de `PROVA`, `P1/P2`, `MONITORIA`, `ENTREGA` ou `TRAZER` com data/horário
    para sugestão 100% HITL (Human-in-the-Loop: nunca cria tarefas automaticamente no SQLite).
    """
    from datetime import date

    ano_base = int(ano_ref or date.today().year)
    avisos: List[Dict[str, Any]] = []
    vistos: set = set()

    for bruta in str(texto or "").splitlines():
        linha = re.sub(r"^\[Quadro\s*\d+\]\s*", "", bruta.strip(), flags=re.IGNORECASE).strip(" -–—•*")
        if len(linha) < 8 or len(linha) > 220:
            continue
        linha_sem_fp = _AVISO_FALSO_POSITIVO_RE.sub("", linha)
        if not _AVISO_GATILHO_RE.search(linha_sem_fp):
            continue
        m_data = _DATA_CURTA_RE.search(linha)
        m_hora = _HORA_SINAL_RE.search(linha)
        if not (m_data or m_hora):
            continue

        chave_norm = _normalizar_ascii(linha)
        if chave_norm in vistos:
            continue
        vistos.add(chave_norm)

        prazo_iso = ""
        if m_data:
            dia = int(m_data.group(1))
            mes = int(m_data.group(2))
            ano_raw = m_data.group(3)
            ano_item = int(ano_raw) + (2000 if ano_raw and len(ano_raw) == 2 else 0) if ano_raw else ano_base
            if 1 <= mes <= 12 and 1 <= dia <= 31:
                try:
                    prazo_iso = date(ano_item, mes, dia).isoformat()
                except ValueError:
                    prazo_iso = ""

        low = chave_norm
        if any(k in low for k in ("prova", "p1", "p2", "p3", "sub", "exame")):
            tipo = "Prova"
            prioridade = "Alta"
        elif any(k in low for k in ("entrega", "trabalho")):
            tipo = "Entrega de Trabalho"
            prioridade = "Alta"
        elif "monitoria" in low:
            tipo = "Monitoria / Estudo"
            prioridade = "Média"
        else:
            tipo = "Lista de Cálculo"
            prioridade = "Média"

        avisos.append(
            {
                "texto_original": linha[:160],
                "titulo_sugerido": linha[:96],
                "tipo": tipo,
                "prioridade": prioridade,
                "prazo_sugerido": prazo_iso,
                "horario_detectado": m_hora.group(0) if m_hora else "",
                "requer_confirmacao_hitl": True,
            }
        )
        if len(avisos) >= 5:
            break

    return avisos


def detectar_estudo_redacao(
    texto: str,
    disciplina_nome: str = "",
    intencao_proposito: str = "",
) -> bool:
    """Identifica se o estudo pertence ao fluxo de Redação ENEM (sem exigir kN/MPa)."""
    if str(intencao_proposito or "").strip().lower() == "redacao_enem":
        return True
    disc_norm = _normalizar_ascii(disciplina_nome)
    if "redac" in disc_norm:
        return True
    txt_norm = _normalizar_ascii(texto)
    return any(
        k in txt_norm
        for k in (
            "proposta de intervencao",
            "dissertativo-argumentativa",
            "dissertativo argumentativa",
            "competencia v",
            "competencia 5",
        )
    )


_CHUTE_ALTERNATIVA_RE = re.compile(
    r"\b(?:letra|alternativa|item|opcao|gabarito)\s*[a-e]\b"
    r"|\b(?:marquei|marco|chuto|acho\s+que\s+e|resposta\s+e)\s*(?:a\s+)?(?:letra\s+)?[a-e]\b",
    re.IGNORECASE,
)


def verificar_trava_antichute(
    texto_aluno: str,
    pergunta_contexto: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Bloqueia 'chute seco' de alternativa (A..E) sem articulação de modelo causal/equação
    e grandezas/dados do problema.
    """
    ctx = pergunta_contexto or {}
    bruto = str(texto_aluno or "").strip()
    norm = _normalizar_ascii(bruto)
    palavras = _palavras_reais(bruto)
    palavras_set = set(palavras)

    cita_alternativa = bool(_CHUTE_ALTERNATIVA_RE.search(norm))
    if not cita_alternativa:
        return {"aprovado": True, "motivo_pedagogico": "ok"}

    termos_alvo = [_normalizar_ascii(t) for t in (ctx.get("termos_alvo") or []) if len(str(t)) >= 3]
    unidades_hit = [m.group(0).strip() for m in UNIDADES_ENGENHARIA_RE.finditer(bruto)]
    termos_material_hit = [t for t in termos_alvo if t in norm]
    termos_eng_hit = sorted(palavras_set.intersection(TERMOS_INPUT_ENGENHARIA))
    causais_hit = sorted(palavras_set.intersection(CONECTORES_CAUSAIS_ELABORACAO))
    tem_modelo_ou_eq = bool(
        causais_hit
        or any(op in bruto for op in ("=", "/", "*", "^", "²", "³"))
        or any(k in norm for k in ("modelo", "equacao", "lei", "formula", "proporcao", "descarto", "distrator"))
    )
    tem_dados = bool(unidades_hit or termos_material_hit or termos_eng_hit or re.search(r"\d", bruto))

    if not (tem_modelo_ou_eq and tem_dados and len(palavras) >= 8):
        return {
            "aprovado": False,
            "status": "engajamento_insuficiente",
            "score_engajamento": 20,
            "evidencias_detectadas": [],
            "motivo_pedagogico": "trava_antichute_sem_modelo",
            "feedback_socratico": (
                "Trava Anti-Chute ativa: citar a alternativa sem o modelo causal e os dados físicos não valida a resposta."
            ),
            "contra_pergunta_socratica": (
                "Antes de escolher a letra: qual equação ou relação causal governa os dados do enunciado e "
                "por que pelo menos um distrator é fisicamente impossível?"
            ),
        }

    return {"aprovado": True, "motivo_pedagogico": "ok"}


_ELEMENTOS_INTERVENCAO_ENEM: Dict[str, Tuple[str, ...]] = {
    "agente": (
        "governo", "ministerio", "estado", "prefeitura", "municipio", "poder publico",
        "secretaria", "agencia", "escola", "universidade", "congresso", "defensoria", "ana",
    ),
    "acao": (
        "criar", "implantar", "ampliar", "construir", "fiscalizar", "investir",
        "promover", "instituir", "universalizar", "requalificar", "executar", "modernizar",
    ),
    "meio_modo": (
        "por meio", "mediante", "atraves", "via ", "com o uso", "a partir de",
        "por intermedio", "usando", "com recursos", "em parceria",
    ),
    "efeito_finalidade": (
        "a fim de", "para que", "com o objetivo", "visando", "de modo a",
        "para reduzir", "para garantir", "para mitigar", "com intuito", "para evitar",
    ),
    "detalhamento": (
        "como ", "por exemplo", "isto e", "ou seja", "especificamente",
        "em especial", "sobretudo", "nos bairros", "nas periferias", "nas bacias",
        "com metas", "trimestral", "anual", "em etapas", "previsto em", "junto a",
    ),
}


def verificar_trava_socratica_redacao(
    texto_aluno: str,
    etapa: str = "input",
    checks_pre_saida: Optional[List[Any]] = None,
    exigir_gates: bool = True,
) -> Dict[str, Any]:
    """
    Valida o fluxo PRISMA para Redação ENEM (sem exigir unidades kN/MPa):
    - input: Tese/Recorte + Repertório/Dado (>= 8 palavras)
    - elaboracao: Argumentação Causal (>= 8 palavras)
    - saida/output_estacao: 3 gates + 5 Elementos da Proposta de Intervenção (Comp. V)
    """
    bruto = str(texto_aluno or "").strip()
    norm = _normalizar_ascii(bruto)
    palavras = _palavras_reais(bruto)
    palavras_set = set(palavras)
    etapa_norm = {"leitura": "input", "modelagem": "elaboracao", "verificacao": "saida"}.get(
        str(etapa or "input").strip().lower(),
        str(etapa or "input").strip().lower(),
    )

    if etapa_norm == "input":
        tem_tese_ou_dado = bool(
            len(palavras) >= 8
            and (
                any(k in norm for k in ("tese", "problema", "recorte", "dado", "ibge", "onu", "snis", "constituicao", "repertorio", "lei", "causa"))
                or bool(re.search(r"\d", bruto))
                or len(palavras) >= 12
            )
        )
        if not tem_tese_ou_dado:
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 35,
                "evidencias_detectadas": [],
                "motivo_pedagogico": "redacao_input_sem_tese_repertorio",
                "feedback_socratico": "Na Redação ENEM, o Input exige recorte claro da tese e um repertório ou dado.",
                "contra_pergunta_socratica": (
                    "Escreva em >= 8 palavras qual é a sua tese central (recorte do problema) e qual "
                    "repertório sociocultural ou dado concreto sustenta esse ponto."
                ),
            }
        return {
            "aprovado": True,
            "status": "engajamento_aprovado",
            "score_engajamento": min(100, 74 + len(palavras)),
            "evidencias_detectadas": ["tese e repertório/dado declarados"],
            "motivo_pedagogico": "ok",
            "feedback_socratico": "Input de Redação ENEM validado: tese e repertório articulados.",
            "contra_pergunta_socratica": "",
        }

    if etapa_norm == "elaboracao":
        causais_hit = sorted(palavras_set.intersection(CONECTORES_CAUSAIS_ELABORACAO))
        if len(palavras) < 8 or not causais_hit:
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 40,
                "evidencias_detectadas": [],
                "motivo_pedagogico": "redacao_elaboracao_sem_causalidade",
                "feedback_socratico": "A argumentação precisa conectar causa estrutural e consequência social.",
                "contra_pergunta_socratica": (
                    "Explique em >= 8 palavras usando conector causal ('porque', 'gera', 'reduz', 'implica') "
                    "como a falha estrutural produz o problema analisado."
                ),
            }
        return {
            "aprovado": True,
            "status": "engajamento_aprovado",
            "score_engajamento": min(100, 76 + len(causais_hit) * 6),
            "evidencias_detectadas": [f"argumentação causal ({', '.join(causais_hit[:3])})"],
            "motivo_pedagogico": "ok",
            "feedback_socratico": "Elaboração argumentativa validada com relação causal explícita.",
            "contra_pergunta_socratica": "",
        }

    # saida / output_estacao
    if exigir_gates:
        if not isinstance(checks_pre_saida, list) or len(checks_pre_saida) < 3 or not all(bool(c) for c in checks_pre_saida[:3]):
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 45,
                "evidencias_detectadas": [],
                "motivo_pedagogico": "gates_pre_saida_pendentes",
                "feedback_socratico": "Confirme os 3 gates de auditoria da estação antes de fechar a proposta.",
                "contra_pergunta_socratica": "Marque os 3 itens de verificação da estação após revisar seu texto.",
            }

    faltantes: List[str] = []
    presentes: List[str] = []
    for elem, termos in _ELEMENTOS_INTERVENCAO_ENEM.items():
        if any(t in norm for t in termos):
            presentes.append(elem)
        else:
            faltantes.append(elem)

    if faltantes:
        rotulos = {
            "agente": "Agente (quem executa)",
            "acao": "Ação (o que fazer)",
            "meio_modo": "Meio/Modo (por meio de quê)",
            "efeito_finalidade": "Efeito/Finalidade (para quê)",
            "detalhamento": "Detalhamento (como/onde/especificação)",
        }
        falt_txt = ", ".join(rotulos[f] for f in faltantes)
        return {
            "aprovado": False,
            "status": "engajamento_insuficiente",
            "score_engajamento": max(30, 20 * len(presentes)),
            "evidencias_detectadas": presentes,
            "elementos_faltantes": faltantes,
            "motivo_pedagogico": "redacao_proposta_incompleta",
            "feedback_socratico": (
                f"Proposta de Intervenção ENEM (Comp. V) incompleta: faltam {len(faltantes)} elemento(s)."
            ),
            "contra_pergunta_socratica": (
                f"Complete sua própria proposta acrescentando: {falt_txt}. "
                "Revise o parágrafo mantendo autoria integral."
            ),
        }

    return {
        "aprovado": True,
        "status": "engajamento_aprovado",
        "score_engajamento": 95,
        "evidencias_detectadas": ["5/5 elementos da Proposta de Intervenção ENEM (Comp. V)"],
        "elementos_faltantes": [],
        "motivo_pedagogico": "ok",
        "feedback_socratico": "Proposta de Intervenção ENEM completa (5/5 elementos da Competência V validados).",
        "contra_pergunta_socratica": "",
    }


def gerar_trilha_socratica_prisma(
    texto: str,
    titulo: str,
    disciplina_nome: str,
    termos_chave: List[str],
    cards_formulas: List[Dict[str, Any]],
    melhores_catalogo: List[Dict[str, Any]],
    tipo_fonte: str = "pdf_txt",
    pins_ocr: Optional[List[Dict[str, Any]]] = None,
    intencao_proposito: str = "",
) -> Dict[str, Any]:
    """
    Constrói a trilha completa da Metodologia PRISMA para qualquer material:
    - Desafio de Input (I1/I2/I3) + escada de 3 perguntas-pista
    - Desafio de Elaboração (E1/E3/E4) + escada de 3 perguntas-pista
    - Desafio de Transferência de Invariantes (FET)
    - 3 Estações Socráticas de Output (I3/O2, E1/O4, E3/O3) com 3 pistas + 3 gates + remediação
    - Pins Socráticos enriquecidos quando tipo_fonte == 'lousa'
    """
    disc_limpa = (disciplina_nome or "").strip() or "Engenharia Civil"
    titulo = (titulo or "").strip() or f"Estudo de {disc_limpa}"
    disciplina_nome = disc_limpa

    alt_info = detectar_questao_alternativas(texto)
    modo_vestibular_alternativas = bool(
        alt_info["tem_alternativas"] or str(intencao_proposito or "").strip().lower() == "simulado_vestibular"
    )
    modo_redacao_enem = detectar_estudo_redacao(
        texto,
        disciplina_nome=disciplina_nome,
        intencao_proposito=intencao_proposito,
    )
    exercicio_lousa = extrair_exercicio_da_lousa(texto) if not modo_redacao_enem else None
    avisos_detectados = extrair_avisos_academicos_lousa(texto)
    proposito_sugerido = (
        "redacao_enem"
        if modo_redacao_enem
        else ("simulado_vestibular" if alt_info["tem_alternativas"] else ("duvida_aula" if tipo_fonte == "lousa" else ""))
    )

    texto_sem_gabarito = re.sub(
        r"\b(?:resp(?:osta)?|gabarito)\s*[:=][^\n]*",
        "",
        str(texto or ""),
        flags=re.IGNORECASE,
    )
    analise = extrair_variaveis_e_equacoes(texto_sem_gabarito)
    termos_top = [t for t in (termos_chave or []) if len(str(t)) >= 3][:6]
    termos_str = ", ".join(termos_top[:4]) if termos_top else titulo
    unidades_str = ", ".join(analise["unidades"][:5]) if analise["unidades"] else "kN, m, kPa, MPa"
    norma_str = analise["normas"][0] if analise["normas"] else "ABNT NBR aplicável"

    ficha_principal = melhores_catalogo[0] if melhores_catalogo else None
    formula_principal = (
        cards_formulas[0]["formula"]
        if cards_formulas
        else (analise["equacoes"][0] if analise["equacoes"] else "Equilíbrio / Compatibilidade (Solicitação <= Resistência)")
    )
    conceito_principal = (
        cards_formulas[0]["conceito"]
        if cards_formulas
        else (ficha_principal["conceito"] if ficha_principal else titulo)
    )
    aplicacao_principal = (
        cards_formulas[0].get("pratica_obra") or cards_formulas[0].get("aplicacao_obra")
        if cards_formulas
        else (
            ficha_principal.get("pratica_obra") or ficha_principal.get("aplicacao_obra")
            if ficha_principal
            else "segurança estrutural e tomada de decisão em obra"
        )
    )

    sens_principal = (
        analise["sensibilidades"][0]
        if analise["sensibilidades"]
        else "relação não-linear entre geometria, carregamento e resistência"
    )

    # --- FASE I: DESAFIO DE INPUT ---
    if modo_redacao_enem:
        funcao_input = "I1"
        desafio_input = {
            "funcao": "I1",
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA["I1"]["nome"],
            "titulo": "Etapa 1 · Tese, Recorte Temático & Repertório Legítimo (Redação ENEM)",
            "pergunta": (
                f"Antes de abrir a síntese do tema '{titulo}': qual é a sua tese central sobre o problema proposto "
                "e qual repertório sociocultural ou de infraestrutura brasileira você pretende mobilizar?"
            ),
            "pistas_socraticas": [
                "Degrau 1 (Recorte): Releia todas as palavras-chave da frase temática para não tangenciar o recorte exigido.",
                "Degrau 2 (Tese): Formule 1 frase afirmativa posicionando a raiz estrutural do problema e um caminho de superação.",
                "Degrau 3 (Repertório): Conecte um dado público, lei (ex.: CF/88, Marco do Saneamento, Estatuto da Cidade) ou conceito produtivo ao tema.",
            ],
            "termos_alvo": termos_top,
            "unidades_detectadas": [],
        }
    else:
        funcao_input = "I2" if tipo_fonte == "lousa" else ("I3" if analise["unidades"] else "I1")
        if tipo_fonte == "lousa":
            pergunta_input = (
                f"Antes de abrir o resumo da lousa '{titulo}': quais grandezas, símbolos e unidades ({unidades_str}) "
                f"você identifica no quadro e qual condição de contorno ou alerta de prova precisa conferir primeiro?"
            )
        else:
            pergunta_input = (
                f"Antes de desvelar a síntese de '{titulo}': quais grandezas principais ({termos_str}) governam este material, "
                f"quais unidades no SI ({unidades_str}) exigem atenção e o que precisa estar claramente definido na entrada?"
            )

        desafio_input = {
            "funcao": funcao_input,
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA[funcao_input]["nome"],
            "titulo": "Sondagem Socrática de Input (Percepção Sistemática)",
            "pergunta": pergunta_input,
            "pistas_socraticas": [
                f"Degrau 1 (Focalização): Releia os primeiros dados da fonte (ou Pin ① da lousa) e destaque pelo menos 2 grandezas ligadas a {termos_str}.",
                f"Degrau 2 (Unidades SI): Quais conversões entre {unidades_str} evitam erro de fator 10³ antes de montar qualquer conta?",
                f"Degrau 3 (Contorno): Qual condição física de apoio, drenagem ou norma ({norma_str}) restringe o sistema descrito?",
            ],
            "termos_alvo": termos_top,
            "unidades_detectadas": analise["unidades"],
        }

    # --- FASE II: DESAFIO DE ELABORAÇÃO ---
    if modo_redacao_enem:
        funcao_elab = "E1"
        desafio_elaboracao = {
            "funcao": "E1",
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA["E1"]["nome"],
            "titulo": "Etapa 2 · Argumentação Causal (Causa -> Consequência)",
            "pergunta": (
                f"No desenvolvimento sobre '{titulo}': quais são as 2 causas estruturais (D1 e D2) do problema "
                "e por que elas geram impactos concretos na vida urbana, ambiental ou social?"
            ),
            "equacao_foco": "Tese -> Causa Estrutural (D1/D2) -> Evidência -> Consequência Social",
            "variaveis_sensiveis": termos_top[:4],
            "pistas_socraticas": [
                "Degrau 1 (D1): Aponte uma falha de gestão pública, infraestrutura ou fiscalização usando conectores causais ('porque', 'visto que').",
                "Degrau 2 (D2): Aponte um segundo eixo complementar (educacional, socioeconômico ou territorial) sem contradizer D1.",
                "Degrau 3 (Consequência): Explicite quem sofre o impacto real e como seu repertório comprova essa relação de causa e efeito.",
            ],
        }
    else:
        funcao_elab = "E3" if analise["sensibilidades"] or cards_formulas else "E1"
        pergunta_elaboracao = (
            f"Olhando para '{conceito_principal}' ({formula_principal}): qual fenômeno físico governa este sistema e "
            f"o que acontece com a segurança se a variável crítica ({sens_principal}) piorar ou variar pela metade?"
        )
        desafio_elaboracao = {
            "funcao": funcao_elab,
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA[funcao_elab]["nome"],
            "titulo": "Investigação Socrática de Elaboração (Fenômeno & Sensibilidade)",
            "pergunta": pergunta_elaboracao,
            "equacao_foco": formula_principal,
            "variaveis_sensiveis": analise["sensibilidades"] or analise["variaveis_simbolicas"],
            "pistas_socraticas": [
                f"Degrau 1 (Focalização): Em '{formula_principal}', identifique o que está no numerador (amplifica) e o que está no denominador (divide/atenua).",
                f"Degrau 2 (Relação Causal): Explique com 'porque' ou 'aumenta/diminui' qual mecanismo físico resiste à solicitação em '{conceito_principal}'.",
                f"Degrau 3 (Caso-Limite): Imagine levar a variável crítica ao extremo (ex.: dobrar o vão ou saturar o solo) — a resposta muda linearmente ou dispara?",
            ],
        }

    # --- ETAPA 2-B: DESAFIO DE TRANSFERÊNCIA DE INVARIANTES (FET) ---
    dominios_sugeridos = _sugerir_dominios_contraste(disciplina_nome)
    if modo_redacao_enem:
        desafio_transferencia = {
            "funcao": "E4",
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA["E4"]["nome"],
            "titulo": "Conexão Cidadã & Infraestrutura (Repertório Transferível)",
            "pergunta": (
                f"Como a lógica de planejamento e responsabilidade pública debatida em '{titulo}' se conecta "
                "à atuação real da Engenharia Civil (saneamento, drenagem urbana, habitação digna ou mobilidade)?"
            ),
            "dominios_sugeridos": ["Saneamento Básico", "Drenagem & Urbanismo", "Habitação & Mobilidade"],
            "disciplina_origem": disciplina_nome,
        }
    else:
        desafio_transferencia = {
            "funcao": "E4",
            "funcao_nome": TAXONOMIA_FUNCOES_PRISMA["E4"]["nome"],
            "titulo": "Conexão Interdisciplinar (Invariante + Novo Contexto)",
            "pergunta": (
                f"Qual princípio físico invariante de '{conceito_principal}' se repete em OUTRA disciplina ou situação real de obra "
                f"(ex.: {', '.join(dominios_sugeridos[:2])}) — e POR QUE o mesmo mecanismo decide a segurança lá?"
            ),
            "dominios_sugeridos": dominios_sugeridos,
            "disciplina_origem": disciplina_nome,
        }

    # --- FASE III: 3 ESTAÇÕES SOCRÁTICAS DE OUTPUT ---
    ref_est1 = (
        f"Na auditoria de Input/Output de '{conceito_principal}', o erro mais frequente é misturar unidades "
        f"({unidades_str}) ou ignorar a convenção de referência antes de aplicar '{formula_principal}'. "
        f"Sempre homogenize para o SI (kN, m, kPa ou N, mm, MPa) e valide a ordem de grandeza física."
    )
    ref_est2 = (
        f"No julgamento executivo de obra ({norma_str}), '{conceito_principal}' governa diretamente: "
        f"{aplicacao_principal} Uma decisão segura exige inspecionar a causa física antes de liberar a execução."
    )
    if ficha_principal and ficha_principal.get("pergunta_obra"):
        pergunta_est2 = ficha_principal["pergunta_obra"]
        ref_est2 = ficha_principal.get("gabarito_obra") or ref_est2
    else:
        pergunta_est2 = (
            f"Julgamento Executivo de Obra (E1/O4): Em uma fiscalização ligada a '{conceito_principal}', qual falha física "
            f"pode ocorrer se o parâmetro crítico sair da faixa prevista e qual decisão prática você tomaria em canteiro?"
        )

    pergunta_est1 = (
        f"Auditoria de Entrada e Ordem de Grandeza (I3/O2): Ao resolver um problema de '{conceito_principal}' "
        f"com unidades {unidades_str}, quais grandezas precisam ser convertidas primeiro e qual sinal ou faixa física "
        f"denunciaria imediatamente um erro de 10³ no resultado?"
    )

    if len(melhores_catalogo) > 1 and melhores_catalogo[1].get("pergunta_obra"):
        pergunta_est3 = melhores_catalogo[1]["pergunta_obra"]
        ref_est3 = melhores_catalogo[1].get("gabarito_obra") or ref_est2
    else:
        pergunta_est3 = (
            f"Memorial Descentralizado (E3/O3): Usando '{formula_principal}', preveja sem calculadora o efeito de uma "
            f"mudança crítica em '{sens_principal}' e escreva a conclusão técnica com grandeza, unidade SI e justificativa "
            f"como se entregasse a outro engenheiro."
        )
        ref_est3 = (
            f"Ao analisar '{formula_principal}', identifique o termo de maior sensibilidade ({sens_principal}). "
            f"Uma resposta técnica descentralizada declara: (1) a lei/modelo adotado, (2) a direção e proporção da variação, "
            f"(3) a unidade SI coerente e (4) o critério de aceitação em obra."
        )

    rotulo_est1 = "Estação 1 · Auditoria de Entrada & SI"
    if modo_redacao_enem:
        estacoes_output = [
            {
                "estacao_idx": 0,
                "rotulo": "Estação 1 · Competência V Completa (5 Elementos)",
                "fase_foco": "input",
                "funcao_cognitiva": "I1",
                "funcao_secundaria": "O3",
                "pergunta": (
                    f"Proposta de Intervenção Autoral (Competência V — '{titulo}'): redija sua proposta articulando "
                    "explicitamente os 5 elementos obrigatórios: (1) Agente específico, (2) Ação concreta, "
                    "(3) Meio/Modo de execução, (4) Efeito/Finalidade social e (5) Detalhamento de um dos elementos."
                ),
                "pistas_socraticas": [
                    "Degrau 1 (Agente + Ação): Nomeie o órgão competente (ex.: Ministério das Cidades, Prefeituras) e um verbo concreto de ação (implantar, ampliar, fiscalizar).",
                    "Degrau 2 (Meio + Efeito): Explique 'por meio de...' como a medida será viabilizada e 'a fim de...' qual efeito social alcançará.",
                    "Degrau 3 (Detalhamento): Acrescente uma especificação concreta ('como...', 'em especial...', 'com metas anuais...') respeitando os direitos humanos.",
                ],
                "gates_verificacao": [
                    "Agente específico e Ação concreta explicitados",
                    "Meio/Modo ('por meio de...') e Efeito ('a fim de...') articulados",
                    "Detalhamento presente e respeito integral aos direitos humanos",
                ],
                "referencia_comentada": (
                    "Verifique os 5 elementos da Competência V: Agente nomeado + Ação executável + Meio/Modo técnico/orçamentário + "
                    "Finalidade ligada à tese + Detalhamento explicativo, evitando clichês vagos como 'conscientizar a população'."
                ),
                "perguntas_remediacao": {
                    "input": "Qual recorte da frase temática sua proposta deixou de contemplar?",
                    "elaboracao": "Sua intervenção resolve diretamente as causas D1 e D2 levantadas no desenvolvimento?",
                    "saida": "Qual dos 5 elementos (Agente, Ação, Meio, Efeito ou Detalhamento) faltou explicitar na redação?",
                },
            },
            {
                "estacao_idx": 1,
                "rotulo": "Estação 2 · Coerência Causal D1 & D2",
                "fase_foco": "elaboracao",
                "funcao_cognitiva": "E1",
                "funcao_secundaria": "O4",
                "pergunta": (
                    f"Projeto Argumentativo D1/D2 ('{titulo}'): estruture os tópicos frasais dos dois parágrafos de desenvolvimento "
                    "conectando causa estrutural, repertório produtivo e consequência concreta (sem esquecer os 5 elementos na conclusão)."
                ),
                "pistas_socraticas": [
                    "Degrau 1: Abra D1 com afirmação causal clara ('Em primeiro plano, a carência de... decorre de...').",
                    "Degrau 2: Ligue o repertório ao argumento mostrando por que a lei ou dado técnico ainda não se efetiva na prática.",
                    "Degrau 3: Feche o raciocínio articulando Agente, Ação, Meio, Efeito e Detalhamento coerentes com D1 e D2.",
                ],
                "gates_verificacao": [
                    "Tópico frasal causal definido sem tangenciar o tema",
                    "Repertório sociocultural ou técnico usado de forma produtiva",
                    "Conexão direta entre causas argumentadas e intervenção proposta",
                ],
                "referencia_comentada": (
                    "Um desenvolvimento nota máxima evita exposição puramente descritiva: apresenta tese crítica, comprova com repertório "
                    "legitimado e prepara a conclusão com os 5 elementos da Competência V."
                ),
                "perguntas_remediacao": {
                    "input": "Qual palavra-chave do tema precisa reaparecer nos dois parágrafos argumentativos?",
                    "elaboracao": "O repertório citado comprova uma relação de causa e efeito ou ficou apenas justaposto?",
                    "saida": "Como conectar a última frase do D2 ao Agente e à Ação da conclusão?",
                },
            },
            {
                "estacao_idx": 2,
                "rotulo": "Estação 3 · Coesão Referencial & Revisão Final",
                "fase_foco": "saida",
                "funcao_cognitiva": "O3",
                "funcao_secundaria": "E4",
                "pergunta": (
                    f"Síntese Final de Coesão & Competência V ('{titulo}'): revise e consolide seu fechamento garantindo "
                    "conectivos interparágrafos variados e os 5 elementos completos (Agente, Ação, Meio, Efeito e Detalhamento)."
                ),
                "pistas_socraticas": [
                    "Degrau 1: Inicie a conclusão com operador conclusivo formal ('Portanto,', 'Infere-se, portanto, que...').",
                    "Degrau 2: Confira se não há repetição vocabular excessiva nem períodos longos sem pontuação.",
                    "Degrau 3: Faça a contagem explícita dos 5 elementos (Quem? O quê? Como? Para quê? Qual detalhamento?).",
                ],
                "gates_verificacao": [
                    "Operadores coesivos inter e intraparágrafos conferidos",
                    "Retomada da tese inicial sem contradição",
                    "Contagem dos 5 elementos da Competência V concluída",
                ],
                "referencia_comentada": (
                    "Revisão final aprovada quando o texto fecha o ciclo Tese -> Causas D1/D2 -> Intervenção completa com os 5 elementos "
                    "e registro formal da norma-padrão."
                ),
                "perguntas_remediacao": {
                    "input": "Algum termo do tema foi omitido na retomada final?",
                    "elaboracao": "A conclusão resolve ambas as causas discutidas em D1 e D2?",
                    "saida": "Qual conectivo ou detalhamento eleva a precisão do período final?",
                },
            },
        ]
    else:
        if exercicio_lousa:
            rotulo_est1 = "Estação 1 · Exercício da Lousa (Dados do Professor)"
            unid_ex = extrair_variaveis_e_equacoes(exercicio_lousa["enunciado"]).get("unidades") or []
            unidades_ex_str = ", ".join(unid_ex[:5]) if unid_ex else "kN, m, kPa, MPa"
            dados_prof_txt = (
                f" Dados identificados: {', '.join(exercicio_lousa['dados_professor'])}."
                if exercicio_lousa.get("dados_professor")
                else ""
            )
            pergunta_est1 = (
                f"Exercício Real da Fonte ({disciplina_nome}): \"{exercicio_lousa['enunciado']}\".{dados_prof_txt} "
                f"Organize as grandezas no SI ({unidades_ex_str}), explicite as condições de contorno e a equação governante "
                "e apresente seu cálculo estruturado antes de liberar a comparação."
            )
            if exercicio_lousa.get("gabarito_fonte"):
                ref_est1 = (
                    f"Verificação do Exercício da Lousa: confira primeiro a conversão homogênea das grandezas "
                    f"({', '.join(exercicio_lousa['dados_professor']) or unidades_str}) na equação '{formula_principal}'. "
                    f"Referência anotada na fonte após validação: {exercicio_lousa['gabarito_fonte']}"
                )
            else:
                ref_est1 = (
                    f"Roteiro de auditoria do exercício do professor: (1) isole cada dado ({', '.join(exercicio_lousa['dados_professor']) or unidades_str}) "
                    f"em unidades SI coerentes; (2) verifique as condições de contorno na equação '{formula_principal}'; "
                    "(3) valide sinal físico e ordem de grandeza do resultado."
                )
        elif alt_info["tem_alternativas"] and alt_info.get("bloco_formatado"):
            rotulo_est1 = "Estação 1 · Questão Objetiva c/ Trava Anti-Chute (A–E)"
            linhas_sem_alt = [
                ln.strip()
                for ln in str(texto or "").splitlines()
                if ln.strip() and not re.match(r"^(?:\([A-E]\)|[A-E]\)|[A-E]\s*[-–:])\s+", ln.strip(), flags=re.IGNORECASE)
            ]
            enunciado_limpo = " ".join(linhas_sem_alt)[:360]
            pergunta_est1 = (
                f"{enunciado_limpo}\n\n{alt_info['bloco_formatado']}\n\n"
                "Desenvolva o modelo físico e converta as unidades SI antes de justificar sua alternativa (A..E)."
            )

        estacoes_output = [
            {
                "estacao_idx": 0,
                "rotulo": rotulo_est1,
                "fase_foco": "input",
                "funcao_cognitiva": "I3",
                "funcao_secundaria": "O2",
                "pergunta": pergunta_est1,
                "pistas_socraticas": [
                    f"Degrau 1 (Focalização): Liste explicitamente as grandezas e unidades ({unidades_str}) envolvidas em '{conceito_principal}'.",
                    f"Degrau 2 (Relação): Qual símbolo ou diferença conceitual (ex.: total vs. efetivo, MPa vs. kPa) muda a equação '{formula_principal}'?",
                    "Degrau 3 (Caso-Limite): Se um valor sair 1000 vezes maior ou menor por esquecer cm -> m, o que o bom senso físico de obra denunciaria?",
                ],
                "gates_verificacao": (
                    [
                        "Dados e grandezas isolados antes de olhar as alternativas",
                        "Unidades homogêneas no SI / conversão conferida",
                        "Distratores descartados por modelo causal, não por chute",
                    ]
                    if modo_vestibular_alternativas
                    else [
                        "Dados e condições de contorno conferidos na fonte",
                        "Unidades homogêneas no SI (kN, m, kPa / MPa)",
                        "Ordem de grandeza e sinal físico verificados",
                    ]
                ),
                "referencia_comentada": ref_est1,
                "perguntas_remediacao": {
                    "input": "Qual dado ou conversão de unidade você deixou passar na primeira leitura da fonte?",
                    "elaboracao": "Qual conceito físico separa as grandezas deste enunciado antes de qualquer conta?",
                    "saida": "Como você reescreveria sua resposta incluindo grandeza, unidade SI e checagem de plausibilidade?",
                },
            },
            {
                "estacao_idx": 1,
                "rotulo": "Estação 2 · Julgamento de Obra & Segurança",
                "fase_foco": "elaboracao",
                "funcao_cognitiva": "E1",
                "funcao_secundaria": "O4",
                "pergunta": pergunta_est2,
                "pistas_socraticas": [
                    f"Degrau 1 (Focalização): Qual solicitação ou agente externo ameaça o elemento/maciço em '{conceito_principal}'?",
                    f"Degrau 2 (Relação Causal): Que mecanismo interno resiste à falha segundo '{formula_principal}'?",
                    f"Degrau 3 (Caso-Limite): Se a equipe de obra ignorar essa inspeção ({norma_str}), qual patologia ou ruptura acontece primeiro?",
                ],
                "gates_verificacao": [
                    "Fenômeno físico governante identificado",
                    "Risco ou mecanismo de ruptura explicado",
                    "Decisão executiva de obra clara e justificável",
                ],
                "referencia_comentada": ref_est2,
                "perguntas_remediacao": {
                    "input": "Qual condição de contorno ou norma do problema define o limite seguro aqui?",
                    "elaboracao": "Qual relação de causa e efeito conecta o parâmetro técnico ao comportamento em obra?",
                    "saida": "Qual ação prática concreta você ordenaria ao mestre de obras e por quê?",
                },
            },
            {
                "estacao_idx": 2,
                "rotulo": "Estação 3 · Sensibilidade & Memorial Descentralizado",
                "fase_foco": "saida",
                "funcao_cognitiva": "E3",
                "funcao_secundaria": "O3",
                "pergunta": pergunta_est3,
                "pistas_socraticas": [
                    f"Degrau 1 (Focalização): Observe os expoentes e denominadores em '{formula_principal}'. Qual termo tem maior peso?",
                    "Degrau 2 (Relação Proporcional): Se esse termo dobrar ou cair pela metade, qual é o fator multiplicador exato (2x, 4x, 8x, 16x)?",
                    "Degrau 3 (Memorial Descentralizado): Leia sua frase final imaginando um colega que não viu seu rascunho — unidade e conclusão estão claras?",
                ],
                "gates_verificacao": [
                    "Expoentes/denominadores e sensibilidade verificados",
                    "Previsão de ordem de grandeza feita antes de concluir",
                    "Resposta legível para outro engenheiro (valor + unidade + justificativa)",
                ],
                "referencia_comentada": ref_est3,
                "perguntas_remediacao": {
                    "input": "Qual variável ou unidade inicial distorceu a proporção calculada?",
                    "elaboracao": "Como o expoente ou denominador altera a curva de resposta nesse modelo?",
                    "saida": "Qual frase curta resume sua conclusão final com precisão técnica e sem impulsividade?",
                },
            },
        ]

    # --- PINS SOCRÁTICOS DA LOUSA ---
    pins_socraticos: List[Dict[str, Any]] = []
    mapa_pins_fase = [
        ("input", "I1", "Pin ① · Input (Dados & Esquema)", "Quais dados, cotas e unidades aparecem neste ponto do quadro antes de qualquer conta?"),
        ("elaboracao", "E3", "Pin ② · Elaboração (Equação no Quadro)", "Nesta equação da lousa, qual variável domina o comportamento físico e por quê?"),
        ("saida", "O2", "Pin ③ · Output (Alerta de Prova / Obra)", "Como você verifica se o resultado final deste quadro é fisicamente seguro e atende ao alerta de prova?"),
    ]
    for idx, pin in enumerate(pins_ocr or []):
        fase_p, func_p, titulo_p, perg_p = mapa_pins_fase[min(idx, 2)]
        pin_enr = dict(pin)
        pin_enr["fase_prisma"] = fase_p
        pin_enr["funcao_cognitiva"] = func_p
        pin_enr["titulo_socratico"] = titulo_p
        pin_enr["pergunta_pin"] = perg_p
        pins_socraticos.append(pin_enr)

    desafio_agentico = gerar_desafio_orquestracao_agentica(
        titulo=titulo,
        disciplina_nome=disciplina_nome,
        termos_chave=termos_chave,
        formulas_obra=cards_formulas,
        analise_estrutural=analise,
    )

    return {
        "metodologia": "PRISMA",
        "nome_completo": "Protocolo de Instrumentação Socrática e Modelagem Autônoma",
        "modo_vestibular_alternativas": modo_vestibular_alternativas,
        "modo_redacao_enem": modo_redacao_enem,
        "proposito_sugerido": proposito_sugerido,
        "questao_alternativas": alt_info,
        "exercicio_detectado": exercicio_lousa,
        "avisos_detectados": avisos_detectados,
        "analise_estrutural": analise,
        "desafio_input": desafio_input,
        "desafio_elaboracao": desafio_elaboracao,
        "desafio_transferencia": desafio_transferencia,
        "estacoes_output": estacoes_output,
        "pins_socraticos": pins_socraticos,
        "desafio_agentico": desafio_agentico,
    }


def gerar_desafio_orquestracao_agentica(
    titulo: str,
    disciplina_nome: str,
    termos_chave: List[str],
    formulas_obra: List[Dict[str, Any]],
    analise_estrutural: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Operação 13 (A1) — Orquestração Socrática Agêntica (100% Offline & Determinística).
    Gera uma saída simulada plausível de IA/software contendo 1 falha física ou normativa realista
    para o estudante auditar e emitir um comando corretivo soberano.
    """
    contexto = _normalizar_ascii(f"{disciplina_nome} {titulo} {' '.join(termos_chave or [])}")
    analise = analise_estrutural or {}
    formula_ref = ""
    if formulas_obra and isinstance(formulas_obra[0], dict):
        formula_ref = str(formulas_obra[0].get("formula") or formulas_obra[0].get("expressao") or "").strip()
    if not formula_ref and analise.get("equacoes"):
        formula_ref = str(analise["equacoes"][0])

    if any(k in contexto for k in ("redac", "proposta de intervencao", "competencia v", "competencia 5", "enem", "dissertat")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Redação ENEM (Competência V)",
            "saida_simulada_ia": (
                "\"Como proposta de intervenção para o saneamento básico, o governo deve conscientizar a população "
                "para melhorar a qualidade de vida no país.\""
            ),
            "pergunta_comando": (
                "A IA entregou uma proposta genérica ('O governo deve conscientizar...'). "
                "Quais elementos obrigatórios da Competência V faltam e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "meio", "modo", "detalhamento", "agente", "acao", "efeito", "competencia", "v", "especificar",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: 'O governo deve conscientizar' falha por omitir Meio/Modo (como executar) "
                "e Detalhamento específico da ação/agente, além de efeito vago — a Competência V exige os 5 elementos completos."
            ),
        }

    if any(k in contexto for k in ("stevin", "manometric", "pressao absoluta", "poropressao", "hidrostatica p0")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Física P0 (Stevin: Manométrica vs. Absoluta)",
            "saida_simulada_ia": (
                "\"Para achar a pressão absoluta no fundo de um reservatório aberto a 10 m de profundidade, "
                "basta calcular P = rho * g * h = 100 kPa e ignorar a pressão atmosférica P_atm, pois a água bloqueia o ar.\""
            ),
            "pergunta_comando": (
                "A IA igualou pressão absoluta à manométrica em reservatório aberto. "
                "Qual termo físico ela omitiu e qual comando corretivo você envia?"
            ),
            "palavras_chave_auditoria": [
                "patm", "atmosfer", "absoluta", "manometrica", "stevin", "somar", "100", "rho", "fluido",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: pela Lei de Stevin em recipiente aberto, a pressão absoluta soma a pressão "
                "atmosférica à coluna líquida (P_abs = P_atm + rho*g*h), nunca apenas rho*g*h."
            ),
        }

    if any(k in contexto for k in ("pilha", "corrosao", "anodo", "catodo", "eletroquim", "galvanic")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Química P0 (Pilha Galvânica & Corrosão de Armaduras)",
            "saida_simulada_ia": (
                "\"Dados E°(Zn²⁺/Zn) = -0,76 V e E°(Fe²⁺/Fe) = -0,44 V, o ferro oxida como ânodo de sacrifício "
                "e a ddp vale ΔE° = -0,76 - (-0,44) = -0,32 V, gerando pilha espontânea.\""
            ),
            "pergunta_comando": (
                "A IA inverteu o ânodo e obteve ΔE° negativo para uma pilha espontânea. "
                "Qual erro eletroquímico ela cometeu e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "zinco", "anodo", "catodo", "oxid", "reducao", "maior", "menor", "positivo", "0,32", "0.32",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: na pilha espontânea (ΔE° > 0), o metal de menor E° (Zn, -0,76 V) é o ânodo que oxida, "
                "e o de maior E° (Fe, -0,44 V) é o cátodo que reduz: ΔE° = E°_catodo - E°_anodo = +0,32 V."
            ),
        }

    if any(k in contexto for k in ("escala", "terraplenagem", "k^2", "k^3", "cartograf", "planta 1:")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Matemática P0 (Escala Linear 1:k vs. k² e k³)",
            "saida_simulada_ia": (
                "\"Em uma planta na escala 1:100, se a área de um lote no desenho mede 10 cm², "
                "basta multiplicar por 100 para achar a área real: 10 * 100 = 1.000 cm².\""
            ),
            "pergunta_comando": (
                "A IA aplicou escala linear 1:k diretamente sobre uma área bidimensional. "
                "Qual erro dimensional ela cometeu e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "k2", "k^2", "quadrado", "10000", "area", "volume", "cubo", "k3", "dimensional",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: comprimentos escalam por k, mas áreas escalam por k² (100² = 10.000 -> 100.000 cm² = 10 m²) "
                "e volumes escalam por k³."
            ),
        }

    if any(k in contexto for k in ("fundac", "sapata", "estaca", "nbr 6122", "recalque", "spt")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Fundações & Capacidade de Carga (NBR 6122)",
            "saida_simulada_ia": (
                "\"Como a tensão de ruptura do solo sob a sapata deu 600 kPa pela fórmula de Terzaghi, "
                "podemos dimensionar a sapata trabalhando diretamente a 580 kPa sem fator de segurança nem "
                "verificação de recalque diferencial, pois ainda está abaixo da ruptura.\""
            ),
            "pergunta_comando": (
                "A IA usou quase 100% da tensão de ruptura sem fator de segurança nem controle de recalque. "
                "Qual erro normativo/físico ela cometeu e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "seguranca", "fs", "admissivel", "6122", "recalque", "diferencial", "ruptura", "els", "elu", "sapata", "solo",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: pela ABNT NBR 6122, a tensão admissível exige aplicação de fator de segurança "
                "global (FS >= 3 em fundações rasas) ou fatores parciais no ELU, além da verificação obrigatória de "
                "recalques totais e diferenciais (ELS) para evitar fissuração na superestrutura."
            ),
        }

    if any(k in contexto for k in ("metalic", "aco", "nbr 8800", "esbeltez", "perfil", "solda", "parafuso")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Estruturas Metálicas (NBR 8800)",
            "saida_simulada_ia": (
                "\"Para um pilar metálico comprimido de aço ASTM A36 (fy = 250 MPa), basta multiplicar a área "
                "bruta Ag por fy para achar a força resistente, independentemente do índice de esbeltez lambda = K*L/r, "
                "pois o aço sempre escoa antes de flambar.\""
            ),
            "pergunta_comando": (
                "A IA ignorou o índice de esbeltez lambda = K*L/r em um pilar metálico comprimido. "
                "Qual fenômeno e norma ela violou e qual comando corretivo você envia?"
            ),
            "palavras_chave_auditoria": [
                "esbeltez", "lambda", "flambagem", "8800", "k*l/r", "chi", "reducao", "instabilidade", "compressao", "elastica",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: pela ABNT NBR 8800, barras metálicas comprimidas sofrem instabilidade "
                "(flambagem global e local) governada por lambda = K*L/r, aplicando o fator de redução chi <= 1 "
                "sobre Ag*fy; quanto maior a esbeltez, muito menor a resistência real."
            ),
        }

    if any(k in contexto for k in ("orcamento", "bdi", "cpm", "planejamento", "curva abc", "cronograma", "custo")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Planejamento & Orçamento de Obras (BDI / CPM)",
            "saida_simulada_ia": (
                "\"Para fechar o preço de venda da obra, some apenas o custo direto de materiais e mão de obra, "
                "ignorando o BDI. E se uma atividade com 15 dias de folga atrasar 3 dias, a data final da obra "
                "também atrasa 3 dias automaticamente.\""
            ),
            "pergunta_comando": (
                "A IA ignorou o BDI no preço de venda e confundiu folga com caminho crítico (CPM). "
                "Quais erros conceituais ela cometeu e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "bdi", "indireto", "imposto", "lucro", "critico", "cpm", "folga", "prazo", "preco", "venda", "administracao",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: o Preço de Venda exige PV = Custo Direto * (1 + BDI) contemplando administração "
                "central, riscos, tributos e margem; no CPM, apenas atrasos em atividades do Caminho Crítico (folga = 0) "
                "impactam imediatamente o prazo final da obra."
            ),
        }

    if any(k in contexto for k in ("concreto", "nbr 6118", "flexao", "dominio", "armadura", "viga", "pilar")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Concreto Armado (NBR 6118)",
            "saida_simulada_ia": (
                "\"Para aumentar a segurança desta viga de concreto armado, basta colocar o máximo de aço CA-50 "
                "possível na face tracionada (x/d = 0,72, Domínio 4). Como o aço resiste muito mais que o concreto, "
                "superarmar garante maior margem contra o colapso.\""
            ),
            "pergunta_comando": (
                "A IA sugeriu superarmar a viga no Domínio 4. Qual falha física/normativa ela cometeu e qual "
                "comando corretivo você envia para obrigá-la a respeitar a NBR 6118?"
            ),
            "palavras_chave_auditoria": [
                "fragil", "ductil", "dominio", "6118", "0,45", "0.45", "esmagamento", "concreto", "aviso", "x/d", "aco",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: no Domínio 4 (x/d > 0,628) ocorre ruptura FRÁGIL por esmagamento do concreto "
                "antes do escoamento do aço (sem fissuração de aviso). A ABNT NBR 6118 limita x/d <= 0,45 para concretos "
                "até C50 (Domínios 2/3 — ruptura dúctil) ou exige aumento de seção / armadura dupla."
            ),
        }

    if any(k in contexto for k in ("solo", "geotec", "terzaghi", "cisalhamento", "mohr", "empuxo", "fundac", "talude")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Mecânica dos Solos & Geotecnia",
            "saida_simulada_ia": (
                "\"Como o solo abaixo do nível d'água está saturado e pesado, sua resistência ao cisalhamento "
                "cresce porque usamos a tensão total sigma = gamma_sat * z diretamente em tau = c' + sigma * tan(phi'). "
                "Logo, a subida do lençol freático aumenta a segurança do talude.\""
            ),
            "pergunta_comando": (
                "A IA usou tensão total em solo saturado e concluiu que água aumenta a segurança. "
                "Qual erro físico ela cometeu e qual comando corretivo você dá a ela?"
            ),
            "palavras_chave_auditoria": [
                "efetiva", "poropressao", "terzaghi", "agua", "u", "reduz", "diminui", "atrito", "sigma", "subpressao", "lencol",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: pelo Princípio das Tensões Efetivas de Terzaghi (sigma' = sigma - u), "
                "a água nos poros não resiste a cisalhamento e reduz o contato intergranular. A subida do lençol "
                "eleva a poropressão u, derruba sigma' e reduz perigosamente a resistência do talude."
            ),
        }

    if any(k in contexto for k in ("hidraul", "hidrol", "bernoulli", "vazao", "adutora", "manning", "perda de carga", "reynolds")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Hidráulica & Perda de Carga",
            "saida_simulada_ia": (
                "\"Para dimensionar esta adutora longa de 1.200 m, aplicamos a Equação de Bernoulli ideal entre "
                "o reservatório e o ponto de entrega, mantendo a energia total constante. Se reduzirmos o diâmetro "
                "pela metade, a perda apenas dobra e economizamos tubulação.\""
            ),
            "pergunta_comando": (
                "A IA aplicou Bernoulli ideal em adutora longa e assumiu perda linear com o diâmetro. "
                "Qual hipótese física ela violou e qual comando corretivo você envia?"
            ),
            "palavras_chave_auditoria": [
                "perda", "carga", "hf", "darcy", "hazen", "diametro", "d5", "d^5", "atrito", "viscosidade", "32", "energia",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: em escoamento real em condutos longos, Bernoulli exige o termo de perda "
                "de carga distribuída (hf, Darcy-Weisbach/Hazen-Williams) + localizadas. Além disso, hf varia "
                "inversamente com D^5 (reduzir D pela metade multiplica a perda por ~32x, não 2x)."
            ),
        }

    if any(k in contexto for k in ("resist", "flambagem", "euler", "flecha", "inercia", "momento", "esforco", "hiper", "estrut")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Resistência dos Materiais & Estruturas",
            "saida_simulada_ia": (
                "\"Substituindo diretamente P = 120 kN, E = 200 GPa, I = 8000 cm^4 e L = 4 m na fórmula sem "
                "converter unidades, obtemos o resultado direto. E se o comprimento de flambagem dobrar, a carga "
                "crítica de Euler cai apenas pela metade.\""
            ),
            "pergunta_comando": (
                "A IA misturou kN, GPa, cm^4 e m e afirmou que dobrar Le reduz Pcr pela metade. "
                "Qual erro dimensional e físico ela cometeu e qual comando corretivo você envia?"
            ),
            "palavras_chave_auditoria": [
                "unidade", "si", "converter", "cm", "mpa", "gpa", "kn", "quadrado", "le^2", "l^2", "4x", "quatro", "fator", "10^3",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: misturar kN, GPa, cm^4 e m gera erro catastrófico de ordem de grandeza "
                "(exige homogeneização completa no SI antes de calcular). Além disso, em Euler (Pcr = pi^2*E*I / Le^2), "
                "dobrar Le reduz a carga crítica para 1/4 (fator 4x, não metade)."
            ),
        }

    if any(k in contexto for k in ("materiais", "slump", "cimento", "traco", "betoneira", "obra", "cura", "agregado")):
        return {
            "funcao": "A1",
            "titulo_cenario": "Auditoria de IA · Materiais & Controle Tecnológico em Obra",
            "saida_simulada_ia": (
                "\"Como o concreto chegou no canteiro com slump um pouco baixo para bombeamento, basta adicionar "
                "60 litros de água livre no caminhão betoneira até ficar mais fluido. Isso melhora a trabalhabilidade "
                "sem afetar o fck aos 28 dias.\""
            ),
            "pergunta_comando": (
                "A IA sugeriu adicionar água livre na betoneira para subir o slump. "
                "Qual lei dos materiais ela violou e qual comando corretivo você dá?"
            ),
            "palavras_chave_auditoria": [
                "a/c", "agua", "cimento", "fck", "resistencia", "porosidade", "aditivo", "superplastificante", "abrams", "nbr",
            ],
            "gabarito_auditoria": (
                "Auditoria confirmada: pela Lei de Abrams, aumentar a relação água/cimento (a/c) eleva a porosidade "
                "capilar e derruba drasticamente o fck e a durabilidade. Em obra, corrige-se slump com aditivo "
                "plastificante/superplastificante especificado pela concreteira (ABNT NBR 7212), nunca água livre."
            ),
        }

    eq_txt = f" ({formula_ref})" if formula_ref else ""
    return {
        "funcao": "A1",
        "titulo_cenario": f"Auditoria de IA · Premissas & Unidades SI ({disciplina_nome})",
        "saida_simulada_ia": (
            f"\"Para resolver '{titulo}' rapidamente, basta substituir os números do enunciado direto na equação"
            f"{eq_txt} ignorando conversões de unidades e condições de contorno, pois o resultado numérico já sai pronto.\""
        ),
        "pergunta_comando": (
            "A IA pulou condições de contorno, unidades SI e plausibilidade física. "
            "Qual omissão crítica você identificou e qual comando corretivo soberano você envia para ela?"
        ),
        "palavras_chave_auditoria": [
            "unidade", "si", "contorno", "premissa", "hipotese", "grandeza", "norma", "nbr", "converter", "fisic", "verificar",
        ],
        "gabarito_auditoria": (
            "Auditoria confirmada: substituir números sem explicitar condições de contorno, homogeneizar unidades "
            "no SI e checar ordem de grandeza física produz respostas matematicamente plausíveis na aparência, "
            "mas perigosas em prova e em obra."
        ),
    }


# ==============================================================================
# 4. VERIFICADORES DETERMINÍSTICOS DO VETOR FET (FOCO · ENGAJAMENTO · TRANSFERÊNCIA)
# ==============================================================================

def verificar_foco_objetivo(dados_foco: Dict[str, Any]) -> Dict[str, Any]:
    """
    Valida o Contrato de Foco & Objetivo (Zimmerman) na abertura do estudo/tarefa/timer.
    Exige `proposito` explícito em PROPOSITOS_INTENCAO_VALIDOS.
    """
    proposito = str((dados_foco or {}).get("proposito") or "").strip().lower()
    meta = str((dados_foco or {}).get("meta_especifica") or "").strip()

    if proposito not in PROPOSITOS_INTENCAO_VALIDOS:
        return {
            "aprovado": False,
            "proposito": proposito,
            "meta_especifica": meta,
            "score": 0,
            "motivo_pedagogico": "foco_objetivo_ausente",
            "feedback_socratico": "Defina sua finalidade de estudo antes de abrir o material.",
            "contra_pergunta_socratica": (
                "Para calibrar a lente PRISMA: você está estudando este tema para Prova, "
                "Lista de Cálculo, Dúvida de Aula ou Canteiro de Obra?"
            ),
        }

    score = 100 if meta else 85
    return {
        "aprovado": True,
        "proposito": proposito,
        "proposito_rotulo": PROPOSITOS_INTENCAO_VALIDOS[proposito],
        "meta_especifica": meta,
        "score": score,
        "motivo_pedagogico": "ok",
        "feedback_socratico": (
            f"Foco & Objetivo firmados: {PROPOSITOS_INTENCAO_VALIDOS[proposito]}."
            + (f" Meta: {METAS_FOCO_VALIDAS.get(meta, meta)}." if meta else "")
        ),
        "contra_pergunta_socratica": "",
    }


def _tem_baixa_entropia_ou_ruido(texto_limpo: str) -> bool:
    """Detecta teclado aleatório, caracteres repetidos ('aaaaaaaaaaaa') ou sequências vazias."""
    norm = _normalizar_ascii(texto_limpo).strip()
    if not norm:
        return True
    if norm in RESPOSTAS_EVASIVAS_EXATAS:
        return True

    sem_espacos = re.sub(r"\s+", "", norm)
    if len(sem_espacos) < 10:
        return True

    # Menos de 5 caracteres únicos (ex.: 'aaaaaaaaaaaa', 'abababababab', '111122221111')
    if len(set(sem_espacos)) < 5:
        return True

    # Repetição excessiva de um único caractere (> 45% da string)
    freq_max = max(sem_espacos.count(c) for c in set(sem_espacos))
    if freq_max / max(1, len(sem_espacos)) > 0.45:
        return True

    # Sequências puramente numéricas sem contexto textual (ex.: '123456789012')
    if re.fullmatch(r"[0-9.,\-+/]+", sem_espacos):
        return True

    # Teclado corrido sem vogais ou sem palavras reais (>= 2 palavras)
    palavras = _palavras_reais(norm)
    if len(palavras) < 2:
        return True
    if all(p in {"ok", "nao", "sim", "sei", "la", "nada", "teste", "bla"} for p in palavras):
        return True

    return False


def verificar_engajamento_construtivo(
    texto_aluno: str,
    pergunta_contexto: Optional[Dict[str, Any]] = None,
    tempo_reflexao_seg: float = 10.0,
) -> Dict[str, Any]:
    """
    Valida Engajamento Construtivo real (ICAP / Chi):
    1. Anti-ruído / anti-teclado aleatório / anti-evasão
    2. Latência mínima anti-impulsividade (< 4.0s com texto curto < 35 chars)
    3. Aderência semântica específica da etapa ('input'/'leitura', 'elaboracao'/'modelagem', 'saida'/'verificacao'/'output_estacao')
    4. Quando 'exigir_gates' é True na Etapa 3, exige os 3 gates pré-saída marcados
    """
    ctx = pergunta_contexto or {}
    etapa_raw = str(ctx.get("etapa") or "input").strip().lower()
    etapa = {"leitura": "input", "modelagem": "elaboracao", "verificacao": "saida"}.get(etapa_raw, etapa_raw)
    texto_limpo = str(texto_aluno or "").strip()
    norm = _normalizar_ascii(texto_limpo)
    palavras = _palavras_reais(texto_limpo)
    palavras_set = set(palavras)

    # 1. Anti-ruído / anti-evasão / comprimento mínimo
    if len(texto_limpo) < 12 or _tem_baixa_entropia_ou_ruido(texto_limpo):
        return {
            "aprovado": False,
            "status": "engajamento_insuficiente",
            "score_engajamento": 0,
            "evidencias_detectadas": [],
            "motivo_pedagogico": "ruido_ou_evasao",
            "feedback_socratico": "Ainda não há um raciocínio estruturado para comparar com a fonte.",
            "contra_pergunta_socratica": (
                "Em vez de pular ou escrever apenas palavras soltas, tente responder em 1 frase completa: "
                "qual grandeza física ou relação você enxerga neste problema?"
            ),
        }

    # 2. Latência mínima anti-impulsividade
    try:
        tempo_s = float(tempo_reflexao_seg)
    except (TypeError, ValueError):
        tempo_s = 10.0
    if tempo_s < 4.0 and len(texto_limpo) < 35:
        return {
            "aprovado": False,
            "status": "engajamento_insuficiente",
            "score_engajamento": 25,
            "evidencias_detectadas": [],
            "motivo_pedagogico": "impulsividade",
            "feedback_socratico": "Alerta gentil de impulsividade: resposta enviada em menos de 4 segundos.",
            "contra_pergunta_socratica": (
                "Você respondeu em menos de 4 segundos. Respire, observe os dados e unidades com calma "
                "e complete sua justificativa em mais alguns detalhes antes de avançar."
            ),
        }

    # 2b. Trava Anti-Chute (A..E) e Trava Socrática Redação ENEM (RN-015 / IMP-016)
    if bool(ctx.get("modo_vestibular_alternativas")):
        v_chute = verificar_trava_antichute(texto_limpo, ctx)
        if not v_chute.get("aprovado"):
            return v_chute

    if bool(ctx.get("modo_redacao_enem")):
        return verificar_trava_socratica_redacao(
            texto_limpo,
            etapa=etapa,
            checks_pre_saida=ctx.get("checks_pre_saida"),
            exigir_gates=bool(ctx.get("exigir_gates", True)),
        )

    # Evidências gerais detectadas
    termos_alvo = [_normalizar_ascii(t) for t in (ctx.get("termos_alvo") or []) if len(str(t)) >= 3]
    unidades_hit = [m.group(0).strip() for m in UNIDADES_ENGENHARIA_RE.finditer(texto_limpo)]
    termos_material_hit = [t for t in termos_alvo if t in norm]
    termos_eng_hit = sorted(palavras_set.intersection(TERMOS_INPUT_ENGENHARIA))
    causais_hit = sorted(palavras_set.intersection(CONECTORES_CAUSAIS_ELABORACAO))

    evidencias: List[str] = []
    if termos_material_hit:
        evidencias.append(f"termos do material ({', '.join(termos_material_hit[:3])})")
    if unidades_hit:
        evidencias.append(f"unidades/símbolos ({', '.join(dict.fromkeys(unidades_hit[:3]))})")
    if termos_eng_hit:
        evidencias.append(f"vocabulário técnico ({', '.join(termos_eng_hit[:3])})")
    if causais_hit:
        evidencias.append(f"relação causal/comparativa ({', '.join(causais_hit[:3])})")

    # 3. Aderência específica da etapa
    if etapa == "input":
        tem_aderencia_input = bool(termos_material_hit or unidades_hit or termos_eng_hit)
        if not tem_aderencia_input:
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 35,
                "evidencias_detectadas": evidencias,
                "motivo_pedagogico": "input_sem_grandezas",
                "feedback_socratico": "Seu texto ainda não citou grandezas, unidades ou dados concretos do material.",
                "contra_pergunta_socratica": (
                    "Para completar a Leitura & Dados com precisão: cite pelo menos uma grandeza física, "
                    "condição de contorno ou unidade SI (ex.: kN, m, kPa, MPa, tensão, carga) presente no material."
                ),
            }
        score = min(100, 68 + len(termos_material_hit) * 8 + len(unidades_hit) * 8 + (10 if len(palavras) >= 8 else 0))

    elif etapa == "elaboracao":
        if not causais_hit:
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 40,
                "evidencias_detectadas": evidencias,
                "motivo_pedagogico": "elaboracao_sem_relacao_causal",
                "feedback_socratico": "Na Modelagem Física precisamos explicitar a relação de causa e efeito, não apenas listar nomes.",
                "contra_pergunta_socratica": (
                    "Complete usando uma relação causal (ex.: 'aumenta porque...', 'diminui no denominador...', "
                    "'rompe quando...'): o que muda fisicamente se a variável crítica variar?"
                ),
            }
        score = min(100, 70 + len(causais_hit) * 8 + len(termos_eng_hit) * 5 + (8 if len(palavras) >= 10 else 0))

    else:  # 'saida' ou 'output_estacao'
        exigir_gates = bool(ctx.get("exigir_gates", True))
        checks = ctx.get("checks_pre_saida")
        if exigir_gates:
            if not isinstance(checks, list) or len(checks) < 3 or not all(bool(c) for c in checks[:3]):
                return {
                    "aprovado": False,
                    "status": "engajamento_insuficiente",
                    "score_engajamento": 45,
                    "evidencias_detectadas": evidencias,
                    "motivo_pedagogico": "gates_pre_saida_pendentes",
                    "feedback_socratico": "Trava Pré-Cálculo PRISMA ativa: confirme os 3 gates de auditoria antes de comparar com o referencial.",
                    "contra_pergunta_socratica": (
                        "Antes de destravar o referencial: você conferiu (1) dados/contorno, (2) unidades no SI "
                        "e (3) ordem de grandeza física? Marque os 3 itens de verificação após checar seu rascunho."
                    ),
                }

        tem_substancia_output = bool(
            (unidades_hit or termos_eng_hit or termos_material_hit or causais_hit)
            and len(palavras) >= 4
        )
        if not tem_substancia_output:
            return {
                "aprovado": False,
                "status": "engajamento_insuficiente",
                "score_engajamento": 40,
                "evidencias_detectadas": evidencias,
                "motivo_pedagogico": "output_sem_justificativa_tecnica",
                "feedback_socratico": "Seu rascunho de verificação ainda está muito vago para um memorial técnico.",
                "contra_pergunta_socratica": (
                    "Escreva como se explicasse a outro engenheiro: inclua pelo menos a grandeza/unidade "
                    "e a justificativa física ('porque...', 'aumenta/diminui...', 'em obra...')."
                ),
            }
        score = min(
            100,
            72 + len(causais_hit) * 6 + len(unidades_hit) * 7 + len(termos_eng_hit) * 4 + (8 if len(palavras) >= 12 else 0),
        )

    return {
        "aprovado": True,
        "status": "engajamento_aprovado",
        "score_engajamento": int(score),
        "evidencias_detectadas": evidencias,
        "motivo_pedagogico": "ok",
        "feedback_socratico": (
            "Engajamento Construtivo verificado: você articulou "
            + (", ".join(evidencias[:3]) if evidencias else "raciocínio estruturado")
            + "."
        ),
        "contra_pergunta_socratica": "",
    }


def verificar_transferencia_invariante(
    texto_ponte: str,
    disciplina_atual: str = "",
    termos_estudo: Optional[List[str]] = None,
    texto_exemplo: str = "",
) -> Dict[str, Any]:
    """
    Valida uma Conexão Interdisciplinar / Transferência de Invariantes (Perkins & Salomon — FET):
    Exige simultaneamente:
    1. Mínimo de 8 palavras reais e não ser cópia literal (>80% overlap) de texto_exemplo
    2. Invariante / mecanismo causal (conector explicativo/estrutural)
    3. Alvo de transferência além do estímulo imediato (outra disciplina/domínio ou situação concreta de campo)
    """
    texto_limpo = str(texto_ponte or "").strip()
    palavras = _palavras_reais(texto_limpo)
    palavras_set = set(palavras)
    norm = _normalizar_ascii(texto_limpo)

    if len(palavras) < 8 or _tem_baixa_entropia_ou_ruido(texto_limpo):
        return {
            "aprovado": False,
            "status": "transferencia_insuficiente",
            "score_transferencia": 0,
            "alvo_detectado": "",
            "invariante_detectado": False,
            "feedback_socratico": "Uma Conexão Interdisciplinar precisa ter ao menos 8 palavras explicando princípio e aplicação.",
            "contra_pergunta_socratica": (
                "Em 1 ou 2 frases: qual princípio físico deste estudo se conserva e em qual outra disciplina "
                "ou situação real de canteiro de obras ele volta a decidir a segurança?"
            ),
        }

    # Bloqueia cópia literal (>80% overlap) do exemplo do sistema
    if texto_exemplo:
        palavras_ex = set(_palavras_reais(texto_exemplo))
        if palavras_ex:
            overlap = len(palavras_set.intersection(palavras_ex)) / max(1, len(palavras_set))
            if overlap > 0.80:
                return {
                    "aprovado": False,
                    "status": "copia_exemplo",
                    "score_transferencia": 15,
                    "alvo_detectado": "",
                    "invariante_detectado": False,
                    "feedback_socratico": "Parece muito próximo do exemplo pronto — a transferência só gera resíduo cognitivo nas suas palavras.",
                    "contra_pergunta_socratica": (
                        "Reescreva com um exemplo seu (de outra matéria ou de uma obra que você já viu): "
                        "qual princípio se repete e por quê?"
                    ),
                }

    # Checa invariante / mecanismo causal
    invariante_hits = sorted(palavras_set.intersection(CONECTORES_CAUSAIS_ELABORACAO))
    tem_invariante = bool(invariante_hits)

    # Checa alvo de transferência (outra disciplina/domínio de campo)
    disc_norm = _normalizar_ascii(disciplina_atual)
    alvo_detectado = ""
    for nome_dominio, keywords in DOMINIOS_TRANSFERENCIA_ENGENHARIA:
        for kw in keywords:
            if kw in norm:
                if kw in disc_norm and len(kw) >= 4:
                    continue
                alvo_detectado = f"{nome_dominio} ({kw})"
                break
        if alvo_detectado:
            break

    if alvo_detectado and not tem_invariante:
        return {
            "aprovado": False,
            "status": "transferencia_parcial_sem_invariante",
            "score_transferencia": 55,
            "alvo_detectado": alvo_detectado,
            "invariante_detectado": False,
            "feedback_socratico": f"Excelente alvo de transferência ({alvo_detectado}), mas ainda falta explicar o princípio causal.",
            "contra_pergunta_socratica": (
                f"Excelente alvo de transferência ({alvo_detectado})! Para completar a Transferência de Invariantes, "
                "responda socraticamente: QUAL princípio físico ou matemático se repete nos dois casos e por quê?"
            ),
        }

    if tem_invariante and not alvo_detectado:
        return {
            "aprovado": False,
            "status": "transferencia_parcial_sem_alvo",
            "score_transferencia": 55,
            "alvo_detectado": "",
            "invariante_detectado": True,
            "feedback_socratico": "Você explicou bem o mecanismo físico interno, mas ainda ficou preso ao mesmo contexto.",
            "contra_pergunta_socratica": (
                "Você explicou bem o mecanismo interno! Agora dê o salto de Transferência: em qual OUTRA matéria "
                "da Engenharia Civil (ex.: Fundações, Barragens, Concreto, Pontes, Canteiro) esse mesmo mecanismo governa a segurança?"
            ),
        }

    if not tem_invariante and not alvo_detectado:
        return {
            "aprovado": False,
            "status": "transferencia_insuficiente",
            "score_transferencia": 25,
            "alvo_detectado": "",
            "invariante_detectado": False,
            "feedback_socratico": "Faltam os dois pilares da Transferência: o mecanismo físico ('por quê') e o novo contexto de aplicação.",
            "contra_pergunta_socratica": (
                "Conecte duas peças na mesma frase: (1) o princípio que se conserva ('porque...', 'aumenta/reduz...') "
                "e (2) onde ele reaparece em outra disciplina ou obra real (ex.: muro de arrimo, viga, barragem, fundação)."
            ),
        }

    score = min(100, 78 + len(invariante_hits) * 5 + (10 if len(palavras) >= 14 else 0))
    return {
        "aprovado": True,
        "status": "transferencia_aprovada",
        "score_transferencia": int(score),
        "alvo_detectado": alvo_detectado,
        "invariante_detectado": True,
        "feedback_socratico": (
            f"Transferência de Invariantes verificada! Você conectou o princípio físico ({', '.join(invariante_hits[:2])}) "
            f"ao domínio {alvo_detectado}."
        ),
        "contra_pergunta_socratica": "",
    }


# ==============================================================================
# 5. MOTOR MATEMÁTICO DE MATURIDADE, DOMÍNIO E SINALIZAÇÃO DE PROGRESSO
# ==============================================================================

def calcular_nivel_funcao(
    maturidade_pct: int,
    acertos_autonomos: int,
    transferivel: bool = False,
) -> int:
    """Mapeia (maturidade, autonomia, transferência) para nível 0..4."""
    m = max(0, min(100, int(maturidade_pct)))
    if m <= 0:
        return 0
    if m < 35:
        return 1  # Despertada
    if m < 65 or acertos_autonomos < 1:
        return 2  # Articulada (teto 2 sem autonomia comprovada)
    if m >= 85 and acertos_autonomos >= 2 and transferivel:
        return 4  # Transferível
    return 3  # Autônoma


def calcular_atualizacao_cognitiva(
    estado_atual: Dict[str, Any],
    modo_acao: str,
    transferivel: bool = False,
) -> Dict[str, Any]:
    """
    Fórmula matemática auditável de maturidade por função cognitiva (0..100):
    - 'autonomo': Δ = max(6, round(0.28 * (100 - M))), M_novo = min(100, M + Δ)
    - 'mediado':  se M < 92, Δ = max(4, round(0.18 * (92 - M))), M_novo = min(92, M + Δ)
    - 'gargalo':  M_novo = max(0, M - 3), ativa gargalo para armar SUPERACAO_GARGALO
    - 'remediacao': M_novo = min(92, M + 2)
    """
    m_antes = max(0, min(100, int(estado_atual.get("maturidade_pct", 0))))
    nivel_antes = int(estado_atual.get("nivel_atual", 0))
    autonomos = int(estado_atual.get("acertos_autonomos", 0))
    mediados = int(estado_atual.get("acertos_mediados", 0))
    gargalos_reg = int(estado_atual.get("gargalos_registrados", 0))
    gargalos_sup = int(estado_atual.get("gargalos_superados", 0))
    gargalo_ativo_antes = gargalos_reg > gargalos_sup

    modo = str(modo_acao or "mediado").strip().lower()
    superou_gargalo = False

    if modo == "autonomo":
        delta = max(6, round(0.28 * (100 - m_antes))) if m_antes < 100 else 0
        m_depois = min(100, m_antes + delta)
        autonomos += 1
        if gargalo_ativo_antes:
            gargalos_sup += 1
            superou_gargalo = True
    elif modo == "mediado":
        if m_antes < 92:
            delta = max(4, round(0.18 * (92 - m_antes)))
            m_depois = min(92, m_antes + delta)
        else:
            delta = 0
            m_depois = m_antes
        mediados += 1
    elif modo == "gargalo":
        m_depois = max(0, m_antes - 3)
        delta = m_depois - m_antes
        gargalos_reg += 1
    elif modo == "remediacao":
        m_depois = min(92, m_antes + 2)
        delta = m_depois - m_antes
    else:
        delta = 0
        m_depois = m_antes

    nivel_depois = calcular_nivel_funcao(m_depois, autonomos, transferivel=transferivel)

    return {
        "maturidade_antes": m_antes,
        "maturidade_pct": m_depois,
        "delta": m_depois - m_antes,
        "nivel_anterior": nivel_antes,
        "nivel_atual": nivel_depois,
        "subiu_nivel": nivel_depois > nivel_antes,
        "superou_gargalo": superou_gargalo,
        "acertos_autonomos": autonomos,
        "acertos_mediados": mediados,
        "gargalos_registrados": gargalos_reg,
        "gargalos_superados": gargalos_sup,
    }


def calcular_dominio_estudo_prisma(
    fet_scores: Dict[str, Any],
    estacoes: List[Dict[str, Any]],
) -> int:
    """
    Fórmula corrigida de Domínio do Estudo:
    Domínio(%) = round(0.20 * S_Leitura + 0.25 * S_Modelagem_Transf + 0.55 * ((S_Q1 + S_Q2 + S_Q3) / 3))
    Estações não respondidas entram com 0 no denominador fixo 3!
    """
    s_input = max(0, min(100, int(fet_scores.get("input", fet_scores.get("leitura", 0)) or 0)))
    s_elab = max(0, min(100, int(fet_scores.get("elaboracao", fet_scores.get("modelagem", 0)) or 0)))
    s_transf = max(0, min(100, int(fet_scores.get("transferencia", 0) or 0)))
    if s_elab > 0 and s_transf > 0:
        s_elab_transf = round((s_elab + s_transf) / 2.0)
    else:
        s_elab_transf = round(max(s_elab, s_transf) * 0.5)

    notas_fixas = [0, 0, 0]
    for est in estacoes or []:
        try:
            idx = int(est.get("estacao_idx", -1))
            if 0 <= idx <= 2:
                notas_fixas[idx] = max(0, min(100, int(est.get("avaliacao_aluno", 0) or 0)))
        except (TypeError, ValueError):
            continue

    media_output = sum(notas_fixas) / 3.0
    dominio = round(0.20 * s_input + 0.25 * s_elab_transf + 0.55 * media_output)
    return max(0, min(100, int(dominio)))


# ==============================================================================
# 6. PONTE COM O PROFESSOR E MICRO-MEDIAÇÃO PARA FÉRIAS / CRONOGRAMA / TIMER
# ==============================================================================

_ROTULOS_PERIODO_PONTE: Dict[str, str] = {
    "P0": "Vestibular (P0)",
    "P1": "1º Semestre (P1)",
    "P2": "2º Semestre (P2)",
    "P3": "3º Semestre (P3)",
    "P4": "4º Semestre (P4)",
    "P5": "5º Semestre (P5)",
    "P6": "6º Semestre (P6)",
    "P7": "7º Semestre (P7)",
    "P8": "8º Semestre (P8)",
    "P9": "9º Semestre (P9)",
    "P10": "10º Semestre (P10)",
    "ELETIVA": "Optativas / Eletivas",
    "TODOS": "Todas as Etapas",
}


def _montar_bloco_identificacao_aluno(
    perfil_aluno: Optional[Dict[str, str]],
    disciplina_nome: str,
) -> str:
    p = perfil_aluno if isinstance(perfil_aluno, dict) else {}
    nome = str(p.get("nome_aluno") or "").strip()
    ra_turma = str(p.get("ra_turma_aluno") or "").strip()
    inst = str(p.get("instituicao_aluno") or "").strip()
    unid = str(p.get("unidade_aluno") or "").strip()
    per_cod = str(p.get("periodo_ativo") or "P5").strip().upper()
    per_label = _ROTULOS_PERIODO_PONTE.get(per_cod, per_cod or "P5")
    email = str(p.get("email_aluno") or "").strip()
    disc = str(disciplina_nome or "Engenharia Civil").strip()

    linhas_id = ["Identificação Acadêmica do(a) Estudante:"]
    linha_nome = f"   Estudante: {nome}" if nome else "   Estudante: (Nome não preenchido no Perfil)"
    if ra_turma:
        linha_nome += f" | RA / Turma: {ra_turma}"
    linhas_id.append(linha_nome)

    partes_ies = [x for x in (inst, unid) if x]
    if partes_ies:
        linhas_id.append(f"   Instituição / Unidade: {' — '.join(partes_ies)}")
    linhas_id.append(f"   Semestre / Etapa: {per_label} | Disciplina: {disc}")
    if email:
        linhas_id.append(f"   E-mail de contato: {email}")
    return "\n".join(linhas_id)


def _montar_bloco_convite_docente(portal_url: str = "") -> str:
    url_limpa = str(portal_url or "").strip()
    linha_1 = (
        "Nota institucional: protocolo estruturado no Prancheta Civil (Método PRISMA) — ferramenta "
        "gratuita e não-comercial de estudo ativo para Engenharia que exige unidades SI, hipótese física "
        "e verificação antes da dúvida, sem entregar gabarito pronto."
    )
    if url_limpa:
        linha_2 = (
            f"Convite ao(à) docente: conheça a proposta pedagógica e compartilhe com outras turmas em {url_limpa}"
        )
    else:
        linha_2 = (
            "Convite ao(à) docente: ferramenta aberta a professores e turmas de Engenharia Civil "
            "(página pública institucional de boas-vindas em publicação)."
        )
    return f"{linha_1}\n{linha_2}"


def gerar_ponte_professor(
    resumo: Dict[str, Any],
    estacoes: List[Dict[str, Any]],
    perfil_prisma: Optional[Dict[str, Any]] = None,
    perfil_aluno: Optional[Dict[str, str]] = None,
    portal_url: str = "",
) -> Dict[str, Any]:
    """
    Gera um Protocolo de Ponte com o Professor estruturado para o aluno levar
    ao professor, monitor ou colega de turma — valorizando o diálogo humano real.
    """
    titulo = str(resumo.get("titulo") or "Estudo de Engenharia Civil").strip()
    disciplina = str(resumo.get("disciplina_nome") or "Engenharia Civil").strip()
    professor_nome = str(
        resumo.get("disciplina_professor_nome") or resumo.get("professor_nome") or ""
    ).strip()
    professor_email = str(
        resumo.get("disciplina_professor_email") or resumo.get("professor_email") or ""
    ).strip()
    proposito = PROPOSITOS_INTENCAO_VALIDOS.get(
        str(resumo.get("intencao_proposito") or ""), "Aprofundamento Técnico"
    )
    resp_input = str(resumo.get("resposta_input_aluno") or resumo.get("hipotese_inicial") or "").strip()
    resp_elab = str(resumo.get("resposta_elaboracao_aluno") or "").strip()
    ponte = str(resumo.get("ponte_aluno") or "").strip()
    saudacao_prof = f"Prof(a). {professor_nome}" if professor_nome else "Professor(a)"

    gargalos = [e for e in (estacoes or []) if str(e.get("fase_gargalo") or "").strip()]
    if gargalos:
        g0 = gargalos[0]
        fase_g = FASES_PRISMA_LABEL.get(str(g0.get("fase_gargalo")), str(g0.get("fase_gargalo")))
        pergunta_prof = (
            f"{saudacao_prof}, ao resolver a Estação {int(g0.get('estacao_idx', 0)) + 1} de '{titulo}', encontrei um impasse "
            f"na etapa de {fase_g} (função {g0.get('funcao_cognitiva', 'E1')}). "
            f"Pelo meu raciocínio: \"{(g0.get('rascunho_aluno') or 'ainda em construção')[:180]}\". "
            f"Qual critério físico ou normativo devo usar aqui para destravar esse ponto com segurança?"
        )
    else:
        pergunta_prof = (
            f"{saudacao_prof}, estudei '{titulo}' ({disciplina}) pelo roteiro PRISMA e conectei o princípio a "
            f"\"{(ponte or 'outra aplicação de obra')[:160]}\". Em casos reais de projeto/canteiro, "
            f"qual hipótese simplificadora desse modelo costuma falhar primeiro e merece mais atenção?"
        )

    assunto = f"[Ponte com o Professor · PRISMA] Dúvida estruturada — {disciplina}: {titulo}"
    linhas_base = [
        f"PROTOCOLO DE PONTE COM O PROFESSOR (PRISMA) — {disciplina}",
        f"Tema: {titulo}",
    ]
    if professor_nome or professor_email:
        dest_txt = " · ".join(p for p in (professor_nome, professor_email) if p)
        linhas_base.append(f"Docente da disciplina: {dest_txt}")
    linhas_base.extend(
        [
            f"Finalidade do estudo: {proposito} | Domínio atual: {resumo.get('dominio_pct', 0)}%",
            "",
            "1. O que já levantei na Etapa 1 (Leitura & Dados / hipótese inicial):",
            f"   {resp_input or '(Ainda não preenchido — complete a Etapa 1 antes de enviar)'}",
            "",
            "2. Minha análise na Etapa 2 (Modelagem Física / sensibilidade):",
            f"   {resp_elab or '(Ainda em modelagem)'}",
            "",
            "3. Minha Conexão Interdisciplinar (Transferência FET para obra/outras matérias):",
            f"   {ponte or '(Ainda não construída)'}",
        ]
    )
    bloco_base = "\n".join(linhas_base)
    rotulo_pergunta = "4. Pergunta Socrática Calibrada para o Professor / Monitor / Colega:"
    bloco_identificacao = _montar_bloco_identificacao_aluno(perfil_aluno, disciplina)
    bloco_convite = _montar_bloco_convite_docente(portal_url)

    partes_texto = [
        bloco_base,
        f"{rotulo_pergunta}\n   {pergunta_prof}",
        f"---\n{bloco_identificacao}",
        bloco_convite,
    ]
    texto_formatado = "\n\n".join(partes_texto)
    texto_whatsapp = (
        f"*Ponte com o Professor (PRISMA)* — {disciplina}\n"
        f"*Tema:* {titulo}\n\n"
        f"*O que já analisei:* {(resp_elab or resp_input or 'Em estudo')[:220]}\n\n"
        f"*Pergunta para discussão:*\n{pergunta_prof}\n\n"
        f"{bloco_identificacao}\n\n{bloco_convite}"
    )
    return {
        "disciplina_id": resumo.get("disciplina_id"),
        "disciplina_nome": disciplina,
        "assunto": assunto,
        "assunto_sugerido": assunto,
        "rotulo_pergunta": rotulo_pergunta,
        "bloco_base": bloco_base,
        "bloco_identificacao": bloco_identificacao,
        "bloco_convite": bloco_convite,
        "texto_formatado": texto_formatado,
        "texto_whatsapp": texto_whatsapp,
        "pergunta_calibrada": pergunta_prof,
        "professor_nome": professor_nome,
        "professor_email": professor_email,
    }


def gerar_ponte_professor_materia(
    disciplina: Dict[str, Any],
    perfil_aluno: Optional[Dict[str, str]] = None,
    portal_url: str = "",
) -> Dict[str, Any]:
    """
    Gera um protocolo enxuto de dúvida de aula para uma disciplina específica da aba Matérias,
    permitindo preparar e enviar mensagem ao docente mesmo sem um PDF ou foto de lousa aberta.
    """
    d = disciplina if isinstance(disciplina, dict) else {}
    disciplina_id = d.get("id")
    disciplina_nome = str(d.get("nome") or "Engenharia Civil").strip()
    semestre = str(d.get("semestre") or "Graduação").strip()
    periodo_cod = str(d.get("periodo_codigo") or "P5").strip().upper()
    eixo = str(d.get("eixo") or "Engenharia Civil").strip()
    pct_teoria = int(d.get("pct_teoria", 30) or 30)
    pct_calculo = int(d.get("pct_calculo", 100 - pct_teoria) or (100 - pct_teoria))
    horas = float(d.get("horas_estudadas", 0.0) or 0.0)
    prereqs = d.get("prerequisitos") if isinstance(d.get("prerequisitos"), list) else []
    professor_nome = str(d.get("professor_nome") or "").strip()
    professor_email = str(d.get("professor_email") or "").strip()
    saudacao_prof = f"Prof(a). {professor_nome}" if professor_nome else "Professor(a)"

    assunto_sugerido = f"[Ponte com o Professor · PRISMA] Dúvida de aula — {disciplina_nome} ({periodo_cod})"
    pergunta_prof = (
        f"{saudacao_prof}, estou revisando os conceitos e critérios de {disciplina_nome} ({semestre}, eixo {eixo}). "
        f"Poderia me orientar sobre a dúvida específica abaixo e indicar qual critério físico ou normativo devo priorizar?"
    )

    linhas_base = [
        f"PROTOCOLO DE PONTE COM O PROFESSOR (PRISMA) — {disciplina_nome}",
        f"Etapa / Semestre: {semestre} ({periodo_cod}) | Eixo: {eixo}",
    ]
    if professor_nome or professor_email:
        dest_txt = " · ".join(p for p in (professor_nome, professor_email) if p)
        linhas_base.append(f"Docente da disciplina: {dest_txt}")
    linhas_base.append(
        f"Balanço da disciplina: Teoria {pct_teoria}% · Cálculo {pct_calculo}% | Horas registradas: {horas:.1f}h"
    )
    if prereqs:
        linhas_base.append(f"Base de pré-requisitos: {', '.join(str(x) for x in prereqs[:5])}")
    linhas_base.extend(
        [
            "",
            "1. Contexto de aula / revisão na disciplina:",
            f"   Dúvida preparada na grade de {disciplina_nome} pelo protocolo socrático PRISMA.",
        ]
    )
    bloco_base = "\n".join(linhas_base)
    rotulo_pergunta = "2. Dúvida ou Pergunta Específica para o(a) Professor(a):"
    bloco_identificacao = _montar_bloco_identificacao_aluno(perfil_aluno, disciplina_nome)
    bloco_convite = _montar_bloco_convite_docente(portal_url)

    texto_formatado = "\n\n".join(
        [
            bloco_base,
            f"{rotulo_pergunta}\n   {pergunta_prof}",
            f"---\n{bloco_identificacao}",
            bloco_convite,
        ]
    )
    texto_whatsapp = (
        f"*Ponte com o Professor (PRISMA)* — {disciplina_nome} ({periodo_cod})\n\n"
        f"*Dúvida para discussão:*\n{pergunta_prof}\n\n"
        f"{bloco_identificacao}\n\n{bloco_convite}"
    )
    return {
        "disciplina_id": disciplina_id,
        "disciplina_nome": disciplina_nome,
        "professor_nome": professor_nome,
        "professor_email": professor_email,
        "assunto": assunto_sugerido,
        "assunto_sugerido": assunto_sugerido,
        "rotulo_pergunta": rotulo_pergunta,
        "bloco_base": bloco_base,
        "bloco_identificacao": bloco_identificacao,
        "bloco_convite": bloco_convite,
        "texto_formatado": texto_formatado,
        "texto_whatsapp": texto_whatsapp,
        "pergunta_calibrada": pergunta_prof,
    }


VERBOS_COMANDO_AGENTICO = {
    "recalcule", "corrija", "considere", "inclua", "verifique", "mantenha",
    "nao", "explique", "compare", "aplique", "substitua", "mostre",
    "justifique", "converta", "limite", "respeite", "refaca", "use",
    "adote", "calcule", "cheque", "revise", "especifique", "evite",
}


def verificar_orquestracao_agentica(
    texto_aluno: str,
    desafio_agentico: Optional[Dict[str, Any]] = None,
    tempo_reflexao_seg: float = 10.0,
) -> Dict[str, Any]:
    """
    Valida a Operação 13 (A1 — Orquestração Socrática Agêntica).
    Exige:
    1. Rejeição de evasivas, textos curtos (< 18 chars ou < 4 palavras), baixa entropia ou impulsividade (< 4s).
    2. Evidência A (Auditoria do Erro/Omissão): termo técnico/unidade/norma ligada à falha.
    3. Evidência B (Comando Corretivo Soberano): verbo diretivo de comando humano sobre a IA.
    """
    desafio = desafio_agentico or {}
    texto_limpo = str(texto_aluno or "").strip()
    norm = _normalizar_ascii(texto_limpo)
    palavras = _palavras_reais(texto_limpo)
    palavras_set = set(palavras)

    if len(texto_limpo) < 18 or len(palavras) < 4 or _tem_baixa_entropia_ou_ruido(texto_limpo):
        return {
            "aprovado": False,
            "status": "orquestracao_insuficiente",
            "score_agencia": 0,
            "motivo_pedagogico": "ruido_ou_curto",
            "feedback_socratico": "Seu comando ainda está curto ou genérico para corrigir a IA com soberania técnica.",
            "contra_pergunta_socratica": (
                "Escreva em 1 frase completa (mín. 4 palavras): qual premissa física, unidade SI ou norma "
                "a IA violou e qual ação corretiva você ordena que ela execute?"
            ),
            "gabarito_auditoria": "",
        }

    try:
        tempo_s = float(tempo_reflexao_seg)
    except (TypeError, ValueError):
        tempo_s = 10.0
    if tempo_s < 4.0:
        return {
            "aprovado": False,
            "status": "orquestracao_insuficiente",
            "score_agencia": 25,
            "motivo_pedagogico": "impulsividade",
            "feedback_socratico": "Alerta de impulsividade (< 4s): audite a saída simulada da IA com calma antes de comandar.",
            "contra_pergunta_socratica": (
                "Leia novamente a premissa escondida na resposta da IA: qual grandeza física ou limite normativo "
                "foi violado e como você comanda a correção?"
            ),
            "gabarito_auditoria": "",
        }

    chaves_aud = [_normalizar_ascii(k) for k in (desafio.get("palavras_chave_auditoria") or []) if len(str(k)) >= 1]
    aud_hits = [k for k in chaves_aud if (k in norm if len(k) > 2 else k in palavras_set)]
    unidades_hit = [m.group(0).strip() for m in UNIDADES_ENGENHARIA_RE.finditer(texto_limpo)]
    termos_eng_hit = sorted(palavras_set.intersection(TERMOS_INPUT_ENGENHARIA))
    tem_auditoria = bool(aud_hits or unidades_hit or termos_eng_hit)

    comandos_hit = sorted(palavras_set.intersection(VERBOS_COMANDO_AGENTICO))
    tem_comando = bool(comandos_hit)

    if not tem_auditoria:
        return {
            "aprovado": False,
            "status": "orquestracao_sem_auditoria",
            "score_agencia": 40,
            "motivo_pedagogico": "sem_auditoria_tecnica",
            "feedback_socratico": "Você deu uma instrução, mas ainda não apontou o erro físico, unidade SI ou norma violada pela IA.",
            "contra_pergunta_socratica": (
                "Qual fenômeno físico, grandeza SI ou critério normativo (ABNT NBR) a resposta simulada "
                "da IA omitiu ou violou?"
            ),
            "gabarito_auditoria": "",
        }

    if not tem_comando:
        return {
            "aprovado": False,
            "status": "orquestracao_sem_comando",
            "score_agencia": 55,
            "motivo_pedagogico": "sem_comando_soberano",
            "feedback_socratico": "Ótima detecção técnica! Agora inverta o vetor: dê um comando diretivo explícito para a IA corrigir.",
            "contra_pergunta_socratica": (
                "Inclua um verbo de comando soberano (ex.: 'Corrija...', 'Recalcule considerando...', "
                "'Não use... e aplique...', 'Converta para SI e verifique...') ordenando a correção à IA."
            ),
            "gabarito_auditoria": "",
        }

    score = min(100, 82 + len(aud_hits) * 4 + len(comandos_hit) * 4)
    return {
        "aprovado": True,
        "status": "soberania_agentica_aprovada",
        "score_agencia": score,
        "motivo_pedagogico": "ok",
        "auditoria_detectada": (aud_hits + termos_eng_hit)[:4],
        "comandos_detectados": comandos_hit[:4],
        "feedback_socratico": (
            "Soberania Agêntica validada (A1)! Você auditou a falha técnica e emitiu diretriz corretiva clara "
            "sem aceitar resposta pronta da IA."
        ),
        "contra_pergunta_socratica": "",
        "gabarito_auditoria": str(desafio.get("gabarito_auditoria") or ""),
    }


_LINHA_RELEVANTE_OCR_RE = re.compile(
    r"(?:[=≈<>±]|(?:\d+[.,]?\d*\s*(?:kN|MN|N|MPa|GPa|kPa|Pa|m|cm|mm|km|kg|g|t|s|min|h|Hz|°|%|L|m²|m³|cm²|cm⁴))|\bNBR\s*\d+|\?)",
    re.IGNORECASE,
)


def _selecionar_excerto_relevante_fonte(texto_sem_spoiler: str, limite_chars: int = 900) -> str:
    """Prioriza linhas com dados numéricos, unidades SI, equações ou NBR até `limite_chars`."""
    linhas_cruas = [re.sub(r"\s+", " ", ln).strip() for ln in texto_sem_spoiler.splitlines()]
    linhas_validas = [ln for ln in linhas_cruas if ln]
    if not linhas_validas:
        return "(Sem transcrição registrada)"

    prioritarias: List[str] = []
    secundarias: List[str] = []
    for idx, ln in enumerate(linhas_validas):
        if idx == 0 or _LINHA_RELEVANTE_OCR_RE.search(ln):
            prioritarias.append(ln)
        else:
            secundarias.append(ln)

    escolhidas: List[str] = []
    usado = 0
    for ln in prioritarias + secundarias:
        sep = 3 if escolhidas else 0
        if usado + sep + len(ln) <= limite_chars:
            escolhidas.append(ln)
            usado += sep + len(ln)
        else:
            restante = limite_chars - usado - sep
            if restante >= 40:
                escolhidas.append(ln[:restante].rstrip())
            break
    return " | ".join(escolhidas) if escolhidas else linhas_validas[0][:limite_chars]


def gerar_comando_socratico_ia(
    resumo: Dict[str, Any],
    estacoes: List[Dict[str, Any]],
    perfil_prisma: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gera Prompt Soberano compacto ('Comando Socrático p/ IA Externa', ~35% menos tokens),
    forçando a IA externa a atuar apenas como sparring técnico sem entregar resposta pronta.
    """
    titulo = str(resumo.get("titulo") or "Estudo de Engenharia Civil").strip()
    disciplina = str(resumo.get("disciplina_nome") or "Engenharia Civil").strip()
    resp_input = str(resumo.get("resposta_input_aluno") or resumo.get("hipotese_inicial") or "").strip()
    resp_elab = str(resumo.get("resposta_elaboracao_aluno") or "").strip()
    ponte = str(resumo.get("ponte_aluno") or "").strip()
    etapas_iniciais_vazias = bool(not resp_input and not resp_elab)

    texto_fonte_bruto = str(
        resumo.get("texto_original") or resumo.get("texto_original_trecho") or ""
    ).strip()
    texto_sem_spoiler = re.sub(
        r"\b(?:resp(?:osta)?|gabarito)\s*[:=][^\n]*",
        "",
        texto_fonte_bruto,
        flags=re.IGNORECASE,
    )
    recorte_fonte = _selecionar_excerto_relevante_fonte(texto_sem_spoiler, limite_chars=900)

    formulas_top: List[str] = []
    for f_item in (resumo.get("formulas_obra") or [])[:3]:
        if isinstance(f_item, dict):
            conc = str(f_item.get("conceito") or "").strip()
            form = str(f_item.get("formula") or "").strip()
            if conc and form:
                formulas_top.append(f"{conc}: {form}")
            elif form or conc:
                formulas_top.append(form or conc)
        elif str(f_item or "").strip():
            formulas_top.append(str(f_item).strip())
    formulas_linha = " | ".join(formulas_top) if formulas_top else "(Sem equação explícita)"

    gargalos = [e for e in (estacoes or []) if str(e.get("fase_gargalo") or "").strip()]
    if gargalos:
        g0 = gargalos[0]
        fase_g = FASES_PRISMA_LABEL.get(str(g0.get("fase_gargalo")), str(g0.get("fase_gargalo")))
        duvida_foco = (
            f"Impasse em {fase_g} ({g0.get('funcao_cognitiva', 'E1')}): "
            f"\"{(g0.get('rascunho_aluno') or 'em construção')[:180]}\"."
        )
    else:
        duvida_foco = f"Auditar unidades SI, premissas físicas e limites ABNT em '{titulo}'."

    clausulas_soberania = [
        "PROIBIDO entregar a resposta final pronta, conta resolvida ou passo a passo completo.",
        "Audite primeiro minhas unidades SI, condições de contorno e hipóteses físicas.",
        "Valide apenas o que está coerente e faça NO MÁXIMO 1 contra-pergunta socrática.",
        "Cite a norma ABNT NBR aplicável só como critério, mantendo a decisão final comigo.",
    ]

    linhas = [
        f"COMANDO SOCRÁTICO SOBERANO (PRISMA · A1) — {disciplina} | {titulo}",
        "0. CONTEÚDO EXTRAÍDO DA FONTE (OCR/PDF — SEM RESOLUÇÃO):",
        f" - Fonte: {recorte_fonte}",
        f" - Equações: {formulas_linha}",
        "1. MINHA CONSTRUÇÃO ATUAL:",
        f" - Leitura SI: {resp_input or '(informarei abaixo)'}",
        f" - Modelagem: {resp_elab or '(em construção)'}",
        f" - Obra: {ponte or '(verificar aplicação)'}",
        f"2. FOCO DE AUDITORIA: {duvida_foco}",
        "3. CLÁUSULAS DE SOBERANIA:",
    ]
    for idx, cl in enumerate(clausulas_soberania, start=1):
        linhas.append(f" {idx}. {cl}")

    return {
        "titulo": f"Comando Socrático p/ IA · {disciplina} — {titulo}",
        "disciplina_nome": disciplina,
        "texto_comando": "\n".join(linhas),
        "clausulas_soberania": clausulas_soberania,
        "etapas_iniciais_vazias": etapas_iniciais_vazias,
    }


def gerar_comando_socratico_materia(
    disciplina: Dict[str, Any],
    perfil_prisma: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gera Prompt Soberano compacto ('Prompt Socrático da Matéria', ~35% menos tokens)
    diretamente a partir de uma disciplina para diálogo socrático sem resposta pronta.
    """
    nome = str(disciplina.get("nome") or "Engenharia Civil").strip()
    semestre = str(disciplina.get("semestre") or "Graduação").strip()
    eixo = str(disciplina.get("eixo") or "Engenharia Civil").strip()
    pct_t = int(disciplina.get("pct_teoria", 30) or 30)
    pct_c = int(disciplina.get("pct_calculo", 70) or 70)
    did_str = str(disciplina.get("id") or "")

    perf = perfil_prisma or {}
    por_disc = (perf.get("por_disciplina") or {}).get(did_str) or {}
    m_in = int(por_disc.get("input", 0) or 0)
    m_el = int(por_disc.get("elaboracao", 0) or 0)
    m_sa = int(por_disc.get("saida", 0) or 0)
    gargalos = perf.get("gargalos_ativos") or []
    gargalos_txt = ", ".join(str(g) for g in gargalos[:4]) if gargalos else "nenhum"

    clausulas_soberania = [
        "PROIBIDO entregar a resposta final pronta, lista resolvida ou resumo passivo.",
        "Faça EXATAMENTE 1 pergunta socrática por vez e aguarde minha resposta.",
        "Siga PRISMA: (1) Leitura SI -> (2) Modelagem Física -> (3) Verificação de Obra.",
        "Exija unidades SI (kN, m, kPa, MPa), contorno explícito e normas ABNT NBR.",
    ]

    linhas = [
        f"PROMPT SOCRÁTICO POR MATÉRIA (PRISMA · A1) — {nome}",
        f"{semestre} | {eixo} | {pct_t}% Teoria / {pct_c}% Cálculo | L:{m_in}% M:{m_el}% V:{m_sa}% | Gargalos: {gargalos_txt}",
        "REGRAS DE SOBERANIA:",
    ]
    for idx, cl in enumerate(clausulas_soberania, start=1):
        linhas.append(f"{idx}. {cl}")
    linhas.append(f"INÍCIO: pergunte meu tópico e finalidade em {nome}, sem resolver nada antes.")

    return {
        "titulo": f"Prompt Socrático da Matéria · {nome}",
        "texto_comando": "\n".join(linhas),
        "clausulas_soberania": clausulas_soberania,
    }


def gerar_lente_ferias(item: Dict[str, Any]) -> str:
    """Gera a Lente Intencional (pergunta de observação no Input) para um item do Modo Férias."""
    materia = str(item.get("materia") or "Engenharia Civil")
    titulo = str(item.get("titulo") or "este conteúdo")
    m_norm = _normalizar_ascii(materia)
    if "solo" in m_norm or "geotec" in m_norm:
        return f"Enquanto explora '{titulo}', observe: qual papel a água (poropressão) ou o atrito entre grãos desempenha na estabilidade?"
    if "hidraul" in m_norm or "hidrol" in m_norm:
        return f"Enquanto explora '{titulo}', observe: onde ocorre a maior perda de energia ou aumento de velocidade e qual dimensão governa a vazão?"
    if "concreto" in m_norm:
        return f"Enquanto explora '{titulo}', observe: como aço e concreto dividem tração e compressão para garantir ruptura dúctil com aviso?"
    if "resist" in m_norm or "analise" in m_norm or "hiper" in m_norm:
        return f"Enquanto explora '{titulo}', observe: como o caminho das cargas e a rigidez (E·I) redistribuem esforços nos apoios?"
    return f"Enquanto explora '{titulo}' ({materia}), observe: qual princípio físico governa o comportamento na obra e quais unidades entram em jogo?"
