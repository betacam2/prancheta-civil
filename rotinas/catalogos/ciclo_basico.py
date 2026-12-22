"""
CATÁLOGO DE FICHAS TÉCNICAS — CICLO BÁSICO (`P0` a `P4`): `ciclo_basico.py`
===========================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0, Clean-Room).
Contém 17 fichas 100% autorais e matematicamente auditadas cobrindo `P1..P4`
(Cálculo I–IV & EDO, Geometria Analítica, Álgebra Linear, Física I–II, Química
Tecnológica, Desenho Técnico & CAD/BIM, Probabilidade & Estatística, Cálculo
Numérico, Geologia de Engenharia, Estática, Resistência dos Materiais I,
Fenômenos de Transporte, Materiais I e Topografia), todas com a seção
obrigatória `"onde_vira_obra"` e `"pratica_obra"` retrocompatível.
"""

from __future__ import annotations

from typing import Any, Dict, List

FICHAS_CICLO_BASICO: List[Dict[str, Any]] = [
    # 1. Cálculo I / II (Base histórica preservada + onde_vira_obra)
    {
        "gatilhos": ["derivada", "integral", "cortante", "dm/dx", "dv/dx", "momento maximo", "calculo"],
        "eixo": "Cálculo & Estruturas",
        "periodos": ["P1", "P2", "P4", "P5"],
        "disciplinas_alvo": [
            "Cálculo Diferencial e Integral I",
            "Cálculo Diferencial e Integral II",
            "Resistência dos Materiais I",
            "Análise Estrutural I (Isostática)",
        ],
        "unidades_chave": ["kN/m", "kN·m", "kN", "m"],
        "conceito": "Relação Diferencial entre Carga, Cortante e Momento Fletor (Cálculo & Estruturas)",
        "formula": "V = dM/dx  |  q(x) = -dV/dx  |  ΔM = ∫ V(x) dx",
        "pratica_obra": (
            "O ponto de momento fletor máximo (onde vai a maior armadura positiva da viga) ocorre exatamente onde "
            "o esforço cortante V(x) cruza o zero (dM/dx = 0). A área do diagrama de cortante entre dois pontos "
            "fornece diretamente a variação do momento fletor — checagem instantânea de erro de cálculo."
        ),
        "onde_vira_obra": (
            "Detalhamento de vigas de edifícios e pontes: posicionar o máximo de barras longitudinais positivas na seção "
            "onde V(x) = 0 e concentrar estribos próximos aos apoios onde |V(x)| é máximo."
        ),
        "pergunta_obra": (
            "Em uma viga biapoiada de vão L = 6 m sob carga uniforme q = 10 kN/m, onde ocorre V = 0 e qual o "
            "momento máximo M_max obtido pela área do diagrama de cortante (ΔM = ∫ V dx)?"
        ),
        "gabarito_obra": (
            "As reações valem R = q·L/2 = 30 kN; V(x) = 30 - 10x zera em x = 3 m (meio do vão). "
            "A área do triângulo de cortante de 0 a 3 m dá M_max = (30 × 3) / 2 = 45 kN·m (confere com q·L²/8 = 10×36/8 = 45 kN·m)."
        ),
    },
    # 2. Mecânica Geral / Estática (Base histórica preservada + onde_vira_obra)
    {
        "gatilhos": ["trelica", "isostatica", "metodo dos nos", "secoes", "estatica", "equilibrio", "barra tracionada"],
        "eixo": "Mecânica Geral (Estática)",
        "periodos": ["P0", "P1", "P3", "P5"],
        "disciplinas_alvo": [
            "Física — Mecânica, Hidrostática & Energia",
            "Física Geral e Experimental I",
            "Mecânica Geral (Estática)",
            "Análise Estrutural I (Isostática)",
        ],
        "unidades_chave": ["kN", "N", "kN·m", "sen", "cos"],
        "conceito": "Equilíbrio Estático & Treliças Isostáticas (Método dos Nós e Seções)",
        "formula": "ΣFx = 0  |  ΣFy = 0  |  ΣM = 0  |  N_tração > 0, N_compressão < 0",
        "pratica_obra": (
            "Em coberturas metálicas e pontes treliçadas, barras tracionadas (tirantes) trabalham só por escoamento "
            "do aço, enquanto barras comprimidas (escoras) podem sofrer flambagem súbita. Identificar o sinal do "
            "esforço normal N em cada barra define o perfil estrutural e o detalhamento das chapas de nó."
        ),
        "onde_vira_obra": (
            "Galpões industriais, passarelas e cimbramentos: escolher cantoneiras/perfis tubulares mais robustos nos banzos "
            "e diagonais comprimidos e verificar soldas/parafusos nas chapas de ligação de nó."
        ),
        "pergunta_obra": (
            "Em um nó de treliça com uma barra horizontal e uma barra inclinada a 45° equilibrando uma carga vertical "
            "de 10 kN para baixo, qual o esforço axial na barra inclinada (sen 45° ≈ 0,707)?"
        ),
        "gabarito_obra": (
            "Por ΣFy = 0: N_inc · sen(45°) = 10 kN -> N_inc = 10 / 0,707 ≈ 14,14 kN. "
            "Note que a força na barra inclinada é ~41% maior que a carga vertical aplicada."
        ),
    },
    # 3. Topografia e Terraplenagem (Base histórica preservada + onde_vira_obra)
    {
        "gatilhos": ["topografia", "curva de nível", "curvas de nivel", "corte", "aterro", "declividade", "empolamento", "cota"],
        "eixo": "Topografia e Terraplenagem",
        "periodos": ["P0", "P4", "P5", "P7"],
        "disciplinas_alvo": [
            "Matemática & Geometria para Engenharia",
            "Topografia e Geoprocessamento",
            "Topografia e Geotecnia Aplicada",
            "Estradas e Projeto Geométrico de Transportes",
        ],
        "unidades_chave": ["m³", "%", "m", "NBR 13133"],
        "conceito": "Declividade, Volumes de Terraplenagem e Empolamento",
        "formula": "i (%) = (ΔH / D_horiz) × 100   |   V_solto = V_corte · (1 + E)",
        "pratica_obra": (
            "Ao escavar 100 m³ de solo natural no terreno (V_corte), ele 'incha' (empolamento E ≈ 25% a 30%), "
            "virando ~130 m³ nos caminhões basculantes! Esquecer o fator de empolamento faz você errar em "
            "30% o orçamento de viagens de bota-fora na obra."
        ),
        "onde_vira_obra": (
            "Contratação de frota de basculantes e compensação corte-aterro em loteamentos e rodovias: medir no terreno "
            "em m³ no corte, mas pagar transporte em m³ solto considerando o empolamento ensaiado."
        ),
        "pergunta_obra": (
            "Você calculou 1.000 m³ geométricos de corte na planta topográfica e o solo tem empolamento "
            "de 25%. Quantas viagens de caminhão basculante de 10 m³ serão necessárias na prática?"
        ),
        "gabarito_obra": (
            "O volume solto a transportar será V_solto = 1.000 × (1 + 0,25) = 1.250 m³. Dividindo por "
            "10 m³/caminhão, serão necessárias 125 viagens (e não 100 viagens!)."
        ),
    },
    # 4. P1 — Geometria Analítica (Produto Vetorial M = r x F)
    {
        "gatilhos": ["produto vetorial", "geometria analitica", "r x f", "vetor posicao", "momento vetorial", "coplanaridade"],
        "eixo": "Geometria Analítica & Vetores",
        "periodos": ["P1", "P3", "P5"],
        "disciplinas_alvo": [
            "Geometria Analítica",
            "Mecânica Geral (Estática)",
            "Análise Estrutural I (Isostática)",
        ],
        "unidades_chave": ["kN·m", "kN", "m"],
        "conceito": "Produto Vetorial e Momento de Força Tridimensional (M = r × F)",
        "formula": "M = r × F  |  |M| = |r| · |F| · sen(θ)  |  V_par = |(u × v) · w|",
        "pratica_obra": (
            "Em postes de iluminação, placas de sinalização rodoviária em balanço e gruas de canteiro, o vento aplica forças "
            "excêntricas em 3D: o produto vetorial r × F separa instantaneamente o momento fletor na base e o momento torsor no fuste."
        ),
        "onde_vira_obra": (
            "Dimensionamento de chumbadores de placas pórtico e torres de grua: uma força horizontal no braço excêntrico "
            "gera simultaneamente flexão no engaste da fundação e torção no tubo vertical."
        ),
        "pergunta_obra": (
            "Uma placa rodoviária transfere força de vento F = (0, 20, 0) kN aplicada no ponto r = (1,5; 0; 4,0) m em relação "
            "à base engastada (0, 0, 0). Qual o vetor momento M = r × F na fundação e sua norma |M|?"
        ),
        "gabarito_obra": (
            "Pelo determinante r × F: M_x = 0·0 - 4,0·20 = -80 kN·m (flexão); M_y = 4,0·0 - 1,5·0 = 0; "
            "M_z = 1,5·20 - 0·0 = +30 kN·m (torção). Logo M = (-80, 0, 30) kN·m e |M| = √(80² + 30²) = √7300 ≈ 85,44 kN·m."
        ),
    },
    # 5. P1 — Física Geral e Experimental I (Trabalho-Energia / Cravação de Estacas)
    {
        "gatilhos": ["trabalho-energia", "bate-estaca", "cravacao de estacas", "nega", "energia potencial", "fisica i"],
        "eixo": "Física I — Mecânica & Energia",
        "periodos": ["P1", "P3", "P7"],
        "disciplinas_alvo": [
            "Física Geral e Experimental I",
            "Mecânica Geral (Estática)",
            "Fundações e Obras de Contenção",
        ],
        "unidades_chave": ["kJ", "J", "kN", "mm", "kg"],
        "conceito": "Teorema Trabalho-Energia na Cravação Dinâmica de Estacas (Controle de Nega)",
        "formula": "E_p = m · g · h  |  η · m · g · h = R_med · e  |  R_med = (η · m · g · h) / e",
        "pratica_obra": (
            "No controle de campo de estacas pré-moldadas, mede-se a penetração permanente por golpe ('nega' e). "
            "Quanto menor a nega sob mesma altura de queda do pilão, maior a resistência mobilizada pelo solo — mas reduzir e demais pode fissurar a cabeça da estaca."
        ),
        "onde_vira_obra": (
            "Ficha de controle de bate-estacas no canteiro: aferir os últimos 10 golpes do martelo para confirmar que a estaca "
            "atingiu a camada resistente prevista na sondagem SPT antes de liberar o arrasamento."
        ),
        "pergunta_obra": (
            "Um pilão de massa m = 1.500 kg cai de h = 2,0 m (g = 10 m/s²) com eficiência energética η = 0,80. "
            "Se a penetração média medida por golpe é e = 20 mm (0,020 m), qual a resistência dinâmica média R_med?"
        ),
        "gabarito_obra": (
            "Energia útil por golpe: E_u = 0,80 × 1.500 × 10 × 2,0 = 24.000 J = 24 kJ. "
            "Pelo balanço de trabalho R_med = 24.000 / 0,020 = 1.200.000 N = 1.200 kN."
        ),
    },
    # 6. P1 — Química Tecnológica Aplicada (Hidratação do Cimento & Carbonatação)
    {
        "gatilhos": ["hidratacao do cimento", "c-s-h", "portlandita", "frente de carbonatacao", "quimica tecnologica", "calor de hidratacao"],
        "eixo": "Química Tecnológica & Materiais",
        "periodos": ["P1", "P4", "P5", "P9"],
        "disciplinas_alvo": [
            "Química Tecnológica Aplicada",
            "Materiais de Construção Civil I",
            "Materiais de Construção Civil II",
        ],
        "unidades_chave": ["mm", "pH", "mol"],
        "conceito": "Hidratação do Cimento Portland e Cinética Difusiva de Carbonatação",
        "formula": "2 C3S + 6 H2O -> C3S2H3 (C-S-H) + 3 Ca(OH)2  |  x_c = k_c · √t",
        "pratica_obra": (
            "O gel C-S-H responde pela resistência mecânica, enquanto o Ca(OH)2 mantém o meio alcalino (pH > 12,5) que "
            "passiva o aço. O CO2 atmosférico difunde para dentro segundo lei da raiz quadrada do tempo (√t): dobrar a profundidade carbonatada leva 4 vezes mais anos."
        ),
        "onde_vira_obra": (
            "Cura úmida nos primeiros 7 dias e especificação de cimentos CP III/CP IV em blocos de fundação volumosos "
            "para controlar retração, porosidade capilar e fissuração térmica de origem exotérmica."
        ),
        "pergunta_obra": (
            "Em atmosfera urbana com coeficiente de carbonatação k_c = 4,0 mm/√ano, qual a profundidade carbonatada x_c "
            "após t = 25 anos e quantos anos levaria para atingir 28 mm?"
        ),
        "gabarito_obra": (
            "Para t = 25 anos: x_c = 4,0 × √25 = 4,0 × 5 = 20,0 mm. "
            "Para x_c = 28 mm: √t = 28 / 4,0 = 7 -> t = 7² = 49 anos."
        ),
    },
    # 7. P1 / P2 — Desenho Técnico (NBR 8196) & Parametrização Quantitativa CAD/BIM
    {
        "gatilhos": ["nbr 8196", "desenho tecnico", "escala grafica", "cad/bim", "quantitativos bim", "parametrizacao"],
        "eixo": "Representação, Algoritmos & BIM",
        "periodos": ["P1", "P2", "P6", "P10"],
        "disciplinas_alvo": [
            "Desenho Técnico & Geometria Descritiva",
            "Modelagem da Informação da Construção (CAD/BIM)",
            "Algoritmos e Programação Científica",
        ],
        "unidades_chave": ["NBR 8196", "cm", "m²", "m³", "%"],
        "conceito": "Escalas Técnicas (ABNT NBR 8196) e Extração Paramétrica de Quantitativos CAD/BIM",
        "formula": "L_real = k · L_des  |  A_real = k² · A_des  |  V_pedido = [Σ (b_i · h_i · L_i)] · (1 + p_perda)",
        "pratica_obra": (
            "Na prancha 1:50 (NBR 8196), comprimentos multiplicam por 50, mas áreas multiplicam por 50² = 2.500. "
            "Já no modelo BIM paramétrico, alterar a seção de uma família de vigas recalcula automaticamente o volume geométrico, ao qual o engenheiro soma a perda operacional de bombeamento."
        ),
        "onde_vira_obra": (
            "Conferência cruzada entre prancha de fôrmas 2D e tabela BIM 5D antes de fechar o pedido de caminhões-betoneira "
            "na central dosadora, evitando falta de concreto no meio da laje."
        ),
        "pergunta_obra": (
            "Em planta na escala 1:50, uma laje mede 12 cm × 16 cm no papel e tem espessura real e = 0,15 m. "
            "Considerando 5% de perda no bombeamento, qual a área real da laje e o volume de concreto V_pedido?"
        ),
        "gabarito_obra": (
            "Dimensões reais: 12×50 = 600 cm = 6,0 m e 16×50 = 800 cm = 8,0 m -> A_real = 48,0 m² "
            "(ou 192 cm² × 2.500 = 480.000 cm² = 48,0 m²). Volume geométrico V_geom = 48,0 × 0,15 = 7,20 m³; "
            "com 5% de perda, V_pedido = 7,20 × 1,05 = 7,56 m³."
        ),
    },
    # 8. P2 — Álgebra Linear Aplicada (Matriz de Rigidez [K]{u} = {F})
    {
        "gatilhos": ["matriz de rigidez", "algebra linear", "[k]{u}", "sistema linear", "autovalor", "rigidez global"],
        "eixo": "Álgebra Linear & Métodos Matriciais",
        "periodos": ["P2", "P5", "P6"],
        "disciplinas_alvo": [
            "Álgebra Linear Aplicada",
            "Análise Estrutural I (Isostática)",
            "Análise Estrutural II (Hiperestática)",
        ],
        "unidades_chave": ["kN/m", "kN", "m"],
        "conceito": "Sistema Matricial de Rigidez Direta ([K] · {u} = {F})",
        "formula": "[K] · {u} = {F}  |  k_ij = k_ji  |  det([K]) > 0 (estrutura vinculada sem hipostaticidade)",
        "pratica_obra": (
            "Todo software comercial de cálculo estrutural monta [K]{u} = {F}: se faltar um vínculo externo, "
            "det([K]) = 0 (matriz singular = estrutura hipostática instável!). A simetria k_ij = k_ji expressa o Teorema de Maxwell-Betti (simetria energética)."
        ),
        "onde_vira_obra": (
            "Auditoria crítica (A1) de modelos de pórticos espaciais: diagnosticar nós soltos ou rótulas duplicadas sempre "
            "que o solver acusar matriz singular ou deslocamentos nodais absurdos."
        ),
        "pergunta_obra": (
            "Duas barras elásticas em série (nó 1 interno, nó 2 extremidade livre; apoio fixo na origem) têm rigidezes "
            "k1 = 200 kN/m e k2 = 100 kN/m, gerando [K] = [[300, -100], [-100, 100]] kN/m. Sob {F} = [0, 30]^T kN, quais os deslocamentos u1 e u2?"
        ),
        "gabarito_obra": (
            "Da 1ª linha: 300·u1 - 100·u2 = 0 -> u2 = 3·u1. Substituindo na 2ª linha: -100·u1 + 100·(3·u1) = 200·u1 = 30 -> "
            "u1 = 0,15 m e u2 = 0,45 m (confere: barra 1 alonga 0,15 m × 200 = 30 kN; barra 2 alonga 0,30 m × 100 = 30 kN)."
        ),
    },
    # 9. P2 — Física Geral e Experimental II (Empuxo Hidrostático em Comportas & Dilatação Térmica)
    {
        "gatilhos": ["comporta", "centro de pressao", "empuxo hidrostatico", "junta de dilatacao", "dilatacao termica", "fisica ii"],
        "eixo": "Física II — Fluidos & Termodinâmica",
        "periodos": ["P2", "P4", "P5", "P9"],
        "disciplinas_alvo": [
            "Física Geral e Experimental II",
            "Fenômenos de Transporte",
            "Hidráulica Geral e Condutos",
            "Pontes e Obras de Arte Especiais",
        ],
        "unidades_chave": ["kN", "kN·m", "mm", "°C"],
        "conceito": "Empuxo Hidrostático em Comportas (Centro de Pressão) e Juntas de Dilatação Térmica",
        "formula": "F_h = γ_w · h_cg · A = (1/2)·γ_w·b·H²  |  y_cp = (2/3)·H  |  ΔL = α · L_0 · ΔT",
        "pratica_obra": (
            "Em adufas de saneamento e muros de reservatório, a resultante hidrostática NÃO atua a meia altura (H/2), "
            "mas a H/3 da base (2/3 de profundidade). E em tabuleiros de pontes, travar a dilatação ΔL = α·L_0·ΔT gera tensão térmica σ = E·α·ΔT capaz de esmagar aparelhos de apoio."
        ),
        "onde_vira_obra": (
            "Dimensionamento do momento tombador na base de paredes de reservatórios enterrados/ETAs e abertura "
            "mínima de juntas elastoméricas em viadutos de concreto."
        ),
        "pergunta_obra": (
            "Uma comporta vertical retangular de largura b = 3,0 m retém H = 4,0 m de água (γ_w = 10 kN/m³). "
            "Qual a força horizontal resultante F_h e o momento tombador M_base em relação à soleira?"
        ),
        "gabarito_obra": (
            "Área molhada A = 3,0 × 4,0 = 12,0 m² e h_cg = 2,0 m -> F_h = 10 × 2,0 × 12,0 = 240 kN. "
            "Como atua a H/3 = 4,0/3 m da base, M_base = 240 × (4,0 / 3) = 320 kN·m."
        ),
    },
    # 10. P3 — Cálculo Diferencial e Integral III (Centroide, Inércia Integral Dupla & Steiner)
    {
        "gatilhos": ["integral dupla", "teorema de steiner", "eixos paralelos", "centroide", "momento de inercia", "calculo iii"],
        "eixo": "Cálculo III & Propriedades Geométricas",
        "periodos": ["P3", "P4", "P5", "P9"],
        "disciplinas_alvo": [
            "Cálculo Diferencial e Integral III",
            "Mecânica Geral (Estática)",
            "Resistência dos Materiais I",
            "Resistência dos Materiais II",
        ],
        "unidades_chave": ["m⁴", "cm⁴", "m²", "cm"],
        "conceito": "Integrais Duplas de Centroide, Momento de Inércia e Teorema de Steiner",
        "formula": "y_cg = (∬ y dA) / A  |  I_xcg = ∬ y² dA  |  I_eixo = I_xcg + A · d²",
        "pratica_obra": (
            "Vigas T de concreto e longarinas celulares (caixão) de pontes ganham rigidez gigante não pelo volume de concreto, "
            "mas pelo termo de transporte de Steiner (A · d²), afastando as mesas comprimida e tracionada do centroide."
        ),
        "onde_vira_obra": (
            "Otimização de vigas pré-moldadas tipo I e tabuleiros caixão: concentrar área nas mesas superior e inferior "
            "multiplica a inércia I_x sem sobrecarregar o peso próprio da ponte."
        ),
        "pergunta_obra": (
            "Uma seção retangular de largura b = 0,20 m e altura h = 0,60 m tem I_cg = b·h³/12 no seu centroide. "
            "Usando o Teorema de Steiner, qual o momento de inércia I_base em relação à borda inferior (d = h/2 = 0,30 m)?"
        ),
        "gabarito_obra": (
            "Área A = 0,20 × 0,60 = 0,12 m²; I_cg = 0,20 × (0,60)³ / 12 = 0,0036 m⁴. "
            "Por Steiner: I_base = 0,0036 + 0,12 × (0,30)² = 0,0036 + 0,0108 = 0,0144 m⁴ (exatamente b·h³/3 = 4 × I_cg)."
        ),
    },
    # 11. P3 — Probabilidade e Estatística Aplicada (Controle Tecnológico f_ck NBR 12655)
    {
        "gatilhos": ["nbr 12655", "f_ck", "desvio padrao", "quantil 5%", "controle tecnologico", "estatistica", "probabilidade"],
        "eixo": "Estatística & Controle de Qualidade",
        "periodos": ["P3", "P5", "P6", "P9"],
        "disciplinas_alvo": [
            "Probabilidade e Estatística Aplicada",
            "Materiais de Construção Civil II",
            "Estruturas de Concreto Armado I",
        ],
        "unidades_chave": ["NBR 12655", "MPa", "%"],
        "conceito": "Resistência Característica do Concreto (Quantil 5% — ABNT NBR 12655)",
        "formula": "f_ck = f_cm - 1,65 · s_d  |  P(f_c < f_ck) = 5%  |  CV = s_d / f_cm",
        "pratica_obra": (
            "Em projeto estrutural não se usa a resistência média f_cm, mas o quantil inferior de 5% (z = 1,65). "
            "Uma concreteira com desvio-padrão alto (s_d = 5,5 MPa vs. 3,0 MPa) precisa dosar f_cm muito maior para entregar o mesmo C30 na obra."
        ),
        "onde_vira_obra": (
            "Rastreabilidade e aceitação de lotes de corpos de prova cilíndricos rompidos aos 28 dias conforme NBR 12655: "
            "decidir tecnicamente aprovação de lote ou extração de testemunhos."
        ),
        "pergunta_obra": (
            "Os ensaios de um lote de concreto apresentaram resistência média f_cm = 36,6 MPa e desvio-padrão s_d = 4,0 MPa. "
            "Pelo critério normal do quantil de 5% (z = 1,65), qual o f_ck estimado e ele atende à classe C30?"
        ),
        "gabarito_obra": (
            "f_ck = 36,6 - 1,65 × 4,0 = 36,6 - 6,6 = 30,0 MPa. "
            "Sim: f_ck = 30,0 MPa >= 30 MPa, atendendo no limite exato à classe C30."
        ),
    },
    # 12. P3 — Cálculo Numérico para Engenharia (Regra dos Trapézios & Newton-Raphson)
    {
        "gatilhos": ["regra dos trapezios", "newton-raphson", "calculo numerico", "integracao numerica", "convergencia", "batimetria"],
        "eixo": "Cálculo Numérico & Modelagem Computacional",
        "periodos": ["P2", "P3", "P5", "P6"],
        "disciplinas_alvo": [
            "Cálculo Numérico para Engenharia",
            "Algoritmos e Programação Científica",
            "Hidráulica Geral e Condutos",
            "Topografia e Geoprocessamento",
        ],
        "unidades_chave": ["m²", "m", "m³/s"],
        "conceito": "Integração Numérica por Trapézios e Raízes Não-Lineares por Newton-Raphson",
        "formula": "A ≈ (Δx / 2) · [y_0 + 2·Σy_i + y_n]  |  x_{k+1} = x_k - f(x_k) / f'(x_k)",
        "pratica_obra": (
            "Leitos naturais de rios e seções de escavação não possuem fórmula analítica fechada: integra-se a área molhada "
            "por trapézios a partir de cotas levantadas em campo. Já a lâmina d'água normal y_n em bueiros circulares resolve-se em 3–4 iterações de Newton-Raphson."
        ),
        "onde_vira_obra": (
            "Cálculo de área molhada de macrodrenagem a partir de ecobatimetria e resolução iterativa da linha neutra "
            "em pilares submetidos à flexão composta oblíqua."
        ),
        "pergunta_obra": (
            "Uma seção transversal de canal natural foi medida a cada Δx = 2,0 m com profundidades "
            "y = [0,0; 1,8; 2,4; 1,6; 0,0] m. Qual a área molhada A pela Regra dos Trapézios composta?"
        ),
        "gabarito_obra": (
            "A = (2,0 / 2) × [0,0 + 2×(1,8 + 2,4 + 1,6) + 0,0] = 1,0 × [2 × 5,8] = 11,6 m²."
        ),
    },
    # 13. P3 — Geologia de Engenharia (RQD & Descontinuidades de Maciços Rochosos)
    {
        "gatilhos": ["rqd", "sondagem rotativa", "macico rochoso", "descontinuidades", "testemunho de rocha", "geologia de engenharia"],
        "eixo": "Geologia de Engenharia & Geomecânica",
        "periodos": ["P3", "P5", "P7"],
        "disciplinas_alvo": [
            "Geologia de Engenharia",
            "Mecânica dos Solos I",
            "Fundações e Obras de Contenção",
        ],
        "unidades_chave": ["%", "cm", "m"],
        "conceito": "Índice RQD (Rock Quality Designation) e Fraturamento de Maciços Rochosos",
        "formula": "RQD (%) = 100 · (Σ L_{peças sãs >= 10 cm}) / L_manobra",
        "pratica_obra": (
            "Uma rocha intacta pode resistir a 120 MPa no laboratório, mas se estiver intensamente diaclasada (RQD < 50%), "
            "quem governa o talude, o túnel ou a ponta do tubulão são as famílias de fraturas preenchidas por argila e água, não a matriz rochosa!"
        ),
        "onde_vira_obra": (
            "Boletim de sondagem mista/rotativa para emboque de túneis, cortinas atirantadas em encostas e cota de "
            "embutimento de estacas raiz em rocha sã ou alterada."
        ),
        "pergunta_obra": (
            "Em uma manobra de sondagem rotativa de comprimento L = 200 cm, recuperaram-se fragmentos sãos de "
            "[18, 7, 25, 9, 32, 15, 6, 22] cm. Qual o valor do RQD (%) do trecho?"
        ),
        "gabarito_obra": (
            "Descartam-se os fragmentos < 10 cm (7, 9 e 6 cm). Soma das peças >= 10 cm: 18 + 25 + 32 + 15 + 22 = 112 cm. "
            "Logo, RQD = 100 × (112 / 200) = 56,0% (qualidade geomecânica regular)."
        ),
    },
    # 14. P4 — Cálculo IV & Equações Diferenciais (Linha Elástica EDO 4ª Ordem & Vibração Natural)
    {
        "gatilhos": ["equacao diferencial", "edo", "linha elastica", "frequencia natural", "vibracao", "ressonancia", "calculo iv"],
        "eixo": "Cálculo IV (EDO) & Dinâmica Estrutural",
        "periodos": ["P4", "P5", "P6", "P9"],
        "disciplinas_alvo": [
            "Cálculo IV & Equações Diferenciais (EDO)",
            "Resistência dos Materiais II",
            "Análise Estrutural II (Hiperestática)",
            "Pontes e Obras de Arte Especiais",
        ],
        "unidades_chave": ["Hz", "rad/s", "N/m", "kg"],
        "conceito": "EDO da Linha Elástica de Euler-Bernoulli e Frequência Natural de Vibração",
        "formula": "E·I · d⁴w/dx⁴ = q(x)  |  ω_n = √(k / m)  |  f_n = ω_n / (2π)",
        "pratica_obra": (
            "Todas as tabelas de flechas de vigas nascem da integração quádrupla de E·I·w'''' = q(x) com condições de contorno. "
            "Na dinâmica (m·ü + k·u = 0), se a frequência natural f_n de uma passarela ou piso de academia cair entre 1,6 e 2,4 Hz (passo humano), ocorre ressonância desconfortável!"
        ),
        "onde_vira_obra": (
            "Verificação do Estado Limite de Vibrações Excessivas (NBR 6118) em lajes de grande vão, passarelas "
            "metálicas de pedestres e arquibancadas de estádios."
        ),
        "pergunta_obra": (
            "Uma passarela tem rigidez modal equivalente k = 1,6 × 10⁶ N/m (1.600 kN/m) e massa modal efetiva "
            "m = 10.000 kg. Qual sua frequência angular ω_n (rad/s) e frequência natural f_n (Hz), e há alerta de passo humano (~2 Hz)?"
        ),
        "gabarito_obra": (
            "ω_n = √(1,6×10⁶ / 10.000) = √160 ≈ 12,65 rad/s -> f_n = 12,65 / (2π) ≈ 2,01 Hz. "
            "Sim: f_n ≈ 2,01 Hz coincide com a cadência de caminhada (~2 Hz), exigindo irrigecimento (aumentar I) ou amortecedor."
        ),
    },
    # 15. P4 — Resistência dos Materiais I (Lei de Hooke Axial & Torção)
    {
        "gatilhos": ["lei de hooke", "alongamento axial", "pl/ea", "torcao", "momento polar", "resistencia dos materiais i", "deformacao axial"],
        "eixo": "Resistência dos Materiais I",
        "periodos": ["P4", "P5", "P8"],
        "disciplinas_alvo": [
            "Resistência dos Materiais I",
            "Resistência dos Materiais II",
            "Estruturas Metálicas",
        ],
        "unidades_chave": ["MPa", "GPa", "mm", "kN"],
        "conceito": "Deformação Axial pela Lei de Hooke (ΔL = P·L / E·A) e Cisalhamento por Torção",
        "formula": "σ = P / A  |  ΔL = (P · L) / (E · A)  |  τ_max = (T · r) / J",
        "pratica_obra": (
            "Mesmo quando a tensão σ = P/A resiste com folga ao escoamento f_y, tirantes longos de aço sofrem alongamento "
            "elástico ΔL = P·L/(E·A) relevante. Em marquises atirantadas e estais, não compensar esse ΔL na montagem deixa a ponta arriada."
        ),
        "onde_vira_obra": (
            "Protensão/regulagem de esticadores em tirantes de coberturas metálicas e vigas de borda submetidas "
            "à torção de compatibilidade por marquises em balanço."
        ),
        "pergunta_obra": (
            "Um tirante de aço (E = 210 GPa = 210.000 MPa) com seção A = 1.000 mm² e comprimento L = 4,0 m (4.000 mm) "
            "recebe tração axial P = 210 kN (210.000 N). Qual a tensão normal σ (MPa) e o alongamento elástico ΔL (mm)?"
        ),
        "gabarito_obra": (
            "σ = 210.000 N / 1.000 mm² = 210 MPa. "
            "ΔL = (210.000 × 4.000) / (210.000 × 1.000) = 4,0 mm."
        ),
    },
    # 16. P4 — Fenômenos de Transporte (Número de Reynolds & Viscosidade)
    {
        "gatilhos": ["reynolds", "viscosidade", "escoamento laminar", "escoamento turbulento", "fenomenos de transporte", "camada limite"],
        "eixo": "Fenômenos de Transporte & Mecânica dos Fluidos",
        "periodos": ["P4", "P5", "P6", "P8"],
        "disciplinas_alvo": [
            "Fenômenos de Transporte",
            "Hidráulica Geral e Condutos",
            "Instalações Hidrossanitárias Prediais",
            "Saneamento Básico (Água e Esgoto)",
        ],
        "unidades_chave": ["m/s", "m²/s", "Pa·s"],
        "conceito": "Número de Reynolds, Viscosidade e Transição Laminar-Turbulenta em Condutos",
        "formula": "Re = (ρ · v · D) / μ = (v · D) / ν  |  Laminar: Re < 2.000  |  Turbulento: Re > 4.000",
        "pratica_obra": (
            "Quase toda adutora de abastecimento de água opera em regime turbulento (Re > 10⁴), onde o fator de atrito f "
            "depende da rugosidade relativa ε/D da parede do tubo (Moody); já a percolação nos poros finos do solo (Darcy) ocorre em regime estritamente laminar!"
        ),
        "onde_vira_obra": (
            "Escolha correta da lei de perda de carga em adutoras de ferro fundido/PEAD (turbulento rugoso) versus "
            "ensaios de permeabilidade e rebaixamento de lençol freático em solos finos (laminar)."
        ),
        "pergunta_obra": (
            "Água a 20 °C (viscosidade cinemática ν = 1,0 × 10⁻⁶ m²/s) escoa a v = 1,2 m/s em uma adutora de diâmetro "
            "D = 0,10 m. Qual o número de Reynolds Re e qual o regime de escoamento?"
        ),
        "gabarito_obra": (
            "Re = (1,2 × 0,10) / 1,0×10⁻⁶ = 0,12 / 10⁻⁶ = 120.000 (1,2 × 10⁵). "
            "Como Re = 120.000 > 4.000, o escoamento é francamente turbulento."
        ),
    },
    # 17. P4 — Materiais de Construção Civil I (Granulometria & Módulo de Finura)
    {
        "gatilhos": ["granulometria", "modulo de finura", "curva granulometrica", "agregado miudo", "peneiramento", "materiais i", "nbr 7211"],
        "eixo": "Materiais de Construção Civil I",
        "periodos": ["P4", "P5", "P6", "P8"],
        "disciplinas_alvo": [
            "Materiais de Construção Civil I",
            "Materiais de Construção Civil II",
            "Pavimentação Rodoviária e Urbana",
        ],
        "unidades_chave": ["NBR 7211", "NBR NM 248", "mm", "%"],
        "conceito": "Composição Granulométrica e Módulo de Finura de Agregados (ABNT NBR 7211)",
        "formula": "MF = [Σ (% retida acumulada nas peneiras da série normal)] / 100  |  Zona ótima areia: 2,20 <= MF <= 2,90",
        "pratica_obra": (
            "Uma areia muito fina (MF < 1,55) possui superfície específica enorme, exigindo muito mais água de amassamento "
            "para manter o abatimento (slump) — e se o canteiro adicionar água sem ajustar o cimento, a relação a/c sobe e a resistência despenca!"
        ),
        "onde_vira_obra": (
            "Recebimento de cargas de areia e brita na baia do canteiro/central: redosar traço de concreto e argamassa "
            "de revestimento sempre que o Módulo de Finura mudar de fornecedor."
        ),
        "pergunta_obra": (
            "No ensaio granulométrico de uma areia nas peneiras da série normal (9,5 mm a 0,15 mm), as porcentagens "
            "retidas acumuladas foram [0, 0, 6, 18, 38, 63, 85, 95] %. Qual o Módulo de Finura MF?"
        ),
        "gabarito_obra": (
            "Soma das porcentagens retidas acumuladas na série normal: 0 + 0 + 6 + 18 + 38 + 63 + 85 + 95 = 305. "
            "Logo, MF = 305 / 100 = 3,05 (areia média-grossa na zona utilizável superior da NBR 7211)."
        ),
    },
]
