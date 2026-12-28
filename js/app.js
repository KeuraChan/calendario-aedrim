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

// Índice "estação|dia" -> eventos daquele dia (de todos os anos).
// Montado uma vez; evita varrer a lista inteira para cada um dos 91 dias.
const indiceEventos = new Map();
eventos.forEach((e) => {
  const chave = `${e.estacao}|${e.dia}`;
  if (!indiceEventos.has(chave)) indiceEventos.set(chave, []);
  indiceEventos.get(chave).push(e);
});

// Eventos visíveis num dia: os do ano exato + feriados já criados naquele ano
function eventosDoDiaAtual(dia) {
  return (indiceEventos.get(`${estacaoAtual}|${dia}`) || []).filter(
    (e) => e.ano === anoAtual || (e.comemorativa && anoAtual >= e.ano)
  );
}

// ==== PERÍODOS (vários dias seguidos: plantio, colheita, festivais longos) ====
// Dia do ano (1 a 365) a partir de estação + dia
const diasAntesDaEstacao = {};
estacoes.reduce((soma, est) => ((diasAntesDaEstacao[est] = soma), soma + diasPorEstacao[est]), 0);
const DIAS_NO_ANO = estacoes.reduce((soma, est) => soma + diasPorEstacao[est], 0);
const diaDoAno = (estacao, dia) => diasAntesDaEstacao[estacao] + dia;
const COR_FESTIVAL = "#e9b949";

// Junta os períodos de data/periodos.js com os festivais que têm "duracao"
const todosPeriodos = [
  // um período pode ter vários intervalos no ano (ex.: mais de uma colheita)
  ...(typeof periodos !== "undefined" ? periodos : []).flatMap((p) =>
    (p.intervalos || [{ inicio: p.inicio, fim: p.fim }]).map((t) => ({
      nome: p.nome,
      cor: p.cor,
      descricao: t.descricao || p.descricao,
      ini: diaDoAno(t.inicio.estacao, t.inicio.dia),
      fim: diaDoAno(t.fim.estacao, t.fim.dia),
      desde: p.desde,
      ate: p.ate,
    }))
  ),
  ...eventos
    .filter((e) => e.duracao > 1)
    .map((e) => {
      const ini = diaDoAno(e.estacao, e.dia);
      return {
        nome: e.eventos[0],
        cor: COR_FESTIVAL,
        ini,
        fim: ((ini + e.duracao - 2) % DIAS_NO_ANO) + 1,
        desde: e.ano,
        ate: e.comemorativa ? undefined : e.ano, // evento único: só no ano dele
        festival: true,
      };
    }),
];

const duracaoDoPeriodo = (p) => ((p.fim - p.ini + DIAS_NO_ANO) % DIAS_NO_ANO) + 1;
function periodoContem(p, n) {
  return p.ini <= p.fim ? n >= p.ini && n <= p.fim : n >= p.ini || n <= p.fim; // atravessa a virada do ano
}
function periodosDoDiaAtual(dia) {
  const n = diaDoAno(estacaoAtual, dia);
  return todosPeriodos.filter(
    (p) =>
      (p.desde === undefined || anoAtual >= p.desde) &&
      (p.ate === undefined || anoAtual <= p.ate) &&
      periodoContem(p, n)
  );
}

// Faixas no topo do quadrado: ligam os dias do mesmo período por cima do espaço entre eles
function desenharPeriodos(dia, d, periodosDoDia, colunas) {
  if (!periodosDoDia.length) return;
  dia.classList.add("tem-periodo");
  const n = diaDoAno(estacaoAtual, d);
  const coluna = (d - 1) % colunas; // 10 colunas no computador, menos no celular
  periodosDoDia.slice(0, 3).forEach((p, i) => {
    const faixa = document.createElement("span");
    faixa.className = "faixa";
    faixa.style.setProperty("--cor", p.cor);
    faixa.style.setProperty("--nivel", i);
    if (n === p.ini) faixa.classList.add("comeca");
    if (n === p.fim) faixa.classList.add("termina");
    if (coluna === 0) faixa.classList.add("borda-esq");
    if (coluna === colunas - 1 || d === diasPorEstacao[estacaoAtual]) faixa.classList.add("borda-dir");
    faixa.title = p.nome;
    dia.appendChild(faixa);
  });
}

