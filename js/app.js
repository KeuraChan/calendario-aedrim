// js/app.js
// Definição de dias por estação
const diasPorEstacao = {
  Primavera: 91,
  Verão: 91,
  Outono: 91,
  Inverno: 92,
};

const estacoes = ["Primavera", "Verão", "Outono", "Inverno"];
const modalEventos = document.getElementById("modal");

// Renderiza o calendário
function renderCalendario() {
  const cal = document.getElementById("calendario");
  cal.innerHTML = "";
  document.getElementById(
    "titulo"
  ).innerText = `${estacaoAtual} - Ano ${anoAtual}`;

  for (let d = 1; d <= diasPorEstacao[estacaoAtual]; d++) {
    const dia = document.createElement("div");
    dia.classList.add("dia");
    dia.innerText = d;

    // Busca eventos do dia
    const eventosDoDia = eventos.filter(
      (e) =>
        e.estacao === estacaoAtual &&
        e.dia === d &&
        (e.ano === anoAtual || (e.comemorativa && anoAtual >= e.ano))
    );

    if (eventosDoDia.length > 0) {
      // Cria um container para os marcadores
      const containerMarcadores = document.createElement("div");
      containerMarcadores.style.display = "flex";
      containerMarcadores.style.gap = "3px";
      containerMarcadores.style.marginTop = "5px";
      containerMarcadores.style.justifyContent = "center";

      eventosDoDia.forEach((evento) => {
        const marcador = document.createElement("div");
        marcador.classList.add("evento");

        if (evento.definidor) {
          marcador.innerText = "◆";
          marcador.style.background = "red";
          marcador.style.color = "white";
        } else if (evento.comemorativa) {
          marcador.innerText = "★";
          marcador.style.background = "gold";
          marcador.style.color = "black";
        } else {
          marcador.innerText = "●";
          marcador.style.background = "#3a8dde";
          marcador.style.color = "white";
        }

        containerMarcadores.appendChild(marcador);
      });

      dia.appendChild(containerMarcadores);

      // Clique abre o modal com todos os eventos do dia
      dia.onclick = () => {
        const listaEventos = eventosDoDia.flatMap((e) => e.eventos);
        abrirModal(
          d,
          listaEventos,
          eventosDoDia.some((e) => e.comemorativa)
        );
      };
    }

    // Ícone da lua
    // Ícone da lua como fundo
    const lua = getFaseDaLua(anoAtual, estacaoAtual, d);
    dia.style.backgroundImage = `url("assets/${lua}")`;
    dia.style.backgroundRepeat = "no-repeat";
    dia.style.backgroundPosition = "center 70%";

    cal.appendChild(dia);
  }
}

// ==== FASES DA LUA ====
// ponto base: 4900, Verão, dia 7 = Minguante
const baseLua = { ano: 4900, estacao: "Verão", dia: 3, fase: 5 };
// fases: 0=Nova, 1=Crescente, 2=Meia-crescente, 3=Cheia, 4=Meia-minguante, 5=Minguante

function getDiasTotais(ano, estacao, dia) {
  const idx = estacoes.indexOf(estacao);
  let total = ano * 365; // simplificação, cada ano tem 365/366 fictícios
  for (let i = 0; i < idx; i++) total += diasPorEstacao[estacoes[i]];
  total += dia;
  return total;
}

function getFaseDaLua(ano, estacao, dia) {
  const fases = [
    "nova.png",
    "crescente.png",
    "meia-crescente.png",
    "cheia.png",
    "meia-minguante.png",
    "minguante.png",
  ];

  const diasBase = getDiasTotais(baseLua.ano, baseLua.estacao, baseLua.dia);
  const diasAtual = getDiasTotais(ano, estacao, dia);

  const diff = diasAtual - diasBase;
  let faseIndex = (baseLua.fase + Math.floor(diff / 7)) % fases.length;
  if (faseIndex < 0) faseIndex += fases.length;

  return fases[faseIndex];
}

// ==== LINHA DO TEMPO DOS EVENTOS DEFINIDORES ====
const DOT_Y = 17; // altura (px) do centro da bolinha dentro de cada item

