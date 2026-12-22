"""
SUB-ROTINA DE CONHECIMENTO & AJUDA: `glossario_dados.py`
========================================================
Centraliza, 100% offline e auditável:
1. O Manual Prático de Uso do Prancheta Civil (como auxiliar de estudos com PRISMA).
2. O Glossário Geral (Jornada Engenharia Civil P0–P10 + Metodologia PRISMA + Unidades SI),
   filtrável pelos 4 macro-ciclos da formação (`ingresso`, `basico`, `profissionalizante`, `avancado`).
"""

from typing import Any, Dict, List


CICLOS_JORNADA_FILTRO: List[Dict[str, str]] = [
    {"id": "todos", "rotulo": "Todos os Ciclos", "faixa": "P0–P10"},
    {"id": "ingresso", "rotulo": "Ingresso · P0", "faixa": "P0"},
    {"id": "basico", "rotulo": "Ciclo Básico · P1–P4", "faixa": "P1–P4"},
    {"id": "profissionalizante", "rotulo": "Profissionalizante · P5–P7", "faixa": "P5–P7"},
    {"id": "avancado", "rotulo": "Avançado & Obra · P8–P10", "faixa": "P8–P10"},
]


def mapear_periodo_para_ciclo_jornada(periodo_codigo: str) -> str:
    """Converte `P0..P10` no identificador canônico de ciclo (`ingresso`, `basico`, `profissionalizante`, `avancado`)."""
    cod = str(periodo_codigo or "P5").strip().upper()
    if cod == "P0":
        return "ingresso"
    if cod in ("P1", "P2", "P3", "P4"):
        return "basico"
    if cod in ("P5", "P6", "P7"):
        return "profissionalizante"
    if cod in ("P8", "P9", "P10"):
        return "avancado"
    return "profissionalizante"