// Legenda: lista os períodos que aparecem na estação atual
function atualizarLegendaPeriodos() {
  const lista = document.getElementById("legenda-periodos");
  const titulo = document.getElementById("legenda-periodos-titulo");
  if (!lista) return;
  const vistos = new Map();
  for (let d = 1; d <= diasPorEstacao[estacaoAtual]; d++)
    periodosDoDiaAtual(d).forEach((p) => vistos.set(p.nome, p));
  lista.innerHTML = "";
  vistos.forEach((p) => {
    const li = document.createElement("li");
    const cor = document.createElement("span");
    cor.className = "evento periodo";
    cor.style.setProperty("--cor", p.cor);
    li.append(cor, document.createTextNode(p.nome));
    lista.appendChild(li);
  });
  if (titulo) titulo.hidden = vistos.size === 0;
}

// Quantas colunas o CSS está usando agora (muda entre computador e celular)
function colunasDoCalendario() {
  const cal = document.getElementById("calendario");
  return getComputedStyle(cal).gridTemplateColumns.split(" ").filter(Boolean).length || 10;
}

// Se o número de colunas mudar (girar o celular, redimensionar), redesenha as faixas
let colunasDesenhadas = 0;
window.addEventListener("resize", () => {
  if (colunasDesenhadas && colunasDoCalendario() !== colunasDesenhadas) renderCalendario();
});

// Renderiza o calendário
function renderCalendario() {
  const cal = document.getElementById("calendario");
  cal.innerHTML = "";
  sincronizarFiltros();
  const titulo = document.getElementById("titulo");
  const novoTitulo = `${estacaoAtual} · Ano ${anoAtual}`;
  if (titulo.textContent !== novoTitulo) {
    titulo.textContent = novoTitulo;
    titulo.classList.remove("trocou");
    void titulo.offsetWidth; // reinicia a animação
    titulo.classList.add("trocou");
  }

  const colunas = colunasDoCalendario();
  const fragmento = document.createDocumentFragment(); // monta fora da página e insere de uma vez
  for (let d = 1; d <= diasPorEstacao[estacaoAtual]; d++) {
    const dia = document.createElement("div");
    dia.classList.add("dia");
    dia.dataset.dia = d;
    dia.style.setProperty("--i", d); // atraso da animação de entrada

    const num = document.createElement("span");
    num.className = "num";
    num.textContent = d;
    dia.appendChild(num);

    // Busca eventos e períodos do dia
    const eventosDoDia = eventosDoDiaAtual(d);
    const periodosDoDia = periodosDoDiaAtual(d);
    desenharPeriodos(dia, d, periodosDoDia, colunas);

    if (eventosDoDia.length > 0) {
      dia.classList.add("tem-evento");
      if (eventosDoDia.some((e) => e.definidor)) dia.classList.add("tem-definidor");
      else if (eventosDoDia.some((e) => e.comemorativa)) dia.classList.add("tem-comemorativo");

      // Marcadores (formas desenhadas no CSS)
      const containerMarcadores = document.createElement("div");
      containerMarcadores.className = "marcadores";

      eventosDoDia.forEach((evento) => {
        const marcador = document.createElement("span");
        marcador.classList.add("evento", tipoDoEvento(evento));
        containerMarcadores.appendChild(marcador);
      });

      dia.appendChild(containerMarcadores);
    }

    // Marcador de período (traço na cor dele), no mesmo padrão dos marcadores de evento.
    // Aparece no primeiro dia de cada período, para não repetir em todos os dias.
    const n = diaDoAno(estacaoAtual, d);
    const inicios = periodosDoDia.filter((p) => p.ini === n || d === 1);
    if (inicios.length) {
      let cont = dia.querySelector(".marcadores");
      if (!cont) {
        cont = document.createElement("div");
        cont.className = "marcadores";
        dia.appendChild(cont);
      }
      inicios.forEach((p) => {
        const marcador = document.createElement("span");
        marcador.className = "evento periodo";
        marcador.style.setProperty("--cor", p.cor);
        marcador.title = p.nome;
        cont.appendChild(marcador);
      });
    }

    // Clique: animação de onda + abre o modal com os eventos e períodos do dia
    if (eventosDoDia.length || periodosDoDia.length) {
      dia.classList.add("clicavel");
      dia.onclick = (e) => {
        ondaNoCard(dia, e);
        abrirModal(d);
      };
    }

    // Fase da lua: o PNG vira máscara e ganha a cor do tema (ver .dia::after)
    const lua = getFaseDaLua(anoAtual, estacaoAtual, d);
    // URL absoluta: evita diferenças entre navegadores ao resolver url() dentro de var()
    dia.style.setProperty("--lua", `url("${new URL("assets/" + lua, document.baseURI).href}")`);

    fragmento.appendChild(dia);
  }
  cal.appendChild(fragmento);
  colunasDesenhadas = colunas;
  atualizarLegendaPeriodos();
}