const tl = {
  scroll: null,
  trilho: null,
  linha: null,
  progresso: null,
  eventos: [], // definidores em ordem cronológica (mais antigo primeiro)
  itens: [], // <li> correspondentes
  pontos: [], // posição Y do centro de cada bolinha dentro do trilho
  foco: 0.4, // fração da altura do painel onde fica a "linha de leitura"
  ativo: -1,
  raf: 0,
  timerCalendario: 0,
  ignorarAte: 0, // evita sincronizar o calendário em scrolls programáticos
};

// chave cronológica: ano + estação (estação vai de 0 a 3)
function chaveTempo(ano, estacao) {
  return ano * 10 + estacoes.indexOf(estacao);
}

// Renderiza os eventos definidores
function renderDefinidores() {
  const lista = document.getElementById("definidores");
  if (!lista) return;
  lista.innerHTML = "";

  // só os definidores, do mais antigo para o mais novo (rolar para baixo = tempo avança)
  const definidores = eventos
    .filter((e) => e.definidor)
    .sort((a, b) => {
      if (a.ano !== b.ano) return a.ano - b.ano;
      if (a.estacao !== b.estacao)
        return estacoes.indexOf(a.estacao) - estacoes.indexOf(b.estacao);
      return a.dia - b.dia;
    });

  tl.eventos = definidores;
  tl.itens = definidores.map((ev) => {
    const li = document.createElement("li");

    const ponto = document.createElement("span");
    ponto.className = "tl-ponto";

    const data = document.createElement("div");
    data.className = "tl-data";
    data.textContent = `Ano ${ev.ano} · ${ev.estacao}, dia ${ev.dia}`;

    const texto = document.createElement("div");
    texto.className = "tl-texto";
    texto.textContent = ev.eventos.join(" ");

    li.append(ponto, data, texto);
    li.onclick = () => irParaEvento(ev);
    lista.appendChild(li);
    return li;
  });

  tl.scroll = document.getElementById("tl-scroll");
  tl.trilho = document.getElementById("tl-trilho");
  tl.linha = document.getElementById("tl-linha");
  tl.progresso = document.getElementById("tl-progresso");

  tl.scroll.addEventListener(
    "scroll",
    () => {
      if (tl.raf) return;
      tl.raf = requestAnimationFrame(() => {
        tl.raf = 0;
        atualizarTimeline(true);
      });
    },
    { passive: true }
  );
  window.addEventListener("resize", () => {
    if (menuModal.style.display === "flex") prepararTimeline();
  });
}

// Mede o painel (só funciona com o menu visível)
function medirTimeline() {
  tl.pontos = tl.itens.map((li) => li.offsetTop + DOT_Y);
  if (!tl.pontos.length) return;
  const primeiro = tl.pontos[0];
  const ultimo = tl.pontos[tl.pontos.length - 1];
  tl.linha.style.top = primeiro + "px";
  tl.linha.style.height = ultimo - primeiro + "px";
}

// Y da "linha de leitura" em coordenadas do trilho
function yDoFoco() {
  const sr = tl.scroll.getBoundingClientRect();
  const tr = tl.trilho.getBoundingClientRect();
  return sr.top + sr.height * tl.foco - tr.top;
}

// Atualiza preenchimento, bolinhas acesas, indicador de ano e calendário
function atualizarTimeline(sincronizar) {
  if (!tl.pontos.length) return;
  const foco = yDoFoco();
  const primeiro = tl.pontos[0];
  const ultimo = tl.pontos[tl.pontos.length - 1];

  // preenchimento contínuo da linha
  const preenchido = Math.min(Math.max(foco, primeiro), ultimo) - primeiro;
  tl.progresso.style.height = preenchido + "px";

  // última bolinha que a linha já alcançou
  let ativo = 0;
  for (let i = 0; i < tl.pontos.length; i++) {
    if (tl.pontos[i] <= foco + 2) ativo = i; // +2px: tolera arredondamento do scroll
    else break;
  }
  if (ativo === tl.ativo) return;

  const anterior = tl.eventos[tl.ativo];
  tl.ativo = ativo;
  tl.itens.forEach((li, i) => {
    li.classList.toggle("passado", i < ativo);
    li.classList.toggle("ativo", i === ativo);
  });

  // indicador de ano (anima para cima ao avançar, para baixo ao voltar)
  const ev = tl.eventos[ativo];
  const elAno = document.getElementById("tl-ano");
  elAno.textContent = ev.ano;
  document.getElementById("tl-estacao").textContent = `${ev.estacao}, dia ${ev.dia}`;
  elAno.classList.remove("sobe", "desce");
  if (anterior && anterior.ano !== ev.ano) {
    void elAno.offsetWidth; // reinicia a animação
    elAno.classList.add(ev.ano > anterior.ano ? "sobe" : "desce");
  }

  // calendário acompanha, mas só depois que o scroll "assenta"
  if (sincronizar && Date.now() >= tl.ignorarAte) {
    clearTimeout(tl.timerCalendario);
    tl.timerCalendario = setTimeout(() => destacarEvento(ev, false), 120);
  }
}

