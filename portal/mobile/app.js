"use strict";

(function () {
  var DB_NAME = "prancheta_local_v31";
  var DB_VERSION = 1;
  var THEME_KEY = "prancheta_mobile_theme_v31";
  var TEMAS_VALIDOS = [
    "dark-ag",
    "dark-graphite",
    "dark-oled",
    "light-blueprint",
    "light-cupertino",
    "light-ivory"
  ];

  var GLOSSARIO_SEMENTE = [
    {
      termo: "Tensão Efetiva de Terzaghi (σ')",
      categoria: "Geotecnia",
      definicao: "Parcela da tensão total suportada pelo esqueleto sólido do solo: σ' = σ - u.",
      na_obra: "Governa recalques e resistência ao cisalhamento em escavações, barragens e fundações."
    },
    {
      termo: "Domínio 3 de Deformação (ABNT NBR 6118)",
      categoria: "Estruturas",
      definicao: "Flexão simples com escoamento garantido do aço (εs >= εyd) antes do esmagamento do concreto (3,5‰).",
      na_obra: "Garante aviso visual por fissuração dúctil antes da ruína frágil em vigas."
    },
    {
      termo: "Perda de Carga Contínua (Darcy-Weisbach)",
      categoria: "Hidráulica",
      definicao: "Dissipação de energia mecânica ao longo de condutos forçados: hf = f · (L/D) · (V² / 2g).",
      na_obra: "Define diâmetro comercial de adutoras e potência de conjuntos motobomba."
    }
  ];

  var DISCIPLINAS_SEMENTE = [
    {
      sync_uuid: "seed-disc-resmat-ii",
      nome: "Resistência dos Materiais II",
      semestre: "5º Semestre",
      periodo_codigo: "P5",
      eixo: "Estruturas",
      pct_teoria: 25,
      pct_calculo: 75,
      cor: "#2563eb",
      horas_estudadas: 0.0,
      status_grade: "cursando",
      atualizado_em: "2026-01-01T00:00:00Z"
    },
    {
      sync_uuid: "seed-disc-solos-i",
      nome: "Mecânica dos Solos I",
      semestre: "5º Semestre",
      periodo_codigo: "P5",
      eixo: "Geotecnia",
      pct_teoria: 30,
      pct_calculo: 70,
      cor: "#d97706",
      horas_estudadas: 0.0,
      status_grade: "cursando",
      atualizado_em: "2026-01-01T00:00:00Z"
    }
  ];

  var state = {
    db: null,
    disciplinas: [],
    resumos: [],
    tarefas: [],
    glossario: [],
    trilha_ferias: [],
    outbox_lousas: [],
    tombstones: [],
    meta: {},
    fotoPendente: null,
    estudoAbertoUuid: "",
    timerSegundos: 25 * 60,
    timerInterval: null
  };

  function agoraUtcIso() {
    return new Date().toISOString().slice(0, 19) + "Z";
  }

  function gerarUuidV4() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
      var r = (Math.random() * 16) | 0;
      var v = c === "x" ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  }

  function escapar(valor) {
    return String(valor == null ? "" : valor)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function mostrarToast(msg) {
    var el = document.getElementById("mob-toast");
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(mostrarToast._t);
    mostrarToast._t = setTimeout(function () {
      el.hidden = true;
    }, 3200);
  }

  function aplicarTema(tema) {
    var t = TEMAS_VALIDOS.indexOf(tema) >= 0 ? tema : "dark-ag";
    document.documentElement.setAttribute("data-theme", t);
    try {
      localStorage.setItem(THEME_KEY, t);
    } catch (_e) {}
  }

  function abrirBanco() {
    return new Promise(function (resolve, reject) {
      if (!("indexedDB" in window)) {
        resolve(null);
        return;
      }
      var req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = function (ev) {
        var db = ev.target.result;
        var stores = [
          ["meta", "chave"],
          ["disciplinas", "sync_uuid"],
          ["resumos", "sync_uuid"],
          ["tarefas", "sync_uuid"],
          ["glossario", "termo"],
          ["trilha_ferias", "titulo"],
          ["outbox_lousas", "sync_uuid"],
          ["tombstones", "chave"]
        ];
        stores.forEach(function (par) {
          if (!db.objectStoreNames.contains(par[0])) {
            db.createObjectStore(par[0], { keyPath: par[1] });
          }
        });
      };
      req.onsuccess = function () {
        resolve(req.result);
      };
      req.onerror = function () {
        reject(req.error);
      };
    });
  }

  function lerStoreTodos(nomeStore) {
    return new Promise(function (resolve) {
      if (!state.db) {
        resolve([]);
        return;
      }
      var tx = state.db.transaction(nomeStore, "readonly");
      var st = tx.objectStore(nomeStore);
      var req = st.getAll();
      req.onsuccess = function () {
        resolve(req.result || []);
      };
      req.onerror = function () {
        resolve([]);
      };
    });
  }

  function gravarItemStore(nomeStore, obj) {
    return new Promise(function (resolve) {
      if (!state.db) {
        resolve();
        return;
      }
      var tx = state.db.transaction(nomeStore, "readwrite");
      tx.objectStore(nomeStore).put(obj);
      tx.oncomplete = function () {
        resolve();
      };
      tx.onerror = function () {
        resolve();
      };
    });
  }

  function removerItemStore(nomeStore, chave) {
    return new Promise(function (resolve) {
      if (!state.db) {
        resolve();
        return;
      }
      var tx = state.db.transaction(nomeStore, "readwrite");
      tx.objectStore(nomeStore).delete(chave);
      tx.oncomplete = function () {
        resolve();
      };
      tx.onerror = function () {
        resolve();
      };
    });
  }

  function recarregarEstadoLocal() {
    return Promise.all([
      lerStoreTodos("disciplinas"),
      lerStoreTodos("resumos"),
      lerStoreTodos("tarefas"),
      lerStoreTodos("glossario"),
      lerStoreTodos("trilha_ferias"),
      lerStoreTodos("outbox_lousas"),
      lerStoreTodos("tombstones"),
      lerStoreTodos("meta")
    ]).then(function (listas) {
      state.disciplinas = listas[0].length ? listas[0] : DISCIPLINAS_SEMENTE.slice();
      state.resumos = listas[1];
      state.tarefas = listas[2];
      state.glossario = listas[3].length ? listas[3] : GLOSSARIO_SEMENTE.slice();
      state.trilha_ferias = listas[4];
      state.outbox_lousas = listas[5];
      state.tombstones = listas[6];
      state.meta = {};
      listas[7].forEach(function (m) {
        state.meta[m.chave] = m.valor;
      });
      renderizarTudo();
    });
  }

  function popularSelectsDisciplinas() {
    var ids = ["mob-timer-disciplina", "mob-lousa-disciplina", "mob-tarefa-disciplina"];
    var html = state.disciplinas
      .map(function (d) {
        return '<option value="' + escapar(d.sync_uuid) + '">' + escapar(d.nome) + "</option>";
      })
      .join("");
    ids.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.innerHTML = html;
    });
  }

  function renderizarKpis() {
    var eEl = document.getElementById("mob-kpi-estudos");
    var tEl = document.getElementById("mob-kpi-tarefas");
    var lEl = document.getElementById("mob-kpi-lousas");
    if (eEl) eEl.textContent = String(state.resumos.length);
    if (tEl) tEl.textContent = String(state.tarefas.filter(function (t) { return !t.concluida; }).length);
    if (lEl) lEl.textContent = String(state.outbox_lousas.length);

    var stEl = document.getElementById("mob-sync-status");
    if (stEl && state.meta.ultimo_sync) {
      stEl.textContent = "Última sincronização v3.1: " + state.meta.ultimo_sync + " (" + state.disciplinas.length + " matérias · " + state.resumos.length + " estudos).";
    }
  }

  function renderizarEstudos() {
    var box = document.getElementById("mob-lista-estudos");
    var buscaEl = document.getElementById("mob-busca-estudos");
    if (!box) return;
    var q = ((buscaEl && buscaEl.value) || "").trim().toLowerCase();
    var lista = state.resumos.filter(function (r) {
      if (!q) return true;
      return (
        String(r.titulo || "").toLowerCase().indexOf(q) >= 0 ||
        String(r.disciplina_nome || "").toLowerCase().indexOf(q) >= 0
      );
    });
    if (!lista.length) {
      box.innerHTML = '<div class="mob-card"><p class="mob-meta">Nenhum estudo offline encontrado. Importe seu arquivo .prancheta-sync.json na aba Hoje.</p></div>';
      return;
    }
    box.innerHTML = lista
      .map(function (r) {
        return (
          '<article class="mob-card">' +
          '<div class="mob-card-eyebrow">' + escapar(r.disciplina_nome || "Engenharia Civil") + " · Domínio " + Number(r.dominio_pct || 0) + "%</div>" +
          '<h3 class="mob-card-title">' + escapar(r.titulo) + "</h3>" +
          '<div class="mob-btn-row">' +
          '<button type="button" class="mob-btn mob-btn-subtle" data-abrir-estudo="' + escapar(r.sync_uuid) + '">Abrir &amp; Anotar</button>' +
          "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  function abrirDetalheEstudo(syncUuid) {
    var det = document.getElementById("mob-estudo-detalhe");
    if (!det) return;
    var r = state.resumos.find(function (item) { return item.sync_uuid === syncUuid; });
    if (!r) {
      det.hidden = true;
      return;
    }
    state.estudoAbertoUuid = syncUuid;
    var topicos = Array.isArray(r.resumo_direto) ? r.resumo_direto : [];
    var formulas = Array.isArray(r.formulas_obra) ? r.formulas_obra : [];
    var htmlTopicos = topicos
      .slice(0, 6)
      .map(function (t) { return "<li>" + escapar(t) + "</li>"; })
      .join("");
    var htmlFormulas = formulas
      .slice(0, 4)
      .map(function (f) {
        return (
          '<div class="mob-status-line"><strong>' +
          escapar(f.nome || f.titulo || "Equação") +
          ":</strong> " +
          escapar(f.equacao || f.formula || "") +
          (f.onde_vira_obra ? "<br/><span>Onde vira obra: " + escapar(f.onde_vira_obra) + "</span>" : "") +
          "</div>"
        );
      })
      .join("");

    det.innerHTML =
      '<div class="mob-item-head">' +
      '<div><div class="mob-card-eyebrow">' + escapar(r.disciplina_nome || "Estudo PRISMA") + '</div><h3 class="mob-card-title">' + escapar(r.titulo) + "</h3></div>" +
      '<button type="button" class="mob-btn mob-btn-ghost" data-fechar-estudo="1">Fechar</button>' +
      "</div>" +
      (htmlTopicos ? "<ul>" + htmlTopicos + "</ul>" : "") +
      htmlFormulas +
      '<label class="mob-field mob-field-spaced"><span>Suas anotações offline (sincronizam com o PC)</span>' +
      '<textarea id="mob-estudo-anotacoes-ta" class="mob-textarea" rows="4">' + escapar(r.anotacoes_aluno || "") + "</textarea></label>" +
      '<div class="mob-btn-row"><button type="button" class="mob-btn mob-btn-primary" data-salvar-anotacao="' + escapar(r.sync_uuid) + '">Salvar Anotação no Celular</button></div>';
    det.hidden = false;
  }

  function renderizarOutbox() {
    var box = document.getElementById("mob-lista-outbox");
    if (!box) return;
    if (!state.outbox_lousas.length) {
      box.innerHTML = '<div class="mob-card"><p class="mob-meta">Nenhuma foto aguardando OCR. As lousas fotografadas aqui vão dentro do pacote .prancheta-sync.json.</p></div>';
      return;
    }
    box.innerHTML = state.outbox_lousas
      .map(function (item) {
        return (
          '<article class="mob-card">' +
          '<div class="mob-item-head">' +
          '<div><div class="mob-card-eyebrow">Fila RapidOCR · ' + escapar(item.disciplina_nome || "Engenharia Civil") + "</div>" +
          '<h3 class="mob-card-title">' + escapar(item.titulo || item.nome_arquivo || "Lousa capturada") + "</h3>" +
          '<p class="mob-meta">' + escapar(item.capturada_em || "") + "</p></div>" +
          '<button type="button" class="mob-btn mob-btn-danger" data-del-outbox="' + escapar(item.sync_uuid) + '">Remover</button>' +
          "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  function renderizarTarefas() {
    var box = document.getElementById("mob-lista-tarefas");
    if (!box) return;
    if (!state.tarefas.length) {
      box.innerHTML = '<div class="mob-card"><p class="mob-meta">Nenhuma tarefa cadastrada no caderno móvel.</p></div>';
      return;
    }
    var ordenadas = state.tarefas.slice().sort(function (a, b) {
      if (Boolean(a.concluida) !== Boolean(b.concluida)) {
        return a.concluida ? 1 : -1;
      }
      return String(a.prazo || "").localeCompare(String(b.prazo || ""));
    });
    box.innerHTML = ordenadas
      .map(function (t) {
        return (
          '<article class="mob-card">' +
          '<div class="mob-card-eyebrow">' + escapar(t.tipo || "Estudo") + " · Prazo " + escapar(t.prazo || "") + " · " + escapar(t.disciplina_nome || "") + "</div>" +
          '<h3 class="mob-card-title">' + (t.concluida ? "[Concluída] " : "") + escapar(t.titulo) + "</h3>" +
          '<div class="mob-btn-row">' +
          '<button type="button" class="mob-btn mob-btn-subtle" data-toggle-tarefa="' + escapar(t.sync_uuid) + '">' + (t.concluida ? "Reabrir" : "Concluir") + "</button>" +
          '<button type="button" class="mob-btn mob-btn-danger" data-del-tarefa="' + escapar(t.sync_uuid) + '">Excluir</button>' +
          "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  function renderizarGlossario() {
    var box = document.getElementById("mob-lista-glossario");
    var buscaEl = document.getElementById("mob-busca-glossario");
    if (!box) return;
    var q = ((buscaEl && buscaEl.value) || "").trim().toLowerCase();
    var filtrados = state.glossario.filter(function (g) {
      if (!q) return true;
      return (
        String(g.termo || "").toLowerCase().indexOf(q) >= 0 ||
        String(g.definicao || "").toLowerCase().indexOf(q) >= 0 ||
        String(g.categoria || "").toLowerCase().indexOf(q) >= 0
      );
    });
    box.innerHTML = filtrados
      .slice(0, 48)
      .map(function (g) {
        return (
          '<article class="mob-card">' +
          '<div class="mob-card-eyebrow">' + escapar(g.categoria || "Engenharia Civil") + "</div>" +
          '<h3 class="mob-card-title">' + escapar(g.termo) + "</h3>" +
          '<p class="mob-meta">' + escapar(g.definicao) + "</p>" +
          (g.na_obra ? '<div class="mob-status-line">Na obra: ' + escapar(g.na_obra) + "</div>" : "") +
          "</article>"
        );
      })
      .join("");
  }

  function renderizarTudo() {
    popularSelectsDisciplinas();
    renderizarKpis();
    renderizarEstudos();
    renderizarOutbox();
    renderizarTarefas();
    renderizarGlossario();
  }

  function comprimirImagemCanvas(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () {
        var img = new Image();
        img.onload = function () {
          var maxDim = 1600;
          var w = img.width || 1;
          var h = img.height || 1;
          if (w > maxDim || h > maxDim) {
            var escala = maxDim / Math.max(w, h);
            w = Math.max(1, Math.round(w * escala));
            h = Math.max(1, Math.round(h * escala));
          }
          var canvas = document.createElement("canvas");
          canvas.width = w;
          canvas.height = h;
          var ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, w, h);
          var dataUrl = canvas.toDataURL("image/jpeg", 0.8);
          resolve({
            dataUrl: dataUrl,
            base64Puro: dataUrl.split(",")[1] || "",
            largura: w,
            altura: h
          });
        };
        img.onerror = function () {
          reject(new Error("Não foi possível decodificar a foto selecionada."));
        };
        img.src = String(reader.result || "");
      };
      reader.onerror = function () {
        reject(new Error("Falha ao ler a foto no aparelho."));
      };
      reader.readAsDataURL(file);
    });
  }

  function importarPacoteJson(pacote) {
    if (!pacote || typeof pacote !== "object") {
      throw new Error("Arquivo de sincronização inválido.");
    }
    var tombMap = {};
    state.tombstones.forEach(function (t) {
      tombMap[t.chave] = t;
    });
    (pacote.tombstones || []).forEach(function (tb) {
      if (!tb || !tb.entidade || !tb.sync_uuid) return;
      var k = tb.entidade + ":" + tb.sync_uuid;
      var ap = String(tb.apagado_em || agoraUtcIso());
      if (!tombMap[k] || ap > tombMap[k].apagado_em) {
        tombMap[k] = { chave: k, entidade: tb.entidade, sync_uuid: tb.sync_uuid, apagado_em: ap };
      }
    });

    var promessas = [];
    Object.keys(tombMap).forEach(function (k) {
      promessas.push(gravarItemStore("tombstones", tombMap[k]));
    });

    function mesclarLista(listaRemota, listaLocal, nomeStore, tipoEnt) {
      var mapaLocal = {};
      listaLocal.forEach(function (it) {
        if (it.sync_uuid) mapaLocal[it.sync_uuid] = it;
      });
      (listaRemota || []).forEach(function (rem) {
        if (!rem || !rem.sync_uuid) return;
        var tk = tipoEnt + ":" + rem.sync_uuid;
        var tsRem = String(rem.atualizado_em || "2026-01-01T00:00:00Z");
        if (tombMap[tk] && tsRem <= tombMap[tk].apagado_em) {
          promessas.push(removerItemStore(nomeStore, rem.sync_uuid));
          return;
        }
        var loc = mapaLocal[rem.sync_uuid];
        if (!loc || tsRem >= String(loc.atualizado_em || "")) {
          promessas.push(gravarItemStore(nomeStore, rem));
        }
      });
    }

    mesclarLista(pacote.disciplinas, state.disciplinas, "disciplinas", "disciplina");
    mesclarLista(pacote.tarefas, state.tarefas, "tarefas", "tarefa");
    mesclarLista(pacote.resumos_antipdf || pacote.resumos, state.resumos, "resumos", "resumo");

    var uuidsResumosRemotos = {};
    (pacote.resumos_antipdf || pacote.resumos || []).forEach(function (r) {
      if (r && r.sync_uuid) uuidsResumosRemotos[r.sync_uuid] = true;
    });
    state.outbox_lousas.forEach(function (ob) {
      if (uuidsResumosRemotos[ob.sync_uuid]) {
        promessas.push(removerItemStore("outbox_lousas", ob.sync_uuid));
      }
    });

    (pacote.glossario || []).forEach(function (g) {
      if (g && g.termo) promessas.push(gravarItemStore("glossario", g));
    });
    (pacote.trilha_ferias || []).forEach(function (f) {
      if (f && f.titulo) promessas.push(gravarItemStore("trilha_ferias", f));
    });

    var carimbo = agoraUtcIso();
    promessas.push(gravarItemStore("meta", { chave: "ultimo_sync", valor: carimbo }));

    return Promise.all(promessas).then(recarregarEstadoLocal);
  }

  function montarPacoteExportacaoV31() {
    return {
      app: "Prancheta Civil",
      versao: "3.1",
      versao_schema: "3.1",
      origem_dispositivo: "pwa_mobile_offline",
      exportado_em: agoraUtcIso(),
      tombstones: state.tombstones.map(function (t) {
        return {
          entidade: t.entidade,
          sync_uuid: t.sync_uuid,
          apagado_em: t.apagado_em
        };
      }),
      disciplinas: state.disciplinas,
      tarefas: state.tarefas,
      resumos_antipdf: state.resumos,
      trilha_ferias: state.trilha_ferias,
      outbox_lousas: state.outbox_lousas
    };
  }

  function exportarOuCompartilharPacote() {
    var pacote = montarPacoteExportacaoV31();
    var jsonStr = JSON.stringify(pacote, null, 2);
    var nomeArq = "prancheta_mobile_" + agoraUtcIso().slice(0, 10) + ".prancheta-sync.json";
    var blob = new Blob([jsonStr], { type: "application/json" });

    if (navigator.share && typeof File === "function") {
      try {
        var fileObj = new File([blob], nomeArq, { type: "application/json" });
        if (!navigator.canShare || navigator.canShare({ files: [fileObj] })) {
          navigator.share({
            title: "Pacote Prancheta Civil Sync v3.1",
            files: [fileObj]
          }).catch(function () {});
          return;
        }
      } catch (_err) {}
    }

    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = nomeArq;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1500);
    mostrarToast("Pacote .prancheta-sync.json exportado.");
  }

  function atualizarRelogioTimer() {
    var min = Math.floor(state.timerSegundos / 60);
    var seg = state.timerSegundos % 60;
    var disp = document.getElementById("mob-timer-display");
    if (disp) {
      disp.textContent = (min < 10 ? "0" : "") + min + ":" + (seg < 10 ? "0" : "") + seg;
    }
  }

  function alternarAba(destino) {
    var views = ["hoje", "estudos", "lousa", "tarefas", "glossario"];
    views.forEach(function (v) {
      var sec = document.getElementById("mob-view-" + v);
      if (sec) sec.hidden = v !== destino;
    });
    var tabs = document.querySelectorAll("[data-mob-nav]");
    for (var i = 0; i < tabs.length; i++) {
      var t = tabs[i];
      t.classList.toggle("is-active", t.getAttribute("data-mob-nav") === destino);
    }
  }

  function inicializarEventos() {
    document.addEventListener("click", function (ev) {
      var navBtn = ev.target.closest("[data-mob-nav]");
      if (navBtn) {
        alternarAba(navBtn.getAttribute("data-mob-nav"));
        return;
      }

      var themeBtn = ev.target.closest("[data-mob-theme]");
      if (themeBtn) {
        aplicarTema(themeBtn.getAttribute("data-mob-theme"));
        mostrarToast("Aparência atualizada.");
        return;
      }

      var abrirEstBtn = ev.target.closest("[data-abrir-estudo]");
      if (abrirEstBtn) {
        abrirDetalheEstudo(abrirEstBtn.getAttribute("data-abrir-estudo"));
        return;
      }

      if (ev.target.closest("[data-fechar-estudo]")) {
        var det = document.getElementById("mob-estudo-detalhe");
        if (det) det.hidden = true;
        return;
      }

      var salvarAnotBtn = ev.target.closest("[data-salvar-anotacao]");
      if (salvarAnotBtn) {
        var su = salvarAnotBtn.getAttribute("data-salvar-anotacao");
        var ta = document.getElementById("mob-estudo-anotacoes-ta");
        var r = state.resumos.find(function (x) { return x.sync_uuid === su; });
        if (r && ta) {
          r.anotacoes_aluno = ta.value.trim();
          r.atualizado_em = agoraUtcIso();
          gravarItemStore("resumos", r).then(recarregarEstadoLocal).then(function () {
            mostrarToast("Anotação salva offline.");
          });
        }
        return;
      }

      var togTar = ev.target.closest("[data-toggle-tarefa]");
      if (togTar) {
        var suT = togTar.getAttribute("data-toggle-tarefa");
        var tar = state.tarefas.find(function (x) { return x.sync_uuid === suT; });
        if (tar) {
          tar.concluida = tar.concluida ? 0 : 1;
          tar.atualizado_em = agoraUtcIso();
          gravarItemStore("tarefas", tar).then(recarregarEstadoLocal);
        }
        return;
      }

      var delTar = ev.target.closest("[data-del-tarefa]");
      if (delTar) {
        var suDel = delTar.getAttribute("data-del-tarefa");
        var ts = agoraUtcIso();
        Promise.all([
          removerItemStore("tarefas", suDel),
          gravarItemStore("tombstones", {
            chave: "tarefa:" + suDel,
            entidade: "tarefa",
            sync_uuid: suDel,
            apagado_em: ts
          })
        ]).then(recarregarEstadoLocal).then(function () {
          mostrarToast("Tarefa excluída (tombstone registrado para o sync).");
        });
        return;
      }

      var delOb = ev.target.closest("[data-del-outbox]");
      if (delOb) {
        removerItemStore("outbox_lousas", delOb.getAttribute("data-del-outbox"))
          .then(recarregarEstadoLocal)
          .then(function () {
            mostrarToast("Foto removida da fila.");
          });
      }
    });

    var btnOpenTheme = document.getElementById("btn-mob-open-theme");
    if (btnOpenTheme) {
      btnOpenTheme.addEventListener("click", function () {
        alternarAba("glossario");
      });
    }

    var inpImport = document.getElementById("mob-file-sync-import");
    if (inpImport) {
      inpImport.addEventListener("change", function () {
        var f = inpImport.files && inpImport.files[0];
        if (!f) return;
        f.text().then(function (txt) {
          var obj = JSON.parse(txt);
          return importarPacoteJson(obj);
        }).then(function () {
          mostrarToast("Pacote .prancheta-sync.json sincronizado no celular.");
        }).catch(function (err) {
          mostrarToast("Falha ao importar pacote: " + err.message);
        });
        inpImport.value = "";
      });
    }

    var btnExp = document.getElementById("btn-mob-sync-export");
    if (btnExp) {
      btnExp.addEventListener("click", exportarOuCompartilharPacote);
    }

    var inpCam = document.getElementById("mob-input-camera");
    if (inpCam) {
      inpCam.addEventListener("change", function () {
        var f = inpCam.files && inpCam.files[0];
        if (!f) return;
        comprimirImagemCanvas(f).then(function (res) {
          state.fotoPendente = {
            nome_arquivo: f.name || "lousa_mobile.jpg",
            imagem_base64: res.base64Puro,
            dataUrl: res.dataUrl,
            largura: res.largura,
            altura: res.altura
          };
          var wrap = document.getElementById("mob-camera-preview-wrap");
          var imgEl = document.getElementById("mob-camera-preview-img");
          var infoEl = document.getElementById("mob-camera-preview-info");
          if (imgEl) imgEl.src = res.dataUrl;
          if (infoEl) {
            var kb = Math.round((res.base64Puro.length * 0.75) / 1024);
            infoEl.textContent = "Compactada offline: " + res.largura + "x" + res.altura + " px (~" + kb + " KB)";
          }
          if (wrap) wrap.hidden = false;
        }).catch(function (err) {
          mostrarToast(err.message);
        });
      });
    }

    var formLousa = document.getElementById("mob-form-lousa");
    if (formLousa) {
      formLousa.addEventListener("submit", function (ev) {
        ev.preventDefault();
        if (!state.fotoPendente) {
          mostrarToast("Capture ou escolha uma foto da lousa primeiro.");
          return;
        }
        var selD = document.getElementById("mob-lousa-disciplina");
        var dUuid = selD ? selD.value : "";
        var dObj = state.disciplinas.find(function (d) { return d.sync_uuid === dUuid; });
        var titEl = document.getElementById("mob-lousa-titulo");
        var notEl = document.getElementById("mob-lousa-notas");
        var registro = {
          sync_uuid: gerarUuidV4(),
          nome_arquivo: state.fotoPendente.nome_arquivo,
          imagem_base64: state.fotoPendente.imagem_base64,
          disciplina_sync_uuid: dUuid,
          disciplina_nome: dObj ? dObj.nome : "Engenharia Civil",
          titulo: (titEl ? titEl.value : "").trim(),
          anotacoes_aluno: (notEl ? notEl.value : "").trim(),
          capturada_em: agoraUtcIso()
        };
        gravarItemStore("outbox_lousas", registro).then(function () {
          state.fotoPendente = null;
          if (titEl) titEl.value = "";
          if (notEl) notEl.value = "";
          var wrap = document.getElementById("mob-camera-preview-wrap");
          if (wrap) wrap.hidden = true;
          return recarregarEstadoLocal();
        }).then(function () {
          mostrarToast("Lousa guardada na fila offline para RapidOCR.");
        });
      });
    }

    var formTarefa = document.getElementById("mob-form-tarefa");
    if (formTarefa) {
      formTarefa.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var titEl = document.getElementById("mob-tarefa-titulo");
        var selD = document.getElementById("mob-tarefa-disciplina");
        var przEl = document.getElementById("mob-tarefa-prazo");
        var tipEl = document.getElementById("mob-tarefa-tipo");
        var minEl = document.getElementById("mob-tarefa-min");
        var titulo = (titEl ? titEl.value : "").trim();
        if (!titulo) return;
        var dUuid = selD ? selD.value : "";
        var dObj = state.disciplinas.find(function (d) { return d.sync_uuid === dUuid; });
        var ts = agoraUtcIso();
        var nova = {
          sync_uuid: gerarUuidV4(),
          disciplina_sync_uuid: dUuid,
          disciplina_nome: dObj ? dObj.nome : "Engenharia Civil",
          titulo: titulo,
          tipo: tipEl ? tipEl.value : "Lista",
          prazo: (przEl && przEl.value) || ts.slice(0, 10),
          prioridade: "Média",
          tempo_estimado_min: Math.max(15, Math.min(360, Number((minEl && minEl.value) || 60))),
          concluida: 0,
          criada_em: ts.slice(0, 16).replace("T", " "),
          atualizado_em: ts
        };
        gravarItemStore("tarefas", nova).then(function () {
          if (titEl) titEl.value = "";
          return recarregarEstadoLocal();
        }).then(function () {
          mostrarToast("Tarefa salva no celular.");
        });
      });
    }

    var buscaEst = document.getElementById("mob-busca-estudos");
    if (buscaEst) buscaEst.addEventListener("input", renderizarEstudos);
    var buscaGloss = document.getElementById("mob-busca-glossario");
    if (buscaGloss) buscaGloss.addEventListener("input", renderizarGlossario);

    var selModo = document.getElementById("mob-timer-modo");
    if (selModo) {
      selModo.addEventListener("change", function () {
        if (state.timerInterval) {
          clearInterval(state.timerInterval);
          state.timerInterval = null;
        }
        state.timerSegundos = Number(selModo.value || 25) * 60;
        var btnT = document.getElementById("btn-mob-timer-toggle");
        if (btnT) btnT.textContent = "Iniciar";
        atualizarRelogioTimer();
      });
    }

    var btnTimerTog = document.getElementById("btn-mob-timer-toggle");
    if (btnTimerTog) {
      btnTimerTog.addEventListener("click", function () {
        if (state.timerInterval) {
          clearInterval(state.timerInterval);
          state.timerInterval = null;
          btnTimerTog.textContent = "Retomar";
          return;
        }
        btnTimerTog.textContent = "Pausar";
        state.timerInterval = setInterval(function () {
          if (state.timerSegundos > 0) {
            state.timerSegundos -= 1;
            atualizarRelogioTimer();
          } else {
            clearInterval(state.timerInterval);
            state.timerInterval = null;
            btnTimerTog.textContent = "Iniciar";
            mostrarToast("Bloco de estudo concluído.");
          }
        }, 1000);
      });
    }

    var btnTimerRes = document.getElementById("btn-mob-timer-reset");
    if (btnTimerRes) {
      btnTimerRes.addEventListener("click", function () {
        if (state.timerInterval) {
          clearInterval(state.timerInterval);
          state.timerInterval = null;
        }
        var m = Number((document.getElementById("mob-timer-modo") || {}).value || 25);
        state.timerSegundos = m * 60;
        if (btnTimerTog) btnTimerTog.textContent = "Iniciar";
        atualizarRelogioTimer();
      });
    }

    var btnCredit = document.getElementById("btn-mob-timer-credit");
    if (btnCredit) {
      btnCredit.addEventListener("click", function () {
        var selD = document.getElementById("mob-timer-disciplina");
        var dUuid = selD ? selD.value : "";
        var dObj = state.disciplinas.find(function (d) { return d.sync_uuid === dUuid; });
        if (!dObj) return;
        dObj.horas_estudadas = Math.round((Number(dObj.horas_estudadas || 0) + 0.5) * 10000) / 10000;
        dObj.atualizado_em = agoraUtcIso();
        gravarItemStore("disciplinas", dObj).then(recarregarEstadoLocal).then(function () {
          mostrarToast("+0.5h creditada em " + dObj.nome + " (sincroniza com o PC).");
        });
      });
    }
  }

  function boot() {
    try {
      var salvoTema = localStorage.getItem(THEME_KEY);
      if (salvoTema) aplicarTema(salvoTema);
    } catch (_e) {}

    var prz = document.getElementById("mob-tarefa-prazo");
    if (prz) prz.value = new Date().toISOString().slice(0, 10);

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("./sw.js").catch(function () {});
    }

    if (navigator.storage && typeof navigator.storage.persist === "function") {
      navigator.storage.persist().then(function (persistido) {
        var b = document.getElementById("mob-storage-badge");
        if (b && persistido) b.textContent = "Memória Persistente";
      }).catch(function () {});
    }

    inicializarEventos();
    atualizarRelogioTimer();

    abrirBanco().then(function (db) {
      state.db = db;
      return recarregarEstadoLocal();
    }).catch(function () {
      state.disciplinas = DISCIPLINAS_SEMENTE.slice();
      state.glossario = GLOSSARIO_SEMENTE.slice();
      renderizarTudo();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
