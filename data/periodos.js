// data/periodos.js
// Períodos com vários dias seguidos (plantio, colheita, estações de caça...).
// No calendário, cada período é uma linha na cor dele no topo dos quadrados,
// ligando o primeiro ao último dia (o quadrado não é pintado). O primeiro dia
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
  {
    // O calendário agrícola gira em torno do Festival das Colheitas (Verão 40):
    // a colheita dos grãos termina na véspera e o segundo plantio começa logo depois.
    //   plantio de primavera -> colheita dos grãos (Verão 15-39) -> festival
    //   plantio de verão (hortaliças) -> colheita de outono
    //   plantio de outono (trigo e centeio de inverno) -> grãos do verão seguinte
    nome: "Época de plantio",
    cor: "#6fbf73",
    intervalos: [
      { inicio: { estacao: "Primavera", dia: 1 }, fim: { estacao: "Primavera", dia: 30 }, descricao: "Semeadura de primavera: cevada, aveia, trigo de primavera e legumes." },
      { inicio: { estacao: "Verão", dia: 46 }, fim: { estacao: "Verão", dia: 56 }, descricao: "Segundo plantio, logo após o Festival das Colheitas: hortaliças e nabos para o outono." },
      { inicio: { estacao: "Outono", dia: 55 }, fim: { estacao: "Outono", dia: 80 }, descricao: "Semeadura de outono: trigo e centeio de inverno, que passam o inverno no campo e são colhidos na colheita dos grãos do verão seguinte." },
    ],
  },
  {
    nome: "Colheita",
    cor: "#e07b39",
    intervalos: [
      { inicio: { estacao: "Primavera", dia: 70 }, fim: { estacao: "Primavera", dia: 85 }, descricao: "Corte do feno." },
      { inicio: { estacao: "Verão", dia: 15 }, fim: { estacao: "Verão", dia: 39 }, descricao: "Colheita dos grãos (os da primavera e o trigo e centeio semeados no outono anterior), encerrada na véspera do Festival das Colheitas." },
      { inicio: { estacao: "Outono", dia: 25 }, fim: { estacao: "Outono", dia: 50 }, descricao: "Colheita das frutas, uvas e hortaliças." },
    ],
  },
];