// Índice do último definidor que não é posterior ao ponto atual do calendário
function indiceDoEventoAtual() {
  const ref = chaveTempo(anoAtual, estacaoAtual);
  let idx = 0;
  tl.eventos.forEach((e, i) => {
    if (chaveTempo(e.ano, e.estacao) <= ref) idx = i;
  });
  return idx;
}

function rolarParaIndice(i) {
  const sr = tl.scroll.getBoundingClientRect();
  const tr = tl.trilho.getBoundingClientRect();
  const topoTrilho = tr.top - sr.top + tl.scroll.scrollTop;
  tl.scroll.scrollTop = topoTrilho + tl.pontos[i] - sr.height * tl.foco;
}

// Chamado ao abrir o menu: dimensiona, posiciona no momento atual e acende as bolinhas
function prepararTimeline() {
  if (!tl.scroll || !tl.itens.length) return;
  const h = tl.scroll.clientHeight;
  document.getElementById("tl-espaco-topo").style.height =
    Math.max(0, h * tl.foco - DOT_Y) + "px";
  document.getElementById("tl-espaco-base").style.height =
    Math.max(0, h * (1 - tl.foco) - DOT_Y) + "px";

  medirTimeline();
  tl.ignorarAte = Date.now() + 300; // posicionamento inicial não mexe no calendário
  tl.ativo = -1;
  rolarParaIndice(indiceDoEventoAtual());
  atualizarTimeline(false);
}

// Muda o calendário para o ano/estação do evento e destaca o dia
function destacarEvento(ev, rolar) {
  anoAtual = ev.ano;
  estacaoAtual = ev.estacao;

  document.getElementById("estacao").value = estacaoAtual;
  document.getElementById("ano").value = anoAtual;

  renderCalendario();

  document.querySelectorAll("#calendario .dia").forEach((d) => {
    if (parseInt(d.innerText) === ev.dia) {
      d.classList.add("selecionado");
      if (rolar) d.scrollIntoView({ behavior: "smooth", block: "center" });
    } else {
      d.classList.remove("selecionado");
    }
  });
}

function irParaEvento(ev) {
  clearTimeout(tl.timerCalendario);
  destacarEvento(ev, true);
  fecharModal();
  // abre o modal do evento
  abrirModal(ev.dia, ev.eventos);
}

// Abre modal de eventos
function abrirModal(dia, listaEventos) {
  const eventosDoDia = eventos.filter(
    (e) =>
      e.estacao === estacaoAtual &&
      e.dia === dia &&
      (e.ano === anoAtual || (e.comemorativa && anoAtual >= e.ano))
  );

  // monta título
  let titulo = `${dia} de ${estacaoAtual}, Ano ${anoAtual}`;
  if (eventosDoDia.some((e) => e.definidor)) titulo += " 🔴 (Evento Definidor)";
  else if (eventosDoDia.some((e) => e.comemorativa))
    titulo += " 🌟 (Comemorativo)";

  document.getElementById("modal-data").innerText = titulo;

  const lista = document.getElementById("modal-eventos");
  lista.innerHTML = "";

  // separa por tipo
  const definidores = eventosDoDia.filter((e) => e.definidor);
  const comemorativos = eventosDoDia.filter(
    (e) => e.comemorativa && !e.definidor
  );
  const normais = eventosDoDia.filter((e) => !e.comemorativa && !e.definidor);

  // --- Eventos definidores ---
  definidores.forEach((ev) => {
    ev.eventos.forEach((txt) => {
      const li = document.createElement("li");
      li.innerText = txt + " 🔴";
      li.style.color = "red";
      li.style.fontWeight = "bold";
      lista.appendChild(li);
    });
  });

  // separador
  if (definidores.length && (comemorativos.length || normais.length)) {
    const hr = document.createElement("hr");
    hr.style.border = "none";
    hr.style.borderTop = "1px solid #ccc";
    hr.style.margin = "8px 0";
    lista.appendChild(hr);
  }

  // --- Eventos comemorativos ---
  comemorativos.forEach((ev) => {
    ev.eventos.forEach((txt) => {
      const li = document.createElement("li");
      li.innerText = txt + " 🌟";
      li.style.color = "gold";
      li.style.fontWeight = "bold";
      lista.appendChild(li);
    });
  });

  // separador
  if (comemorativos.length && normais.length) {
    const hr = document.createElement("hr");
    hr.style.border = "none";
    hr.style.borderTop = "1px solid #ccc";
    hr.style.margin = "8px 0";
    lista.appendChild(hr);
  }

  // --- Eventos normais ---
  normais.forEach((ev) => {
    ev.eventos.forEach((txt) => {
      const li = document.createElement("li");
      li.innerText = txt;
      lista.appendChild(li);
    });
  });

  modalEventos.style.display = "flex";
}

