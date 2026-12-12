# Calendário de Aedrim

### 🌙 Acesse o site: **[keurachan.github.io/calendario-aedrim](https://keurachan.github.io/calendario-aedrim/)**

Calendário interativo do mundo de RPG de mesa **Aedrim**. Ele mostra aos jogadores os feriados, os eventos históricos e os acontecimentos da campanha ao longo dos anos. É um site estático (HTML, CSS e JavaScript puro, sem build nem dependências), publicado pelo GitHub Pages.

---

## Como usar o site

- **Navegação:** escolha a **Estação** e o **Ano** no topo. O calendário mostra todos os dias daquela estação.
- **Dias com evento:** têm marcadores. Clique no dia para abrir o painel com todos os eventos dele (no celular, o painel sobe de baixo e pode ser arrastado para fechar).
- **Busca:** digite pelo menos 2 letras em "Buscar eventos..." para procurar em todos os eventos. Clicar num resultado leva direto ao dia.
- **Linha do Tempo:** o botão abre a lista dos Eventos Definidores em ordem cronológica. Role para avançar no tempo e clique para ir até o evento.
- **Legenda** (ícone ⓘ): explica os marcadores.
- **Fase da lua:** cada dia mostra a fase da lua.

### Tipos de evento

| Marcador | Tipo | Quando aparece |
|---|---|---|
| Definidor | Marco histórico do mundo | Só no ano em que aconteceu; também entra na Linha do Tempo |
| Comemorativo | Feriado ou festival anual | Todo ano, a partir do ano em que foi criado |
| Único | Acontecimento da campanha | Só no ano em que aconteceu |

---

## Como o calendário funciona

- **Ano de Aedrim:** 4 estações, num total de 365 dias.

  | Estação | Dias |
  |---|---|
  | Primavera | 91 |
  | Verão | 91 |
  | Outono | 91 |
  | Inverno | 92 |

- **Ano atual:** definido em `data/config.js` (hoje, Verão do ano 4900). O site abre nessa data e não deixa avançar além do ano 4900.
- **Fases da lua:** são 6 fases (Nova, Crescente, Meia-crescente, Cheia, Meia-minguante e Minguante), e cada uma dura 7 dias. O ciclo é calculado a partir de uma data de referência em `js/app.js` (`baseLua`: ano 4900, Verão, dia 3, Minguante).

---

## Estrutura dos arquivos

```
index.html            Página: tela de abertura, navegação, busca, legenda, calendário e painéis
css/style.css         Todo o visual (tema escuro, animações, versão para celular)
js/app.js             Lógica: monta o calendário, fases da lua, linha do tempo, busca e painéis
data/config.js        Ano e estação em que o site abre
data/eventos-fixos.js Feriados anuais e eventos definidores (história do mundo)
data/campanha.js      Eventos das sessões da campanha (únicos)
data/eventos.js       Junta as duas listas acima no array `eventos` usado pelo app
assets/               Mapa de fundo (AedrimMap.jpg) e ícones das fases da lua
.github/workflows/    Workflow de deploy no GitHub Pages
```

Os scripts são carregados nesta ordem no `index.html`, e ela importa:
`config → eventos-fixos → campanha → eventos → app`.

---

## Como adicionar eventos

Cada evento é um objeto nas listas de `data/`:

```js
{
  ano: 4900,              // ano em que aconteceu (ou em que o feriado começou)
  estacao: "Verão",       // "Primavera", "Verão", "Outono" ou "Inverno" (com acento)
  dia: 28,                // dia dentro da estação (1 a 91, ou 92 no Inverno)
  eventos: [              // um ou mais textos que aparecem no painel do dia
    "Descrição do que aconteceu."
  ],
  comemorativa: false,    // true = feriado que se repete todo ano
  definidor: true,        // opcional: true = marco histórico (entra na Linha do Tempo)
},
```

- **Sessão da campanha:** adicione em `data/campanha.js` com `comemorativa: false`.
- **Feriado anual:** adicione em `data/eventos-fixos.js` com `comemorativa: true`.
- **Evento histórico:** adicione na seção "EVENTOS DEFINIDORES" de `data/eventos-fixos.js` com `definidor: true`.

Para avançar o "presente" da campanha, mude `anoAtual` e `estacaoAtual` em `data/config.js`. Se passar do ano 4900, aumente também o limite em `index.html` (`max="4900"` no campo de ano) e em `js/app.js` (função `mudarAno`).

---

## Desenvolvimento e publicação

- **`desenvolvimento`:** branch onde as mudanças são feitas e testadas.
- **`main`:** produção. Tudo o que entra na `main` é publicado no GitHub Pages.

Para testar localmente, abra o `index.html` no navegador ou rode um servidor simples na pasta do projeto (por exemplo, `python -m http.server`) e acesse `http://localhost:8000`.
