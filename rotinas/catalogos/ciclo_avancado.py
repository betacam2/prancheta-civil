"""
CATÁLOGO DE FICHAS TÉCNICAS — CICLO AVANÇADO & OBRA (`P7` a `P10`): `ciclo_avancado.py`
=======================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Contém 15 fichas matematicamente auditadas de Contenções, Sondagem SPT,
Fundações (NBR 6122), Estruturas Metálicas (NBR 8800), Estruturas de Madeira (NBR 7190),
Concreto Protendido (NBR 6118), Pavimentação (CBR/DNIT), Saneamento (NBR 9649),
Pontes (NBR 7188), Planejamento/Orçamento (BDI/CPM), Segurança NR-18, Patologia (NBR 15575),
Perícias/Avaliações (NBR 14653), Ética/CREA/CONAMA 307 e Estágio Supervisionado & TCC.
"""

from __future__ import annotations

from typing import Any, Dict, List

FICHAS_CICLO_AVANCADO: List[Dict[str, Any]] = [
    {
        "gatilhos": ["empuxo", "rankine", "coulomb", "muro de arrimo", "ativo", "passivo", "ka", "kp", "barbacã", "barbaca"],
        "eixo": "Mecânica dos Solos II / Contenções",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Mecânica dos Solos II",
            "Fundações e Obras de Contenção",
            "Fundações e Obras de Terra",
        ],
        "unidades_chave": ["kN/m", "kPa", "kN/m³", "NBR 11682"],
        "conceito": "Empuxos de Terra Ativo e Passivo de Rankine (Muros de Arrimo)",
        "formula": "K_a = tan²(45° - φ'/2)   |   K_p = tan²(45° + φ'/2) = 1 / K_a   |   E_a = 0,5 · γ · H² · K_a",
        "pratica_obra": (
            "Todo muro de arrimo precisa de drenagem (barbacãs + colchão drenante de brita e geotêxtil)! "
            "A água acumulada atrás do muro não tem atrito interno (K = 1,0) e empurra com pressão hidrostática "
            "integral (γ_w · H), facilmente dobrando o empuxo total e tombando o muro em dias de chuva forte."
        ),
        "onde_vira_obra": (
            "Execução de colchão drenante, manta geotêxtil e tubos barbacãs no tardoz de muros de gravidade e cortinas atirantadas."
        ),
        "pergunta_obra": (
            "Para um solo arenoso com φ' = 30°, calcule os coeficientes K_a e K_p de Rankine e explique "
            "por que entupir os drenos (barbacãs) de um muro de arrimo pode causar tombamento."
        ),
        "gabarito_obra": (
            "Para φ' = 30°: K_a = tan²(45° - 15°) = tan²(30°) = 1/3 ≈ 0,333 e K_p = 1 / K_a = 3,0 (K_a · K_p = 1). "
            "Se os drenos entupirem, soma-se o empuxo hidrostático da água (K = 1,0, muito maior que K_a = 0,333), elevando o momento de tombamento."
        ),
    },
    {
        "gatilhos": ["spt", "nspt", "sondagem", "sapata", "estaca", "fundação", "fundacao", "bulbo de tensões", "bulbo"],
        "eixo": "Geotecnia / Fundações",
        "periodos": ["P6", "P7"],
        "disciplinas_alvo": [
            "Mecânica dos Solos II",
            "Fundações e Obras de Contenção",
            "Fundações e Obras de Terra",
        ],
        "unidades_chave": ["NBR 6484", "kPa", "N_SPT", "m"],
        "conceito": "Sondagem SPT, Bulbo de Tensões e Escolha Sapata vs. Estaca",
        "formula": "σ_adm (kPa) ≈ 20 · N_SPT  (estimativa preliminar)   |   Prof. Bulbo ≈ 1,5·B a 2·B",
        "pratica_obra": (
            "Nunca projete fundação sem sondagem SPT! Uma camada superficial dura (N_SPT = 15) sobre uma argila "
            "mole (N_SPT = 2) dentro do bulbo de tensões (~2× a largura B da sapata) gera recalques diferenciais "
            "severos — exigindo estacas profundas que atravessem o solo mole até o impenetrável."
        ),
        "onde_vira_obra": (
            "Programação do número mínimo de furos SPT (ABNT NBR 8036) e definição da cota de assentamento de sapatas ou ponta de estacas."
        ),
        "pergunta_obra": (
            "A sondagem SPT mostrou 2 m de areia média (N_SPT = 14) seguidos de 6 m de argila muito mole (N_SPT = 2) "
            "e lençol freático a 1,5 m. Por que usar sapatas rasas de B = 2,5 m seria arriscado nessa obra?"
        ),
        "gabarito_obra": (
            "O bulbo de tensões de uma sapata de B = 2,5 m atinge ~3,75 m a 5,0 m de profundidade, carregando "
            "diretamente a argila mole (N_SPT = 2) abaixo da crosta arenosa e provocando recalques excessivos. "
            "A solução segura é fundação profunda (estacas) apoiada na camada resistente inferior."
        ),
    },
    {
        "gatilhos": ["fundacao", "fundacoes", "sapata", "estaca", "nbr 6122", "tensao admissivel", "recalque"],
        "eixo": "Fundações e Obras de Contenção",
        "periodos": ["P7", "P9", "P10"],
        "disciplinas_alvo": [
            "Fundações e Obras de Contenção",
            "Fundações e Obras de Terra",
            "Pontes e Obras de Arte Especiais",
            "Trabalho de Conclusão de Curso (TCC)",
        ],
        "unidades_chave": ["NBR 6122", "kPa", "kN", "m²", "FS"],
        "conceito": "Capacidade de Carga de Fundações & Tensão Admissível (Terzaghi / NBR 6122)",
        "formula": "σ_adm = σ_rup / FS (FS ≥ 3 rasas)  |  A_sapata ≥ P / σ_adm",
        "pratica_obra": (
            "Pela ABNT NBR 6122, nunca se dimensiona uma sapata usando a tensão de ruptura do solo: aplica-se "
            "fator de segurança (FS ≥ 3 em fundações rasas) e verificam-se recalques diferenciais (ELS). "
            "Recalques desiguais entre pilares vizinhos causam trincas a 45° nas alvenarias e redistribuem momentos na estrutura."
        ),
        "onde_vira_obra": (
            "Inspeção do fundo de cava de sapatas antes do lastro de concreto magro e controle de nega/repique em estacas cravadas."
        ),
        "pergunta_obra": (
            "Um pilar descarrega P = 900 kN em um solo com tensão de ruptura σ_rup = 600 kPa (FS = 3). "
            "Qual a tensão admissível σ_adm e a área mínima da sapata (em m²)?"
        ),
        "gabarito_obra": (
            "σ_adm = 600 / 3 = 200 kPa (= 200 kN/m²). Área mínima: A = P / σ_adm = 900 / 200 = 4,50 m² "
            "(por exemplo, sapata quadrada de 2,15 m × 2,15 m = 4,62 m²)."
        ),
    },
    {
        "gatilhos": ["metalica", "metalicas", "nbr 8800", "esbeltez", "perfil", "flambagem local", "aco estrutural"],
        "eixo": "Estruturas Metálicas",
        "periodos": ["P8", "P9"],
        "disciplinas_alvo": [
            "Estruturas Metálicas",
            "Estruturas Metálicas & de Madeira",
            "Pontes e Obras de Arte Especiais",
        ],
        "unidades_chave": ["NBR 8800", "kN", "MPa", "cm", "f_y"],
        "conceito": "Estruturas Metálicas: Índice de Esbeltez e Compressão (NBR 8800)",
        "formula": "λ = (K · L) / r  |  N_c,Rd = (χ · Q · A_g · f_y) / γ_a1",
        "pratica_obra": (
            "Em galpões e edifícios de aço (ABNT NBR 8800), o índice de esbeltez λ = K·L/r comanda o fator de "
            "redução χ da resistência à compressão (limite normativo λ ≤ 200 em barras comprimidas). "
            "Travamentos laterais intermediários reduzem L pela metade e elevam drasticamente a carga admissível."
        ),
        "onde_vira_obra": (
            "Montagem de contraventamentos em X e terças de travamento lateral antes do içamento completo de pórticos metálicos."
        ),
        "pergunta_obra": (
            "Um pilar metálico rotulado (K = 1,0) tem altura L = 6,0 m e raio de giração mínimo r = 5,0 cm. "
            "Qual o índice de esbeltez λ (em unidades homogêneas) e ele respeita o limite λ ≤ 200 da NBR 8800?"
        ),
        "gabarito_obra": (
            "Convertendo L = 6,0 m = 600 cm: λ = (1,0 × 600) / 5,0 = 120 (adimensional). "
            "Atende ao limite máximo λ ≤ 200 da NBR 8800, mas exige aplicar o fator de redução χ correspondente."
        ),
    },
    {
        "gatilhos": ["estrada", "estradas", "pavimento", "pavimentacao", "cbr", "dnit", "subleito", "asfalto"],
        "eixo": "Infraestrutura & Transportes",
        "periodos": ["P7", "P8"],
        "disciplinas_alvo": [
            "Estradas e Projeto Geométrico de Transportes",
            "Pavimentação Rodoviária e Urbana",
            "Estradas, Transportes & Pavimentação",
        ],
        "unidades_chave": ["CBR", "DNIT", "kgf/cm²", "%", "mm"],
        "conceito": "Estradas & Pavimentação: Índice de Suporte Califórnia (CBR / DNIT)",
        "formula": "CBR = (p_ensaio / p_padrão) × 100%  |  Espessura H_m = f(N, CBR)",
        "pratica_obra": (
            "No dimensionamento de pavimentos flexíveis (método DNIT), solos de subleito com CBR baixo (< 2%) "
            "exigem reforço de subleito ou substituição de solo, pois camadas asfálticas finas sobre argila mole "
            "fissuram rapidamente por fadiga sob tráfego pesado (número N de eixos equivalentes)."
        ),
        "onde_vira_obra": (
            "Controle tecnológico de subleito, sub-base e base britada antes da imprimação e aplicação do CBUQ na pista."
        ),
        "pergunta_obra": (
            "No ensaio CBR de um solo de subleito para penetração de 2,54 mm (pressão padrão 70 kgf/cm²), "
            "a amostra atingiu 10,5 kgf/cm². Qual o valor do CBR (%) e esse solo serve como base granular (CBR ≥ 80%)?"
        ),
        "gabarito_obra": (
            "CBR = (10,5 / 70) × 100% = 15%. Serve como bom subleito ou reforço, mas está muito abaixo do "
            "mínimo de 80% exigido pelo DNIT para camada de base de pavimento rodoviário."
        ),
    },
    {
        "gatilhos": ["saneamento", "esgoto", "nbr 9649", "vazao de projeto", "tensao trativa", "coeficiente de retorno"],
        "eixo": "Hidráulica & Saneamento",
        "periodos": ["P8", "P10"],
        "disciplinas_alvo": [
            "Saneamento Básico (Água e Esgoto)",
            "Saneamento Básico (Água & Esgoto)",
            "Gestão Ambiental, Sustentabilidade e Licenciamento",
        ],
        "unidades_chave": ["NBR 9649", "L/s", "Pa", "hab"],
        "conceito": "Saneamento Básico: Vazão de Esgoto & Tensão Trativa (NBR 9649)",
        "formula": "Q_esg = (C · P · q · K1 · K2) / 86400  |  σ_t = γ · R_h · I ≥ 1,0 Pa",
        "pratica_obra": (
            "Na rede coletora de esgoto sanitário (ABNT NBR 9649), a declividade mínima garante tensão trativa "
            "σ_t ≥ 1,0 Pa para autolimpeza dos sólidos, evitando entupimentos sem aprofundar demais as valas "
            "(o que encarece escavação, escoramento e estações elevatórias)."
        ),
        "onde_vira_obra": (
            "Assentamento a laser de coletores de esgoto entre poços de visita (PVs) conferindo cota de geratriz inferior e declividade."
        ),
        "pergunta_obra": (
            "Um setor com P = 10.000 hab., consumo q = 200 L/(hab·dia), retorno C = 0,80 e K1·K2 = 1,80 "
            "gera qual vazão máxima de esgoto doméstico (em L/s)?"
        ),
        "gabarito_obra": (
            "Q = (0,80 × 10.000 × 200 × 1,80) / 86.400 = 2.880.000 / 86.400 = 33,33 L/s."
        ),
    },
    {
        "gatilhos": ["orcamento", "bdi", "curva abc", "cpm", "caminho critico", "planejamento", "custos diretos"],
        "eixo": "Gestão & Obra",
        "periodos": ["P9", "P10"],
        "disciplinas_alvo": [
            "Planejamento, Orçamento e Controle de Obras (SINAPI/BDI/CPM)",
            "Planejamento, Orçamento & BIM 4D/5D",
            "Gerenciamento Integrado de Empreendimentos e BIM 4D/5D",
        ],
        "unidades_chave": ["BDI", "SINAPI", "CPM", "R$", "%"],
        "conceito": "Planejamento & Orçamento de Obras: BDI, Curva ABC e Caminho Crítico (CPM)",
        "formula": "PV = CD × (1 + BDI)  |  Folga Total (FT) = T_tarde - T_cedo (FT = 0 -> Crítico)",
        "pratica_obra": (
            "A Curva ABC mostra que ~20% dos insumos (concreto, aço, mão de obra) concentram ~80% do custo da obra. "
            "No cronograma CPM, apenas atividades com Folga Total = 0 pertencem ao Caminho Crítico: atrasar 1 dia "
            "nelas atrasa a entrega da obra inteira e consome a margem prevista no BDI."
        ),
        "onde_vira_obra": (
            "Negociação dos insumos faixa A da Curva ABC e priorização diária das frentes sem folga no cronograma físico-financeiro."
        ),
        "pergunta_obra": (
            "Uma obra tem Custo Direto (CD) de R$ 1.000.000 e BDI aprovado de 25%. Qual o Preço de Venda (PV)? "
            "Se uma tarefa fora do caminho crítico (folga = 8 dias) atrasar 5 dias, o prazo final muda?"
        ),
        "gabarito_obra": (
            "PV = 1.000.000 × (1 + 0,25) = R$ 1.250.000. Como o atraso de 5 dias é menor que a folga de 8 dias, "
            "o prazo final da obra não muda (restam ainda 3 dias de folga)."
        ),
    },
    {
        "gatilhos": ["patologia", "corrosao", "carbonatacao", "cobrimento", "nbr 15575", "vida util", "fissura"],
        "eixo": "Construção & Materiais",
        "periodos": ["P9", "P10"],
        "disciplinas_alvo": [
            "Patologia e Recuperação das Estruturas",
            "Patologia & Recuperação das Estruturas",
            "Perícias de Engenharia e Avaliações de Imóveis",
        ],
        "unidades_chave": ["NBR 15575", "NBR 6118", "mm", "√ano", "anos"],
        "conceito": "Patologia & Durabilidade das Estruturas (Cobrimento, Carbonatação e NBR 15575)",
        "formula": "e_carb = k · √t  |  c_nom = c_min + Δc (CAA I a IV — NBR 6118)",
        "pratica_obra": (
            "A frente de carbonatação avança proporcionalmente à raiz quadrada do tempo (√t): dobrar o cobrimento "
            "de concreto sobre a armadura QUADRUPLICA o tempo até a despassivação e início da corrosão do aço. "
            "Espaçadores plásticos corretos na fôrma são o seguro mais barato da vida útil de projeto (≥ 50 anos, NBR 15575)."
        ),
        "onde_vira_obra": (
            "Inspeção diagnóstica com aspersão de fenolftaleína, pacometria de cobrimento e especificação de argamassa polimérica de reparo."
        ),
        "pergunta_obra": (
            "Em um pilar com coeficiente de carbonatação k = 4 mm/√ano, qual a profundidade carbonatada em 25 anos "
            "e o cobrimento nominal de 30 mm protege a armadura até esse prazo?"
        ),
        "gabarito_obra": (
            "e_carb = 4 × √25 = 4 × 5 = 20 mm. Como 20 mm < 30 mm, a armadura ainda permanece passivada aos 25 anos "
            "(se o cobrimento falhasse para 15 mm na obra, a corrosão começaria antes dos 15 anos)."
        ),
    },
    {
        "gatilhos": [
            "estruturas de madeira",
            "nbr 7190",
            "kmod",
            "k_mod",
            "madeira serrada",
            "madeira laminada",
            "classe de umidade",
            "tesoura de madeira",
        ],
        "eixo": "Estruturas de Madeira",
        "periodos": ["P8"],
        "disciplinas_alvo": [
            "Estruturas de Madeira",
            "Estruturas Metálicas & de Madeira",
            "Tecnologia da Construção Civil I",
        ],
        "unidades_chave": ["NBR 7190", "MPa", "k_mod", "kN"],
        "conceito": "Estruturas de Madeira: Coeficiente de Modificação k_mod & Resistência de Cálculo (NBR 7190)",
        "formula": "k_mod = k_mod1 · k_mod2 · k_mod3   |   f_c0,d = (k_mod · f_c0,k) / γ_wc  (γ_wc = 1,4 — NBR 7190)",
        "pratica_obra": (
            "A madeira é ortotrópica e sensível à duração da carga e à umidade ambiente! Esquecer o fator k_mod "
            "(que frequentemente reduz a resistência característica a menos de 1/3 do ensaio rápido de laboratório) "
            "subdimensiona tesouras de cobertura, cimbramentos pesados e passarelas externas expostas à chuva."
        ),
        "onde_vira_obra": (
            "Recebimento de lotes de madeira estrutural com controle de teor de umidade, proteção de apoios contra infiltração e aperto de ligações."
        ),
        "pergunta_obra": (
            "Uma barra comprimida de madeira classe C30 (f_c0,k = 30 MPa) atua sob carga permanente/longa duração (k_mod1 = 0,70), "
            "ambiente úmido externo (k_mod2 = 0,80) e madeira serrada de 2ª categoria (k_mod3 = 0,80). Calcule k_mod e f_c0,d (γ_wc = 1,4)."
        ),
        "gabarito_obra": (
            "k_mod = 0,70 × 0,80 × 0,80 = 0,448. Resistência de cálculo à compressão paralela às fibras: "
            "f_c0,d = (0,448 × 30) / 1,4 = 13,44 / 1,4 = 9,60 MPa (menos de um terço dos 30 MPa característicos)."
        ),
    },
    {
        "gatilhos": [
            "concreto protendido",
            "protensao",
            "protensão",
            "cordoalha",
            "perdas de protensao",
            "pos-tracao",
            "pre-tracao",
            "excentricidade",
        ],
        "eixo": "Estruturas de Concreto",
        "periodos": ["P8", "P9"],
        "disciplinas_alvo": [
            "Concreto Protendido",
            "Estruturas de Concreto Armado II",
            "Pontes e Obras de Arte Especiais",
        ],
        "unidades_chave": ["NBR 6118", "MPa", "kN", "kN·m", "mm"],
        "conceito": "Concreto Protendido: Tensão Normal Combinada & Perdas de Protensão (NBR 6118)",
        "formula": "σ_inf = -P_∞ / A - (P_∞ · e) / W_inf + M_serv / W_inf   [compressão < 0, tração > 0]",
        "pratica_obra": (
            "A protensão aplica pré-compressão excêntrica na zona que seria tracionada pelas cargas de uso, vencendo "
            "grandes vãos sem fissuração! Na obra, mede-se simultaneamente a pressão do macaco hidráulico E o alongamento "
            "da cordoalha, descontando perdas imediatas (atrito, acomodação de cunhas, encurtamento) e progressivas (fluência, retração e relaxação)."
        ),
        "onde_vira_obra": (
            "Plano de protensão em lajes pós-tracionadas e vigas de pontes: conferência da resistência mínima f_ckj no ato da protensão e alongamento dos cabos."
        ),
        "pergunta_obra": (
            "Uma viga retangular protendida (b = 0,20 m, h = 0,60 m -> A = 0,12 m² e W = 0,012 m³) recebe força inicial P_0 = 900 kN com 20% de perdas totais "
            "(P_∞ = 720 kN), excentricidade e = 0,15 m e momento de serviço M = 180 kN·m. Qual a tensão resultante σ_inf na fibra inferior (em MPa)?"
        ),
        "gabarito_obra": (
            "Parcela axial: -720 / 0,12 = -6.000 kPa = -6,0 MPa. Parcela excêntrica: -(720 × 0,15) / 0,012 = -108 / 0,012 = -9.000 kPa = -9,0 MPa. "
            "Momento externo: +180 / 0,012 = +15.000 kPa = +15,0 MPa. Logo σ_inf = -6,0 - 9,0 + 15,0 = 0,0 MPa (descompressão exata, zero tração)."
        ),
    },
    {
        "gatilhos": [
            "ponte",
            "pontes",
            "obras de arte especiais",
            "tb-450",
            "tb450",
            "nbr 7188",
            "trem-tipo",
            "linha de influencia",
            "linha de influência",
            "impacto vertical",
        ],
        "eixo": "Estruturas & Pontes",
        "periodos": ["P9", "P10"],
        "disciplinas_alvo": [
            "Pontes e Obras de Arte Especiais",
            "Análise Estrutural II (Hiperestática)",
            "Concreto Protendido",
        ],
        "unidades_chave": ["NBR 7188", "TB-450", "CIV", "kN", "kN·m"],
        "conceito": "Pontes e Obras de Arte Especiais: Trem-Tipo TB-450, Impacto Vertical (CIV) & Linha de Influência (NBR 7188)",
        "formula": "TB-450: 3 × 150 kN = 450 kN + 5 kN/m²   |   CIV = 1 + 1,06 · [20 / (L + 50)]  (10 <= L <= 200 m — NBR 7188)",
        "pratica_obra": (
            "Em pontes e viadutos, a carga não é parada: o veículo-tipo TB-450 (45 tf em 3 eixos de 150 kN espaçados de 1,5 m) "
            "caminha sobre a Linha de Influência buscando a envoltória crítica, amplificada pelo Coeficiente de Impacto Vertical (CIV), "
            "pelo Número de Faixas (CNF) e pelo Impacto Adicional (CIA) junto às juntas de dilatação."
        ),
        "onde_vira_obra": (
            "Prova de carga estática/dinâmica antes da liberação de viadutos, inspeção de aparelhos de apoio de neoprene fretado e juntas de dilatação."
        ),
        "pergunta_obra": (
            "Em uma ponte rodoviária biapoiada de vão L = 30 m (ABNT NBR 7188), calcule o Coeficiente de Impacto Vertical (CIV). "
            "Posicionando o eixo central do TB-450 (3 × 150 kN a cada 1,5 m) no meio do vão (ordenada η_máx = L/4 = 7,5 m), qual o momento dinâmico dos eixos?"
        ),
        "gabarito_obra": (
            "CIV = 1 + 1,06 × [20 / (30 + 50)] = 1 + 1,06 × 0,25 = 1,265. Ordenadas adjacentes a 13,5 m do apoio: η = 7,5 × (13,5 / 15) = 6,75 m. "
            "Momento estático dos 3 eixos: M = 150 × (6,75 + 7,50 + 6,75) = 150 × 21,0 = 3.150 kN·m; momento majorado pelo impacto: 3.150 × 1,265 = 3.984,75 kN·m."
        ),
    },
    {
        "gatilhos": [
            "nr-18",
            "nr 18",
            "seguranca do trabalho",
            "segurança do trabalho",
            "gestao de canteiro",
            "spiq",
            "guarda-corpo",
            "andaime",
            "pgr",
            "protecao coletiva",
        ],
        "eixo": "Gestão & Segurança de Obra",
        "periodos": ["P9", "P10"],
        "disciplinas_alvo": [
            "Gestão de Canteiro e Segurança do Trabalho (NR-18)",
            "Estágio Supervisionado em Engenharia Civil",
            "Tecnologia da Construção Civil I",
        ],
        "unidades_chave": ["NR-18", "NR-35", "kN", "FS", "m"],
        "conceito": "Gestão de Canteiro & NR-18: Proteção Coletiva (SPIQ) e Fator de Segurança em Andaimes",
        "formula": "FS_cabo = F_ruptura / F_trab,máx >= 5,0  (NR-18)   |   Guarda-corpo: 1,20 m / 0,70 m / rodapé 0,20 m",
        "pratica_obra": (
            "Pela NR-18 (PGR da indústria da construção), a Proteção Coletiva (SPIQ — guarda-corpo-rodapé rígido, "
            "bandejas salva-vidas e fechamento de poços de elevador) SEMPRE precede o EPI individual! "
            "Nenhum andaime suspenso ou periferia de laje pode operar sem projeto assinado por engenheiro habilitado e ART."
        ),
        "onde_vira_obra": (
            "Liberação diária de trabalho em altura (NR-35/NR-18), inspeção de cabos/afixações de balancins de fachada e layout seguro de grua e canteiro."
        ),
        "pergunta_obra": (
            "Um andaime suspenso mecânico (balancim) tem carga total máxima de operação (peso próprio + 2 operários + ferramentas) "
            "F_tot = 8,0 kN sustentada igualmente por 2 cabos de aço independentes. Com FS mínimo de 5,0 pela NR-18, qual a carga mínima de ruptura de cada cabo?"
        ),
        "gabarito_obra": (
            "Tração máxima de trabalho por cabo: F_trab = 8,0 / 2 = 4,0 kN. Aplicando FS >= 5,0 da NR-18: "
            "F_ruptura,mín = 5,0 × 4,0 = 20,0 kN por cabo (com ancoragem estrutural no topo dimensionada com folga contra arrancamento e tombamento)."
        ),
    },
    {
        "gatilhos": [
            "pericia",
            "perícias",
            "pericias",
            "avaliacao de imoveis",
            "avaliação de imóveis",
            "nbr 14653",
            "laudo pericial",
            "metodo comparativo",
            "grau de fundamentacao",
            "homogeneizacao",
        ],
        "eixo": "Perícias & Avaliações",
        "periodos": ["P9", "P10"],
        "disciplinas_alvo": [
            "Perícias de Engenharia e Avaliações de Imóveis",
            "Patologia e Recuperação das Estruturas",
            "Probabilidade e Estatística Aplicada",
        ],
        "unidades_chave": ["NBR 14653", "NBR 13752", "R$/m²", "CV%", "IC 80%"],
        "conceito": "Perícias & Avaliações de Imóveis: Método Comparativo Direto & Saneamento Amostral (NBR 14653)",
        "formula": "μ = (Σx_i)/n   |   s = √[Σ(x_i - μ)² / (n - 1)]   |   CV = (s / μ) × 100%  (ABNT NBR 14653-2)",
        "pratica_obra": (
            "Em laudos judiciais e bancários (ABNT NBR 14653 e NBR 13752), 'achismo' impugna a perícia: "
            "o engenheiro coleta dados reais de mercado, homogeneíza atributos (área, padrão, vaga, localização), "
            "saneia outliers estatísticos e explicita o Grau de Fundamentação e Precisão com intervalo de confiança de 80%."
        ),
        "onde_vira_obra": (
            "Elaboração de laudos cautelares de vizinhança antes de cravação de estacas, vistorias de entrega de obra e avaliações judiciais/garantias."
        ),
        "pergunta_obra": (
            "Cinco imóveis comparáveis homogeneizados resultaram em valores unitários [7.800, 8.000, 8.100, 7.900, 8.200] R$/m². "
            "Calcule a média amostral μ, o desvio padrão s, o coeficiente de variação CV (%) e o valor central de um apartamento de 95 m²."
        ),
        "gabarito_obra": (
            "Média μ = (7.800 + 8.000 + 8.100 + 7.900 + 8.200) / 5 = 8.000 R$/m². Variância s² = (40.000 + 0 + 10.000 + 10.000 + 40.000) / 4 = 25.000 -> "
            "s ≈ 158,11 R$/m² e CV = (158,11 / 8.000) × 100% ≈ 1,98%. Para 95 m², valor central V = 95 × 8.000 = R$ 760.000,00."
        ),
    },
    {
        "gatilhos": [
            "crea",
            "confea",
            "art",
            "anotacao de responsabilidade",
            "lei 5194",
            "lei 5.194",
            "conama 307",
            "residuos da construcao",
            "pgrcc",
            "etica profissional",
        ],
        "eixo": "Legislação, Ética & Meio Ambiente",
        "periodos": ["P10"],
        "disciplinas_alvo": [
            "Ética Profissional, Legislação e Responsabilidade Técnica",
            "Gestão Ambiental, Sustentabilidade e Licenciamento",
            "Estágio Supervisionado em Engenharia Civil",
        ],
        "unidades_chave": ["CONAMA 307", "Lei 5.194/66", "Lei 6.496/77", "m³", "%"],
        "conceito": "Responsabilidade Técnica (ART / CREA) & Gestão de Resíduos CONAMA 307 (Classes A–D)",
        "formula": "Taxa_Reaprov (%) = [(V_ClasseA + V_ClasseB) / V_RCC_total] × 100%   |   ART prévia (Lei 6.496/77)",
        "pratica_obra": (
            "Toda obra, laudo ou projeto exige Anotação de Responsabilidade Técnica (ART — Lei 6.496/77 e Lei 5.194/66) "
            "registrada ANTES do início da atividade, delimitando autoria vs. execução (responsabilidade civil, penal e ética). "
            "No canteiro, misturar gesso (Classe C) ou solventes/tintas (Classe D) na caçamba de entulho mineral (Classe A) inviabiliza a britagem e gera multa ambiental!"
        ),
        "onde_vira_obra": (
            "Emissão correta de ART de execução/projeto/fiscalização, implantação de baias segregadas do PGRCC (CONAMA 307) e rastreio de MTR."
        ),
        "pergunta_obra": (
            "Um canteiro gerou 400 m³ de resíduos (CONAMA 307): 260 m³ Classe A (concreto/alvenaria britados para sub-base), "
            "80 m³ Classe B (aço/plástico/madeira reciclados), 50 m³ Classe C (gesso segregado) e 10 m³ Classe D (tintas perigosas). "
            "Qual a taxa percentual de reaproveitamento/reciclagem direta das Classes A + B?"
        ),
        "gabarito_obra": (
            "Volume reaproveitado/reciclado (Classes A + B) = 260 + 80 = 340 m³. Taxa = (340 / 400) × 100% = 85,0%, "
            "destinando-se os 50 m³ Classe C e 10 m³ Classe D separadamente com Manifesto de Transporte de Resíduos (MTR) e ART do PGRCC."
        ),
    },
    {
        "gatilhos": [
            "estagio supervisionado",
            "estágio supervisionado",
            "tcc",
            "trabalho de conclusao",
            "rdo",
            "diario de obra",
            "fvs",
            "ppc",
            "nao conformidade",
            "convergencia de malha",
        ],
        "eixo": "Síntese Profissional & Obra",
        "periodos": ["P10"],
        "disciplinas_alvo": [
            "Estágio Supervisionado em Engenharia Civil",
            "Trabalho de Conclusão de Curso (TCC)",
            "Gerenciamento Integrado de Empreendimentos e BIM 4D/5D",
        ],
        "unidades_chave": ["PPC%", "RDO", "FVS", "NBR 15575", "%"],
        "conceito": "Estágio Supervisionado & TCC: RDO, Controle PPC de Obra e Validação Analítica de Modelos",
        "formula": "PPC (%) = (Pacotes_100%_Concluídos / Pacotes_Planejados) × 100%   |   Erro_Rel (%) = |u_num - u_exato| / |u_exato| × 100%",
        "pratica_obra": (
            "No Estágio Supervisionado, o Diário de Obra (RDO) e as Fichas de Verificação de Serviço (FVS) são a memória "
            "jurídica e técnica do canteiro, enquanto o PPC (Percentual de Planos Concluídos — Last Planner) mede confiabilidade semanal. "
            "No TCC, nenhum resultado de software estrutural/geotécnico tem validade científica sem memória de cálculo manual de calibração!"
        ),
        "onde_vira_obra": (
            "Preenchimento diário de RDO, inspeção de FVS com tolerâncias da NBR 15575, reunião semanal de PPC e auditoria de modelos no TCC."
        ),
        "pergunta_obra": (
            "Na semana de estágio, 17 dos 20 pacotes planejados foram 100% aprovados em FVS: qual o PPC (%)? "
            "E no TCC, se uma viga de referência tem flecha analítica exata de 12,50 mm e o modelo numérico convergiu para 12,35 mm, qual o erro relativo (%)?"
        ),
        "gabarito_obra": (
            "PPC = (17 / 20) × 100% = 85,0% (as 3 pendências entram na análise de causas raiz para a semana seguinte). "
            "Erro relativo de calibração da malha: |12,35 - 12,50| / 12,50 × 100% = 0,15 / 12,50 × 100% = 1,20% (malha validada com erro < 2%)."
        ),
    },
]