function tipoDoEvento(e) {
  if (e.definidor) return "definidor";
  if (e.comemorativa) return "comemorativo";
  return "unico";
}

// Onda que se espalha a partir do ponto clicado
function ondaNoCard(card, e) {
  const r = card.getBoundingClientRect();
  const onda = document.createElement("span");
  onda.className = "onda";
  const x = e && e.clientX ? e.clientX - r.left : r.width / 2;
  const y = e && e.clientY ? e.clientY - r.top : r.height / 2;
  onda.style.left = x + "px";
  onda.style.top = y + "px";
  let recorte = card.querySelector(".recorte");
  if (!recorte) {
    recorte = document.createElement("span");
    recorte.className = "recorte";
    card.appendChild(recorte);
  }
  recorte.appendChild(onda);
  onda.addEventListener("animationend", () => onda.remove());
}

// ==== FASES DA LUA ====
// ponto de referência definido em data/config.js (referenciaLua)
const baseLua = referenciaLua;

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
  if (!tl.scroll || !tl.trilho || !tl.linha || !tl.progresso) {
    console.error("Linha do tempo: faltam elementos #tl-* no index.html");
    tl.itens = [];
    return;
  }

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
  // scaleY em vez de height: não recalcula o layout a cada quadro do scroll
  const total = ultimo - primeiro;
  tl.progresso.style.transform = `scaleY(${total > 0 ? preenchido / total : 0})`;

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
  // só redesenha o calendário se mudou de estação/ano (senão só troca o destaque)
  const mudou = ev.ano !== anoAtual || ev.estacao !== estacaoAtual;
  anoAtual = ev.ano;
  estacaoAtual = ev.estacao;

  document.getElementById("estacao").value = estacaoAtual;
  document.getElementById("ano").value = anoAtual;

  if (mudou) renderCalendario();

  document.querySelectorAll("#calendario .dia").forEach((d) => {
    if (Number(d.dataset.dia) === ev.dia) {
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
  abrirModal(ev.dia);
}

// ==== ABRIR / FECHAR COM ANIMAÇÃO ====
const DURACAO_FECHAR = 260; // ms, igual às animações "fechando" do CSS

function abrirOverlay(el) {
  clearTimeout(el._timerFechar);
  el.classList.remove("fechando");
  el.style.display = "flex";
}

function fecharOverlay(el) {
  if (el.style.display !== "flex" || el.classList.contains("fechando")) return;
  const fim = () => {
    el.style.display = "none";
    el.classList.remove("fechando");
  };
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return fim();
  el.classList.add("fechando");
  el._timerFechar = setTimeout(fim, DURACAO_FECHAR);
}

// Abre modal de eventos
function abrirModal(dia) {
  const eventosDoDia = eventosDoDiaAtual(dia);

  // título + selo do tipo principal do dia
  const h2 = document.getElementById("modal-data");
  h2.textContent = `${dia} de ${estacaoAtual}, Ano ${anoAtual}`;
  let selo = null;
  if (eventosDoDia.some((e) => e.definidor)) selo = ["definidor", "Evento Definidor"];
  else if (eventosDoDia.some((e) => e.comemorativa)) selo = ["comemorativo", "Comemorativo"];
  if (selo) {
    const s = document.createElement("span");
    s.className = `selo ${selo[0]}`;
    s.textContent = selo[1];
    h2.appendChild(s);
  }

  const lista = document.getElementById("modal-eventos");
  lista.innerHTML = "";
  let i = 0; // ordem da animação de entrada

  // períodos (com a posição no período) aparecem primeiro
  periodosDoDiaAtual(dia).forEach((p) => {
    const n = diaDoAno(estacaoAtual, dia);
    const li = document.createElement("li");
    li.className = "item periodo";
    li.style.setProperty("--cor", p.cor);
    li.style.setProperty("--i", i++);
    const posicao = ((n - p.ini + DIAS_NO_ANO) % DIAS_NO_ANO) + 1;
    li.textContent = `${p.nome} · dia ${posicao} de ${duracaoDoPeriodo(p)}`;
    if (p.descricao) {
      const desc = document.createElement("small");
      desc.textContent = p.descricao;
      li.appendChild(desc);
    }
    lista.appendChild(li);
  });

  // definidores → comemorativos → únicos, com separador entre os grupos
  const grupos = [
    ["definidor", eventosDoDia.filter((e) => e.definidor)],
    ["comemorativo", eventosDoDia.filter((e) => e.comemorativa && !e.definidor)],
    ["unico", eventosDoDia.filter((e) => !e.comemorativa && !e.definidor)],
  ].filter(([, evs]) => evs.length);

  grupos.forEach(([tipo, evs], g) => {
    if (g > 0 || i > 0) {
      const sep = document.createElement("li");
      sep.className = "separador";
      sep.setAttribute("aria-hidden", "true");
      lista.appendChild(sep);
    }
    evs.forEach((ev) =>
      ev.eventos.forEach((txt) => {
        const li = document.createElement("li");
        li.className = `item ${tipo}`;
        li.style.setProperty("--i", i++); // entrada em cascata
        li.textContent = txt;
        lista.appendChild(li);
      })
    );
  });

  lista.scrollTop = 0;
  abrirOverlay(modalEventos);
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

  // ordena do mais recente para o mais antigo: ano, depois estação, depois dia
  encontrados.sort(
    (a, b) => chaveTempo(b.ano, b.estacao) - chaveTempo(a.ano, a.estacao) || b.dia - a.dia
  );

  encontrados.forEach(ev => {
  // pega apenas os textos que contêm o termo
  const textosFiltrados = ev.eventos.filter(txt =>
    txt.toLowerCase().includes(termo)
  );

  textosFiltrados.forEach(txt => {
    // Linha 1: Ano (maior), Dia, Estação  ·  Linha 2: o evento
    const li = document.createElement("li");
    li.className = "resultado";

    const data = document.createElement("div");
    data.className = "res-data";

    const marcador = document.createElement("span");
    marcador.className = `evento ${tipoDoEvento(ev)}`; // mesma forma do calendário

    const ano = document.createElement("span");
    ano.className = "res-ano";
    ano.textContent = `Ano ${ev.ano}`;

    const diaEstacao = document.createElement("span");
    diaEstacao.className = "res-dia";
    diaEstacao.textContent = `Dia ${ev.dia}, ${ev.estacao}`;

    data.append(marcador, ano, diaEstacao);

    const texto = document.createElement("div");
    texto.className = "res-texto";
    texto.textContent = txt;

    li.append(data, texto);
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
  fecharOverlay(modalEventos);
  fecharOverlay(menuModal);
}

// ==== PAINEL DE BAIXO (celular): arrastar para baixo fecha ====
(function arrastarParaFechar() {
  const painel = document.getElementById("modal-conteudo");
  const topo = painel.querySelector(".modal-topo");
  let arrasto = null;

  topo.addEventListener("pointerdown", (e) => {
    if (!matchMedia("(max-width: 640px)").matches) return;
    if (e.target.closest("#fechar")) return;
    arrasto = { y: e.clientY, dy: 0 };
    painel.classList.add("arrastando");
  });

  window.addEventListener("pointermove", (e) => {
    if (!arrasto) return;
    arrasto.dy = Math.max(0, e.clientY - arrasto.y);
    painel.style.transform = `translateY(${arrasto.dy}px)`;
  });

  const soltar = () => {
    if (!arrasto) return;
    const dy = arrasto.dy;
    arrasto = null;
    painel.classList.remove("arrastando");
    if (dy > 90) {
      painel.style.setProperty("--saida", dy + "px"); // continua de onde o dedo soltou
      fecharModal();
      setTimeout(() => {
        painel.style.transform = "";
        painel.style.removeProperty("--saida");
      }, DURACAO_FECHAR);
    } else {
      painel.style.transform = ""; // volta com transição (CSS)
    }
  };
  window.addEventListener("pointerup", soltar);
  window.addEventListener("pointercancel", soltar);
})();

// Mantém iguais os filtros do topo e os da barra fixa (que aparece ao rolar)
function sincronizarFiltros() {
  for (const id of ["estacao", "estacao-barra"]) document.getElementById(id).value = estacaoAtual;
  for (const id of ["ano", "ano-barra"]) document.getElementById(id).value = anoAtual;
}

// Troca estação pelo select
function mudarEstacao() {
  estacaoAtual = document.getElementById("estacao").value;
  renderCalendario();
}

// Troca ano pelo input
function mudarAno() {
  const campo = document.getElementById("ano");
  const valor = parseInt(campo.value, 10);
  if (!Number.isNaN(valor)) anoAtual = Math.min(anoMaximo, Math.max(anoMinimo, valor));
  campo.value = anoAtual; // mostra o valor corrigido se passou dos limites
  renderCalendario();
}

// Liga os controles do HTML (antes eram onchange/onclick direto no index.html)
document.getElementById("estacao").addEventListener("change", mudarEstacao);
document.getElementById("ano").addEventListener("change", mudarAno);
// filtros da barra fixa: copiam o valor para os do topo e usam as mesmas funções
document.getElementById("estacao-barra").addEventListener("change", (e) => {
  document.getElementById("estacao").value = e.target.value;
  mudarEstacao();
});
document.getElementById("ano-barra").addEventListener("change", (e) => {
  document.getElementById("ano").value = e.target.value;
  mudarAno();
});
document.querySelector(".barra-logo").addEventListener("click", (e) => {
  e.preventDefault();
  window.scrollTo({ top: 0, behavior: "smooth" });
});
document.getElementById("fechar").addEventListener("click", fecharModal);

const toggleMenu = document.getElementById("toggle-menu");
const menuModal = document.getElementById("menu-definidores");

// o botão compacto da barra fixa abre a mesma linha do tempo
document.querySelector(".barra-tl").addEventListener("click", () => toggleMenu.click());

toggleMenu.addEventListener("click", () => {
  abrirOverlay(menuModal);
  prepararTimeline();
});

// Botão ✖ do menu (essencial no celular, onde o menu ocupa a tela toda)
document.getElementById("tl-fechar").addEventListener("click", () => {
  fecharOverlay(menuModal);
});

// Legenda: no celular não existe "hover", então abre/fecha com toque
const legenda = document.getElementById("legenda");
legenda.addEventListener("click", (e) => {
  e.stopPropagation();
  legenda.classList.toggle("aberta");
});
document.addEventListener("click", () => legenda.classList.remove("aberta"));

// Fechar clicando fora do conteúdo
menuModal.addEventListener("click", (e) => {
  if (e.target === menuModal) {
    fecharOverlay(menuModal);
  }
});

// fechar clicando fora do conteúdo do modal de eventos
modalEventos.addEventListener("click", (e) => {
  if (e.target === modalEventos) {
    fecharModal();
  }
});

// Fechar com ESC
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") fecharModal();
});



// ==== BUSCA VIRA BARRA NO TOPO AO ROLAR ====
// O CSS (position: sticky) faz a busca grudar; aqui só detectamos QUANDO grudou
// para trocar o visual para "barra" (classe .fixa).
(function buscaFixa() {
  const container = document.getElementById("busca-container");
  const sentinela = document.createElement("div");
  sentinela.className = "busca-sentinela";
  sentinela.setAttribute("aria-hidden", "true");
  container.before(sentinela);

  new IntersectionObserver(([e]) => {
    const grudou = !e.isIntersecting && e.boundingClientRect.top < 0;
    container.classList.toggle("fixa", grudou);
  }).observe(sentinela);
})();

// ==== TELA DE ABERTURA: NUVENS SE ABRINDO ====
(function abertura() {
  const tela = document.getElementById("abertura");
  if (!tela) return;

  const TEMPO_MINIMO = 1200; // ms na tela, para a animação não "piscar" em conexões rápidas
  const TEMPO_MAXIMO = 5000; // abre mesmo se algo demorar demais (ex.: internet lenta, fonte sem internet)
  const DURACAO_ABRIR = 2100; // igual à transição mais longa das nuvens no CSS
  const INICIO_ZOOM = 1500; // ms depois de abrir: o continente fica à vista e então aproxima
  const INICIO_CALENDARIO = 2000; // ms depois de abrir: o calendário começa a descer
  const reduzir = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const paginaCarregou = new Promise((ok) => {
    if (document.readyState === "complete") ok();
    else window.addEventListener("load", ok, { once: true });
  });
  const fontesCarregaram = document.fonts ? document.fonts.ready : Promise.resolve();
  const limite = new Promise((ok) => setTimeout(ok, TEMPO_MAXIMO));

  let aberta = false;
  function abrir() {
    if (aberta) return;
    aberta = true;
    tela.classList.add("abrindo");
    if (reduzir) {
      document.body.classList.remove("intro", "carregando");
    } else {
      // nuvens abrem → continente visto de cima → zoom → calendário desce e entra em foco
      document.body.classList.add("descida"); // o topo desce junto, já visível (ver css)
      setTimeout(() => document.body.classList.remove("intro"), INICIO_ZOOM);
      setTimeout(() => document.body.classList.remove("carregando"), INICIO_CALENDARIO); // libera as animações do site
    }
    setTimeout(() => tela.remove(), reduzir ? 350 : DURACAO_ABRIR);
  }

  Promise.race([Promise.all([paginaCarregou, fontesCarregaram]), limite]).then(() => {
    const espera = reduzir ? 0 : Math.max(0, TEMPO_MINIMO - performance.now());
    setTimeout(abrir, espera);
  });

  tela.addEventListener("click", abrir); // clique pula a espera
})();

// ==== MAPA NÍTIDO DO FUNDO ====
// Só começa a baixar depois que a página carregou (não disputa a internet com o
// resto do site). Telas comuns recebem a versão média (2560 px, ~850 KB); telas
// muito grandes/nítidas, a original. Quem pediu "economia de dados" fica na prévia.
(function mapaNitido() {
  const camada = document.getElementById("mapa-hd");
  if (!camada) return;
  const conexao = navigator.connection || {};
  if (conexao.saveData || /(^|-)2g$/.test(conexao.effectiveType || "")) return;
  const largura = Math.max(screen.width, screen.height) * (window.devicePixelRatio || 1);
  const arquivo = largura > 2800 ? "assets/AedrimMap.webp" : "assets/AedrimMap-media.webp";
  const baixar = () => {
    const img = new Image();
    img.onload = () => {
      camada.style.backgroundImage = `url("${img.src}")`;
      requestAnimationFrame(() => camada.classList.add("pronto"));
    };
    img.src = arquivo;
  };
  if (document.readyState === "complete") baixar();
  else window.addEventListener("load", baixar, { once: true });
})();

document.addEventListener("DOMContentLoaded", () => {
  const campoAno = document.getElementById("ano");
  campoAno.min = anoMinimo; // limites vêm de data/config.js
  campoAno.max = anoMaximo;
  const anoBarra = document.getElementById("ano-barra");
  anoBarra.min = anoMinimo;
  anoBarra.max = anoMaximo;
  document.getElementById("estacao").value = estacaoAtual;
  campoAno.value = anoAtual;
  renderCalendario();
  renderDefinidores();
});


