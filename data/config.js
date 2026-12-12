// data/config.js
// Configurações do calendário. Para avançar a campanha, normalmente só este arquivo muda.

// Data em que o site abre (o "presente" da campanha)
let anoAtual = 4900;
let estacaoAtual = "Verão";

// Limites do campo de ano. anoMaximo costuma ser o mesmo ano do presente.
// anoMinimo precisa alcançar o evento mais antigo (hoje, ano -1000).
const anoMinimo = -1000;
const anoMaximo = 4900;

// Referência das fases da lua: um dia conhecido e a fase dele.
// Cada fase dura 7 dias. Fases: 0=Nova, 1=Crescente, 2=Meia-crescente,
// 3=Cheia, 4=Meia-minguante, 5=Minguante
const referenciaLua = { ano: 4900, estacao: "Verão", dia: 3, fase: 5 };
