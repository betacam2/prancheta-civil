"""
SUB-ROTINA DE PROCESSAMENTO LÓGICO: `agente_estudo.py` (Módulo "Anti-PDF")
==========================================================================
Na programação clássica, esta é a nossa unidade central de processamento (CPU lógica):
ela recebe os dados brutos (texto extraído do PDF/TXT + nome da disciplina) e executa
uma sequência determinística de sub-rotinas para produzir 4 saídas estruturadas:

1. `gerar_resumo_direto()`      -> Síntese sem enrolação das ideias centrais do texto.
2. `gerar_mapa_mental_texto()`  -> Árvore hierárquica em texto (estilo diagrama ASCII).
3. `extrair_formulas_e_obra()`  -> Fórmulas detectadas + aplicação real em canteiro de obras.
4. `gerar_perguntas_fixacao()`  -> 3 questões práticas com gabarito comentado para autoavaliação.
"""

import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from .catalogos import (
    CATALOGO_ENGENHARIA_3_ANO,
    rotear_fichas_catalogo,
)

# Palavras comuns sem peso técnico (stopwords) para filtragem de conceitos-chave
STOPWORDS_PT = {
    "a", "ao", "aos", "aquela", "aquelas", "aquele", "aqueles", "aquilo", "as", "ate", "até",
    "com", "como", "da", "das", "de", "dela", "delas", "dele", "deles", "depois", "do", "dos",
    "e", "ela", "elas", "ele", "eles", "em", "entre", "era", "essa", "essas", "esse", "esses",
    "esta", "está", "estao", "estão", "estas", "este", "estes", "eu", "foi", "for", "foram",
    "ha", "há", "isso", "isto", "ja", "já", "la", "lá", "lhe", "lhes", "mais", "mas", "me",
    "mesmo", "meu", "meus", "minha", "minhas", "muito", "na", "nao", "não", "nas", "nem", "no",
    "nos", "nós", "nossa", "nossas", "nosso", "nossos", "num", "numa", "o", "os", "ou", "para",
    "pela", "pelas", "pelo", "pelos", "pode", "podem", "por", "porque", "qual", "quando", "que",
    "quem", "sao", "são", "se", "seja", "sem", "ser", "sera", "será", "seu", "seus", "so", "só",
    "sobre", "sua", "suas", "tambem", "também", "te", "tem", "têm", "tendo", "ter", "teu",
    "toda", "todas", "todo", "todos", "tu", "tua", "um", "uma", "umas", "uns", "vai", "valor",
    "valores", "sendo", "assim", "onde", "cada", "forma", "modo", "tipo", "tipos", "parte",
    "caso", "casos", "meio", "através", "atraves", "durante", "então", "entao", "após", "apos",
    "prova", "aula", "lousa", "quadro", "exercicio", "exercício", "exercicios", "exercícios",
    "civil", "engenharia", "semestre", "ano", "camada", "camadas", "ponto", "passo", "atencao",
    "atenção", "cota", "base", "dados", "tema", "notas", "apostila", "tecnica", "técnica",
}

# Marcadores linguísticos que indicam sentenças de alta densidade técnica/acadêmica
MARCADORES_IMPORTANCIA = [
    "define-se", "definido como", "é dado por", "calcula-se", "determina", "fundamental",
    "importante", "principal", "ocorre quando", "provoca", "evita", "ruptura", "colapso",
    "dimensionamento", "segurança", "norma", "nbr", "ensaio", "resistência", "tensão",
    "momento", "vazão", "pressão", "recalque", "deformação", "fissura", "equilíbrio",
    "portanto", "logo", "conclui-se", "na prática", "na obra", "canteiro", "limite",
]

# Catálogo Técnico unificado (28 fichas auditadas) e roteador importados de `rotinas.catalogos` (IMP-014)