MANUAL_USO_PRANCHETA: List[Dict[str, Any]] = [
    {
        "numero": "01",
        "fase": "Captura",
        "titulo": "Envie lousa, PDF ou texto em segundos",
        "resumo": "Na aba Estudar, solte uma foto do quadro, um PDF da apostila, use o botão Câmera ou cole um print com Ctrl+V / ⌘V.",
        "passos": [
            "Escolha a Matéria (ex.: Mecânica dos Solos, Concreto Armado I) e marque 'Marcado para prova' se o tema cair na P1/P2.",
            "Para fotos da lousa, o motor RapidOCR lê automaticamente o quadro e gera 3 Pins Socráticos (① Input, ② Elaboração, ③ Output).",
            "Se o OCR trocar algum símbolo (ex.: σ' por σ ou 48 por 4B), clique em 'Corrigir Texto OCR (Treino I2)' na coluna esquerda para ajustar e reprocessar.",
        ],
        "dica": "Na VM, o buffer rotativo guarda as 25 fotos mais recentes em disco para economizar espaço — mas o texto OCR, resumo, fórmulas e anotações nunca são apagados.",
    },
    {
        "numero": "02",
        "fase": "Etapa 1 · Leitura & Dados",
        "titulo": "Ative sua mente antes de ver o resumo (Véu Socrático)",
        "resumo": "Ler resumo pronto dá falsa sensação de domínio. O PRISMA protege a síntese sob o Véu Socrático até você levantar os dados essenciais.",
        "passos": [
            "Escolha seu Foco & Objetivo (Prova, Lista de Cálculo, Dúvida de Aula ou Canteiro de Obra).",
            "Responda à pergunta socrática de Leitura & Dados citando grandezas, símbolos e unidades SI (kN, m, kPa, MPa) que você enxergou na fonte.",
            "Se travar, clique em 'Pergunta-pista (1/3..3/3)' para receber uma orientação sem spoiler. Validou? O Véu abre e a Etapa 2 destrava!",
        ],
        "dica": "Em emergência de véspera de prova, use 'Modo Consulta Rápida (sem crédito cognitivo)' para abrir a síntese na hora sem distorcer seu perfil.",
    },
    {
        "numero": "03",
        "fase": "Etapa 2 · Modelagem Física",
        "titulo": "Entenda o fenômeno físico e construa sua Conexão",
        "resumo": "Antes de decorar fórmula, conecte quem solicita a estrutura, quem resiste e o que acontece quando uma variável dobra ou cai pela metade.",
        "passos": [
            "Responda à pergunta de Modelagem Física usando causa e efeito ('aumenta porque...', 'cai no denominador...', 'rompe quando...').",
            "Explore os cards de Equações & Prática de Obra para ligar cada fórmula à segurança real do canteiro e às normas ABNT NBR.",
            "Escreva sua Conexão Interdisciplinar (mín. 8 palavras): explique o princípio físico e em qual OUTRA matéria ou obra real ele volta a aparecer.",
        ],
        "dica": "Ao fechar Foco + Engajamento Construtivo + Transferência de Invariantes, o app sinaliza o Vetor FET Completo e destrava a Etapa 3.",
    },
    {
        "numero": "04",
        "fase": "Etapa 3 · Verificação & Decisão",
        "titulo": "Treine com a Trava Pré-Cálculo PRISMA nas 3 Estações",
        "resumo": "O gabarito nunca abre no impulso. Você passa por 3 estações persistidas (Auditoria SI, Obra & Segurança, Sensibilidade & Memorial).",
        "passos": [
            "Escreva seu raciocínio técnico com grandezas e unidades — seus rascunhos são salvos automaticamente a cada 800 ms.",
            "Confira e marque os 3 gates pré-saída (Dados conferidos, Unidades SI, Ordem de grandeza) e clique em 'Verificar Trava & Comparar'.",
            "Autoavalie sua Autonomia Técnica ('Autônomo', 'Com perguntas-pista' ou 'Precisei revisar'). Se travou, indique a etapa do gargalo e registre um ajuste curto para avançar.",
            "Conclua na Estação Agêntica (Operação 13 · A1): audite uma saída simulada de IA/software com erro físico ou normativo e dê um comando corretivo soberano, ou gere o 'Comando Socrático p/ IA' para usar em qualquer IA externa sem receber cola pronta.",
        ],
        "dica": "Responder só 1 de 3 estações nunca gera 100% falso: o Domínio real combina Leitura & Dados (20%), Modelagem/Transferência (25%) e as 3 Estações de Verificação (55%).",
    },
    {
        "numero": "05",
        "fase": "Rotina Semanal",
        "titulo": "Combine Timer Socrático, Cronograma, Férias e Matérias",
        "resumo": "Use o app como painel completo da semana: equilibre Teoria e Cálculo conforme a etapa ativa da sua jornada P0–P10 de Engenharia Civil.",
        "passos": [
            "Timer Socrático (topo): defina o tempo na Sessão de Foco; ao encerrar o bloco de Teoria, registre em 1 frase o princípio físico e credite os minutos na matéria.",
            "Cronograma & Calendário: cadastre provas e listas, edite prazos quando mudarem, exporte o arquivo .ics para o Google Agenda e faça o Debrief rápido ao concluir.",
            "Modo Férias: vídeos e leituras leves de 15–25 min filtráveis por ciclo (P0 a P10) que renovam toda segunda-feira, com Lente Intencional e salvamento na Biblioteca.",
            "Matérias: acompanhe o Termômetro PRISMA (I · E · O) de cada disciplina e clique em 'Iniciar Estudo Mediado' para abrir já filtrado.",
        ],
        "dica": "Acompanhe no topo da aba Estudar o Perfil Longitudinal PRISMA: ele mostra sua maturidade real (0–100%), as 13 operações (I1–O4 + A1) e todos os Marcos conquistados.",
    },
    {
        "numero": "06",
        "fase": "Ponte com o Professor & Backup",
        "titulo": "Leve dúvidas prontas ao professor e proteja seus dados",
        "resumo": "Nenhum software substitui professores, monitores e colegas. O PRISMA prepara o terreno para o encontro humano e exporta seu caderno.",
        "passos": [
            "Clique em 'Ponte com o Professor' dentro de qualquer estudo para gerar uma pergunta socrática calibrada com o que você já analisou — pronta para copiar ou mandar no WhatsApp.",
            "Use 'Exportar PDF', 'E-mail' ou 'WhatsApp' para levar seu resumo com fórmulas, conexão interdisciplinar, anotações e pergunta de Ponte com o Professor.",
            "Na Biblioteca, clique em 'Backup' para baixar seu JSON v3.0 completo e em 'Restaurar' caso queira recuperar seus estudos em outro computador.",
        ],
        "dica": "No iPhone (Safari), toque em Compartilhar -> 'Adicionar à Tela de Início' para usar o Prancheta Civil em tela cheia como aplicativo nativo.",
    },
]


