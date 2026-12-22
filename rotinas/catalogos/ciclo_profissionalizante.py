"""
CATÁLOGO DE FICHAS TÉCNICAS — CICLO PROFISSIONALIZANTE (`P4` a `P7`): `ciclo_profissionalizante.py`
===================================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Contém 22 fichas matematicamente auditadas de Resistência dos Materiais,
Análise Estrutural, Mecânica dos Solos, Hidráulica, Hidrologia, Materiais,
Concreto Armado I, Tecnologia da Construção I/II, Instalações Hidrossanitárias/Elétricas
e Estradas/Projeto Geométrico, enriquecidas com `onde_vira_obra`, `periodos`, `disciplinas_alvo` e `unidades_chave`.
"""

from __future__ import annotations

from typing import Any, Dict, List

FICHAS_CICLO_PROFISSIONALIZANTE: List[Dict[str, Any]] = [
    {
        "gatilhos": ["flexão", "flexao", "momento fletor", "inércia", "inercia", "linha neutra"],
        "eixo": "Resistência dos Materiais II",
        "periodos": ["P4", "P5", "P6"],
        "disciplinas_alvo": [
            "Resistência dos Materiais I",
            "Resistência dos Materiais II",
            "Estruturas de Concreto Armado I",
        ],
        "unidades_chave": ["MPa", "kN·m", "cm⁴", "mm"],
        "conceito": "Tensão Normal na Flexão de Vigas",
        "formula": "σ = (M · y) / I   [onde I = (b · h³) / 12 para seção retangular]",
        "pratica_obra": (
            "Explica por que vigas são montadas 'em pé' (altura h maior que a base b): "
            "como a altura h entra ao CUBO na inércia (h³), dobrar a altura multiplica a rigidez "
            "por 8, reduzindo flechas excessivas que trincariam alvenarias na obra."
        ),
        "onde_vira_obra": (
            "Pré-dimensionamento de vigas de concreto armado (h ≈ L/10 a L/12) e conferência de posição das fôrmas antes da concretagem."
        ),
        "pergunta_obra": (
            "No canteiro, um mestre sugeriu deitar uma viga de 15x40 cm para 40x15 cm a fim de "
            "esconder no forro. Usando a fórmula da inércia I = b·h³/12, o que acontece com a "
            "tensão e a flecha da viga?"
        ),
        "gabarito_obra": (
            "A inércia cai drasticamente (de 15·40³/12 = 80.000 cm⁴ para 40·15³/12 = 11.250 cm⁴, "
            "7,11 vezes menor!). A tensão normal σ e a deformação disparam, podendo causar "
            "fissuração severa ou ruína."
        ),
    },
    {
        "gatilhos": ["cisalhamento", "cortante", "estribos", "estribo", "zhuravskii", "esforço cortante"],
        "eixo": "Resistência dos Materiais II / Concreto",
        "periodos": ["P4", "P5", "P6"],
        "disciplinas_alvo": [
            "Resistência dos Materiais I",
            "Resistência dos Materiais II",
            "Estruturas de Concreto Armado I",
        ],
        "unidades_chave": ["MPa", "kN", "cm⁴", "NBR 6118"],
        "conceito": "Tensão de Cisalhamento Transversal (Zhuravskii)",
        "formula": "τ = (V · Q) / (I · b)   [τ_máx = 1,5 · (V / A) em seção retangular]",
        "pratica_obra": (
            "O esforço cortante V é máximo perto dos apoios (pilares). É por isso que na armação "
            "de vigas na obra os estribos ficam mais próximos (menor espaçamento) junto aos pilares, "
            "'costurando' as fissuras diagonais a 45°."
        ),
        "onde_vira_obra": (
            "Conferência de bitola, espaçamento e fechamento de ganchos dos estribos junto aos apoios de vigas e consolos curtos."
        ),
        "pergunta_obra": (
            "Por que as fissuras inclinadas de 45° perto dos pilares de apoio são consideradas "
            "muito mais perigosas na obra do que pequenas fissuras verticais no meio do vão?"
        ),
        "gabarito_obra": (
            "Porque indicam ruptura por esforço cortante (cisalhamento), que é brusca e frágil "
            "(sem aviso prévio), diferente da flexão no meio do vão que costuma avisar com flechas. "
            "Previne-se conferindo rigorosamente bitola e espaçamento dos estribos nos apoios."
        ),
    },
    {
        "gatilhos": ["flambagem", "euler", "esbeltez", "pilar", "carga crítica", "carga critica"],
        "eixo": "Resistência dos Materiais II",
        "periodos": ["P5", "P6", "P7"],
        "disciplinas_alvo": [
            "Resistência dos Materiais II",
            "Estruturas de Concreto Armado II",
        ],
        "unidades_chave": ["kN", "MPa", "cm⁴", "GPa"],
        "conceito": "Instabilidade e Flambagem de Pilares (Fórmula de Euler)",
        "formula": "P_cr = (π² · E · I_mín) / L_e²   [λ = L_e / r_mín]",
        "pratica_obra": (
            "Um pilar esbelto (alto e fino) não rompe por esmagamento do material, mas 'entorta' "
            "lateralmente ao redor do eixo de MENOR inércia (I_mín). Na obra, escoras metálicas "
            "de laje com pé-direito duplo precisam de travamento horizontal no meio para cortar L_e pela metade (multiplicando P_cr por 4!)."
        ),
        "onde_vira_obra": (
            "Travamento espacial de cimbramentos com pé-direito duplo e orientação do eixo de maior inércia de pilares na planta de locação."
        ),
        "pergunta_obra": (
            "Durante a concretagem de uma laje com pé-direito duplo (6 m), como o travamento "
            "horizontal das escoras a meia altura (3 m) altera a carga crítica de flambagem de Euler?"
        ),
        "gabarito_obra": (
            "Reduz o comprimento efetivo de flambagem L_e pela metade (de 6 m para 3 m). Como L_e "
            "está ao quadrado no denominador, a carga crítica P_cr aumenta 4 vezes, evitando o colapso do cimbramento."
        ),
    },
    {
        "gatilhos": ["mohr", "tensões principais", "tensoes principais", "estado plano"],
        "eixo": "Resistência dos Materiais II",
        "periodos": ["P5", "P6"],
        "disciplinas_alvo": [
            "Resistência dos Materiais II",
            "Mecânica dos Solos II",
        ],
        "unidades_chave": ["MPa", "kPa", "σ", "τ"],
        "conceito": "Estado Plano de Tensões e Círculo de Mohr",
        "formula": "σ₁,₂ = (σx + σy)/2 ± √[((σx - σy)/2)² + τxy²]",
        "pratica_obra": (
            "Permite descobrir o ângulo exato onde a tração máxima (σ₁) vai atuar na peça, "
            "mesmo quando o carregamento externo parece simples — orientando onde posicionar "
            "a armadura resistente à tração no concreto."
        ),
        "onde_vira_obra": (
            "Diagnóstico de fissuras inclinadas em paredes-diafragma, vigas-parede e ensaios triaxiais de maciços terrosos."
        ),
        "pergunta_obra": (
            "Qual a utilidade prática de encontrar as tensões principais σ₁ e σ₂ pelo Círculo de Mohr "
            "antes de detalhar um elemento estrutural?"
        ),
        "gabarito_obra": (
            "Identificar o valor extremo de tração/compressão e o plano (ângulo θ) em que ocorrem, "
            "garantindo que o aço ou o material resista na direção crítica onde o elemento realmente tende a fissurar."
        ),
    },
    {
        "gatilhos": ["hiperestática", "hiperestatica", "cross", "rigidez", "engaste", "pórtico", "portico", "deslocamentos"],
        "eixo": "Análise Estrutural / Hiperestática",
        "periodos": ["P5", "P6"],
        "disciplinas_alvo": [
            "Análise Estrutural / Hiperestática",
            "Análise Estrutural II (Hiperestática)",
        ],
        "unidades_chave": ["kN·m", "E·I", "rad", "m"],
        "conceito": "Distribuição de Momentos em Estruturas Hiperestáticas (Cross)",
        "formula": "k_barra = 4·E·I / L (biengastada)  |  CD_i = k_i / Σk_nó",
        "pratica_obra": (
            "Em estruturas hiperestáticas, 'quem é mais rígido puxa mais esforço para si'. "
            "Na obra, se você aumenta a seção de uma viga ou pilar sem recalcular o pórtico, "
            "ele absorve momentos fletores maiores dos vizinhos e pode sobrecarregar a fundação."
        ),
        "onde_vira_obra": (
            "Compatibilização de alterações de seção em pórticos contínuos de edifícios e detalhamento de armadura negativa sobre pilares."
        ),
        "pergunta_obra": (
            "Em um nó de pórtico contínuo analisado pelo Processo de Cross, qual barra absorve "
            "a maior parcela do momento desequilibrado?"
        ),
        "gabarito_obra": (
            "A barra com maior coeficiente de rigidez rotacional k (maior módulo E, maior inércia I "
            "ou menor comprimento L), pois seu coeficiente de distribuição CD = k_i / Σk é proporcional à rigidez."
        ),
    },
    {
        "gatilhos": ["tensão efetiva", "tensao efetiva", "terzaghi", "poropressão", "poropressao", "lençol freático", "lencol freatico"],
        "eixo": "Mecânica dos Solos",
        "periodos": ["P5", "P6", "P7"],
        "disciplinas_alvo": [
            "Mecânica dos Solos I",
            "Mecânica dos Solos II",
            "Mecânica dos Solos I e II",
            "Fundações e Obras de Contenção",
        ],
        "unidades_chave": ["kPa", "kN/m³", "m", "σ'"],
        "conceito": "Princípio das Tensões Efetivas de Terzaghi",
        "formula": "σ' = σ - u   [onde σ = Σ(γ · z)  e  u = γ_w · h_w]",
        "pratica_obra": (
            "A água nos poros (poropressão u) NÃO resiste a cisalhamento; quem segura a obra é o "
            "contato grão a grão (σ'). Quando chove forte num talude ou sobe o lençol freático, "
            "'u' sobe, 'σ'' despenca e o barranco desliza! Por isso drenos e rebaixamento de lençol salvam obras."
        ),
        "onde_vira_obra": (
            "Projeto de rebaixamento temporário de lençol freático (ponteiras filtrantes) e drenagem subsuperficial de encostas."
        ),
        "pergunta_obra": (
            "Usando a equação de Terzaghi (σ' = σ - u), explique fisicamente por que a maioria dos "
            "deslizamentos de encostas e taludes de obra acontece após chuvas intensas."
        ),
        "gabarito_obra": (
            "A infiltração eleva a poropressão da água nos vazios (u) e satura o solo. Com o aumento "
            "de u, a tensão efetiva grão a grão (σ' = σ - u) cai, reduzindo drasticamente a resistência "
            "ao cisalhamento do maciço até a ruptura."
        ),
    },
    {
        "gatilhos": ["mohr-coulomb", "coesão", "coesao", "ângulo de atrito", "angulo de atrito", "cisalhamento do solo", "talude"],
        "eixo": "Mecânica dos Solos / Geotecnia",
        "periodos": ["P5", "P6", "P7"],
        "disciplinas_alvo": [
            "Mecânica dos Solos I",
            "Mecânica dos Solos II",
            "Mecânica dos Solos I e II",
            "Fundações e Obras de Contenção",
        ],
        "unidades_chave": ["kPa", "φ'", "c'", "NR-18"],
        "conceito": "Critério de Ruptura de Mohr-Coulomb nos Solos",
        "formula": "τ_r = c' + σ' · tan(φ')",
        "pratica_obra": (
            "Areias puras têm coesão quase zero (c' ≈ 0) e se sustentam só pelo atrito entre grãos (φ'); "
            "já argilas têm coesão (c'), permitindo cortes verticais temporários na vala — mas se saturarem "
            "sem escoramento de vala, colapsam soterrando operários (NR-18 exige escoramento!)."
        ),
        "onde_vira_obra": (
            "Escoramento obrigatório de valas de saneamento com profundidade acima de 1,25 m (NR-18) e retaludamento de cortes viários."
        ),
        "pergunta_obra": (
            "Na equação τ_r = c' + σ'·tan(φ'), qual a diferença prática de comportamento na escavação "
            "de uma vala em areia seca (c' = 0) versus argila coesiva?"
        ),
        "gabarito_obra": (
            "Na areia seca (c' = 0), sem confinamento (σ' = 0 na face livre), τ_r = 0 e o talude desmorona "
            "até atingir seu ângulo de repouso (φ'). Na argila, a parcela c' sustenta paredes íngremes a curto "
            "prazo, mas exige escoramento porque a perda de sucção/aumento de poropressão anula a estabilidade."
        ),
    },
    {
        "gatilhos": ["compactação", "compactacao", "proctor", "umidade ótima", "umidade otima", "aterro", "índice de vazios"],
        "eixo": "Mecânica dos Solos / Terraplenagem",
        "periodos": ["P5", "P6", "P7", "P8"],
        "disciplinas_alvo": [
            "Mecânica dos Solos I",
            "Mecânica dos Solos I e II",
            "Estradas e Projeto Geométrico de Transportes",
            "Pavimentação Rodoviária e Urbana",
        ],
        "unidades_chave": ["kN/m³", "g/cm³", "%", "NBR 7182"],
        "conceito": "Compactação de Solos e Ensaio de Proctor",
        "formula": "γ_d = γ / (1 + w)   |   GC (%) = (γ_d,campo / γ_d,máx) × 100 ≥ 95% a 100%",
        "pratica_obra": (
            "No aterro de piso industrial ou rodovia, jogar água demais ('ramo úmido') ou compactar "
            "seco demais impede atingir o peso específico seco máximo (γ_d,máx). Na obra, controla-se a "
            "espessura da camada (20 cm) com rolo pé-de-carneiro (argila) ou vibratório liso (areia)."
        ),
        "onde_vira_obra": (
            "Liberação de camadas de terraplenagem com frasco de areia/speedy exigindo Grau de Compactação GC >= 95% a 100%."
        ),
        "pergunta_obra": (
            "Por que não basta passar o rolo compactador dezenas de vezes num aterro se o solo estiver "
            "muito seco ou encharcado em relação à umidade ótima (w_ot)?"
        ),
        "gabarito_obra": (
            "Muito seco, o atrito alto entre partículas impede a acomodação; muito úmido, a água ocupa os "
            "vazios (incompressível) e amortece a energia do rolo. Só perto de w_ot a água lubrifica os grãos "
            "para expulsar o ar e atingir o Grau de Compactação de projeto."
        ),
    },
    {
        "gatilhos": ["recalque", "adensamento", "permeabilidade", "darcy", "argila mole"],
        "eixo": "Mecânica dos Solos II / Fundações",
        "periodos": ["P5", "P6", "P7"],
        "disciplinas_alvo": [
            "Mecânica dos Solos I",
            "Mecânica dos Solos II",
            "Mecânica dos Solos I e II",
            "Fundações e Obras de Contenção",
        ],
        "unidades_chave": ["cm/s", "m/s", "mm", "kPa"],
        "conceito": "Permeabilidade (Lei de Darcy) e Adensamento Primário",
        "formula": "Q = k · i · A  (Darcy)   |   ΔH = [H₀ / (1 + e₀)] · C_c · log₁₀(σ'_vf / σ'_v0)",
        "pratica_obra": (
            "Em areias (k alto), a água sai na hora e o recalque termina durante a obra. Em argilas "
            "moles (k baixíssimo), a água demora ANOS para sair, fazendo o prédio recalcar lentamente "
            "depois de entregue e trincar paredes se a fundação não for dimensionada para isso."
        ),
        "onde_vira_obra": (
            "Aterros de pré-carga com geodrenos verticais sobre argilas moles portuárias/litorâneas e monitoramento de pinos de recalque."
        ),
        "pergunta_obra": (
            "Por que prédios apoiados sobre camadas de argila saturada continuam apresentando recalques "
            "anos após o fim da construção, enquanto em areias o recalque é quase imediato?"
        ),
        "gabarito_obra": (
            "Devido ao baixíssimo coeficiente de permeabilidade (k) da argila: o adensamento depende da "
            "expulsão lenta da água dos poros para dissipar o excesso de poropressão e transferir carga ao esqueleto sólido."
        ),
    },
    {
        "gatilhos": ["bernoulli", "perda de carga", "hazen-williams", "darcy-weisbach", "tubulação", "tubulacao", "pressão", "vazão", "vazao"],
        "eixo": "Hidráulica Geral e Aplicada",
        "periodos": ["P0", "P4", "P5", "P6"],
        "disciplinas_alvo": [
            "Física — Mecânica, Hidrostática & Energia",
            "Fenômenos de Transporte",
            "Hidráulica Geral e Condutos",
            "Hidráulica Geral e Aplicada",
            "Instalações Hidrossanitárias Prediais",
        ],
        "unidades_chave": ["mca", "kPa", "m³/s", "L/s", "NBR 5626"],
        "conceito": "Conservação de Energia (Bernoulli) e Perda de Carga em Tubos",
        "formula": "P₁/γ + V₁²/2g + z₁ = P₂/γ + V₂²/2g + z₂ + Δh   |   Δh = f·(L/D)·(V²/2g)",
        "pratica_obra": (
            "Cada joelho de 90°, registro gaveta ou redução brusca de diâmetro na tubulação do prédio "
            "'rouba' pressão disponível (perda localizada + contínua). Excesso de conexões no último "
            "andar abaixo da caixa d'água faz o chuveiro pingar sem pressão mínima da NBR 5626!"
        ),
        "onde_vira_obra": (
            "Traçado de barriletes e prumadas prediais substituindo curvas curtas e registros gaveta estrangulados por traçados limpos."
        ),
        "pergunta_obra": (
            "No último pavimento abaixo do reservatório superior, o cliente reclama de pouca pressão no "
            "chuveiro. Pela equação de Bernoulli com perda de carga, quais 2 decisões de obra/projeto resolvem isso?"
        ),
        "gabarito_obra": (
            "1) Aumentar o diâmetro D da coluna/ramal (pois Δh é inversamente proporcional a D⁵ para uma mesma vazão Q) "
            "e substituir joelhos de 90° por curvas longas (reduzindo Δh); ou 2) elevar a cota z₁ do reservatório / instalar pressurizador."
        ),
    },
    {
        "gatilhos": ["manning", "canal", "escoamento livre", "drenagem", "raio hidráulico", "raio hidraulico"],
        "eixo": "Hidráulica de Condutos Livres / Drenagem",
        "periodos": ["P5", "P6", "P8"],
        "disciplinas_alvo": [
            "Hidráulica Geral e Condutos",
            "Hidráulica Geral e Aplicada",
            "Hidrologia e Drenagem Urbana",
            "Saneamento Básico (Água e Esgoto)",
        ],
        "unidades_chave": ["m³/s", "m/m", "R_h", "m²"],
        "conceito": "Escoamento Livre em Canais e Galerias (Equação de Manning)",
        "formula": "Q = (1 / n) · A · R_h^(2/3) · I^(1/2)   [onde R_h = A / P_molhado]",
        "pratica_obra": (
            "Usada para dimensionar sarjetas, canaletas de drenagem de canteiro e galerias pluviais. "
            "Um canal sujo com mato/entulho aumenta a rugosidade 'n', derruba a vazão Q e faz a "
            "drenagem transbordar na primeira tempestade."
        ),
        "onde_vira_obra": (
            "Dimensionamento e manutenção preventiva de descidas d'água de taludes, sarjetas e galerias celulares pluviais."
        ),
        "pergunta_obra": (
            "Pela fórmula de Manning, o que ocorre com a capacidade de vazão Q de uma canaleta de drenagem "
            "de concreto liso (n = 0,013) quando acumula pedrisco e vegetação (n = 0,030)?"
        ),
        "gabarito_obra": (
            "Como a vazão Q é inversamente proporcional ao coeficiente de rugosidade n, a capacidade de "
            "escoamento cai para menos da metade (0,013 / 0,030 ≈ 43%), causando alagamento e erosão na obra."
        ),
    },
    {
        "gatilhos": ["concreto", "abrams", "água/cimento", "agua/cimento", "a/c", "slump", "abatimento", "fck", "traço", "traco", "cimento"],
        "eixo": "Materiais de Construção Civil II / Concreto",
        "periodos": ["P4", "P5", "P6"],
        "disciplinas_alvo": [
            "Materiais de Construção Civil I",
            "Materiais de Construção Civil II",
            "Estruturas de Concreto Armado I",
        ],
        "unidades_chave": ["MPa", "NBR 6118", "NBR 12655", "NBR 7212", "mm"],
        "conceito": "Relação Água/Cimento (Lei de Abrams) e Controle Tecnológico",
        "formula": "f_c = A / (B ^ (a/c))   |   f_cd = f_ck / 1,4  (NBR 6118)",
        "pratica_obra": (
            "PROIBIDO batizar o concreto com água no caminhão-betoneira! Aumentar a relação água/cimento "
            "(a/c) deixa o concreto fácil de espalhar (aumenta o Slump), mas despenca exponencialmente o "
            "fck e aumenta a porosidade (corrosão da armadura). Se precisar de fluidez, usa-se aditivo plastificante!"
        ),
        "onde_vira_obra": (
            "Recebimento de caminhão-betoneira na obra: conferência de nota fiscal, horário de saída da central, slump test e moldagem NBR 5738."
        ),
        "pergunta_obra": (
            "O caminhão-betoneira chegou à obra com abatimento (Slump) abaixo do especificado em projeto. "
            "Por que você, como engenheiro, deve proibir a adição livre de água e o que deve fazer?"
        ),
        "gabarito_obra": (
            "Adicionar água eleva o fator a/c, reduzindo a resistência característica fck (Lei de Abrams) e "
            "a durabilidade. A conduta correta (NBR 7212/12655) é corrigir a trabalhabilidade com aditivo "
            "superplastificante dosado tecnicamente ou recusar a carga se fora da validade de pega."
        ),
    },
    {
        "gatilhos": ["domínio", "dominio", "nbr 6118", "linha neutra", "x/d", "flexão simples", "flexao simples", "concreto armado", "dúctil", "ductil"],
        "eixo": "Concreto Armado I",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Estruturas de Concreto Armado I",
            "Concreto Armado I",
            "Estruturas de Concreto Armado II",
        ],
        "unidades_chave": ["NBR 6118", "MPa", "CA-50", "x/d", "cm"],
        "conceito": "Flexão Simples e Domínios de Deformação 2, 3 e 4 (NBR 6118)",
        "formula": "x/d <= 0,45 (f_ck <= 50 MPa)   |   Domínio 2/3 (aço escoa antes) vs. Domínio 4 (frágil)",
        "pratica_obra": (
            "Em vigas de Concreto Armado (NBR 6118), manter x/d <= 0,45 garante ruptura dúctil (Domínio 2 ou 3): "
            "o aço escoa e a viga fissura e 'avisa' antes de colapsar. Se a viga ficar superarmada no Domínio 4 "
            "(x/d > 0,628 para CA-50), o concreto esmaga de forma súbita e explosiva sem aviso!"
        ),
        "onde_vira_obra": (
            "Revisão de detalhamento de vigas de transição fortemente solicitadas antes da montagem da gaiola de aço no canteiro."
        ),
        "pergunta_obra": (
            "No dimensionamento de uma viga de concreto C30 (CA-50) com altura útil d = 50 cm, a linha neutra "
            "resultou em x = 32 cm (x/d = 0,64). Por que a NBR 6118 proíbe executar essa viga sem armadura dupla ou aumento de altura?"
        ),
        "gabarito_obra": (
            "Com x/d = 0,64 (> 0,45 e > 0,628), a viga está no Domínio 4: o concreto atinge 3,5‰ e esmaga "
            "antes de o aço CA-50 escoar (ruptura frágil sem aviso). Deve-se aumentar a altura útil d, elevar fck ou adotar armadura dupla."
        ),
    },
    {
        "gatilhos": ["ancoragem", "aderência", "aderencia", "cobrimento", "caa", "agressividade", "lb", "c_nom", "corrosão", "corrosao"],
        "eixo": "Concreto Armado I",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Estruturas de Concreto Armado I",
            "Concreto Armado I",
            "Estruturas de Concreto Armado II",
        ],
        "unidades_chave": ["NBR 6118", "mm", "MPa", "CAA", "f_bd"],
        "conceito": "Comprimento de Ancoragem (lb) e Cobrimento Nominal (NBR 6118)",
        "formula": "l_b = (φ / 4) · (f_yd / f_bd)   |   c_nom = c_min + Δc  (CAA I a IV)",
        "pratica_obra": (
            "O cobrimento nominal (ex.: 25 mm em CAA I, 30 mm em CAA II, 40 mm em CAA III marinha para vigas/pilares) "
            "é o único escudo alcalino contra corrosão das armaduras. Sem espaçadores plásticos ('cocadas') e sem "
            "ancoragem suficiente nos apoios, a barra escorrega ou estoura o concreto em poucos anos."
        ),
        "onde_vira_obra": (
            "Ficha de Verificação de Serviço (FVS) pré-concretagem checando espaçadores plásticos, ganchos de ancoragem e transpasses."
        ),
        "pergunta_obra": (
            "Em uma obra litorânea (CAA III — agressividade forte), o mestre usou espaçadores de 20 mm nas vigas "
            "alegando 'economizar concreto'. Qual o risco estrutural e qual o cobrimento nominal exigido pela NBR 6118?"
        ),
        "gabarito_obra": (
            "Para vigas/pilares em CAA III (marinha/industrial), a NBR 6118 exige c_nom = 40 mm (o dobro de 20 mm). "
            "Reduzir para 20 mm acelera drasticamente a penetração de cloretos, gerando corrosão expansiva e lascamento precoce."
        ),
    },
    {
        "gatilhos": ["flecha", "linha elástica", "linha elastica", "els", "deslocamento", "l^4", "l4", "384", "5ql4", "serviço"],
        "eixo": "Resistência dos Materiais II",
        "periodos": ["P5", "P6"],
        "disciplinas_alvo": [
            "Resistência dos Materiais II",
            "Estruturas de Concreto Armado I",
            "Análise Estrutural I (Isostática)",
        ],
        "unidades_chave": ["mm", "kN/m", "L/250", "E·I"],
        "conceito": "Linha Elástica e Flecha Máxima em Vigas (Estado-Limite de Serviço)",
        "formula": "δ_máx = (5 · q · L⁴) / (384 · E · I)   |   Limite ELS ≈ L / 250",
        "pratica_obra": (
            "A flecha cresce com a QUARTA POTÊNCIA do vão (L⁴)! Dobrar o vão livre de uma viga sem aumentar "
            "a altura multiplica a flecha por 2⁴ = 16 vezes, causando fissuras em alvenarias, travamento de portas "
            "e sensação de piso 'mole' mesmo quando a viga não rompe por resistência."
        ),
        "onde_vira_obra": (
            "Definição de contraflecha em fôrmas de vigas/lajes de grande vão e sequência de encunhamento tardio de alvenarias."
        ),
        "pergunta_obra": (
            "Uma viga biapoiada de vão L = 4 m apresentava flecha de 5 mm. Se o arquiteto remover o pilar intermediário "
            "dobrando o vão para 8 m (mesma seção E·I e carga q), qual será a nova flecha elástica?"
        ),
        "gabarito_obra": (
            "Como δ_máx é proporcional a L⁴, dobrar o vão multiplica a flecha por 2⁴ = 16 vezes: "
            "δ_nova = 5 mm × 16 = 80 mm (8 cm!), violando completamente o limite de serviço L/250 = 32 mm."
        ),
    },
    {
        "gatilhos": ["torção", "torcao", "momento polar", "perfil aberto", "tubular", "j", "cisalhamento por torção"],
        "eixo": "Resistência dos Materiais II",
        "periodos": ["P5", "P6", "P8"],
        "disciplinas_alvo": [
            "Resistência dos Materiais II",
            "Estruturas Metálicas",
            "Estruturas de Concreto Armado II",
        ],
        "unidades_chave": ["kN·m", "MPa", "rad", "cm⁴"],
        "conceito": "Torção Uniforme: Seções Fechadas vs. Perfis Abertos",
        "formula": "τ_máx = (T · r) / J   |   θ = (T · L) / (G · J)   |   J_circ = π · d⁴ / 32",
        "pratica_obra": (
            "Em vigas de bordo com laje em balanço ou marquises, o momento torsor exige estribos fechados "
            "e seções fechadas (caixão/tubular). Um tubo circular fechado resiste dezenas de vezes mais à torção "
            "do que o mesmo tubo com uma fenda longitudinal aberta (perfil aberto)!"
        ),
        "onde_vira_obra": (
            "Armação de vigas de fachada que engastam marquises em balanço e escolha de perfis tubulares em passarelas."
        ),
        "pergunta_obra": (
            "Para suportar um torque elevado T em uma passarela metálica, por que uma seção tubular fechada "
            "é muito superior a um perfil 'U' ou 'I' aberto de mesma massa de aço?"
        ),
        "gabarito_obra": (
            "Na seção fechada forma-se um fluxo contínuo de cisalhamento (fórmula de Bredt) com constante de torção J "
            "muito elevada. No perfil aberto o fluxo não fecha e J cai proporcionalmente a t³, gerando grandes rotações θ e tensões τ."
        ),
    },
    {
        "gatilhos": ["método racional", "metodo racional", "hidrologia", "escoamento superficial", "runoff", "chuva", "intensidade", "bacia", "tempo de concentração"],
        "eixo": "Hidrologia & Drenagem Urbana",
        "periodos": ["P6", "P7", "P8"],
        "disciplinas_alvo": [
            "Hidrologia e Drenagem Urbana",
            "Hidrologia & Drenagem Urbana",
            "Estradas e Projeto Geométrico de Transportes",
        ],
        "unidades_chave": ["m³/s", "mm/h", "km²", "ha"],
        "conceito": "Método Racional para Vazão de Pico em Drenagem Pluvial",
        "formula": "Q (m³/s) = (C · i · A) / 3,6   [i em mm/h, A em km²]  ou  (C · i · A_ha) / 360",
        "pratica_obra": (
            "O fator 3,6 converte (mm/h × km²) diretamente para m³/s! Quando um bairro rural (C ≈ 0,25) é "
            "asfaltado e impermeabilizado (C ≈ 0,85), a vazão de pico de chuva mais que TRIPLICA sem cair uma "
            "gota a mais de chuva — sobrecarregando galerias e provocando alagamentos urbanos."
        ),
        "onde_vira_obra": (
            "Dimensionamento de bocas-de-lobo, galerias pluviais de loteamentos e reservatórios de amortecimento (piscinões condominiais)."
        ),
        "pergunta_obra": (
            "Uma microbacia urbana de A = 0,5 km² tem coeficiente de escoamento C = 0,80 e chuva de projeto "
            "i = 90 mm/h. Qual a vazão de pico Q (em m³/s) pelo Método Racional e o que acontece se C cair para 0,40 com pisos permeáveis?"
        ),
        "gabarito_obra": (
            "Q = (0,80 × 90 × 0,5) / 3,6 = 36 / 3,6 = 10,0 m³/s. Reduzindo C para 0,40 com soluções permeáveis "
            "e retenção, a vazão de pico cai pela metade para 5,0 m³/s, aliviando drasticamente a galeria pluvial."
        ),
    },
    {
        "gatilhos": [
            "alvenaria",
            "consumo de blocos",
            "argamassa de assentamento",
            "formas",
            "fôrmas",
            "cimbramento",
            "tcpo",
            "produtividade",
            "tecnologia da construcao i",
        ],
        "eixo": "Tecnologia da Construção Civil I",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Tecnologia da Construção Civil I",
            "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
        ],
        "unidades_chave": ["un/m²", "HH/m²", "TCPO", "SINAPI", "NBR 15696"],
        "conceito": "Tecnologia da Construção I: Consumo Modular de Alvenaria & Produtividade de Fôrmas (TCPO)",
        "formula": "N_blocos = 1 / [(L_b + e_j) · (H_b + e_j)]   |   HH_total = Q_serv · IP  (TCPO/SINAPI)",
        "pratica_obra": (
            "Comprar blocos sem considerar a junta modular (1 cm) ou a perda tecnológica (~5%) paralisa frentes "
            "de vedação ou gera entulho desnecessário. Da mesma forma, retirar escoras antes do ciclo mínimo "
            "de cura (reescoramento planejado pela ABNT NBR 15696) provoca flechas permanentes irreversíveis nas lajes jovens."
        ),
        "onde_vira_obra": (
            "Levantamento quantitativo de suprimentos (pedido de blocos/argamassa), dimensionamento de equipes de carpintaria e plano de reescoramento."
        ),
        "pergunta_obra": (
            "Para executar 200 m² líquidos de alvenaria com blocos cerâmicos de 14 × 19 × 39 cm (L_b = 0,39 m, H_b = 0,19 m), "
            "juntas de 1,0 cm (0,01 m) e perda de canteiro de 5%, quantos blocos devem ser pedidos? E quantas horas-homem (HH) "
            "consomem 150 m² de fôrmas com índice de produtividade IP = 0,80 HH/m²?"
        ),
        "gabarito_obra": (
            "N_blocos = 1 / [(0,39 + 0,01) × (0,19 + 0,01)] = 1 / (0,40 × 0,20) = 1 / 0,08 = 12,5 blocos/m². "
            "Com 200 m² e 5% de perda: 200 × 12,5 × 1,05 = 2.625 blocos. Para as fôrmas: 150 × 0,80 = 120 HH (15 diárias de 8 h)."
        ),
    },
    {
        "gatilhos": [
            "hidrossanitaria",
            "hidrossanitarias",
            "nbr 5626",
            "pesos relativos",
            "agua fria",
            "água fria",
            "barrilete",
            "pressao dinamica",
            "pressao estatica",
            "coluna de distribuicao",
        ],
        "eixo": "Instalações Hidrossanitárias Prediais",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Instalações Hidrossanitárias Prediais",
            "Hidráulica Geral e Condutos",
        ],
        "unidades_chave": ["NBR 5626", "NBR 8160", "L/s", "mca", "m/s"],
        "conceito": "Instalações Hidrossanitárias: Método dos Pesos Relativos & Pressões Limites (NBR 5626)",
        "formula": "Q (L/s) = 0,30 · √(ΣP)   |   V <= 3,0 m/s   |   P_din >= 1,0 mca (10 kPa)  e  P_est <= 40 mca (400 kPa)",
        "pratica_obra": (
            "Em edifícios residenciais, não se somam todas as vazões máximas simultaneamente: o método probabilístico "
            "dos pesos relativos (Q = 0,30·√ΣP) dimensiona prumadas econômicas mantendo velocidade V <= 3,0 m/s "
            "(evitando ruído e golpe de aríete) e instalando Válvula Redutora de Pressão (VRP) quando P_est supera 40 mca nos andares baixos."
        ),
        "onde_vira_obra": (
            "Dimensionamento de prumadas de água fria, posicionamento de estações redutoras de pressão (VRP) em torres altas e teste de estanqueidade."
        ),
        "pergunta_obra": (
            "Uma prumada predial de água fria alimenta aparelhos sanitários cuja soma de pesos relativos é ΣP = 100, "
            "em tubulação com diâmetro interno D = 50 mm (0,05 m). Qual a vazão provável Q (em L/s) e a velocidade V (em m/s) atende à NBR 5626?"
        ),
        "gabarito_obra": (
            "Q = 0,30 × √100 = 0,30 × 10 = 3,0 L/s (= 0,003 m³/s). Área interna A = π · 0,05² / 4 ≈ 0,0019635 m²; "
            "logo V = 0,003 / 0,0019635 ≈ 1,53 m/s <= 3,0 m/s, atendendo com folga ao limite acústico e hidráulico da ABNT NBR 5626."
        ),
    },
    {
        "gatilhos": [
            "impermeabilizacao",
            "impermeabilização",
            "nbr 9575",
            "manta asfaltica",
            "caimento",
            "junta de movimentacao",
            "junta de dessolidarizacao",
            "fachada ceramica",
            "tecnologia da construcao ii",
        ],
        "eixo": "Tecnologia da Construção Civil II",
        "periodos": ["P7", "P9"],
        "disciplinas_alvo": [
            "Tecnologia da Construção Civil II",
            "Patologia e Recuperação das Estruturas",
        ],
        "unidades_chave": ["NBR 9575", "NBR 13755", "%", "mm", "°C⁻¹"],
        "conceito": "Tecnologia da Construção II: Impermeabilização (NBR 9575), Caimento & Juntas Térmicas",
        "formula": "Δh = i · L  (caimento i >= 1% rumo aos ralos — NBR 9575)   |   ΔL = L · α · ΔT",
        "pratica_obra": (
            "Impermeabilização flexível (manta asfáltica) em lajes expostas falha quase sempre nos rodapés, ralos "
            "ou por água empoçada quando a regularização não respeita caimento mínimo rumo aos condutores (ABNT NBR 9575). "
            "Em fachadas e pisos externos, omitir juntas de movimentação acumula tensão térmica até desplacar placas cerâmicas (NBR 13755)."
        ),
        "onde_vira_obra": (
            "Mestras de regularização de lajes impermeabilizadas, teste de lâmina d'água de 72 h e locação de juntas elásticas em fachadas."
        ),
        "pergunta_obra": (
            "Em um terraço impermeabilizado com distância L = 8,0 m até o ralo, caimento i = 1,5% e espessura mínima de 2,0 cm junto ao ralo, "
            "qual a espessura da camada de regularização no ponto mais distante? E quanto dilata um pano de fachada de L = 6,0 m (α = 1,0×10⁻⁵ °C⁻¹) sob ΔT = 40 °C?"
        ),
        "gabarito_obra": (
            "Desnível Δh = 0,015 × 8,0 = 0,12 m = 12,0 cm; espessura na borda alta = 2,0 + 12,0 = 14,0 cm (espessura média 8,0 cm). "
            "Na fachada: ΔL = 6.000 mm × 1,0×10⁻⁵ × 40 = 2,4 mm, justificando juntas de movimentação preenchidas com selante elástico."
        ),
    },
    {
        "gatilhos": [
            "instalacoes eletricas",
            "instalações elétricas",
            "nbr 5410",
            "corrente de projeto",
            "queda de tensao",
            "queda de tensão",
            "disjuntor",
            "fator de potencia",
            "secao do condutor",
        ],
        "eixo": "Instalações Elétricas Prediais",
        "periodos": ["P7"],
        "disciplinas_alvo": [
            "Instalações Elétricas Prediais",
            "Física III (Eletromagnetismo Aplicado)",
        ],
        "unidades_chave": ["NBR 5410", "A", "V", "W", "mm²"],
        "conceito": "Instalações Elétricas Prediais: Corrente de Projeto, Queda de Tensão & Proteção (NBR 5410)",
        "formula": "I_B = P / (V · cosφ)   |   I_B <= I_n <= I_z   |   ΔV% = [(2 · ρ · L · I_B) / (S · V)] × 100%",
        "pratica_obra": (
            "Dimensionar cabos olhando apenas potência nominal sem o fator de potência (cosφ) nem a queda de tensão ΔV% "
            "sobreaquece condutores em eletrodutos embutidos! Pela ABNT NBR 5410, o disjuntor nominal I_n deve proteger "
            "a capacidade real do cabo corrigida por agrupamento/temperatura (I_B <= I_n <= I_z), somado ao DR de 30 mA em áreas molhadas."
        ),
        "onde_vira_obra": (
            "Montagem de quadros de distribuição (QDC), seleção de bitolas/disjuntores/DRs e inspeção termográfica de circuitos terminais."
        ),
        "pergunta_obra": (
            "Um circuito monofásico em 220 V alimenta carga de P = 4.400 W com cosφ = 0,80 a L = 28 m do quadro, usando cabo de cobre "
            "(ρ = 1/56 Ω·mm²/m) de seção S = 4,0 mm² (I_z = 32 A). Calcule I_B, ΔV% e verifique se um disjuntor I_n = 25 A atende à NBR 5410."
        ),
        "gabarito_obra": (
            "I_B = 4.400 / (220 × 0,80) = 4.400 / 176 = 25,0 A. Queda de tensão: ΔV = (2 × (1/56) × 28 × 25) / 4,0 = 25 / 4,0 = 6,25 V, "
            "logo ΔV% = (6,25 / 220) × 100% ≈ 2,84% <= 4,0%. A coordenação I_B (25 A) <= I_n (25 A) <= I_z (32 A) atende à ABNT NBR 5410."
        ),
    },
    {
        "gatilhos": [
            "projeto geometrico",
            "projeto geométrico",
            "curva horizontal",
            "superelevacao",
            "superelevação",
            "velocidade diretriz",
            "raio minimo",
            "raio mínimo",
            "atrito transversal",
        ],
        "eixo": "Infraestrutura & Transportes",
        "periodos": ["P7", "P8"],
        "disciplinas_alvo": [
            "Estradas e Projeto Geométrico de Transportes",
            "Topografia e Georreferenciamento",
            "Pavimentação Rodoviária e Urbana",
        ],
        "unidades_chave": ["DNIT", "km/h", "m", "%", "graus"],
        "conceito": "Projeto Geométrico de Estradas: Raio Mínimo de Curva Horizontal & Superelevação (DNIT)",
        "formula": "R_mín = V² / [127 · (e_máx + f_t)]   |   D = (π · R · AC°) / 180°  (Manual DNIT)",
        "pratica_obra": (
            "Na equação de equilíbrio centrífugo rodoviário, o raio mínimo cresce com o QUADRADO da velocidade diretriz (V²)! "
            "Executar a pista com superelevação transversal invertida ou menor que o projeto anula a parcela 'e' e joga "
            "caminhões para fora da curva sob pista molhada."
        ),
        "onde_vira_obra": (
            "Locação topográfica de estacas PC/PT de curvas horizontais, controle de inclinação transversal (superelevação) na pavimentação e sinalização."
        ),
        "pergunta_obra": (
            "Uma rodovia tem velocidade diretriz V = 80 km/h, superelevação máxima e_máx = 8% (0,08) e coeficiente de atrito transversal "
            "admissível f_t = 0,14. Qual o raio mínimo R_mín (em m) pelo critério do DNIT? E qual o desenvolvimento circular D para R = 240 m e AC = 45°?"
        ),
        "gabarito_obra": (
            "R_mín = 80² / [127 × (0,08 + 0,14)] = 6.400 / (127 × 0,22) = 6.400 / 27,94 ≈ 229,06 m (adotando R >= 230 m). "
            "Para R = 240 m e AC = 45°: D = (π × 240 × 45) / 180 = 60π ≈ 188,50 m."
        ),
    },
]