def _dividir_sentencas(texto: str) -> List[str]:
    """Sub-rotina auxiliar: reconstrói parágrafos de PDF e quebra em sentenças completas."""
    linhas_brutas = [l.strip() for l in texto.split("\n")]
    paragrafos: List[str] = []
    acumulador: List[str] = []

    for linha in linhas_brutas:
        if not linha:
            if acumulador:
                paragrafos.append(" ".join(acumulador))
                acumulador = []
            continue

        eh_titulo_ou_equacao = (
            bool(re.match(r"^(\d+[\.\)]|[•\-*])", linha))
            or linha.isupper()
            or ("=" in linha and len(linha) < 90)
        )
        if eh_titulo_ou_equacao:
            if acumulador:
                paragrafos.append(" ".join(acumulador))
                acumulador = []
            paragrafos.append(linha)
        else:
            acumulador.append(linha)

    if acumulador:
        paragrafos.append(" ".join(acumulador))

    sentencas: List[str] = []
    for bloco in paragrafos:
        partes = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9])", bloco)
        for p in partes:
            limpa = p.strip(" \t•-*")
            if len(limpa) >= 30:
                sentencas.append(limpa)

    return sentencas


def _extrair_termos_chave(texto: str, limite: int = 8) -> List[str]:
    """Identifica os substantivos/termos técnicos mais frequentes do documento."""
    palavras = re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", texto.lower())
    filtradas = [p for p in palavras if p not in STOPWORDS_PT]
    contagem = Counter(filtradas)
    return [termo for termo, _ in contagem.most_common(limite)]


def _pontuar_sentencas(sentencas: List[str], frequencias: Counter) -> List[Tuple[int, float, str]]:
    """
    Algoritmo clássico de Extração Técnica:
    Pontua cada sentença somando:
    1) Densidade dos termos-chave do próprio PDF
    2) Presença de marcadores de engenharia (definições, normas NBR, limites, obra)
    3) Presença de grandezas numéricas, fórmulas ou unidades físicas (MPa, kN, m³/s...)
    """
    pontuadas: List[Tuple[int, float, str]] = []
    padrao_unidades = re.compile(
        r"(\bNBR\s*\d+|\bMPa\b|\bkPa\b|\bkN\b|\bm³|\bkgf|\bmm\b|\bcm\b|=|σ|τ|φ|γ|%)",
        re.IGNORECASE,
    )

    for idx, sentenca in enumerate(sentencas):
        palavras = re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", sentenca.lower())
        if not palavras:
            continue

        # Base: peso dos termos frequentes normalizado pelo tamanho da frase
        pontos = sum(frequencias.get(p, 0) for p in palavras) / (len(palavras) ** 0.65)

        # Bônus por marcadores conceituais
        s_lower = sentenca.lower()
        for marcador in MARCADORES_IMPORTANCIA:
            if marcador in s_lower:
                pontos += 2.2

        # Bônus por unidades de engenharia, normas NBR ou equações
        matches_unid = len(padrao_unidades.findall(sentenca))
        pontos += min(matches_unid * 1.8, 5.4)

        # Leve bônus para sentenças de abertura de seção (definição do tema)
        if idx < 3:
            pontos += 1.5

        # Penaliza sentenças excessivamente longas/confusas (> 360 chars)
        if len(sentenca) > 360:
            pontos *= 0.75

        pontuadas.append((idx, pontos, sentenca))

    return pontuadas


def gerar_resumo_direto(texto: str, top_sentencas: List[str], termos_chave: List[str]) -> List[str]:
    """
    SAÍDA 1: Resumo Direto ao Ponto (sem enrolação teórica).
    Enxuga as melhores sentenças na ordem original de raciocínio do documento.
    """
    total_palavras = len(texto.split())
    min_pdf = max(2, round(total_palavras / 160))

    resumo: List[str] = []
    if termos_chave:
        foco_str = ", ".join(t.capitalize() for t in termos_chave[:5])
        resumo.append(
            f"Foco Central do Material ({total_palavras} palavras | ~{min_pdf} min de leitura bruta condensados em 2 min): {foco_str}."
        )

    for s in top_sentencas:
        # Enxuga introduções acadêmicas prolixas
        enxuta = re.sub(
            r"^(Vale ressaltar que|É importante destacar que|Nesse sentido,|Dessa forma,|Observa-se que|Podemos afirmar que)\s+",
            "",
            s,
            flags=re.IGNORECASE,
        )
        enxuta = enxuta[0].upper() + enxuta[1:] if enxuta else s
        if len(enxuta) > 260:
            enxuta = enxuta[:257].rsplit(" ", 1)[0] + "..."
        resumo.append(enxuta)

    return resumo


