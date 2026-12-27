# Calendário de Aedrim

### Acesse o site: **[keurachan.github.io/calendario-aedrim](https://keurachan.github.io/calendario-aedrim/)**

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

- **Ano atual e limites:** definidos em `data/config.js`. Hoje o site abre no Verão do ano 4900, e o campo de ano vai de -1500 (`anoMinimo`) a 4900 (`anoMaximo`).
- **Fases da lua:** são 6 fases (Nova, Crescente, Meia-crescente, Cheia, Meia-minguante e Minguante), e cada uma dura 7 dias. O ciclo é calculado a partir de uma data de referência em `data/config.js` (`referenciaLua`: ano 4900, Verão, dia 3, Minguante).

---

## Estrutura dos arquivos

```
index.html            Página: tela de abertura, navegação, busca, legenda, calendário e painéis
css/style.css         Todo o visual (tema escuro, animações, versão para celular)
js/app.js             Lógica: monta o calendário, fases da lua, linha do tempo, busca e painéis
data/config.js        Ano e estação em que o site abre, limites de ano e referência da lua
data/eventos-fixos.js Feriados anuais e eventos definidores (história do mundo)
data/campanha.js      Eventos das sessões da campanha (únicos)
data/periodos.js      Períodos de vários dias (plantio, colheita...)
data/eventos.js       Junta as duas listas acima no array `eventos` usado pelo app
Editor de Eventos.bat Abre o editor de eventos no Windows
ferramentas/          Código do editor de eventos (Python)
scripts/              Validador dos eventos (roda no GitHub Actions)
assets/               Mapa de fundo (AedrimMap.webp original, -media 2560 px e -previa leve) e ícones das fases da lua
.github/workflows/    Workflow de deploy no GitHub Pages
```

Os scripts são carregados nesta ordem no `index.html`, e ela importa:
`config → eventos-fixos → campanha → periodos → eventos → app`.

---

## Como adicionar eventos

### Pelo editor (recomendado)

Dê dois cliques em **`Editor de Eventos.bat`**. É uma janela com menu para adicionar, ver, editar e excluir eventos, e para receber e enviar as mudanças ao GitHub. Precisa do [Python](https://www.python.org/downloads/) e do [Git](https://git-scm.com/downloads) instalados, e de uma pasta baixada com `git clone` (se não for, o editor se oferece para baixar uma).

- **Adicionar evento:** escolha a data, marque se é definidor ou feriado e escreva os acontecimentos, um por parágrafo. Se o dia já tem um registro do mesmo tipo, o texto é acrescentado a ele; se não tem, o editor cria o registro no arquivo certo e em ordem de data.
- **Receber (pull) / Enviar (push):** trabalham sempre no branch `desenvolvimento` e só mexem nos arquivos de eventos e no `config.js`. O editor também recebe as novidades ao abrir.
- **Publicar no site:** abre no GitHub a página do pull request de `desenvolvimento` para `main`.

O código fica em `ferramentas/editor-eventos/`. Testes: `python ferramentas/editor-eventos/testes.py`.

### Direto no arquivo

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

Para avançar o "presente" da campanha, mude `anoAtual`, `estacaoAtual` e `anoMaximo` em `data/config.js`. Não é preciso mexer em nenhum outro arquivo.

### Períodos (plantio, colheita, festivais de vários dias)

Um período aparece como uma linha suave na cor dele no topo dos quadrados, ligando o primeiro ao último dia (o quadrado em si não é pintado). O primeiro dia ganha também o marcador de período (um traço na cor dele), no mesmo padrão dos marcadores de evento. Os períodos da estação aparecem na legenda (ⓘ), e o painel do dia mostra "dia X de N".

- **Período do ano** (plantio, colheita...): adicione em `data/periodos.js`:

  ```js
  {
    nome: "Época de plantio",
    cor: "#6fbf73",                          // cor no formato #rrggbb
    inicio: { estacao: "Primavera", dia: 5 },
    fim: { estacao: "Primavera", dia: 40 },  // pode terminar em outra estação
    descricao: "Época de semear os campos.", // opcional
    // desde: 4000, ate: 4900,               // opcional: só nesses anos
  },
  ```

- **Período que acontece várias vezes no ano** (como as colheitas): troque `inicio`/`fim` por uma lista `intervalos`, cada um com seu `inicio`, `fim` e, se quiser, sua `descricao`:

  ```js
  {
    nome: "Colheita",
    cor: "#e07b39",
    intervalos: [
      { inicio: { estacao: "Verão", dia: 15 }, fim: { estacao: "Verão", dia: 25 }, descricao: "Corte do feno." },
      { inicio: { estacao: "Verão", dia: 70 }, fim: { estacao: "Outono", dia: 10 }, descricao: "Colheita dos grãos." },
    ],
  },
  ```

- **Festival com vários dias:** no próprio evento em `data/eventos-fixos.js`, acrescente `duracao` com o número de dias. Por exemplo, `duracao: 5` num festival do dia 40 marca do dia 40 ao 44.

### Conferência automática

A cada push no `desenvolvimento` ou na `main`, o GitHub Actions roda `scripts/validar-eventos.js`. Ele confere se cada evento tem estação válida (com acento), dia dentro da estação, ano dentro dos limites do `config.js`, campos `true`/`false` corretos e se os arquivos não têm erro de sintaxe (vírgula, chave ou aspas faltando). Se algo estiver errado, o check fica vermelho na aba **Actions** e o log diz qual evento corrigir. Para rodar no computador: `node scripts/validar-eventos.js`.

---
