// scripts/validar-eventos.js
// Confere os arquivos de data/ antes de publicar. Roda no GitHub Actions a cada
// push, e também localmente com:  node scripts/validar-eventos.js
// Erros fazem o check falhar; avisos só aparecem no log.

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const raiz = path.join(__dirname, "..");
const arquivos = ["data/config.js", "data/eventos-fixos.js", "data/campanha.js", "data/eventos.js"];

// Carrega os arquivos na mesma ordem do index.html, num contexto isolado
const contexto = vm.createContext({});
for (const arq of arquivos) {
  const codigo = fs.readFileSync(path.join(raiz, arq), "utf8");
  try {
    vm.runInContext(codigo, contexto, { filename: arq });
  } catch (e) {
    console.error(`ERRO: ${arq} não pôde ser lido (vírgula, chave ou aspas faltando?)\n  ${e.message}`);
    process.exit(1);
  }
}
// let/const ficam no escopo do script; expõe o que precisamos
const dados = vm.runInContext(
  "({ eventos, eventosFixos, eventosCampanha, anoAtual, estacaoAtual, anoMinimo, anoMaximo, referenciaLua })",
  contexto
);

const diasPorEstacao = { Primavera: 91, Verão: 91, Outono: 91, Inverno: 92 };
const camposConhecidos = new Set(["ano", "estacao", "dia", "eventos", "comemorativa", "definidor"]);
const erros = [];
const avisos = [];

function conferirData(onde, ano, estacao, dia) {
  if (!Number.isInteger(ano)) erros.push(`${onde}: "ano" precisa ser um número inteiro (está ${JSON.stringify(ano)})`);
  else if (ano < dados.anoMinimo || ano > dados.anoMaximo)
    erros.push(`${onde}: ano ${ano} fora dos limites do config.js (${dados.anoMinimo} a ${dados.anoMaximo})`);
  if (!(estacao in diasPorEstacao))
    erros.push(`${onde}: estação "${estacao}" inválida (use Primavera, Verão, Outono ou Inverno, com acento)`);
  else if (!Number.isInteger(dia) || dia < 1 || dia > diasPorEstacao[estacao])
    erros.push(`${onde}: dia ${JSON.stringify(dia)} fora do intervalo de ${estacao} (1 a ${diasPorEstacao[estacao]})`);
}

function conferirLista(nome, lista) {
  if (!Array.isArray(lista)) return erros.push(`${nome} não é uma lista`);
  lista.forEach((ev, i) => {
    const onde = `${nome}[${i}]${ev && ev.ano !== undefined ? ` (ano ${ev.ano}, ${ev.estacao} dia ${ev.dia})` : ""}`;
    if (!ev || typeof ev !== "object") return erros.push(`${onde}: não é um objeto`);
    conferirData(onde, ev.ano, ev.estacao, ev.dia);
    if (!Array.isArray(ev.eventos) || ev.eventos.length === 0)
      erros.push(`${onde}: "eventos" precisa ser uma lista com pelo menos um texto`);
    else
      ev.eventos.forEach((t, j) => {
        if (typeof t !== "string" || !t.trim()) erros.push(`${onde}: eventos[${j}] está vazio ou não é texto`);
        else if (t !== t.trim() || /\s{2,}/.test(t)) avisos.push(`${onde}: eventos[${j}] tem espaços sobrando`);
      });
    if (typeof ev.comemorativa !== "boolean") erros.push(`${onde}: "comemorativa" precisa ser true ou false`);
    if (ev.definidor !== undefined && typeof ev.definidor !== "boolean")
      erros.push(`${onde}: "definidor" precisa ser true ou false`);
    if (ev.definidor && ev.comemorativa) avisos.push(`${onde}: é definidor e comemorativo ao mesmo tempo`);
    for (const campo of Object.keys(ev))
      if (!camposConhecidos.has(campo)) avisos.push(`${onde}: campo desconhecido "${campo}" (erro de digitação?)`);
  });
}

conferirLista("eventosFixos", dados.eventosFixos);
conferirLista("eventosCampanha", dados.eventosCampanha);
conferirData("config.js (data atual)", dados.anoAtual, dados.estacaoAtual, 1);
conferirData("config.js (referenciaLua)", dados.referenciaLua.ano, dados.referenciaLua.estacao, dados.referenciaLua.dia);
if (dados.eventos.length !== dados.eventosFixos.length + dados.eventosCampanha.length)
  erros.push("data/eventos.js não junta todas as listas de eventos");

// Mesmo texto repetido no mesmo dia costuma ser cópia acidental
const vistos = new Map();
for (const ev of dados.eventos)
  for (const t of ev.eventos || []) {
    const chave = `${ev.ano}|${ev.estacao}|${ev.dia}|${t}`;
    if (vistos.has(chave)) avisos.push(`texto repetido no ano ${ev.ano}, ${ev.estacao} dia ${ev.dia}: "${t.slice(0, 60)}"`);
    vistos.set(chave, true);
  }

avisos.forEach((a) => console.log(`aviso: ${a}`));
erros.forEach((e) => console.error(`ERRO: ${e}`));
console.log(`\n${dados.eventos.length} eventos conferidos: ${erros.length} erro(s), ${avisos.length} aviso(s).`);
process.exit(erros.length ? 1 : 0);