def extrair_formulas_e_obra(
    texto: str,
    disciplina_nome: str,
    periodo_codigo: str = "",
) -> Tuple[List[Dict[str, str]], List[Dict[str, Any]]]:
    """
    SAÍDA 2: Conceitos e Fórmulas principais aplicados na prática de obra.
    Combina:
    A) Equações e normas NBR extraídas diretamente do texto enviado pelo aluno.
    B) Fichas práticas de canteiro roteadas ponderadamente por gatilhos, disciplina, período e unidades.
    """
    cards: List[Dict[str, str]] = []

    # 1. Roteia até 3 fichas do catálogo modular (gatilhos + afinidade + período + unidades)
    melhores_catalogo = rotear_fichas_catalogo(
        texto=texto,
        disciplina_nome=disciplina_nome,
        periodo_codigo=periodo_codigo,
        top_k=3,
        catalogo=CATALOGO_ENGENHARIA_3_ANO,
    )

    # 2. Procura fórmulas explícitas (linhas com '=') e Normas ABNT NBR no próprio texto
    linhas = [l.strip() for l in texto.split("\n") if l.strip()]
    equacoes_detectadas = []
    for linha in linhas:
        if "=" in linha and 4 <= len(linha) <= 130:
            # Verifica se parece equação técnica (tem operadores ou variáveis)
            if re.search(r"[+\-*/^√στρφγΔ0-9()]", linha):
                equacoes_detectadas.append(linha)

    nbrs_detectadas = sorted(set(re.findall(r"NBR\s*\d{3,5}", texto, flags=re.IGNORECASE)))

    if equacoes_detectadas:
        cards.append(
            {
                "conceito": "Equações Extraídas Diretamente do seu Material",
                "formula": "  |  ".join(equacoes_detectadas[:3]),
                "pratica_obra": (
                    "Antes de substituir números na calculadora, confira a homogeneidade das unidades! "
                    "Em Engenharia Civil, grande parte dos erros em prova e planilha de obra vem de misturar kN com MPa "
                    "(lembre-se: 1 MPa = 1 N/mm² = 1.000 kN/m² ≈ 10 kgf/cm²)."
                ),
            }
        )

    if nbrs_detectadas:
        cards.append(
            {
                "conceito": "Normas Técnicas ABNT Citadas no Texto",
                "formula": ", ".join(n.upper() for n in nbrs_detectadas[:5]),
                "pratica_obra": (
                    "No canteiro e em laudos técnicos, a norma ABNT tem força legal (Código de Defesa do "
                    "Consumidor e CREA). Anote os limites normativos citados neste material no seu formulário."
                ),
            }
        )

    for item in melhores_catalogo:
        card_cat: Dict[str, str] = {
            "conceito": item["conceito"],
            "formula": item["formula"],
            "pratica_obra": item["pratica_obra"],
        }
        if item.get("onde_vira_obra"):
            card_cat["onde_vira_obra"] = str(item["onde_vira_obra"])
        cards.append(card_cat)

    # Caso o texto seja genérico e não tenha acionado nenhum card ainda, garante ao menos 2 cards úteis
    if not cards:
        termos = _extrair_termos_chave(texto, 4)
        foco = ", ".join(termos) if termos else disciplina_nome
        cards.append(
            {
                "conceito": f"Síntese Operacional — {disciplina_nome}",
                "formula": f"Variáveis-chave identificadas: {foco}",
                "pratica_obra": (
                    "Ao estudar este tópico, traduza cada definição teórica em um critério de inspeção: "
                    "o que deve ser medido antes, durante e depois da execução no canteiro?"
                ),
            }
        )
        cards.append(
            {
                "conceito": "Conversão Rápida de Unidades de Obra (Bússola de Prova)",
                "formula": "1 MPa = 1.000 kPa ≈ 10 kgf/cm²  |  1 tf ≈ 10 kN  |  γ_água ≈ 9,81 a 10 kN/m³",
                "pratica_obra": (
                    "Projetistas calculam em kN e MPa, mas fornecedores e mestres de obras falam em "
                    "kgf/cm² e toneladas. Dominar essa conversão imediata evita erros graves de pedido e leitura de projeto."
                ),
            }
        )

    return cards[:4], melhores_catalogo


