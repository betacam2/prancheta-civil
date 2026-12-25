/**
 * PRANCHETA CIVIL — CONTROLADOR DE INTERFACE (ARQUITETURA UX v3.0)
 * ==============================================================
 * Experiência limpa, calma e focada, preservando 100% de integração
 * com todas as rotas `/api/*` do backend Python + SQLite + RapidOCR.
 */

const estado = {
  disciplinas: [],
  tarefas: [],
  resumos: [],
  ferias: [],
  feriasTodosCiclos: [],
  feriasCicloAtivo: "semana",
  feriasMeta: null,
  bufferFotos: null,
  perfilAtoMental: null,
  perfilPrisma: null,
  guiaGlossario: null,
  exemplos: [],
  _cargaInicialConcluida: false,
  _cacheTextoOriginal: {},
  _cacheEstudosDetalhe: {},
  _abasSujas: {},
  glossarioCategoriaAtiva: "Todas",
  glossarioCicloAtivo: "todos",
  ultimaNotaDiag: 50,
  ultimaFaseGargalo: "",
  ultimaSugestaoRevisaoBase: null,
  prereqDestacadoNome: "",
  emailAluno: "",
  emailSuporte: "",
  notificacaoCoordAtiva: false,
  sistemaBuild: null,
  portalPublicoUrl: "",
  _updateSemanalChecado: false,
  catalogoIes: [],
  perfilAluno: {
    nome_aluno: "",
    email_aluno: "",
    instituicao_aluno: "",
    unidade_aluno: "",
    ra_turma_aluno: "",
    objetivo_aluno: "",
    periodo_ativo: "P5",
    aceite_lgpd_perfil: "0",
  },
  sugestoesHistorico: [],
  periodoAtivo: "P5",
  periodosJornada: [],
  periodoInspecionado: "P5",
  filtroEscopoGrade: "todas",
  filtroStatusGrade: "todos",
  _jornadaInicializada: false,
  resumoAtivo: null,
  calendario: {
    ano: new Date().getFullYear(),
    mes: new Date().getMonth(), // 0..11
    diaSelecionado: "", // "YYYY-MM-DD" ou ""
  },
  arquivoSelecionado: null, // { nome, base64 }
  fonteSplitVisivel: true,
  fonteMobileExpandida: false,
  avisosHitlDescartados: {},
  alternativaEscolhidaQuiz: "",
  quizIndice: 0,
  quizPistaNivel: 0,
  pistaInputNivel: 0,
  pistaElabNivel: 0,
  inicioReflexaoTs: Date.now(),
  autoSaveTimers: {},
  pendingSaves: {},
  debriefTarefaId: null,
  entidadeEditando: null,
  ponteHumanaAtual: null,
  timer: {
    rodando: false,
    fase: "teoria", // 'teoria' | 'calculo'
    segundosRestantes: 20 * 60,
    minTeoriaPlan: 24,
    minCalculoPlan: 96,
    intervaloId: null,
  },
};

const SVG_UPLOAD_DEFAULT = `
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <path d="M12 17V11" />
    <path d="M9.5 13.5 12 11l2.5 2.5" />
  </svg>
`;

const SVG_CAMERA_READY = `
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
    <path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z" />
    <circle cx="12" cy="13" r="3.2" />
  </svg>
`;

const SVG_DOC_READY = `
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <path d="m9 15 2 2 4-4" />
  </svg>
`;

const SVG_TRASH = `
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <polyline points="3 6 5 6 21 6" />
    <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
    <path d="M10 11v6M14 11v6" />
    <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
  </svg>
`;

const SVG_CALENDAR_PLUS = `
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect x="3" y="4" width="18" height="18" rx="2.5" />
    <line x1="16" y1="2" x2="16" y2="6" />
    <line x1="8" y1="2" x2="8" y2="6" />
    <line x1="3" y1="10" x2="21" y2="10" />
    <line x1="12" y1="14" x2="12" y2="18" />
    <line x1="10" y1="16" x2="14" y2="16" />
  </svg>
`;

const SVG_ZOOM_IN = `
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="7" />
    <line x1="21" y1="21" x2="16.65" y2="16.65" />
    <line x1="11" y1="8" x2="11" y2="14" />
    <line x1="8" y1="11" x2="14" y2="11" />
  </svg>
`;

function mostrarToast(mensagem) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = mensagem;
  el.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function chamarAPI(url, opcoes = {}) {
  const resp = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  let dados = {};
  try {
    dados = await resp.json();
  } catch (_) {
    dados = {};
  }
  if (resp.status === 401 && url !== "/api/login") {
    mostrarTelaLogin(dados.erro || "Sua sessão expirou. Entre novamente.");
    throw new Error(dados.erro || "Autenticação necessária.");
  }
  if (!resp.ok) {
    throw new Error(dados.erro || "Não foi possível comunicar com o servidor local.");
  }
  return dados;
}

function mostrarTelaLogin(mensagemErro = "") {
  fecharPopoverTema();
  const gate = document.getElementById("auth-gate");
  const shell = document.getElementById("app-shell");
  const errBox = document.getElementById("login-erro");
  if (shell) shell.classList.add("hidden");
  if (gate) gate.classList.remove("hidden");
  if (errBox) {
    if (mensagemErro) {
      errBox.textContent = mensagemErro;
      errBox.classList.remove("hidden");
    } else {
      errBox.textContent = "";
      errBox.classList.add("hidden");
    }
  }
  const inputUser = document.getElementById("login-usuario");
  if (inputUser) setTimeout(() => inputUser.focus(), 60);
}

function mostrarAppPrincipal(sessao = {}) {
  fecharPopoverTema();
  const gate = document.getElementById("auth-gate");
  const shell = document.getElementById("app-shell");
  const btnLogout = document.getElementById("btn-logout");
  if (gate) gate.classList.add("hidden");
  if (shell) shell.classList.remove("hidden");
  if (btnLogout) {
    const exibirSair = Boolean(sessao.autenticado && sessao.usuario);
    btnLogout.classList.toggle("hidden", !exibirSair);
    if (exibirSair) {
      btnLogout.title = `Sair (${sessao.usuario})`;
    }
  }
}

async function verificarSessaoEIniciar() {
  try {
    const sessao = await chamarAPI("/api/sessao");
    if (sessao.login_obrigatorio && !sessao.autenticado) {
      mostrarTelaLogin("");
      return;
    }
    mostrarAppPrincipal(sessao);
    await carregarEstado();
  } catch (e) {
    mostrarToast(e.message);
  }
}

function escaparHTML(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/**
 * Remove prefixos burocráticos ou emojis redundantes do texto bruto
 * para apresentar a mediação cognitiva de forma natural e humana.
 */
function limparMicrocopy(texto) {
  return String(texto || "")
    .replace(/^Dica Mediadora\s*(\([^)]*\))?\s*:\s*/i, "")
    .replace(/^Trava Pré-Cálculo\s*:\s*/i, "")
    .replace(/^[\u{1F4F8}\u{1F4C4}\u{270D}\u{FE0F}\u{1F4D0}\u{1F9ED}\u{1F4AD}]+\s*/u, "")
    .trim();
}

function limparFocoQuestao(foco) {
  return String(foco || "Compreensão")
    .replace(/^\d+\.\s*/, "")
    .trim();
}

// ============================================================================
// SISTEMA MULTI-TEMA DE ALTO CONTRASTE (3 ESCUROS + 3 CLAROS, PERSISTIDO EM LOCALSTORAGE)
// ============================================================================

const CATALOGO_TEMAS = {
  "dark-ag": { rotulo: "Midnight", esquema: "dark", metaColor: "#03031d" },
  "dark-graphite": { rotulo: "Graphite", esquema: "dark", metaColor: "#121316" },
  "dark-oled": { rotulo: "OLED", esquema: "dark", metaColor: "#000000" },
  "light-blueprint": { rotulo: "Blueprint", esquema: "light", metaColor: "#e2e7ee" },
  "light-cupertino": { rotulo: "Claro Clássico", esquema: "light", metaColor: "#f5f5f7" },
  "light-ivory": { rotulo: "Papel", esquema: "light", metaColor: "#ede8df" },
};

let _gatilhoPopoverTemaAtivo = null;

function normalizarTemaSalvo(salvo) {
  if (salvo === "dark") return "dark-ag";
  if (salvo === "light") return "light-blueprint";
  if (salvo && Object.prototype.hasOwnProperty.call(CATALOGO_TEMAS, salvo)) {
    return salvo;
  }
  const prefereEscuro =
    typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;
  return prefereEscuro ? "dark-ag" : "light-blueprint";
}

function inicializarTema() {
  let salvo = null;
  try {
    salvo = localStorage.getItem("prancheta_tema");
  } catch (_) {
    salvo = null;
  }
  aplicarTema(normalizarTemaSalvo(salvo));
}

function aplicarTema(temaBruto) {
  const tema = Object.prototype.hasOwnProperty.call(CATALOGO_TEMAS, temaBruto)
    ? temaBruto
    : normalizarTemaSalvo(temaBruto);
  const meta = CATALOGO_TEMAS[tema];

  document.documentElement.setAttribute("data-theme", tema);
  document.documentElement.setAttribute("data-color-scheme", meta.esquema);
  try {
    localStorage.setItem("prancheta_tema", tema);
  } catch (_) {
    // continua funcionando em modo privado sem storage
  }

  const metaThemeEl = document.getElementById("meta-theme-color");
  if (metaThemeEl) {
    metaThemeEl.setAttribute("content", meta.metaColor);
  }

  const ehEscuro = meta.esquema === "dark";
  const iconeLua = document.getElementById("icon-theme-moon");
  const iconeSol = document.getElementById("icon-theme-sun");
  const rotulo = document.getElementById("theme-btn-label");

  if (iconeLua && iconeSol) {
    iconeLua.classList.toggle("hidden", !ehEscuro);
    iconeSol.classList.toggle("hidden", ehEscuro);
  }
  if (rotulo) {
    rotulo.textContent = meta.rotulo;
  }

  const btnLoginTheme = document.getElementById("btn-login-theme");
  if (btnLoginTheme) {
    btnLoginTheme.textContent = `Aparência: ${meta.rotulo}`;
  }

  document.querySelectorAll(".theme-swatch-btn[data-set-theme]").forEach((btn) => {
    const ativo = btn.getAttribute("data-set-theme") === tema;
    btn.classList.toggle("active", ativo);
    btn.setAttribute("aria-pressed", ativo ? "true" : "false");
  });
}

function fecharPopoverTema() {
  const pop = document.getElementById("theme-popover");
  if (!pop || pop.classList.contains("hidden")) return;
  pop.classList.add("hidden");
  pop.style.top = "";
  pop.style.left = "";
  const btnTop = document.getElementById("btn-toggle-theme");
  const btnLogin = document.getElementById("btn-login-theme");
  if (btnTop) btnTop.setAttribute("aria-expanded", "false");
  if (btnLogin) btnLogin.setAttribute("aria-expanded", "false");
  _gatilhoPopoverTemaAtivo = null;
}

function posicionarPopoverTema(anchorEl) {
  const pop = document.getElementById("theme-popover");
  if (!pop || !anchorEl) return;
  if (window.innerWidth <= 560) {
    pop.style.top = "";
    pop.style.left = "";
    return;
  }
  const rect = anchorEl.getBoundingClientRect();
  const popW = pop.offsetWidth || 312;
  const popH = pop.offsetHeight || 226;
  const margem = 12;

  let left = rect.right - popW;
  if (anchorEl.id === "btn-login-theme") {
    left = rect.left + rect.width / 2 - popW / 2;
  }
  left = Math.max(margem, Math.min(left, window.innerWidth - popW - margem));

  let top = rect.bottom + 8;
  if (top + popH > window.innerHeight - margem) {
    top = Math.max(margem, rect.top - popH - 8);
  }
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}

function alternarPopoverTema(anchorEl) {
  const pop = document.getElementById("theme-popover");
  if (!pop || !anchorEl) return;
  const jaAbertoMesmoGatilho =
    !pop.classList.contains("hidden") && _gatilhoPopoverTemaAtivo === anchorEl;
  if (jaAbertoMesmoGatilho) {
    fecharPopoverTema();
    return;
  }
  pop.classList.remove("hidden");
  _gatilhoPopoverTemaAtivo = anchorEl;
  const btnTop = document.getElementById("btn-toggle-theme");
  const btnLogin = document.getElementById("btn-login-theme");
  if (btnTop) btnTop.setAttribute("aria-expanded", anchorEl === btnTop ? "true" : "false");
  if (btnLogin) btnLogin.setAttribute("aria-expanded", anchorEl === btnLogin ? "true" : "false");
  posicionarPopoverTema(anchorEl);
}

inicializarTema();

// ============================================================================
// TIMER DE FOCO NO TOPO (TEORIA <-> CÁLCULO)
// ============================================================================

function atualizarVisorTimer() {
  const min = Math.floor(estado.timer.segundosRestantes / 60);
  const seg = estado.timer.segundosRestantes % 60;
  const relogioEl = document.getElementById("timer-relogio");
  if (relogioEl) {
    relogioEl.textContent = `${String(min).padStart(2, "0")}:${String(seg).padStart(2, "0")}`;
  }

  const ehCalc = estado.timer.fase === "calculo";
  const faseEl = document.getElementById("timer-fase-nome");
  if (faseEl) {
    faseEl.textContent = ehCalc ? "Cálculo" : "Teoria";
  }

  const widget = document.getElementById("timer-widget");
  if (widget) {
    widget.classList.toggle("calculo", ehCalc);
    widget.classList.toggle("running", estado.timer.rodando);
  }

  const iconPlay = document.getElementById("icon-timer-play");
  const iconPause = document.getElementById("icon-timer-pause");
  if (iconPlay && iconPause) {
    iconPlay.classList.toggle("hidden", estado.timer.rodando);
    iconPause.classList.toggle("hidden", !estado.timer.rodando);
  }
}

function alternarPlayTimer() {
  estado.timer.rodando = !estado.timer.rodando;
  if (estado.timer.rodando) {
    estado.timer.intervaloId = setInterval(() => {
      if (estado.timer.segundosRestantes > 0) {
        estado.timer.segundosRestantes--;
        atualizarVisorTimer();
      } else {
        const faseConcluida = estado.timer.fase;
        clearInterval(estado.timer.intervaloId);
        estado.timer.rodando = false;
        atualizarVisorTimer();
        abrirModalTransicaoTimer(faseConcluida);
      }
    }, 1000);
  } else {
    clearInterval(estado.timer.intervaloId);
  }
  atualizarVisorTimer();
}

function abrirModalTransicaoTimer(faseConcluida) {
  const modal = document.getElementById("modal-timer-transicao");
  const titulo = document.getElementById("timer-transicao-title");
  const desc = document.getElementById("timer-transicao-desc");
  const inp = document.getElementById("timer-transicao-input");
  const btnConf = document.getElementById("btn-timer-trans-confirmar");
  const mins = faseConcluida === "teoria" ? estado.timer.minTeoriaPlan : estado.timer.minCalculoPlan;
  if (titulo) titulo.textContent = `Bloco de ${faseConcluida === "teoria" ? "Teoria" : "Cálculo"} (${mins} min) concluído!`;
  if (desc) {
    desc.textContent =
      faseConcluida === "teoria"
        ? "Antes de iniciar o Cálculo: em 1 frase, qual princípio físico central você vai aplicar sem olhar o gabarito?"
        : "Bloco de Cálculo finalizado! Em 1 frase, qual erro ou armadilha de unidade você evitou nesta sessão?";
  }
  if (inp) inp.value = "";
  if (btnConf) {
    btnConf.dataset.faseConcluida = faseConcluida;
    btnConf.textContent = `Registrar ${mins} min & Iniciar ${faseConcluida === "teoria" ? "Cálculo" : "Teoria"}`;
  }
  if (modal) modal.classList.remove("hidden");
}

function alternarFaseTimer() {
  estado.timer.fase = estado.timer.fase === "teoria" ? "calculo" : "teoria";
  const mins =
    estado.timer.fase === "teoria" ? estado.timer.minTeoriaPlan : estado.timer.minCalculoPlan;
  estado.timer.segundosRestantes = Math.max(1, mins) * 60;
  atualizarVisorTimer();
}

// ============================================================================
// ESTADO GLOBAL & SINCRONIZAÇÃO DE RESUMOS COMPACTOS
// ============================================================================

const PERIODOS_CODIGOS_ORDEM = ["P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10"];

const BLOCOS_JORNADA_UI = [
  { id: "ingresso", titulo: "Ingresso P0", codigos: ["P0"] },
  { id: "basico", titulo: "Ciclo Básico P1–P4", codigos: ["P1", "P2", "P3", "P4"] },
  { id: "profissionalizante", titulo: "Profissionalizante P5–P7", codigos: ["P5", "P6", "P7"] },
  { id: "avancado", titulo: "Avançado & Obra P8–P10", codigos: ["P8", "P9", "P10"] },
];

const MAPA_ROTULOS_PERIODOS = {
  P0: { curto: "Vestibular (P0)", medio: "Vestibular (P0)", semestre: "Vestibular (P0)", chip: "Vestibular · P0" },
  P1: { curto: "1º Sem (P1)", medio: "1º Semestre (P1)", semestre: "1º Semestre", chip: "1º Sem · P1" },
  P2: { curto: "2º Sem (P2)", medio: "2º Semestre (P2)", semestre: "2º Semestre", chip: "2º Sem · P2" },
  P3: { curto: "3º Sem (P3)", medio: "3º Semestre (P3)", semestre: "3º Semestre", chip: "3º Sem · P3" },
  P4: { curto: "4º Sem (P4)", medio: "4º Semestre (P4)", semestre: "4º Semestre", chip: "4º Sem · P4" },
  P5: { curto: "5º Sem (P5)", medio: "5º Semestre (P5)", semestre: "5º Semestre", chip: "5º Sem · P5" },
  P6: { curto: "6º Sem (P6)", medio: "6º Semestre (P6)", semestre: "6º Semestre", chip: "6º Sem · P6" },
  P7: { curto: "7º Sem (P7)", medio: "7º Semestre (P7)", semestre: "7º Semestre", chip: "7º Sem · P7" },
  P8: { curto: "8º Sem (P8)", medio: "8º Semestre (P8)", semestre: "8º Semestre", chip: "8º Sem · P8" },
  P9: { curto: "9º Sem (P9)", medio: "9º Semestre (P9)", semestre: "9º Semestre", chip: "9º Sem · P9" },
  P10: { curto: "10º Sem (P10)", medio: "10º Semestre (P10)", semestre: "10º Semestre", chip: "10º Sem · P10" },
  ELETIVA: { curto: "Eletivas", medio: "Eletivas", semestre: "Optativa / Eletiva", chip: "Eletivas" },
  TODOS: { curto: "Todas as Etapas", medio: "Todas as Etapas", semestre: "Todas as Etapas", chip: "Todas" },
};

function obterMetaRotuloPeriodo(cod) {
  const chave = String(cod || "P5").trim().toUpperCase();
  return MAPA_ROTULOS_PERIODOS[chave] || MAPA_ROTULOS_PERIODOS.P5;
}

const MAPA_ROTULOS_CICLOS_UI = {
  todos: { rotulo: "Todos os Ciclos", curto: "P0–P10" },
  semana: { rotulo: "Curadoria da Semana", curto: "Semana Ativa" },
  ingresso: { rotulo: "Ingresso · P0", curto: "P0" },
  basico: { rotulo: "Ciclo Básico · P1–P4", curto: "P1–P4" },
  profissionalizante: { rotulo: "Profissionalizante · P5–P7", curto: "P5–P7" },
  avancado: { rotulo: "Avançado & Obra · P8–P10", curto: "P8–P10" },
};

function obterRotuloEtapaAtivaUI() {
  const meta = obterMetaRotuloPeriodo(estado.periodoAtivo);
  return (meta && meta.medio) || "Jornada P0–P10";
}

function mapearPeriodoParaCicloUI(cod) {
  const c = String(cod || estado.periodoAtivo || "P5").trim().toUpperCase();
  if (c === "P0") return "ingresso";
  if (c === "P1" || c === "P2" || c === "P3" || c === "P4") return "basico";
  if (c === "P5" || c === "P6" || c === "P7") return "profissionalizante";
  if (c === "P8" || c === "P9" || c === "P10") return "avancado";
  return "profissionalizante";
}

function atualizarRotulosDinamicosJornadaUI() {
  const rotuloMedio = obterRotuloEtapaAtivaUI();
  document.title = `Prancheta Civil — ${rotuloMedio}`;
  const badgeGuia = document.getElementById("guia-etapa-badge");
  if (badgeGuia) {
    badgeGuia.textContent = `Roteiro de Estudo Ativo · ${rotuloMedio}`;
  }
  const btnYt = document.getElementById("btn-yt-conta");
  if (btnYt) {
    btnYt.setAttribute("title", `Abrir YouTube com trilha de ${rotuloMedio}`);
  }
  if (typeof atualizarDataCurtaSidebar === "function") {
    atualizarDataCurtaSidebar();
  }
}

function inferirCodigoPeriodoUI(semestreTexto) {
  const txt = String(semestreTexto || "").trim().toLowerCase();
  if (!txt) return "P5";
  if (txt.includes("vestibular") || txt.includes("p0")) return "P0";
  if (txt.includes("optativa") || txt.includes("eletiva") || txt.includes("dp")) return "ELETIVA";
  const m = txt.match(/\b(10|[1-9])\s*(?:º|o|°)?\s*sem/i);
  if (m) return `P${m[1]}`;
  return "P5";
}

function formatarStatusGradeUI(st) {
  const val = String(st || "cursando").trim().toLowerCase();
  if (val === "concluida") return "Concluída";
  if (val === "planejada") return "Planejada";
  return "Cursando";
}

function registrarTextoOriginalCacheUI(resumo) {
  if (!resumo || resumo.id == null) return resumo;
  const chave = String(resumo.id);
  if (!resumo.texto_original_omitido && typeof resumo.texto_original_trecho === "string") {
    estado._cacheTextoOriginal[chave] = resumo.texto_original_trecho;
    estado._cacheEstudosDetalhe[chave] = {
      texto_original_trecho: resumo.texto_original_trecho,
      trilha_prisma: resumo.trilha_prisma,
      perguntas_fixacao: resumo.perguntas_fixacao,
      formulas_obra: resumo.formulas_obra,
      orientacao_prisma: resumo.orientacao_prisma,
      mapa_mental: resumo.mapa_mental,
      ocr_meta: resumo.ocr_meta,
    };
  } else {
    if (Object.prototype.hasOwnProperty.call(estado._cacheTextoOriginal, chave)) {
      resumo.texto_original_trecho = estado._cacheTextoOriginal[chave];
      resumo.texto_original_omitido = false;
    }
    const det = estado._cacheEstudosDetalhe[chave];
    if (det) {
      if (resumo.trilha_prisma === undefined) resumo.trilha_prisma = det.trilha_prisma;
      if (resumo.perguntas_fixacao === undefined) resumo.perguntas_fixacao = det.perguntas_fixacao;
      if (resumo.formulas_obra === undefined) resumo.formulas_obra = det.formulas_obra;
      if (resumo.orientacao_prisma === undefined) resumo.orientacao_prisma = det.orientacao_prisma;
      if (resumo.mapa_mental === undefined) resumo.mapa_mental = det.mapa_mental;
      if (resumo.ocr_meta === undefined) resumo.ocr_meta = det.ocr_meta;
    }
  }
  return resumo;
}

function sincronizarItemFeriasCacheUI(itemAtualizado) {
  if (!itemAtualizado || itemAtualizado.id == null || !Array.isArray(estado.feriasTodosCiclos)) {
    return;
  }
  const idAlvo = Number(itemAtualizado.id);
  const idx = estado.feriasTodosCiclos.findIndex((f) => Number(f.id) === idAlvo);
  if (idx >= 0) {
    estado.feriasTodosCiclos[idx] = Object.assign({}, estado.feriasTodosCiclos[idx], itemAtualizado);
  }
}

const ABAS_CANONICAS_UI = [
  "tab-antipdf",
  "tab-cronograma",
  "tab-disciplinas",
  "tab-ferias",
  "tab-guia",
];

function renderizarConteudoAbaUI(tabId) {
  if (tabId === "tab-cronograma") {
    renderizarCalculadoraSessao();
    renderizarCalendario();
    renderizarTarefas();
  } else if (tabId === "tab-disciplinas") {
    renderizarPainelJornadaPeriodos();
    renderizarCalibradorSisu();
    renderizarDisciplinas();
  } else if (tabId === "tab-ferias") {
    renderizarFerias();
  } else if (tabId === "tab-guia") {
    renderizarGuiaEGlossario();
  } else {
    renderizarPainelAtoMental();
    renderizarHistoricoResumos();
  }
}

function renderizarAbaAtivaOuMarcarSujasUI(forcarTodas = false) {
  const topbarPct = document.getElementById("topbar-prisma-pct");
  if (topbarPct && estado.perfilPrisma) {
    const matGeral = Number(estado.perfilPrisma.maturidade_geral_pct) || 0;
    topbarPct.textContent = `PRISMA ${matGeral}%`;
  }
  if (forcarTodas) {
    ABAS_CANONICAS_UI.forEach((aba) => renderizarConteudoAbaUI(aba));
    estado._abasSujas = {};
    return;
  }
  const painelAtivo = document.querySelector(".tab-panel.active");
  const abaAtiva =
    painelAtivo && ABAS_CANONICAS_UI.includes(painelAtivo.id) ? painelAtivo.id : "tab-antipdf";
  renderizarConteudoAbaUI(abaAtiva);
  ABAS_CANONICAS_UI.forEach((aba) => {
    estado._abasSujas[aba] = aba !== abaAtiva;
  });
}

async function carregarEstado(opcoes = {}) {
  const forcarCompleto = Boolean(opcoes && opcoes.forcarCompleto);
  const usarModoLeve = Boolean(estado._cargaInicialConcluida && !forcarCompleto);
  const dados = await chamarAPI(usarModoLeve ? "/api/estado?leve=1" : "/api/estado");
  const periodoAnterior = estado.periodoAtivo;
  estado.disciplinas = dados.disciplinas || [];
  estado.tarefas = dados.tarefas || [];
  estado.resumos = (dados.resumos || []).map((r) => registrarTextoOriginalCacheUI(r));
  if (estado.resumoAtivo && estado.resumoAtivo.id != null) {
    const resumoAtualizado = estado.resumos.find((r) => r.id === estado.resumoAtivo.id);
    if (resumoAtualizado) {
      estado.resumoAtivo = resumoAtualizado;
    }
  }
  estado.ferias = dados.ferias || [];
  if (Array.isArray(dados.ferias_todos_ciclos)) {
    estado.feriasTodosCiclos = dados.ferias_todos_ciclos;
  } else if (Array.isArray(estado.feriasTodosCiclos) && estado.feriasTodosCiclos.length > 0) {
    estado.ferias.forEach((itemSem) => sincronizarItemFeriasCacheUI(itemSem));
  } else {
    estado.feriasTodosCiclos = estado.ferias;
  }
  estado.feriasMeta = dados.ferias_meta || null;
  estado.bufferFotos = dados.buffer_fotos || null;
  estado.perfilEtapas = dados.perfil_etapas || null;
  estado.perfilPrisma = dados.perfil_prisma || null;
  if (dados.guia_glossario) {
    estado.guiaGlossario = dados.guia_glossario;
  }
  if (Array.isArray(dados.exemplos)) {
    estado.exemplos = dados.exemplos;
  }
  estado.emailAluno = String(dados.email_aluno || "").trim();
  estado.emailSuporte = String(dados.email_suporte || "").trim();
  estado.notificacaoCoordAtiva = Boolean(dados.notificacao_coord_ativa);
  estado.sistemaBuild = dados.sistema_build || estado.sistemaBuild || null;
  estado.portalPublicoUrl = String(dados.portal_publico_url || "").trim();
  sincronizarBadgeVersaoBuildUI();
  dispararCheckSemanalOptInSeDevido();
  if (Array.isArray(dados.catalogo_ies)) {
    estado.catalogoIes = dados.catalogo_ies;
  }
  estado.periodoAtivo = String(dados.periodo_ativo || "P5").trim().toUpperCase();
  if (dados.perfil_aluno && typeof dados.perfil_aluno === "object") {
    estado.perfilAluno = Object.assign(
      {
        nome_aluno: "",
        email_aluno: estado.emailAluno,
        instituicao_aluno: "",
        unidade_aluno: "",
        ra_turma_aluno: "",
        objetivo_aluno: "",
        periodo_ativo: estado.periodoAtivo,
        aceite_lgpd_perfil: "0",
      },
      dados.perfil_aluno
    );
  }
  if (Array.isArray(dados.periodos_jornada) && dados.periodos_jornada.length > 0) {
    estado.periodosJornada = dados.periodos_jornada;
  }
  if (
    PERIODOS_CODIGOS_ORDEM.includes(estado.periodoAtivo) &&
    (!estado._jornadaInicializada || estado.periodoInspecionado === periodoAnterior)
  ) {
    estado.periodoInspecionado = estado.periodoAtivo;
  } else if (!PERIODOS_CODIGOS_ORDEM.includes(estado.periodoInspecionado)) {
    estado.periodoInspecionado = "P5";
  }
  estado._jornadaInicializada = true;
  const primeiraCarga = !estado._cargaInicialConcluida || forcarCompleto;
  estado._cargaInicialConcluida = true;
  atualizarRotulosDinamicosJornadaUI();

  atualizarAvisoBufferFotos();
  atualizarLinhasDeResumo();
  popularSelectsDisciplinas();
  renderizarAbaAtivaOuMarcarSujasUI(primeiraCarga);
  if (typeof atualizarShellV3Dados === "function") {
    atualizarShellV3Dados();
  }
}

function alternarSubtabGuia(qual) {
  const ehGloss = qual === "glossario";
  const pMan = document.getElementById("guia-painel-manual");
  const pGlo = document.getElementById("guia-painel-glossario");
  if (pMan) pMan.classList.toggle("hidden", ehGloss);
  if (pGlo) pGlo.classList.toggle("hidden", !ehGloss);
  document.querySelectorAll("[data-guia-subtab]").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-guia-subtab") === qual);
  });
}

function renderizarGuiaEGlossario() {
  const dados = estado.guiaGlossario;
  if (!dados) return;

  // 1. Renderiza o Manual de Uso (6 capítulos)
  const gridManual = document.getElementById("grid-manual-uso");
  if (gridManual && Array.isArray(dados.manual_uso)) {
    gridManual.innerHTML = dados.manual_uso
      .map(
        (cap) => `
          <article class="manual-step-card">
            <div class="manual-step-head">
              <span class="manual-step-num">Passo ${escaparHTML(cap.numero)}</span>
              <span class="micro-tag">${escaparHTML(cap.fase)}</span>
            </div>
            <h3>${escaparHTML(cap.titulo)}</h3>
            <p class="manual-step-resumo">${escaparHTML(cap.resumo)}</p>
            <ul class="manual-step-list">
              ${(cap.passos || []).map((p) => `<li>${escaparHTML(p)}</li>`).join("")}
            </ul>
            ${cap.dica ? `<div class="manual-step-tip"><strong>Dica:</strong> ${escaparHTML(cap.dica)}</div>` : ""}
          </article>
        `
      )
      .join("");
  }

  // 2. Renderiza chips de ciclo e de categoria do Glossário
  const barCiclos = document.getElementById("glossario-ciclos-bar");
  const cicloDoAluno = mapearPeriodoParaCicloUI(estado.periodoAtivo);
  const listaCiclos =
    Array.isArray(dados.ciclos_glossario) && dados.ciclos_glossario.length
      ? dados.ciclos_glossario
      : [
          { id: "todos", rotulo: "Todos os Ciclos" },
          { id: "ingresso", rotulo: "Ingresso · P0" },
          { id: "basico", rotulo: "Ciclo Básico · P1–P4" },
          { id: "profissionalizante", rotulo: "Profissionalizante · P5–P7" },
          { id: "avancado", rotulo: "Avançado & Obra · P8–P10" },
        ];
  if (barCiclos) {
    barCiclos.innerHTML = listaCiclos
      .map((c) => {
        const ehAtivo = (estado.glossarioCicloAtivo || "todos") === c.id;
        const ehEtapaAluno = c.id === cicloDoAluno;
        const tagEtapa = ehEtapaAluno
          ? `<span class="glossario-chip-etapa-tag">Sua etapa</span>`
          : "";
        return `
          <button
            type="button"
            class="glossario-chip ciclo-filter-chip ${ehAtivo ? "active" : ""} ${ehEtapaAluno ? "ciclo-recomendado" : ""}"
            data-gloss-ciclo="${escaparHTML(c.id)}"
            aria-pressed="${ehAtivo ? "true" : "false"}"
          ><span>${escaparHTML(c.rotulo)}</span>${tagEtapa}</button>
        `;
      })
      .join("");
  }

  const barCat = document.getElementById("glossario-categorias-bar");
  const cats = ["Todas", ...(dados.categorias_glossario || [])];
  if (barCat) {
    barCat.innerHTML = cats
      .map(
        (c) => `
          <button
            type="button"
            class="glossario-chip ${estado.glossarioCategoriaAtiva === c ? "active" : ""}"
            data-gloss-cat="${escaparHTML(c)}"
          >${escaparHTML(c)}</button>
        `
      )
      .join("");
  }

  renderizarCardsGlossario();
}

function renderizarCardsGlossario() {
  const dados = estado.guiaGlossario;
  const grid = document.getElementById("grid-glossario");
  const countEl = document.getElementById("glossario-count");
  if (!dados || !grid) return;

  const busca = String((document.getElementById("input-busca-glossario") || {}).value || "")
    .trim()
    .toLowerCase();
  const catAtiva = estado.glossarioCategoriaAtiva || "Todas";
  const cicloAtivo = estado.glossarioCicloAtivo || "todos";
  const cicloDoAluno = mapearPeriodoParaCicloUI(estado.periodoAtivo);

  const filtrados = (dados.glossario || []).filter((item) => {
    const ciclosItem = Array.isArray(item.ciclos) ? item.ciclos : [];
    if (cicloAtivo !== "todos" && !ciclosItem.includes(cicloAtivo)) return false;
    if (catAtiva !== "Todas" && item.categoria !== catAtiva) return false;
    if (!busca) return true;
    const rotulosCiclos = ciclosItem
      .map((cid) => (MAPA_ROTULOS_CICLOS_UI[cid] || {}).rotulo || cid)
      .join(" ");
    const alvo = `${item.termo} ${item.categoria} ${item.resumo_curto} ${item.formula_ou_sinal} ${item.na_pratica} ${rotulosCiclos}`.toLowerCase();
    return alvo.includes(busca);
  });

  if (countEl) {
    countEl.textContent = `${filtrados.length} de ${(dados.glossario || []).length} verbetes`;
  }

  if (!filtrados.length) {
    grid.innerHTML = `<div class="surface-card"><p class="pane-meta">Nenhum termo encontrado para os filtros selecionados.</p></div>`;
    return;
  }

  grid.innerHTML = filtrados
    .map((item) => {
      const ciclosItem = Array.isArray(item.ciclos) ? item.ciclos : [];
      const tagsCicloHtml = ciclosItem
        .map((cid) => {
          const metaC = MAPA_ROTULOS_CICLOS_UI[cid] || { curto: cid };
          const destaque = cid === cicloDoAluno ? "micro-tag-accent" : "";
          return `<span class="micro-tag ${destaque}">${escaparHTML(metaC.curto)}</span>`;
        })
        .join("");
      return `
        <article class="glossario-card">
          <div class="glossario-card-head">
            <span class="glossario-card-cat">${escaparHTML(item.categoria)}</span>
            <div class="glossario-card-ciclos">${tagsCicloHtml}</div>
          </div>
          <h3 class="glossario-card-term">${escaparHTML(item.termo)}</h3>
          <p class="glossario-card-def">${escaparHTML(item.resumo_curto)}</p>
          ${item.formula_ou_sinal ? `<div class="glossario-card-formula">${escaparHTML(item.formula_ou_sinal)}</div>` : ""}
          <p class="glossario-card-obra"><strong>Na prática:</strong> ${escaparHTML(item.na_pratica)}</p>
        </article>
      `;
    })
    .join("");
}

function mostrarSinaisProgresso(sinais) {
  if (!Array.isArray(sinais) || sinais.length === 0) return;
  const principal = sinais[sinais.length - 1];
  const banner = document.getElementById("prisma-signal-banner");
  const titleEl = document.getElementById("prisma-signal-title");
  const detailEl = document.getElementById("prisma-signal-detail");
  const pill = document.getElementById("btn-prisma-pill");

  if (banner && titleEl && detailEl) {
    banner.classList.remove("hidden", "fase-input", "fase-elaboracao", "fase-saida", "fase-transferencia", "fase-agencia");
    const faseCls = `fase-${principal.fase || "input"}`;
    banner.classList.add(faseCls);
    titleEl.textContent = principal.titulo_sinal || "Progressão Cognitiva PRISMA";
    const extras = sinais.length > 1 ? ` (+${sinais.length - 1} marco(s) nesta ação)` : "";
    detailEl.textContent = `${principal.detalhe_evidencia || ""}${extras}`;
    clearTimeout(window._prismaBannerTimer);
    window._prismaBannerTimer = setTimeout(() => banner.classList.add("hidden"), 9000);
  }
  if (pill) {
    pill.classList.add("pulse");
    setTimeout(() => pill.classList.remove("pulse"), 2400);
  }
}

function renderizarPainelAtoMental() {
  const prisma = estado.perfilPrisma;
  const totalEl = document.getElementById("prisma-etapas-total");
  const recEl = document.getElementById("prisma-etapas-recomendacao");
  const topbarPct = document.getElementById("topbar-prisma-pct");
  if (!prisma || !totalEl) return;

  const matGeral = Number(prisma.maturidade_geral_pct) || 0;
  const totalMarcos = Number(prisma.total_marcos) || 0;
  totalEl.textContent = `Maturidade global ${matGeral}% · ${totalMarcos} ${totalMarcos === 1 ? "marco" : "marcos"}`;
  if (topbarPct) topbarPct.textContent = `PRISMA ${matGeral}%`;

  const fases = prisma.fases || {};
  const setFase = (chave, idPct, idBar) => {
    const pct = Number((fases[chave] || {}).maturidade_pct) || 0;
    const pEl = document.getElementById(idPct);
    const bEl = document.getElementById(idBar);
    if (pEl) pEl.textContent = `${pct}%`;
    if (bEl) bEl.style.width = `${pct}%`;
  };
  setFase("input", "ato-pct-entrada", "ato-bar-entrada");
  setFase("elaboracao", "ato-pct-elaboracao", "ato-bar-elaboracao");
  setFase("saida", "ato-pct-saida", "ato-bar-saida");
  setFase("agencia", "ato-pct-agencia", "ato-bar-agencia");

  const radar = prisma.radar_fet || {};
  const chipF = document.getElementById("fet-chip-f");
  const chipE = document.getElementById("fet-chip-e");
  const chipT = document.getElementById("fet-chip-t");
  if (chipF) chipF.textContent = `Foco & Objetivo: ${radar.foco_pct || 0}%`;
  if (chipE) chipE.textContent = `Engajamento: ${radar.engajamento_pct || 0}%`;
  if (chipT) chipT.textContent = `Transferência: ${radar.transferencia_pct || 0}%`;

  if (recEl) recEl.textContent = prisma.recomendacao || "";

  const revBaseBox = document.getElementById("prisma-revisao-base-box");
  if (revBaseBox) {
    const listaSugBase = Array.isArray(prisma.sugestoes_revisao_base)
      ? prisma.sugestoes_revisao_base.filter((s) => s && s.tem_sugestao)
      : [];
    if (listaSugBase.length > 0) {
      revBaseBox.innerHTML = listaSugBase.map((s) => montarCardSugestaoRevisaoBaseHTML(s)).join("");
      revBaseBox.classList.remove("hidden");
    } else {
      revBaseBox.innerHTML = "";
      revBaseBox.classList.add("hidden");
    }
  }

  const gridF = document.getElementById("prisma-funcoes-grid");
  if (gridF && Array.isArray(prisma.funcoes)) {
    gridF.innerHTML = prisma.funcoes
      .map(
        (f) => `
          <div class="prisma-func-card">
            <div class="prisma-func-head">
              <span>${escaparHTML(f.codigo)}</span>
              <span>${f.maturidade_pct}%</span>
            </div>
            <div class="prisma-func-name">${escaparHTML(f.nome)}</div>
            <div class="prisma-func-level">Nível ${f.nivel_atual} · ${escaparHTML(f.nivel_nome)}</div>
          </div>
        `
      )
      .join("");
  }

  const listaM = document.getElementById("prisma-marcos-lista");
  if (listaM) {
    const marcos = prisma.marcos_recentes || [];
    listaM.innerHTML = marcos.length
      ? marcos
          .slice(0, 8)
          .map(
            (m) => `
              <li class="prisma-marco-item">
                <strong>${escaparHTML(m.titulo_sinal)}</strong>
                <span>${escaparHTML(m.detalhe_evidencia)} · ${escaparHTML(m.criado_em)}</span>
              </li>
            `
          )
          .join("")
      : `<li class="prisma-marco-item"><span>Nenhum marco registrado ainda. Valide seu primeiro Input para inaugurar a trilha!</span></li>`;
  }
}

function agendarAutoSavePrisma(campo, valor, extra = {}) {
  if (!estado.resumoAtivo) return;
  const rid = estado.resumoAtivo.id;
  const chave = `${rid}:${campo}:${extra.estacao_idx ?? ""}`;
  estado.pendingSaves[chave] = { resumo_id: rid, campo, valor, ...extra };
  clearTimeout(estado.autoSaveTimers[chave]);
  estado.autoSaveTimers[chave] = setTimeout(() => executarAutoSaveChave(chave), 800);
}

async function executarAutoSaveChave(chave) {
  const payload = estado.pendingSaves[chave];
  if (!payload) return;
  delete estado.pendingSaves[chave];
  clearTimeout(estado.autoSaveTimers[chave]);
  try {
    await chamarAPI("/api/prisma/salvar-rascunho", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const pill = document.getElementById("autosave-status");
    if (pill) {
      pill.textContent = "Salvo localmente ✓";
      pill.classList.remove("hidden");
      clearTimeout(window._autosaveHideTimer);
      window._autosaveHideTimer = setTimeout(() => pill.classList.add("hidden"), 2500);
    }
  } catch (_) {
    // falha silenciosa no auto-save não interrompe o raciocínio do aluno
  }
}

async function garantirSalvamentoPendente() {
  const chaves = Object.keys(estado.pendingSaves);
  for (const ch of chaves) {
    await executarAutoSaveChave(ch);
  }
}

function atualizarAvisoBufferFotos() {
  const el = document.getElementById("buffer-fotos-aviso");
  if (!el) return;
  const bf = estado.bufferFotos;
  if (!bf || !bf.ativo) {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  el.classList.remove("hidden");
  el.innerHTML = `
    <details class="buffer-notice-compact">
      <summary>
        <span>Buffer VM: ${Number(bf.usadas || 0)}/${Number(bf.limite || 25)} fotos (${Number(bf.espaco_mb || 0)} MB)</span>
        <span class="section-meta">Detalhes</span>
      </summary>
      <p>
        Ao ultrapassar ${Number(bf.limite || 25)} fotos, apenas o arquivo de imagem mais antigo rotaciona automaticamente —
        resumos, fórmulas, anotações e texto OCR permanecem salvos no SQLite.
      </p>
    </details>
  `;
}

function atualizarLinhasDeResumo() {
  const totalTarefas = estado.tarefas.length;
  const concluidas = estado.tarefas.filter((t) => t.concluida === 1).length;
  const pendentes = totalTarefas - concluidas;
  const horasTotal = estado.disciplinas.reduce(
    (acc, d) => acc + (Number(d.horas_estudadas) || 0),
    0
  );

  const linhaCronograma = document.getElementById("cronograma-summary-line");
  if (linhaCronograma) {
    const txtPend = `${pendentes} ${pendentes === 1 ? "pendente" : "pendentes"}`;
    const txtConc = `${concluidas} ${concluidas === 1 ? "concluída" : "concluídas"}`;
    linhaCronograma.textContent = `${txtPend} · ${txtConc} · ${horasTotal.toFixed(1)}h estudadas`;
  }

  const linhaMaterias = document.getElementById("materias-summary-line");
  if (linhaMaterias) {
    const n = estado.disciplinas.length;
    const rotAtivo = obterMetaRotuloPeriodo(estado.periodoAtivo).medio;
    linhaMaterias.textContent = `Etapa Atual: ${rotAtivo} · ${n} ${n === 1 ? "disciplina" : "disciplinas"} na grade · ${horasTotal.toFixed(1)}h acumuladas`;
  }

  const contadorBib = document.getElementById("library-count");
  if (contadorBib) {
    const totalRes = estado.resumos.length;
    contadorBib.textContent = `${totalRes} ${totalRes === 1 ? "estudo" : "estudos"}`;
  }
}

function popularSelectsDisciplinas() {
  const pAtivo = String(estado.periodoAtivo || "P5").trim().toUpperCase();
  const ehPrioritaria = (d) => {
    const pCod = String(d.periodo_codigo || "").trim().toUpperCase();
    const st = String(d.status_grade || "cursando").trim().toLowerCase();
    if (pAtivo !== "TODOS" && pCod === pAtivo && st !== "concluida") return true;
    return st === "cursando";
  };

  const prioritarias = estado.disciplinas
    .filter((d) => ehPrioritaria(d))
    .slice()
    .sort((a, b) => {
      const aMatch = String(a.periodo_codigo || "").toUpperCase() === pAtivo ? 0 : 1;
      const bMatch = String(b.periodo_codigo || "").toUpperCase() === pAtivo ? 0 : 1;
      if (aMatch !== bMatch) return aMatch - bMatch;
      return (Number(a.id) || 0) - (Number(b.id) || 0);
    });
  const idsPrio = new Set(prioritarias.map((d) => String(d.id)));
  const outras = estado.disciplinas.filter((d) => !idsPrio.has(String(d.id)));

  const rotGrupoPrio =
    pAtivo && pAtivo !== "TODOS"
      ? `Semestre Atual · ${pAtivo} (Cursando)`
      : "Matérias em Curso (Cursando)";
  const rotGrupoOutras = "Outras Etapas (Concluídas / Planejadas)";

  const renderOpcaoDisc = (d) => {
    const pCod = String(d.periodo_codigo || "").trim().toUpperCase();
    const sufixo = pCod ? ` (${pCod})` : "";
    return `<option value="${d.id}">${escaparHTML(d.nome + sufixo)}</option>`;
  };

  let htmlGrupos = "";
  if (prioritarias.length > 0) {
    htmlGrupos += `<optgroup label="${escaparHTML(rotGrupoPrio)}">${prioritarias.map(renderOpcaoDisc).join("")}</optgroup>`;
  }
  if (outras.length > 0) {
    htmlGrupos += `<optgroup label="${escaparHTML(rotGrupoOutras)}">${outras.map(renderOpcaoDisc).join("")}</optgroup>`;
  }

  const primeiraSugerida = prioritarias[0] || outras[0] || null;
  const idsSelect = ["tarefa-disciplina", "calc-disciplina", "antipdf-disciplina"];
  idsSelect.forEach((id) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const valorAtual = sel.value;
    sel.innerHTML = htmlGrupos;
    if (valorAtual && estado.disciplinas.some((d) => String(d.id) === String(valorAtual))) {
      sel.value = valorAtual;
    } else if (primeiraSugerida) {
      sel.value = String(primeiraSugerida.id);
    }
  });

  const filtro = document.getElementById("filtro-disciplina-tarefas");
  if (filtro) {
    const filtroAtual = filtro.value || "todas";
    filtro.innerHTML = `<option value="todas">Todas as matérias</option>` + htmlGrupos;
    if (
      filtroAtual === "todas" ||
      estado.disciplinas.some((d) => String(d.id) === String(filtroAtual))
    ) {
      filtro.value = filtroAtual;
    } else {
      filtro.value = "todas";
    }
  }
}

// ============================================================================
// VISÃO 1: ESTUDAR (CAPTURA UNIFICADA, BIBLIOTECA & LEITURA/PRÁTICA)
// ============================================================================

function ativarAbaPrincipal(tabId, subview) {
  document.querySelectorAll(".topbar .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === tabId);
  });

  const tabAntipdf = document.getElementById("tab-antipdf");
  let subAtiva = subview;
  if (tabId === "tab-antipdf" && tabAntipdf) {
    if (!subAtiva) {
      subAtiva = tabAntipdf.getAttribute("data-subview") || "hoje";
    }
    tabAntipdf.setAttribute("data-subview", subAtiva);
  }

  document.querySelectorAll(".sidebar-item[data-tab]").forEach((btn) => {
    const btnTab = btn.getAttribute("data-tab");
    const btnSub = btn.getAttribute("data-nav-view");
    const ativo =
      tabId === "tab-antipdf"
        ? btnTab === "tab-antipdf" && btnSub === subAtiva
        : btnTab === tabId;
    btn.classList.toggle("active", ativo);
  });

  document.querySelectorAll(".mobile-tab-btn[data-mobile-nav]").forEach((btn) => {
    const m = btn.getAttribute("data-mobile-nav");
    const resCont = document.getElementById("antipdf-resultado-container");
    const estHome = document.getElementById("estudar-home");
    const resultadoAberto = Boolean(resCont && !resCont.classList.contains("hidden"));
    const capturaAberta = Boolean(
      tabId === "tab-antipdf" &&
        subAtiva === "estudio" &&
        !resultadoAberto &&
        (!estHome || !estHome.classList.contains("hidden"))
    );
    const ativo =
      (tabId === "tab-antipdf" && subAtiva === "hoje" && m === "hoje") ||
      (tabId === "tab-antipdf" && (subAtiva === "biblioteca" || (subAtiva === "estudio" && resultadoAberto)) && m === "biblioteca") ||
      (capturaAberta && m === "captura");
    btn.classList.toggle("active", ativo);
  });

  if (estado._abasSujas && estado._abasSujas[tabId]) {
    estado._abasSujas[tabId] = false;
    renderizarConteudoAbaUI(tabId);
  }

  if (typeof atualizarContextoMediador === "function") {
    atualizarContextoMediador();
  }
}

function irParaEtapaEstudio(num) {
  const resumo = estado.resumoAtivo;
  if (resumo && num > 1) {
    const faseLiberada = Number(resumo.fase_prisma_atual) || 1;
    const consultaRapida = Boolean(resumo.consulta_rapida_usada);
    if (!consultaRapida && num === 2 && faseLiberada < 2) {
      mostrarToast("Complete a sondagem de Leitura & Dados (ou ative Consulta Rápida) para destravar a Etapa 2.");
      return;
    }
    if (!consultaRapida && num === 3 && faseLiberada < 3) {
      mostrarToast("Valide sua Transferência de Invariantes na Etapa 2 (ou ative Consulta Rápida) para destravar a Etapa 3.");
      return;
    }
  }
  [1, 2, 3].forEach((i) => {
    const view = document.getElementById(`estudio-step-${i}`);
    if (view) view.classList.toggle("hidden", i !== num);
  });
  document.querySelectorAll(".step-btn").forEach((btn) => {
    const stepN = Number(btn.dataset.step);
    btn.classList.toggle("active", stepN === num);
  });
  estado.inicioReflexaoTs = Date.now();
}

function atualizarEstadoBotoesFase() {
  const resumo = estado.resumoAtivo;
  if (!resumo) return;
  const faseLib = Number(resumo.fase_prisma_atual) || 1;
  const consulta = Boolean(resumo.consulta_rapida_usada);
  const sinteseVisivel = faseLib >= 2 || consulta;

  const veu = document.getElementById("veu-socratico-box");
  const blocoSint = document.getElementById("bloco-sintese-revelada");
  if (veu) veu.classList.toggle("hidden", sinteseVisivel);
  if (blocoSint) blocoSint.classList.toggle("hidden", !sinteseVisivel);

  const statusInp = document.getElementById("prisma-input-status");
  if (statusInp) {
    statusInp.textContent =
      faseLib >= 2
        ? "Leitura validada ✓ · Síntese desvelada"
        : consulta
          ? "Modo Consulta Rápida (sem crédito cognitivo)"
          : "Aguardando objetivo de estudo e Leitura";
  }

  document.querySelectorAll(".step-btn").forEach((btn) => {
    const s = Number(btn.dataset.step);
    const bloqueado = !consulta && ((s === 2 && faseLib < 2) || (s === 3 && faseLib < 3));
    btn.classList.toggle("step-locked", bloqueado);
  });
}

function atualizarBotaoSplitOriginal() {
  const btn = document.getElementById("btn-toggle-fonte-split");
  const btnMob = document.getElementById("btn-mobile-toggle-fonte");
  const lblMob = document.getElementById("mobile-fonte-toggle-label");
  const metaMob = document.getElementById("mobile-fonte-toggle-meta");
  const painel = document.getElementById("painel-fonte-ancorada");
  const grid = document.getElementById("studio-split-grid");
  if (!btn || !painel || !grid) return;

  painel.classList.toggle("hidden", !estado.fonteSplitVisivel);
  painel.classList.toggle("mobile-collapsed", !estado.fonteMobileExpandida);
  grid.classList.toggle("full-width", !estado.fonteSplitVisivel);
  btn.textContent = estado.fonteSplitVisivel ? "Ocultar Original" : "Mostrar Original";
  if (btnMob) {
    const ehLousa = Boolean(estado.resumoAtivo && estado.resumoAtivo.tipo_fonte === "lousa");
    btnMob.setAttribute("aria-expanded", estado.fonteMobileExpandida ? "true" : "false");
    if (lblMob) {
      lblMob.textContent = estado.fonteMobileExpandida
        ? (ehLousa ? "Recolher Lousa / Texto OCR" : "Recolher Texto Original")
        : (ehLousa ? "Ver Lousa / Texto OCR" : "Ver Texto Original (§)");
    }
    if (metaMob) {
      metaMob.textContent = estado.fonteMobileExpandida ? "Recolher" : "Toque para abrir";
    }
  }
}

function aplicarRotulosContextuaisEstudio(ehRedacaoEnem) {
  const s1 = document.getElementById("step-tab-btn-1");
  const s2 = document.getElementById("step-tab-btn-2");
  const s3 = document.getElementById("step-tab-btn-3");
  const b1 = document.getElementById("badge-etapa-1-label");
  const b2 = document.getElementById("badge-etapa-2-label");
  const b3 = document.getElementById("badge-etapa-3-label");
  const ta1 = document.getElementById("res-hipotese-input");
  const ta2 = document.getElementById("res-elaboracao-input");
  const ta3 = document.getElementById("quiz-rascunho-input");

  if (ehRedacaoEnem) {
    if (s1) s1.textContent = "1. Tese & Repertório";
    if (s2) s2.textContent = "2. Causalidade D1/D2";
    if (s3) s3.textContent = "3. Competência V (5 Elem.)";
    if (b1) b1.textContent = "PRISMA · Etapa 1 · Tese & Repertório (Redação ENEM)";
    if (b2) b2.textContent = "PRISMA · Etapa 2 · Argumentação Causal (D1 & D2)";
    if (b3) b3.textContent = "PRISMA · Etapa 3 · Proposta de Intervenção (Competência V)";
    if (ta1) ta1.placeholder = "Formule sua tese central sobre o recorte temático e cite o repertório sociocultural ou técnico que pretende articular...";
    if (ta2) ta2.placeholder = "Explique as causas estruturais (D1 e D2) e suas consequências sociais/urbanas usando conectores causais ('porque', 'visto que')...";
    if (ta3) ta3.placeholder = "Articule sua proposta com os 5 elementos da Competência V: Agente, Ação, Meio/Modo, Efeito e Detalhamento...";
  } else {
    if (s1) s1.textContent = "1. Leitura & Dados";
    if (s2) s2.textContent = "2. Modelagem Física";
    if (s3) s3.textContent = "3. Verificação & Decisão";
    if (b1) b1.textContent = "PRISMA · Etapa 1 · Leitura & Dados (I1–I3)";
    if (b2) b2.textContent = "PRISMA · Etapa 2 · Modelagem Física (E1–E3)";
    if (b3) b3.textContent = "PRISMA · Etapa 3 · Verificação & Decisão (O1–O4)";
    if (ta1) ta1.placeholder = "Cite as grandezas principais, unidades no SI (ex.: kN, m, kPa, MPa) e condições de contorno que você enxerga antes de abrir a síntese...";
    if (ta2) ta2.placeholder = "Explique a relação de causa e efeito (ex.: 'aumenta porque...', 'no denominador cai quando...')...";
    if (ta3) ta3.placeholder = "Escreva seu raciocínio técnico com grandezas, unidades e justificativa antes de comparar...";
  }
}

function renderizarAvisosHitlEstudio(resumo) {
  const box = document.getElementById("estudio-avisos-hitl-box");
  if (!box) return;
  const trilha = (resumo && resumo.trilha_prisma) || {};
  const avisos = Array.isArray(trilha.avisos_detectados) ? trilha.avisos_detectados : [];
  const rid = resumo ? resumo.id : 0;
  const pendentes = avisos
    .map((av, idx) => ({ av, idx, chave: `${rid}:${idx}` }))
    .filter((item) => !estado.avisosHitlDescartados[item.chave]);

  if (!pendentes.length) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }

  box.classList.remove("hidden");
  box.innerHTML =
    `<span class="note-eyebrow">Avisos acadêmicos detectados na fonte · Agendamento 100% HITL (nada é criado sem sua confirmação)</span>` +
    pendentes
      .map(
        ({ av, idx }) => `
          <div class="aviso-hitl-row">
            <div class="aviso-hitl-copy">
              <strong>${escaparHTML(av.tipo || "Aviso")}: ${escaparHTML(av.titulo_sugerido || av.texto_original || "")}</strong>
              <span class="section-meta">${av.prazo_sugerido ? `Prazo sugerido: ${escaparHTML(av.prazo_sugerido)}` : "Defina ou ajuste a data no Cronograma"}${av.horario_detectado ? ` · Horário/referência: ${escaparHTML(av.horario_detectado)}` : ""}</span>
            </div>
            <div class="aviso-hitl-actions">
              <button type="button" class="btn-primary btn-sm" data-hitl-aviso-confirm="${idx}">Confirmar</button>
              <button type="button" class="btn-ghost-sm" data-hitl-aviso-cancel="${idx}">Cancelar</button>
            </div>
          </div>
        `
      )
      .join("");
}

async function abrirFormularioNovaIngestao(subDestino = "estudio") {
  await garantirSalvamentoPendente();
  const destino = typeof subDestino === "string" && (subDestino === "hoje" || subDestino === "biblioteca" || subDestino === "estudio")
    ? subDestino
    : "estudio";
  document.getElementById("estudar-home").classList.remove("hidden");
  document.getElementById("antipdf-resultado-container").classList.add("hidden");
  ativarAbaPrincipal("tab-antipdf", destino);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function exibirEstudioMediado(resumo, opcoes = {}) {
  registrarTextoOriginalCacheUI(resumo);
  const preservarEtapa = Boolean(opcoes.preservarEtapa);
  const mesmoResumo = estado.resumoAtivo && estado.resumoAtivo.id === resumo.id;

  if (
    (resumo.texto_original_omitido ||
      typeof resumo.texto_original_trecho !== "string" ||
      !resumo.trilha_prisma) &&
    resumo.id != null &&
    !opcoes._hidratadoRemoto
  ) {
    chamarAPI(`/api/antipdf/resumo/${resumo.id}`)
      .then((resp) => {
        if (!resp || !resp.resumo) return;
        registrarTextoOriginalCacheUI(resp.resumo);
        const idxLista = estado.resumos.findIndex((item) => item.id === resp.resumo.id);
        if (idxLista >= 0) {
          estado.resumos[idxLista] = resp.resumo;
        }
        if (estado.resumoAtivo && estado.resumoAtivo.id === resp.resumo.id) {
          exibirEstudioMediado(resp.resumo, {
            ...opcoes,
            preservarEtapa: true,
            _hidratadoRemoto: true,
          });
        }
      })
      .catch(() => {});
  }

  estado.resumoAtivo = resumo;
  if (!mesmoResumo || !preservarEtapa) {
    estado.quizIndice = 0;
    estado.quizPistaNivel = 0;
    estado.pistaInputNivel = 0;
    estado.pistaElabNivel = 0;
    estado.alternativaEscolhidaQuiz = "";
    estado.fonteMobileExpandida = false;
    estado.inicioReflexaoTs = Date.now();
  }

  document.getElementById("estudar-home").classList.add("hidden");
  document.getElementById("antipdf-resultado-container").classList.remove("hidden");
  const menuSec = document.getElementById("reader-acoes-secundarias");
  if (menuSec) menuSec.open = false;
  ativarAbaPrincipal("tab-antipdf", "estudio");
  atualizarBotaoSplitOriginal();
  renderizarAvisosHitlEstudio(resumo);

  // Metadados sutis do topo
  document.getElementById("res-badge-disciplina").textContent =
    resumo.disciplina_nome || "Engenharia Civil";

  const ehLousa = resumo.tipo_fonte === "lousa" && Boolean(resumo.url_imagem);
  const ehLousaDescartada = resumo.tipo_fonte === "lousa" && !resumo.url_imagem;
  document.getElementById("res-meta-origem").textContent = ehLousa
    ? "Lousa"
    : ehLousaDescartada
      ? "Lousa (texto OCR)"
      : "Documento";

  const ocrWrap = document.getElementById("res-badge-ocr-wrap");
  const ocrBadge = document.getElementById("res-badge-ocr");
  ocrWrap.classList.toggle("hidden", !ehLousa);
  if (ehLousa && resumo.ocr_meta) {
    ocrBadge.textContent = `OCR ${resumo.ocr_meta.confianca_media || 100}%`;
  }

  document.getElementById("res-badge-prova-wrap").classList.toggle("hidden", !resumo.flag_prova);
  document.getElementById("res-titulo").textContent = resumo.titulo;

  const domPct = Number(resumo.dominio_pct) || 0;
  document.getElementById("res-dominio-valor").textContent = `${domPct}%`;

  const btnRevisado = document.getElementById("btn-marcar-revisado");
  if (btnRevisado) {
    btnRevisado.textContent = resumo.revisado ? "Revisado ✓" : "Marcar como revisado";
  }

  // Trilha Socrática PRISMA
  const trilha = resumo.trilha_prisma || {};
  const dInput = trilha.desafio_input || {};
  const dElab = trilha.desafio_elaboracao || {};
  const dTransf = trilha.desafio_transferencia || {};
  const orient = resumo.orientacao_prisma || {};

  const selProp = document.getElementById("prisma-intencao-proposito");
  const selMeta = document.getElementById("prisma-intencao-meta");
  const ehRedacaoAuto = Boolean(
    trilha.modo_redacao_enem ||
      String(resumo.intencao_proposito || "") === "redacao_enem" ||
      /reda[çc][ãa]o/i.test(String(resumo.disciplina_nome || ""))
  );
  const propInicial =
    resumo.intencao_proposito ||
    (ehRedacaoAuto
      ? "redacao_enem"
      : trilha.modo_vestibular_alternativas
        ? "simulado_vestibular"
        : "");
  if (selProp) selProp.value = propInicial;
  if (selMeta) selMeta.value = resumo.intencao_meta || "";
  aplicarRotulosContextuaisEstudio(ehRedacaoAuto);

  document.getElementById("res-ativacao-previa").textContent =
    dInput.pergunta ||
    limparMicrocopy(orient.pergunta_ativacao_previa) ||
    "Antes de abrir a síntese: quais grandezas e unidades SI governam este material?";
  document.getElementById("res-foco-objetivo").textContent = dInput.funcao
    ? `Habilidade em treino: ${dInput.funcao} · ${dInput.funcao_nome || ""}`
    : limparMicrocopy(orient.foco_objetivo || "");

  const elabPerg = document.getElementById("prisma-elab-pergunta");
  if (elabPerg) {
    elabPerg.textContent =
      dElab.pergunta ||
      "Qual fenômeno físico governa este tema e o que muda se a variável crítica variar pela metade?";
  }
  const inpElab = document.getElementById("res-elaboracao-input");
  if (inpElab) inpElab.value = resumo.resposta_elaboracao_aluno || "";

  document.getElementById("res-transferencia").textContent =
    dTransf.pergunta ||
    limparMicrocopy(orient.conexao_interdisciplinar) ||
    "Qual princípio físico invariante deste estudo reaparece em outra disciplina ou obra real?";

  // Estação Agêntica (Operação 13 · A1 — Orquestração Socrática Agêntica)
  const dAg = trilha.desafio_agentico || {};
  const agTit = document.getElementById("agentica-titulo");
  const agSaida = document.getElementById("agentica-saida-ia");
  const agPerg = document.getElementById("agentica-pergunta");
  const agInp = document.getElementById("agentica-comando-input");
  const agFb = document.getElementById("agentica-feedback");
  const agGab = document.getElementById("agentica-gabarito-box");
  if (agTit) agTit.textContent = dAg.titulo_cenario || "Auditoria Socrática de IA (Operação 13 · A1)";
  if (agSaida) agSaida.textContent = dAg.saida_simulada_ia || "";
  if (agPerg) agPerg.textContent = dAg.pergunta_comando || "Qual falha física ou normativa a IA cometeu e qual comando corretivo você dá?";
  if (agInp) agInp.value = "";
  if (agFb) {
    agFb.textContent = "";
    agFb.classList.add("hidden");
  }
  if (agGab) {
    agGab.textContent = "";
    agGab.classList.add("hidden");
  }

  const inpHip = document.getElementById("res-hipotese-input");
  const fbP1 = document.getElementById("res-retorno-mediador-p1");
  if (inpHip) inpHip.value = resumo.resposta_input_aluno || resumo.hipotese_inicial || "";
  if (fbP1) {
    fbP1.textContent = "";
    fbP1.classList.add("hidden");
  }
  const inpPonte = document.getElementById("res-ponte-input");
  if (inpPonte) inpPonte.value = resumo.ponte_aluno || "";
  const fbElab = document.getElementById("res-retorno-elaboracao");
  if (fbElab) fbElab.classList.add("hidden");
  const fbPonte = document.getElementById("res-retorno-ponte");
  if (fbPonte) fbPonte.classList.add("hidden");

  const btnPistaIn = document.getElementById("btn-pista-input");
  if (btnPistaIn) btnPistaIn.textContent = `Pergunta-pista (${estado.pistaInputNivel}/3)`;
  const boxPistaIn = document.getElementById("prisma-pista-input-box");
  if (boxPistaIn) boxPistaIn.classList.add("hidden");
  const btnPistaEl = document.getElementById("btn-pista-elab");
  if (btnPistaEl) btnPistaEl.textContent = `Pergunta-pista (${estado.pistaElabNivel}/3)`;
  const boxPistaEl = document.getElementById("prisma-pista-elab-box");
  if (boxPistaEl) boxPistaEl.classList.add("hidden");

  // Coluna Esquerda: Original (Foto da Lousa com Pins Socráticos OU Parágrafos §1..§N sem corte em 14)
  document.getElementById("fonte-modo-lousa").classList.toggle("hidden", !ehLousa);
  document.getElementById("fonte-modo-texto").classList.toggle("hidden", ehLousa);
  document.getElementById("hint-click-resumo").classList.toggle("hidden", ehLousa);
  const ocrEditorBox = document.getElementById("ocr-editor-box");
  if (ocrEditorBox) ocrEditorBox.classList.add("hidden");

  if (ehLousa) {
    document.getElementById("res-imagem-lousa").src = resumo.url_imagem;
    const meta = resumo.ocr_meta || {};
    document.getElementById("lousa-info-motor").textContent =
      `${meta.total_linhas || 0} linhas · ${meta.confianca_media || 100}% precisão`;
    document.getElementById("res-ocr-transcricao").textContent =
      resumo.texto_original_trecho || "";
    const inpOcr = document.getElementById("input-ocr-corrigido");
    if (inpOcr) inpOcr.value = resumo.texto_original_trecho || "";

    const pins = (trilha.pins_socraticos && trilha.pins_socraticos.length ? trilha.pins_socraticos : meta.pins) || [];
    const overlay = document.getElementById("lousa-pins-overlay");
    overlay.innerHTML = pins
      .map(
        (p, idx) => `
          <button
            type="button"
            class="ocr-pin-btn ${idx === 0 ? "active" : ""}"
            style="left: ${Math.min(92, Math.max(8, p.x))}%; top: ${Math.min(92, Math.max(8, p.y))}%;"
            data-pin-idx="${idx}"
            aria-label="Ponto ${p.numero}: ${escaparHTML(p.titulo_socratico || p.rotulo)}"
          >${p.numero}</button>
        `
      )
      .join("");

    if (pins.length > 0) {
      selecionarPinLousa(0);
    } else {
      document.getElementById("lousa-pin-legenda").textContent =
        "Imagem processada. Use 'Corrigir Texto OCR (Treino I2)' caso queira refinar algum símbolo.";
    }
  } else {
    renderizarBlocosFonteTexto(resumo, ehLousaDescartada, "");
    const inpBuscaFonte = document.getElementById("input-busca-fonte");
    if (inpBuscaFonte) inpBuscaFonte.value = "";
  }

  // Passo 1: Pontos principais + Mapa estrutural (protegidos pelo Véu Socrático até validar Input)
  document.getElementById("res-lista-resumo").innerHTML = (resumo.resumo_direto || [])
    .map(
      (item, i) => `<li data-resumo-idx="${i}">${escaparHTML(item)}</li>`
    )
    .join("");

  document.getElementById("res-mapa-mental").textContent = limparMicrocopy(
    resumo.mapa_mental || ""
  );

  // Passo 2: Fórmulas & Obra
  document.getElementById("res-formulas-grid").innerHTML = (resumo.formulas_obra || [])
    .map(
      (f) => `
        <div class="formula-card">
          <div class="formula-concept">${escaparHTML(f.conceito)}</div>
          <div class="formula-equation">${escaparHTML(f.formula)}</div>
          <div class="formula-site-box">
            <span class="formula-site-label">Na prática de obra</span>
            <p class="formula-site-text">${escaparHTML(f.pratica_obra)}</p>
          </div>
          ${
            f.onde_vira_obra
              ? `
                <div class="formula-site-box formula-onde-vira-obra">
                  <span class="formula-site-label">Onde vira obra</span>
                  <p class="formula-site-text">${escaparHTML(f.onde_vira_obra)}</p>
                </div>
              `
              : ""
          }
          <div class="formula-si-note">
            Unidades SI: 1 MPa = 1.000 kPa = 1 N/mm² · γ_água ≈ 10 kN/m³
          </div>
        </div>
      `
    )
    .join("");

  // Passo 3: Estações Socráticas de Output persistidas
  renderizarQuestaoAtualQuiz();

  // Anotações pessoais salvas no estudo
  const campoNotas = document.getElementById("res-anotacoes-input");
  if (campoNotas) {
    campoNotas.value = resumo.anotacoes_aluno || "";
  }

  atualizarEstadoBotoesFase();
  if (!preservarEtapa) {
    irParaEtapaEstudio(1);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function renderizarBlocosFonteTexto(resumo, ehLousaDescartada, filtro = "") {
  const textoFonte = resumo.texto_original_trecho || "";
  const todosBlocos = textoFonte
    .split(/\n+/)
    .map((b) => b.trim())
    .filter((b) => b.length >= 15);
  const fNorm = String(filtro || "").trim().toLowerCase();
  const filtrados = todosBlocos
    .map((b, i) => ({ b, num: i + 1 }))
    .filter((item) => !fNorm || item.b.toLowerCase().includes(fNorm));

  const metaEl = document.getElementById("fonte-total-paragrafos");
  if (metaEl) {
    metaEl.textContent = `${filtrados.length} de ${todosBlocos.length} parágrafos (§)`;
  }

  const avisoDescarte = ehLousaDescartada
    ? `<div class="buffer-discarded-note">Foto original descartada automaticamente do buffer da VM para economizar espaço — o texto extraído pelo OCR e todo o resumo continuam preservados.</div>`
    : "";
  document.getElementById("res-chunks-fonte").innerHTML =
    avisoDescarte +
    (filtrados.length
      ? filtrados
          .map(
            (item, idx) => `
              <div id="src-chunk-${item.num - 1}" class="source-chunk-item ${idx === 0 ? "active" : ""}">
                <span class="chunk-num">§${item.num}</span>${escaparHTML(item.b)}
              </div>
            `
          )
          .join("")
      : `<p class="pane-meta">Nenhum parágrafo encontrado para este filtro.</p>`);
}

function selecionarPinLousa(idx) {
  if (!estado.resumoAtivo) return;
  const trilha = estado.resumoAtivo.trilha_prisma || {};
  const pins =
    (trilha.pins_socraticos && trilha.pins_socraticos.length
      ? trilha.pins_socraticos
      : (estado.resumoAtivo.ocr_meta || {}).pins) || [];
  const pin = pins[idx];
  if (!pin) return;

  document.querySelectorAll(".ocr-pin-btn").forEach((b, i) => {
    b.classList.toggle("active", i === idx);
  });

  const titSoc = pin.titulo_socratico || `Ponto ${pin.numero} · ${pin.rotulo}`;
  const pergPin = pin.pergunta_pin
    ? `<div class="pin-socratic-prompt">Pergunta Socrática (${escaparHTML(pin.funcao_cognitiva || "I1")}): ${escaparHTML(pin.pergunta_pin)}</div>`
    : "";
  document.getElementById("lousa-pin-legenda").innerHTML = `
    <strong>${escaparHTML(titSoc)}</strong><br/>
    “${escaparHTML(pin.texto)}”
    ${pergPin}
  `;
}

function destacarFontePorIndice(idx) {
  if (!estado.resumoAtivo) return;
  const textoBullet = (estado.resumoAtivo.resumo_direto || [])[idx] || "";
  const palavrasBullet = new Set(
    textoBullet
      .toLowerCase()
      .split(/[^a-záéíóúâêôãõç0-9]+/i)
      .filter((p) => p.length >= 4)
  );

  const chunks = Array.from(document.querySelectorAll(".source-chunk-item"));
  if (!chunks.length) return;

  if (!estado.fonteSplitVisivel) {
    estado.fonteSplitVisivel = true;
    atualizarBotaoSplitOriginal();
  }

  let melhorEl = chunks[Math.min(idx, chunks.length - 1)];
  let maiorScore = -1;
  chunks.forEach((el) => {
    const palavrasChunk = el.textContent
      .toLowerCase()
      .split(/[^a-záéíóúâêôãõç0-9]+/i)
      .filter((p) => p.length >= 4);
    let intersecao = 0;
    palavrasChunk.forEach((p) => {
      if (palavrasBullet.has(p)) intersecao++;
    });
    if (intersecao > maiorScore) {
      maiorScore = intersecao;
      melhorEl = el;
    }
  });

  chunks.forEach((c) => c.classList.remove("active"));
  melhorEl.classList.add("active");
  melhorEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ============================================================================
// PASSO 3: PRÁTICA GUIADA (1 QUESTÃO POR VEZ + MÉDIA ARITMÉTICA EXATA)
// ============================================================================

function obterEstacaoAtualMeta() {
  if (!estado.resumoAtivo) return null;
  const trilha = estado.resumoAtivo.trilha_prisma || {};
  const ests = trilha.estacoes_output || [];
  if (ests[estado.quizIndice]) return ests[estado.quizIndice];
  const q = (estado.resumoAtivo.perguntas_fixacao || [])[estado.quizIndice];
  if (!q) return null;
  return {
    estacao_idx: estado.quizIndice,
    rotulo: limparFocoQuestao(q.foco),
    pergunta: q.pergunta,
    pistas_socraticas: [
      limparMicrocopy(q.dica_mediadora || "Releia a fonte e liste as grandezas e unidades no SI."),
      "Qual relação causal ou expoente governa essa situação física?",
      "Teste um caso extremo: o resultado faz sentido físico no canteiro?",
    ],
    gates_verificacao: [
      "Dados e condições de contorno conferidos",
      "Unidades homogêneas no SI",
      "Ordem de grandeza física verificada",
    ],
    referencia_comentada: q.gabarito || "",
    perguntas_remediacao: {
      input: "Qual dado ou unidade SI você ajustaria na entrada?",
      elaboracao: "Qual relação física ou fórmula precisa ficar mais clara?",
      saida: "Como reescreveria a conclusão final com grandeza e unidade?",
    },
  };
}

function obterEstacaoPersistida(idx) {
  const lista = (estado.resumoAtivo && estado.resumoAtivo.estacoes_prisma) || [];
  return lista.find((e) => Number(e.estacao_idx) === Number(idx)) || {
    estacao_idx: idx,
    rascunho_aluno: "",
    checks_pre_saida: [false, false, false],
    nivel_pista_usado: 0,
    avaliacao_aluno: 0,
    fase_gargalo: "",
    resposta_remediacao: "",
  };
}

function renderizarQuestaoAtualQuiz() {
  if (!estado.resumoAtivo) return;
  const meta = obterEstacaoAtualMeta();
  if (!meta) return;

  const persistida = obterEstacaoPersistida(estado.quizIndice);
  estado.quizPistaNivel = Number(persistida.nivel_pista_usado) || 0;
  estado.inicioReflexaoTs = Date.now();

  document.getElementById("quiz-progresso-label").textContent = `Estação ${estado.quizIndice + 1} de 3`;
  document.getElementById("quiz-foco-badge").textContent = meta.rotulo || `Estação ${estado.quizIndice + 1}`;
  document.getElementById("quiz-pergunta-texto").textContent = meta.pergunta || "";

  // Restaura rascunho persistido no SQLite (elimina amnésia do FURO-02!)
  document.getElementById("quiz-rascunho-input").value = persistida.rascunho_aluno || "";

  const gates = meta.gates_verificacao || [];
  const checksSalvos = Array.isArray(persistida.checks_pre_saida) ? persistida.checks_pre_saida : [false, false, false];
  document.querySelectorAll(".pre-check-box").forEach((c, i) => {
    c.checked = Boolean(checksSalvos[i]);
    const lbl = document.getElementById(`gate-label-${i}`);
    if (lbl && gates[i]) lbl.textContent = gates[i];
  });
  atualizarBarraAlternativasAntiChuteUI();

  const btnPista = document.getElementById("btn-pedir-pista");
  if (btnPista) btnPista.textContent = `Pedir Pergunta-Pista (${estado.quizPistaNivel}/3)`;

  const pistaBox = document.getElementById("quiz-pista-box");
  if (estado.quizPistaNivel > 0 && meta.pistas_socraticas) {
    const exibidas = meta.pistas_socraticas.slice(0, estado.quizPistaNivel);
    pistaBox.innerHTML =
      `<span class="note-eyebrow">Escada Maiêutica (${estado.quizPistaNivel}/3 — guia sem entregar resposta)</span>` +
      exibidas.map((p) => `<p style="margin:6px 0 0;">${escaparHTML(p)}</p>`).join("");
    pistaBox.classList.remove("hidden");
  } else {
    pistaBox.innerHTML = "";
    pistaBox.classList.add("hidden");
  }

  const fbFreio = document.getElementById("quiz-freio-feedback");
  if (fbFreio) {
    fbFreio.textContent = "";
    fbFreio.classList.add("hidden");
  }

  document.getElementById("quiz-gabarito-box").textContent = meta.referencia_comentada || "";
  const jaAvaliada = Number(persistida.avaliacao_aluno) > 0;
  document.getElementById("quiz-gabarito-wrap").classList.toggle("hidden", !jaAvaliada);

  const diagBox = document.getElementById("prisma-etapas-diag-box");
  const remWrap = document.getElementById("ato-remediacao-wrap");
  const diagFb = document.getElementById("ato-diag-feedback");
  const revPrereqBox = document.getElementById("box-revisao-base-prereq");
  const sugSalva =
    estado.ultimaSugestaoRevisaoBase &&
    estado.resumoAtivo &&
    estado.ultimaSugestaoRevisaoBase._resumo_id === estado.resumoAtivo.id
      ? estado.ultimaSugestaoRevisaoBase
      : null;
  if (sugSalva && sugSalva.tem_sugestao) {
    if (diagBox) diagBox.classList.remove("hidden");
    if (revPrereqBox) {
      revPrereqBox.innerHTML = montarCardSugestaoRevisaoBaseHTML(sugSalva);
      revPrereqBox.classList.remove("hidden");
    }
  } else {
    if (diagBox) diagBox.classList.add("hidden");
    if (revPrereqBox) {
      revPrereqBox.innerHTML = "";
      revPrereqBox.classList.add("hidden");
    }
  }
  if (remWrap) remWrap.classList.add("hidden");
  if (diagFb) {
    diagFb.textContent = "";
    diagFb.classList.add("hidden");
  }

  const compHip = document.getElementById("quiz-comparativo-hipotese");
  if (compHip) {
    const hip = (estado.resumoAtivo.resposta_input_aluno || estado.resumoAtivo.hipotese_inicial || "").trim();
    if (hip) {
      compHip.textContent = `Antes × Agora (Automediação): no Input você escreveu “${hip}”. Compare sua evolução com o referencial abaixo.`;
      compHip.classList.remove("hidden");
    } else {
      compHip.textContent = "";
      compHip.classList.add("hidden");
    }
  }

  const notaAnterior = Number(persistida.avaliacao_aluno) || 0;
  document.querySelectorAll(".eval-btn").forEach((btn) => {
    btn.classList.toggle("selected", Number(btn.dataset.score) === notaAnterior);
  });
}

function obterChecksPreSaidaUI() {
  return Array.from(document.querySelectorAll(".pre-check-box")).map((c) => Boolean(c.checked));
}

async function verificarFreioERevelarEstacao() {
  if (!estado.resumoAtivo) return;
  const texto = (document.getElementById("quiz-rascunho-input").value || "").trim();
  const checks = obterChecksPreSaidaUI();
  const tempoSeg = Math.max(1, (Date.now() - estado.inicioReflexaoTs) / 1000);
  const fbFreio = document.getElementById("quiz-freio-feedback");

  try {
    const resp = await chamarAPI("/api/prisma/interagir-fase", {
      method: "POST",
      body: JSON.stringify({
        resumo_id: estado.resumoAtivo.id,
        etapa: "output_estacao",
        estacao_idx: estado.quizIndice,
        texto_aluno: texto,
        checks_pre_saida: checks,
        nivel_pista_usado: estado.quizPistaNivel,
        tempo_reflexao_seg: tempoSeg,
      }),
    });

    if (!resp.aprovado_fet) {
      if (fbFreio) {
        fbFreio.textContent = `${resp.feedback_socratico} ${resp.contra_pergunta || ""}`.trim();
        fbFreio.classList.remove("hidden");
      }
      mostrarToast("Trava Pré-Cálculo PRISMA ativa: ajuste seu rascunho ou marque os 3 gates.");
      return;
    }

    if (fbFreio) {
      fbFreio.textContent = resp.feedback_socratico || "Trava Pré-Cálculo PRISMA validada!";
      fbFreio.classList.remove("hidden");
    }
    estado.resumoAtivo = resp.resumo;
    document.getElementById("quiz-gabarito-wrap").classList.remove("hidden");
  } catch (e) {
    mostrarToast(e.message);
  }
}

async function avaliarCompetenciaQuestao(notaQuestao) {
  if (!estado.resumoAtivo) return;
  const notaNum = Number(notaQuestao);
  estado.ultimaNotaDiag = notaNum;

  if (notaNum === 50) {
    // Abre remediação socrática e prévia de pré-requisitos antes de gravar o gargalo e avançar
    const diagBox = document.getElementById("prisma-etapas-diag-box");
    const revPrereqBox = document.getElementById("box-revisao-base-prereq");
    if (revPrereqBox && estado.resumoAtivo) {
      const previaSug = construirPreviaRevisaoBaseUI(estado.resumoAtivo, estado.ultimaFaseGargalo || "elaboracao");
      if (previaSug && previaSug.tem_sugestao) {
        revPrereqBox.innerHTML = montarCardSugestaoRevisaoBaseHTML(previaSug);
        revPrereqBox.classList.remove("hidden");
      } else {
        revPrereqBox.innerHTML = "";
        revPrereqBox.classList.add("hidden");
      }
    }
    if (diagBox) {
      diagBox.classList.remove("hidden");
      diagBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
      mostrarToast("Indique abaixo em qual etapa surgiu o gargalo para fazer o ajuste socrático.");
      return;
    }
  } else {
    estado.ultimaSugestaoRevisaoBase = null;
  }

  await submeterAvaliacaoEstacaoPrisma(notaNum, "", "");
}

async function submeterAvaliacaoEstacaoPrisma(notaNum, faseGargalo, respostaRemediacao) {
  if (!estado.resumoAtivo) return;
  const texto = (document.getElementById("quiz-rascunho-input").value || "").trim();
  const checks = obterChecksPreSaidaUI();
  const tempoSeg = Math.max(4, (Date.now() - estado.inicioReflexaoTs) / 1000);

  try {
    const resp = await chamarAPI("/api/prisma/interagir-fase", {
      method: "POST",
      body: JSON.stringify({
        resumo_id: estado.resumoAtivo.id,
        etapa: "output_estacao",
        estacao_idx: estado.quizIndice,
        texto_aluno: texto,
        checks_pre_saida: checks,
        nivel_pista_usado: estado.quizPistaNivel,
        avaliacao_aluno: notaNum,
        fase_gargalo: faseGargalo,
        resposta_remediacao: respostaRemediacao,
        tempo_reflexao_seg: tempoSeg,
      }),
    });
    if (!resp.aprovado_fet) {
      mostrarToast(resp.contra_pergunta || resp.feedback_socratico || "Complete o rascunho e os 3 gates.");
      return;
    }

    if (resp.sugestao_revisao_base && resp.sugestao_revisao_base.tem_sugestao) {
      estado.ultimaSugestaoRevisaoBase = {
        ...resp.sugestao_revisao_base,
        _resumo_id: resp.resumo.id,
      };
    } else if (notaNum !== 50) {
      estado.ultimaSugestaoRevisaoBase = null;
    }

    estado.resumoAtivo = resp.resumo;
    estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
    document.getElementById("res-dominio-valor").textContent = `${resp.resumo.dominio_pct}%`;
    renderizarPainelAtoMental();
    mostrarSinaisProgresso(resp.sinais_progresso || []);
    await carregarEstado();
    estado.resumoAtivo = estado.resumos.find((r) => r.id === resp.resumo.id) || resp.resumo;

    if (estado.quizIndice < 2) {
      estado.quizIndice++;
      renderizarQuestaoAtualQuiz();
      mostrarToast(`Estação registrada (Domínio ${resp.resumo.dominio_pct}%). Avançando para Estação ${estado.quizIndice + 1}.`);
    } else {
      renderizarQuestaoAtualQuiz();
      mostrarToast(`Estações concluídas! Domínio consolidado: ${resp.resumo.dominio_pct}%.`);
    }
  } catch (e) {
    mostrarToast(e.message);
  }
}

function registrarFaseAtoMentalUI(fase) {
  estado.ultimaFaseGargalo = fase === "entrada" ? "input" : fase;
  const meta = obterEstacaoAtualMeta();
  const pergs = (meta && meta.perguntas_remediacao) || {};
  const remWrap = document.getElementById("ato-remediacao-wrap");
  const remPerg = document.getElementById("ato-remediacao-pergunta");
  const remInp = document.getElementById("ato-remediacao-input");
  if (remPerg) {
    remPerg.textContent =
      pergs[estado.ultimaFaseGargalo] ||
      "Em 1 frase curta: o que você corrigiria na sua próxima tentativa nessa fase?";
  }
  if (remInp) remInp.value = "";
  if (remWrap) remWrap.classList.remove("hidden");
  const revPrereqBox = document.getElementById("box-revisao-base-prereq");
  if (revPrereqBox && estado.resumoAtivo) {
    const previaSug = construirPreviaRevisaoBaseUI(estado.resumoAtivo, estado.ultimaFaseGargalo);
    if (previaSug && previaSug.tem_sugestao) {
      revPrereqBox.innerHTML = montarCardSugestaoRevisaoBaseHTML(previaSug);
      revPrereqBox.classList.remove("hidden");
    }
  }
}

function normalizarNomeDisciplinaUI(nome) {
  return String(nome || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

function construirPreviaRevisaoBaseUI(resumoObj, faseGargalo) {
  if (!resumoObj) return null;
  const discId = Number(resumoObj.disciplina_id) || 0;
  const discCad = (estado.disciplinas || []).find(
    (d) => (discId && Number(d.id) === discId) || normalizarNomeDisciplinaUI(d.nome) === normalizarNomeDisciplinaUI(resumoObj.disciplina_nome)
  );
  let nomeOrig = discCad ? discCad.nome : String(resumoObj.disciplina_nome || "").trim();
  let periodoOrig = discCad ? String(discCad.periodo_codigo || "P5").toUpperCase() : "P5";
  const mapaPrereq = {};
  (estado.periodosJornada || []).forEach((p) => {
    (p.materias || []).forEach((m) => {
      const ch = normalizarNomeDisciplinaUI(m.nome);
      if (ch) mapaPrereq[ch] = { prereqs: Array.isArray(m.prerequisitos) ? m.prerequisitos : [], periodo: p.codigo };
      if (!discCad && ch === normalizarNomeDisciplinaUI(nomeOrig)) {
        periodoOrig = p.codigo;
      }
    });
  });
  (estado.disciplinas || []).forEach((d) => {
    const ch = normalizarNomeDisciplinaUI(d.nome);
    if (ch && Array.isArray(d.prerequisitos) && d.prerequisitos.length > 0) {
      mapaPrereq[ch] = { prereqs: d.prerequisitos, periodo: d.periodo_codigo || "P5" };
    }
  });

  const chRaiz = normalizarNomeDisciplinaUI(nomeOrig);
  const diretos = (discCad && Array.isArray(discCad.prerequisitos) && discCad.prerequisitos.length > 0)
    ? discCad.prerequisitos.slice()
    : ((mapaPrereq[chRaiz] && mapaPrereq[chRaiz].prereqs) || []).slice();
  if (!diretos.length) return { tem_sugestao: false };

  const vistos = new Set([chRaiz, ...diretos.map((x) => normalizarNomeDisciplinaUI(x))]);
  const indiretos = [];
  diretos.forEach((d1) => {
    const n2 = (mapaPrereq[normalizarNomeDisciplinaUI(d1)] || {}).prereqs || [];
    n2.forEach((d2) => {
      const ch2 = normalizarNomeDisciplinaUI(d2);
      if (ch2 && !vistos.has(ch2)) {
        vistos.add(ch2);
        indiretos.push(d2);
      }
    });
  });

  return {
    tem_sugestao: true,
    disciplina_origem: nomeOrig,
    periodo_origem: periodoOrig,
    fase_gargalo: faseGargalo || "elaboracao",
    prerequisitos_diretos: diretos,
    prerequisitos_indiretos: indiretos,
    fichas_base_recomendadas: [],
    mensagem_socratica: `Gargalo em ${nomeOrig} (${periodoOrig}): revise o pré-requisito estruturante ${diretos[0]} antes de avançar para consolidar a base física e matemática.`,
  };
}

function montarCardSugestaoRevisaoBaseHTML(sug) {
  if (!sug || !sug.tem_sugestao) return "";
  const diretos = Array.isArray(sug.prerequisitos_diretos) ? sug.prerequisitos_diretos : [];
  const indiretos = Array.isArray(sug.prerequisitos_indiretos) ? sug.prerequisitos_indiretos : [];
  const fichas = Array.isArray(sug.fichas_base_recomendadas) ? sug.fichas_base_recomendadas : [];
  const prereqAlvo = diretos[0] || indiretos[0] || "";

  const chipsDiretos = diretos
    .map((p) => `<span class="revisao-base-chip is-direto">${escaparHTML(p)}</span>`)
    .join("");
  const chipsIndiretos = indiretos
    .slice(0, 4)
    .map((p) => `<span class="revisao-base-chip">${escaparHTML(p)}</span>`)
    .join("");

  const fichasHtml = fichas.length
    ? `
      <div class="revisao-base-fichas">
        ${fichas
          .map(
            (fb) => `
              <div class="revisao-base-ficha-item">
                <span class="revisao-base-ficha-conceito">${escaparHTML(fb.conceito || "")}</span>
                <code class="revisao-base-ficha-formula">${escaparHTML(fb.formula || "")}</code>
                <span class="revisao-base-ficha-obra"><strong>Onde vira obra:</strong> ${escaparHTML(fb.onde_vira_obra || fb.pratica_obra || "")}</span>
              </div>
            `
          )
          .join("")}
      </div>
    `
    : "";

  return `
    <div class="revisao-base-card">
      <div class="revisao-base-head">
        <span class="prisma-badge badge-prisma-elab">Revisão de Base · Grafo de Pré-Requisitos</span>
        <span class="revisao-base-title">${escaparHTML(sug.disciplina_origem || "Matéria")}${sug.periodo_origem ? ` · ${escaparHTML(sug.periodo_origem)}` : ""}</span>
      </div>
      <p class="revisao-base-msg">${escaparHTML(sug.mensagem_socratica || "")}</p>
      ${
        chipsDiretos
          ? `<div class="revisao-base-chips-row"><span class="revisao-base-chip-label">Pré-requisitos diretos:</span>${chipsDiretos}</div>`
          : ""
      }
      ${
        chipsIndiretos
          ? `<div class="revisao-base-chips-row"><span class="revisao-base-chip-label">Base anterior (P0–P4):</span>${chipsIndiretos}</div>`
          : ""
      }
      ${fichasHtml}
      ${
        prereqAlvo
          ? `
            <div class="revisao-base-actions">
              <button type="button" class="btn-subtle btn-ir-prereq-materia" data-ir-prereq-materia="${escaparHTML(prereqAlvo)}">
                Ir para Matérias e destacar ${escaparHTML(prereqAlvo)}
              </button>
            </div>
          `
          : ""
      }
    </div>
  `;
}

function navegarEDestacarPrerequisitoUI(nomePrereq) {
  const alvoLimpo = String(nomePrereq || "").trim();
  if (!alvoLimpo) return;
  estado.prereqDestacadoNome = alvoLimpo;
  estado.filtroEscopoGrade = "todas";
  estado.filtroStatusGrade = "todos";
  const selEsc = document.getElementById("filtro-escopo-grade");
  const selSt = document.getElementById("filtro-status-grade");
  if (selEsc) selEsc.value = "todas";
  if (selSt) selSt.value = "todos";

  const alvoNorm = normalizarNomeDisciplinaUI(alvoLimpo);
  const existeCad = (estado.disciplinas || []).find(
    (d) => normalizarNomeDisciplinaUI(d.nome) === alvoNorm
  );
  if (!existeCad) {
    (estado.periodosJornada || []).forEach((p) => {
      if ((p.materias || []).some((m) => normalizarNomeDisciplinaUI(m.nome) === alvoNorm)) {
        estado.periodoInspecionado = p.codigo;
      }
    });
  }

  ativarAbaPrincipal("tab-disciplinas");
  renderizarDisciplinas();
  if (typeof renderizarPainelJornadaPeriodos === "function") {
    renderizarPainelJornadaPeriodos();
  }

  requestAnimationFrame(() => {
    const cardDestaque = document.querySelector(".subject-card.is-prereq-highlighted");
    if (cardDestaque) {
      cardDestaque.scrollIntoView({ behavior: "smooth", block: "center" });
      mostrarToast(`Pré-requisito destacado: ${alvoLimpo}`);
    } else {
      const painelJornada = document.getElementById("painel-jornada-periodos");
      if (painelJornada) painelJornada.scrollIntoView({ behavior: "smooth", block: "start" });
      mostrarToast(`Pré-requisito ${alvoLimpo} localizado na etapa ${estado.periodoInspecionado}: carregue o semestre se desejar adicioná-lo à grade.`);
    }
  });
}

// ============================================================================
// BIBLIOTECA DE ESTUDOS
// ============================================================================

function formatarDataCurta(criadoEm) {
  if (!criadoEm) return "";
  const dataParte = String(criadoEm).split(" ")[0];
  const partes = dataParte.split("-");
  if (partes.length === 3) {
    return `${partes[2]}/${partes[1]}`;
  }
  return criadoEm;
}

function navegarParaVisaoV3(destino) {
  const alvo = String(destino || "hoje").trim().toLowerCase();
  if (alvo === "materias" || alvo === "disciplinas") {
    ativarAbaPrincipal("tab-disciplinas");
    return;
  }
  if (alvo === "cronograma") {
    ativarAbaPrincipal("tab-cronograma");
    return;
  }
  if (alvo === "ferias") {
    ativarAbaPrincipal("tab-ferias");
    return;
  }
  if (alvo === "guia") {
    ativarAbaPrincipal("tab-guia");
    return;
  }
  ativarAbaPrincipal("tab-antipdf", alvo);
}

const estadoCarrosselLousas = {
  indice: 0,
  total: 0,
  autoplay: false,
  timerId: null,
  touchStartX: null,
};

function pararTimerCarrosselLousas() {
  if (estadoCarrosselLousas.timerId) {
    clearInterval(estadoCarrosselLousas.timerId);
    estadoCarrosselLousas.timerId = null;
  }
}

function atualizarSlideCarrosselLousas(novoIdx) {
  const track = document.getElementById("carrossel-lousas-track");
  const dotsWrap = document.getElementById("carrossel-lousas-dots");
  const total = estadoCarrosselLousas.total;
  if (!track || total <= 0) return;
  const idx = ((Number(novoIdx) % total) + total) % total;
  estadoCarrosselLousas.indice = idx;
  track.style.transform = `translate3d(-${idx * 100}%, 0, 0)`;
  if (dotsWrap) {
    dotsWrap.querySelectorAll("[data-carrossel-idx]").forEach((btn) => {
      const ativo = Number(btn.getAttribute("data-carrossel-idx")) === idx;
      btn.classList.toggle("active", ativo);
      btn.setAttribute("aria-selected", ativo ? "true" : "false");
    });
  }
}

function alternarAutoplayCarrosselLousas(forcarAtivo) {
  const btnPlay = document.getElementById("btn-carrossel-autoplay");
  const prefereReduzido =
    typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const novoEstado =
    typeof forcarAtivo === "boolean" ? forcarAtivo : !estadoCarrosselLousas.autoplay;
  pararTimerCarrosselLousas();
  if (!novoEstado || prefereReduzido || estadoCarrosselLousas.total <= 1) {
    estadoCarrosselLousas.autoplay = false;
    if (btnPlay) {
      btnPlay.setAttribute("aria-pressed", "false");
      btnPlay.textContent = "Auto";
    }
    return;
  }
  estadoCarrosselLousas.autoplay = true;
  if (btnPlay) {
    btnPlay.setAttribute("aria-pressed", "true");
    btnPlay.textContent = "Pausar";
  }
  estadoCarrosselLousas.timerId = setInterval(() => {
    const box = document.getElementById("galeria-lousas-carrossel");
    if (!box || box.classList.contains("hidden") || document.hidden) return;
    atualizarSlideCarrosselLousas(estadoCarrosselLousas.indice + 1);
  }, 4500);
}

function renderizarCarrosselLousas() {
  const container = document.getElementById("galeria-lousas-carrossel");
  const contadorEl = document.getElementById("carrossel-lousas-contador");
  const track = document.getElementById("carrossel-lousas-track");
  const dotsWrap = document.getElementById("carrossel-lousas-dots");
  if (!container || !track || !dotsWrap) return;

  const lousasComFoto = (estado.resumos || []).filter(
    (r) => r && r.tipo_fonte === "lousa" && Boolean(r.url_imagem)
  );
  estadoCarrosselLousas.total = lousasComFoto.length;

  if (lousasComFoto.length === 0) {
    container.classList.add("hidden");
    track.innerHTML = "";
    dotsWrap.innerHTML = "";
    alternarAutoplayCarrosselLousas(false);
    return;
  }

  container.classList.remove("hidden");
  const buf = estado.bufferFotos || null;
  if (contadorEl) {
    if (buf && buf.ativo && Number(buf.limite) > 0) {
      contadorEl.textContent = `${lousasComFoto.length}/${Number(buf.limite)} fotos no buffer`;
    } else {
      contadorEl.textContent =
        lousasComFoto.length === 1
          ? "1 lousa salva"
          : `${lousasComFoto.length} lousas salvas`;
    }
  }

  if (estadoCarrosselLousas.indice >= lousasComFoto.length) {
    estadoCarrosselLousas.indice = 0;
  }

  track.innerHTML = lousasComFoto
    .map((r, idx) => {
      const dom = Number(r.dominio_pct) || (r.revisado ? 80 : 0);
      const disc = r.disciplina_nome || obterRotuloEtapaAtivaUI();
      const dataCurta = formatarDataCurta(r.criado_em);
      const meta = `Domínio ${dom}%${dataCurta ? ` · ${dataCurta}` : ""}`;
      return `
        <article class="lousas-carousel-slide" aria-label="Lousa ${idx + 1} de ${lousasComFoto.length}">
          <div
            class="lousas-carousel-media"
            role="button"
            tabindex="0"
            data-carrossel-ampliar-id="${r.id}"
            aria-label="Ampliar e inspecionar lousa ${escaparHTML(r.titulo)}"
            title="Clique para ampliar e inspecionar"
          >
            <img src="${escaparHTML(r.url_imagem)}" alt="Miniatura da lousa ${escaparHTML(r.titulo)}" loading="lazy" />
          </div>
          <div class="lousas-carousel-info">
            <span class="micro-tag micro-tag-accent">${escaparHTML(disc)}</span>
            <h3 class="lousas-carousel-slide-title">${escaparHTML(r.titulo)}</h3>
            <span class="lousas-carousel-slide-meta">${escaparHTML(meta)}</span>
            <div class="lousas-carousel-actions">
              <button type="button" class="btn-primary btn-sm lousas-carousel-open-btn" data-carrossel-abrir-id="${r.id}">
                Abrir Estudo
              </button>
              <button type="button" class="btn-subtle btn-sm btn-icon-label lousas-carousel-zoom-btn" data-carrossel-ampliar-id="${r.id}">
                ${SVG_ZOOM_IN}
                <span>Ampliar / Inspecionar</span>
              </button>
              <button type="button" class="btn-subtle btn-sm btn-icon-label btn-danger-subtle lousas-carousel-del-btn" data-carrossel-excluir-id="${r.id}">
                ${SVG_TRASH}
                <span>Excluir</span>
              </button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");

  dotsWrap.innerHTML = lousasComFoto
    .map(
      (r, idx) => `
        <button
          type="button"
          class="lousas-carousel-dot${idx === estadoCarrosselLousas.indice ? " active" : ""}"
          role="tab"
          aria-selected="${idx === estadoCarrosselLousas.indice ? "true" : "false"}"
          aria-label="Ir para lousa ${idx + 1}: ${escaparHTML(r.titulo)}"
          data-carrossel-idx="${idx}"
        >
          <span class="lousas-carousel-dot-pill" aria-hidden="true"></span>
        </button>
      `
    )
    .join("");

  atualizarSlideCarrosselLousas(estadoCarrosselLousas.indice);
}

function renderizarHistoricoResumos() {
  renderizarCarrosselLousas();
  const grid = document.getElementById("lista-historico-resumos");
  if (!grid) return;

  const termoBusca = (
    (document.getElementById("input-busca-biblioteca") || {}).value || ""
  )
    .trim()
    .toLowerCase();

  const listaFiltrada = termoBusca
    ? estado.resumos.filter((r) => {
        const alvo = `${r.titulo || ""} ${r.disciplina_nome || ""} ${(r.resumo_direto || []).join(" ")}`.toLowerCase();
        return alvo.includes(termoBusca);
      })
    : estado.resumos;

  if (listaFiltrada.length === 0) {
    grid.innerHTML = `
      <div class="library-empty">
        ${
          termoBusca
            ? "Nenhum estudo encontrado para essa busca."
            : "Sua biblioteca está vazia. Envie uma foto da lousa, um PDF ou escolha um exemplo acima."
        }
      </div>
    `;
    return;
  }

  grid.innerHTML = listaFiltrada
    .map((r) => {
      const dom = Number(r.dominio_pct) || (r.revisado ? 80 : 0);
      const tipoLabel = r.tipo_fonte === "lousa" ? "Lousa" : "PDF";
      const dataCurta = formatarDataCurta(r.criado_em);

      return `
        <article class="library-card" data-open-resumo="${r.id}">
          <div>
            <div class="library-card-top">
              <span class="library-card-subject">${escaparHTML(r.disciplina_nome || obterRotuloEtapaAtivaUI())}</span>
              <div class="library-card-badges">
                ${r.flag_prova ? `<span class="micro-tag micro-tag-accent">Prova</span>` : ""}
                <span class="micro-tag">${tipoLabel}</span>
              </div>
            </div>
            <h3 class="library-card-title mt-10">${escaparHTML(r.titulo)}</h3>
          </div>

          <div class="library-card-bottom">
            <div class="domain-track">
              <div class="domain-fill" style="width: ${dom}%"></div>
            </div>
            <div class="library-card-footer">
              <span>Domínio ${dom}%${dataCurta ? ` · ${escaparHTML(dataCurta)}` : ""}</span>
              <button
                type="button"
                class="btn-hover-delete"
                data-delete-resumo="${r.id}"
                aria-label="Excluir estudo"
                title="Excluir estudo"
              >
                ${SVG_TRASH}
              </button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function abrirResumoSalvo(id) {
  const encontrado = estado.resumos.find((r) => r.id === id);
  if (encontrado) {
    exibirEstudioMediado(encontrado);
  }
}

let _resolverConfirmacaoExclusao = null;

function solicitarConfirmacaoExclusao({ titulo, alvo, aviso, rotuloBotao }) {
  return new Promise((resolve) => {
    const backdrop = document.getElementById("modal-confirmar-exclusao");
    const titleEl = document.getElementById("confirm-modal-title");
    const alvoEl = document.getElementById("confirm-modal-alvo");
    const avisoEl = document.getElementById("confirm-modal-aviso");
    const checkEl = document.getElementById("confirm-modal-check");
    const btnOk = document.getElementById("btn-confirm-excluir");
    const btnCancel = document.getElementById("btn-confirm-cancelar");

    if (!backdrop || !checkEl || !btnOk) {
      resolve(window.confirm(`${titulo}\n${alvo}\n${aviso}`));
      return;
    }

    if (titleEl) titleEl.textContent = titulo || "Confirmar exclusão";
    if (alvoEl) alvoEl.textContent = alvo || "";
    if (avisoEl) avisoEl.textContent = aviso || "Esta ação não poderá ser desfeita.";
    btnOk.textContent = rotuloBotao || "Excluir definitivamente";

    checkEl.checked = false;
    btnOk.disabled = true;
    backdrop.classList.remove("hidden");
    _resolverConfirmacaoExclusao = resolve;
    if (btnCancel) setTimeout(() => btnCancel.focus(), 30);
  });
}

function fecharConfirmacaoExclusao(confirmado) {
  const backdrop = document.getElementById("modal-confirmar-exclusao");
  if (backdrop) backdrop.classList.add("hidden");
  if (_resolverConfirmacaoExclusao) {
    const fn = _resolverConfirmacaoExclusao;
    _resolverConfirmacaoExclusao = null;
    fn(Boolean(confirmado));
  }
}

const estadoLightboxLousa = {
  aberto: false,
  resumoId: null,
  zoomPct: 100,
};

function obterLousasComFotoAtivas() {
  return (estado.resumos || []).filter(
    (r) => r && r.tipo_fonte === "lousa" && Boolean(r.url_imagem)
  );
}

function aplicarZoomLightboxLousa(novoZoom) {
  const z = Math.max(100, Math.min(300, Math.round(Number(novoZoom || 100) / 50) * 50));
  estadoLightboxLousa.zoomPct = z;
  const img = document.getElementById("lightbox-lousa-img");
  const btnReset = document.getElementById("btn-lightbox-zoom-reset");
  const btnOut = document.getElementById("btn-lightbox-zoom-out");
  const btnIn = document.getElementById("btn-lightbox-zoom-in");
  if (img) {
    img.style.width = `${z}%`;
  }
  if (btnReset) {
    btnReset.textContent = `${z}%`;
  }
  if (btnOut) btnOut.disabled = z <= 100;
  if (btnIn) btnIn.disabled = z >= 300;
}

function atualizarLightboxLousaUI() {
  const modal = document.getElementById("modal-lightbox-lousa");
  const img = document.getElementById("lightbox-lousa-img");
  const titleEl = document.getElementById("lightbox-lousa-title");
  const metaEl = document.getElementById("lightbox-lousa-meta");
  const btnPrev = document.getElementById("btn-lightbox-prev");
  const btnNext = document.getElementById("btn-lightbox-next");
  if (!modal || !img) return;

  const lousas = obterLousasComFotoAtivas();
  const idx = lousas.findIndex((r) => Number(r.id) === Number(estadoLightboxLousa.resumoId));
  if (idx < 0) {
    fecharModalLightboxLousa();
    return;
  }
  const atual = lousas[idx];
  img.src = atual.url_imagem || "";
  img.alt = `Foto ampliada da lousa: ${atual.titulo || "Estudo"}`;
  if (titleEl) titleEl.textContent = atual.titulo || "Lousa";
  if (metaEl) {
    const disc = atual.disciplina_nome || obterRotuloEtapaAtivaUI();
    metaEl.textContent = `Lousa ${idx + 1}/${lousas.length} · ${disc} · Domínio ${Number(atual.dominio_pct) || 0}%`;
  }
  if (btnPrev) btnPrev.disabled = lousas.length <= 1;
  if (btnNext) btnNext.disabled = lousas.length <= 1;
  aplicarZoomLightboxLousa(estadoLightboxLousa.zoomPct);
}

function abrirModalLightboxLousa(resumoId) {
  const modal = document.getElementById("modal-lightbox-lousa");
  if (!modal) return;
  const lousas = obterLousasComFotoAtivas();
  const alvo = lousas.find((r) => Number(r.id) === Number(resumoId)) || lousas[0];
  if (!alvo) return;
  alternarAutoplayCarrosselLousas(false);
  estadoLightboxLousa.aberto = true;
  estadoLightboxLousa.resumoId = Number(alvo.id);
  estadoLightboxLousa.zoomPct = 100;
  modal.classList.remove("hidden");
  atualizarLightboxLousaUI();
}

function fecharModalLightboxLousa() {
  const modal = document.getElementById("modal-lightbox-lousa");
  estadoLightboxLousa.aberto = false;
  estadoLightboxLousa.resumoId = null;
  if (modal) modal.classList.add("hidden");
}

function navegarLightboxLousa(delta) {
  const lousas = obterLousasComFotoAtivas();
  if (lousas.length <= 1) return;
  const idx = lousas.findIndex((r) => Number(r.id) === Number(estadoLightboxLousa.resumoId));
  const base = idx >= 0 ? idx : 0;
  const prox = ((base + delta) % lousas.length + lousas.length) % lousas.length;
  estadoLightboxLousa.resumoId = Number(lousas[prox].id);
  estadoLightboxLousa.zoomPct = 100;
  atualizarSlideCarrosselLousas(prox);
  atualizarLightboxLousaUI();
}

async function excluirLousaComConfirmacao(id) {
  const item = (estado.resumos || []).find((r) => Number(r.id) === Number(id));
  const nome = item ? item.titulo : `Lousa #${id}`;
  const ok = await solicitarConfirmacaoExclusao({
    titulo: "Tem certeza que deseja excluir esta lousa?",
    alvo: nome,
    aviso: "A foto da lousa, o texto OCR e o estudo associado serão apagados definitivamente do banco local.",
    rotuloBotao: "Excluir lousa",
  });
  if (!ok) return;
  try {
    await chamarAPI("/api/antipdf/excluir", {
      method: "POST",
      body: JSON.stringify({ id: Number(id) }),
    });
    delete estado._cacheTextoOriginal[String(id)];
    delete estado._cacheEstudosDetalhe[String(id)];
    if (estadoLightboxLousa.aberto && Number(estadoLightboxLousa.resumoId) === Number(id)) {
      fecharModalLightboxLousa();
    }
    if (estado.resumoAtivo && Number(estado.resumoAtivo.id) === Number(id)) {
      estado.resumoAtivo = null;
      abrirFormularioNovaIngestao("biblioteca");
    }
    await carregarEstado();
    mostrarToast("Lousa excluída com sucesso.");
  } catch (e) {
    mostrarToast(e.message);
  }
}

function renderizarListaBancoHoras() {
  const listaEl = document.getElementById("banco-horas-lista");
  const totalEl = document.getElementById("banco-horas-total");
  if (!listaEl) return;
  const discs = estado.disciplinas || [];
  const soma = discs.reduce((acc, d) => acc + (Number(d.horas_estudadas) || 0), 0);
  if (totalEl) {
    totalEl.textContent = `${soma.toFixed(1)}h`;
  }
  if (discs.length === 0) {
    listaEl.innerHTML = `<p class="section-meta">Nenhuma matéria cadastrada ainda.</p>`;
    return;
  }
  listaEl.innerHTML = discs
    .map((d) => {
      const h = Number(d.horas_estudadas || 0);
      return `
        <div class="banco-horas-row">
          <div class="banco-horas-info">
            <strong>${escaparHTML(d.nome)}</strong>
            <span>${h.toFixed(1)}h acumuladas · ${escaparHTML(d.semestre || "")}</span>
          </div>
          <div class="banco-horas-row-actions">
            <button type="button" class="btn-subtle btn-sm" data-bh-add-min="30" data-bh-disc-id="${d.id}">+30m</button>
            <button type="button" class="btn-subtle btn-sm" data-bh-add-min="60" data-bh-disc-id="${d.id}">+1h</button>
            <button type="button" class="btn-subtle btn-sm btn-danger-subtle" data-bh-zerar-id="${d.id}" data-bh-disc-nome="${escaparHTML(d.nome)}" ${h <= 0 ? "disabled" : ""}>Zerar</button>
          </div>
        </div>
      `;
    })
    .join("");
}

function abrirModalBancoHoras() {
  const modal = document.getElementById("modal-banco-horas");
  if (!modal) return;
  renderizarListaBancoHoras();
  modal.classList.remove("hidden");
}

function fecharModalBancoHoras() {
  const modal = document.getElementById("modal-banco-horas");
  if (modal) modal.classList.add("hidden");
}

function sincronizarBadgeVersaoBuildUI() {
  const sb = estado.sistemaBuild || {};
  const versao = sb.versao || "3.0.0";
  const build = sb.build || "local";
  const modo = sb.modo_instalacao === "vm" ? "VM" : "Standalone";
  const rotuloCurto = `v${versao} · ${build}`;

  const pillTxt = document.getElementById("badge-versao-build-texto");
  if (pillTxt) {
    pillTxt.textContent = rotuloCurto;
  }
  const metaHealth = document.getElementById("health-build-meta");
  if (metaHealth) {
    metaHealth.textContent = `${rotuloCurto} · ${modo}`;
  }
  const swSemanal = document.getElementById("toggle-update-semanal");
  if (swSemanal) {
    const ativo = String(sb.verificar_update_semanal || "0") === "1";
    swSemanal.classList.toggle("active", ativo);
    swSemanal.setAttribute("aria-checked", ativo ? "true" : "false");
  }
}

async function executarVerificacaoUpdateUI({ silencioso = false } = {}) {
  const statusEl = document.getElementById("update-check-status");
  const btn = document.getElementById("btn-verificar-update");
  if (btn && !silencioso) btn.disabled = true;
  if (statusEl && !silencioso) {
    statusEl.textContent = "Consultando manifesto de versão...";
  }
  try {
    const resp = await chamarAPI("/api/sistema/verificar-atualizacao", {
      method: "POST",
      body: JSON.stringify({}),
    });
    if (estado.sistemaBuild) {
      estado.sistemaBuild.ultima_verificacao_update = resp.verificado_em || "";
    }
    if (statusEl) {
      if (resp.status === "disponivel") {
        const linkHtml =
          resp.url_download && String(resp.url_download).toLowerCase().startsWith("https://")
            ? ` · <a href="${escaparHTML(resp.url_download)}" target="_blank" rel="noopener noreferrer">Baixar nova versão</a>`
            : "";
        const notasTxt = resp.notas ? ` (${escaparHTML(resp.notas)})` : "";
        statusEl.innerHTML = `<strong>Nova versão disponível:</strong> v${escaparHTML(resp.versao_remota)} (${escaparHTML(resp.build_remoto || "novo")})${notasTxt}${linkHtml}`;
        if (silencioso) {
          mostrarToast(`Nova versão disponível: v${resp.versao_remota}. Veja em Saúde & Buffer.`);
        }
      } else if (resp.status === "atualizado") {
        statusEl.textContent = `Você já está na versão mais recente (v${resp.versao_atual} · ${resp.build_atual}).`;
      } else if (resp.status === "nao_configurado") {
        statusEl.textContent = `Build local v${resp.versao_atual} · ${resp.build_atual} ativo (nenhuma URL remota configurada em PRANCHETA_UPDATE_URL).`;
      } else {
        statusEl.textContent = "Sem conexão no momento — operando 100% offline normalmente.";
      }
    }
  } catch (e) {
    if (statusEl && !silencioso) {
      statusEl.textContent = e.message || "Não foi possível verificar atualizações.";
    }
  } finally {
    if (btn && !silencioso) btn.disabled = false;
  }
}

function dispararCheckSemanalOptInSeDevido() {
  if (estado._updateSemanalChecado) return;
  const sb = estado.sistemaBuild;
  if (!sb || sb.modo_instalacao !== "standalone" || String(sb.verificar_update_semanal) !== "1") {
    return;
  }
  const ultima = String(sb.ultima_verificacao_update || "").trim();
  if (ultima) {
    const tsUlt = Date.parse(ultima.replace(" ", "T"));
    if (!Number.isNaN(tsUlt) && Date.now() - tsUlt < 7 * 24 * 3600 * 1000) {
      estado._updateSemanalChecado = true;
      return;
    }
  }
  estado._updateSemanalChecado = true;
  executarVerificacaoUpdateUI({ silencioso: true });
}

async function removerResumo(id) {
  const item = estado.resumos.find((r) => r.id === id);
  const nome = item ? item.titulo : `Estudo #${id}`;
  const ok = await solicitarConfirmacaoExclusao({
    titulo: "Excluir estudo da biblioteca?",
    alvo: nome,
    aviso: "O resumo, o mapa estrutural, suas anotações e a foto da lousa (se houver) serão apagados definitivamente.",
    rotuloBotao: "Excluir estudo",
  });
  if (!ok) return;

  try {
    await chamarAPI("/api/antipdf/excluir", {
      method: "POST",
      body: JSON.stringify({ id }),
    });
    delete estado._cacheTextoOriginal[String(id)];
    delete estado._cacheEstudosDetalhe[String(id)];
    if (estado.resumoAtivo && estado.resumoAtivo.id === id) {
      estado.resumoAtivo = null;
      abrirFormularioNovaIngestao();
    }
    await carregarEstado();
    mostrarToast("Estudo removido da biblioteca.");
  } catch (e) {
    mostrarToast(e.message);
  }
}

// ============================================================================
// CAPTURA UNIFICADA (AUTO-DETECTA FOTO DA LOUSA VS PDF/TXT + CMD+V)
// ============================================================================

function ehArquivoDeImagem(file) {
  if (!file) return false;
  if (file.type && file.type.startsWith("image/")) return true;
  return /\.(png|jpe?g|heic|webp|bmp)$/i.test(file.name || "");
}

function atualizarBarraAlternativasAntiChuteUI() {
  const bar = document.getElementById("quiz-alternativas-bar");
  if (!bar || !estado.resumoAtivo) return;
  const trilha = estado.resumoAtivo.trilha_prisma || {};
  const altInfo = trilha.questao_alternativas || {};
  const exibir = Boolean(
    estado.quizIndice === 0 &&
      (altInfo.tem_alternativas || trilha.modo_vestibular_alternativas)
  );
  if (!exibir) {
    bar.classList.add("hidden");
    bar.innerHTML = "";
    return;
  }

  const rasc = String((document.getElementById("quiz-rascunho-input") || {}).value || "").trim();
  const palavras = rasc.split(/\s+/).filter((p) => p.length >= 2);
  const checks = Array.from(document.querySelectorAll(".pre-check-box")).map((c) => Boolean(c.checked));
  const tresGatesOk = checks.length >= 3 && checks.slice(0, 3).every(Boolean);
  const modeloMinimoOk = palavras.length >= 8 && (/\d|[=/*^]|porque|portanto|modelo|lei|equa/i.test(rasc));
  const liberada = tresGatesOk && modeloMinimoOk;
  const letras = Array.isArray(altInfo.letras) && altInfo.letras.length >= 4
    ? altInfo.letras
    : ["A", "B", "C", "D", "E"];

  bar.classList.remove("hidden");
  bar.innerHTML = `
    <span class="section-meta">${
      liberada
        ? "Trava Anti-Chute liberada: selecione a alternativa coerente com seu modelo físico."
        : "Trava Anti-Chute ativa: desenvolva o modelo físico + unidades (mín. 8 palavras) e marque os 3 gates para habilitar A–E."
    }</span>
    <div class="quiz-alt-buttons">
      ${letras
        .map(
          (l) => `
            <button
              type="button"
              class="quiz-alt-btn ${estado.alternativaEscolhidaQuiz === l ? "active" : ""}"
              data-alt-choice="${escaparHTML(l)}"
              ${liberada ? "" : "disabled"}
            >Alternativa ${escaparHTML(l)}</button>
          `
        )
        .join("")}
    </div>
  `;
}

function selecionarArquivoUpload(file) {
  if (!file) return;
  const leitor = new FileReader();
  leitor.onload = () => {
    estado.arquivoSelecionado = {
      nome: file.name,
      base64: leitor.result,
    };
    const ehImg = ehArquivoDeImagem(file);
    const dropzone = document.getElementById("dropzone");
    dropzone.classList.add("has-file");
    document.getElementById("dropzone-icone").innerHTML = ehImg ? SVG_CAMERA_READY : SVG_DOC_READY;
    document.getElementById("dropzone-titulo").textContent = file.name;
    document.getElementById("dropzone-sub").textContent = ehImg
      ? `Foto da lousa detectada · OCR automático (${(file.size / 1024).toFixed(0)} KB)`
      : `Documento detectado · Extração de texto (${(file.size / 1024).toFixed(0)} KB)`;
    document.getElementById("btn-limpar-arquivo").classList.remove("hidden");
    const btnProc = document.getElementById("btn-processar-antipdf");
    if (btnProc && typeof btnProc.scrollIntoView === "function") {
      setTimeout(() => btnProc.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
    }
  };
  leitor.readAsDataURL(file);
}

function limparArquivoSelecionado() {
  estado.arquivoSelecionado = null;
  const input = document.getElementById("antipdf-arquivo");
  if (input) input.value = "";
  document.getElementById("dropzone").classList.remove("has-file");
  document.getElementById("dropzone-icone").innerHTML = SVG_UPLOAD_DEFAULT;
  document.getElementById("dropzone-titulo").textContent =
    "Solte uma foto da lousa ou PDF aqui";
  document.getElementById("dropzone-sub").innerHTML =
    'Toque para escolher (.png, .jpg, .pdf, .txt)<span class="desktop-paste-hint"> ou cole uma captura com <kbd>Ctrl+V</kbd> / <kbd>⌘V</kbd></span>';
  document.getElementById("btn-limpar-arquivo").classList.add("hidden");
}

async function configurarEmailAluno() {
  const atual = estado.emailAluno || "";
  const informado = window.prompt(
    "Informe seu e-mail pessoal (salvo somente no banco local após login):",
    atual
  );
  if (informado === null) return estado.emailAluno;
  try {
    const resp = await chamarAPI("/api/configuracoes", {
      method: "POST",
      body: JSON.stringify({ email_aluno: informado.trim() }),
    });
    estado.emailAluno = String(resp.email_aluno || "").trim();
    renderizarFerias();
    mostrarToast(
      estado.emailAluno
        ? `E-mail atualizado para ${estado.emailAluno}.`
        : "E-mail removido das configurações."
    );
    return estado.emailAluno;
  } catch (e) {
    mostrarToast(e.message);
    return estado.emailAluno;
  }
}

function montarTextoCompartilhamento(resumo, formatoWhatsApp = false) {
  const titulo = resumo.titulo || "Estudo de Engenharia Civil";
  const disc = resumo.disciplina_nome || `Engenharia Civil (${obterRotuloEtapaAtivaUI()})`;
  const negrito = (s) => (formatoWhatsApp ? `*${s}*` : s);

  const linhas = [
    negrito(`Prancheta Civil — ${titulo}`),
    `Matéria: ${disc} | Domínio: ${Number(resumo.dominio_pct) || 0}%`,
    "",
    negrito("1. Pontos Principais:"),
  ];

  (resumo.resumo_direto || []).slice(0, 5).forEach((item) => {
    linhas.push(`• ${item}`);
  });

  const formulas = resumo.formulas_obra || [];
  if (formulas.length) {
    linhas.push("", negrito("2. Fórmulas & Prática de Obra:"));
    formulas.slice(0, 3).forEach((f) => {
      linhas.push(`• ${f.conceito}: ${f.formula}`);
      linhas.push(`  Na obra: ${f.pratica_obra}`);
    });
  }

  const perguntas = resumo.perguntas_fixacao || [];
  if (perguntas.length) {
    linhas.push("", negrito("3. Questões para Revisar:"));
    perguntas.forEach((q, idx) => {
      linhas.push(`${idx + 1}) ${q.pergunta}`);
    });
  }

  if (resumo.anotacoes_aluno && resumo.anotacoes_aluno.trim()) {
    linhas.push("", negrito("4. Minhas Anotações da Aula:"), resumo.anotacoes_aluno.trim());
  }

  return linhas.join("\n");
}

function baixarPdfEstudoAtivo() {
  if (!estado.resumoAtivo) return;
  const link = document.createElement("a");
  link.href = `/api/antipdf/exportar-pdf/${estado.resumoAtivo.id}`;
  link.download = "";
  document.body.appendChild(link);
  link.click();
  link.remove();
}

async function enviarEstudoPorEmail() {
  if (!estado.resumoAtivo) return;
  let destino = estado.emailAluno;
  if (!destino) {
    destino = await configurarEmailAluno();
  }
  const r = estado.resumoAtivo;
  baixarPdfEstudoAtivo();

  const assunto = `[Prancheta Civil] ${r.disciplina_nome || obterRotuloEtapaAtivaUI()} — ${r.titulo}`;
  const corpoCompleto =
    montarTextoCompartilhamento(r, false).slice(0, 1700) +
    "\n\n(O PDF completo foi baixado automaticamente caso queira anexá-lo.)";

  const urlMailto =
    `mailto:${encodeURIComponent(destino || "")}` +
    `?subject=${encodeURIComponent(assunto)}` +
    `&body=${encodeURIComponent(corpoCompleto)}`;

  mostrarToast(
    destino
      ? `Abrindo e-mail para ${destino} + PDF baixado.`
      : "Abrindo cliente de e-mail + PDF baixado."
  );
  window.location.href = urlMailto;
}

async function enviarEstudoPorWhatsApp() {
  if (!estado.resumoAtivo) return;
  const r = estado.resumoAtivo;
  const textoWA = montarTextoCompartilhamento(r, true);

  // Em iOS / celulares modernos, compartilha nativamente o arquivo PDF + resumo via Web Share API
  try {
    if (navigator.canShare && window.File) {
      const respPdf = await fetch(`/api/antipdf/exportar-pdf/${r.id}`);
      if (respPdf.ok) {
        const blob = await respPdf.blob();
        const nomeSeg = `Prancheta_Civil_${String(r.id)}.pdf`;
        const arqPdf = new File([blob], nomeSeg, { type: "application/pdf" });
        if (navigator.canShare({ files: [arqPdf] })) {
          await navigator.share({
            title: r.titulo,
            text: textoWA.slice(0, 1200),
            files: [arqPdf],
          });
          return;
        }
      }
    }
  } catch (errShare) {
    if (errShare && errShare.name === "AbortError") return;
  }

  // Fallback Desktop (Windows 11 / macOS): copia texto formatado, baixa o PDF e abre wa.me
  try {
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(textoWA);
    }
  } catch (_) {}

  baixarPdfEstudoAtivo();
  const urlWa = `https://wa.me/?text=${encodeURIComponent(textoWA.slice(0, 1800))}`;
  window.open(urlWa, "_blank", "noopener,noreferrer");
  mostrarToast("Resumo aberto no WhatsApp (e PDF baixado para envio).");
}

function renderizarCalculadoraSessao() {
  const selDisc = document.getElementById("calc-disciplina");
  const inputMin = document.getElementById("calc-minutos");
  const box = document.getElementById("calc-resultado-box");
  if (!selDisc || !inputMin || !box) return;

  const minutos = Math.max(5, Number(inputMin.value) || 60);
  const disc =
    estado.disciplinas.find((d) => String(d.id) === String(selDisc.value)) ||
    estado.disciplinas[0];

  if (!disc) {
    box.innerHTML = `<span class="pane-meta">Cadastre uma matéria para planejar sua sessão.</span>`;
    return;
  }

  const minTeoria = Math.round((minutos * disc.pct_teoria) / 100);
  const minCalculo = minutos - minTeoria;
  estado.timer.minTeoriaPlan = minTeoria;
  estado.timer.minCalculoPlan = minCalculo;

  box.innerHTML = `
    <div class="session-preview-title">${minutos} min · ${escaparHTML(disc.nome)}</div>
    <div class="bicolor-bar">
      <div class="bicolor-teoria" style="width: ${disc.pct_teoria}%"></div>
      <div class="bicolor-calculo" style="width: ${disc.pct_calculo}%"></div>
    </div>
    <div class="bicolor-legend">
      <span class="legend-item">
        <span class="legend-swatch" style="background: var(--bar-teoria);"></span>
        Teoria ${minTeoria} min
      </span>
      <span class="legend-item">
        <span class="legend-swatch" style="background: var(--bar-calculo);"></span>
        Cálculo ${minCalculo} min
      </span>
    </div>
  `;
}

function formatarPrazoRelativo(prazoISO, concluida) {
  if (concluida === 1) return { texto: "Concluída", classe: "due-done" };
  if (!prazoISO) return { texto: "", classe: "" };

  const hoje = new Date();
  hoje.setHours(0, 0, 0, 0);
  const partes = prazoISO.split("-");
  const dataPrazo = new Date(Number(partes[0]), Number(partes[1]) - 1, Number(partes[2]));
  const diffDias = Math.round((dataPrazo - hoje) / (1000 * 60 * 60 * 24));
  const dataCurta = `${partes[2]}/${partes[1]}`;

  if (diffDias < 0) return { texto: `Atrasada · ${dataCurta}`, classe: "due-urgent" };
  if (diffDias === 0) return { texto: "Hoje", classe: "due-urgent" };
  if (diffDias === 1) return { texto: "Amanhã", classe: "due-urgent" };
  if (diffDias <= 4) return { texto: `Em ${diffDias} dias`, classe: "due-urgent" };
  return { texto: `${dataCurta} (em ${diffDias}d)`, classe: "" };
}

// ============================================================================
// CALENDÁRIO MENSAL + FERIADOS NACIONAIS BR + GOOGLE AGENDA (GMAIL)
// ============================================================================

function calcularPascoaJS(ano) {
  const a = ano % 19;
  const b = Math.floor(ano / 100);
  const c = ano % 100;
  const d = Math.floor(b / 4);
  const e = b % 4;
  const f = Math.floor((b + 8) / 25);
  const g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30;
  const i = Math.floor(c / 4);
  const k = c % 4;
  const l = (32 + 2 * e + 2 * i - h - k) % 7;
  const m = Math.floor((a + 11 * h + 22 * l) / 451);
  const mes = Math.floor((h + l - 7 * m + 114) / 31) - 1;
  const dia = ((h + l - 7 * m + 114) % 31) + 1;
  return new Date(ano, mes, dia);
}

function formatarISODate(dt) {
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const d = String(dt.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function somarDiasJS(dt, dias) {
  return new Date(dt.getFullYear(), dt.getMonth(), dt.getDate() + dias);
}

function obterMapaFeriadosBR(ano) {
  const pascoa = calcularPascoaJS(ano);
  const lista = [
    [`${ano}-01-01`, "Confraternização Universal"],
    [formatarISODate(somarDiasJS(pascoa, -48)), "Carnaval (Ponto Facultativo)"],
    [formatarISODate(somarDiasJS(pascoa, -47)), "Carnaval (Ponto Facultativo)"],
    [formatarISODate(somarDiasJS(pascoa, -2)), "Sexta-Feira Santa"],
    [formatarISODate(pascoa), "Páscoa"],
    [`${ano}-04-21`, "Tiradentes"],
    [`${ano}-05-01`, "Dia do Trabalho"],
    [formatarISODate(somarDiasJS(pascoa, 60)), "Corpus Christi (Ponto Facultativo)"],
    [`${ano}-09-07`, "Independência do Brasil"],
    [`${ano}-10-12`, "Nossa Senhora Aparecida"],
    [`${ano}-11-02`, "Finados"],
    [`${ano}-11-15`, "Proclamação da República"],
    [`${ano}-11-20`, "Dia da Consciência Negra"],
    [`${ano}-12-25`, "Natal"],
  ];
  return Object.fromEntries(lista);
}

function abrirGoogleAgendaPrincipal() {
  const paramConta = estado.emailAluno
    ? `?authuser=${encodeURIComponent(estado.emailAluno)}`
    : "";
  window.open(`https://calendar.google.com/calendar/u/0/r${paramConta}`, "_blank", "noopener,noreferrer");
}

function agendarTarefaNoGoogle(tarefa) {
  if (!tarefa) return;
  const prazoISO = String(tarefa.prazo || "").slice(0, 10);
  let paramDatas = "";
  if (/^\d{4}-\d{2}-\d{2}$/.test(prazoISO)) {
    const [y, m, d] = prazoISO.split("-").map(Number);
    const ini = prazoISO.replace(/-/g, "");
    const fim = formatarISODate(new Date(y, m - 1, d + 1)).replace(/-/g, "");
    paramDatas = `&dates=${ini}/${fim}`;
  }
  const paramConta = estado.emailAluno
    ? `&authuser=${encodeURIComponent(estado.emailAluno)}`
    : "";
  const textoEv = `[${tarefa.tipo || "Estudo"}] ${tarefa.titulo}`;
  const detalhes =
    `Matéria: ${tarefa.disciplina_nome || "Engenharia Civil"}\n` +
    `Prioridade: ${tarefa.prioridade || "Média"}\n` +
    `Duração estimada: ${tarefa.tempo_estimado_min || 60} min`;
  const url =
    `https://calendar.google.com/calendar/render?action=TEMPLATE` +
    `${paramConta}${paramDatas}` +
    `&text=${encodeURIComponent(textoEv)}` +
    `&details=${encodeURIComponent(detalhes)}`;
  window.open(url, "_blank", "noopener,noreferrer");
}

function renderizarCalendario() {
  const grid = document.getElementById("calendar-grid");
  const tituloEl = document.getElementById("cal-mes-titulo");
  const detailEl = document.getElementById("calendar-day-detail");
  if (!grid || !tituloEl) return;

  const { ano, mes, diaSelecionado } = estado.calendario;
  const primeiroDia = new Date(ano, mes, 1);
  const nomeMesBruto = primeiroDia.toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
  tituloEl.textContent = nomeMesBruto.charAt(0).toUpperCase() + nomeMesBruto.slice(1);

  const hojeISO = formatarISODate(new Date());
  const feriadosAno = {
    ...obterMapaFeriadosBR(ano - 1),
    ...obterMapaFeriadosBR(ano),
    ...obterMapaFeriadosBR(ano + 1),
  };

  const tarefasPorDia = {};
  estado.tarefas.forEach((t) => {
    const k = String(t.prazo || "").slice(0, 10);
    if (!k) return;
    if (!tarefasPorDia[k]) tarefasPorDia[k] = [];
    tarefasPorDia[k].push(t);
  });

  const inicioSemana = primeiroDia.getDay();
  const inicioGrade = new Date(ano, mes, 1 - inicioSemana);
  const celulas = [];

  for (let i = 0; i < 42; i++) {
    const dt = new Date(inicioGrade.getFullYear(), inicioGrade.getMonth(), inicioGrade.getDate() + i);
    const iso = formatarISODate(dt);
    const outroMes = dt.getMonth() !== mes;
    const feriado = feriadosAno[iso] || "";
    const listaDia = tarefasPorDia[iso] || [];
    const ehHoje = iso === hojeISO;
    const ehSel = iso === diaSelecionado;

    const classes = ["cal-cell"];
    if (outroMes) classes.push("other-month");
    if (feriado) classes.push("is-holiday");
    if (ehHoje) classes.push("is-today");
    if (ehSel) classes.push("is-selected");

    const dots = [];
    if (feriado) dots.push(`<span class="cal-dot cal-dot-holiday" title="${escaparHTML(feriado)}"></span>`);
    listaDia.slice(0, 4).forEach((t) => {
      const ehProva = String(t.tipo || "").toLowerCase().includes("prova");
      const clsDot = ehProva ? "cal-dot-exam" : "cal-dot-task";
      dots.push(`<span class="cal-dot ${clsDot}" title="${escaparHTML(t.titulo)}"></span>`);
    });

    const tooltipPartes = [];
    if (feriado) tooltipPartes.push(`Feriado: ${feriado}`);
    if (listaDia.length) tooltipPartes.push(`${listaDia.length} ${listaDia.length === 1 ? "atividade" : "atividades"}`);

    celulas.push(`
      <button
        type="button"
        class="${classes.join(" ")}"
        data-cal-date="${iso}"
        title="${escaparHTML(tooltipPartes.join(" · ") || iso)}"
      >
        <span class="cal-day-num">${dt.getDate()}</span>
        ${feriado ? `<span class="cal-holiday-tag">${escaparHTML(feriado)}</span>` : ""}
        <span class="cal-dots-row">${dots.join("")}</span>
      </button>
    `);
  }

  grid.innerHTML = celulas.join("");

  if (!detailEl) return;
  if (!diaSelecionado) {
    detailEl.classList.add("hidden");
    detailEl.innerHTML = "";
    return;
  }

  const [sy, sm, sd] = diaSelecionado.split("-").map(Number);
  const dataFmt = new Date(sy, sm - 1, sd).toLocaleDateString("pt-BR", {
    weekday: "long",
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
  const ferSel = feriadosAno[diaSelecionado] || "";
  const tarefasDia = tarefasPorDia[diaSelecionado] || [];

  detailEl.classList.remove("hidden");
  detailEl.innerHTML = `
    <div class="cal-detail-header">
      <div>
        <div class="cal-detail-title">${escaparHTML(dataFmt)}</div>
        ${ferSel ? `<div class="cal-detail-holiday">Feriado nacional: ${escaparHTML(ferSel)}</div>` : ""}
      </div>
      <div class="cal-detail-actions">
        <button type="button" class="btn-primary btn-sm" data-cal-nova-tarefa="${diaSelecionado}">+ Nova tarefa</button>
        <button type="button" class="btn-subtle btn-sm" data-cal-limpar-dia="1">Ver todos os dias</button>
      </div>
    </div>
    <div class="summary-line">
      ${
        tarefasDia.length
          ? `${tarefasDia.length} ${tarefasDia.length === 1 ? "item filtrado" : "itens filtrados"} na lista abaixo.`
          : "Nenhuma prova ou lista agendada para este dia."
      }
    </div>
  `;
}

function renderizarTarefas() {
  const container = document.getElementById("lista-tarefas");
  if (!container) return;

  const filtroDisc = document.getElementById("filtro-disciplina-tarefas").value;
  const filtroStatus = document.getElementById("filtro-status-tarefas").value;
  const diaFiltro = estado.calendario.diaSelecionado;

  const filtradas = estado.tarefas.filter((t) => {
    if (filtroDisc !== "todas" && String(t.disciplina_id) !== String(filtroDisc)) return false;
    if (filtroStatus === "pendentes" && t.concluida === 1) return false;
    if (filtroStatus === "concluidas" && t.concluida === 0) return false;
    if (diaFiltro && String(t.prazo || "").slice(0, 10) !== diaFiltro) return false;
    return true;
  });

  if (filtradas.length === 0) {
    container.innerHTML = `<div class="reminders-empty">Nenhuma tarefa neste filtro.</div>`;
    return;
  }

  container.innerHTML = filtradas
    .map((t) => {
      const prazoInfo = formatarPrazoRelativo(t.prazo, t.concluida);
      const minTeoria = Math.round((t.tempo_estimado_min * t.disciplina_pct_teoria) / 100);
      const minCalc = t.tempo_estimado_min - minTeoria;

      const perfDisc =
        (estado.perfilPrisma && estado.perfilPrisma.por_disciplina && estado.perfilPrisma.por_disciplina[String(t.disciplina_id)]) ||
        null;
      const focoHint =
        t.concluida === 0
          ? `<div class="task-prisma-hint">Foco PRISMA: ${
              perfDisc && perfDisc.input <= perfDisc.elaboracao
                ? "I3 (Unidades SI) &amp; E1 (Fenômeno)"
                : "E3 (Sensibilidade) &amp; O2 (Ordem de Grandeza)"
            }</div>`
          : "";

      return `
        <div class="reminder-row ${t.concluida === 1 ? "done" : ""}">
          <div class="reminder-left">
            <input
              type="checkbox"
              class="reminder-check"
              ${t.concluida === 1 ? "checked" : ""}
              data-toggle-tarefa="${t.id}"
              aria-label="Concluir ${escaparHTML(t.titulo)}"
            />
            <div class="reminder-body">
              <div class="reminder-title">${escaparHTML(t.titulo)}</div>
              <div class="reminder-meta">
                <span class="subject-pill">
                  <span class="subject-dot" style="background: ${escaparHTML(t.disciplina_cor || "#0071e3")};"></span>
                  ${escaparHTML(t.disciplina_nome)}
                </span>
                <span class="meta-dot">·</span>
                <span>${escaparHTML(t.tipo)}</span>
                <span class="meta-dot">·</span>
                <span class="${prazoInfo.classe}">${escaparHTML(prazoInfo.texto)}</span>
                <span class="meta-dot">·</span>
                <span>${minTeoria}m Teoria + ${minCalc}m Cálculo</span>
              </div>
              ${focoHint}
            </div>
          </div>

          <div class="reminder-row-actions">
            <button
              type="button"
              class="btn-ghost-sm"
              data-edit-tarefa="${t.id}"
              title="Editar tarefa"
            >Editar</button>
            <button
              type="button"
              class="btn-hover-calendar"
              data-agenda-tarefa="${t.id}"
              aria-label="Adicionar ao Google Agenda"
              title="Adicionar ao Google Agenda (Gmail)"
            >
              ${SVG_CALENDAR_PLUS}
            </button>
            <button
              type="button"
              class="btn-hover-delete"
              data-delete-tarefa="${t.id}"
              aria-label="Excluir tarefa"
              title="Excluir tarefa"
            >
              ${SVG_TRASH}
            </button>
          </div>
        </div>
      `;
    })
    .join("");
}

async function alternarTarefa(id) {
  try {
    const resp = await chamarAPI("/api/tarefas/alternar", {
      method: "POST",
      body: JSON.stringify({ id }),
    });
    await carregarEstado();
    if (resp.tarefa && resp.tarefa.concluida === 1) {
      estado.debriefTarefaId = resp.tarefa.id;
      const modal = document.getElementById("modal-debrief-tarefa");
      const alvo = document.getElementById("debrief-tarefa-alvo");
      const inp = document.getElementById("debrief-reflexao-input");
      if (alvo) alvo.textContent = `${resp.tarefa.titulo} (${resp.tarefa.disciplina_nome})`;
      if (inp) inp.value = resp.tarefa.reflexao_fechamento || "";
      if (modal) modal.classList.remove("hidden");
    }
  } catch (e) {
    mostrarToast(e.message);
  }
}

async function removerTarefa(id) {
  const item = estado.tarefas.find((t) => t.id === id);
  const nome = item ? item.titulo : `Tarefa #${id}`;
  const ok = await solicitarConfirmacaoExclusao({
    titulo: "Excluir tarefa do cronograma?",
    alvo: nome,
    aviso: "Esta atividade será removida permanentemente do seu cronograma e do calendário.",
    rotuloBotao: "Excluir tarefa",
  });
  if (!ok) return;

  try {
    await chamarAPI("/api/tarefas/excluir", {
      method: "POST",
      body: JSON.stringify({ id }),
    });
    await carregarEstado();
    mostrarToast("Tarefa removida.");
  } catch (e) {
    mostrarToast(e.message);
  }
}

// ============================================================================
// VISÃO 3: MATÉRIAS & RÉGUA DA JORNADA P0..P10 (IMP-015)
// ============================================================================

function obterListaPeriodosJornadaUI() {
  if (Array.isArray(estado.periodosJornada) && estado.periodosJornada.length > 0) {
    return estado.periodosJornada;
  }
  return PERIODOS_CODIGOS_ORDEM.map((cod) => {
    const meta = obterMetaRotuloPeriodo(cod);
    return {
      id: cod,
      codigo: cod,
      titulo: meta.medio,
      semestre: meta.semestre,
      ciclo: cod === "P0" ? "Preparação Vestibular" : "Graduação Engenharia Civil (DCNs MEC)",
      descricao: "Selecione esta etapa para carregar as disciplinas recomendadas na sua grade.",
      total_materias: 0,
      materias: [],
    };
  });
}

function renderizarPainelJornadaPeriodos() {
  const regua = document.getElementById("regua-periodos-jornada");
  const previaBox = document.getElementById("previa-periodo-box");
  const badgeSalva = document.getElementById("jornada-etapa-salva-badge");
  const periodos = obterListaPeriodosJornadaUI();
  const pAtivo = String(estado.periodoAtivo || "P5").trim().toUpperCase();
  const pInsp = PERIODOS_CODIGOS_ORDEM.includes(estado.periodoInspecionado)
    ? estado.periodoInspecionado
    : PERIODOS_CODIGOS_ORDEM.includes(pAtivo)
      ? pAtivo
      : "P5";
  estado.periodoInspecionado = pInsp;

  if (badgeSalva) {
    badgeSalva.innerHTML = `
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M20 6 9 17l-5-5" />
      </svg>
      <span>Etapa Atual: ${escaparHTML(obterMetaRotuloPeriodo(pAtivo).medio)}</span>
    `;
  }

  if (regua) {
    const mapaPorCod = new Map(
      periodos.map((p) => [String(p.codigo || p.id || "").toUpperCase(), p])
    );
    const renderChip = (cod) => {
      const ehInsp = cod === pInsp;
      const ehAtual = cod === pAtivo;
      const rotChip = obterMetaRotuloPeriodo(cod).chip;
      return `
        <button
          type="button"
          role="tab"
          class="periodo-chip-btn ${ehInsp ? "active" : ""} ${ehAtual ? "is-atual" : ""}"
          aria-selected="${ehInsp ? "true" : "false"}"
          data-periodo-chip="${escaparHTML(cod)}"
        >
          <span>${escaparHTML(rotChip)}</span>
          ${ehAtual ? `<span class="periodo-chip-atual-tag">Atual</span>` : ""}
        </button>
      `;
    };

    const blocosHtml = BLOCOS_JORNADA_UI.map((bloco) => {
      const chips = bloco.codigos
        .filter((c) => mapaPorCod.has(c) || PERIODOS_CODIGOS_ORDEM.includes(c))
        .map(renderChip)
        .join("");
      return `
        <div class="jornada-bloco-group" role="group" aria-label="${escaparHTML(bloco.titulo)}">
          <span class="jornada-bloco-title">${escaparHTML(bloco.titulo)}</span>
          <div class="jornada-bloco-chips">${chips}</div>
        </div>
      `;
    }).join("");

    const todasAtivo = estado.filtroEscopoGrade === "todas" && pAtivo === "TODOS";
    const blocoTodasHtml = `
      <div class="jornada-bloco-group" role="group" aria-label="Filtro geral da grade">
        <span class="jornada-bloco-title">Visão Completa</span>
        <div class="jornada-bloco-chips">
          <button
            type="button"
            class="periodo-chip-btn ${todasAtivo ? "active" : ""}"
            data-periodo-filtro-todas="1"
          >
            <span>Todas</span>
          </button>
        </div>
      </div>
    `;
    regua.innerHTML = blocosHtml + blocoTodasHtml;
  }

  if (previaBox) {
    const info = periodos.find((p) => String(p.codigo || p.id).toUpperCase() === pInsp) || periodos[0];
    const porNomeExistente = new Map(
      (estado.disciplinas || []).map((d) => [String(d.nome || "").trim().toLowerCase(), d])
    );
    const materiasPrevia = Array.isArray(info && info.materias) ? info.materias : [];
    let jaNaGradeQtd = 0;
    materiasPrevia.forEach((m) => {
      if (porNomeExistente.has(String(m.nome || "").trim().toLowerCase())) {
        jaNaGradeQtd += 1;
      }
    });
    const novasQtd = Math.max(0, materiasPrevia.length - jaNaGradeQtd);

    const cardsHtml = materiasPrevia.length
      ? `<div class="previa-materias-grid">${materiasPrevia
          .map((m) => {
            const discExistente = porNomeExistente.get(String(m.nome || "").trim().toLowerCase());
            const jaTem = Boolean(discExistente);
            const rotStatus = jaTem
              ? `Já na grade · ${formatarStatusGradeUI(discExistente.status_grade)}`
              : "Nova na grade";
            const prereqs = Array.isArray(m.prerequisitos) ? m.prerequisitos : [];
            const txtPrereq = prereqs.length
              ? `Pré-req: ${prereqs.join(", ")}`
              : "Base inicial · Sem pré-requisitos";
            return `
              <div class="previa-materia-card">
                <div class="previa-materia-head">
                  <span class="previa-materia-nome">
                    <span class="subject-dot" style="background: ${escaparHTML(m.cor || "#0071e3")};"></span>
                    <span>${escaparHTML(m.nome)}</span>
                  </span>
                  <span class="previa-status-pill ${jaTem ? "enrolled" : ""}">${escaparHTML(rotStatus)}</span>
                </div>
                <span class="previa-materia-meta">${escaparHTML(m.eixo)} · Teoria ${Number(m.pct_teoria) || 30}% / Cálculo ${Number(m.pct_calculo) || 70}%</span>
                <span class="previa-materia-prereq">${escaparHTML(txtPrereq)}</span>
              </div>
            `;
          })
          .join("")}</div>`
      : `<p class="section-meta">Prévia DCN pronta para carregamento ao conectar ao banco local.</p>`;

    previaBox.innerHTML = `
      <div class="previa-periodo-top">
        <div>
          <span class="note-eyebrow">${escaparHTML((info && info.ciclo) || "Matriz DCNs MEC")}</span>
          <h3 class="previa-periodo-title">${escaparHTML((info && info.titulo) || pInsp)}</h3>
          <p class="previa-periodo-desc">${escaparHTML((info && info.descricao) || "")}</p>
        </div>
        <div class="previa-periodo-counts">
          <span>${materiasPrevia.length} matérias DCN</span>
          <span class="meta-dot">·</span>
          <span>${jaNaGradeQtd} já na grade</span>
          <span class="meta-dot">·</span>
          <span>${novasQtd} nova(s)</span>
        </div>
      </div>
      ${cardsHtml}
    `;
  }
}

function renderizarCalibradorSisu() {
  const painel = document.getElementById("painel-calibrador-sisu");
  if (!painel) return;

  const sisu = estado.calibrador_sisu || {};
  const presetEl = document.getElementById("sisu-preset-pesos");
  const corteEl = document.getElementById("sisu-nota-corte");
  const areas = ["matematica", "natureza", "redacao", "linguagens", "humanas"];

  if ((estado.periodo_ativo || "") === "P0") {
    painel.open = true;
  }
  if (presetEl && sisu.preset) {
    presetEl.value = sisu.preset;
  }
  if (corteEl && sisu.nota_corte_ref !== undefined) {
    corteEl.value = String(sisu.nota_corte_ref);
  }
  areas.forEach((a) => {
    const nEl = document.getElementById(`sisu-nota-${a}`);
    const pEl = document.getElementById(`sisu-peso-${a}`);
    if (nEl && sisu.notas && sisu.notas[a] !== undefined) {
      nEl.value = String(sisu.notas[a]);
    }
    if (pEl && sisu.pesos && sisu.pesos[a] !== undefined) {
      pEl.value = String(sisu.pesos[a]);
    }
  });
  atualizarPreviaCalibradorSisu();
}

function atualizarPreviaCalibradorSisu() {
  const areas = ["matematica", "natureza", "redacao", "linguagens", "humanas"];
  const rotulos = {
    matematica: "Matemática",
    natureza: "Natureza",
    redacao: "Redação",
    linguagens: "Linguagens",
    humanas: "Humanas",
  };
  const notas = {};
  const pesos = {};
  let somaPesos = 0;
  let somaPond = 0;
  areas.forEach((a) => {
    const n = Math.max(0, Math.min(1000, Number(document.getElementById(`sisu-nota-${a}`)?.value || 0)));
    const p = Math.max(0.5, Math.min(5, Number(document.getElementById(`sisu-peso-${a}`)?.value || 1)));
    notas[a] = n;
    pesos[a] = p;
    somaPesos += p;
    somaPond += n * p;
  });
  const media = somaPesos > 0 ? somaPond / somaPesos : 0;
  const corte = Math.max(0, Math.min(1000, Number(document.getElementById("sisu-nota-corte")?.value || 740)));
  const delta = media - corte;
  const badge = document.getElementById("sisu-badge-media");
  if (badge) {
    badge.textContent = `Média: ${media.toFixed(2)} (${delta >= 0 ? "+" : ""}${delta.toFixed(2)})`;
  }
  const box = document.getElementById("sisu-resultado-box");
  if (box) {
    const alavancas = areas
      .map((a) => ({
        area: a,
        rotulo: rotulos[a],
        ganho: somaPesos > 0 ? (10 * pesos[a]) / somaPesos : 0,
      }))
      .sort((x, y) => y.ganho - x.ganho);
    const topTxt = alavancas
      .slice(0, 3)
      .map((x) => `${x.rotulo} (+${x.ganho.toFixed(2)} pts/10)`)
      .join(" · ");
    box.innerHTML = `
      <strong>Média Ponderada SiSU: ${media.toFixed(2)}</strong> (Corte ref.: ${corte.toFixed(1)} · Delta: ${delta >= 0 ? "+" : ""}${delta.toFixed(2)})<br />
      <span>Maiores alavancas por +10 pts: ${escaparHTML(topTxt)}</span>
    `;
  }
  return { notas, pesos, nota_corte_ref: corte };
}

function configurarEventosCalibradorSisu() {
  const presets = {
    padrao_eng_civil: { matematica: 3, natureza: 3, redacao: 2, linguagens: 1, humanas: 1 },
    foco_exatas_pesado: { matematica: 4, natureza: 3, redacao: 2, linguagens: 1, humanas: 1 },
    pesos_iguais: { matematica: 1, natureza: 1, redacao: 1, linguagens: 1, humanas: 1 },
  };
  const areas = ["matematica", "natureza", "redacao", "linguagens", "humanas"];
  const presetEl = document.getElementById("sisu-preset-pesos");
  if (presetEl) {
    presetEl.addEventListener("change", () => {
      const pMap = presets[presetEl.value];
      if (pMap) {
        areas.forEach((a) => {
          const pEl = document.getElementById(`sisu-peso-${a}`);
          if (pEl) pEl.value = String(pMap[a]);
        });
      }
      atualizarPreviaCalibradorSisu();
    });
  }
  document.getElementById("sisu-nota-corte")?.addEventListener("input", atualizarPreviaCalibradorSisu);
  areas.forEach((a) => {
    document.getElementById(`sisu-nota-${a}`)?.addEventListener("input", atualizarPreviaCalibradorSisu);
    document.getElementById(`sisu-peso-${a}`)?.addEventListener("input", () => {
      if (presetEl) presetEl.value = "customizado";
      atualizarPreviaCalibradorSisu();
    });
  });

  const btnSalvar = document.getElementById("btn-salvar-sisu");
  if (btnSalvar) {
    btnSalvar.addEventListener("click", async () => {
      const dados = atualizarPreviaCalibradorSisu();
      const preset = presetEl ? presetEl.value : "padrao_eng_civil";
      btnSalvar.disabled = true;
      try {
        const resp = await chamarAPI("/api/configuracoes", {
          method: "POST",
          body: JSON.stringify({
            calibrador_sisu: {
              preset,
              notas: dados.notas,
              pesos: dados.pesos,
              nota_corte_ref: dados.nota_corte_ref,
            },
          }),
        });
        estado.calibrador_sisu = resp.calibrador_sisu || estado.calibrador_sisu;
        renderizarCalibradorSisu();
        mostrarToast("Simulação SiSU salva com sucesso.");
      } catch (err) {
        mostrarToast(`Erro ao salvar SiSU: ${err.message}`, "erro");
      } finally {
        btnSalvar.disabled = false;
      }
    });
  }
}

function renderizarDisciplinas() {
  const grid = document.getElementById("grid-disciplinas");
  if (!grid) return;

  const escopo = estado.filtroEscopoGrade || "todas";
  const statusFiltro = estado.filtroStatusGrade || "todos";
  const pAtivo = String(estado.periodoAtivo || "P5").trim().toUpperCase();
  const pInsp = String(estado.periodoInspecionado || "P5").trim().toUpperCase();

  const filtradas = (estado.disciplinas || []).filter((d) => {
    const pCod = String(d.periodo_codigo || inferirCodigoPeriodoUI(d.semestre)).trim().toUpperCase();
    const st = String(d.status_grade || "cursando").trim().toLowerCase();
    if (escopo === "ativo" && pAtivo !== "TODOS" && pCod !== pAtivo) return false;
    if (escopo === "selecionado" && pCod !== pInsp) return false;
    if (statusFiltro !== "todos" && st !== statusFiltro) return false;
    return true;
  });

  const resumoFiltro = document.getElementById("filtro-grade-resumo");
  if (resumoFiltro) {
    const total = (estado.disciplinas || []).length;
    resumoFiltro.textContent = `Mostrando ${filtradas.length} de ${total} ${total === 1 ? "matéria" : "matérias"}`;
  }

  if (filtradas.length === 0) {
    const alvoSug = escopo === "selecionado" ? pInsp : PERIODOS_CODIGOS_ORDEM.includes(pAtivo) ? pAtivo : pInsp;
    grid.innerHTML = `
      <div class="surface-card subjects-empty-state">
        <h3 class="card-title">Nenhuma matéria cadastrada neste filtro</h3>
        <p class="section-meta">
          Você pode carregar as disciplinas DCN recomendadas de ${escaparHTML(obterMetaRotuloPeriodo(alvoSug).medio)} ou voltar a exibir todas as matérias da sua grade.
        </p>
        <div class="subjects-empty-actions">
          <button type="button" class="btn-primary" data-carregar-periodo-vazio="${escaparHTML(alvoSug)}">
            Carregar Matérias de ${escaparHTML(alvoSug)}
          </button>
          <button type="button" class="btn-subtle" data-reset-filtro-grade="1">
            Mostrar Todas da Minha Grade
          </button>
        </div>
      </div>
    `;
    return;
  }

  const mapaPrisma = (estado.perfilPrisma && estado.perfilPrisma.por_disciplina) || {};

  grid.innerHTML = filtradas
    .map((d) => {
      const pd = mapaPrisma[String(d.id)] || { input: 0, elaboracao: 0, saida: 0, conexoes_fet: 0 };
      const pCod = String(d.periodo_codigo || inferirCodigoPeriodoUI(d.semestre)).trim().toUpperCase();
      const stAtual = String(d.status_grade || "cursando").trim().toLowerCase();
      const prereqs = Array.isArray(d.prerequisitos) ? d.prerequisitos : [];
      const prereqsHtml = prereqs.length
        ? `<span class="subject-prereq-title">Pré-req:</span>` +
          prereqs.map((pre) => `<span class="subject-prereq-chip">${escaparHTML(pre)}</span>`).join("")
        : `<span class="subject-prereq-base">Base inicial · Sem pré-requisitos</span>`;

      const ehDestacadaPrereq =
        Boolean(estado.prereqDestacadoNome) &&
        normalizarNomeDisciplinaUI(d.nome) === normalizarNomeDisciplinaUI(estado.prereqDestacadoNome);

      return `
        <div class="subject-card${ehDestacadaPrereq ? " is-prereq-highlighted" : ""}" data-disc-nome="${escaparHTML(d.nome)}">
          <div>
            <div class="subject-card-top-row">
              <div class="subject-card-header">
                <span class="subject-dot" style="background: ${escaparHTML(d.cor || "#0071e3")};"></span>
                <span class="subject-periodo-tag">${escaparHTML(pCod)}</span>
                <span>${escaparHTML(d.semestre)}</span>
                <span class="meta-dot">·</span>
                <span>${escaparHTML(d.eixo)}</span>
              </div>
              <div class="task-row-actions">
                <button
                  type="button"
                  class="btn-ghost-sm"
                  data-edit-disc-id="${d.id}"
                  title="Editar matéria"
                >Editar</button>
                <button
                  type="button"
                  class="btn-delete-subject"
                  data-delete-disc-id="${d.id}"
                  data-delete-disc-nome="${escaparHTML(d.nome)}"
                  aria-label="Excluir matéria ${escaparHTML(d.nome)}"
                  title="Excluir matéria"
                >
                  ${SVG_TRASH}
                  <span>Excluir</span>
                </button>
              </div>
            </div>
            <h3 class="subject-card-name">${escaparHTML(d.nome)}</h3>
            <p class="subject-card-stats">
              ${Number(d.horas_estudadas).toFixed(1)}h estudadas · ${d.tarefas_concluidas}/${d.total_tarefas} tarefas · ${d.total_resumos} ${d.total_resumos === 1 ? "estudo" : "estudos"}
            </p>
            ${
              d.professor_nome || d.professor_email
                ? `<p class="subject-card-prof">Docente: ${escaparHTML([d.professor_nome, d.professor_email].filter(Boolean).join(" · "))}${
                    !d.professor_email
                      ? ` · <button type="button" class="btn-link-inline" data-edit-disc-id="${d.id}">Cadastrar e-mail</button>`
                      : ""
                  }</p>`
                : `<p class="subject-card-prof"><button type="button" class="btn-link-inline" data-edit-disc-id="${d.id}">Cadastrar docente / e-mail</button></p>`
            }
            <div class="subject-status-row">
              <span class="subject-status-label">Status na grade</span>
              <select
                class="subject-status-select"
                data-disc-status-id="${d.id}"
                aria-label="Alterar status na grade de ${escaparHTML(d.nome)}"
              >
                <option value="cursando" ${stAtual === "cursando" ? "selected" : ""}>Cursando</option>
                <option value="concluida" ${stAtual === "concluida" ? "selected" : ""}>Concluída</option>
                <option value="planejada" ${stAtual === "planejada" ? "selected" : ""}>Planejada</option>
              </select>
            </div>
            <div class="subject-prereqs-wrap">
              ${prereqsHtml}
            </div>
          </div>

          <div class="subject-card-split">
            <div class="bicolor-bar">
              <div class="bicolor-teoria" style="width: ${d.pct_teoria}%"></div>
              <div class="bicolor-calculo" style="width: ${d.pct_calculo}%"></div>
            </div>
            <div class="bicolor-legend">
              <span>Teoria ${d.pct_teoria}%</span>
              <span>Cálculo ${d.pct_calculo}%</span>
            </div>
          </div>

          <div class="subject-prisma-mini">
            <div class="subject-prisma-row">
              <span>Termômetro PRISMA</span>
              <span>${pd.conexoes_fet || 0} conexão(ões) FET</span>
            </div>
            <div class="subject-prisma-bars">
              <span class="subject-prisma-chip">I: ${pd.input || 0}%</span>
              <span class="subject-prisma-chip">E: ${pd.elaboracao || 0}%</span>
              <span class="subject-prisma-chip">O: ${pd.saida || 0}%</span>
            </div>
            <div class="subject-prisma-actions">
              <button type="button" class="btn-subtle btn-sm" data-estudar-disc-id="${d.id}">
                Iniciar Estudo PRISMA
              </button>
              <button type="button" class="btn-subtle btn-sm btn-icon-label" data-action="ponte-humana-materia" data-id="${d.id}">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
                <span>Dúvida ao Professor</span>
              </button>
              <button type="button" class="btn-subtle btn-sm btn-icon-label" data-action="prompt-ia-materia" data-id="${d.id}">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <rect x="4" y="8" width="16" height="12" rx="2" />
                  <path d="M12 4v4" />
                  <circle cx="9" cy="14" r="1" />
                  <circle cx="15" cy="14" r="1" />
                </svg>
                <span>Prompt IA</span>
              </button>
            </div>
          </div>
        </div>
      `;
    })
    .join("");
}

async function removerDisciplina(id, nome) {
  if (estado.disciplinas.length <= 1) {
    mostrarToast("Mantenha ao menos uma matéria cadastrada.");
    return;
  }
  const disc = estado.disciplinas.find((d) => d.id === id);
  const qtdTarefas = disc ? Number(disc.total_tarefas) || 0 : 0;
  const ok = await solicitarConfirmacaoExclusao({
    titulo: "Excluir matéria da grade?",
    alvo: nome,
    aviso:
      qtdTarefas > 0
        ? `Atenção: ${qtdTarefas} ${qtdTarefas === 1 ? "tarefa vinculada" : "tarefas vinculadas"} no cronograma também serão apagadas. Seus estudos salvos na Biblioteca serão preservados.`
        : "A matéria será removida da sua grade. Seus estudos salvos na Biblioteca serão preservados.",
    rotuloBotao: "Excluir matéria",
  });
  if (!ok) return;
  try {
    await chamarAPI("/api/disciplinas/excluir", {
      method: "POST",
      body: JSON.stringify({ id }),
    });
    await carregarEstado();
    mostrarToast(`Matéria "${nome}" removida.`);
  } catch (e) {
    mostrarToast(e.message);
  }
}

// ============================================================================
// MODO FÉRIAS (YOUTUBE & LEITURAS • CONTA CONFIGURADA PÓS-LOGIN)
// ============================================================================

function abrirYouTubeEstudo(query) {
  const paramConta = estado.emailAluno
    ? `&authuser=${encodeURIComponent(estado.emailAluno)}`
    : "";
  const url =
    `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}${paramConta}`;
  window.open(url, "_blank", "noopener,noreferrer");
}

function agendarItemFeriasGoogle(titulo, materia, motivo) {
  const textoEvento = `[Férias Eng. Civil] ${titulo}`;
  const contaLinha = estado.emailAluno ? `\nConta: ${estado.emailAluno}` : "";
  const detalhes = `Matéria: ${materia}\nPor que vale a pena: ${motivo}${contaLinha}`;
  const paramConta = estado.emailAluno
    ? `&authuser=${encodeURIComponent(estado.emailAluno)}`
    : "";
  const urlCal =
    `https://calendar.google.com/calendar/render?action=TEMPLATE` +
    `${paramConta}` +
    `&text=${encodeURIComponent(textoEvento)}` +
    `&details=${encodeURIComponent(detalhes)}`;
  window.open(urlCal, "_blank", "noopener,noreferrer");
}

function obterListaFeriasBasePorCicloUI() {
  const cicloSel = estado.feriasCicloAtivo || "semana";
  if (cicloSel === "semana") {
    return estado.ferias || [];
  }
  const fonteCompleta =
    Array.isArray(estado.feriasTodosCiclos) && estado.feriasTodosCiclos.length
      ? estado.feriasTodosCiclos
      : estado.ferias || [];
  return fonteCompleta.filter(
    (item) => String(item.ciclo_jornada || "profissionalizante") === cicloSel
  );
}

function obterItemFeriasPorIdUI(idF) {
  const alvo = Number(idF);
  const completo = Array.isArray(estado.feriasTodosCiclos) ? estado.feriasTodosCiclos : [];
  return (
    completo.find((f) => Number(f.id) === alvo) ||
    (estado.ferias || []).find((f) => Number(f.id) === alvo) ||
    null
  );
}

async function enviarRoteiroFeriasEmail() {
  let destino = estado.emailAluno;
  if (!destino) {
    destino = await configurarEmailAluno();
  }
  const baseAtual = obterListaFeriasBasePorCicloUI();
  const pendentes = baseAtual.filter((i) => i.concluido === 0);
  const lista = (pendentes.length ? pendentes : baseAtual).slice(0, 8);
  const rotuloEtapa = obterRotuloEtapaAtivaUI();
  const linhas = [
    `Roteiro Leve de Férias — Engenharia Civil · ${rotuloEtapa} (15 a 25 min/dia)`,
    ...(destino ? [`Conta conectada: ${destino}`] : []),
    "",
  ];
  lista.forEach((item, idx) => {
    linhas.push(`${idx + 1}. [${item.tipo} · ${item.duracao}] ${item.titulo}`);
    linhas.push(`   Matéria: ${item.materia} (${item.canal_ou_autor})`);
    linhas.push(`   YouTube: https://www.youtube.com/results?search_query=${encodeURIComponent(item.busca_url)}`);
    linhas.push("");
  });

  const assunto = `[Prancheta Civil] Meu Roteiro Leve de Férias — ${rotuloEtapa}`;
  const urlMail =
    `mailto:${encodeURIComponent(destino || "")}` +
    `?subject=${encodeURIComponent(assunto)}` +
    `&body=${encodeURIComponent(linhas.join("\n").slice(0, 1850))}`;
  window.location.href = urlMail;
}

async function alternarItemFeriasUI(id) {
  try {
    const resp = await chamarAPI("/api/ferias/alternar", {
      method: "POST",
      body: JSON.stringify({ id }),
    });
    if (resp && resp.item) {
      sincronizarItemFeriasCacheUI(resp.item);
    }
    await carregarEstado();
  } catch (e) {
    mostrarToast(e.message);
  }
}

function renderizarFerias() {
  const grid = document.getElementById("grid-ferias");
  if (!grid) return;

  const cicloSel = estado.feriasCicloAtivo || "semana";
  const cicloDoAluno = mapearPeriodoParaCicloUI(estado.periodoAtivo);
  const barCiclosFerias = document.getElementById("ferias-ciclos-bar");
  const opcoesCicloFerias = [
    { id: "semana", rotulo: "Curadoria da Semana" },
    { id: "ingresso", rotulo: "Ingresso · P0" },
    { id: "basico", rotulo: "Ciclo Básico · P1–P4" },
    { id: "profissionalizante", rotulo: "Profissionalizante · P5–P7" },
    { id: "avancado", rotulo: "Avançado & Obra · P8–P10" },
  ];
  if (barCiclosFerias) {
    barCiclosFerias.innerHTML = opcoesCicloFerias
      .map((op) => {
        const ehAtivo = cicloSel === op.id;
        const ehEtapaAluno = op.id === cicloDoAluno;
        const tagEtapa = ehEtapaAluno
          ? `<span class="glossario-chip-etapa-tag">Sua etapa</span>`
          : "";
        return `
          <button
            type="button"
            class="glossario-chip ciclo-filter-chip ${ehAtivo ? "active" : ""} ${ehEtapaAluno ? "ciclo-recomendado" : ""}"
            data-ferias-ciclo="${escaparHTML(op.id)}"
            aria-pressed="${ehAtivo ? "true" : "false"}"
          ><span>${escaparHTML(op.rotulo)}</span>${tagEtapa}</button>
        `;
      })
      .join("");
  }

  const listaBase = obterListaFeriasBasePorCicloUI();
  const filtroTipo = (document.getElementById("filtro-tipo-ferias") || {}).value || "todos";
  const vistos = listaBase.filter((f) => f.concluido === 1).length;
  const sumEl = document.getElementById("ferias-summary-line");
  if (sumEl) {
    const meta = estado.feriasMeta || {};
    let cicloTxt = "Renova toda segunda-feira";
    if (cicloSel !== "semana") {
      const rotC = (MAPA_ROTULOS_CICLOS_UI[cicloSel] || {}).rotulo || cicloSel;
      cicloTxt = `Trilha filtrada: ${escaparHTML(rotC)}`;
    } else if (meta.ciclo_atual) {
      cicloTxt = `Ciclo ${meta.ciclo_atual}/${meta.total_ciclos} (${escaparHTML(meta.tema_semana || "")}) · Renova toda segunda`;
    }
    const contaTxt = estado.emailAluno
      ? ` · Conta: <strong>${escaparHTML(estado.emailAluno)}</strong>`
      : "";
    sumEl.innerHTML = `${vistos} de ${listaBase.length} vistos · ${cicloTxt}${contaTxt}`;
  }

  const filtrados = listaBase.filter((item) => {
    if (filtroTipo !== "todos" && item.tipo !== filtroTipo) return false;
    return true;
  });

  if (!filtrados.length) {
    grid.innerHTML = `<div class="surface-card"><p class="pane-meta">Nenhuma recomendação encontrada para esta combinação de ciclo e formato.</p></div>`;
    return;
  }

  const rotuloEtapaAtiva = obterRotuloEtapaAtivaUI();
  grid.innerHTML = filtrados
    .map((item) => {
      const ehVideo = item.tipo === "Vídeo YouTube";
      const labelAcao = ehVideo ? "Assistir no YouTube" : "Ver referência";

      const lenteTxt = item.lente_prisma || `Enquanto explora '${item.titulo}', observe qual princípio físico governa o comportamento na obra.`;
      const seloMediado = item.mediado ? `<span class="micro-tag micro-tag-accent">Mediado ✓</span>` : "";
      const cidItem = String(item.ciclo_jornada || "profissionalizante");
      const seloCiclo = `<span class="micro-tag">${escaparHTML((MAPA_ROTULOS_CICLOS_UI[cidItem] || {}).curto || cidItem)}</span>`;

      return `
        <article class="ferias-card ${item.concluido === 1 ? "done" : ""}">
          <div>
            <div class="ferias-top">
              <span class="library-card-subject">${escaparHTML(item.materia)}</span>
              <div class="library-card-badges">
                ${seloMediado}
                ${seloCiclo}
                <span class="micro-tag ${ehVideo ? "micro-tag-accent" : ""}">${escaparHTML(item.tipo)}</span>
                <span class="micro-tag">${escaparHTML(item.duracao)}</span>
              </div>
            </div>
            <h3 class="ferias-title">${escaparHTML(item.titulo)}</h3>
            <div class="ferias-author">${escaparHTML(item.canal_ou_autor)}</div>
            <p class="ferias-why">${escaparHTML(item.motivo_ferias)}</p>
            <div class="ferias-lente-box">
              <strong>Lente Intencional (Input):</strong> ${escaparHTML(lenteTxt)}
            </div>
          </div>

          <div class="ferias-actions">
            <label class="ferias-check-label">
              <input
                type="checkbox"
                class="reminder-check"
                ${item.concluido === 1 ? "checked" : ""}
                data-toggle-ferias="${item.id}"
              />
              <span>Já vi</span>
            </label>

            <div class="ferias-actions-btns">
              <button type="button" class="btn-subtle" data-mediar-ferias-toggle="${item.id}">
                Concluir c/ PRISMA
              </button>
              <button
                type="button"
                class="btn-subtle"
                data-agendar-ferias="${item.id}"
                title="Agendar 20 min no Google Calendar"
              >
                Agendar
              </button>
              <button
                type="button"
                class="btn-primary"
                data-abrir-yt="${item.id}"
              >
                ${labelAcao}
              </button>
            </div>
          </div>

          <div id="ferias-mediacao-${item.id}" class="ferias-mediacao-box hidden">
            <textarea
              id="ferias-refl-${item.id}"
              rows="2"
              placeholder="Em 1 frase causal: por que o fenômeno visto explica a obra e onde ele reaparece em ${escaparHTML(rotuloEtapaAtiva)}?"
            >${escaparHTML(item.reflexao_prisma || "")}</textarea>
            <div class="ferias-mediacao-actions">
              <label class="ferias-check-label">
                <input type="checkbox" id="ferias-salvar-bib-${item.id}" />
                <span>Salvar na Biblioteca</span>
              </label>
              <button type="button" class="btn-primary btn-sm" data-mediar-ferias-enviar="${item.id}">
                Validar &amp; Concluir
              </button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

// ============================================================================
// EXEMPLOS DE 1 CLIQUE (ABREM DIRETO NO MODO LEITURA & PRÁTICA)
// ============================================================================

async function executarExemploDocumento(nomeArquivo, tituloPadrao, termoDisciplina, btnEl) {
  // FURO-17: se já existe na Biblioteca, abre imediatamente sem duplicar registros
  const jaExiste = estado.resumos.find((r) => r.titulo === tituloPadrao);
  if (jaExiste) {
    exibirEstudioMediado(jaExiste);
    mostrarToast("Exemplo já presente na Biblioteca — aberto sem duplicar.");
    return;
  }

  const txtOriginal = btnEl.textContent;
  btnEl.disabled = true;
  btnEl.textContent = "Abrindo...";
  try {
    limparArquivoSelecionado();
    const dados = await chamarAPI(`/api/exemplo-texto/${nomeArquivo}`);
    const disc =
      estado.disciplinas.find((d) => d.nome.toLowerCase().includes(termoDisciplina)) ||
      estado.disciplinas[0];

    const resp = await chamarAPI("/api/antipdf/processar", {
      method: "POST",
      body: JSON.stringify({
        disciplina_id: disc ? disc.id : null,
        titulo: tituloPadrao,
        texto: dados.texto,
        arquivo_nome: "",
        arquivo_base64: "",
        flag_prova: false,
      }),
    });

    await carregarEstado();
    exibirEstudioMediado(resp.resumo);
  } catch (e) {
    mostrarToast(e.message);
  } finally {
    btnEl.disabled = false;
    btnEl.textContent = txtOriginal;
  }
}

// ============================================================================
// INICIALIZAÇÃO DE EVENTOS
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  inicializarTema();
  atualizarVisorTimer();

  document.getElementById("btn-toggle-theme").addEventListener("click", (ev) => {
    ev.stopPropagation();
    alternarPopoverTema(ev.currentTarget);
  });

  window.addEventListener("resize", () => {
    if (_gatilhoPopoverTemaAtivo) {
      posicionarPopoverTema(_gatilhoPopoverTemaAtivo);
    }
  });

  document.getElementById("btn-timer-play").addEventListener("click", alternarPlayTimer);
  document.getElementById("btn-timer-fase").addEventListener("click", alternarFaseTimer);

  // Prazo padrão (+5 dias)
  const dataPadrao = new Date();
  dataPadrao.setDate(dataPadrao.getDate() + 5);
  document.getElementById("tarefa-prazo").value = dataPadrao.toISOString().split("T")[0];

  // Segmented Control Principal (Topo)
  document.querySelectorAll(".topbar .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.dataset.tab === "tab-antipdf" && estado.resumoAtivo) {
        exibirEstudioMediado(estado.resumoAtivo, { preservarEtapa: true });
      } else {
        ativarAbaPrincipal(btn.dataset.tab);
      }
    });
  });

  // Segmented Control Didático de 3 Passos
  document.querySelectorAll(".step-btn").forEach((btn) => {
    btn.addEventListener("click", () => irParaEtapaEstudio(Number(btn.dataset.step)));
  });

  // Mostrar / Ocultar Original no Modo Leitura (Desktop + Faixa Mobile <= 900px)
  document.getElementById("btn-toggle-fonte-split").addEventListener("click", () => {
    estado.fonteSplitVisivel = !estado.fonteSplitVisivel;
    atualizarBotaoSplitOriginal();
  });
  const btnMobFonte = document.getElementById("btn-mobile-toggle-fonte");
  if (btnMobFonte) {
    btnMobFonte.addEventListener("click", () => {
      estado.fonteMobileExpandida = !estado.fonteMobileExpandida;
      if (estado.fonteMobileExpandida && !estado.fonteSplitVisivel) {
        estado.fonteSplitVisivel = true;
      }
      atualizarBotaoSplitOriginal();
    });
  }
  const btnFecharThemePop = document.getElementById("btn-fechar-theme-popover");
  if (btnFecharThemePop) {
    btnFecharThemePop.addEventListener("click", fecharPopoverTema);
  }
  const selPropChange = document.getElementById("prisma-intencao-proposito");
  if (selPropChange) {
    selPropChange.addEventListener("change", () => {
      const ehRed =
        selPropChange.value === "redacao_enem" ||
        Boolean(estado.resumoAtivo && (estado.resumoAtivo.trilha_prisma || {}).modo_redacao_enem);
      aplicarRotulosContextuaisEstudio(ehRed);
    });
  }

  // Voltar para Biblioteca
  document.getElementById("btn-nova-ingestao").addEventListener("click", () => abrirFormularioNovaIngestao("biblioteca"));

  // Controles de Prática (Fase 3 PRISMA — Freio Real, Escada de 3 Pistas e Auto-Save)
  const inpQuizRasc = document.getElementById("quiz-rascunho-input");
  if (inpQuizRasc) {
    inpQuizRasc.addEventListener("input", () => {
      atualizarBarraAlternativasAntiChuteUI();
      agendarAutoSavePrisma("estacao_rascunho", inpQuizRasc.value, {
        estacao_idx: estado.quizIndice,
        checks_pre_saida: obterChecksPreSaidaUI(),
        nivel_pista_usado: estado.quizPistaNivel,
      });
    });
  }
  document.querySelectorAll(".pre-check-box").forEach((chk) => {
    chk.addEventListener("change", () => {
      atualizarBarraAlternativasAntiChuteUI();
    });
  });
  document.querySelectorAll(".pre-check-box").forEach((chk) => {
    chk.addEventListener("change", () => {
      agendarAutoSavePrisma("estacao_rascunho", (inpQuizRasc && inpQuizRasc.value) || "", {
        estacao_idx: estado.quizIndice,
        checks_pre_saida: obterChecksPreSaidaUI(),
        nivel_pista_usado: estado.quizPistaNivel,
      });
    });
  });

  document.getElementById("btn-pedir-pista").addEventListener("click", () => {
    const meta = obterEstacaoAtualMeta();
    if (!meta) return;
    const pistas = meta.pistas_socraticas || [];
    if (estado.quizPistaNivel < 3) {
      estado.quizPistaNivel++;
      agendarAutoSavePrisma("estacao_pista", estado.quizPistaNivel, {
        estacao_idx: estado.quizIndice,
        nivel_pista_usado: estado.quizPistaNivel,
      });
    }
    const btnP = document.getElementById("btn-pedir-pista");
    if (btnP) btnP.textContent = `Pedir Pergunta-Pista (${estado.quizPistaNivel}/3)`;
    const box = document.getElementById("quiz-pista-box");
    const exibidas = pistas.slice(0, estado.quizPistaNivel);
    box.innerHTML =
      `<span class="note-eyebrow">Escada Maiêutica (${estado.quizPistaNivel}/3 — guia sem destravar resposta)</span>` +
      exibidas.map((p) => `<p style="margin:6px 0 0;">${escaparHTML(p)}</p>`).join("");
    box.classList.remove("hidden");
  });

  document.getElementById("btn-revelar-gabarito").addEventListener("click", verificarFreioERevelarEstacao);

  const btnConcRem = document.getElementById("btn-concluir-remediacao");
  if (btnConcRem) {
    btnConcRem.addEventListener("click", async () => {
      const remTxt = (document.getElementById("ato-remediacao-input").value || "").trim();
      await submeterAvaliacaoEstacaoPrisma(50, estado.ultimaFaseGargalo || "elaboracao", remTxt);
    });
  }

  document.getElementById("btn-quiz-ant").addEventListener("click", async () => {
    if (!estado.resumoAtivo) return;
    await garantirSalvamentoPendente();
    estado.quizIndice = (estado.quizIndice - 1 + 3) % 3;
    renderizarQuestaoAtualQuiz();
  });
  document.getElementById("btn-quiz-prox").addEventListener("click", async () => {
    if (!estado.resumoAtivo) return;
    await garantirSalvamentoPendente();
    estado.quizIndice = (estado.quizIndice + 1) % 3;
    renderizarQuestaoAtualQuiz();
  });

  // Sessão de Foco
  document.getElementById("calc-disciplina").addEventListener("change", renderizarCalculadoraSessao);
  document.getElementById("calc-minutos").addEventListener("input", renderizarCalculadoraSessao);

  document.getElementById("btn-enviar-timer").addEventListener("click", () => {
    estado.timer.fase = "teoria";
    estado.timer.segundosRestantes = Math.max(1, estado.timer.minTeoriaPlan) * 60;
    atualizarVisorTimer();
    mostrarToast(
      `Timer ajustado: ${estado.timer.minTeoriaPlan}m Teoria · ${estado.timer.minCalculoPlan}m Cálculo.`
    );
  });

  document.getElementById("btn-registrar-sessao").addEventListener("click", async () => {
    const discId = document.getElementById("calc-disciplina").value;
    const minutos = Number(document.getElementById("calc-minutos").value) || 60;
    try {
      await chamarAPI("/api/disciplinas/horas", {
        method: "POST",
        body: JSON.stringify({ disciplina_id: Number(discId), minutos }),
      });
      await carregarEstado();
      mostrarToast(`${minutos} minutos registrados.`);
    } catch (e) {
      mostrarToast(e.message);
    }
  });

  // Cronograma: Filtros & Nova Tarefa
  document.getElementById("filtro-disciplina-tarefas").addEventListener("change", renderizarTarefas);
  document.getElementById("filtro-status-tarefas").addEventListener("change", renderizarTarefas);

  document.getElementById("form-nova-tarefa").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      await chamarAPI("/api/tarefas", {
        method: "POST",
        body: JSON.stringify({
          disciplina_id: Number(document.getElementById("tarefa-disciplina").value),
          titulo: document.getElementById("tarefa-titulo").value,
          tipo: document.getElementById("tarefa-tipo").value,
          prazo: document.getElementById("tarefa-prazo").value,
          prioridade: document.getElementById("tarefa-prioridade").value,
          tempo_estimado_min: Number(document.getElementById("tarefa-tempo").value),
        }),
      });
      document.getElementById("tarefa-titulo").value = "";
      await carregarEstado();
      mostrarToast("Tarefa adicionada ao cronograma.");
    } catch (e) {
      mostrarToast(e.message);
    }
  });

  // Matérias: Slider & Nova Matéria
  const sliderDisc = document.getElementById("disc-pct-teoria");
  sliderDisc.addEventListener("input", () => {
    const t = Number(sliderDisc.value);
    document.getElementById("label-split-disc").textContent = `${t}% Teoria · ${100 - t}% Cálculo`;
  });

  document.getElementById("form-nova-disciplina").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      const semVal = document.getElementById("disc-semestre").value;
      const stEl = document.getElementById("disc-status-grade");
      const inpProfNome = document.getElementById("disc-professor-nome");
      const inpProfEmail = document.getElementById("disc-professor-email");
      await chamarAPI("/api/disciplinas", {
        method: "POST",
        body: JSON.stringify({
          nome: document.getElementById("disc-nome").value,
          semestre: semVal,
          periodo_codigo: inferirCodigoPeriodoUI(semVal),
          status_grade: stEl ? stEl.value : "cursando",
          eixo: document.getElementById("disc-eixo").value,
          pct_teoria: Number(sliderDisc.value),
          cor: document.getElementById("disc-cor").value,
          professor_nome: inpProfNome ? inpProfNome.value : "",
          professor_email: inpProfEmail ? inpProfEmail.value : "",
        }),
      });
      document.getElementById("disc-nome").value = "";
      if (inpProfNome) inpProfNome.value = "";
      if (inpProfEmail) inpProfEmail.value = "";
      await carregarEstado();
      mostrarToast("Matéria adicionada.");
    } catch (e) {
      mostrarToast(e.message);
    }
  });

  // Captura Unificada: Input, Drag & Drop e Paste (Cmd+V)
  const inputArq = document.getElementById("antipdf-arquivo");
  const dropzone = document.getElementById("dropzone");

  inputArq.addEventListener("change", () => {
    if (inputArq.files && inputArq.files[0]) selecionarArquivoUpload(inputArq.files[0]);
  });

  dropzone.addEventListener("dragover", (ev) => {
    ev.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (ev) => {
    ev.preventDefault();
    dropzone.classList.remove("dragover");
    if (ev.dataTransfer.files && ev.dataTransfer.files[0]) {
      selecionarArquivoUpload(ev.dataTransfer.files[0]);
    }
  });

  document.addEventListener("paste", (ev) => {
    const items = (ev.clipboardData || {}).items || [];
    for (const item of items) {
      if (item.type && item.type.startsWith("image/")) {
        const blob = item.getAsFile();
        const nomeColado = `captura_lousa_${Date.now()}.png`;
        const arq = new File([blob], nomeColado, { type: blob.type });
        abrirFormularioNovaIngestao();
        selecionarArquivoUpload(arq);
        mostrarToast("Captura colada. Clique em Transformar em Estudo.");
        break;
      }
    }
  });

  document.getElementById("btn-limpar-arquivo").addEventListener("click", (ev) => {
    ev.stopPropagation();
    limparArquivoSelecionado();
  });

  // Exemplos de 1 Clique (FURO-17: não duplica exemplo de lousa no buffer FIFO da VM)
  document.getElementById("btn-exemplo-lousa").addEventListener("click", async () => {
    const tituloLousa = "Lousa Aula 07: Perfil Estratificado & Nível d'Água (Terzaghi)";
    const jaExiste = estado.resumos.find((r) => r.titulo === tituloLousa);
    if (jaExiste) {
      exibirEstudioMediado(jaExiste);
      mostrarToast("Lousa de exemplo já está na Biblioteca — aberta sem duplicar foto.");
      return;
    }
    const btn = document.getElementById("btn-exemplo-lousa");
    const txtOrig = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Lendo lousa...";
    try {
      const solos = estado.disciplinas.find((d) => d.nome.toLowerCase().includes("solos"));
      const resp = await chamarAPI("/api/antipdf/exemplo-lousa", {
        method: "POST",
        body: JSON.stringify({
          disciplina_id: solos ? solos.id : null,
          titulo: tituloLousa,
        }),
      });
      await carregarEstado();
      exibirEstudioMediado(resp.resumo);
    } catch (e) {
      mostrarToast(e.message);
    } finally {
      btn.disabled = false;
      btn.textContent = txtOrig;
    }
  });

  document.getElementById("btn-exemplo-pdf").addEventListener("click", (ev) => {
    executarExemploDocumento(
      "aula_mecanica_solos_tensoes.pdf",
      "Tensões Efetivas (Terzaghi) e Critério de Mohr-Coulomb",
      "solos",
      ev.currentTarget
    );
  });

  document.getElementById("btn-exemplo-txt").addEventListener("click", (ev) => {
    executarExemploDocumento(
      "apostila_resmat2_flexao_flambagem.txt",
      "Flexão Normal, Cisalhamento e Flambagem de Pilares (Euler)",
      "resistência",
      ev.currentTarget
    );
  });

  const btnP0Vest = document.getElementById("btn-exemplo-p0-vestibular");
  if (btnP0Vest) {
    btnP0Vest.addEventListener("click", (ev) => {
      executarExemploDocumento(
        "p0_vestibular",
        "Simulado P0 Vestibular · Lei de Stevin & Empuxo",
        "física",
        ev.currentTarget
      );
    });
  }

  configurarEventosCalibradorSisu();

  // Submissão Principal: Transformar em Estudo
  document.getElementById("form-antipdf").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const btn = document.getElementById("btn-processar-antipdf");
    const txtOriginal = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Preparando estudo...";

    try {
      const payload = {
        disciplina_id: Number(document.getElementById("antipdf-disciplina").value),
        titulo: document.getElementById("antipdf-titulo").value,
        texto: document.getElementById("antipdf-texto").value,
        arquivo_nome: estado.arquivoSelecionado ? estado.arquivoSelecionado.nome : "",
        arquivo_base64: estado.arquivoSelecionado ? estado.arquivoSelecionado.base64 : "",
        flag_prova: document.getElementById("antipdf-flag-prova").checked,
      };

      const resp = await chamarAPI("/api/antipdf/processar", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      limparArquivoSelecionado();
      document.getElementById("antipdf-texto").value = "";
      document.getElementById("antipdf-titulo").value = "";
      document.getElementById("antipdf-flag-prova").checked = false;
      document.getElementById("details-texto-manual").open = false;

      await carregarEstado();
      exibirEstudioMediado(resp.resumo);
    } catch (e) {
      mostrarToast(e.message);
    } finally {
      btn.disabled = false;
      btn.textContent = txtOriginal;
    }
  });

  // Copiar Mapa Mental
  document.getElementById("btn-copiar-mapa").addEventListener("click", async () => {
    const mapa = document.getElementById("res-mapa-mental").textContent;
    if (!mapa) return;
    await navigator.clipboard.writeText(mapa);
    mostrarToast("Mapa copiado para a área de transferência.");
  });

  // Busca Instantânea na Biblioteca
  const inputBusca = document.getElementById("input-busca-biblioteca");
  if (inputBusca) {
    inputBusca.addEventListener("input", renderizarHistoricoResumos);
  }

  // Atalho Direto para Máquina Fotográfica (Câmera Traseira no Celular ou Webcam no Notebook)
  let streamCameraAtivo = null;
  const inputCamera = document.getElementById("antipdf-camera");
  const panelCamera = document.getElementById("camera-live-panel");
  const videoCamera = document.getElementById("camera-live-video");

  function encerrarStreamCamera() {
    if (streamCameraAtivo) {
      streamCameraAtivo.getTracks().forEach((t) => t.stop());
      streamCameraAtivo = null;
    }
    if (panelCamera) panelCamera.classList.add("hidden");
  }

  if (inputCamera) {
    inputCamera.addEventListener("change", () => {
      if (inputCamera.files && inputCamera.files[0]) {
        selecionarArquivoUpload(inputCamera.files[0]);
      }
    });
  }

  document.getElementById("btn-camera-direta").addEventListener("click", async (ev) => {
    ev.preventDefault();
    ev.stopPropagation();

    const ehMobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent || "");
    if (ehMobile && inputCamera) {
      inputCamera.click();
      return;
    }

    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      try {
        streamCameraAtivo = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: "environment" } },
          audio: false,
        });
        videoCamera.srcObject = streamCameraAtivo;
        panelCamera.classList.remove("hidden");
        return;
      } catch (_) {
        // Fallback para seletor de câmera/arquivo caso webcam esteja bloqueada
      }
    }
    if (inputCamera) inputCamera.click();
  });

  document.getElementById("btn-fechar-camera").addEventListener("click", encerrarStreamCamera);

  document.getElementById("btn-capturar-frame").addEventListener("click", () => {
    if (!videoCamera || !streamCameraAtivo) return;
    const canvas = document.getElementById("camera-live-canvas");
    canvas.width = videoCamera.videoWidth || 1280;
    canvas.height = videoCamera.videoHeight || 720;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(videoCamera, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (blob) {
        const arq = new File([blob], `foto_lousa_${Date.now()}.jpg`, { type: "image/jpeg" });
        selecionarArquivoUpload(arq);
        mostrarToast("Foto capturada pela câmera!");
      }
      encerrarStreamCamera();
    }, "image/jpeg", 0.92);
  });

  // Metodologia PRISMA: Etapa 1 (Leitura & Dados + Foco & Objetivo + Véu), Etapa 2 (Modelagem Física + Transferência), OCR Editável, Ponte com o Professor, Auto-Save, Backup Restore e Modais
  const btnFecharSignal = document.getElementById("btn-fechar-signal");
  if (btnFecharSignal) {
    btnFecharSignal.addEventListener("click", () => {
      document.getElementById("prisma-signal-banner").classList.add("hidden");
    });
  }

  const btnPrismaPill = document.getElementById("btn-prisma-pill");
  if (btnPrismaPill) {
    btnPrismaPill.addEventListener("click", () => {
      const modalGuia = document.getElementById("modal-guia-prisma");
      if (modalGuia) modalGuia.classList.remove("hidden");
    });
  }

  // Auto-save debounce em Input, Elaboração, Ponte e Anotações (FURO-18)
  const inpHipAuto = document.getElementById("res-hipotese-input");
  if (inpHipAuto) inpHipAuto.addEventListener("input", () => agendarAutoSavePrisma("resposta_input_aluno", inpHipAuto.value));
  const inpElabAuto = document.getElementById("res-elaboracao-input");
  if (inpElabAuto) inpElabAuto.addEventListener("input", () => agendarAutoSavePrisma("resposta_elaboracao_aluno", inpElabAuto.value));
  const inpPonteAuto = document.getElementById("res-ponte-input");
  if (inpPonteAuto) inpPonteAuto.addEventListener("input", () => agendarAutoSavePrisma("ponte_aluno", inpPonteAuto.value));
  const inpNotasAuto = document.getElementById("res-anotacoes-input");
  if (inpNotasAuto) inpNotasAuto.addEventListener("input", () => agendarAutoSavePrisma("anotacoes_aluno", inpNotasAuto.value));

  // Busca local na fonte original (FURO-13)
  const inpBuscaFonte = document.getElementById("input-busca-fonte");
  if (inpBuscaFonte) {
    inpBuscaFonte.addEventListener("input", () => {
      if (!estado.resumoAtivo) return;
      const ehLousaDesc = estado.resumoAtivo.tipo_fonte === "lousa" && !estado.resumoAtivo.url_imagem;
      renderizarBlocosFonteTexto(estado.resumoAtivo, ehLousaDesc, inpBuscaFonte.value);
    });
  }

  // Escada de pistas em Input e Elaboração
  const btnPistaInput = document.getElementById("btn-pista-input");
  if (btnPistaInput) {
    btnPistaInput.addEventListener("click", () => {
      if (!estado.resumoAtivo) return;
      const pistas = ((estado.resumoAtivo.trilha_prisma || {}).desafio_input || {}).pistas_socraticas || [];
      if (estado.pistaInputNivel < 3) estado.pistaInputNivel++;
      btnPistaInput.textContent = `Pergunta-pista (${estado.pistaInputNivel}/3)`;
      const box = document.getElementById("prisma-pista-input-box");
      if (box) {
        box.innerHTML =
          `<span class="note-eyebrow">Pergunta-Pista de Input (${estado.pistaInputNivel}/3)</span>` +
          pistas.slice(0, estado.pistaInputNivel).map((p) => `<p style="margin:6px 0 0;">${escaparHTML(p)}</p>`).join("");
        box.classList.remove("hidden");
      }
    });
  }

  const btnPistaElab = document.getElementById("btn-pista-elab");
  if (btnPistaElab) {
    btnPistaElab.addEventListener("click", () => {
      if (!estado.resumoAtivo) return;
      const pistas = ((estado.resumoAtivo.trilha_prisma || {}).desafio_elaboracao || {}).pistas_socraticas || [];
      if (estado.pistaElabNivel < 3) estado.pistaElabNivel++;
      btnPistaElab.textContent = `Pergunta-pista (${estado.pistaElabNivel}/3)`;
      const box = document.getElementById("prisma-pista-elab-box");
      if (box) {
        box.innerHTML =
          `<span class="note-eyebrow">Pergunta-Pista de Elaboração (${estado.pistaElabNivel}/3)</span>` +
          pistas.slice(0, estado.pistaElabNivel).map((p) => `<p style="margin:6px 0 0;">${escaparHTML(p)}</p>`).join("");
        box.classList.remove("hidden");
      }
    });
  }

  // Validar Input & Desvelar Síntese (PRISMA Fase 1)
  const btnSalvarHip = document.getElementById("btn-salvar-hipotese");
  if (btnSalvarHip) {
    btnSalvarHip.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      const val = (document.getElementById("res-hipotese-input").value || "").trim();
      const proposito = (document.getElementById("prisma-intencao-proposito").value || "").trim();
      const meta = (document.getElementById("prisma-intencao-meta").value || "").trim();
      const tempoSeg = Math.max(1, (Date.now() - estado.inicioReflexaoTs) / 1000);
      try {
        const resp = await chamarAPI("/api/prisma/interagir-fase", {
          method: "POST",
          body: JSON.stringify({
            resumo_id: estado.resumoAtivo.id,
            etapa: "input",
            intencao_proposito: proposito,
            intencao_meta: meta,
            texto_aluno: val,
            nivel_pista_usado: estado.pistaInputNivel,
            tempo_reflexao_seg: tempoSeg,
          }),
        });
        const fbP1 = document.getElementById("res-retorno-mediador-p1");
        if (fbP1) {
          fbP1.textContent = resp.aprovado_fet
            ? resp.feedback_socratico
            : `${resp.feedback_socratico} ${resp.contra_pergunta || ""}`.trim();
          fbP1.classList.remove("hidden");
        }
        if (resp.aprovado_fet) {
          estado.resumoAtivo = resp.resumo;
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          document.getElementById("res-dominio-valor").textContent = `${resp.resumo.dominio_pct}%`;
          atualizarEstadoBotoesFase();
          renderizarPainelAtoMental();
          mostrarSinaisProgresso(resp.sinais_progresso || []);
          mostrarToast("Leitura & Dados validada! Síntese desvelada e Etapa 2 liberada.");
        }
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Modo Consulta Rápida (sem crédito cognitivo — FURO-03)
  const btnConsultaRapida = document.getElementById("btn-consulta-rapida");
  if (btnConsultaRapida) {
    btnConsultaRapida.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      try {
        const resp = await chamarAPI("/api/prisma/interagir-fase", {
          method: "POST",
          body: JSON.stringify({ resumo_id: estado.resumoAtivo.id, etapa: "consulta_rapida" }),
        });
        estado.resumoAtivo = resp.resumo;
        atualizarEstadoBotoesFase();
        mostrarToast("Modo Consulta Rápida ativo (sem crédito cognitivo).");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Validar Elaboração (PRISMA Fase 2A)
  const btnValElab = document.getElementById("btn-validar-elaboracao");
  if (btnValElab) {
    btnValElab.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      const val = (document.getElementById("res-elaboracao-input").value || "").trim();
      const tempoSeg = Math.max(1, (Date.now() - estado.inicioReflexaoTs) / 1000);
      try {
        const resp = await chamarAPI("/api/prisma/interagir-fase", {
          method: "POST",
          body: JSON.stringify({
            resumo_id: estado.resumoAtivo.id,
            etapa: "elaboracao",
            texto_aluno: val,
            nivel_pista_usado: estado.pistaElabNivel,
            tempo_reflexao_seg: tempoSeg,
          }),
        });
        const fb = document.getElementById("res-retorno-elaboracao");
        if (fb) {
          fb.textContent = resp.aprovado_fet
            ? resp.feedback_socratico
            : `${resp.feedback_socratico} ${resp.contra_pergunta || ""}`.trim();
          fb.classList.remove("hidden");
        }
        if (resp.aprovado_fet) {
          estado.resumoAtivo = resp.resumo;
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          document.getElementById("res-dominio-valor").textContent = `${resp.resumo.dominio_pct}%`;
          renderizarPainelAtoMental();
          mostrarSinaisProgresso(resp.sinais_progresso || []);
        }
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Validar Transferência de Invariantes (PRISMA Etapa 2B -> Destrava Etapa 3 Verificação & Decisão)
  const btnSalvarPonte = document.getElementById("btn-salvar-ponte");
  if (btnSalvarPonte) {
    btnSalvarPonte.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      const val = (document.getElementById("res-ponte-input").value || "").trim();
      try {
        const resp = await chamarAPI("/api/prisma/interagir-fase", {
          method: "POST",
          body: JSON.stringify({
            resumo_id: estado.resumoAtivo.id,
            etapa: "transferencia",
            texto_aluno: val,
          }),
        });
        const fb = document.getElementById("res-retorno-ponte");
        if (fb) {
          fb.textContent = resp.aprovado_fet
            ? resp.feedback_socratico
            : `${resp.feedback_socratico} ${resp.contra_pergunta || ""}`.trim();
          fb.classList.remove("hidden");
        }
        if (resp.aprovado_fet) {
          estado.resumoAtivo = resp.resumo;
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          document.getElementById("res-dominio-valor").textContent = `${resp.resumo.dominio_pct}%`;
          atualizarEstadoBotoesFase();
          renderizarPainelAtoMental();
          mostrarSinaisProgresso(resp.sinais_progresso || []);
          mostrarToast("Transferência de Invariantes validada! Etapa 3 (Verificação & Decisão) liberada.");
        }
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Edição e Reprocessamento Socrático do Texto OCR (FURO-12)
  const btnEditarOcr = document.getElementById("btn-editar-ocr");
  const ocrEditorBox = document.getElementById("ocr-editor-box");
  if (btnEditarOcr && ocrEditorBox) {
    btnEditarOcr.addEventListener("click", () => {
      ocrEditorBox.classList.toggle("hidden");
    });
  }
  const btnCancOcr = document.getElementById("btn-cancelar-ocr");
  if (btnCancOcr && ocrEditorBox) {
    btnCancOcr.addEventListener("click", () => ocrEditorBox.classList.add("hidden"));
  }
  const btnSalvarOcr = document.getElementById("btn-salvar-ocr");
  if (btnSalvarOcr) {
    btnSalvarOcr.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      const textoCorrigido = (document.getElementById("input-ocr-corrigido").value || "").trim();
      try {
        const resp = await chamarAPI("/api/antipdf/atualizar-fonte", {
          method: "POST",
          body: JSON.stringify({ id: estado.resumoAtivo.id, texto_corrigido: textoCorrigido }),
        });
        estado.resumoAtivo = registrarTextoOriginalCacheUI(resp.resumo);
        estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
        await carregarEstado();
        exibirEstudioMediado(resp.resumo, { preservarEtapa: true });
        mostrarSinaisProgresso(resp.sinais_progresso || []);
        mostrarToast("Texto OCR atualizado e reprocessado (Precisão I2 registrada!).");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Ponte Humana v2 (Dúvida editável, Identificação Acadêmica + RA/Turma LGPD, Convite Docente & Atalho em Matérias — IMP-018e)
  const PH_CONVITE_STORAGE_KEY = "prancheta_ph_convite_docente";

  function recomporTextoPonteHumanaUI() {
    const ph = estado.ponteHumanaAtual;
    if (!ph) return;
    const inpDuvida = document.getElementById("ponte-humana-duvida-input");
    const taTexto = document.getElementById("ponte-humana-texto");
    const chkId = document.getElementById("chk-ph-identificacao");
    const chkConv = document.getElementById("chk-ph-convite-docente");
    if (!taTexto) return;

    const duvida = ((inpDuvida ? inpDuvida.value : "") || ph.pergunta_calibrada || "").trim();
    const rotuloPerg = String(
      ph.rotulo_pergunta || "4. Pergunta Socrática Calibrada para o Professor / Monitor / Colega:"
    ).trim();
    const blocoBase = String(ph.bloco_base || "").trim();

    const partes = [];
    if (blocoBase) partes.push(blocoBase);
    partes.push(`${rotuloPerg}\n   ${duvida || "(Escreva sua dúvida específica no campo acima)"}`);

    if (!chkId || chkId.checked) {
      const blocoId = String(ph.bloco_identificacao || "").trim();
      if (blocoId) partes.push(`---\n${blocoId}`);
    }
    if (!chkConv || chkConv.checked) {
      const blocoConv = String(ph.bloco_convite || "").trim();
      if (blocoConv) partes.push(blocoConv);
    }
    taTexto.value = partes.join("\n\n");
  }

  function popularEAbrirModalPonteHumana(resp) {
    estado.ponteHumanaAtual = resp || {};
    const inpDuvida = document.getElementById("ponte-humana-duvida-input");
    if (inpDuvida) inpDuvida.value = resp.pergunta_calibrada || "";

    const chkId = document.getElementById("chk-ph-identificacao");
    if (chkId) chkId.checked = true;

    const chkConv = document.getElementById("chk-ph-convite-docente");
    if (chkConv) {
      try {
        const salvoConv = localStorage.getItem(PH_CONVITE_STORAGE_KEY);
        chkConv.checked = salvoConv === null ? true : salvoConv === "1";
      } catch (_err) {
        chkConv.checked = true;
      }
    }

    recomporTextoPonteHumanaUI();

    const destEl = document.getElementById("ponte-humana-destinatario");
    if (destEl) {
      const pNome = String(resp.professor_nome || "").trim();
      const pEmail = String(resp.professor_email || "").trim();
      const discId = Number(resp.disciplina_id || 0);
      if (pNome || pEmail) {
        const infoTxt = `Destinatário da matéria: ${escaparHTML([pNome, pEmail].filter(Boolean).join(" · "))}`;
        const btnCad =
          !pEmail && discId > 0
            ? `<button type="button" class="btn-ghost-sm ponte-humana-cad-prof-btn" data-edit-disc-id="${discId}">Cadastrar e-mail</button>`
            : "";
        destEl.innerHTML = `<span>${infoTxt}</span>${btnCad}`;
      } else if (discId > 0) {
        destEl.innerHTML =
          `<span>Nenhum e-mail de professor(a) cadastrado nesta matéria.</span>` +
          `<button type="button" class="btn-ghost-sm ponte-humana-cad-prof-btn" data-edit-disc-id="${discId}">Cadastrar docente</button>`;
      } else {
        destEl.textContent =
          "Dica: cadastre o nome e e-mail do(a) professor(a) na aba Matérias para endereçar automaticamente.";
      }
      destEl.classList.remove("hidden");
    }

    const modal = document.getElementById("modal-ponte-humana");
    if (modal) modal.classList.remove("hidden");
  }

  async function abrirModalPonteHumana() {
    if (!estado.resumoAtivo) return;
    await garantirSalvamentoPendente();
    try {
      const resp = await chamarAPI(`/api/prisma/ponte-humana/${estado.resumoAtivo.id}`);
      popularEAbrirModalPonteHumana(resp);
    } catch (e) {
      mostrarToast(e.message);
    }
  }

  async function abrirModalPonteHumanaMateria(disciplinaId) {
    if (!disciplinaId) return;
    try {
      const resp = await chamarAPI(`/api/prisma/ponte-humana-materia/${disciplinaId}`);
      popularEAbrirModalPonteHumana(resp);
    } catch (e) {
      mostrarToast(e.message);
    }
  }

  const inpPHDuvida = document.getElementById("ponte-humana-duvida-input");
  if (inpPHDuvida) {
    inpPHDuvida.addEventListener("input", recomporTextoPonteHumanaUI);
  }
  const chkPHId = document.getElementById("chk-ph-identificacao");
  if (chkPHId) {
    chkPHId.addEventListener("change", recomporTextoPonteHumanaUI);
  }
  const chkPHConv = document.getElementById("chk-ph-convite-docente");
  if (chkPHConv) {
    chkPHConv.addEventListener("change", () => {
      try {
        localStorage.setItem(PH_CONVITE_STORAGE_KEY, chkPHConv.checked ? "1" : "0");
      } catch (_err) {
        // Ambiente sem localStorage
      }
      recomporTextoPonteHumanaUI();
    });
  }

  const btnPH = document.getElementById("btn-ponte-humana");
  const btnPHFoot = document.getElementById("btn-ponte-humana-footer");
  if (btnPH) btnPH.addEventListener("click", abrirModalPonteHumana);
  if (btnPHFoot) btnPHFoot.addEventListener("click", abrirModalPonteHumana);
  const btnPHCopiar = document.getElementById("btn-ph-copiar");
  if (btnPHCopiar) {
    btnPHCopiar.addEventListener("click", async () => {
      const taEl = document.getElementById("ponte-humana-texto");
      const txt = ((taEl ? taEl.value : "") || "").trim();
      if (!txt) return;
      await navigator.clipboard.writeText(txt);
      mostrarToast("Protocolo de Ponte Humana copiado.");
    });
  }
  const btnPHEmail = document.getElementById("btn-ph-email");
  if (btnPHEmail) {
    btnPHEmail.addEventListener("click", () => {
      const ph = estado.ponteHumanaAtual || {};
      const email = String(ph.professor_email || "").trim();
      const assunto = String(
        ph.assunto_sugerido || ph.assunto || "Dúvida estruturada — Ponte com o Professor (PRISMA)"
      ).trim();
      const taEl = document.getElementById("ponte-humana-texto");
      const corpo = ((taEl ? taEl.value : "") || ph.texto_formatado || "").trim();
      if (!corpo) return;
      const mailtoUrl = `mailto:${encodeURIComponent(email)}?subject=${encodeURIComponent(assunto)}&body=${encodeURIComponent(corpo)}`;
      window.location.href = mailtoUrl;
    });
  }
  const btnPHWpp = document.getElementById("btn-ph-whatsapp");
  if (btnPHWpp) {
    btnPHWpp.addEventListener("click", () => {
      const ph = estado.ponteHumanaAtual || {};
      const taEl = document.getElementById("ponte-humana-texto");
      const wpp = ((taEl ? taEl.value : "") || ph.texto_whatsapp || ph.texto_formatado || "").trim();
      if (!wpp) return;
      window.open(`https://wa.me/?text=${encodeURIComponent(wpp)}`, "_blank", "noopener,noreferrer");
    });
  }
  const btnPHFechar = document.getElementById("btn-ph-fechar");
  const modalPH = document.getElementById("modal-ponte-humana");
  if (btnPHFechar && modalPH) btnPHFechar.addEventListener("click", () => modalPH.classList.add("hidden"));
  window._abrirModalPonteHumanaMateria = abrirModalPonteHumanaMateria;

  // Operação 13 (A1): Estação de Auditoria Socrática de IA + Comando Socrático p/ IA Externa
  const btnAuditarIa = document.getElementById("btn-auditar-ia");
  if (btnAuditarIa) {
    btnAuditarIa.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      const inp = document.getElementById("agentica-comando-input");
      const texto = (inp ? inp.value : "").trim();
      const tempoSeg = Math.max(1, (Date.now() - estado.inicioReflexaoTs) / 1000);
      try {
        const resp = await chamarAPI("/api/prisma/interagir-fase", {
          method: "POST",
          body: JSON.stringify({
            resumo_id: estado.resumoAtivo.id,
            etapa: "agencia",
            texto_aluno: texto,
            tempo_reflexao_seg: tempoSeg,
          }),
        });
        const fb = document.getElementById("agentica-feedback");
        const gab = document.getElementById("agentica-gabarito-box");
        if (fb) {
          fb.textContent = resp.aprovado_fet
            ? resp.feedback_socratico
            : `${resp.feedback_socratico} ${resp.contra_pergunta || ""}`.trim();
          fb.classList.remove("hidden");
        }
        if (resp.aprovado_fet) {
          if (gab && resp.gabarito_auditoria) {
            gab.textContent = resp.gabarito_auditoria;
            gab.classList.remove("hidden");
          }
          estado.resumoAtivo = resp.resumo;
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          renderizarPainelAtoMental();
          mostrarSinaisProgresso(resp.sinais_progresso || []);
          mostrarToast("Operação 13 (A1) validada! Soberania Agêntica registrada.");
        }
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  const btnCmdIaFoot = document.getElementById("btn-comando-ia-footer");
  const modalCmdIa = document.getElementById("modal-comando-ia");
  if (btnCmdIaFoot) {
    btnCmdIaFoot.addEventListener("click", async () => {
      if (!estado.resumoAtivo) return;
      await garantirSalvamentoPendente();
      try {
        const resp = await chamarAPI(`/api/prisma/comando-ia/${estado.resumoAtivo.id}`);
        const titEl = document.getElementById("comando-ia-title");
        if (titEl) {
          const discNome = estado.resumoAtivo.disciplina_nome || "Engenharia Civil";
          titEl.textContent = resp.titulo || `Comando Socrático p/ IA · ${discNome}`;
        }
        const avisoEl = document.getElementById("comando-ia-aviso-etapas");
        if (avisoEl) {
          avisoEl.classList.toggle("hidden", !resp.etapas_iniciais_vazias);
        }
        const ta = document.getElementById("comando-ia-texto");
        if (ta) ta.value = resp.texto_comando || "";
        if (modalCmdIa) modalCmdIa.classList.remove("hidden");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }
  const btnCmdIaCopiar = document.getElementById("btn-cmd-ia-copiar");
  if (btnCmdIaCopiar) {
    btnCmdIaCopiar.addEventListener("click", async () => {
      const txt = (document.getElementById("comando-ia-texto").value || "").trim();
      if (!txt) return;
      await navigator.clipboard.writeText(txt);
      mostrarToast("Comando Socrático p/ IA copiado.");
    });
  }
  const btnCmdIaFechar = document.getElementById("btn-cmd-ia-fechar");
  if (btnCmdIaFechar && modalCmdIa) {
    btnCmdIaFechar.addEventListener("click", () => modalCmdIa.classList.add("hidden"));
  }
  if (modalCmdIa) {
    modalCmdIa.addEventListener("click", (ev) => {
      if (ev.target === modalCmdIa) modalCmdIa.classList.add("hidden");
    });
  }

  // Régua Visual da Jornada P0..P10, Ativação de Semestre e Filtros da Grade (IMP-015)
  const resetSelecaoPrioritaria = () => {
    ["tarefa-disciplina", "calc-disciplina", "antipdf-disciplina"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.value = "";
    });
  };

  const sincronizarSemestreFormNovaDisciplina = (cod) => {
    const selSem = document.getElementById("disc-semestre");
    if (!selSem) return;
    const alvoSem = obterMetaRotuloPeriodo(cod).semestre;
    if (Array.from(selSem.options).some((opt) => opt.value === alvoSem)) {
      selSem.value = alvoSem;
    }
  };

  const btnDefinirECarregar = document.getElementById("btn-definir-periodo-e-carregar");
  if (btnDefinirECarregar) {
    btnDefinirECarregar.addEventListener("click", async () => {
      const alvo = estado.periodoInspecionado || "P5";
      const txtOrig = btnDefinirECarregar.textContent;
      btnDefinirECarregar.disabled = true;
      try {
        const resp = await chamarAPI("/api/disciplinas/aplicar-periodo", {
          method: "POST",
          body: JSON.stringify({ periodo_codigo: alvo, definir_como_ativo: true }),
        });
        resetSelecaoPrioritaria();
        sincronizarSemestreFormNovaDisciplina(alvo);
        await carregarEstado();
        const extraProm = resp.promovidas_cursando_qtd
          ? `, ${resp.promovidas_cursando_qtd} marcada(s) como cursando`
          : "";
        mostrarToast(
          `Etapa atual definida para ${obterMetaRotuloPeriodo(resp.periodo_ativo).medio}: ${resp.adicionadas_qtd} nova(s)${extraProm}.`
        );
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        btnDefinirECarregar.disabled = false;
        btnDefinirECarregar.textContent = txtOrig;
      }
    });
  }

  const btnApenasDefinir = document.getElementById("btn-apenas-definir-periodo");
  if (btnApenasDefinir) {
    btnApenasDefinir.addEventListener("click", async () => {
      const alvo = estado.periodoInspecionado || "P5";
      btnApenasDefinir.disabled = true;
      try {
        await chamarAPI("/api/configuracoes", {
          method: "POST",
          body: JSON.stringify({ periodo_ativo: alvo }),
        });
        resetSelecaoPrioritaria();
        sincronizarSemestreFormNovaDisciplina(alvo);
        await carregarEstado();
        mostrarToast(`Etapa atual definida para ${obterMetaRotuloPeriodo(alvo).medio}.`);
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        btnApenasDefinir.disabled = false;
      }
    });
  }

  const selFiltroEscopo = document.getElementById("filtro-escopo-grade");
  if (selFiltroEscopo) {
    selFiltroEscopo.addEventListener("change", () => {
      estado.filtroEscopoGrade = selFiltroEscopo.value || "todas";
      renderizarDisciplinas();
    });
  }

  const selFiltroStatus = document.getElementById("filtro-status-grade");
  if (selFiltroStatus) {
    selFiltroStatus.addEventListener("change", () => {
      estado.filtroStatusGrade = selFiltroStatus.value || "todos";
      renderizarDisciplinas();
    });
  }

  // Expandir Grade por Ciclo (1º ao 10º Semestres — Aditivo & Idempotente)
  const btnAplicarCiclo = document.getElementById("btn-aplicar-ciclo-grade");
  if (btnAplicarCiclo) {
    btnAplicarCiclo.addEventListener("click", async () => {
      const sel = document.getElementById("select-ciclo-grade");
      const cicloId = sel ? sel.value : "profissionalizante";
      try {
        const resp = await chamarAPI("/api/disciplinas/aplicar-periodo", {
          method: "POST",
          body: JSON.stringify({ ciclo_id: cicloId }),
        });
        await carregarEstado();
        mostrarToast(
          `${resp.ciclo_titulo}: ${resp.adicionadas_qtd} adicionada(s), ${resp.ja_existentes_qtd} já existente(s).`
        );
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  // Restauração de Backup JSON v2.2 / v3.0 (FURO-14)
  const btnRestaurar = document.getElementById("btn-restaurar-backup");
  const inpRestaurar = document.getElementById("input-restaurar-backup");
  if (btnRestaurar && inpRestaurar) {
    btnRestaurar.addEventListener("click", () => inpRestaurar.click());
    inpRestaurar.addEventListener("change", async () => {
      const arq = inpRestaurar.files && inpRestaurar.files[0];
      if (!arq) return;
      try {
        const txt = await arq.text();
        const pacote = JSON.parse(txt);
        const resp = await chamarAPI("/api/backup-restaurar", {
          method: "POST",
          body: JSON.stringify({ pacote, modo: "mesclar" }),
        });
        await carregarEstado({ forcarCompleto: true });
        const r = resp.resumo_importacao || {};
        mostrarToast(`Backup restaurado: ${r.resumos || 0} estudo(s), ${r.tarefas || 0} tarefa(s), ${r.disciplinas || 0} matéria(s).`);
      } catch (e) {
        mostrarToast(`Erro ao restaurar backup: ${e.message}`);
      } finally {
        inpRestaurar.value = "";
      }
    });
  }

  // Modal Transição Socrática do Timer (FURO-10)
  const modalTimerTr = document.getElementById("modal-timer-transicao");
  const btnTimerCanc = document.getElementById("btn-timer-trans-cancelar");
  const btnTimerConf = document.getElementById("btn-timer-trans-confirmar");
  if (btnTimerCanc && modalTimerTr) {
    btnTimerCanc.addEventListener("click", () => {
      modalTimerTr.classList.add("hidden");
      alternarFaseTimer();
    });
  }
  if (btnTimerConf && modalTimerTr) {
    btnTimerConf.addEventListener("click", async () => {
      const faseConc = btnTimerConf.dataset.faseConcluida || "teoria";
      const mins = faseConc === "teoria" ? estado.timer.minTeoriaPlan : estado.timer.minCalculoPlan;
      const discId = Number((document.getElementById("calc-disciplina") || {}).value) || (estado.disciplinas[0] && estado.disciplinas[0].id);
      const principio = (document.getElementById("timer-transicao-input").value || "").trim();
      try {
        if (discId) {
          const resp = await chamarAPI("/api/prisma/timer-transicao", {
            method: "POST",
            body: JSON.stringify({
              disciplina_id: discId,
              minutos: mins,
              fase_concluida: faseConc === "teoria" ? "Teoria" : "Cálculo",
              principio_fisico_aluno: principio,
            }),
          });
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          mostrarSinaisProgresso(resp.sinais_progresso || []);
          await carregarEstado({ forcarCompleto: true });
          mostrarToast(resp.feedback_socratico || `${mins} min registrados.`);
        }
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        modalTimerTr.classList.add("hidden");
        alternarFaseTimer();
      }
    });
  }

  // Modal Debrief Socrático ao Concluir Tarefa (FURO-10)
  const modalDebrief = document.getElementById("modal-debrief-tarefa");
  const btnDebPular = document.getElementById("btn-debrief-pular");
  const btnDebSalvar = document.getElementById("btn-debrief-salvar");
  if (btnDebPular && modalDebrief) btnDebPular.addEventListener("click", () => modalDebrief.classList.add("hidden"));
  if (btnDebSalvar && modalDebrief) {
    btnDebSalvar.addEventListener("click", async () => {
      if (!estado.debriefTarefaId) return;
      try {
        const resp = await chamarAPI("/api/prisma/tarefa-mediar", {
          method: "POST",
          body: JSON.stringify({
            tarefa_id: estado.debriefTarefaId,
            modo: "concluir",
            fase_destaque: document.getElementById("debrief-fase-select").value,
            reflexao_fechamento: document.getElementById("debrief-reflexao-input").value,
          }),
        });
        estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
        renderizarPainelAtoMental();
        mostrarSinaisProgresso(resp.sinais_progresso || []);
        mostrarToast("Debrief PRISMA registrado no seu perfil!");
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        modalDebrief.classList.add("hidden");
      }
    });
  }

  // Modal de Edição de Matéria ou Tarefa (FURO-11)
  const modalEdit = document.getElementById("modal-editar-entidade");
  const btnEditCanc = document.getElementById("btn-editar-cancelar");
  const formEdit = document.getElementById("form-editar-entidade");
  if (btnEditCanc && modalEdit) btnEditCanc.addEventListener("click", () => modalEdit.classList.add("hidden"));
  if (formEdit && modalEdit) {
    formEdit.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const ent = estado.entidadeEditando;
      if (!ent) return;
      try {
        if (ent.tipo === "disciplina") {
          const elPer = document.getElementById("edit-disc-periodo");
          const elSt = document.getElementById("edit-disc-status");
          const elProfNome = document.getElementById("edit-disc-professor-nome");
          const elProfEmail = document.getElementById("edit-disc-professor-email");
          const semEdit = document.getElementById("edit-disc-semestre").value;
          await chamarAPI("/api/disciplinas/editar", {
            method: "POST",
            body: JSON.stringify({
              id: ent.id,
              nome: document.getElementById("edit-disc-nome").value,
              semestre: semEdit,
              periodo_codigo: elPer ? elPer.value : inferirCodigoPeriodoUI(semEdit),
              status_grade: elSt ? elSt.value : "cursando",
              eixo: document.getElementById("edit-disc-eixo").value,
              pct_teoria: Number(document.getElementById("edit-disc-pct").value),
              cor: document.getElementById("edit-disc-cor").value,
              professor_nome: elProfNome ? elProfNome.value : "",
              professor_email: elProfEmail ? elProfEmail.value : "",
            }),
          });
          mostrarToast("Matéria atualizada com sucesso.");
        } else if (ent.tipo === "tarefa") {
          await chamarAPI("/api/tarefas/editar", {
            method: "POST",
            body: JSON.stringify({
              id: ent.id,
              disciplina_id: Number(document.getElementById("edit-tar-disc").value),
              titulo: document.getElementById("edit-tar-titulo").value,
              tipo: document.getElementById("edit-tar-tipo").value,
              prazo: document.getElementById("edit-tar-prazo").value,
              prioridade: document.getElementById("edit-tar-prio").value,
              tempo_estimado_min: Number(document.getElementById("edit-tar-tempo").value),
            }),
          });
          mostrarToast("Tarefa atualizada com sucesso.");
        }
        await carregarEstado();
        modalEdit.classList.add("hidden");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  const modalGuiaPrisma = document.getElementById("modal-guia-prisma");
  const btnAbrirGuiaPrisma = document.getElementById("btn-abrir-guia-prisma");
  const btnFecharGuiaPrisma = document.getElementById("btn-fechar-guia-prisma");
  if (btnAbrirGuiaPrisma && modalGuiaPrisma) {
    btnAbrirGuiaPrisma.addEventListener("click", () => modalGuiaPrisma.classList.remove("hidden"));
  }
  if (btnFecharGuiaPrisma && modalGuiaPrisma) {
    btnFecharGuiaPrisma.addEventListener("click", () => modalGuiaPrisma.classList.add("hidden"));
  }
  if (modalGuiaPrisma) {
    modalGuiaPrisma.addEventListener("click", (ev) => {
      if (ev.target === modalGuiaPrisma) modalGuiaPrisma.classList.add("hidden");
    });
  }

  // Guia & Glossário: busca instantânea e botões rápidos
  const inpBuscaGloss = document.getElementById("input-busca-glossario");
  if (inpBuscaGloss) {
    inpBuscaGloss.addEventListener("input", renderizarCardsGlossario);
  }
  const btnGuiaIrEstudar = document.getElementById("btn-guia-ir-estudar");
  if (btnGuiaIrEstudar) {
    btnGuiaIrEstudar.addEventListener("click", abrirFormularioNovaIngestao);
  }
  const btnGuiaAbrirGloss = document.getElementById("btn-guia-abrir-glossario");
  if (btnGuiaAbrirGloss) {
    btnGuiaAbrirGloss.addEventListener("click", () => alternarSubtabGuia("glossario"));
  }

  // Salvar Anotações Pessoais da Aula
  document.getElementById("btn-salvar-anotacoes").addEventListener("click", async () => {
    if (!estado.resumoAtivo) return;
    try {
      const textoNotas = document.getElementById("res-anotacoes-input").value;
      const resp = await chamarAPI("/api/antipdf/anotacoes", {
        method: "POST",
        body: JSON.stringify({ id: estado.resumoAtivo.id, anotacoes: textoNotas }),
      });
      estado.resumoAtivo = resp.resumo;
      await carregarEstado();
      mostrarToast("Anotação da aula salva no SQLite.");
    } catch (e) {
      mostrarToast(e.message);
    }
  });

  // Delegação de eventos global (CSP estrita sem script-src 'unsafe-inline' — P2-4)
  document.addEventListener("click", (ev) => {
    const target = ev.target;
    if (!(target instanceof Element)) return;

    const btnSetTheme = target.closest("[data-set-theme]");
    if (btnSetTheme) {
      const novoTema = btnSetTheme.getAttribute("data-set-theme") || "dark-ag";
      aplicarTema(novoTema);
      fecharPopoverTema();
      return;
    }

    const popTema = document.getElementById("theme-popover");
    if (
      popTema &&
      !popTema.classList.contains("hidden") &&
      !target.closest("#theme-popover") &&
      !target.closest("#btn-toggle-theme") &&
      !target.closest("#btn-login-theme")
    ) {
      fecharPopoverTema();
    }

    const btnGuiaSub = target.closest("[data-guia-subtab]");
    if (btnGuiaSub) {
      alternarSubtabGuia(btnGuiaSub.getAttribute("data-guia-subtab") || "manual");
      return;
    }

    const btnGlossCiclo = target.closest("[data-gloss-ciclo]");
    if (btnGlossCiclo) {
      estado.glossarioCicloAtivo = btnGlossCiclo.getAttribute("data-gloss-ciclo") || "todos";
      renderizarGuiaEGlossario();
      return;
    }

    const btnGlossCat = target.closest("[data-gloss-cat]");
    if (btnGlossCat) {
      estado.glossarioCategoriaAtiva = btnGlossCat.getAttribute("data-gloss-cat") || "Todas";
      renderizarGuiaEGlossario();
      return;
    }

    const btnFeriasCiclo = target.closest("[data-ferias-ciclo]");
    if (btnFeriasCiclo) {
      estado.feriasCicloAtivo = btnFeriasCiclo.getAttribute("data-ferias-ciclo") || "semana";
      renderizarFerias();
      return;
    }

    const btnAltChoice = target.closest("[data-alt-choice]");
    if (btnAltChoice && !btnAltChoice.disabled) {
      const letra = btnAltChoice.getAttribute("data-alt-choice") || "";
      estado.alternativaEscolhidaQuiz = letra;
      const taQ = document.getElementById("quiz-rascunho-input");
      if (taQ) {
        const semAnt = taQ.value.replace(/\s*\[Alternativa escolhida:\s*[A-E]\]\s*$/i, "").trim();
        taQ.value = `${semAnt} [Alternativa escolhida: ${letra}]`.trim();
        agendarAutoSavePrisma("estacao_rascunho", taQ.value, {
          estacao_idx: estado.quizIndice,
          checks_pre_saida: obterChecksPreSaidaUI(),
          nivel_pista_usado: estado.quizPistaNivel,
        });
      }
      atualizarBarraAlternativasAntiChuteUI();
      return;
    }

    const btnHitlConfirm = target.closest("[data-hitl-aviso-confirm]");
    if (btnHitlConfirm && estado.resumoAtivo) {
      const idxAv = Number(btnHitlConfirm.getAttribute("data-hitl-aviso-confirm"));
      const avisos = ((estado.resumoAtivo.trilha_prisma || {}).avisos_detectados) || [];
      const av = avisos[idxAv];
      if (av) {
        const discId = estado.resumoAtivo.disciplina_id || ((estado.disciplinas[0] || {}).id);
        if (!discId) {
          mostrarToast("Cadastre uma disciplina antes de agendar no Cronograma.");
          return;
        }
        btnHitlConfirm.disabled = true;
        chamarAPI("/api/tarefas", {
          method: "POST",
          body: JSON.stringify({
            disciplina_id: discId,
            titulo: av.titulo_sugerido || av.texto_original || "Aviso da Lousa",
            tipo: av.tipo || "Prova",
            prazo: av.prazo_sugerido || "",
            prioridade: av.prioridade || "Alta",
            tempo_estimado_min: 90,
          }),
        })
          .then(async () => {
            estado.avisosHitlDescartados[`${estado.resumoAtivo.id}:${idxAv}`] = true;
            await carregarEstado();
            renderizarAvisosHitlEstudio(estado.resumoAtivo);
            mostrarToast("Aviso confirmado e agendado no Cronograma (HITL).");
          })
          .catch((e) => {
            btnHitlConfirm.disabled = false;
            mostrarToast(e.message);
          });
      }
      return;
    }

    const btnHitlCancel = target.closest("[data-hitl-aviso-cancel]");
    if (btnHitlCancel && estado.resumoAtivo) {
      const idxAv = Number(btnHitlCancel.getAttribute("data-hitl-aviso-cancel"));
      estado.avisosHitlDescartados[`${estado.resumoAtivo.id}:${idxAv}`] = true;
      renderizarAvisosHitlEstudio(estado.resumoAtivo);
      mostrarToast("Sugestão de aviso descartada.");
      return;
    }

    const btnStep = target.closest("[data-goto-step]");
    if (btnStep) {
      irParaEtapaEstudio(Number(btnStep.getAttribute("data-goto-step")));
      return;
    }

    const btnAtoFase = target.closest("[data-etapa-fase]");
    if (btnAtoFase) {
      registrarFaseAtoMentalUI(btnAtoFase.getAttribute("data-etapa-fase") || "");
      return;
    }

    const btnIrPrereq = target.closest("[data-ir-prereq-materia]");
    if (btnIrPrereq) {
      const modRaioxAberto = document.getElementById("modal-raiox-prereq");
      if (modRaioxAberto) modRaioxAberto.classList.add("hidden");
      navegarEDestacarPrerequisitoUI(btnIrPrereq.getAttribute("data-ir-prereq-materia") || "");
      return;
    }

    const btnEval = target.closest(".eval-btn[data-score]");
    if (btnEval) {
      avaliarCompetenciaQuestao(Number(btnEval.getAttribute("data-score")));
      return;
    }

    const btnPin = target.closest("[data-pin-idx]");
    if (btnPin) {
      selecionarPinLousa(Number(btnPin.getAttribute("data-pin-idx")));
      return;
    }

    const liResumo = target.closest("#res-lista-resumo li[data-resumo-idx]");
    if (liResumo) {
      destacarFontePorIndice(Number(liResumo.getAttribute("data-resumo-idx")));
      return;
    }

    const btnDelResumo = target.closest("[data-delete-resumo]");
    if (btnDelResumo) {
      ev.stopPropagation();
      removerResumo(Number(btnDelResumo.getAttribute("data-delete-resumo")));
      return;
    }

    const cardResumo = target.closest("[data-open-resumo]");
    if (cardResumo) {
      abrirResumoSalvo(Number(cardResumo.getAttribute("data-open-resumo")));
      return;
    }

    const btnAgendaTarefa = target.closest("[data-agenda-tarefa]");
    if (btnAgendaTarefa) {
      const idT = Number(btnAgendaTarefa.getAttribute("data-agenda-tarefa"));
      const tObj = estado.tarefas.find((t) => t.id === idT);
      if (tObj) agendarTarefaNoGoogle(tObj);
      return;
    }

    const btnCalDate = target.closest("[data-cal-date]");
    if (btnCalDate) {
      const iso = btnCalDate.getAttribute("data-cal-date") || "";
      estado.calendario.diaSelecionado = estado.calendario.diaSelecionado === iso ? "" : iso;
      if (iso) {
        const [cy, cm] = iso.split("-").map(Number);
        estado.calendario.ano = cy;
        estado.calendario.mes = cm - 1;
      }
      renderizarCalendario();
      renderizarTarefas();
      return;
    }

    const btnCalNova = target.closest("[data-cal-nova-tarefa]");
    if (btnCalNova) {
      const iso = btnCalNova.getAttribute("data-cal-nova-tarefa") || "";
      const inpPrazo = document.getElementById("tarefa-prazo");
      const inpTit = document.getElementById("tarefa-titulo");
      if (inpPrazo && iso) inpPrazo.value = iso;
      if (inpTit) {
        inpTit.scrollIntoView({ behavior: "smooth", block: "center" });
        inpTit.focus();
      }
      return;
    }

    const btnCalLimpar = target.closest("[data-cal-limpar-dia]");
    if (btnCalLimpar) {
      estado.calendario.diaSelecionado = "";
      renderizarCalendario();
      renderizarTarefas();
      return;
    }

    const btnEditTarefa = target.closest("[data-edit-tarefa]");
    if (btnEditTarefa) {
      const idT = Number(btnEditTarefa.getAttribute("data-edit-tarefa"));
      const tObj = estado.tarefas.find((t) => t.id === idT);
      if (tObj) {
        estado.entidadeEditando = { tipo: "tarefa", id: idT };
        document.getElementById("editar-entidade-title").textContent = "Editar Tarefa / Prova";
        const optsDisc = estado.disciplinas
          .map((d) => `<option value="${d.id}" ${d.id === tObj.disciplina_id ? "selected" : ""}>${escaparHTML(d.nome)}</option>`)
          .join("");
        document.getElementById("editar-entidade-campos").innerHTML = `
          <label class="field"><span class="field-label">Matéria</span><select id="edit-tar-disc">${optsDisc}</select></label>
          <label class="field"><span class="field-label">Descrição</span><input type="text" id="edit-tar-titulo" value="${escaparHTML(tObj.titulo)}" required /></label>
          <div class="field-row">
            <label class="field"><span class="field-label">Tipo</span><input type="text" id="edit-tar-tipo" value="${escaparHTML(tObj.tipo)}" required /></label>
            <label class="field"><span class="field-label">Prazo</span><input type="date" id="edit-tar-prazo" value="${escaparHTML(String(tObj.prazo || "").slice(0, 10))}" required /></label>
          </div>
          <div class="field-row">
            <label class="field"><span class="field-label">Prioridade</span><select id="edit-tar-prio">
              <option value="Alta" ${tObj.prioridade === "Alta" ? "selected" : ""}>Alta</option>
              <option value="Média" ${tObj.prioridade === "Média" ? "selected" : ""}>Média</option>
              <option value="Baixa" ${tObj.prioridade === "Baixa" ? "selected" : ""}>Baixa</option>
            </select></label>
            <label class="field"><span class="field-label">Duração (min)</span><input type="number" id="edit-tar-tempo" min="10" max="600" value="${Number(tObj.tempo_estimado_min) || 60}" required /></label>
          </div>
        `;
        document.getElementById("modal-editar-entidade").classList.remove("hidden");
      }
      return;
    }

    const btnPeriodoChip = target.closest("[data-periodo-chip]");
    if (btnPeriodoChip) {
      const cod = String(btnPeriodoChip.getAttribute("data-periodo-chip") || "P5").toUpperCase();
      if (PERIODOS_CODIGOS_ORDEM.includes(cod)) {
        estado.periodoInspecionado = cod;
        renderizarPainelJornadaPeriodos();
        if (estado.filtroEscopoGrade === "selecionado") {
          renderizarDisciplinas();
        }
      }
      return;
    }

    const btnPeriodoTodas = target.closest("[data-periodo-filtro-todas]");
    if (btnPeriodoTodas) {
      estado.filtroEscopoGrade = "todas";
      estado.filtroStatusGrade = "todos";
      const fEsc = document.getElementById("filtro-escopo-grade");
      const fSt = document.getElementById("filtro-status-grade");
      if (fEsc) fEsc.value = "todas";
      if (fSt) fSt.value = "todos";
      renderizarPainelJornadaPeriodos();
      renderizarDisciplinas();
      mostrarToast("Exibindo todas as matérias cadastradas na sua grade.");
      return;
    }

    const btnCopiarSugHist = target.closest("[data-copiar-sugestao-id]");
    if (btnCopiarSugHist) {
      const idS = Number(btnCopiarSugHist.getAttribute("data-copiar-sugestao-id"));
      const itemS = (estado.sugestoesHistorico || []).find((s) => Number(s.id) === idS);
      if (itemS && itemS.texto_formatado) {
        navigator.clipboard
          .writeText(itemS.texto_formatado)
          .then(() => mostrarToast("Sugestão formatada copiada."))
          .catch(() => mostrarToast("Não foi possível copiar automaticamente."));
      }
      return;
    }

    const btnResetFiltroGrade = target.closest("[data-reset-filtro-grade]");
    if (btnResetFiltroGrade) {
      estado.filtroEscopoGrade = "todas";
      estado.filtroStatusGrade = "todos";
      const fEsc = document.getElementById("filtro-escopo-grade");
      const fSt = document.getElementById("filtro-status-grade");
      if (fEsc) fEsc.value = "todas";
      if (fSt) fSt.value = "todos";
      renderizarDisciplinas();
      return;
    }

    const btnCarregarVazio = target.closest("[data-carregar-periodo-vazio]");
    if (btnCarregarVazio) {
      const codVazio = String(btnCarregarVazio.getAttribute("data-carregar-periodo-vazio") || "P5").toUpperCase();
      chamarAPI("/api/disciplinas/aplicar-periodo", {
        method: "POST",
        body: JSON.stringify({ periodo_codigo: codVazio, definir_como_ativo: true }),
      })
        .then(async (resp) => {
          await carregarEstado();
          mostrarToast(
            `${obterMetaRotuloPeriodo(resp.periodo_ativo).medio}: ${resp.adicionadas_qtd} matéria(s) adicionada(s).`
          );
        })
        .catch((e) => mostrarToast(e.message));
      return;
    }

    const btnEditDisc = target.closest("[data-edit-disc-id]");
    if (btnEditDisc) {
      const modalPHOpen = document.getElementById("modal-ponte-humana");
      if (modalPHOpen) modalPHOpen.classList.add("hidden");
      const idD = Number(btnEditDisc.getAttribute("data-edit-disc-id"));
      const dObj = estado.disciplinas.find((d) => d.id === idD);
      if (dObj) {
        estado.entidadeEditando = { tipo: "disciplina", id: idD };
        const pCodAtual = String(dObj.periodo_codigo || inferirCodigoPeriodoUI(dObj.semestre)).toUpperCase();
        const stAtual = String(dObj.status_grade || "cursando").toLowerCase();
        const opcoesSemestre = [
          "Vestibular (P0)",
          "1º Semestre",
          "2º Semestre",
          "3º Semestre",
          "4º Semestre",
          "5º Semestre",
          "6º Semestre",
          "7º Semestre",
          "8º Semestre",
          "9º Semestre",
          "10º Semestre",
          "Optativa / Eletiva",
        ];
        if (dObj.semestre && !opcoesSemestre.includes(dObj.semestre)) {
          opcoesSemestre.unshift(dObj.semestre);
        }
        const opcoesPeriodo = [...PERIODOS_CODIGOS_ORDEM, "ELETIVA"];
        document.getElementById("editar-entidade-title").textContent = "Editar Matéria";
        document.getElementById("editar-entidade-campos").innerHTML = `
          <label class="field"><span class="field-label">Nome</span><input type="text" id="edit-disc-nome" value="${escaparHTML(dObj.nome)}" required /></label>
          <div class="field-row">
            <label class="field"><span class="field-label">Etapa / Semestre</span><select id="edit-disc-semestre">
              ${opcoesSemestre
                .map((s) => `<option value="${escaparHTML(s)}" ${s === dObj.semestre ? "selected" : ""}>${escaparHTML(s)}</option>`)
                .join("")}
            </select></label>
            <label class="field"><span class="field-label">Código da Etapa</span><select id="edit-disc-periodo">
              ${opcoesPeriodo
                .map((p) => `<option value="${p}" ${p === pCodAtual ? "selected" : ""}>${escaparHTML(obterMetaRotuloPeriodo(p).medio)}</option>`)
                .join("")}
            </select></label>
          </div>
          <div class="field-row">
            <label class="field"><span class="field-label">Status na Grade</span><select id="edit-disc-status">
              <option value="cursando" ${stAtual === "cursando" ? "selected" : ""}>Cursando</option>
              <option value="concluida" ${stAtual === "concluida" ? "selected" : ""}>Concluída</option>
              <option value="planejada" ${stAtual === "planejada" ? "selected" : ""}>Planejada</option>
            </select></label>
            <label class="field"><span class="field-label">Área</span><input type="text" id="edit-disc-eixo" value="${escaparHTML(dObj.eixo)}" required /></label>
          </div>
          <div class="field-row">
            <label class="field"><span class="field-label">Professor(a) (opcional)</span><input type="text" id="edit-disc-professor-nome" maxlength="120" value="${escaparHTML(dObj.professor_nome || "")}" /></label>
            <label class="field"><span class="field-label">E-mail do Professor (opcional)</span><input type="email" id="edit-disc-professor-email" maxlength="140" value="${escaparHTML(dObj.professor_email || "")}" /></label>
          </div>
          <div class="field-row">
            <label class="field"><span class="field-label">% Teoria</span><input type="number" id="edit-disc-pct" min="5" max="95" value="${Number(dObj.pct_teoria) || 30}" required /></label>
            <label class="field"><span class="field-label">Cor</span><input type="color" id="edit-disc-cor" value="${escaparHTML(dObj.cor || "#0071e3")}" /></label>
          </div>
        `;
        document.getElementById("modal-editar-entidade").classList.remove("hidden");
      }
      return;
    }

    const btnEstudarDisc = target.closest("[data-estudar-disc-id]");
    if (btnEstudarDisc) {
      const idD = btnEstudarDisc.getAttribute("data-estudar-disc-id");
      const sel = document.getElementById("antipdf-disciplina");
      if (sel && idD) sel.value = idD;
      abrirFormularioNovaIngestao();
      mostrarToast("Matéria pré-selecionada para Novo Estudo PRISMA.");
      return;
    }

    const btnPonteMat = target.closest('[data-action="ponte-humana-materia"]');
    if (btnPonteMat) {
      const idM = btnPonteMat.getAttribute("data-id");
      if (idM && typeof window._abrirModalPonteHumanaMateria === "function") {
        window._abrirModalPonteHumanaMateria(idM);
      }
      return;
    }

    const btnPromptIaMat = target.closest('[data-action="prompt-ia-materia"]');
    if (btnPromptIaMat) {
      const idM = btnPromptIaMat.getAttribute("data-id");
      if (idM) {
        chamarAPI(`/api/prisma/comando-ia-materia/${idM}`)
          .then((resp) => {
            const titEl = document.getElementById("comando-ia-title");
            const taEl = document.getElementById("comando-ia-texto");
            const modEl = document.getElementById("modal-comando-ia");
            const avisoEl = document.getElementById("comando-ia-aviso-etapas");
            if (avisoEl) avisoEl.classList.add("hidden");
            if (titEl) titEl.textContent = resp.titulo || "Prompt Socrático da Matéria";
            if (taEl) taEl.value = resp.texto_comando || "";
            if (modEl) modEl.classList.remove("hidden");
          })
          .catch((e) => mostrarToast(e.message));
      }
      return;
    }

    const btnMedFeriasTog = target.closest("[data-mediar-ferias-toggle]");
    if (btnMedFeriasTog) {
      const idF = btnMedFeriasTog.getAttribute("data-mediar-ferias-toggle");
      const box = document.getElementById(`ferias-mediacao-${idF}`);
      if (box) box.classList.toggle("hidden");
      return;
    }

    const btnMedFeriasEnv = target.closest("[data-mediar-ferias-enviar]");
    if (btnMedFeriasEnv) {
      const idF = Number(btnMedFeriasEnv.getAttribute("data-mediar-ferias-enviar"));
      const txt = (document.getElementById(`ferias-refl-${idF}`).value || "").trim();
      const criarBib = Boolean((document.getElementById(`ferias-salvar-bib-${idF}`) || {}).checked);
      chamarAPI("/api/prisma/ferias-mediar", {
        method: "POST",
        body: JSON.stringify({
          item_id: idF,
          reflexao_aluno: txt,
          criar_estudo_biblioteca: criarBib,
          tempo_reflexao_seg: 10,
        }),
      })
        .then(async (resp) => {
          if (!resp.aprovado_fet) {
            mostrarToast(resp.contra_pergunta || resp.feedback_socratico);
            return;
          }
          estado.perfilPrisma = resp.perfil_prisma || estado.perfilPrisma;
          mostrarSinaisProgresso(resp.sinais_progresso || []);
          await carregarEstado({ forcarCompleto: true });
          mostrarToast(
            criarBib
              ? "Item mediado e salvo na Biblioteca de Estudos!"
              : "Item de Férias concluído com Mediação PRISMA!"
          );
        })
        .catch((e) => mostrarToast(e.message));
      return;
    }

    const btnDelTarefa = target.closest("[data-delete-tarefa]");
    if (btnDelTarefa) {
      removerTarefa(Number(btnDelTarefa.getAttribute("data-delete-tarefa")));
      return;
    }

    const btnDelDisc = target.closest("[data-delete-disc-id]");
    if (btnDelDisc) {
      removerDisciplina(
        Number(btnDelDisc.getAttribute("data-delete-disc-id")),
        btnDelDisc.getAttribute("data-delete-disc-nome") || ""
      );
      return;
    }

    const btnAgendar = target.closest("[data-agendar-ferias]");
    if (btnAgendar) {
      const idF = Number(btnAgendar.getAttribute("data-agendar-ferias"));
      const item = obterItemFeriasPorIdUI(idF);
      if (item) agendarItemFeriasGoogle(item.titulo, item.materia, item.motivo_ferias);
      return;
    }

    const btnYt = target.closest("[data-abrir-yt]");
    if (btnYt) {
      const idF = Number(btnYt.getAttribute("data-abrir-yt"));
      const item = obterItemFeriasPorIdUI(idF);
      if (item) abrirYouTubeEstudo(item.busca_url);
      return;
    }
  });

  document.addEventListener("change", (ev) => {
    const target = ev.target;
    if (!(target instanceof Element)) return;

    const chkTarefa = target.closest("[data-toggle-tarefa]");
    if (chkTarefa) {
      alternarTarefa(Number(chkTarefa.getAttribute("data-toggle-tarefa")));
      return;
    }

    const selStatusDisc = target.closest("[data-disc-status-id]");
    if (selStatusDisc) {
      const idD = Number(selStatusDisc.getAttribute("data-disc-status-id"));
      const dObj = estado.disciplinas.find((d) => d.id === idD);
      const novoStatus = selStatusDisc.value;
      if (dObj && novoStatus) {
        chamarAPI("/api/disciplinas/editar", {
          method: "POST",
          body: JSON.stringify({
            id: dObj.id,
            nome: dObj.nome,
            semestre: dObj.semestre,
            eixo: dObj.eixo,
            pct_teoria: Number(dObj.pct_teoria) || 30,
            cor: dObj.cor || "#0071e3",
            periodo_codigo: dObj.periodo_codigo,
            status_grade: novoStatus,
            prerequisitos: dObj.prerequisitos,
          }),
        })
          .then(async () => {
            await carregarEstado();
            mostrarToast(`Status de "${dObj.nome}" atualizado para ${formatarStatusGradeUI(novoStatus)}.`);
          })
          .catch((e) => mostrarToast(e.message));
      }
      return;
    }

    const chkFerias = target.closest("[data-toggle-ferias]");
    if (chkFerias) {
      alternarItemFeriasUI(Number(chkFerias.getAttribute("data-toggle-ferias")));
      return;
    }
  });

  // Modal Apple de confirmação de exclusão (verificação obrigatória por checkbox)
  const chkConfirm = document.getElementById("confirm-modal-check");
  const btnConfirmOk = document.getElementById("btn-confirm-excluir");
  const btnConfirmCancel = document.getElementById("btn-confirm-cancelar");
  const backdropConfirm = document.getElementById("modal-confirmar-exclusao");

  if (chkConfirm && btnConfirmOk) {
    chkConfirm.addEventListener("change", () => {
      btnConfirmOk.disabled = !chkConfirm.checked;
    });
  }
  if (btnConfirmOk) {
    btnConfirmOk.addEventListener("click", () => {
      if (chkConfirm && !chkConfirm.checked) return;
      fecharConfirmacaoExclusao(true);
    });
  }
  if (btnConfirmCancel) {
    btnConfirmCancel.addEventListener("click", () => fecharConfirmacaoExclusao(false));
  }
  if (backdropConfirm) {
    backdropConfirm.addEventListener("click", (ev) => {
      if (ev.target === backdropConfirm) fecharConfirmacaoExclusao(false);
    });
  }
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      fecharPopoverTema();
      if (_resolverConfirmacaoExclusao) {
        fecharConfirmacaoExclusao(false);
      }
    }
  });

  // Navegação do Calendário Mensal + Google Agenda na aba Cronograma
  const btnCalPrev = document.getElementById("btn-cal-prev");
  if (btnCalPrev) {
    btnCalPrev.addEventListener("click", () => {
      const dt = new Date(estado.calendario.ano, estado.calendario.mes - 1, 1);
      estado.calendario.ano = dt.getFullYear();
      estado.calendario.mes = dt.getMonth();
      renderizarCalendario();
    });
  }
  const btnCalNext = document.getElementById("btn-cal-next");
  if (btnCalNext) {
    btnCalNext.addEventListener("click", () => {
      const dt = new Date(estado.calendario.ano, estado.calendario.mes + 1, 1);
      estado.calendario.ano = dt.getFullYear();
      estado.calendario.mes = dt.getMonth();
      renderizarCalendario();
    });
  }
  const btnCalHoje = document.getElementById("btn-cal-hoje");
  if (btnCalHoje) {
    btnCalHoje.addEventListener("click", () => {
      const agora = new Date();
      estado.calendario.ano = agora.getFullYear();
      estado.calendario.mes = agora.getMonth();
      estado.calendario.diaSelecionado = formatarISODate(agora);
      renderizarCalendario();
      renderizarTarefas();
    });
  }
  const btnGoogleAgenda = document.getElementById("btn-abrir-google-agenda");
  if (btnGoogleAgenda) {
    btnGoogleAgenda.addEventListener("click", abrirGoogleAgendaPrincipal);
  }

  // Eventos do Modo Férias (conta configurada pós-login + rotação semanal)
  const selFerias = document.getElementById("filtro-tipo-ferias");
  if (selFerias) selFerias.addEventListener("change", renderizarFerias);
  const btnRenovarFerias = document.getElementById("btn-renovar-ferias");
  if (btnRenovarFerias) {
    btnRenovarFerias.addEventListener("click", async () => {
      try {
        const resp = await chamarAPI("/api/ferias/rotacionar", {
          method: "POST",
          body: JSON.stringify({}),
        });
        estado.ferias = resp.ferias || [];
        if (Array.isArray(resp.ferias_todos_ciclos)) {
          estado.feriasTodosCiclos = resp.ferias_todos_ciclos;
        }
        estado.feriasCicloAtivo = "semana";
        estado.feriasMeta = resp.ferias_meta || null;
        renderizarFerias();
        const tema = (estado.feriasMeta && estado.feriasMeta.tema_semana) || "nova semana";
        mostrarToast(`Curadoria renovada: ${tema}.`);
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }
  const btnConfigEmail = document.getElementById("btn-config-email");
  if (btnConfigEmail) btnConfigEmail.addEventListener("click", configurarEmailAluno);
  const btnEmailFerias = document.getElementById("btn-email-ferias");
  if (btnEmailFerias) btnEmailFerias.addEventListener("click", enviarRoteiroFeriasEmail);
  const btnYtConta = document.getElementById("btn-yt-conta");
  if (btnYtConta) {
    btnYtConta.addEventListener("click", () => {
      const mapaBuscaYt = {
        ingresso: "Vestibular ENEM Engenharia Civil Fisica Matematica Hidrostatica Geometria",
        basico: "Engenharia Civil Ciclo Basico Calculo Algebra Linear Mecanica Geral Estatica",
        profissionalizante: "Engenharia Civil Resistencia dos Materiais Mecanica dos Solos Hidraulica Concreto",
        avancado: "Engenharia Civil Fundacoes NBR 6122 Estruturas Metalicas Pontes Planejamento Obras",
      };
      const cicloYt = mapearPeriodoParaCicloUI(estado.periodoAtivo);
      abrirYouTubeEstudo(mapaBuscaYt[cicloYt] || mapaBuscaYt.profissionalizante);
    });
  }

  // Exportar PDF, Enviar por E-mail e WhatsApp (com flush obrigatório de auto-save — FURO-18)
  document.getElementById("btn-exportar-pdf").addEventListener("click", async () => {
    await garantirSalvamentoPendente();
    baixarPdfEstudoAtivo();
    mostrarToast("PDF do estudo exportado com sucesso.");
  });

  document.getElementById("btn-enviar-email").addEventListener("click", async () => {
    await garantirSalvamentoPendente();
    enviarEstudoPorEmail();
  });
  document.getElementById("btn-enviar-whatsapp").addEventListener("click", async () => {
    await garantirSalvamentoPendente();
    enviarEstudoPorWhatsApp();
  });

  // Alternar Status Revisado
  document.getElementById("btn-marcar-revisado").addEventListener("click", async () => {
    if (!estado.resumoAtivo) return;
    try {
      const resp = await chamarAPI("/api/antipdf/revisar", {
        method: "POST",
        body: JSON.stringify({ id: estado.resumoAtivo.id }),
      });
      await carregarEstado();
      exibirEstudioMediado(resp.resumo, { preservarEtapa: true });
      mostrarToast(resp.resumo.revisado ? "Marcado como revisado." : "Marcado para revisão.");
    } catch (e) {
      mostrarToast(e.message);
    }
  });

  // Autenticação: Login, Logout e Alternador de Tema na tela de login
  const formLogin = document.getElementById("form-login");
  if (formLogin) {
    formLogin.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const btnSubmit = document.getElementById("btn-login-submit");
      const errBox = document.getElementById("login-erro");
      const usuario = (document.getElementById("login-usuario").value || "").trim();
      const senha = document.getElementById("login-senha").value || "";

      if (errBox) {
        errBox.textContent = "";
        errBox.classList.add("hidden");
      }
      if (btnSubmit) {
        btnSubmit.disabled = true;
        const lbl = btnSubmit.querySelector(".auth-submit-label");
        if (lbl) lbl.textContent = "Verificando...";
      }

      try {
        const resp = await chamarAPI("/api/login", {
          method: "POST",
          body: JSON.stringify({ usuario, senha }),
        });
        document.getElementById("login-senha").value = "";
        mostrarAppPrincipal({ autenticado: true, usuario: resp.usuario });
        await carregarEstado();
        mostrarToast(`Bem-vindo, ${resp.usuario}.`);
      } catch (e) {
        if (errBox) {
          errBox.textContent = e.message;
          errBox.classList.remove("hidden");
        }
      } finally {
        if (btnSubmit) {
          btnSubmit.disabled = false;
          const lbl = btnSubmit.querySelector(".auth-submit-label");
          if (lbl) lbl.textContent = "Entrar";
        }
      }
    });
  }

  const btnToggleSenha = document.getElementById("btn-toggle-senha");
  if (btnToggleSenha) {
    btnToggleSenha.addEventListener("click", () => {
      const inp = document.getElementById("login-senha");
      const openIc = document.getElementById("icon-eye-open");
      const closedIc = document.getElementById("icon-eye-closed");
      if (!inp) return;
      const mostrar = inp.type === "password";
      inp.type = mostrar ? "text" : "password";
      if (openIc) openIc.classList.toggle("hidden", mostrar);
      if (closedIc) closedIc.classList.toggle("hidden", !mostrar);
    });
  }

  const btnLoginTheme = document.getElementById("btn-login-theme");
  if (btnLoginTheme) {
    btnLoginTheme.addEventListener("click", (ev) => {
      ev.stopPropagation();
      alternarPopoverTema(ev.currentTarget);
    });
  }

  const btnLogout = document.getElementById("btn-logout");
  if (btnLogout) {
    btnLogout.addEventListener("click", async () => {
      try {
        await chamarAPI("/api/logout", { method: "POST", body: JSON.stringify({}) });
      } catch (_) {
        // segue encerrando estado local mesmo se sessão já tiver expirado
      }
      estado.disciplinas = [];
      estado.tarefas = [];
      estado.resumos = [];
      estado.ferias = [];
      estado.feriasTodosCiclos = [];
      estado.guiaGlossario = null;
      estado.exemplos = [];
      estado._cargaInicialConcluida = false;
      estado._cacheTextoOriginal = {};
      estado._cacheEstudosDetalhe = {};
      estado._abasSujas = {};
      estado.resumoAtivo = null;
      mostrarTelaLogin("");
    });
  }

  if (typeof inicializarShellV3 === "function") {
    inicializarShellV3();
  }
  verificarSessaoEIniciar();
});


// ============================================================================
// IMP-013 — SHELL UX v3.0, BUSCA CMD+K, MEDIADOR PRISMA HITL & MOBILE
// ============================================================================

const estadoMediador = {
  aberto: false,
  historicoExpandido: false,
  mensagens: [
    {
      autor: "mediador",
      hora: "Agora",
      texto:
        "Sou o Tutor PRISMA (modo maiêutico offline). Nunca entrego cálculo pronto: escolha um chip abaixo ou descreva sua premissa física para avançarmos passo a passo.",
    },
  ],
  rascunhoHitl: null,
  prefs: {
    voz: false,
    discreto: false,
    motor: true,
    proativo: true,
    vozUri: "",
  },
};

function carregarPrefsMediador() {
  try {
    const raw = localStorage.getItem("prancheta_mediador_prefs");
    if (raw) {
      const parsed = JSON.parse(raw);
      estadoMediador.prefs = Object.assign({}, estadoMediador.prefs, parsed);
    }
  } catch (_) {
    // segue com padrões seguros offline
  }
}

function salvarPrefsMediador() {
  try {
    localStorage.setItem("prancheta_mediador_prefs", JSON.stringify(estadoMediador.prefs));
  } catch (_) {
    // modo privado sem storage
  }
}

function atualizarDataCurtaSidebar() {
  const el = document.getElementById("sidebar-data-curta");
  if (!el) return;
  const codPeriodo = String(estado.periodoAtivo || "P5").trim().toUpperCase();
  try {
    const agora = new Date();
    const dia = String(agora.getDate()).padStart(2, "0");
    const mesRaw = new Intl.DateTimeFormat("pt-BR", { month: "short" })
      .format(agora)
      .replace(/\./g, "")
      .trim();
    const mes = mesRaw ? mesRaw.charAt(0).toUpperCase() + mesRaw.slice(1, 3) : "";
    const diaMes = mes ? `${dia} ${mes}` : dia;
    el.textContent = `${codPeriodo} · ${diaMes}`;
  } catch (_) {
    el.textContent = codPeriodo;
  }
}

function sincronizarLabelPeriodoTopbar() {
  const lbl = document.getElementById("topbar-periodo-label");
  const calMes = document.getElementById("cal-mes-titulo");
  if (!lbl) return;
  if (calMes && calMes.textContent && calMes.textContent !== "Mês Ano") {
    const partes = calMes.textContent.trim().split(/\s+/);
    const mes = partes[0] ? partes[0].slice(0, 3) : "Mês";
    const ano = partes[partes.length - 1] || "";
    lbl.textContent = `${mes} ${ano}`.trim();
  }
}

function atualizarShellV3Dados() {
  atualizarDataCurtaSidebar();
  sincronizarLabelPeriodoTopbar();

  const hojeEtapaLbl = document.getElementById("hoje-etapa-ativa-label");
  if (hojeEtapaLbl) {
    hojeEtapaLbl.textContent = `Etapa Atual: ${obterMetaRotuloPeriodo(estado.periodoAtivo).medio} · Trocar Semestre`;
  }

  // 1. KPIs e Hero do Dashboard Hoje
  const totalHoras = (estado.disciplinas || []).reduce(
    (acc, d) => acc + (Number(d.horas_estudadas) || 0),
    0
  );
  const pendentes = (estado.tarefas || []).filter((t) => !t.concluida);
  const maturidade =
    (estado.perfilPrisma && Number(estado.perfilPrisma.maturidade_global)) || 0;

  const kpiHoras = document.getElementById("kpi-horas-estudadas");
  const kpiPend = document.getElementById("kpi-pendencias-ativas");
  const kpiMat = document.getElementById("kpi-maturidade-prisma");
  if (kpiHoras) kpiHoras.textContent = `${totalHoras.toFixed(1)}h`;
  if (kpiPend) kpiPend.textContent = String(pendentes.length);
  if (kpiMat) kpiMat.textContent = `${maturidade}%`;

  const heroTitle = document.getElementById("hoje-hero-titulo");
  const heroSub = document.getElementById("hoje-hero-sub");
  const heroBtn = document.getElementById("btn-hoje-acao-principal");
  const hojeStr = new Date().toISOString().split("T")[0];
  const proximas = pendentes
    .filter((t) => t.prazo)
    .sort((a, b) => String(a.prazo).localeCompare(String(b.prazo)));
  const proximaEntrega = proximas[0] || null;
  const ultimoEstudo = (estado.resumos || [])[0] || null;

  if (heroTitle && heroSub && heroBtn) {
    if (proximaEntrega && proximaEntrega.tipo === "Prova") {
      heroTitle.textContent = `Próxima Prova: ${proximaEntrega.titulo}`;
      heroSub.textContent = `${proximaEntrega.disciplina_nome || "Engenharia Civil"} · Prazo ${proximaEntrega.prazo} · ${pendentes.length} pendência(s) ativa(s).`;
      heroBtn.textContent = ultimoEstudo ? "Retomar Último Estudo" : "Abrir Estúdio & Lousas";
    } else if (ultimoEstudo) {
      heroTitle.textContent = `Retomar: ${ultimoEstudo.titulo}`;
      heroSub.textContent = `${ultimoEstudo.disciplina_nome || "Engenharia Civil"} · Domínio ${Number(ultimoEstudo.dominio_pct) || 0}% · Pronto para continuar no Estúdio.`;
      heroBtn.textContent = "Retomar Último Estudo";
    } else {
      heroTitle.textContent = "Pronto para começar o estudo de hoje";
      heroSub.textContent = "Capture uma lousa, PDF ou trecho de norma NBR para iniciar seu ciclo PRISMA.";
      heroBtn.textContent = "Abrir Estúdio & Lousas";
    }
  }

  // 2. Badge único de Cronograma (Sidebar + Mobile Mais)
  ["sidebar-tarefas-badge", "mobile-tarefas-badge"].forEach((id) => {
    const b = document.getElementById(id);
    if (!b) return;
    b.textContent = String(pendentes.length);
    b.classList.toggle("hidden", pendentes.length === 0);
  });

  // 3. Notificações (Provas e Entregas <= 7 dias)
  const limite7d = new Date();
  limite7d.setDate(limite7d.getDate() + 7);
  const limStr = limite7d.toISOString().split("T")[0];
  const criticas = proximas.filter((t) => t.prazo >= hojeStr && t.prazo <= limStr);
  const dot = document.getElementById("notif-badge-dot");
  if (dot) {
    dot.classList.toggle("hidden", criticas.length === 0 || !estadoMediador.prefs.proativo);
  }
  const listaNotif = document.getElementById("lista-notificacoes-popover");
  if (listaNotif) {
    if (criticas.length === 0) {
      listaNotif.innerHTML = `<p>Nenhuma prova ou entrega nos próximos 7 dias.</p>`;
    } else {
      listaNotif.innerHTML = criticas
        .slice(0, 5)
        .map(
          (t) => `
            <div class="health-row ${t.tipo === "Prova" ? "warn" : ""}">
              <strong>${escaparHTML(t.titulo)}</strong>
              <span>${escaparHTML(t.disciplina_nome || "")} · ${escaparHTML(t.tipo)} · Prazo ${escaparHTML(t.prazo)}</span>
            </div>
          `
        )
        .join("");
    }
  }

  // 4. Saúde & Buffer (LED verde OK / laranja Atenção somente em problema real — BUG-11)
  const buf = estado.bufferFotos;
  const limiteBuf = buf && Number(buf.limite) > 0 ? Number(buf.limite) : 0;
  const qtdFotos = buf ? Number(buf.usadas || 0) : 0;
  const espacoMb = buf ? Number(buf.espaco_mb || 0) : 0;
  const alertaBuffer = limiteBuf > 0 && qtdFotos >= Math.max(1, limiteBuf - 3);
  const led = document.getElementById("saude-led");
  const statusCurto = document.getElementById("saude-status-curto");
  if (led) {
    led.classList.toggle("warn", Boolean(alertaBuffer));
    led.classList.toggle("ok", !alertaBuffer);
  }
  if (statusCurto) {
    statusCurto.textContent = alertaBuffer ? "Atenção" : "OK";
  }

  const healthBody = document.getElementById("health-popover-body");
  if (healthBody) {
    const tituloBuffer =
      limiteBuf > 0
        ? `Buffer FIFO de Fotos (${qtdFotos}/${limiteBuf} · ${espacoMb} MB)`
        : `Acervo Local de Fotos (${qtdFotos} salva(s) · ${espacoMb} MB)`;
    healthBody.innerHTML = `
      <div class="health-row">
        <strong>SQLite Local (WAL)</strong>
        <span>Operacional · ${(estado.disciplinas || []).length} matérias e ${(estado.resumos || []).length} estudos salvos.</span>
      </div>
      <div class="health-row">
        <strong>Motor OCR Offline (RapidOCR)</strong>
        <span>Pronto para leitura de fotos de lousa e apostilas sem depender da nuvem.</span>
      </div>
      <div class="health-row ${alertaBuffer ? "warn" : ""}">
        <strong>${tituloBuffer}</strong>
        <span>${alertaBuffer ? "Próximo do limite: faça Backup JSON para arquivar fotos antigas antes da rotação FIFO." : "Espaço saudável. Fotos antigas rotacionam automaticamente preservando resumos e OCR."}</span>
      </div>
    `;
  }

  atualizarContextoMediador();
}

function atualizarContextoMediador() {
  const ctxEl = document.getElementById("mediador-context-label");
  if (!ctxEl) return;
  if (estado.resumoAtivo && estado.resumoAtivo.titulo) {
    ctxEl.textContent = `Estudo: ${estado.resumoAtivo.titulo.slice(0, 28)}`;
  } else {
    const tabAtiva = document.querySelector(".tab-panel.active");
    const id = tabAtiva ? tabAtiva.id : "tab-antipdf";
    if (id === "tab-antipdf") {
      const sub = (tabAtiva && tabAtiva.getAttribute("data-subview")) || "hoje";
      ctxEl.textContent = `Contexto: ${sub === "hoje" ? "Hoje" : sub === "estudio" ? "Estúdio" : "Biblioteca"}`;
    } else if (id === "tab-cronograma") {
      ctxEl.textContent = "Contexto: Cronograma";
    } else if (id === "tab-disciplinas") {
      ctxEl.textContent = "Contexto: Matérias";
    } else if (id === "tab-ferias") {
      ctxEl.textContent = "Contexto: Modo Férias";
    } else {
      ctxEl.textContent = "Contexto: Manual & Glossário";
    }
  }
}

function fecharPopoversSistema() {
  ["notificacoes-popover", "health-popover", "conta-popover"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.classList.add("hidden");
  });
  ["btn-notificacoes", "btn-sistema-saude", "btn-sistema-conta", "badge-versao-build"].forEach((id) => {
    const btn = document.getElementById(id);
    if (btn) btn.setAttribute("aria-expanded", "false");
  });
}

function alternarPopoverFlutuante(popoverId, anchorBtn) {
  const pop = document.getElementById(popoverId);
  if (!pop || !anchorBtn) return;
  const jaAberto = !pop.classList.contains("hidden");
  fecharPopoversSistema();
  fecharPopoverTema();
  if (jaAberto) return;

  pop.classList.remove("hidden");
  anchorBtn.setAttribute("aria-expanded", "true");
  const rect = anchorBtn.getBoundingClientRect();
  const popW = pop.offsetWidth || 320;
  const popH = pop.offsetHeight || 220;
  const margem = 12;

  let left = rect.right - popW;
  if (rect.left < 260) {
    left = rect.right + 8;
  }
  left = Math.max(margem, Math.min(left, window.innerWidth - popW - margem));
  let top = rect.bottom + 8;
  if (top + popH > window.innerHeight - margem) {
    top = Math.max(margem, rect.top - popH - 8);
  }
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}

// ============================================================================
// BUSCA RÁPIDA (CMD+K / CTRL+K)
// ============================================================================

function abrirModalBuscaRapida() {
  const modal = document.getElementById("modal-busca-rapida");
  const inp = document.getElementById("input-busca-rapida");
  if (!modal || !inp) return;
  fecharPopoversSistema();
  modal.classList.remove("hidden");
  inp.value = "";
  renderizarResultadosBuscaRapida("");
  setTimeout(() => inp.focus(), 20);
}

function fecharModalBuscaRapida() {
  const modal = document.getElementById("modal-busca-rapida");
  if (modal) modal.classList.add("hidden");
}

function renderizarResultadosBuscaRapida(termoRaw) {
  const box = document.getElementById("resultados-busca-rapida");
  if (!box) return;
  const termo = String(termoRaw || "").trim().toLowerCase();
  const itens = [];

  (estado.resumos || []).forEach((r) => {
    const alvo = `${r.titulo || ""} ${r.disciplina_nome || ""}`.toLowerCase();
    if (!termo || alvo.includes(termo)) {
      itens.push({
        tipo: "Estudo",
        titulo: r.titulo,
        sub: `${r.disciplina_nome || "Biblioteca"} · Domínio ${Number(r.dominio_pct) || 0}%`,
        acao: "estudo",
        ref: String(r.id),
      });
    }
  });

  (estado.disciplinas || []).forEach((d) => {
    const alvo = `${d.nome || ""} ${d.eixo || ""}`.toLowerCase();
    if (!termo || alvo.includes(termo)) {
      itens.push({
        tipo: "Matéria",
        titulo: d.nome,
        sub: `${d.semestre || ""} · ${d.eixo || ""}`,
        acao: "materia",
        ref: String(d.id),
      });
    }
  });

  (estado.tarefas || []).forEach((t) => {
    const alvo = `${t.titulo || ""} ${t.disciplina_nome || ""} ${t.tipo || ""}`.toLowerCase();
    if (!termo || alvo.includes(termo)) {
      itens.push({
        tipo: "Tarefa",
        titulo: t.titulo,
        sub: `${t.disciplina_nome || ""} · Prazo ${t.prazo || ""}`,
        acao: "tarefa",
        ref: String(t.id),
      });
    }
  });

  const glossario = (estado.guiaGlossario && estado.guiaGlossario.glossario) || [];
  glossario.forEach((g) => {
    const alvo = `${g.termo || ""} ${g.definicao || ""} ${g.categoria || ""}`.toLowerCase();
    if (termo && alvo.includes(termo)) {
      itens.push({
        tipo: "Glossário",
        titulo: g.termo,
        sub: g.categoria || "Termo técnico",
        acao: "glossario",
        ref: g.termo,
      });
    }
  });

  const recorte = itens.slice(0, 10);
  if (recorte.length === 0) {
    box.innerHTML = `<p class="section-meta">Nenhum resultado encontrado para "${escaparHTML(termoRaw)}".</p>`;
    return;
  }

  box.innerHTML = recorte
    .map(
      (it) => `
        <button type="button" class="quick-search-item" data-qs-action="${escaparHTML(it.acao)}" data-qs-ref="${escaparHTML(it.ref)}">
          <div>
            <div class="quick-search-item-title">${escaparHTML(it.titulo)}</div>
            <div class="quick-search-item-sub">${escaparHTML(it.sub)}</div>
          </div>
          <span class="micro-tag">${escaparHTML(it.tipo)}</span>
        </button>
      `
    )
    .join("");
}

// ============================================================================
// MEDIADOR PRISMA (PAINEL DIREITO 380PX LADO A LADO, HITL & VOZ WEB SPEECH API)
// ============================================================================

function alternarMediadorDrawer(forcarEstado) {
  const drawer = document.getElementById("mediador-drawer");
  const btn = document.getElementById("btn-toggle-mediador");
  if (!drawer) return;
  const abrir = typeof forcarEstado === "boolean" ? forcarEstado : drawer.classList.contains("hidden");
  estadoMediador.aberto = abrir;
  drawer.classList.toggle("hidden", !abrir);
  if (btn) {
    btn.classList.toggle("active", abrir);
    btn.setAttribute("aria-expanded", abrir ? "true" : "false");
  }
  if (abrir) {
    renderizarMediadorUI();
  }
}

function pararFalaMediador() {
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch (_) {
      // ignora erro em navegador sem TTS
    }
  }
  const btnStop = document.getElementById("btn-mediador-stop-tts");
  if (btnStop) btnStop.classList.add("hidden");
}

function falarTextoMediador(texto, forcarAmostra = false) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) {
    if (forcarAmostra) mostrarToast("Síntese de voz não disponível neste navegador.");
    return;
  }
  if (!forcarAmostra && (!estadoMediador.prefs.voz || estadoMediador.prefs.discreto)) {
    return;
  }
  pararFalaMediador();
  const utt = new SpeechSynthesisUtterance(String(texto || ""));
  utt.lang = "pt-BR";
  const vozes = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
  if (estadoMediador.prefs.vozUri) {
    const escolhida = vozes.find((v) => v.voiceURI === estadoMediador.prefs.vozUri);
    if (escolhida) utt.voice = escolhida;
  }
  const btnStop = document.getElementById("btn-mediador-stop-tts");
  utt.onstart = () => {
    if (btnStop) btnStop.classList.remove("hidden");
  };
  utt.onend = () => {
    if (btnStop) btnStop.classList.add("hidden");
  };
  utt.onerror = () => {
    if (btnStop) btnStop.classList.add("hidden");
  };
  window.speechSynthesis.speak(utt);
}

function popularVozesLocaisMediador() {
  const sel = document.getElementById("mediador-voice-select");
  if (!sel || typeof window === "undefined" || !("speechSynthesis" in window)) return;
  const vozes = (window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : []).filter((v) =>
    String(v.lang || "").toLowerCase().startsWith("pt")
  );
  if (vozes.length === 0) return;
  const atual = estadoMediador.prefs.vozUri;
  sel.innerHTML =
    `<option value="">Voz padrão do navegador (pt-BR)</option>` +
    vozes
      .map(
        (v) =>
          `<option value="${escaparHTML(v.voiceURI)}" ${v.voiceURI === atual ? "selected" : ""}>${escaparHTML(v.name)} (${escaparHTML(v.lang)})</option>`
      )
      .join("");
}

function sincronizarSwitchesMediador() {
  const mapa = [
    ["toggle-mediador-voz", estadoMediador.prefs.voz],
    ["toggle-mediador-discreto", estadoMediador.prefs.discreto],
    ["toggle-mediador-motor", estadoMediador.prefs.motor],
    ["toggle-mediador-proativo", estadoMediador.prefs.proativo],
  ];
  mapa.forEach(([id, val]) => {
    const el = document.getElementById(id);
    if (el) el.setAttribute("aria-checked", val ? "true" : "false");
  });
}

function renderizarMediadorUI() {
  const list = document.getElementById("mediador-messages");
  const btnHist = document.getElementById("btn-mediador-historico");
  const hitlSlot = document.getElementById("mediador-hitl-slot");
  if (!list) return;

  const total = estadoMediador.mensagens.length;
  const ocultas = Math.max(0, total - 2);
  if (btnHist) {
    if (ocultas > 0) {
      btnHist.classList.remove("hidden");
      btnHist.textContent = estadoMediador.historicoExpandido
        ? "Recolher histórico"
        : `Ver histórico (${ocultas} anteriores)`;
    } else {
      btnHist.classList.add("hidden");
    }
  }

  const visiveis = estadoMediador.historicoExpandido
    ? estadoMediador.mensagens
    : estadoMediador.mensagens.slice(-2);

  list.innerHTML = visiveis
    .map(
      (m) => `
        <div class="mediador-msg ${m.autor === "user" ? "user" : ""}">
          <span class="mediador-msg-meta">${m.autor === "user" ? "Você" : "Tutor PRISMA"} · ${escaparHTML(m.hora || "")}</span>
          <div>${escaparHTML(m.texto)}</div>
        </div>
      `
    )
    .join("");

  if (hitlSlot) {
    const d = estadoMediador.rascunhoHitl;
    if (!d) {
      hitlSlot.innerHTML = "";
    } else {
      hitlSlot.innerHTML = `
        <div class="hitl-draft-card" role="region" aria-label="Rascunho HITL aguardando confirmação">
          <span class="prisma-badge badge-prisma-input">Rascunho HITL · Aguardando sua confirmação</span>
          <strong>${escaparHTML(d.tituloCard)}</strong>
          <p>${escaparHTML(d.descricao)}</p>
          <div class="hitl-draft-actions">
            <button type="button" class="btn-subtle" data-hitl-action="cancel">Cancelar</button>
            <button type="button" class="btn-primary" data-hitl-action="confirm">Confirmar</button>
          </div>
        </div>
      `;
    }
  }
}

function registrarMensagemMediador(autor, texto) {
  const agora = new Date();
  const hora = `${String(agora.getHours()).padStart(2, "0")}:${String(agora.getMinutes()).padStart(2, "0")}`;
  estadoMediador.mensagens.push({ autor, hora, texto });
  renderizarMediadorUI();
  if (autor === "mediador") {
    falarTextoMediador(texto, false);
  }
}

function gerarRespostaSocraticaOffline(entrada) {
  const txt = String(entrada || "").trim();
  const low = txt.toLowerCase();
  const estudo = estado.resumoAtivo;
  const nomeEstudo = estudo ? estudo.titulo : "o tema atual";

  if (low.includes("revis") || low.includes("agend") || low.includes("tarefa")) {
    const disc = (estado.disciplinas || [])[0];
    const amanha = new Date();
    amanha.setDate(amanha.getDate() + 2);
    const prazoIso = amanha.toISOString().split("T")[0];
    const tituloSug = estudo ? `Revisão PRISMA: ${estudo.titulo}` : "Sessão de Revisão de Engenharia Civil";
    estadoMediador.rascunhoHitl = {
      tipo: "tarefa",
      tituloCard: `Agendar no Cronograma: ${tituloSug}`,
      descricao: `Matéria: ${(estudo && estudo.disciplina_nome) || (disc && disc.nome) || "Engenharia Civil"} · Prazo: ${prazoIso} · Duração: 45 min. Nada será gravado até você clicar em Confirmar.`,
      payload: {
        disciplina_id: (estudo && estudo.disciplina_id) || (disc && disc.id) || 1,
        titulo: tituloSug,
        tipo: "Leitura / Teoria",
        prazo: prazoIso,
        prioridade: "Média",
        tempo_estimado_min: 45,
      },
    };
    return "Preparei um rascunho de revisão no Cronograma abaixo. Revise os dados e clique em Confirmar se quiser gravar no SQLite.";
  }

  if (low.includes("si") || low.includes("unidade") || low.includes("mpa") || low.includes("kpa")) {
    return `Auditoria SI para ${nomeEstudo}: antes de substituir números, converta forças para kN (ou N), comprimentos para m (ou mm) e confira se tensões fecham em kPa (kN/m²) ou MPa (N/mm²). Qual grandeza do seu enunciado está fora da base?`;
  }

  if (low.includes("gabarito") || low.includes("resposta") || low.includes("resolva") || low.includes("calcule")) {
    return `Pelo protocolo anti-cola PRISMA (RN-017), não entrego o resultado pronto. Em ${nomeEstudo}, qual é a equação governante e qual hipótese de contorno você identificou primeiro?`;
  }

  return `Boa premissa sobre ${nomeEstudo}. Para validar seu raciocínio: (1) quais grandezas são dadas e em qual unidade do SI? (2) o que acontece fisicamente com o resultado se o denominador ou o vão dobrar?`;
}

async function executarAcaoChipMediador(chip) {
  if (chip === "pista") {
    registrarMensagemMediador("user", "Quero uma pista socrática graduada.");
    registrarMensagemMediador(
      "mediador",
      "Pista 1/3 (Leitura & Dados): isole as variáveis conhecidas, verifique as unidades no SI e formule em 1 frase qual fenômeno físico governa o equilíbrio antes de calcular."
    );
    return;
  }
  if (chip === "si") {
    registrarMensagemMediador("user", "Fazer auditoria de unidades SI.");
    registrarMensagemMediador("mediador", gerarRespostaSocraticaOffline("auditoria unidade si"));
    return;
  }
  if (chip === "revisao") {
    registrarMensagemMediador("user", "Sugerir revisão no Cronograma.");
    registrarMensagemMediador("mediador", gerarRespostaSocraticaOffline("agendar revisão"));
    return;
  }
  if (chip === "comando_ia") {
    if (estado.resumoAtivo && estado.resumoAtivo.id) {
      const btn = document.getElementById("btn-comando-ia-footer");
      if (btn) btn.click();
    } else {
      registrarMensagemMediador(
        "mediador",
        "Abra um estudo no Estúdio & Lousas (ou use o botão Prompt IA na aba Matérias) para gerar o Comando Socrático Soberano A1."
      );
    }
    return;
  }
  if (chip === "ponte") {
    if (estado.resumoAtivo && estado.resumoAtivo.id) {
      const btn = document.getElementById("btn-ponte-humana");
      if (btn) btn.click();
    } else {
      registrarMensagemMediador(
        "mediador",
        "Abra um estudo no Estúdio & Lousas para estruturar sua pergunta calibrada na Ponte com o Professor."
      );
    }
  }
}

async function confirmarRascunhoHitl() {
  const draft = estadoMediador.rascunhoHitl;
  if (!draft) return;
  try {
    if (draft.tipo === "tarefa") {
      await chamarAPI("/api/tarefas", {
        method: "POST",
        body: JSON.stringify(draft.payload),
      });
      estadoMediador.rascunhoHitl = null;
      await carregarEstado();
      registrarMensagemMediador("mediador", "Revisão confirmada e gravada no seu Cronograma.");
      mostrarToast("Revisão adicionada ao Cronograma via HITL.");
    }
  } catch (e) {
    mostrarToast(e.message || "Não foi possível gravar o rascunho.");
  }
}

function coletarTelemetriaLocalSugestao() {
  const tabAtiva = document.querySelector(".tab-panel.active");
  let contextoAba = tabAtiva ? tabAtiva.id : "tab-antipdf";
  if (contextoAba === "tab-antipdf" && tabAtiva) {
    const sub = tabAtiva.getAttribute("data-subview") || "hoje";
    contextoAba = `tab-antipdf:${sub}`;
  }
  const temaVisual = document.documentElement.getAttribute("data-theme") || "dark-ag";
  const w = typeof window !== "undefined" ? window.innerWidth || 1280 : 1280;
  const h = typeof window !== "undefined" ? window.innerHeight || 800 : 800;
  const tipoTela = w <= 560 ? "mobile" : w <= 960 ? "tablet" : "desktop";
  const qtdEstudos = Array.isArray(estado.resumos) ? estado.resumos.length : 0;
  const faixaUso = qtdEstudos <= 0 ? "0" : qtdEstudos <= 5 ? "1-5" : "6+";
  return {
    contexto_aba: contextoAba,
    tema_visual: temaVisual,
    dispositivo_viewport: `${tipoTela}-${w}x${h}`,
    faixa_uso_estudos: faixaUso,
    versao_app: "3.0.0-prisma",
  };
}

function atualizarResultadoSugestaoUI(textoFormatado, sugestaoObj) {
  const box = document.getElementById("sugestao-resultado-box");
  const ta = document.getElementById("sugestao-texto-formatado");
  const linkMailto = document.getElementById("link-mailto-sugestao");
  if (!box || !ta) return;
  ta.value = textoFormatado || "";
  box.classList.remove("hidden");

  if (linkMailto) {
    const suporte = String(estado.emailSuporte || "").trim();
    if (suporte && suporte.includes("@")) {
      const cat = (sugestaoObj && sugestaoObj.categoria) || "sugestao";
      const per = (sugestaoObj && sugestaoObj.periodo_ativo) || estado.periodoAtivo || "P5";
      const assunto = `[Prancheta Civil] Sugestão (${cat} · ${per})`;
      linkMailto.setAttribute(
        "href",
        `mailto:${encodeURIComponent(suporte)}?subject=${encodeURIComponent(assunto)}&body=${encodeURIComponent(textoFormatado || "")}`
      );
      linkMailto.classList.remove("hidden");
    } else {
      linkMailto.setAttribute("href", "#");
      linkMailto.classList.add("hidden");
    }
  }
}

function renderizarHistoricoSugestoesUI() {
  const list = document.getElementById("lista-historico-sugestoes");
  if (!list) return;
  const itens = Array.isArray(estado.sugestoesHistorico) ? estado.sugestoesHistorico : [];
  if (itens.length === 0) {
    list.innerHTML = `<p class="section-meta">Nenhuma sugestão registrada neste banco ainda.</p>`;
    return;
  }
  const rotCat = {
    ideia_funcionalidade: "Ideia de Funcionalidade",
    conteudo_materia_nbr: "Conteúdo / Norma NBR",
    usabilidade_tela: "Usabilidade / Layout",
    erro_bug_ocr: "Erro / OCR",
    elogio: "Elogio",
  };
  list.innerHTML = itens
    .slice(0, 10)
    .map((s) => {
      const partesAcad = [s.instituicao_aluno, s.unidade_aluno]
        .map((v) => String(v || "").trim())
        .filter(Boolean);
      const sufixoAcad = partesAcad.length ? ` · ${escaparHTML(partesAcad.join(" / "))}` : "";
      return `
        <div class="historico-sugestao-card">
          <div class="historico-sugestao-body">
            <span class="historico-sugestao-meta">${escaparHTML(rotCat[s.categoria] || s.categoria)} · Etapa ${escaparHTML(s.periodo_ativo || "P5")}${sufixoAcad} · ${escaparHTML(s.criado_em || "")}</span>
            <p class="historico-sugestao-relato">${escaparHTML(s.relato || "")}</p>
          </div>
          <button type="button" class="btn-subtle btn-sm" data-copiar-sugestao-id="${s.id}">
            Copiar
          </button>
        </div>
      `;
    })
    .join("");
}

function popularDatalistIesBrasil() {
  const dl = document.getElementById("datalist-ies-brasil");
  if (!dl) return;
  const lista = Array.isArray(estado.catalogoIes) ? estado.catalogoIes : [];
  dl.innerHTML = lista
    .map((item) => {
      const rot = item.rotulo || `${item.sigla} — ${item.nome} (${item.uf})`;
      return `<option value="${escaparHTML(rot)}"></option>`;
    })
    .join("");
}

function encontrarIesNoCatalogo(textoInst) {
  const alvo = String(textoInst || "").trim().toLowerCase();
  if (!alvo) return null;
  const lista = Array.isArray(estado.catalogoIes) ? estado.catalogoIes : [];
  const prefixoSigla = alvo.split("—")[0].trim();
  return (
    lista.find((i) => String(i.rotulo || "").trim().toLowerCase() === alvo) ||
    lista.find((i) => String(i.sigla || "").trim().toLowerCase() === alvo) ||
    lista.find((i) => String(i.nome || "").trim().toLowerCase() === alvo) ||
    (prefixoSigla
      ? lista.find((i) => String(i.sigla || "").trim().toLowerCase() === prefixoSigla)
      : null) ||
    null
  );
}

function atualizarDatalistUnidadesIes(textoInst) {
  const dlUnid = document.getElementById("datalist-unidades-ies");
  if (!dlUnid) return;
  const ies = encontrarIesNoCatalogo(textoInst);
  if (!ies || !Array.isArray(ies.unidades)) {
    dlUnid.innerHTML = "";
    return;
  }
  dlUnid.innerHTML = ies.unidades
    .map((u) => `<option value="${escaparHTML(u)}"></option>`)
    .join("");
}

async function abrirModalPerfilSugestoes() {
  fecharPopoversSistema();
  fecharPopoverTema();
  const modal = document.getElementById("modal-perfil-sugestoes");
  if (!modal) return;

  popularDatalistIesBrasil();

  const p = estado.perfilAluno || {};
  const inpNome = document.getElementById("perfil-nome-aluno");
  const inpEmail = document.getElementById("perfil-email-aluno");
  const inpInst = document.getElementById("perfil-instituicao-aluno");
  const inpUnid = document.getElementById("perfil-unidade-aluno");
  const inpRaTurma = document.getElementById("perfil-ra-turma-aluno");
  const selObj = document.getElementById("perfil-objetivo-aluno");
  const selPer = document.getElementById("perfil-periodo-ativo");
  const chkLgpd = document.getElementById("perfil-aceite-lgpd");
  const txtLgpd = document.getElementById("perfil-lgpd-aviso-texto");
  if (inpNome) inpNome.value = p.nome_aluno || "";
  if (inpEmail) inpEmail.value = p.email_aluno || estado.emailAluno || "";
  if (inpInst) {
    inpInst.value = p.instituicao_aluno || "";
    atualizarDatalistUnidadesIes(inpInst.value);
  }
  if (inpUnid) inpUnid.value = p.unidade_aluno || "";
  if (inpRaTurma) inpRaTurma.value = p.ra_turma_aluno || "";
  if (selObj) selObj.value = p.objetivo_aluno || "";
  if (selPer) selPer.value = p.periodo_ativo || estado.periodoAtivo || "P5";
  if (chkLgpd) chkLgpd.checked = String(p.aceite_lgpd_perfil || "0") === "1";
  if (txtLgpd) {
    txtLgpd.textContent = estado.notificacaoCoordAtiva
      ? "Transparência LGPD: autorizo o compartilhamento dos meus dados acadêmicos (nome, e-mail, faculdade/unidade e etapa) com a coordenação do projeto nesta instância hospedada."
      : "Transparência LGPD: autorizo o registro local e eventual compartilhamento dos meus dados acadêmicos (nome, e-mail, faculdade/unidade e etapa) caso o envio à coordenação seja habilitado nesta instância.";
  }

  const selDisc = document.getElementById("sugestao-disciplina-nome");
  if (selDisc) {
    const valAnt = selDisc.value || "";
    selDisc.innerHTML =
      `<option value="">Geral / Todas as matérias</option>` +
      (estado.disciplinas || [])
        .map((d) => `<option value="${escaparHTML(d.nome)}">${escaparHTML(d.nome)} (${escaparHTML(d.periodo_codigo || "P5")})</option>`)
        .join("");
    selDisc.value = valAnt;
  }

  const tel = coletarTelemetriaLocalSugestao();
  const telBox = document.getElementById("sugestao-telemetria-preview");
  if (telBox) {
    telBox.textContent = `Contexto automático: aba ${tel.contexto_aba} · tema ${tel.tema_visual} · tela ${tel.dispositivo_viewport} · acervo ${tel.faixa_uso_estudos} estudo(s) · v${tel.versao_app}`;
  }

  modal.classList.remove("hidden");

  try {
    const resp = await chamarAPI("/api/sugestoes");
    estado.sugestoesHistorico = resp.sugestoes || [];
    if (typeof resp.email_suporte === "string") {
      estado.emailSuporte = resp.email_suporte.trim();
    }
    renderizarHistoricoSugestoesUI();
  } catch (_) {
    renderizarHistoricoSugestoesUI();
  }
}

function fecharModalPerfilSugestoes() {
  const modal = document.getElementById("modal-perfil-sugestoes");
  if (modal) modal.classList.add("hidden");
}

function inicializarShellV3() {
  carregarPrefsMediador();
  sincronizarSwitchesMediador();
  popularVozesLocaisMediador();
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.onvoiceschanged = popularVozesLocaisMediador;
  }
  atualizarDataCurtaSidebar();

  // Estado inicial da Sidebar (persistido em localStorage)
  const shell = document.getElementById("app-shell");
  const btnSidebar = document.getElementById("btn-toggle-sidebar");
  let recolhida = false;
  try {
    recolhida = localStorage.getItem("prancheta_sidebar_collapsed") === "1";
  } catch (_) {
    recolhida = false;
  }
  if (shell && recolhida) {
    shell.classList.add("sidebar-collapsed");
    if (btnSidebar) btnSidebar.setAttribute("aria-expanded", "false");
  }
  if (btnSidebar && shell) {
    btnSidebar.addEventListener("click", () => {
      const novo = !shell.classList.contains("sidebar-collapsed");
      shell.classList.toggle("sidebar-collapsed", novo);
      btnSidebar.setAttribute("aria-expanded", novo ? "false" : "true");
      try {
        localStorage.setItem("prancheta_sidebar_collapsed", novo ? "1" : "0");
      } catch (_) {
        // ignora
      }
    });
  }

  // Navegação Sidebar (3 grupos)
  document.querySelectorAll(".sidebar-item[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.getAttribute("data-tab");
      const sub = btn.getAttribute("data-nav-view");
      if (tab === "tab-antipdf") {
        if (sub === "estudio" && estado.resumoAtivo) {
          ativarAbaPrincipal("tab-antipdf", "estudio");
          document.getElementById("estudar-home").classList.add("hidden");
          document.getElementById("antipdf-resultado-container").classList.remove("hidden");
        } else {
          abrirFormularioNovaIngestao(sub || "hoje");
        }
      } else {
        ativarAbaPrincipal(tab);
      }
    });
  });

  // Dashboard Hoje: ações rápidas
  const btnHojeAcao = document.getElementById("btn-hoje-acao-principal");
  if (btnHojeAcao) {
    btnHojeAcao.addEventListener("click", () => {
      const ultimo = (estado.resumos || [])[0];
      if (ultimo) {
        exibirEstudioMediado(ultimo);
      } else {
        abrirFormularioNovaIngestao("estudio");
      }
    });
  }
  const btnHojeMed = document.getElementById("btn-hoje-abrir-mediador");
  if (btnHojeMed) {
    btnHojeMed.addEventListener("click", () => alternarMediadorDrawer(true));
  }
  const kpiHoras = document.getElementById("kpi-card-horas");
  if (kpiHoras) {
    kpiHoras.addEventListener("click", () => abrirModalBancoHoras());
  }
  const btnMatBancoHoras = document.getElementById("btn-materias-banco-horas");
  if (btnMatBancoHoras) {
    btnMatBancoHoras.addEventListener("click", () => abrirModalBancoHoras());
  }
  const modalBancoHoras = document.getElementById("modal-banco-horas");
  const btnFecharBH = document.getElementById("btn-fechar-banco-horas");
  if (btnFecharBH) btnFecharBH.addEventListener("click", fecharModalBancoHoras);
  if (modalBancoHoras) {
    modalBancoHoras.addEventListener("click", async (ev) => {
      if (ev.target === modalBancoHoras) {
        fecharModalBancoHoras();
        return;
      }
      const btnAdd = ev.target.closest("[data-bh-add-min]");
      if (btnAdd) {
        const did = Number(btnAdd.getAttribute("data-bh-disc-id"));
        const mins = Number(btnAdd.getAttribute("data-bh-add-min") || 30);
        try {
          await chamarAPI("/api/disciplinas/horas", {
            method: "POST",
            body: JSON.stringify({ disciplina_id: did, minutos: mins }),
          });
          await carregarEstado();
          renderizarListaBancoHoras();
          mostrarToast(`+${mins} min registrados.`);
        } catch (e) {
          mostrarToast(e.message);
        }
        return;
      }
      const btnZerarUm = ev.target.closest("[data-bh-zerar-id]");
      if (btnZerarUm) {
        const did = Number(btnZerarUm.getAttribute("data-bh-zerar-id"));
        const nomeD = btnZerarUm.getAttribute("data-bh-disc-nome") || `Matéria #${did}`;
        const ok = await solicitarConfirmacaoExclusao({
          titulo: "Zerar horas desta matéria?",
          alvo: nomeD,
          aviso: "Apenas o contador de horas estudadas desta matéria voltará para 0.0h (estudos, lousas e tarefas permanecem intactos).",
          rotuloBotao: "Zerar horas da matéria",
        });
        if (!ok) return;
        try {
          await chamarAPI("/api/disciplinas/zerar-horas", {
            method: "POST",
            body: JSON.stringify({ confirmar: true, disciplina_id: did }),
          });
          await carregarEstado();
          renderizarListaBancoHoras();
          mostrarToast(`Horas de ${nomeD} zeradas para 0.0h.`);
        } catch (e) {
          mostrarToast(e.message);
        }
      }
    });
  }
  const btnBHIrMat = document.getElementById("btn-banco-horas-ir-materias");
  if (btnBHIrMat) {
    btnBHIrMat.addEventListener("click", () => {
      fecharModalBancoHoras();
      navegarParaVisaoV3("materias");
    });
  }
  const btnZerarTodas = document.getElementById("btn-zerar-todas-horas");
  if (btnZerarTodas) {
    btnZerarTodas.addEventListener("click", async () => {
      const ok = await solicitarConfirmacaoExclusao({
        titulo: "Zerar todas as horas estudadas?",
        alvo: "Todas as matérias da sua grade",
        aviso: "Todos os contadores voltarão para 0.0h. Nenhum estudo, foto de lousa, tarefa ou marco PRISMA será apagado.",
        rotuloBotao: "Zerar todas as horas",
      });
      if (!ok) return;
      try {
        await chamarAPI("/api/disciplinas/zerar-horas", {
          method: "POST",
          body: JSON.stringify({ confirmar: true }),
        });
        await carregarEstado();
        renderizarListaBancoHoras();
        mostrarToast("Banco de Horas reiniciado para 0.0h.");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }
  const kpiPendencias = document.getElementById("kpi-card-pendencias");
  if (kpiPendencias) {
    kpiPendencias.addEventListener("click", () => navegarParaVisaoV3("cronograma"));
  }
  const kpiMaturidade = document.getElementById("kpi-card-maturidade");
  if (kpiMaturidade) {
    kpiMaturidade.addEventListener("click", () => {
      const painelPrisma = document.getElementById("painel-prisma-etapas");
      if (painelPrisma) {
        const det = painelPrisma.querySelector("details.prisma-details-disclosure");
        if (det) det.open = true;
        if (typeof painelPrisma.scrollIntoView === "function") {
          painelPrisma.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }
    });
  }

  // Galeria Carrossel Animado de Lousas (controles, dots, abrir estudo e swipe)
  const btnCarrPrev = document.getElementById("btn-carrossel-prev");
  if (btnCarrPrev) {
    btnCarrPrev.addEventListener("click", () => {
      atualizarSlideCarrosselLousas(estadoCarrosselLousas.indice - 1);
    });
  }
  const btnCarrNext = document.getElementById("btn-carrossel-next");
  if (btnCarrNext) {
    btnCarrNext.addEventListener("click", () => {
      atualizarSlideCarrosselLousas(estadoCarrosselLousas.indice + 1);
    });
  }
  const btnCarrPlay = document.getElementById("btn-carrossel-autoplay");
  if (btnCarrPlay) {
    btnCarrPlay.addEventListener("click", () => alternarAutoplayCarrosselLousas());
  }
  const boxCarrossel = document.getElementById("galeria-lousas-carrossel");
  if (boxCarrossel) {
    boxCarrossel.addEventListener("click", (ev) => {
      const dotBtn = ev.target.closest("[data-carrossel-idx]");
      if (dotBtn) {
        atualizarSlideCarrosselLousas(Number(dotBtn.getAttribute("data-carrossel-idx")));
        return;
      }
      const openBtn = ev.target.closest("[data-carrossel-abrir-id]");
      if (openBtn) {
        abrirResumoSalvo(Number(openBtn.getAttribute("data-carrossel-abrir-id")));
        return;
      }
      const zoomBtn = ev.target.closest("[data-carrossel-ampliar-id]");
      if (zoomBtn) {
        abrirModalLightboxLousa(Number(zoomBtn.getAttribute("data-carrossel-ampliar-id")));
        return;
      }
      const delBtn = ev.target.closest("[data-carrossel-excluir-id]");
      if (delBtn) {
        excluirLousaComConfirmacao(Number(delBtn.getAttribute("data-carrossel-excluir-id")));
      }
    });
    boxCarrossel.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        const mediaEl = ev.target.closest(".lousas-carousel-media[data-carrossel-ampliar-id]");
        if (mediaEl) {
          ev.preventDefault();
          abrirModalLightboxLousa(Number(mediaEl.getAttribute("data-carrossel-ampliar-id")));
        }
      }
    });
    boxCarrossel.addEventListener(
      "touchstart",
      (ev) => {
        if (ev.touches && ev.touches.length === 1) {
          estadoCarrosselLousas.touchStartX = ev.touches[0].clientX;
        }
      },
      { passive: true }
    );
    boxCarrossel.addEventListener(
      "touchend",
      (ev) => {
        if (
          estadoCarrosselLousas.touchStartX !== null &&
          ev.changedTouches &&
          ev.changedTouches.length === 1
        ) {
          const dx = ev.changedTouches[0].clientX - estadoCarrosselLousas.touchStartX;
          estadoCarrosselLousas.touchStartX = null;
          if (Math.abs(dx) >= 36) {
            atualizarSlideCarrosselLousas(
              estadoCarrosselLousas.indice + (dx < 0 ? 1 : -1)
            );
          }
        }
      },
      { passive: true }
    );
  }

  // Fecha menu suspenso "Mais ações" ao clicar fora ou escolher uma ação
  document.addEventListener("click", (ev) => {
    const menuSec = document.getElementById("reader-acoes-secundarias");
    if (!menuSec || !menuSec.open) return;
    if (!menuSec.contains(ev.target) || ev.target.closest(".reader-secondary-items button")) {
      menuSec.open = false;
    }
  });
  const btnHojeTrocarEtapa = document.getElementById("btn-hoje-trocar-etapa");
  if (btnHojeTrocarEtapa) {
    btnHojeTrocarEtapa.addEventListener("click", () => {
      ativarAbaPrincipal("tab-disciplinas");
      const regua = document.getElementById("regua-periodos-jornada");
      if (regua) {
        regua.focus({ preventScroll: true });
        if (typeof regua.scrollIntoView === "function") {
          regua.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      }
    });
  }

  const btnHojePerfilSug = document.getElementById("btn-hoje-perfil-sugestoes");
  if (btnHojePerfilSug) {
    btnHojePerfilSug.addEventListener("click", abrirModalPerfilSugestoes);
  }
  const btnSysPerfilSug = document.getElementById("btn-sistema-perfil-sugestoes");
  if (btnSysPerfilSug) {
    btnSysPerfilSug.addEventListener("click", abrirModalPerfilSugestoes);
  }
  const btnFecharPerfilSug = document.getElementById("btn-fechar-perfil-sugestoes");
  if (btnFecharPerfilSug) {
    btnFecharPerfilSug.addEventListener("click", fecharModalPerfilSugestoes);
  }
  const modalPerfilSug = document.getElementById("modal-perfil-sugestoes");
  if (modalPerfilSug) {
    modalPerfilSug.addEventListener("click", (ev) => {
      if (ev.target === modalPerfilSug) fecharModalPerfilSugestoes();
    });
  }

  const inpInstPerfil = document.getElementById("perfil-instituicao-aluno");
  if (inpInstPerfil) {
    const syncUnidades = () => atualizarDatalistUnidadesIes(inpInstPerfil.value);
    inpInstPerfil.addEventListener("input", syncUnidades);
    inpInstPerfil.addEventListener("change", syncUnidades);
  }

  const formPerfilAluno = document.getElementById("form-perfil-aluno");
  if (formPerfilAluno) {
    formPerfilAluno.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const btnSalvarP = document.getElementById("btn-salvar-perfil-aluno");
      if (btnSalvarP) btnSalvarP.disabled = true;
      try {
        const chkLgpd = document.getElementById("perfil-aceite-lgpd");
        const unidEl = document.getElementById("perfil-unidade-aluno");
        const raTurmaEl = document.getElementById("perfil-ra-turma-aluno");
        await chamarAPI("/api/configuracoes", {
          method: "POST",
          body: JSON.stringify({
            nome_aluno: (document.getElementById("perfil-nome-aluno").value || "").trim(),
            email_aluno: (document.getElementById("perfil-email-aluno").value || "").trim(),
            instituicao_aluno: (document.getElementById("perfil-instituicao-aluno").value || "").trim(),
            unidade_aluno: unidEl ? (unidEl.value || "").trim() : "",
            ra_turma_aluno: raTurmaEl ? (raTurmaEl.value || "").trim() : "",
            objetivo_aluno: document.getElementById("perfil-objetivo-aluno").value || "",
            periodo_ativo: document.getElementById("perfil-periodo-ativo").value || estado.periodoAtivo || "P5",
            aceite_lgpd_perfil: Boolean(chkLgpd && chkLgpd.checked),
          }),
        });
        await carregarEstado();
        mostrarToast("Perfil do estudante salvo localmente.");
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        if (btnSalvarP) btnSalvarP.disabled = false;
      }
    });
  }

  const formSugestao = document.getElementById("form-sugestao-melhoria");
  if (formSugestao) {
    formSugestao.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const btnReg = document.getElementById("btn-registrar-sugestao");
      if (btnReg) btnReg.disabled = true;
      try {
        const tel = coletarTelemetriaLocalSugestao();
        const unidEl = document.getElementById("perfil-unidade-aluno");
        const resp = await chamarAPI("/api/sugestoes", {
          method: "POST",
          body: JSON.stringify({
            nome_aluno: (document.getElementById("perfil-nome-aluno").value || "").trim(),
            email_aluno: (document.getElementById("perfil-email-aluno").value || "").trim(),
            instituicao_aluno: (document.getElementById("perfil-instituicao-aluno").value || "").trim(),
            unidade_aluno: unidEl ? (unidEl.value || "").trim() : "",
            objetivo_aluno: document.getElementById("perfil-objetivo-aluno").value || "",
            periodo_ativo: document.getElementById("perfil-periodo-ativo").value || estado.periodoAtivo || "P5",
            categoria: document.getElementById("sugestao-categoria").value,
            impacto: document.getElementById("sugestao-impacto").value,
            area_app: document.getElementById("sugestao-area-app").value,
            disciplina_nome: document.getElementById("sugestao-disciplina-nome").value,
            relato: (document.getElementById("sugestao-relato").value || "").trim(),
            aceita_retorno: Boolean(document.getElementById("sugestao-aceita-retorno").checked),
            ...tel,
          }),
        });
        document.getElementById("sugestao-relato").value = "";
        if (typeof resp.email_suporte === "string") {
          estado.emailSuporte = resp.email_suporte.trim();
        }
        atualizarResultadoSugestaoUI(resp.texto_formatado, resp.sugestao);
        const histResp = await chamarAPI("/api/sugestoes");
        estado.sugestoesHistorico = histResp.sugestoes || [];
        renderizarHistoricoSugestoesUI();
        await carregarEstado();
        mostrarToast("Sugestão salva no SQLite e formatada para cópia.");
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        if (btnReg) btnReg.disabled = false;
      }
    });
  }

  // IMP-019: Sync Offline PC <-> Celular (v3.1), Virada Guiada de Semestre & Raio-X Pré-Requisitos
  function abrirModalSyncOffline() {
    fecharPopoversSistema();
    const resBox = document.getElementById("sync-resultado-box");
    if (resBox) resBox.classList.add("hidden");
    const mod = document.getElementById("modal-sync-offline");
    if (mod) mod.classList.remove("hidden");
  }

  const btnContaSync = document.getElementById("btn-conta-sync-offline");
  const btnHojeSync = document.getElementById("btn-hoje-sync-offline");
  const btnFecharSync = document.getElementById("btn-fechar-sync-offline");
  const modalSync = document.getElementById("modal-sync-offline");
  if (btnContaSync) btnContaSync.addEventListener("click", abrirModalSyncOffline);
  if (btnHojeSync) btnHojeSync.addEventListener("click", abrirModalSyncOffline);
  if (btnFecharSync && modalSync) {
    btnFecharSync.addEventListener("click", () => modalSync.classList.add("hidden"));
  }

  const btnSyncExportar = document.getElementById("btn-sync-exportar-pacote");
  if (btnSyncExportar) {
    btnSyncExportar.addEventListener("click", async () => {
      try {
        const pacote = await chamarAPI("/api/sync/exportar");
        const blob = new Blob([JSON.stringify(pacote, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        const dataCurta = new Date().toISOString().slice(0, 10);
        a.href = url;
        a.download = `prancheta_pc_${dataCurta}.prancheta-sync.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(() => URL.revokeObjectURL(url), 1500);
        mostrarToast("Pacote .prancheta-sync.json (v3.1) exportado.");
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }

  const btnSyncImportar = document.getElementById("btn-sync-importar-pacote");
  if (btnSyncImportar) {
    btnSyncImportar.addEventListener("click", async () => {
      const inp = document.getElementById("input-sync-importar");
      const arq = inp && inp.files && inp.files[0];
      if (!arq) {
        mostrarToast("Selecione um arquivo .prancheta-sync.json para mesclar.");
        return;
      }
      btnSyncImportar.disabled = true;
      try {
        const texto = await arq.text();
        const pacoteObj = JSON.parse(texto);
        const resp = await chamarAPI("/api/sync/mesclar", {
          method: "POST",
          body: JSON.stringify({ pacote: pacoteObj }),
        });
        const avisoSync = formatarAvisoResultadoSync(resp);
        const resBox = document.getElementById("sync-resultado-box");
        if (resBox) {
          resBox.textContent = avisoSync.textoBox;
          resBox.classList.remove("hidden");
        }
        inp.value = "";
        await carregarEstado({ forcarCompleto: true });
        mostrarToast(avisoSync.textoToast);
      } catch (e) {
        mostrarToast("Falha na sincronização: " + e.message);
      } finally {
        btnSyncImportar.disabled = false;
      }
    });
  }

  const btnAbrirVirada = document.getElementById("btn-abrir-virada-semestre");
  const modalVirada = document.getElementById("modal-virada-semestre");
  const btnFecharVirada = document.getElementById("btn-fechar-virada-semestre");
  if (btnAbrirVirada && modalVirada) {
    btnAbrirVirada.addEventListener("click", () => {
      const atual = String(estado.periodoAtivo || "P5").trim().toUpperCase();
      const idx = PERIODOS_CODIGOS_ORDEM.indexOf(atual);
      const sugerido =
        idx >= 0 && idx < PERIODOS_CODIGOS_ORDEM.length - 1
          ? PERIODOS_CODIGOS_ORDEM[idx + 1]
          : "P6";
      const selProx = document.getElementById("virada-proximo-periodo");
      if (selProx) selProx.value = sugerido;
      const chkConc = document.getElementById("chk-virada-concluir-atuais");
      if (chkConc) chkConc.checked = true;
      const chkConf = document.getElementById("chk-virada-confirmar");
      if (chkConf) chkConf.checked = false;
      const infoEl = document.getElementById("virada-etapa-atual-info");
      if (infoEl) {
        infoEl.textContent =
          `Etapa atual: ${obterMetaRotuloPeriodo(atual).medio}. ` +
          `Seus estudos, fotos de lousa, horas acumuladas e maturidade PRISMA permanecem intactos.`;
      }
      modalVirada.classList.remove("hidden");
    });
  }
  if (btnFecharVirada && modalVirada) {
    btnFecharVirada.addEventListener("click", () => modalVirada.classList.add("hidden"));
  }

  const btnExecVirada = document.getElementById("btn-executar-virada-semestre");
  if (btnExecVirada) {
    btnExecVirada.addEventListener("click", async () => {
      const chkConf = document.getElementById("chk-virada-confirmar");
      if (!chkConf || !chkConf.checked) {
        mostrarToast("Marque a caixa de confirmação antes de virar o semestre.");
        return;
      }
      const selProx = document.getElementById("virada-proximo-periodo");
      const chkConc = document.getElementById("chk-virada-concluir-atuais");
      btnExecVirada.disabled = true;
      try {
        const resp = await chamarAPI("/api/disciplinas/virada-semestre", {
          method: "POST",
          body: JSON.stringify({
            confirmar: true,
            proximo_periodo: selProx ? selProx.value : "P6",
            concluir_cursando_atual: Boolean(!chkConc || chkConc.checked),
          }),
        });
        if (modalVirada) modalVirada.classList.add("hidden");
        await carregarEstado();
        mostrarToast(
          `Semestre avançado para ${resp.periodo_novo}: ${(resp.concluidas || []).length} concluída(s) e ${(resp.adicionadas || []).length} nova(s) matéria(s).`
        );
      } catch (e) {
        mostrarToast(e.message);
      } finally {
        btnExecVirada.disabled = false;
      }
    });
  }

  const btnAbrirRaiox = document.getElementById("btn-abrir-raiox-prereq");
  const modalRaiox = document.getElementById("modal-raiox-prereq");
  const btnFecharRaiox = document.getElementById("btn-fechar-raiox-prereq");
  if (btnFecharRaiox && modalRaiox) {
    btnFecharRaiox.addEventListener("click", () => modalRaiox.classList.add("hidden"));
  }
  if (btnAbrirRaiox && modalRaiox) {
    btnAbrirRaiox.addEventListener("click", async () => {
      const resEl = document.getElementById("raiox-prereq-resumo");
      const alEl = document.getElementById("raiox-prereq-alertas");
      const grEl = document.getElementById("raiox-prereq-grade");
      if (resEl) resEl.textContent = "Analisando dependências P0–P10...";
      if (alEl) alEl.innerHTML = "";
      if (grEl) grEl.innerHTML = "";
      modalRaiox.classList.remove("hidden");
      try {
        const resp = await chamarAPI("/api/disciplinas/grafo-prerequisitos");
        const r = resp.resumo || {};
        if (resEl) {
          resEl.textContent =
            `Etapa ativa: ${resp.periodo_ativo} · ${r.total_cadastradas || 0} matéria(s) na sua grade (${r.total_nos || 0} na matriz P0–P10) · ` +
            `${r.total_arestas || 0} vínculo(s) de pré-requisito · ${r.total_alertas || 0} alerta(s) de base pendente.`;
        }
        const alertas = resp.alertas || [];
        if (alEl) {
          alEl.innerHTML = alertas.length
            ? alertas
                .map((a) => {
                  const p0 = (a.prerequisitos_pendentes && a.prerequisitos_pendentes[0]) || "";
                  return (
                    `<div class="raiox-alerta-item">` +
                    `<span>${escaparHTML(a.mensagem)}</span>` +
                    (p0
                      ? `<button type="button" class="btn-subtle btn-sm" data-ir-prereq-materia="${escaparHTML(p0)}">Ver Base: ${escaparHTML(p0)}</button>`
                      : "") +
                    `</div>`
                  );
                })
                .join("")
            : `<div class="raiox-alerta-item"><span>Todas as disciplinas atualmente em curso estão com pré-requisitos concluídos ou são matérias de base.</span></div>`;
        }
        if (grEl) {
          const porPeriodo = {};
          (resp.nos || []).forEach((n) => {
            const p = n.periodo_codigo || "P5";
            if (!porPeriodo[p]) porPeriodo[p] = [];
            porPeriodo[p].push(n);
          });
          const rotuloStatus = {
            concluida: "Concluída",
            cursando: "Cursando",
            planejada: "Planejada",
            nao_cadastrada: "DCN Disponível",
          };
          const ordem = [...PERIODOS_CODIGOS_ORDEM, "ELETIVA"].filter((p) => porPeriodo[p] && porPeriodo[p].length);
          grEl.innerHTML = ordem
            .map((p) => {
              const cards = porPeriodo[p]
                .map((n) => {
                  const prs = (n.prerequisitos || []).length
                    ? `Pré-req: ${n.prerequisitos.map(escaparHTML).join(", ")}`
                    : "Base inicial (sem pré-requisito)";
                  return (
                    `<div class="raiox-no-card">` +
                    `<span class="raiox-no-status">${escaparHTML(rotuloStatus[n.status_grade] || n.status_grade)}</span>` +
                    `<div><strong>${escaparHTML(n.nome)}</strong></div>` +
                    `<div class="section-meta">${prs}</div>` +
                    `</div>`
                  );
                })
                .join("");
              return (
                `<div class="raiox-periodo-group">` +
                `<h3 class="raiox-periodo-title">${escaparHTML(obterMetaRotuloPeriodo(p).medio)}</h3>` +
                `<div class="raiox-nos-grid">${cards}</div>` +
                `</div>`
              );
            })
            .join("");
        }
      } catch (e) {
        if (resEl) resEl.textContent = e.message;
      }
    });
  }

  const btnCopiarSugestao = document.getElementById("btn-copiar-sugestao-formatada");
  if (btnCopiarSugestao) {
    btnCopiarSugestao.addEventListener("click", async () => {
      const ta = document.getElementById("sugestao-texto-formatado");
      const txt = ta ? (ta.value || "").trim() : "";
      if (!txt) return;
      await navigator.clipboard.writeText(txt);
      mostrarToast("Sugestão formatada copiada para a área de transferência.");
    });
  }

  // Topbar: Período sincronizado ao calendário
  const btnPerPrev = document.getElementById("btn-periodo-prev");
  const btnPerNext = document.getElementById("btn-periodo-next");
  if (btnPerPrev) {
    btnPerPrev.addEventListener("click", () => {
      const calPrev = document.getElementById("btn-cal-prev");
      if (calPrev) calPrev.click();
      sincronizarLabelPeriodoTopbar();
    });
  }
  if (btnPerNext) {
    btnPerNext.addEventListener("click", () => {
      const calNext = document.getElementById("btn-cal-next");
      if (calNext) calNext.click();
      sincronizarLabelPeriodoTopbar();
    });
  }

  // Topbar: Busca Rápida + Cmd+K / Ctrl+K
  const btnBusca = document.getElementById("btn-busca-rapida");
  if (btnBusca) btnBusca.addEventListener("click", abrirModalBuscaRapida);
  const btnFecharBusca = document.getElementById("btn-fechar-busca-rapida");
  if (btnFecharBusca) btnFecharBusca.addEventListener("click", fecharModalBuscaRapida);
  const inpBusca = document.getElementById("input-busca-rapida");
  if (inpBusca) {
    inpBusca.addEventListener("input", () => renderizarResultadosBuscaRapida(inpBusca.value));
  }
  document.addEventListener("keydown", (ev) => {
    if ((ev.metaKey || ev.ctrlKey) && String(ev.key).toLowerCase() === "k") {
      ev.preventDefault();
      abrirModalBuscaRapida();
    } else if (ev.key === "Escape") {
      fecharModalBuscaRapida();
      fecharModalPerfilSugestoes();
      fecharPopoversSistema();
      const mais = document.getElementById("mobile-mais-sheet");
      if (mais) mais.classList.add("hidden");
    }
  });

  // Topbar: + Novo Estudo, Notificações e Mediador
  const btnNovoTop = document.getElementById("btn-topbar-novo-estudo");
  if (btnNovoTop) {
    btnNovoTop.addEventListener("click", () => abrirFormularioNovaIngestao("estudio"));
  }
  const btnNotif = document.getElementById("btn-notificacoes");
  if (btnNotif) {
    btnNotif.addEventListener("click", (ev) => {
      ev.stopPropagation();
      alternarPopoverFlutuante("notificacoes-popover", ev.currentTarget);
    });
  }
  const btnFecharNotif = document.getElementById("btn-fechar-notificacoes");
  if (btnFecharNotif) btnFecharNotif.addEventListener("click", fecharPopoversSistema);

  const btnToggleMed = document.getElementById("btn-toggle-mediador");
  if (btnToggleMed) btnToggleMed.addEventListener("click", () => alternarMediadorDrawer());
  const btnFecharMed = document.getElementById("btn-mediador-fechar");
  if (btnFecharMed) btnFecharMed.addEventListener("click", () => alternarMediadorDrawer(false));

  // Lightbox de Inspeção & Zoom de Lousas (100%–300% + Esc / Setas)
  const modalLightbox = document.getElementById("modal-lightbox-lousa");
  const btnLbFechar = document.getElementById("btn-lightbox-fechar");
  const btnLbPrev = document.getElementById("btn-lightbox-prev");
  const btnLbNext = document.getElementById("btn-lightbox-next");
  const btnLbOut = document.getElementById("btn-lightbox-zoom-out");
  const btnLbReset = document.getElementById("btn-lightbox-zoom-reset");
  const btnLbIn = document.getElementById("btn-lightbox-zoom-in");
  const btnLbAbrir = document.getElementById("btn-lightbox-abrir-estudo");
  const btnLbExcluir = document.getElementById("btn-lightbox-excluir");
  if (btnLbFechar) btnLbFechar.addEventListener("click", fecharModalLightboxLousa);
  if (modalLightbox) {
    modalLightbox.addEventListener("click", (ev) => {
      if (ev.target === modalLightbox) fecharModalLightboxLousa();
    });
  }
  if (btnLbPrev) btnLbPrev.addEventListener("click", () => navegarLightboxLousa(-1));
  if (btnLbNext) btnLbNext.addEventListener("click", () => navegarLightboxLousa(1));
  if (btnLbOut) {
    btnLbOut.addEventListener("click", () =>
      aplicarZoomLightboxLousa(estadoLightboxLousa.zoomPct - 50)
    );
  }
  if (btnLbReset) btnLbReset.addEventListener("click", () => aplicarZoomLightboxLousa(100));
  if (btnLbIn) {
    btnLbIn.addEventListener("click", () =>
      aplicarZoomLightboxLousa(estadoLightboxLousa.zoomPct + 50)
    );
  }
  if (btnLbAbrir) {
    btnLbAbrir.addEventListener("click", () => {
      const rid = estadoLightboxLousa.resumoId;
      fecharModalLightboxLousa();
      if (rid) abrirResumoSalvo(Number(rid));
    });
  }
  if (btnLbExcluir) {
    btnLbExcluir.addEventListener("click", () => {
      if (estadoLightboxLousa.resumoId) {
        excluirLousaComConfirmacao(Number(estadoLightboxLousa.resumoId));
      }
    });
  }
  document.addEventListener("keydown", (ev) => {
    if (!estadoLightboxLousa.aberto) return;
    if (ev.key === "Escape") {
      fecharModalLightboxLousa();
    } else if (ev.key === "ArrowLeft") {
      navegarLightboxLousa(-1);
    } else if (ev.key === "ArrowRight") {
      navegarLightboxLousa(1);
    }
  });

  // Rodapé Sistema: Saúde & Buffer, Pílula Versão+Build, Verificador Update e Backup & Conta
  inicializarBannerAutonomiaLocalUI();
  const btnSaude = document.getElementById("btn-sistema-saude");
  if (btnSaude) {
    btnSaude.addEventListener("click", (ev) => {
      ev.stopPropagation();
      alternarPopoverFlutuante("health-popover", ev.currentTarget);
    });
  }
  const btnVersaoBuild = document.getElementById("badge-versao-build");
  if (btnVersaoBuild) {
    btnVersaoBuild.addEventListener("click", (ev) => {
      ev.stopPropagation();
      alternarPopoverFlutuante("health-popover", ev.currentTarget);
    });
  }
  const btnVerifUpdate = document.getElementById("btn-verificar-update");
  if (btnVerifUpdate) {
    btnVerifUpdate.addEventListener("click", () =>
      executarVerificacaoUpdateUI({ silencioso: false })
    );
  }
  const toggleUpdSemanal = document.getElementById("toggle-update-semanal");
  if (toggleUpdSemanal) {
    toggleUpdSemanal.addEventListener("click", async () => {
      const atualAtivo =
        estado.sistemaBuild && String(estado.sistemaBuild.verificar_update_semanal) === "1";
      const novoValor = atualAtivo ? "0" : "1";
      try {
        const resp = await chamarAPI("/api/configuracoes", {
          method: "POST",
          body: JSON.stringify({ verificar_update_semanal: novoValor }),
        });
        if (resp.sistema_build) {
          estado.sistemaBuild = resp.sistema_build;
        } else if (estado.sistemaBuild) {
          estado.sistemaBuild.verificar_update_semanal = novoValor;
        }
        sincronizarBadgeVersaoBuildUI();
        mostrarToast(
          novoValor === "1"
            ? "Checagem semanal (opt-in) ativada no modo standalone."
            : "Checagem semanal desativada (apenas verificação manual)."
        );
      } catch (e) {
        mostrarToast(e.message);
      }
    });
  }
  const btnFecharHealth = document.getElementById("btn-fechar-health");
  if (btnFecharHealth) btnFecharHealth.addEventListener("click", fecharPopoversSistema);

  const btnConta = document.getElementById("btn-sistema-conta");
  if (btnConta) {
    btnConta.addEventListener("click", (ev) => {
      ev.stopPropagation();
      alternarPopoverFlutuante("conta-popover", ev.currentTarget);
    });
  }
  const btnFecharConta = document.getElementById("btn-fechar-conta");
  if (btnFecharConta) btnFecharConta.addEventListener("click", fecharPopoversSistema);

  const btnContaRest = document.getElementById("btn-conta-restaurar");
  if (btnContaRest) {
    btnContaRest.addEventListener("click", () => {
      fecharPopoversSistema();
      const inp = document.getElementById("input-restaurar-backup");
      if (inp) inp.click();
    });
  }

  // Mediador PRISMA: configurações, switches .ios-toggle, voz, histórico e chat
  const btnMedCfg = document.getElementById("btn-mediador-config");
  const paneCfg = document.getElementById("mediador-settings-pane");
  if (btnMedCfg && paneCfg) {
    btnMedCfg.addEventListener("click", () => {
      const abrir = paneCfg.classList.contains("hidden");
      paneCfg.classList.toggle("hidden", !abrir);
      btnMedCfg.classList.toggle("active", abrir);
      btnMedCfg.setAttribute("aria-expanded", abrir ? "true" : "false");
    });
  }

  const mapaToggles = [
    ["toggle-mediador-voz", "voz"],
    ["toggle-mediador-discreto", "discreto"],
    ["toggle-mediador-motor", "motor"],
    ["toggle-mediador-proativo", "proativo"],
  ];
  mapaToggles.forEach(([id, chave]) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("click", () => {
      estadoMediador.prefs[chave] = !estadoMediador.prefs[chave];
      if (chave === "discreto" && estadoMediador.prefs.discreto) {
        pararFalaMediador();
      }
      sincronizarSwitchesMediador();
      salvarPrefsMediador();
      atualizarShellV3Dados();
    });
  });

  const selVoz = document.getElementById("mediador-voice-select");
  if (selVoz) {
    selVoz.addEventListener("change", () => {
      estadoMediador.prefs.vozUri = selVoz.value || "";
      salvarPrefsMediador();
    });
  }
  const btnAmostra = document.getElementById("btn-mediador-ouvir-amostra");
  if (btnAmostra) {
    btnAmostra.addEventListener("click", () => {
      falarTextoMediador(
        "Tutor PRISMA pronto. Antes de calcular, confira suas unidades no Sistema Internacional.",
        true
      );
    });
  }
  const btnStopTts = document.getElementById("btn-mediador-stop-tts");
  if (btnStopTts) btnStopTts.addEventListener("click", pararFalaMediador);

  const btnTestarMed = document.getElementById("btn-mediador-testar");
  if (btnTestarMed) {
    btnTestarMed.addEventListener("click", async () => {
      const statusEl = document.getElementById("mediador-health-status");
      try {
        await chamarAPI("/api/health");
        if (statusEl) statusEl.textContent = "PRISMA Local OK (200)";
        mostrarToast("Tutor PRISMA Local validado com sucesso.");
      } catch (e) {
        if (statusEl) statusEl.textContent = "Falha na verificação";
        mostrarToast(e.message || "Falha ao validar /api/health.");
      }
    });
  }

  const btnHist = document.getElementById("btn-mediador-historico");
  if (btnHist) {
    btnHist.addEventListener("click", () => {
      estadoMediador.historicoExpandido = !estadoMediador.historicoExpandido;
      renderizarMediadorUI();
    });
  }

  const formMed = document.getElementById("form-mediador-chat");
  if (formMed) {
    formMed.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const inp = document.getElementById("mediador-input");
      if (!inp) return;
      const texto = (inp.value || "").trim();
      if (!texto) return;
      inp.value = "";
      registrarMensagemMediador("user", texto);
      registrarMensagemMediador("mediador", gerarRespostaSocraticaOffline(texto));
    });
  }

  // Mobile Bottom Tab Bar (5 destinos) e Sheet Mais
  const maisSheet = document.getElementById("mobile-mais-sheet");
  const btnFecharMais = document.getElementById("btn-fechar-mobile-mais");
  if (btnFecharMais && maisSheet) {
    btnFecharMais.addEventListener("click", () => maisSheet.classList.add("hidden"));
    maisSheet.addEventListener("click", (ev) => {
      if (ev.target === maisSheet) maisSheet.classList.add("hidden");
    });
  }

  document.querySelectorAll(".mobile-tab-btn[data-mobile-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const dest = btn.getAttribute("data-mobile-nav");
      if (maisSheet && dest !== "mais") {
        maisSheet.classList.add("hidden");
      }
      if (dest === "hoje") {
        alternarMediadorDrawer(false);
        abrirFormularioNovaIngestao("hoje");
      } else if (dest === "biblioteca") {
        alternarMediadorDrawer(false);
        if (estado.resumoAtivo) {
          exibirEstudioMediado(estado.resumoAtivo, { preservarEtapa: true });
        } else {
          abrirFormularioNovaIngestao("biblioteca");
        }
      } else if (dest === "captura") {
        alternarMediadorDrawer(false);
        abrirFormularioNovaIngestao("estudio");
      } else if (dest === "mediador") {
        alternarMediadorDrawer();
      } else if (dest === "mais" && maisSheet) {
        alternarMediadorDrawer(false);
        maisSheet.classList.toggle("hidden");
      }
    });
  });

  // Delegação de eventos para chips do Mediador, Rascunho HITL, Busca Rápida e Mobile Mais
  document.addEventListener("click", (ev) => {
    const target = ev.target;
    if (!(target instanceof Element)) return;

    const chip = target.closest("[data-mediador-chip]");
    if (chip) {
      executarAcaoChipMediador(chip.getAttribute("data-mediador-chip"));
      return;
    }

    const hitlBtn = target.closest("[data-hitl-action]");
    if (hitlBtn) {
      const acao = hitlBtn.getAttribute("data-hitl-action");
      if (acao === "confirm") {
        confirmarRascunhoHitl();
      } else {
        estadoMediador.rascunhoHitl = null;
        renderizarMediadorUI();
        mostrarToast("Rascunho HITL descartado.");
      }
      return;
    }

    const qsItem = target.closest("[data-qs-action]");
    if (qsItem) {
      const acao = qsItem.getAttribute("data-qs-action");
      const ref = qsItem.getAttribute("data-qs-ref");
      fecharModalBuscaRapida();
      if (acao === "estudo") {
        const res = (estado.resumos || []).find((r) => String(r.id) === ref);
        if (res) exibirEstudioMediado(res);
      } else if (acao === "materia") {
        ativarAbaPrincipal("tab-disciplinas");
      } else if (acao === "tarefa") {
        ativarAbaPrincipal("tab-cronograma");
      } else if (acao === "glossario") {
        ativarAbaPrincipal("tab-guia");
        alternarSubtabGuia("glossario");
        const inpG = document.getElementById("input-busca-glossario");
        if (inpG) {
          inpG.value = ref || "";
          renderizarCardsGlossario();
        }
      }
      return;
    }

    const maisTab = target.closest("[data-mais-tab]");
    if (maisTab) {
      if (maisSheet) maisSheet.classList.add("hidden");
      ativarAbaPrincipal(maisTab.getAttribute("data-mais-tab"));
      return;
    }

    const maisAct = target.closest("[data-mais-action]");
    if (maisAct) {
      if (maisSheet) maisSheet.classList.add("hidden");
      const act = maisAct.getAttribute("data-mais-action");
      if (act === "tema") {
        alternarPopoverTema(document.getElementById("btn-toggle-theme"));
      } else if (act === "perfil-sugestoes") {
        abrirModalPerfilSugestoes();
      } else if (act === "saude") {
        alternarPopoverFlutuante("health-popover", document.getElementById("btn-notificacoes"));
      } else if (act === "conta") {
        alternarPopoverFlutuante("conta-popover", document.getElementById("btn-notificacoes"));
      }
      return;
    }

    if (
      !target.closest(".floating-popover") &&
      !target.closest("#btn-notificacoes") &&
      !target.closest("#btn-sistema-saude") &&
      !target.closest("#badge-versao-build") &&
      !target.closest("#btn-sistema-conta")
    ) {
      fecharPopoversSistema();
    }
  });
}

const CHAVE_TERMO_AUTONOMIA_LOCAL = "prancheta_termo_autonomia_v30";

function formatarAvisoResultadoSync(resp) {
  const r = resp && typeof resp === "object" ? resp : {};
  const falhas = Array.isArray(r.lousas_com_falha) ? r.lousas_com_falha : [];
  const qtdFalhas = falhas.length;
  let resumo =
    `Delta-Merge v3.1 concluído: ${r.criados || 0} criado(s) · ` +
    `${r.atualizados || 0} atualizado(s) · ${r.removidos_tombstone || 0} excluído(s) por tombstone · ` +
    `${r.lousas_ocr_processadas || 0} foto(s) processada(s) no RapidOCR · ${r.ignorados || 0} inalterado(s).`;
  if (qtdFalhas > 0) {
    const primeiraMsg =
      falhas[0] && typeof falhas[0].mensagem === "string" && falhas[0].mensagem.trim()
        ? ` (${falhas[0].mensagem.trim()})`
        : "";
    const fraseFalha =
      qtdFalhas === 1
        ? `Atenção: 1 foto falhou ao ser processada e continua na fila do celular para nova tentativa${primeiraMsg}.`
        : `Atenção: ${qtdFalhas} fotos falharam ao ser processadas e continuam na fila do celular para nova tentativa${primeiraMsg}.`;
    resumo += ` ${fraseFalha}`;
    return {
      textoBox: resumo,
      textoToast:
        qtdFalhas === 1
          ? "Sincronização concluída com aviso: 1 foto falhou (mantida na fila do celular)."
          : `Sincronização concluída com aviso: ${qtdFalhas} fotos falharam (mantidas na fila do celular).`,
      qtdFalhas,
    };
  }
  return {
    textoBox: resumo,
    textoToast: "Sincronização bidirecional concluída com sucesso.",
    qtdFalhas: 0,
  };
}

function inicializarBannerAutonomiaLocalUI() {
  const banner = document.getElementById("banner-autonomia-local");
  const btnDispensar = document.getElementById("btn-dispensar-autonomia-local");
  if (!banner) return;
  let jaAceito = false;
  try {
    jaAceito = window.localStorage.getItem(CHAVE_TERMO_AUTONOMIA_LOCAL) === "1";
  } catch (_) {
    jaAceito = false;
  }
  if (!jaAceito) {
    banner.classList.remove("hidden");
  }
  if (btnDispensar) {
    btnDispensar.addEventListener("click", () => {
      try {
        window.localStorage.setItem(CHAVE_TERMO_AUTONOMIA_LOCAL, "1");
      } catch (_) {
        // Ignora bloqueio de localStorage em navegacao privada restrita
      }
      banner.classList.add("hidden");
    });
  }
}