// --- BUSCA GLOBAL ---
document.getElementById("busca").addEventListener("input", (e) => {
  const termo = e.target.value.toLowerCase();
  const lista = document.getElementById("resultados-busca");
  lista.innerHTML = "";

  if (termo.length < 2) return; // evita buscas curtas demais

  // filtra eventos que contenham o termo
  const encontrados = eventos.filter(ev =>
    ev.eventos.some(txt => txt.toLowerCase().includes(termo))
  );

  // ordena resultados por ano (mais novos primeiro)
  encontrados.sort((a, b) => b.ano - a.ano);

  encontrados.forEach(ev => {
  // pega apenas os textos que contêm o termo
  const textosFiltrados = ev.eventos.filter(txt =>
    txt.toLowerCase().includes(termo)
  );

  textosFiltrados.forEach(txt => {
    const li = document.createElement("li");
    li.innerText = `${txt} → ${ev.estacao} ${ev.dia}, Ano ${ev.ano}`;
    li.onclick = () => {
      irParaEvento(ev);
      lista.innerHTML = "";
      document.getElementById("busca").value = "";
    };
    lista.appendChild(li);
  });
});


  if (encontrados.length === 0) {
    const li = document.createElement("li");
    li.innerText = "Nenhum evento encontrado.";
    lista.appendChild(li);
  }
});

// Fecha modal
function fecharModal() {
  modalEventos.style.display = "none";
  document.getElementById("menu-definidores").style.display = "none";
}

// Troca estação pelo select
function mudarEstacao() {
  estacaoAtual = document.getElementById("estacao").value;
  renderCalendario();
}

// Troca ano pelo input
function mudarAno() {
  anoAtual = parseInt(document.getElementById("ano").value);
  if (anoAtual > 4900) anoAtual = 4900;
  renderCalendario();
}

// Navegação por botões (caso queira manter)
function proximo() {
  let idx = estacoes.indexOf(estacaoAtual);
  if (idx === 3) {
    anoAtual++;
    estacaoAtual = estacoes[0];
  } else {
    estacaoAtual = estacoes[idx + 1];
  }
  renderCalendario();
}

function anterior() {
  let idx = estacoes.indexOf(estacaoAtual);
  if (idx === 0) {
    anoAtual--;
    estacaoAtual = estacoes[3];
  } else {
    estacaoAtual = estacoes[idx - 1];
  }
  renderCalendario();
}

const toggleMenu = document.getElementById("toggle-menu");
const menuModal = document.getElementById("menu-definidores");

toggleMenu.addEventListener("click", () => {
  menuModal.style.display = "flex"; // abre
  prepararTimeline();
});

// Fechar clicando fora do conteúdo
menuModal.addEventListener("click", (e) => {
  if (e.target === menuModal) {
    menuModal.style.display = "none";
  }
});

// fechar clicando fora do conteúdo do modal de eventos
modalEventos.addEventListener("click", (e) => {
  if (e.target === modalEventos) {
    fecharModal();
  }
});

// Opcional: fechar com ESC
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    menuModal.style.display = "none";
    fecharModal();
  }
});



document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("estacao").value = estacaoAtual;
  document.getElementById("ano").value = anoAtual;
  renderCalendario();
  renderDefinidores();
});


