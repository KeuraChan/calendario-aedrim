// data/periodos.js
// Períodos com vários dias seguidos (plantio, colheita, estações de caça...).
// No calendário, cada dia do período fica pintado na cor dele, com uma faixa
// no topo ligando os quadrados do primeiro ao último dia. O primeiro dia
// ganha também o marcador de período (um traço na cor), como os de evento.
//
// Festivais com mais de um dia NÃO entram aqui: basta colocar "duracao"
// no próprio evento em eventos-fixos.js (ex.: duracao: 3).
//
// Campos:
//   nome       texto mostrado na legenda e no painel do dia
//   cor        cor em hexadecimal (#rrggbb)
//   inicio     { estacao, dia } primeiro dia
//   fim        { estacao, dia } último dia (pode estar em outra estação; se vier
//              "antes" do início, o período atravessa a virada do ano)
//   intervalos opcional, no lugar de inicio/fim: lista de { inicio, fim } para
//              períodos que acontecem mais de uma vez no ano (ex.: colheitas)
//   desde      opcional: primeiro ano em que o período existe
//   ate        opcional: último ano em que o período existe
//   descricao  opcional: texto extra no painel do dia (também vale dentro de
//              cada intervalo)

const periodos = [
  // ⚠ Datas de EXEMPLO: ajuste para as datas reais de Aedrim.
  {
    // Cada plantio combina com uma colheita abaixo:
    //   primavera -> grãos no fim do verão | verão -> hortaliças no outono
    //   outono (trigo e centeio de inverno) -> grãos no verão seguinte
    nome: "Época de plantio",
    cor: "#6fbf73",
    intervalos: [
      { inicio: { estacao: "Primavera", dia: 5 }, fim: { estacao: "Primavera", dia: 40 }, descricao: "Semeadura de primavera: cevada, aveia e legumes." },
      { inicio: { estacao: "Verão", dia: 28 }, fim: { estacao: "Verão", dia: 38 }, descricao: "Segundo plantio: hortaliças e nabos para o outono." },
      { inicio: { estacao: "Outono", dia: 55 }, fim: { estacao: "Outono", dia: 80 }, descricao: "Semeadura de outono: trigo e centeio de inverno." },
    ],
  },
  {
    nome: "Colheita",
    cor: "#e07b39",
    intervalos: [
      { inicio: { estacao: "Verão", dia: 15 }, fim: { estacao: "Verão", dia: 25 }, descricao: "Corte do feno." },
      { inicio: { estacao: "Verão", dia: 70 }, fim: { estacao: "Outono", dia: 10 }, descricao: "Colheita dos grãos." },
      { inicio: { estacao: "Outono", dia: 35 }, fim: { estacao: "Outono", dia: 50 }, descricao: "Colheita das frutas, uvas e hortaliças." },
    ],
  },
];