def gerar_mapa_mental_texto(
    titulo: str,
    disciplina_nome: str,
    termos_chave: List[str],
    cards_formulas: List[Dict[str, str]],
    pct_teoria: int = 30,
    pct_calculo: int = 70,
) -> str:
    """
    MAPA MENTAL EM TEXTO (Árvore Estrutural ASCII):
    Conecta visualmente o tema aos conceitos, fórmulas e estratégia de estudo.
    """
    conceitos = [t.capitalize() for t in termos_chave[:4]] or ["Conceitos Fundamentais"]
    titulo_limpo = (titulo or "").strip() or f"Estudo de {disciplina_nome}"
    linhas = [
        f"[{disciplina_nome.upper()}] {titulo_limpo}",
        "│",
        "├── 1. EIXOS & PALAVRAS-CHAVE DO MATERIAL",
    ]
    for i, c in enumerate(conceitos):
        prefixo = "└──" if i == len(conceitos) - 1 else "├──"
        linhas.append(f"│   {prefixo} {c}")

    linhas.append("│")
    linhas.append("├── 2. FÓRMULAS & PARÂMETROS CRÍTICOS")
    for i, card in enumerate(cards_formulas[:3]):
        prefixo = "└──" if i == min(len(cards_formulas), 3) - 1 else "├──"
        linhas.append(f"│   {prefixo} {card['conceito']}: {card['formula']}")

    linhas.append("│")
    linhas.append("├── 3. VISÃO DE CANTEIRO DE OBRAS")
    if cards_formulas:
        dica_curta = cards_formulas[0]["pratica_obra"]
        if len(dica_curta) > 125:
            dica_curta = dica_curta[:122].rsplit(" ", 1)[0] + "..."
        linhas.append(f"│   └── Alerta Prático: {dica_curta}")
    else:
        linhas.append("│   └── Verificar unidades, segurança normativa (ABNT) e exequibilidade.")

    linhas.append("│")
    linhas.append(f"└── 4. ROTEIRO DE ESTUDO SUGERIDO ({pct_teoria}% Teoria / {pct_calculo}% Cálculo)")
    linhas.append(f"    ├── Passo A ({pct_teoria}% do tempo): Revisar este resumo + fórmulas no formulário")
    linhas.append(f"    └── Passo B ({pct_calculo}% do tempo): Resolver exercícios numéricos sem olhar o gabarito")

    return "\n".join(linhas)


def gerar_orientacao_prisma_base(
    titulo: str,
    disciplina_nome: str,
    termos_chave: List[str],
    melhores_catalogo: List[Dict[str, Any]],
) -> Dict[str, str]:
    """
    SUB-ROTINA PEDAGÓGICA PRISMA (Clean-Room):
    Estrutura a orientação inicial pelo Vetor FET (Foco & Objetivo, Engajamento Construtivo
    e Transferência de Invariantes) + Trava Pré-Cálculo baseada em Pólya, Chi e Perkins & Salomon.
    """
    foco_termos = ", ".join(t.capitalize() for t in termos_chave[:3]) or disciplina_nome
    eixo_atual = melhores_catalogo[0]["eixo"] if melhores_catalogo else disciplina_nome
    titulo_limpo = (titulo or "").strip() or f"Estudo de {disciplina_nome}"

    conexoes_interdisciplinares = {
        "Resistência dos Materiais": (
            "Princípio Universal Rigidez × Geometria: A mesma lógica de como a forma da seção (inércia I) "
            "controla tensões e flechas aqui reaparece inteira em Hiperestática (distribuição de Cross), "
            "Concreto Armado (altura útil de vigas), Estruturas Metálicas e Pontes."
        ),
        "Análise Estrutural": (
            "Princípio Universal Compatibilidade + Equilíbrio: Em qualquer sistema hiperestático da engenharia "
            "(pórticos, redes hidráulicas malhadas ou fundações em grupo de estacas), o elemento mais rígido "
            "sempre atrai a maior parcela de carga."
        ),
        "Mecânica dos Solos": (
            "Princípio Universal Meios Porosos & Pressão Efetiva: Separar o que o esqueleto sólido suporta (σ') "
            "da pressão do fluido nos poros (u) vai além de Solos — explica subpressão em barragens (Hidráulica), "
            "porosidade/fissuração sob pressão de água no Concreto e drenagem de pavimentos em Estradas."
        ),
        "Hidráulica": (
            "Princípio Universal Conservação de Energia & Perda Dissipativa: Fluxo movido por diferença de potencial "
            "vencendo resistência (Bernoulli / Darcy-Weisbach) segue a mesma estrutura matemática da percolação "
            "de água no solo (Lei de Darcy) e de circuitos elétricos prediais."
        ),
        "Materiais": (
            "Princípio Universal Microestrutura → Desempenho Macroscópico: Controlar vazios internos (relação a/c no concreto) "
            "é exatamente análogo a controlar o índice de vazios na compactação de solos (Proctor): menos vazios = maior resistência e durabilidade."
        ),
        "Topografia": (
            "Princípio Universal Conservação de Massa Geométrica: O balanço de volumes entre corte, empolamento e aterro "
            "compactado conecta diretamente o levantamento topográfico ao orçamento, cronograma físico-financeiro e logística de canteiro."
        ),
    }

    conexao_texto = (
        "Princípio Transferível de Engenharia: Identifique sempre (1) quem solicita o sistema (carga/vazão), "
        "(2) quem resiste (geometria/material) e (3) qual é o estado limite de falha — esse tripé vale em todas as matérias do 3º ao 5º ano."
    )
    for chave, ponte in conexoes_interdisciplinares.items():
        if chave.lower() in (eixo_atual + " " + disciplina_nome).lower():
            conexao_texto = ponte
            break

    return {
        "foco_objetivo": (
            f"Antes de ler passivamente, seu foco em '{titulo_limpo}' é descobrir como as variáveis "
            f"[{foco_termos}] governam a segurança e o dimensionamento em {disciplina_nome}."
        ),
        "pergunta_ativacao_previa": (
            f"Pausa de Engajamento (15s): O que você já viu em obra, laboratório ou aulas anteriores que envolve {foco_termos}?"
        ),
        "significado": (
            "Engenheiro não decora PDF — traduz fenômenos físicos em decisões seguras. Quando você entende o "
            "'porquê' físico por trás da fórmula, a preguiça do texto desaparece e você ganha autonomia para resolver questões inéditas."
        ),
        "conexao_interdisciplinar": conexao_texto,
        "trava_pre_calculo": (
            "Trava Pré-Cálculo PRISMA: Antes de abrir qualquer referencial ou jogar números na calculadora, "
            "formule sua hipótese (qual variável sobe, qual desce e em qual unidade SI)."
        ),
    }


