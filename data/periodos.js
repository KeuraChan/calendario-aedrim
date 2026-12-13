// data/periodos.js
// Períodos com vários dias seguidos (plantio, colheita, estações de caça...).
// No calendário, cada dia do período ganha a cor dele e uma faixa no topo
// que liga os quadrados, do primeiro ao último dia.
//
// Festivais com mais de um dia NÃO entram aqui: basta colocar "duracao"
// no próprio evento em eventos-fixos.js (ex.: duracao: 3).
//
// Campos:
//   nome    texto mostrado na legenda e no painel do dia
//   cor     cor em hexadecimal (#rrggbb)
//   inicio  { estacao, dia } primeiro dia
//   fim     { estacao, dia } último dia (pode estar em outra estação; se vier
//           "antes" do início, o período atravessa a virada do ano)
//   desde   opcional: primeiro ano em que o período existe
//   ate     opcional: último ano em que o período existe
//   descricao opcional: texto extra no painel do dia

const periodos = [
  // ⚠ Datas de EXEMPLO: ajuste para as datas reais de Aedrim.
  {
    nome: "Plantio",
    cor: "#6fbf73",
    inicio: { estacao: "Primavera", dia: 5 },
    fim: { estacao: "Primavera", dia: 40 },
    descricao: "Época de semear os campos.",
  },
  {
    nome: "Colheita",
    cor: "#e07b39",
    inicio: { estacao: "Verão", dia: 70 },
    fim: { estacao: "Outono", dia: 30 },
    descricao: "Época de colher e armazenar.",
  },
];
