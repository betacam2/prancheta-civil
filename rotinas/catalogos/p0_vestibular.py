"""
CATÁLOGO AUDITADO P0 VESTIBULAR ENGENHARIA CIVIL & SIMULADOR SiSU: `rotinas/catalogos/p0_vestibular.py`
====================================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Modelagens 100% autorais Clean-Room alinhadas à matriz pública de referência INEP/MEC,
conectando a base de Matemática, Física, Química, Redação e Interpretação à Engenharia Civil.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

AREAS_SISU_VALIDAS = (
    "matematica",
    "natureza",
    "redacao",
    "linguagens",
    "humanas",
)

ROTULOS_AREAS_SISU: Dict[str, str] = {
    "matematica": "Matemática e suas Tecnologias",
    "natureza": "Ciências da Natureza e suas Tecnologias",
    "redacao": "Redação",
    "linguagens": "Linguagens, Códigos e suas Tecnologias",
    "humanas": "Ciências Humanas e suas Tecnologias",
}

PESOS_SISU_PRESETS: Dict[str, Dict[str, float]] = {
    "padrao_eng_civil": {
        "matematica": 3.0,
        "natureza": 3.0,
        "redacao": 2.0,
        "linguagens": 1.0,
        "humanas": 1.0,
    },
    "foco_exatas_pesado": {
        "matematica": 4.0,
        "natureza": 3.0,
        "redacao": 2.0,
        "linguagens": 1.0,
        "humanas": 1.0,
    },
    "pesos_iguais": {
        "matematica": 1.0,
        "natureza": 1.0,
        "redacao": 1.0,
        "linguagens": 1.0,
        "humanas": 1.0,
    },
}

_DISCIPLINAS_P0_POR_AREA: Dict[str, List[str]] = {
    "matematica": ["Matemática & Geometria para Engenharia"],
    "natureza": [
        "Física — Mecânica, Hidrostática & Energia",
        "Física — Termologia, Ondas & Eletricidade",
        "Química Geral, Materiais & Eletroquímica",
    ],
    "redacao": ["Redação Dissertativo-Argumentativa & Infraestrutura"],
    "linguagens": ["Interpretação Técnica, Gráficos & Modelagem"],
    "humanas": ["Redação Dissertativo-Argumentativa & Infraestrutura"],
}


def calcular_simulacao_sisu(
    notas: Mapping[str, Any],
    pesos: Optional[Mapping[str, Any]] = None,
    nota_corte_ref: float = 740.0,
) -> Dict[str, Any]:
    """
    Calcula a média ponderada SiSU para Engenharia Civil, o delta contra a nota de corte,
    o ganho marginal por +10 pontos em cada área e o ranking de alavancas para o ciclo P0.
    """
    if not isinstance(notas, Mapping):
        raise ValueError("Notas do SiSU devem ser um dicionário por área.")

    pesos_eff: Dict[str, float] = {}
    pesos_src = pesos if isinstance(pesos, Mapping) and pesos else PESOS_SISU_PRESETS["padrao_eng_civil"]
    notas_eff: Dict[str, float] = {}

    for area in AREAS_SISU_VALIDAS:
        try:
            n_val = float(notas.get(area, 0.0))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Nota inválida para '{area}'.") from exc
        if n_val < 0.0 or n_val > 1000.0:
            raise ValueError(f"Nota de '{area}' fora do intervalo [0, 1000]: {n_val}")
        notas_eff[area] = round(n_val, 2)

        try:
            p_val = float(pesos_src.get(area, 1.0))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Peso inválido para '{area}'.") from exc
        if p_val < 0.5 or p_val > 5.0:
            raise ValueError(f"Peso de '{area}' fora do intervalo [0.5, 5.0]: {p_val}")
        pesos_eff[area] = round(p_val, 2)

    try:
        corte = float(nota_corte_ref)
    except (TypeError, ValueError) as exc:
        raise ValueError("Nota de corte de referência inválida.") from exc
    if corte < 0.0 or corte > 1000.0:
        raise ValueError(f"Nota de corte fora do intervalo [0, 1000]: {corte}")

    soma_pesos = sum(pesos_eff.values())
    soma_ponderada = sum(notas_eff[a] * pesos_eff[a] for a in AREAS_SISU_VALIDAS)
    media_ponderada = round(soma_ponderada / soma_pesos, 2)
    delta_corte = round(media_ponderada - corte, 2)

    ganho_por_10pts: Dict[str, float] = {}
    ranking_alavancas: List[Dict[str, Any]] = []
    for area in AREAS_SISU_VALIDAS:
        ganho = round((10.0 * pesos_eff[area]) / soma_pesos, 2)
        ganho_por_10pts[area] = ganho
        margem_crescimento = round(max(0.0, 1000.0 - notas_eff[area]), 2)
        ranking_alavancas.append(
            {
                "area": area,
                "rotulo": ROTULOS_AREAS_SISU[area],
                "nota": notas_eff[area],
                "peso": pesos_eff[area],
                "ganho_por_10pts": ganho,
                "margem_crescimento": margem_crescimento,
                "disciplinas_p0": list(_DISCIPLINAS_P0_POR_AREA[area]),
            }
        )

    ranking_alavancas.sort(
        key=lambda item: (-item["ganho_por_10pts"], item["nota"], item["area"])
    )

    disciplinas_p0_prioritarias: List[str] = []
    for item in ranking_alavancas[:2]:
        for disc in item["disciplinas_p0"]:
            if disc not in disciplinas_p0_prioritarias:
                disciplinas_p0_prioritarias.append(disc)

    return {
        "notas": notas_eff,
        "pesos": pesos_eff,
        "soma_pesos": round(soma_pesos, 2),
        "media_ponderada": media_ponderada,
        "nota_corte_ref": round(corte, 2),
        "delta_corte": delta_corte,
        "acima_corte": delta_corte >= 0.0,
        "ganho_por_10pts": ganho_por_10pts,
        "ranking_alavancas": ranking_alavancas,
        "disciplinas_p0_prioritarias": disciplinas_p0_prioritarias,
    }


FICHAS_P0_VESTIBULAR: List[Dict[str, Any]] = [
    {
        "gatilhos": ["escala", "terraplenagem", "planta", "k^2", "k^3", "area reduzida", "volume reduzido"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Matemática & Geometria para Engenharia"],
        "unidades_chave": ["m", "m2", "m3", "cm"],
        "conceito": "Escalas Cartográficas Lineares (1:k), de Área (1:k²) e Volume (1:k³)",
        "formula": "L_real = k · L_desenho  |  A_real = k² · A_desenho  |  V_real = k³ · V_desenho",
        "pratica_obra": (
            "Ponte para Engenharia Civil: em plantas topográficas e projetos de terraplenagem na escala 1:500, "
            "converter uma área medida no papel usando apenas o fator linear k=500 subestima o terreno em 500 vezes; "
            "a área escala com k² (250.000) e volumes de corte/aterro escalam com k³."
        ),
        "pergunta_obra": (
            "Em uma planta de loteamento na escala 1:200, uma laje retangular mede 4 cm × 5 cm no desenho. "
            "Qual é a área real da laje em m² usando corretamente o fator k²?"
        ),
        "gabarito_obra": (
            "No desenho, A_des = 20 cm². Como k = 200, k² = 40.000, logo A_real = 20 × 40.000 = 800.000 cm² = 80 m² "
            "(equivalente a 8 m × 10 m)."
        ),
    },
    {
        "gatilhos": ["trigonometria", "rampa", "inclinacao", "seno", "cosseno", "tangente", "prisma", "cilindro"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Matemática & Geometria para Engenharia"],
        "unidades_chave": ["m", "m3", "%", "graus"],
        "conceito": "Trigonometria de Rampas & Geometria Espacial (Volumes de Concreto)",
        "formula": "i (%) = 100 · (Δh / L_horiz) = 100 · tan(θ)  |  V_cilindro = π · r² · h",
        "pratica_obra": (
            "Ponte para Engenharia Civil: a declividade de rampas de acessibilidade (NBR 9050) e de greides rodoviários "
            "usa tangente (desnível sobre projeção horizontal), enquanto o pedido de concreto em betoneira exige "
            "volumes exatos de prismas e cilindros de tubulões/estacas."
        ),
        "pergunta_obra": (
            "Uma rampa de acesso vence um desnível vertical de 1,2 m com projeção horizontal de 15 m. "
            "Qual é a declividade percentual i (%) e o volume aproximado de 10 estacas cilíndricas de d=0,4 m e L=5 m?"
        ),
        "gabarito_obra": (
            "A declividade vale i = 100 × (1,2 / 15) = 8%. Cada estaca tem r = 0,2 m e V_1 = π × 0,04 × 5 = 0,2π ≈ 0,628 m³; "
            "para 10 estacas, V_total = 2π ≈ 6,28 m³."
        ),
    },
    {
        "gatilhos": ["stevin", "hidrostatica", "poropressao", "empuxo", "subpressao", "barragem", "pressao absoluta"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Física — Mecânica, Hidrostática & Energia"],
        "unidades_chave": ["kPa", "Pa", "m", "kg/m3"],
        "conceito": "Lei de Stevin, Pressão Absoluta vs. Manométrica e Empuxo (Hidrostática)",
        "formula": "P_abs = P_atm + ρ·g·h  |  P_man = ρ·g·h  |  E = ρ·g·V_submerso",
        "pratica_obra": (
            "Ponte para Engenharia Civil: a pressão hidrostática linear com a profundidade h governa o empuxo d'água "
            "em muros de arrimo, a subpressão na base de barragens e a poropressão intersticial u que reduz a "
            "tensão efetiva dos solos na Mecânica dos Solos."
        ),
        "pergunta_obra": (
            "Um reservatório aberto contém água (ρ = 1000 kg/m³, g = 10 m/s²) até 6 m de altura, sob P_atm = 100 kPa. "
            "Qual é a pressão manométrica e a pressão absoluta no fundo do reservatório em kPa?"
        ),
        "gabarito_obra": (
            "P_man = 1000 × 10 × 6 = 60.000 Pa = 60 kPa. Somando a atmosfera, P_abs = 100 + 60 = 160 kPa."
        ),
    },
    {
        "gatilhos": ["energia mecanica", "trabalho", "cravacao", "bate-estacas", "potencia mecanica", "estatica"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Física — Mecânica, Hidrostática & Energia"],
        "unidades_chave": ["J", "kJ", "N", "kN", "m"],
        "conceito": "Conservação da Energia Mecânica & Trabalho de Força Resistente",
        "formula": "E_p = m·g·h  |  E_c = (1/2)·m·v²  |  τ = F_média · d = ΔE_mec",
        "pratica_obra": (
            "Ponte para Engenharia Civil: no bate-estacas de gravidade para fundações profundas, a energia potencial "
            "m·g·h do pilão em queda livre converte-se em trabalho resistente (nega/penetração da estaca no solo), "
            "fundamentando fórmulas dinâmicas de cravação."
        ),
        "pergunta_obra": (
            "Um pilão de 2.000 kg cai livremente de h = 1,5 m (g = 10 m/s²) e crava uma estaca em d = 0,05 m (5 cm). "
            "Desprezando perdas, qual a força média resistente do solo em kN?"
        ),
        "gabarito_obra": (
            "A energia disponível é E_p = 2000 × 10 × 1,5 = 30.000 J = 30 kJ. Igualando τ = F·d = 30.000 J, "
            "temos F = 30.000 / 0,05 = 600.000 N = 600 kN."
        ),
    },
    {
        "gatilhos": ["dilatacao", "junta", "termologia", "calorimetria", "ponte", "variacao termica"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Física — Termologia, Ondas & Eletricidade"],
        "unidades_chave": ["mm", "m", "°C", "J"],
        "conceito": "Dilatação Térmica Linear & Folga de Juntas Estruturais",
        "formula": "ΔL = L₀ · α · ΔT  |  Q = m · c · ΔT",
        "pratica_obra": (
            "Ponte para Engenharia Civil: tabuleiros de pontes e viadutos de concreto ou aço expandem no verão e "
            "contraem no inverno; sem juntas de dilatação dimensionadas por ΔL = L₀·α·ΔT, surgem tensões térmicas "
            "capazes de fissurar apoios e aparelhos de neoprene."
        ),
        "pergunta_obra": (
            "Um tabuleiro de ponte de L₀ = 50 m em concreto (α = 1,2 × 10⁻⁵ °C⁻¹) sofre variação térmica ΔT = 30 °C. "
            "Qual é a dilatação linear ΔL em milímetros?"
        ),
        "gabarito_obra": (
            "ΔL = 50 × 1,2×10⁻⁵ × 30 = 0,018 m = 18 mm. A junta deve prever folga superior a 18 mm."
        ),
    },
    {
        "gatilhos": ["circuito", "ohm", "potencia eletrica", "disjuntor", "nbr 5410", "eletricidade", "corrente"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Física — Termologia, Ondas & Eletricidade"],
        "unidades_chave": ["W", "kW", "V", "A", "Ω"],
        "conceito": "Leis de Ohm, Potência Elétrica & Circuitos Paralelos (Base NBR 5410)",
        "formula": "U = R · I  |  P = U · I  |  1/R_eq = Σ(1/R_i)",
        "pratica_obra": (
            "Ponte para Engenharia Civil: em instalações elétricas prediais (NBR 5410), tomadas e iluminação operam "
            "em paralelo sob tensão nominal fixa (127 V ou 220 V); calcular I = P/U define a bitola do cabo de cobre "
            "e a corrente nominal do disjuntor termomagnético."
        ),
        "pergunta_obra": (
            "Um chuveiro de 5.500 W opera em 220 V. Qual é a corrente elétrica solicitada no circuito em Ampères (A) "
            "e qual disjuntor comercial imediato (25 A ou 32 A) é seguro?"
        ),
        "gabarito_obra": (
            "Pela relação P = U·I, temos I = 5500 / 220 = 25 A. Para evitar desarme térmico no limite nominal, "
            "adota-se o disjuntor de 32 A com cabo compatível."
        ),
    },
    {
        "gatilhos": ["estequiometria", "ph", "carbonatacao", "hidratacao", "cimento", "alcalinidade", "quimica"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Química Geral, Materiais & Eletroquímica"],
        "unidades_chave": ["mol", "g/mol", "pH", "kg"],
        "conceito": "Estequiometria de Materiais & Química do Concreto (pH e Carbonatação)",
        "formula": "n = m / M  |  Ca(OH)₂ + CO₂ -> CaCO₃ + H₂O  |  pH = -log[H⁺]",
        "pratica_obra": (
            "Ponte para Engenharia Civil: a hidratação do cimento Portland gera Ca(OH)₂, mantendo o concreto com pH ~ 12,5 "
            "(camada passivadora do aço). Quando CO₂ penetra pelos poros (carbonatação), o pH cai para ~9 e "
            "despassiva a armadura, abrindo caminho para corrosão."
        ),
        "pergunta_obra": (
            "Na reação estequiométrica Ca(OH)₂ (74 g/mol) + CO₂ (44 g/mol) -> CaCO₃ + H₂O, quantos gramas de CO₂ "
            "são necessários para carbonatar completamente 148 g de Ca(OH)₂?"
        ),
        "gabarito_obra": (
            "148 g de Ca(OH)₂ correspondem a 148 / 74 = 2 mol. Como a estequiometria é 1:1, consomem-se 2 mol de CO₂, "
            "isto é, 2 × 44 = 88 g de CO₂."
        ),
    },
    {
        "gatilhos": ["eletroquimica", "corrosao", "pilha", "anodo", "catodo", "potencial de reducao", "galvanica"],
        "eixo": "Base Vestibular",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Química Geral, Materiais & Eletroquímica"],
        "unidades_chave": ["V", "mV", "mol"],
        "conceito": "Eletroquímica, Pilha Galvânica & Corrosão de Armaduras",
        "formula": "ΔE° = E°_catodo(maior) - E°_anodo(menor) > 0  |  Ânodo oxida",
        "pratica_obra": (
            "Ponte para Engenharia Civil: ao encostar aço carbono e metal mais nobre ou criar zonas com teores "
            "distintos de oxigênio/cloretos no concreto, forma-se uma pilha galvânica onde o ânodo (menor E°) "
            "oxida e perde seção resistente, causando fissuração por expansão dos óxidos."
        ),
        "pergunta_obra": (
            "Dados E°(Zn²⁺/Zn) = -0,76 V e E°(Fe²⁺/Fe) = -0,44 V, em um contato elétrico aço-zinco (aço galvanizado), "
            "qual metal atua como ânodo de sacrifício e qual é a ddp padrão ΔE° da pilha?"
        ),
        "gabarito_obra": (
            "O zinco tem menor potencial de redução (-0,76 V < -0,44 V), logo atua como ânodo (oxida protegendo o ferro). "
            "A ddp vale ΔE° = -0,44 - (-0,76) = +0,32 V."
        ),
    },
    {
        "gatilhos": ["proposta de intervencao", "competencia 5", "enem", "saneamento", "agente", "detalhamento"],
        "eixo": "Linguagens & Sociedade",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Redação Dissertativo-Argumentativa & Infraestrutura"],
        "unidades_chave": ["%", "hab"],
        "conceito": "Competência V ENEM — Os 5 Elementos da Proposta de Intervenção",
        "formula": "Intervenção Completa = Agente + Ação + Meio/Modo + Efeito/Finalidade + Detalhamento",
        "pratica_obra": (
            "Ponte para Engenharia Civil: redigir uma proposta de intervenção completa em saneamento ou mobilidade "
            "treina a mesma clareza executiva de um termo de referência de obra pública: quem executa (agente), "
            "o que constrói/implanta (ação), com qual recurso/método (meio), para qual meta (efeito) e em qual recorte (detalhamento)."
        ),
        "pergunta_obra": (
            "Por que a frase 'O governo deve investir em saneamento para melhorar a saúde' perde pontos na Competência V "
            "e quais elementos concretos precisam ser acrescentados?"
        ),
        "gabarito_obra": (
            "Ela traz apenas Agente ('governo'), Ação genérica ('investir') e Efeito vago ('melhorar a saúde'), faltando "
            "Meio/Modo (ex.: por meio de emendas e parcerias técnicas para redes coletoras e ETEs) e Detalhamento específico."
        ),
    },
    {
        "gatilhos": ["tese", "repertorio", "coesao", "drenagem urbana", "mobilidade", "argumentacao"],
        "eixo": "Linguagens & Sociedade",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Redação Dissertativo-Argumentativa & Infraestrutura"],
        "unidades_chave": ["%", "mm"],
        "conceito": "Tese Causal, Repertório Produtivo & Coesão em Infraestrutura Urbana",
        "formula": "Tese (Problema + 2 Causas) -> D1 (Causa 1 + Repertório) -> D2 (Causa 2 + Dado)",
        "pratica_obra": (
            "Ponte para Engenharia Civil: diagnosticar enchentes urbanas ou déficit habitacional exige separar causa "
            "estrutural (impermeabilização excessiva do solo e subdimensionamento de galerias) de consequência, "
            "sustentando relatórios técnicos e perícias com evidências verificáveis."
        ),
        "pergunta_obra": (
            "Ao defender uma tese sobre alagamentos urbanos, como transformar um exemplo genérico em argumento causal "
            "produtivo conectado à infraestrutura de drenagem?"
        ),
        "gabarito_obra": (
            "Articulando a causa física/institucional (ocupação desordenada de várzeas e baixa permeabilidade do pavimento) "
            "ao efeito mensurável (redução da infiltração e sobrecarga da macrodrenagem), amparado por repertório ou dado."
        ),
    },
    {
        "gatilhos": ["grafico", "taxa de variacao", "inclinacao da reta", "hidrograma", "curva idf", "leitura de grafico"],
        "eixo": "Linguagens & Modelagem",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Interpretação Técnica, Gráficos & Modelagem"],
        "unidades_chave": ["m3/s", "mm/h", "min", "h"],
        "conceito": "Leitura de Gráficos, Taxa de Variação & Área sob Curva (Hidrogramas)",
        "formula": "Taxa Média = Δy / Δx  |  Volume Escoado = ∫ Q(t) dt (área sob o hidrograma)",
        "pratica_obra": (
            "Ponte para Engenharia Civil: interpretar gráficos no vestibular prepara diretamente a leitura de hidrogramas "
            "de cheia (onde a inclinação é a aceleração da vazão e a área é o volume de reservação de piscinões) "
            "e curvas tensão-deformação."
        ),
        "pergunta_obra": (
            "Em um hidrograma triangular simétrico, a vazão parte de 0 m³/s, atinge pico de 12 m³/s em t = 1 h (3.600 s) "
            "e retorna a 0 m³/s em t = 2 h (7.200 s). Qual o volume total escoado em m³?"
        ),
        "gabarito_obra": (
            "A área do triângulo é V = (base × altura) / 2 = (7.200 s × 12 m³/s) / 2 = 43.200 m³."
        ),
    },
    {
        "gatilhos": ["analise dimensional", "conversao", "vazao", "regra de tres", "proporcionalidade", "unidades si"],
        "eixo": "Linguagens & Modelagem",
        "periodos": ["P0"],
        "disciplinas_alvo": ["Interpretação Técnica, Gráficos & Modelagem"],
        "unidades_chave": ["L/s", "m3/h", "kN/m2", "MPa"],
        "conceito": "Análise Dimensional & Conversão Segura de Grandezas Compostas",
        "formula": "1 m³ = 1.000 L  |  1 h = 3.600 s  |  1 MPa = 1.000 kPa = 1.000 kN/m²",
        "pratica_obra": (
            "Ponte para Engenharia Civil: erros de conversão entre L/s e m³/h no bombeamento de água ou entre MPa e "
            "kN/m² em resistências de concreto provocam falhas de fator 1.000 em pedidos de bomba e dimensionamento."
        ),
        "pergunta_obra": (
            "Uma bomba de recalque opera a 5 L/s. Qual é essa vazão em m³/h e quanto tempo leva para encher "
            "um reservatório de 36 m³?"
        ),
        "gabarito_obra": (
            "5 L/s = 0,005 m³/s × 3.600 s/h = 18 m³/h. Para encher 36 m³, o tempo necessário é 36 / 18 = 2 horas."
        ),
    },
]

__all__ = [
    "AREAS_SISU_VALIDAS",
    "ROTULOS_AREAS_SISU",
    "PESOS_SISU_PRESETS",
    "FICHAS_P0_VESTIBULAR",
    "calcular_simulacao_sisu",
]