GLOSSARIO_GERAL: List[Dict[str, Any]] = [
    # --- CATEGORIA 1: PRISMA & COGNIÇÃO ---
    {
        "termo": "Metodologia PRISMA",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Protocolo de Instrumentação Socrática e Modelagem Autônoma (baseado em Sócrates, Pólya, Vygotsky, Rabardel, Zimmerman, Chi e Perkins & Salomon): refrata o estudo em 3 etapas de engenharia.",
        "formula_ou_sinal": "1. Leitura & Dados (I1–I4) -> 2. Modelagem Física (E1–E4) -> 3. Verificação & Decisão (O1–O4)",
        "na_pratica": "Em vez de entregar resumos mastigados, o app faz perguntas graduadas para que o raciocínio fique gravado na sua cabeça na hora da prova e da obra.",
    },
    {
        "termo": "Vetor FET (Foco · Engajamento · Transferência)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Os 3 critérios verificados pelo PRISMA para garantir estudo ativo real: Foco & Objetivo (Zimmerman), Engajamento Construtivo (Chi/ICAP) e Transferência de Invariantes (Perkins & Salomon).",
        "formula_ou_sinal": "F (Foco & Objetivo) + E (Engajamento Construtivo) + T (Invariante + Novo Domínio)",
        "na_pratica": "Evita o 'estudo no piloto automático': você sabe por que está lendo, prova que pensou e conecta o princípio a outra disciplina ou canteiro.",
    },
    {
        "termo": "Véu Socrático",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Proteção progressiva na Fase 1 que mantém a síntese e o mapa recolhidos até você registrar sua percepção inicial de dados e unidades.",
        "formula_ou_sinal": "Fase 1: Input validado -> Desvelamento da Síntese",
        "na_pratica": "Combate o efeito muleta. Se estiver com pressa na véspera da prova, existe o botão honesto 'Modo Consulta Rápida (sem crédito cognitivo)'.",
    },
    {
        "termo": "Escada Maiêutica (3 Perguntas-Pista)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Três níveis progressivos de perguntas que ajudam quando você trava sem nunca entregar a resposta pronta nem destravar o gabarito sozinhas.",
        "formula_ou_sinal": "Degrau 1 (Focalização) -> Degrau 2 (Causa/Efeito) -> Degrau 3 (Caso-Limite)",
        "na_pratica": "Resolver sem pistas registra Nível Autônomo; resolver com pistas registra Nível Mediado. Com o tempo, você precisa de menos andaimes.",
    },
    {
        "termo": "Trava Pré-Cálculo PRISMA (Checklist Dimensional)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Trava da Etapa 3 que exige rascunho técnico real e marcação ativa dos 3 gates (Dados, Unidades SI e Ordem de Grandeza) antes de abrir o referencial.",
        "formula_ou_sinal": "Rascunho validado + [Gate 1, Gate 2, Gate 3] -> Comparar Referencial",
        "na_pratica": "Treina o hábito de engenheiro de nunca assinar ou entregar um número sem conferir unidades e plausibilidade física.",
    },
    {
        "termo": "Funções de Input (I1 a I4)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Quatro capacidades de leitura técnica antes da conta: I1 Exploração de dados/contorno, I2 Precisão simbólica, I3 Homogeneidade SI e I4 Múltiplas fontes.",
        "formula_ou_sinal": "I1 (Contorno) · I2 (Símbolos) · I3 (SI) · I4 (Lousa + Texto + Norma)",
        "na_pratica": "A maioria dos erros em provas de Civil não é de matemática avançada, mas de Input (trocar σ por σ' ou misturar cm com m).",
    },
    {
        "termo": "Funções de Elaboração (E1 a E4)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Quatro capacidades de modelagem física: E1 Fenômeno governante, E2 Filtragem de relevância, E3 Sensibilidade não-linear (expoentes) e E4 Comparação lógica.",
        "formula_ou_sinal": "E1 (Fenômeno) · E2 (Relevância) · E3 (Expoentes) · E4 (Comparação)",
        "na_pratica": "Permite prever mentalmente o que acontece antes de tocar na calculadora (ex.: dobrar o vão multiplica a flecha por 16x).",
    },
    {
        "termo": "Funções de Output (O1 a O4)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Quatro capacidades de execução segura: O1 Contenção da impulsividade, O2 Auditoria de ordem de grandeza, O3 Comunicação descentralizada e O4 Decisão de obra.",
        "formula_ou_sinal": "O1 (Freio) · O2 (Ordem 10³) · O3 (Memorial claro) · O4 (Decisão)",
        "na_pratica": "Garante que outro engenheiro ou professor entenda sua resposta completa (valor + unidade + justificativa) e que ela vire ação segura em obra.",
    },
    {
        "termo": "Ponte com o Professor",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Protocolo gerado pelo app com tudo o que você já analisou + uma pergunta socrática calibrada para levar ao professor, monitor ou colega.",
        "formula_ou_sinal": "Impasse Real -> Botão 'Ponte com o Professor' -> Diálogo Humano",
        "na_pratica": "Em vez de chegar dizendo 'não entendi nada', você apresenta seu raciocínio e faz uma pergunta técnica cirúrgica.",
    },
    {
        "termo": "Maturidade Longitudinal vs. Domínio do Estudo",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Domínio (%) mede o quanto você concluiu de UM estudo (20% Leitura + 25% Modelagem/Transferência + 55% 3 Estações). Maturidade (%) mede sua evolução acumulada nas 13 operações (I1–O4 + A1).",
        "formula_ou_sinal": "Domínio = 0,20·L + 0,25·MT + 0,55·(Q1+Q2+Q3)/3",
        "na_pratica": "Se você errar e depois acertar de forma autônoma, o app dispara o marco 'Superação de Gargalo' — celebrando progresso real.",
    },
    {
        "termo": "Orquestração Socrática Agêntica (A1)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Operação 13 do PRISMA (fase Regência Agêntica): inverte o vetor socrático para que o engenheiro audite premissas, unidades SI e normas ABNT em respostas de IA/softwares e emita comandos corretivos soberanos.",
        "formula_ou_sinal": "4 (Leitura) + 4 (Modelagem) + 4 (Verificação) + 1 (A1 · Regência Agêntica) = 13 Operações",
        "na_pratica": "Treina soberania humana sobre IA: em vez de aceitar contas prontas ou alucinações normativas, você audita a falha e comanda a IA com cláusulas que proíbem cola pronta.",
    },
    {
        "termo": "Média Ponderada SiSU & Coerência TRI (ENEM)",
        "categoria": "PRISMA & Cognição",
        "ciclos": ["ingresso"],
        "resumo_curto": "Cálculo ponderado das 5 áreas do ENEM segundo os pesos do edital da universidade e princípio da Teoria de Resposta ao Item (acertar fáceis/médias antes das difíceis).",
        "formula_ou_sinal": "M_SiSU = (Σ w_i · N_i) / (Σ w_i)   |   Trava Anti-Chute (A..E só após física + unidades)",
        "na_pratica": "Em Engenharia Civil, Matemática (peso 3–4) e Natureza (peso 2–3) puxam a nota de corte, e eliminar erros de distração nas questões fáceis valoriza sua proficiência TRI.",
    },

    # --- CATEGORIA 2: ESTRUTURAS & CONCRETO ---
    {
        "termo": "Flexão Simples & Domínios 2, 3 e 4 (NBR 6118)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Regimes de deformação na ruptura de vigas de concreto armado definidos pela posição relativa da linha neutra (x/d).",
        "formula_ou_sinal": "x/d <= 0,45 (fck <= 50 MPa) -> Domínio 2/3 (dúctil) | > 0,628 -> Domínio 4 (frágil)",
        "na_pratica": "Vigas devem trabalhar nos Domínios 2 ou 3 para que o aço escoe e a viga 'avise' (fissure) antes de romper. Domínio 4 é ruptura frágil proibida sem armadura dupla.",
    },
    {
        "termo": "Comprimento de Ancoragem (lb) e Cobrimento Nominal (c_nom)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "lb é o comprimento mínimo para a barra de aço transferir esforço ao concreto sem escorregar; c_nom é a camada de concreto que protege a armadura contra corrosão.",
        "formula_ou_sinal": "l_b = (φ / 4)·(f_yd / f_bd)  |  c_nom = c_min + Δc (CAA I a IV)",
        "na_pratica": "Em obra litorânea (CAA III), vigas e pilares exigem c_nom = 40 mm. Espaçadores ('cocadas') menores causam corrosão precoce e desplacamento.",
    },
    {
        "termo": "Linha Elástica e Flecha Máxima (ELS)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["basico", "profissionalizante"],
        "resumo_curto": "Deslocamento vertical máximo de uma viga sob carregamento no Estado-Limite de Serviço (conforto, fissuração e integridade de alvenarias).",
        "formula_ou_sinal": "δ_máx = (5 · q · L⁴) / (384 · E · I)   |   Limite usual ≈ L / 250",
        "na_pratica": "Como a flecha depende de L⁴, dobrar o vão livre sem aumentar a rigidez E·I multiplica a flecha por 16 vezes!",
    },
    {
        "termo": "Flambagem de Pilares (Carga Crítica de Euler)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Instabilidade lateral súbita de elementos esbeltos comprimidos antes mesmo de o material atingir sua tensão limite de escoamento.",
        "formula_ou_sinal": "P_cr = (π² · E · I_mín) / L_e²",
        "na_pratica": "O pilar sempre flamba em torno do eixo de MENOR inércia (I_mín). Travar o pilar no meio do pé-direito corta Le pela metade e quadruplica P_cr.",
    },
    {
        "termo": "Momento de Inércia (I)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["basico", "profissionalizante"],
        "resumo_curto": "Propriedade geométrica da seção transversal que mede sua resistência à flexão em torno de um eixo.",
        "formula_ou_sinal": "Seção retangular: I = (b · h³) / 12",
        "na_pratica": "A altura h entra ao CUBO (h³): dobrar a altura de uma viga multiplica sua rigidez à flexão por 8 vezes (muito mais eficiente que dobrar a largura b).",
    },
    {
        "termo": "Torção Uniforme (Seção Fechada vs. Perfil Aberto)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Esforço que gira a seção transversal em torno do eixo longitudinal, gerando tensões cisalhantes.",
        "formula_ou_sinal": "τ_máx = (T · r) / J   |   θ = (T · L) / (G · J)",
        "na_pratica": "Seções fechadas (tubo/caixão) formam fluxo contínuo de cisalhamento e resistem dezenas de vezes mais à torção que perfis abertos ('U' ou 'I') de mesma massa.",
    },
    {
        "termo": "Viga Hiperestática e Grau de Hiperestaticidade",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Estrutura com mais incógnitas de apoio/ligação do que equações da estática (ΣFx=0, ΣFy=0, ΣM=0), exigindo equações de compatibilidade de deformações.",
        "formula_ou_sinal": "g = r - e  (Método das Forças / Deslocamentos / Cross)",
        "na_pratica": "Em estruturas hiperestáticas, recalques de apoio ou variações de temperatura geram esforços internos extras (diferente das isostáticas).",
    },
    {
        "termo": "Círculo de Mohr (Tensões Principais)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["profissionalizante"],
        "resumo_curto": "Representação gráfica que determina as tensões normais máxima/mínima (σ1, σ2) e o cisalhamento máximo (τ_máx) em qualquer plano inclinado.",
        "formula_ou_sinal": "σ_1,2 = (σ_x+σ_y)/2 ± √[((σ_x-σ_y)/2)² + τ_xy²]",
        "na_pratica": "Usado tanto em Resistência dos Materiais (ruptura de vigas/eixos) quanto em Mecânica dos Solos (envelope de Mohr-Coulomb).",
    },
    {
        "termo": "Coeficiente de Modificação k_mod em Madeira (ABNT NBR 7190)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["avancado"],
        "resumo_curto": "Fator que ajusta a resistência característica da madeira conforme a classe de carregamento (duração), a umidade ambiente e a classificação visual/mecânica das peças.",
        "formula_ou_sinal": "k_mod = k_mod1 · k_mod2 · k_mod3   |   f_c0,d = (k_mod · f_c0,k) / 1,4",
        "na_pratica": "Em tesouras e passarelas externas úmidas sob carga permanente, k_mod cai para ~0,45 e reduz f_cd a menos de 1/3 do f_ck de ensaio rápido!",
    },
    {
        "termo": "Concreto Protendido e Perdas de Protensão (ABNT NBR 6118)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["avancado"],
        "resumo_curto": "Introdução prévia de esforços de compressão excêntrica por cabos/cordoalhas de alta resistência para anular trações de serviço e vencer grandes vãos sem fissuras.",
        "formula_ou_sinal": "σ_inf = -P_∞/A - (P_∞·e)/W + M/W   (descontadas perdas imediatas e progressivas)",
        "na_pratica": "No ato da protensão na obra, controla-se pressão manométrica + alongamento da cordoalha e exige-se resistência mínima f_ckj comprovada em corpo de prova.",
    },
    {
        "termo": "Trem-Tipo TB-450, Impacto Vertical (CIV) e Linha de Influência (ABNT NBR 7188)",
        "categoria": "Estruturas & Concreto",
        "ciclos": ["avancado"],
        "resumo_curto": "Veículo-padrão rodoviário brasileiro de 450 kN (3 eixos de 150 kN + multidão de 5 kN/m²) posicionado sobre a Linha de Influência e majorado pelo impacto dinâmico.",
        "formula_ou_sinal": "CIV = 1,35 (L < 10 m)  ou  1 + 1,06 · [20 / (L + 50)]  (10 <= L <= 200 m)",
        "na_pratica": "Define a envoltória máxima de momentos fletores e cortantes em tabuleiros, vigas longarinas e aparelhos de apoio de pontes e viadutos.",
    },

    # --- CATEGORIA 3: GEOTECNIA & SOLOS ---
    {
        "termo": "Princípio das Tensões Efetivas (Terzaghi)",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Lei fundamental da Mecânica dos Solos: quem controla resistência ao cisalhamento e recalques é a tensão efetiva (contato grão-a-grão), não a tensão total.",
        "formula_ou_sinal": "σ' = σ - u   (u = γ_w · h_w)",
        "na_pratica": "Se o lençol freático sobe após chuva forte, a poropressão u cresce, σ' despenca e o talude ou escavação perde resistência e rompe.",
    },
    {
        "termo": "Critério de Ruptura de Mohr-Coulomb",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Define a resistência máxima ao cisalhamento de um solo combinando coesão efetiva (c') e atrito interno (φ') mobilizado pela tensão efetiva.",
        "formula_ou_sinal": "τ_r = c' + σ' · tan(φ')",
        "na_pratica": "Areias limpas têm c' ≈ 0 (dependem 100% de σ' e φ'); argilas têm coesão, mas perdem resistência rapidamente quando saturadas sem drenagem.",
    },
    {
        "termo": "Empuxos de Terra Ativo e Passivo (Rankine)",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Forças horizontais que o maciço de solo exerce sobre muros de arrimo e cortinas de contenção (ativo: solo empurra; passivo: solo resiste ao avanço).",
        "formula_ou_sinal": "K_a = tan²(45° - φ'/2)  |  K_p = 1 / K_a  |  E_a = 0,5·γ·H²·K_a",
        "na_pratica": "Nunca esqueça drenos (barbacãs) no muro de arrimo: a água tem K = 1,0 (3x maior que K_a ≈ 0,33) e pode tombar o muro em dias de chuva.",
    },
    {
        "termo": "Sondagem SPT (N_SPT) e Bulbo de Tensões",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Ensaio de campo que mede a resistência do solo pelo número de golpes para cravar 30 cm do amostrador; o bulbo indica até que profundidade a fundação carrega o terreno.",
        "formula_ou_sinal": "σ_adm ≈ 20 · N_SPT (kPa, pré-dim.)  |  Prof. Bulbo ≈ 1,5·B a 2·B",
        "na_pratica": "Uma crosta dura superficial sobre argila mole (N_SPT = 2) dentro do bulbo gera recalques graves — exige fundação profunda (estacas).",
    },
    {
        "termo": "Índice de Vazios (e) vs. Porosidade (n)",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante"],
        "resumo_curto": "Ambos medem o volume de vazios do solo, mas com denominadores diferentes: e divide pelo volume de sólidos (Vs); n divide pelo volume total (Vt).",
        "formula_ou_sinal": "e = V_v / V_s   |   n = V_v / V_t = e / (1 + e)",
        "na_pratica": "Atenção no Input (I2): n é sempre menor que 1 (0 a 100%), enquanto o índice de vazios e pode facilmente ser maior que 1 em argilas moles!",
    },
    {
        "termo": "Adensamento Primário (Recalque em Argilas)",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Deformação lenta de argilas saturadas à medida que a água sai dos poros e a sobrecarga se transfere da poropressão u para a tensão efetiva σ'.",
        "formula_ou_sinal": "t ∝ H_d² / c_v  (tempo cresce com o quadrado da distância de drenagem)",
        "na_pratica": "Drenos verticais de areia/geossintético reduzem H_d e aceleram em dezenas de vezes o recalque antes de construir o pavimento ou prédio.",
    },
    {
        "termo": "RQD (Rock Quality Designation) em Testemunhos de Rocha",
        "categoria": "Geotecnia & Solos",
        "ciclos": ["basico", "profissionalizante", "avancado"],
        "resumo_curto": "Índice geológico-geotécnico obtido em sondagem rotativa somando apenas os fragmentos sãos de rocha com comprimento >= 10 cm divididos pelo avanço da manobra.",
        "formula_ou_sinal": "RQD (%) = [Σ(comprimentos >= 10 cm) / L_manobra] × 100%",
        "na_pratica": "Distingue rocha sã (RQD > 75%) de maciço intensamente fraturado (RQD < 50%), orientando tirantes, túneis e embutimento de estacas escavadas em rocha.",
    },

    # --- CATEGORIA 4: HIDRÁULICA & HIDROLOGIA ---
    {
        "termo": "Equação da Continuidade e Bernoulli",
        "categoria": "Hidráulica & Hidrologia",
        "ciclos": ["ingresso", "basico", "profissionalizante"],
        "resumo_curto": "Conservação de massa (vazão constante) e conservação de energia mecânica (carga de posição + pressão + cinética) ao longo de uma tubulação.",
        "formula_ou_sinal": "Q = A · V   |   z_1 + P_1/γ + V_1²/(2g) = z_2 + P_2/γ + V_2²/(2g) + h_f",
        "na_pratica": "Quando o diâmetro cai pela metade, a área cai 4x, a velocidade sobe 4x e a perda de carga dispara dramaticamente.",
    },
    {
        "termo": "Perda de Carga (Darcy-Weisbach e Hazen-Williams)",
        "categoria": "Hidráulica & Hidrologia",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Energia dissipada por atrito do fluido nas paredes da tubulação e nas conexões (perdas localizadas).",
        "formula_ou_sinal": "h_f = f · (L/D) · (V² / 2g)  ∝  Q² / D⁵",
        "na_pratica": "O diâmetro D está na QUINTA potência no denominador (D⁵)! Reduzir levemente o diâmetro da adutora para 'economizar tubo' explode o gasto de energia da bomba.",
    },
    {
        "termo": "Fórmula de Manning (Canais Abertos e Drenagem)",
        "categoria": "Hidráulica & Hidrologia",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Calcula velocidade e vazão em escoamento livre por gravidade (sarjetas, galerias, canais e rios).",
        "formula_ou_sinal": "V = (1 / n) · R_h^(2/3) · I^(1/2)   |   Q = A · V",
        "na_pratica": "Se um canal de concreto (n = 0,013) fica assoreado/com mato (n = 0,030), a capacidade de escoamento cai para ~43%, causando alagamento.",
    },
    {
        "termo": "Método Racional (Vazão de Pico Pluvial)",
        "categoria": "Hidráulica & Hidrologia",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Estima a vazão máxima de escoamento superficial em microbacias urbanas para dimensionar bocas-de-lobo e galerias pluviais.",
        "formula_ou_sinal": "Q (m³/s) = (C · i · A) / 3,6   [i em mm/h, A em km²]",
        "na_pratica": "Impermeabilizar um bairro (C passando de 0,25 para 0,85) mais que triplica a vazão de pico sem chover uma gota a mais.",
    },
    {
        "termo": "Método dos Pesos Relativos em Água Fria (ABNT NBR 5626)",
        "categoria": "Hidráulica & Hidrologia",
        "ciclos": ["profissionalizante"],
        "resumo_curto": "Modelo probabilístico de simultaneidade para dimensionar barriletes, colunas e ramais prediais sem superdimensionar diâmetros.",
        "formula_ou_sinal": "Q (L/s) = 0,30 · √(ΣP)   |   V <= 3,0 m/s   |   1,0 mca <= P <= 40 mca",
        "na_pratica": "Garante pressão dinâmica mínima nos chuveiros do último pavimento e exige Válvula Redutora de Pressão (VRP) nos andares inferiores de torres altas.",
    },

    # --- CATEGORIA 5: MATERIAIS, OBRA & NORMAS ---
    {
        "termo": "Lei de Abrams (Relação Água/Cimento — a/c)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["basico", "profissionalizante"],
        "resumo_curto": "A resistência à compressão (fck) e a durabilidade do concreto dependem inversamente do fator água/cimento.",
        "formula_ou_sinal": "f_c = A / B^(a/c)   |   f_cd = f_ck / 1,4  (NBR 6118)",
        "na_pratica": "PROIBIDO adicionar água livre no caminhão-betoneira para aumentar o Slump! Isso despenca o fck e aumenta a porosidade; use aditivo plastificante.",
    },
    {
        "termo": "Empolamento de Solos (Terraplenagem)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["basico", "profissionalizante", "avancado"],
        "resumo_curto": "Aumento de volume que o solo sofre ao ser escavado do estado natural (corte) para o estado solto no caminhão basculante.",
        "formula_ou_sinal": "V_solto = V_corte · (1 + E)   [E típico: 25% a 30%]",
        "na_pratica": "1.000 m³ de corte no projeto viram 1.250 m³ soltos (125 viagens de caminhão de 10 m³, e não 100!). Esquecer isso estoura o orçamento.",
    },
    {
        "termo": "ELU vs. ELS (Estados-Limites da NBR 6118)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "ELU (Último) evita colapso/ruptura estrutural; ELS (Serviço) garante conforto, durabilidade, controle de fissuras e flechas aceitáveis no dia a dia.",
        "formula_ou_sinal": "ELU: S_d <= R_d (segurança)  |  ELS: δ <= L/250, w_k <= w_lim",
        "na_pratica": "Uma viga pode passar com folga no ELU (não cai) e ainda assim falhar no ELS (trinca paredes e trava portas por flecha excessiva).",
    },
    {
        "termo": "Principais Normas ABNT da Jornada Civil (P0–P10)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["basico", "profissionalizante", "avancado"],
        "resumo_curto": "Referências normativas indispensáveis do Ciclo Básico ao TCC e à fiscalização de obras civis no Brasil.",
        "formula_ou_sinal": "NBR 6118 (Concreto) · NBR 6122 (Fundações) · NBR 8800 (Aço) · NBR 7190 (Madeira) · NBR 5626/5410 (Prediais) · NBR 15575 · NR-18",
        "na_pratica": "Citar a norma correta na prova, no laudo ou no diário de obra fundamenta sua decisão técnica com autoridade profissional.",
    },
    {
        "termo": "Corrente de Projeto, Queda de Tensão e Coordenação (ABNT NBR 5410)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["profissionalizante"],
        "resumo_curto": "Tríade de dimensionamento seguro de circuitos elétricos de baixa tensão: capacidade de condução corrigida, limite de queda de tensão e proteção por disjuntor/DR.",
        "formula_ou_sinal": "I_B = P / (V · cosφ)   |   I_B <= I_n <= I_z   |   ΔV% <= 4% (circuitos terminais)",
        "na_pratica": "Evita aquecimento de cabos agrupados em eletrodutos e garante seccionamento automático + proteção diferencial-residual (DR <= 30 mA) em áreas molhadas.",
    },
    {
        "termo": "Raio Mínimo de Curva Horizontal e Superelevação (DNIT)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Equilíbrio dinâmico centrífugo de veículos em curvas rodoviárias combinando inclinação transversal da pista (superelevação e) e atrito pneu-pavimento (f).",
        "formula_ou_sinal": "R_mín = V² / [127 · (e_máx + f_t)]   [V em km/h, R em m]",
        "na_pratica": "Como a velocidade entra ao quadrado (V²), aumentar a velocidade diretriz de 60 para 90 km/h exige mais que o dobro do raio horizontal mínimo.",
    },
    {
        "termo": "Composições SINAPI, Curva ABC e BDI em Orçamentos de Obra",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["profissionalizante", "avancado"],
        "resumo_curto": "Estruturação de custos unitários diretos (coeficientes de insumos/produtividade SINAPI/TCPO), priorização de Pareto (ABC) e Benefícios e Despesas Indiretas (BDI).",
        "formula_ou_sinal": "PV = CD · (1 + BDI)   |   Faixa A da Curva ABC: ~20% dos itens = ~80% do custo",
        "na_pratica": "Negociar 5% nos insumos da Faixa A (aço, concreto usinado, fôrmas e mão de obra) protege a margem da obra muito mais que cortar itens da Faixa C.",
    },
    {
        "termo": "Proteção Coletiva (SPIQ) e Segurança de Canteiro (NR-18)",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["avancado"],
        "resumo_curto": "Diretrizes obrigatórias do Programa de Gerenciamento de Riscos (PGR) na construção civil: periferia de lajes, bandejas, escoramento de valas e andaimes.",
        "formula_ou_sinal": "Guarda-corpo 1,20 m / 0,70 m / rodapé 0,20 m   |   FS_cabos >= 5,0 em andaimes suspensos",
        "na_pratica": "Proteção coletiva instalada e laudada com ART precede o EPI: obra segura reduz acidentes graves, embargos fiscais e paralisações.",
    },
    {
        "termo": "Avaliação de Imóveis (ABNT NBR 14653), ART/CREA e Resíduos CONAMA 307",
        "categoria": "Materiais, Obra & Normas",
        "ciclos": ["avancado"],
        "resumo_curto": "Síntese legal e pericial do engenheiro civil: inferência/comparação de mercado com Grau de Fundamentação, registro prévio de ART (Lei 6.496/77) e segregação RCC.",
        "formula_ou_sinal": "CV = (s / μ) × 100% (NBR 14653-2)   |   CONAMA 307: Classes A, B, C (gesso) e D (perigosos)",
        "na_pratica": "Assinar qualquer execução, projeto ou laudo exige ART prévia no CREA, e segregar gesso/tintas na origem viabiliza reciclar > 80% do entulho mineral Classe A.",
    },

    # --- CATEGORIA 6: UNIDADES SI & CONVERSÕES ---
    {
        "termo": "Conversão de Tensões e Pressões (MPa, kPa, kgf/cm²)",
        "categoria": "Unidades SI & Conversões",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Equivalências críticas que evitam erros de fator 10³ ou 10⁶ em cálculos de Concreto, ResMat e Solos.",
        "formula_ou_sinal": "1 MPa = 1.000 kPa = 1.000 kN/m² = 1 N/mm² ≈ 10 kgf/cm²",
        "na_pratica": "Concreto C30 (30 MPa) equivale a 30.000 kPa ou 30 N/mm² (≈ 300 kgf/cm²). Nunca misture MPa com kN e m sem converter!",
    },
    {
        "termo": "Pesos Específicos Típicos de Referência (γ)",
        "categoria": "Unidades SI & Conversões",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Valores de ordem de grandeza indispensáveis para o Gate 3 (Auditoria de Plausibilidade Física no Output).",
        "formula_ou_sinal": "γ_água ≈ 10 kN/m³ · γ_solo ≈ 16–21 kN/m³ · γ_concreto armado = 25 kN/m³ · γ_aço = 78,5 kN/m³",
        "na_pratica": "Se sua conta de peso próprio de viga ou pressão de solo fugir dessas ordens de grandeza, pare: quase sempre há um erro de 10³ na conversão.",
    },
    {
        "termo": "Força, Carga Distribuída e Momento Fletor",
        "categoria": "Unidades SI & Conversões",
        "ciclos": ["ingresso", "basico", "profissionalizante", "avancado"],
        "resumo_curto": "Diferença dimensional essencial no Input (I2/I3) entre força pontual, carregamento linear e momento.",
        "formula_ou_sinal": "Força: kN  |  Carga linear: kN/m  |  Área: kN/m² (kPa)  |  Momento: kN·m",
        "na_pratica": "1 tf (tonelada-força) ≈ 10 kN. Para momento em N·mm (usando fcd em MPa), multiplique kN·m por 10⁶!",
    },
    {
        "termo": "Escala Quadrática em Plantas & Cotagem (ABNT NBR 8196)",
        "categoria": "Unidades SI & Conversões",
        "ciclos": ["ingresso", "basico"],
        "resumo_curto": "Na conversão de comprimentos em planta (escala 1:k) multiplica-se por k, mas na conversão de ÁREAS multiplica-se por k² (e volumes de maquete por k³).",
        "formula_ou_sinal": "L_real = k · L_desenho   |   A_real = k² · A_desenho   (1 m² = 10.000 cm²)",
        "na_pratica": "Pegadinha clássica do ENEM e erro grave de quantitativo CAD/BIM: na escala 1:50, 1 cm² no papel representa 2.500 cm² (= 0,25 m²) de laje real!",
    },
]


def obter_categorias_glossario() -> List[str]:
    """Retorna a lista ordenada de categorias únicas do glossário."""
    vistos: List[str] = []
    for item in GLOSSARIO_GERAL:
        cat = item["categoria"]
        if cat not in vistos:
            vistos.append(cat)
    return vistos


def obter_pacote_guia_glossario() -> Dict[str, Any]:
    """Retorna o manual completo, os filtros de ciclo e o glossário geral prontos para a API."""
    return {
        "manual_uso": MANUAL_USO_PRANCHETA,
        "glossario": GLOSSARIO_GERAL,
        "categorias_glossario": obter_categorias_glossario(),
        "ciclos_glossario": CICLOS_JORNADA_FILTRO,
        "total_verbetes": len(GLOSSARIO_GERAL),
    }
