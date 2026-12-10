// data/eventos.js
// Junta todas as fontes de eventos no array único usado pelo app.
// Ordem de carregamento no index.html: config → eventos-fixos → campanha → eventos → app.

const eventos = [...eventosFixos, ...eventosCampanha];