def gerar_perguntas_fixacao(
    titulo: str,
    disciplina_nome: str,
    top_sentencas: List[str],
    termos_chave: List[str],
    melhores_catalogo: List[Dict[str, Any]],
    cards_formulas: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    """
    SAÍDA 3: 3 Perguntas de Fixação (com gabarito comentado) para testar compreensão.
    - Pergunta 1: Ancorada diretamente no conteúdo específico do texto enviado.
    - Pergunta 2: Aplicação prática de canteiro de obras / tomada de decisão.
    - Pergunta 3: Análise de variáveis e raciocínio físico/matemático antes do cálculo.
    """
    perguntas: List[Dict[str, str]] = []
    titulo_limpo = (titulo or "").strip() or f"Estudo de {disciplina_nome}"

    # PERGUNTA 1: Direto do texto enviado pelo aluno
    termo_principal = termos_chave[0] if termos_chave else disciplina_nome
    termo_secundario = termos_chave[1] if len(termos_chave) > 1 else "dimensionamento"
    sentenca_base = top_sentencas[0] if top_sentencas else f"O estudo de {titulo_limpo} orienta o projeto em {disciplina_nome}."
    complemento_base = top_sentencas[1] if len(top_sentencas) > 1 else ""

    perguntas.append(
        {
            "foco": "1. Compreensão Direta do Material",
            "pergunta": (
                f"Com base no material '{titulo_limpo}', explique com suas próprias palavras o papel de "
                f"'{termo_principal}' e como ele se relaciona com '{termo_secundario}' em {disciplina_nome}."
            ),
            "dica_mediadora": (
                f"Dica Mediadora (sem entregar a resposta): Pense em causa e efeito — quando '{termo_principal}' "
                f"sofre alteração, '{termo_secundario}' atua favorecendo a estabilidade ou aumentando o risco?"
            ),
            "gabarito": (
                f"Ponto-chave extraído do seu material: \"{sentenca_base}\""
                + (f" Complemento importante: \"{complemento_base}\"" if complemento_base else "")
            ),
        }
    )

    # PERGUNTA 2: Tomada de decisão prática em Obra
    if melhores_catalogo:
        item_obra = melhores_catalogo[0]
        perguntas.append(
            {
                "foco": "2. Decisão Prática em Canteiro de Obras",
                "pergunta": item_obra["pergunta_obra"],
                "dica_mediadora": (
                    f"Dica Mediadora: Observe a fórmula [{item_obra['formula']}]. Localize qual termo da equação "
                    "está mudando nessa situação de canteiro e veja se ele aumenta a resistência ou a solicitação."
                ),
                "gabarito": item_obra["gabarito_obra"],
            }
        )
    else:
        perguntas.append(
            {
                "foco": "2. Decisão Prática em Canteiro de Obras",
                "pergunta": (
                    f"Se você estivesse fiscalizando uma obra hoje aplicando os conceitos de '{titulo_limpo}', "
                    f"qual erro executivo mais comum você inspecionaria para evitar patologias ou retrabalho?"
                ),
                "dica_mediadora": (
                    "Dica Mediadora: Compare o 'mundo ideal do papel' com o canteiro real (água da chuva, "
                    "posicionamento de fôrmas/armaduras, compactação ou conexões)."
                ),
                "gabarito": (
                    f"Verificar se as premissas adotadas no cálculo ({', '.join(termos_chave[:3]) or disciplina_nome}) "
                    "correspondem ao executado in loco (geometria, materiais, drenagem/apoios e limites de norma ABNT). "
                    + (cards_formulas[0]["pratica_obra"] if cards_formulas else "")
                ),
            }
        )

    # PERGUNTA 3: Raciocínio de Cálculo e Sensibilidade de Variáveis
    if len(melhores_catalogo) > 1:
        item_calc = melhores_catalogo[1]
        perguntas.append(
            {
                "foco": "3. Raciocínio de Cálculo & Variáveis",
                "pergunta": item_calc["pergunta_obra"],
                "dica_mediadora": (
                    f"Dica Mediadora: Inspecione [{item_calc['formula']}] com calma (controle a impulsividade!). "
                    "Há alguma variável no denominador ou elevada a um expoente?"
                ),
                "gabarito": item_calc["gabarito_obra"],
            }
        )
    else:
        formula_ref = cards_formulas[0]["formula"] if cards_formulas else "grandezas do problema"
        conceito_ref = cards_formulas[0]["conceito"] if cards_formulas else titulo_limpo
        perguntas.append(
            {
                "foco": "3. Raciocínio de Cálculo & Unidades",
                "pergunta": (
                    f"Analisando '{conceito_ref}' ({formula_ref}), quais unidades no Sistema Internacional "
                    "(kN, m, MPa, s) você deve padronizar ANTES de iniciar a conta e qual variável tem maior peso no resultado?"
                ),
                "dica_mediadora": (
                    "Dica Mediadora: Lembre-se que 1 MPa = 1.000 kN/m² = 1 N/mm². Olhe se alguma dimensão linear "
                    "entra elevada ao quadrado ou ao cubo!"
                ),
                "gabarito": (
                    "Padronize sempre forças em kN (ou N), comprimentos em m (ou mm, lembrando que N/mm² = MPa) "
                    "e pressões/tensões em kPa ou MPa. Identifique variáveis com expoente (ao quadrado/cubo) ou "
                    "no denominador, pois pequenas variações nelas multiplicam o esforço ou a deformação final."
                ),
            }
        )

    return perguntas


def processar_material_antipdf(
    texto: str,
    titulo: str = "Material de Estudo",
    disciplina_nome: str = "Engenharia Civil",
    pct_teoria: int = 30,
    pct_calculo: int = 70,
    tipo_fonte: str = "pdf_txt",
    pins_ocr: Optional[List[Dict[str, Any]]] = None,
    periodo_codigo: str = "",
) -> Dict[str, Any]:
    """
    FUNÇÃO MESTRA DO MÓDULO "ANTI-PDF":
    Orquestra as sub-rotinas de análise e a trilha PRISMA, devolvendo o pacote completo de estudo.
    """
    from .leitor_arquivos import inferir_titulo_automatico_material
    from .motor_prisma import gerar_trilha_socratica_prisma

    texto_limpo = texto.strip()
    if len(texto_limpo) < 40:
        raise ValueError(
            "O texto enviado é muito curto (mínimo de 40 caracteres). "
            "Cole um parágrafo da apostila ou envie um arquivo .pdf / .txt."
        )

    disc_efetiva = (disciplina_nome or "").strip() or "Engenharia Civil"
    titulo_bruto = (titulo or "").strip()
    if not titulo_bruto or titulo_bruto == "Material de Estudo":
        titulo_efetivo = inferir_titulo_automatico_material(
            texto_limpo,
            tipo_fonte=tipo_fonte,
            disciplina_nome=disc_efetiva,
        )
    else:
        titulo_efetivo = titulo_bruto

    sentencas = _dividir_sentencas(texto_limpo)
    if not sentencas:
        sentencas = [texto_limpo]

    termos_chave = _extrair_termos_chave(texto_limpo, limite=8)

    # Frequência de palavras para ranquear as sentenças mais densas
    palavras_doc = [
        p
        for p in re.findall(r"[a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ]{4,}", texto_limpo.lower())
        if p not in STOPWORDS_PT
    ]
    freq = Counter(palavras_doc)

    pontuadas = _pontuar_sentencas(sentencas, freq)
    # Seleciona as top 5 sentenças e reordena pela posição original no texto (coerência lógica)
    top_escolhidas = sorted(pontuadas, key=lambda x: x[1], reverse=True)[:5]
    top_ordenadas = [s for _, _, s in sorted(top_escolhidas, key=lambda x: x[0])]

    # Executa em cascata as sub-rotinas de síntese
    resumo_direto = gerar_resumo_direto(texto_limpo, top_ordenadas, termos_chave)
    cards_formulas, melhores_catalogo = extrair_formulas_e_obra(
        texto_limpo,
        disciplina_nome,
        periodo_codigo=periodo_codigo,
    )
    mapa_mental = gerar_mapa_mental_texto(
        titulo=titulo_efetivo,
        disciplina_nome=disc_efetiva,
        termos_chave=termos_chave,
        cards_formulas=cards_formulas,
        pct_teoria=pct_teoria,
        pct_calculo=pct_calculo,
    )
    perguntas_fixacao = gerar_perguntas_fixacao(
        titulo=titulo_efetivo,
        disciplina_nome=disc_efetiva,
        top_sentencas=top_ordenadas,
        termos_chave=termos_chave,
        melhores_catalogo=melhores_catalogo,
        cards_formulas=cards_formulas,
    )

    orientacao_prisma = gerar_orientacao_prisma_base(
        titulo=titulo_efetivo,
        disciplina_nome=disc_efetiva,
        termos_chave=termos_chave,
        melhores_catalogo=melhores_catalogo,
    )

    trilha_prisma = gerar_trilha_socratica_prisma(
        texto=texto_limpo,
        titulo=titulo_efetivo,
        disciplina_nome=disc_efetiva,
        termos_chave=termos_chave,
        cards_formulas=cards_formulas,
        melhores_catalogo=melhores_catalogo,
        tipo_fonte=tipo_fonte,
        pins_ocr=pins_ocr,
    )

    return {
        "titulo_inferido": titulo_efetivo,
        "resumo_direto": resumo_direto,
        "mapa_mental": mapa_mental,
        "formulas_obra": cards_formulas,
        "perguntas_fixacao": perguntas_fixacao,
        "orientacao_prisma": orientacao_prisma,
        "trilha_prisma": trilha_prisma,
        "avisos_detectados": trilha_prisma.get("avisos_detectados", []),
        "modo_geracao": "Motor Local · Metodologia PRISMA (100% Offline)",
    }


def gerar_estudo_antipdf(
    texto: str,
    titulo: str = "Material de Estudo",
    disciplina_nome: str = "Engenharia Civil",
    pct_teoria: int = 30,
    pct_calculo: int = 70,
    tipo_fonte: str = "pdf_txt",
    pins_ocr: Optional[List[Dict[str, Any]]] = None,
    periodo_codigo: str = "",
) -> Dict[str, Any]:
    """Alias público semântico para `processar_material_antipdf`."""
    return processar_material_antipdf(
        texto=texto,
        titulo=titulo,
        disciplina_nome=disciplina_nome,
        pct_teoria=pct_teoria,
        pct_calculo=pct_calculo,
        tipo_fonte=tipo_fonte,
        pins_ocr=pins_ocr,
        periodo_codigo=periodo_codigo,
    )


def __getattr__(name: str) -> Any:
    """Encaminhamento preguiçoso PEP 562 para retrocompatibilidade do alias público."""
    if name == "CATALOGO_ENGENHARIA_CIVIL":
        return CATALOGO_ENGENHARIA_3_ANO
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
