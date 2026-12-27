"""Editor de eventos do Calendário de Aedrim (janela).

Precisa só do Python com tkinter (já vem no instalador do Windows) e do Git.
"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import unicodedata
import webbrowser
from tkinter import filedialog, messagebox, simpledialog, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sincronizar
from dados import DIAS, ESTACOES, AnoForaDoLimite, Base, ErroDados, Evento, limpar_textos
from sincronizar import ErroGit, Repositorio

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# Mesma paleta de css/style.css
FUNDO, PAINEL, PAINEL_CLARO, BORDA = "#121214", "#1a1a1d", "#232328", "#3d3d45"
TEXTO, SUAVE = "#ece6da", "#a69f92"
CARMESIM, CARMESIM_ESCURO, OURO, AZUL = "#f54242", "#8f1d1d", "#e9b949", "#6aa7e0"
COR_TIPO = {"Definidor": CARMESIM, "Feriado": OURO, "Único": AZUL}
TODAS, TODOS = "Todas as estações", "Todos os tipos"


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


class Editor(tk.Tk):
    def __init__(self, raiz=RAIZ, sincronizar_ao_abrir=True):
        super().__init__()
        self.title("Editor de eventos · Calendário de Aedrim")
        self.escala = max(1.0, self.winfo_fpixels("1i") / 96)
        self.geometry(f"{self.px(1120)}x{self.px(720)}")
        self.minsize(self.px(940), self.px(600))
        self.configure(bg=FUNDO)
        self.raiz = raiz
        self.base = Base(raiz)
        self.repo = Repositorio(raiz)
        self.ligado = False
        self.ocupado = False
        self.fila = queue.Queue()
        self.editando = None      # registro aberto no formulário (None = evento novo)
        self.original = None      # formulário como foi aberto, para saber se há algo não salvo
        self.pagina = None
        self._estilos()
        self._montar_menu()
        self.area = tk.Frame(self, bg=FUNDO)
        self.area.grid(row=0, column=1, sticky="nsew", padx=self.px(24), pady=self.px(18))
        self.area.rowconfigure(0, weight=1)
        self.area.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.paginas = {"lista": self._pagina_lista(), "form": self._pagina_form(), "enviar": self._pagina_enviar()}
        self.status = tk.Label(self, bg=PAINEL, fg=SUAVE, anchor="w", font=self.fonte(9),
                               padx=self.px(14), pady=self.px(6))
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.bind("<Control-s>", lambda e: self.pagina == "form" and self.salvar())
        self.mostrar("lista")
        self.after(80, self._ver_fila)
        if sincronizar_ao_abrir:
            self.after(200, self.conectar)

    # ------------------------------------------------------------- aparência

    def px(self, n):
        return round(n * self.escala)

    @staticmethod
    def fonte(tam=10, *extra):
        return ("Segoe UI", tam, *extra)

    def _estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=FUNDO, foreground=TEXTO, font=self.fonte(), bordercolor=BORDA,
                    lightcolor=PAINEL, darkcolor=PAINEL, troughcolor=PAINEL, focuscolor=OURO)
        s.configure("TLabel", background=FUNDO)
        s.configure("Suave.TLabel", foreground=SUAVE)
        s.configure("Titulo.TLabel", font=("Georgia", 18), foreground=OURO)
        for nome in ("TEntry", "TCombobox", "TSpinbox"):
            s.configure(nome, fieldbackground=PAINEL_CLARO, background=PAINEL_CLARO, foreground=TEXTO,
                        insertcolor=TEXTO, arrowcolor=TEXTO, padding=self.px(5), arrowsize=self.px(12))
            s.map(nome, fieldbackground=[("readonly", PAINEL_CLARO)], foreground=[("readonly", TEXTO)],
                  bordercolor=[("focus", OURO)], selectbackground=[("readonly", PAINEL_CLARO)],
                  selectforeground=[("readonly", TEXTO)])
        s.configure("TCheckbutton", background=FUNDO, indicatorbackground=PAINEL_CLARO,
                    indicatorforeground=OURO, indicatorsize=self.px(15), padding=self.px(4))
        s.map("TCheckbutton", background=[("active", FUNDO)], indicatorbackground=[("active", BORDA)])
        s.configure("TButton", background=PAINEL_CLARO, foreground=TEXTO, padding=(self.px(14), self.px(7)))
        s.map("TButton", background=[("disabled", PAINEL), ("active", BORDA)], foreground=[("disabled", "#6f6a62")])
        s.configure("Forte.TButton", background=CARMESIM_ESCURO, foreground="#ffffff", font=self.fonte(10, "bold"))
        s.map("Forte.TButton", background=[("disabled", PAINEL), ("active", "#b32626")],
              foreground=[("disabled", "#6f6a62")])
        s.configure("Menu.TButton", background=PAINEL, anchor="w", padding=(self.px(16), self.px(11)),
                    font=self.fonte(11), borderwidth=0)
        s.map("Menu.TButton", background=[("disabled", PAINEL), ("active", PAINEL_CLARO)])
        s.configure("Atual.Menu.TButton", background=PAINEL_CLARO, foreground=OURO)
        s.configure("Treeview", background=PAINEL, fieldbackground=PAINEL, foreground=TEXTO,
                    rowheight=self.px(28), borderwidth=0)
        s.map("Treeview", background=[("selected", CARMESIM_ESCURO)], foreground=[("selected", "#ffffff")])
        s.configure("Treeview.Heading", background=PAINEL_CLARO, foreground=SUAVE, padding=self.px(6), relief="flat")
        s.map("Treeview.Heading", background=[("active", BORDA)])
        s.configure("Vertical.TScrollbar", background=BORDA, arrowcolor=TEXTO, borderwidth=0)
        s.map("Vertical.TScrollbar", background=[("disabled", PAINEL)])
        self.option_add("*TCombobox*Listbox.background", PAINEL_CLARO)
        self.option_add("*TCombobox*Listbox.foreground", TEXTO)
        self.option_add("*TCombobox*Listbox.selectBackground", CARMESIM_ESCURO)
        self.option_add("*TCombobox*Listbox.font", self.fonte())

    def caixa_texto(self, pai, **opcoes):
        """Text com barra de rolagem; devolve (moldura, texto)."""
        moldura = tk.Frame(pai, bg=BORDA, padx=1, pady=1)
        texto = tk.Text(moldura, bg=opcoes.pop("bg", PAINEL_CLARO), fg=TEXTO, insertbackground=TEXTO, relief="flat",
                        wrap="word", font=self.fonte(11), padx=self.px(12), pady=self.px(8), undo=True,
                        selectbackground=CARMESIM_ESCURO, highlightthickness=0, spacing3=self.px(8), **opcoes)
        barra = ttk.Scrollbar(moldura, command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        texto.pack(side="left", fill="both", expand=True)
        return moldura, texto

    @staticmethod
    def escrever(texto, partes):
        """Troca o conteúdo de um Text só de leitura. partes: [(texto, estilo)]."""
        texto.configure(state="normal")
        texto.delete("1.0", "end")
        for conteudo, estilo in partes:
            texto.insert("end", conteudo, estilo)
        texto.configure(state="disabled")

    def _estilos_de_leitura(self, texto):
        for tipo, cor in COR_TIPO.items():
            texto.tag_configure(tipo, foreground=cor, font=self.fonte(10, "bold"))
        texto.tag_configure("suave", foreground=SUAVE)
        texto.tag_configure("aviso", foreground=OURO)
        texto.tag_configure("item", lmargin1=self.px(6), lmargin2=self.px(20))

    # ------------------------------------------------------------------ menu

    def _montar_menu(self):
        menu = tk.Frame(self, bg=PAINEL, width=self.px(230))
        menu.grid(row=0, column=0, sticky="ns")
        menu.pack_propagate(False)
        tk.Label(menu, text="Aedrim", bg=PAINEL, fg=OURO, font=("Georgia", 20)).pack(
            anchor="w", padx=self.px(16), pady=(self.px(18), 0))
        tk.Label(menu, text="Editor de eventos", bg=PAINEL, fg=SUAVE, font=self.fonte()).pack(
            anchor="w", padx=self.px(16), pady=(0, self.px(18)))
        self.botoes = {}

        def botao(chave, texto, acao):
            b = ttk.Button(menu, text=texto, style="Menu.TButton", command=acao)
            b.pack(fill="x")
            self.botoes[chave] = b

        botao("form", "Adicionar evento", self.novo)
        botao("lista", "Ver e editar eventos", lambda: self.mostrar("lista"))
        tk.Frame(menu, bg=BORDA, height=1).pack(fill="x", padx=self.px(16), pady=self.px(12))
        tk.Label(menu, text="GITHUB", bg=PAINEL, fg=SUAVE, font=self.fonte(8)).pack(anchor="w", padx=self.px(16))
        botao("receber", "Receber (pull)", self.receber)
        botao("enviar", "Enviar (push)", lambda: self.mostrar("enviar"))
        botao("publicar", "Publicar no site…", self.publicar)

    def mostrar(self, nome):
        if self.pagina == "form" and not self.pode_sair_do_form():
            return False
        if nome != "form":
            self.editando = self.original = None
        if self.pagina:
            self.paginas[self.pagina].grid_forget()
        self.pagina = nome
        self.paginas[nome].grid(row=0, column=0, sticky="nsew")
        for chave, b in self.botoes.items():
            b.configure(style="Atual.Menu.TButton" if chave == nome else "Menu.TButton")
        if nome == "lista":
            self.atualizar_lista()
        elif nome == "enviar":
            self.atualizar_envio()
        return True

    def avisar(self, texto, cor=SUAVE):
        self.status.configure(text=texto, fg=cor)

    def erro(self, e):
        messagebox.showerror("Editor de eventos", str(e), parent=self)

    # ----------------------------------------------------------------- lista

    def _pagina_lista(self):
        p = tk.Frame(self.area, bg=FUNDO)
        p.columnconfigure(0, weight=1)
        p.rowconfigure(2, weight=3)
        p.rowconfigure(3, weight=2)
        ttk.Label(p, text="Eventos do calendário", style="Titulo.TLabel").grid(row=0, column=0, sticky="w")

        filtros = tk.Frame(p, bg=FUNDO)
        filtros.grid(row=1, column=0, sticky="ew", pady=self.px(12))
        self.busca, self.f_ano = tk.StringVar(), tk.StringVar()
        self.f_estacao, self.f_tipo = tk.StringVar(value=TODAS), tk.StringVar(value=TODOS)
        ttk.Label(filtros, text="Buscar").pack(side="left")
        ttk.Entry(filtros, textvariable=self.busca, width=26).pack(side="left", padx=(self.px(8), self.px(16)))
        ttk.Label(filtros, text="Ano").pack(side="left")
        ttk.Entry(filtros, textvariable=self.f_ano, width=7).pack(side="left", padx=(self.px(8), self.px(16)))
        ttk.Combobox(filtros, textvariable=self.f_estacao, values=[TODAS, *ESTACOES], state="readonly",
                     width=17).pack(side="left", padx=(0, self.px(8)))
        ttk.Combobox(filtros, textvariable=self.f_tipo, values=[TODOS, *COR_TIPO], state="readonly",
                     width=14).pack(side="left")
        self.contagem = ttk.Label(filtros, style="Suave.TLabel")
        self.contagem.pack(side="right")
        for v in (self.busca, self.f_ano, self.f_estacao, self.f_tipo):
            v.trace_add("write", lambda *_: self.atualizar_lista())

        quadro = tk.Frame(p, bg=FUNDO)
        quadro.grid(row=2, column=0, sticky="nsew")
        self.lista = ttk.Treeview(quadro, columns=("ano", "estacao", "dia", "tipo", "texto"), show="headings",
                                  selectmode="browse", height=8)
        self.ordem_col, self.ordem_inversa = "ano", True  # os mais recentes primeiro
        for col, titulo, larg in (("ano", "Ano", 64), ("estacao", "Estação", 90), ("dia", "Dia", 50),
                                  ("tipo", "Tipo", 90), ("texto", "Acontecimentos", 480)):
            self.lista.heading(col, text=titulo, anchor="w", command=lambda c=col: self.ordenar(c))
            self.lista.column(col, width=self.px(larg), stretch=col == "texto", anchor="w")
        for tipo, cor in COR_TIPO.items():
            self.lista.tag_configure(tipo, foreground=cor if tipo != "Único" else TEXTO)
        barra = ttk.Scrollbar(quadro, command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.lista.pack(side="left", fill="both", expand=True)
        self.lista.bind("<<TreeviewSelect>>", lambda e: self.ver_selecionado())
        self.lista.bind("<Double-1>", lambda e: self.lista.identify_row(e.y) and self.editar())
        self.lista.bind("<Return>", lambda e: self.editar())
        self.lista.bind("<Delete>", lambda e: self.excluir())

        moldura, self.detalhe = self.caixa_texto(p, height=7, state="disabled", bg=PAINEL)
        self._estilos_de_leitura(self.detalhe)
        moldura.grid(row=3, column=0, sticky="nsew", pady=self.px(12))

        acoes = tk.Frame(p, bg=FUNDO)
        acoes.grid(row=4, column=0, sticky="ew")
        self.b_editar = ttk.Button(acoes, text="Editar", style="Forte.TButton", command=self.editar)
        self.b_editar.pack(side="left")
        self.b_no_dia = ttk.Button(acoes, text="Adicionar nesse dia", command=self.novo_no_dia)
        self.b_no_dia.pack(side="left", padx=self.px(8))
        self.b_excluir = ttk.Button(acoes, text="Excluir", command=self.excluir)
        self.b_excluir.pack(side="right")
        return p

    def ordenar(self, col):
        self.ordem_inversa = not self.ordem_inversa if col == self.ordem_col else False
        self.ordem_col = col
        self.atualizar_lista()

    def atualizar_lista(self, selecionar=None):
        termo, ano = sem_acento(self.busca.get().strip()), self.f_ano.get().strip()
        atual = selecionar or self.selecionado()
        estacao, tipo = self.f_estacao.get(), self.f_tipo.get()
        achados = [e for e in self.base.eventos
                   if (not termo or any(termo in sem_acento(t) for t in e.textos))
                   and (not ano or str(e.ano) == ano)
                   and estacao in (TODAS, e.estacao) and tipo in (TODOS, e.tipo)]
        chaves = {"ano": lambda e: e.ordem, "estacao": lambda e: (e.ordem[1:], e.ano),
                  "dia": lambda e: (e.dia, e.ordem), "tipo": lambda e: (e.tipo, e.ordem),
                  "texto": lambda e: sem_acento(e.textos[0])}
        achados.sort(key=chaves[self.ordem_col], reverse=self.ordem_inversa)
        self.lista.delete(*self.lista.get_children())
        self.linhas = {}
        for ev in achados:
            resumo = ev.textos[0] if len(ev.textos) == 1 else f"({len(ev.textos)})  {ev.textos[0]}"
            i = self.lista.insert("", "end", values=(ev.ano, ev.estacao, ev.dia, ev.tipo, resumo), tags=(ev.tipo,))
            self.linhas[i] = ev
            if atual and ev.conteudo == atual.conteudo and not self.lista.selection():
                self.lista.selection_set(i)
                self.lista.see(i)
        self.contagem.configure(text=f"{len(achados)} de {len(self.base.eventos)} registros")
        self.ver_selecionado()

    def selecionado(self):
        s = self.lista.selection()
        return self.linhas.get(s[0]) if s else None

    def ver_selecionado(self):
        ev = self.selecionado()
        for b in (self.b_editar, self.b_no_dia, self.b_excluir):
            b.state(["!disabled" if ev and not self.ocupado else "disabled"])
        if not ev:
            self.escrever(self.detalhe, [("Escolha um registro para ler tudo. Dois cliques abrem a edição.", "suave")])
            return
        partes = [(ev.tipo, ev.tipo), (f"  ·  {ev.data}", "suave")]
        if ev.feriado:
            partes.append(("  ·  repete todo ano a partir daí", "suave"))
        if ev.duracao > 1:
            partes.append((f"  ·  dura {ev.duracao} dias", "suave"))
        partes += [(f"\n•  {t}", "item") for t in ev.textos]
        self.escrever(self.detalhe, partes)

    def excluir(self):
        ev = self.selecionado()
        if not ev or self.ocupado:
            return
        quantos = f"os {len(ev.textos)} acontecimentos" if len(ev.textos) > 1 else "o acontecimento"
        if messagebox.askyesno("Excluir registro", f"Excluir {quantos} de {ev.data} ({ev.tipo.lower()})?\n\n"
                               f"“{ev.textos[0][:160]}”", icon="warning", default="no", parent=self):
            try:
                self.base.excluir(ev)
                self.avisar(f"Excluído: {ev.data}.", OURO)
            except ErroDados as e:
                self.erro(e)
            self.atualizar_lista()

    # ------------------------------------------------------------ formulário

    def _pagina_form(self):
        p = tk.Frame(self.area, bg=FUNDO)
        p.columnconfigure(0, weight=3)
        p.columnconfigure(1, weight=2, minsize=self.px(270))
        p.rowconfigure(3, weight=1)
        self.titulo_form = ttk.Label(p, style="Titulo.TLabel")
        self.titulo_form.grid(row=0, column=0, columnspan=2, sticky="w")

        self.v_ano, self.v_estacao, self.v_dia = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.v_definidor, self.v_feriado = tk.BooleanVar(), tk.BooleanVar()
        self.v_duracao = tk.StringVar(value="1")
        data = tk.Frame(p, bg=FUNDO)
        data.grid(row=1, column=0, columnspan=2, sticky="w", pady=(self.px(14), self.px(6)))

        def campo(col, rotulo, w):
            ttk.Label(data, text=rotulo, style="Suave.TLabel").grid(row=0, column=col, sticky="w")
            w.grid(row=1, column=col, sticky="w", padx=(0, self.px(14)))

        campo(0, "Dia", ttk.Spinbox(data, textvariable=self.v_dia, from_=1, to=92, width=6))
        campo(1, "Estação", ttk.Combobox(data, textvariable=self.v_estacao, values=ESTACOES, state="readonly", width=12))
        campo(2, "Ano", ttk.Spinbox(data, textvariable=self.v_ano, from_=-99999, to=99999, width=8))
        campo(3, "Duração (dias)", ttk.Spinbox(data, textvariable=self.v_duracao, from_=1, to=365, width=6))

        tipos = tk.Frame(p, bg=FUNDO)
        tipos.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(self.px(4), self.px(10)))
        ttk.Checkbutton(tipos, text="Definidor (marco histórico)", variable=self.v_definidor).grid(row=0, column=0)
        ttk.Checkbutton(tipos, text="Feriado (repete todo ano)", variable=self.v_feriado).grid(
            row=0, column=1, padx=self.px(18))
        self.explica = ttk.Label(tipos, style="Suave.TLabel")
        self.explica.grid(row=1, column=0, columnspan=3, sticky="w", pady=(self.px(4), 0))

        esquerda = tk.Frame(p, bg=FUNDO)
        esquerda.grid(row=3, column=0, sticky="nsew", padx=(0, self.px(18)))
        ttk.Label(esquerda, text="Acontecimentos (cada parágrafo vira um item do dia; Enter começa outro)",
                  style="Suave.TLabel").pack(anchor="w", pady=(0, self.px(4)))
        moldura, self.campo_texto = self.caixa_texto(esquerda, width=30, height=8)
        moldura.pack(fill="both", expand=True)
        self.campo_texto.bind("<<Modified>>", self._texto_mudou)
        # Tab sai do campo em vez de escrever um espaço de tabulação
        self.campo_texto.bind("<Tab>", lambda e: (e.widget.tk_focusNext().focus(), "break")[1])

        direita = tk.Frame(p, bg=FUNDO)
        direita.grid(row=3, column=1, sticky="nsew")
        ttk.Label(direita, text="O que já existe nesse dia", style="Suave.TLabel").pack(
            anchor="w", pady=(0, self.px(4)))
        moldura, self.no_dia = self.caixa_texto(direita, width=20, height=8, state="disabled", bg=PAINEL)
        self._estilos_de_leitura(self.no_dia)
        moldura.pack(fill="both", expand=True)

        self.previsao = ttk.Label(p, foreground=OURO)
        self.previsao.grid(row=4, column=0, columnspan=2, sticky="w", pady=(self.px(10), 0))
        acoes = tk.Frame(p, bg=FUNDO)
        acoes.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(self.px(10), 0))
        self.b_salvar = ttk.Button(acoes, style="Forte.TButton", command=self.salvar)
        self.b_salvar.pack(side="left")
        ttk.Button(acoes, text="Cancelar", command=lambda: self.mostrar("lista")).pack(side="left", padx=self.px(8))
        for v in (self.v_ano, self.v_estacao, self.v_dia, self.v_definidor, self.v_feriado, self.v_duracao):
            v.trace_add("write", lambda *_: self.prever())
        return p

    def _texto_mudou(self, _):
        if self.campo_texto.edit_modified():
            self.campo_texto.edit_modified(False)
            self.prever()

    def abrir_form(self, ev, editando):
        self.original = None
        self.editando = ev if editando else None
        self.v_ano.set(ev.ano), self.v_estacao.set(ev.estacao), self.v_dia.set(ev.dia)
        self.v_definidor.set(ev.definidor), self.v_feriado.set(ev.feriado), self.v_duracao.set(ev.duracao)
        self.campo_texto.delete("1.0", "end")
        self.campo_texto.insert("1.0", "\n".join(ev.textos))
        self.campo_texto.edit_reset()
        self.original = self.retrato()
        self.titulo_form.configure(text=f"Editar {ev.data}" if editando else "Adicionar evento")
        self.b_salvar.configure(text="Salvar mudanças" if editando else "Adicionar ao calendário")
        self.prever()
        self.campo_texto.focus_set()

    def novo(self):
        """Começa na data do último acontecimento da campanha."""
        unicos = [e for e in self.base.eventos if e.tipo == "Único"]
        ev = max(unicos, key=lambda e: e.ordem, default=None)
        data = ev.ordem if ev else (self.base.config["anoAtual"], 0, 1)
        if self.mostrar("form"):
            self.abrir_form(Evento(data[0], ESTACOES[data[1]], data[2], []), False)

    def novo_no_dia(self):
        ev = self.selecionado()
        if ev and self.mostrar("form"):
            self.abrir_form(Evento(ev.ano, ev.estacao, ev.dia, [], ev.feriado, ev.definidor), False)

    def editar(self):
        ev = self.selecionado()
        if ev and not self.ocupado and self.mostrar("form"):
            self.abrir_form(ev, True)

    def retrato(self):
        return (self.v_ano.get(), self.v_estacao.get(), self.v_dia.get(), self.v_definidor.get(),
                self.v_feriado.get(), self.v_duracao.get(), self.campo_texto.get("1.0", "end").strip())

    def pode_sair_do_form(self):
        if self.original is None or self.retrato() == self.original:
            return True
        # num evento novo, só a data diferente não é trabalho perdido
        if not self.editando and not self.retrato()[-1]:
            return True
        return messagebox.askyesno("Mudanças não salvas", "Sair sem salvar o que você escreveu?",
                                   icon="warning", default="no", parent=self)

    def do_formulario(self):
        def inteiro(v, nome):
            try:
                return int(v.get().strip())
            except ValueError:
                raise ErroDados(f"Preencha “{nome}” com um número inteiro.")
        return Evento(inteiro(self.v_ano, "Ano"), self.v_estacao.get(), inteiro(self.v_dia, "Dia"),
                      limpar_textos(self.campo_texto.get("1.0", "end").split("\n")),
                      self.v_feriado.get(), self.v_definidor.get(), inteiro(self.v_duracao, "Duração"))

    def prever(self):
        """Mostra o que já há no dia e o que salvar vai fazer."""
        if self.original is None:
            return
        d, f = self.v_definidor.get(), self.v_feriado.get()
        self.explica.configure(text={
            (False, False): "Único: acontecimento da campanha, aparece só no ano dele.",
            (True, False): "Definidor: aparece só no ano dele e entra na Linha do Tempo.",
            (False, True): "Feriado: aparece todo ano, a partir do ano escolhido.",
            (True, True): "Os dois: entra na Linha do Tempo e aparece todo ano com o marcador de definidor.",
        }[d, f])
        try:
            novo = self.do_formulario()
            if not 1 <= novo.dia <= DIAS[novo.estacao]:
                raise ErroDados(f"{novo.estacao} vai do dia 1 ao {DIAS[novo.estacao]}.")
        except ErroDados as e:
            self.escrever(self.no_dia, [])
            self.previsao.configure(text=str(e))
            return
        outros = [e for e in self.base.do_dia(novo.ano, novo.estacao, novo.dia) if e is not self.editando]
        partes = []
        for ev in outros:
            desde = f"  ·  desde {ev.ano}" if ev.feriado else ""
            partes += [(ev.tipo, ev.tipo), (desde + "\n", "suave")] + [(f"•  {t}\n", "item") for t in ev.textos]
        self.escrever(self.no_dia, partes or [("Nada registrado.", "suave")])
        if self.editando and novo.grupo == self.editando.grupo:
            texto = ""
        elif self.base.registro_para_juntar(novo, self.editando):
            texto = f"Vai ser acrescentado ao registro {novo.tipo.lower()} que já existe em {novo.data}."
        elif self.editando:
            texto = f"O registro vai passar para {novo.data}, como {novo.tipo.lower()}."
        else:
            texto = f"Vai criar um registro {novo.tipo.lower()} em {novo.data}."
        self.previsao.configure(text=texto)

    def salvar(self):
        if self.ocupado:
            return
        try:
            novo = self.do_formulario()
            try:
                juntou = self._aplicar(novo)
            except AnoForaDoLimite as e:
                if not messagebox.askyesno("Ano fora dos limites", f"{e}\n\nAumentar o limite do site para {e.ano}?",
                                           parent=self):
                    return
                self.base.conferir(Evento(self.base.config["anoAtual"], *novo.grupo[1:3], novo.textos))
                self.base.ampliar_limite(e.ano)
                juntou = self._aplicar(novo)
        except ErroDados as e:
            self.erro(e)
            # se os arquivos foram recarregados, reencontra o registro que estava aberto
            if self.editando and self.editando not in self.base.eventos:
                igual = next((x for x in self.base.eventos if x.conteudo == self.editando.conteudo), None)
                if not igual:
                    messagebox.showwarning("Editor de eventos", "O registro que você estava editando não existe mais. "
                                           "Ao salvar, seu texto entra como evento novo.", parent=self)
                self.editando = igual
            return
        era_edicao, self.original = self.editando, None
        feito = "acrescentado ao registro de" if juntou else "salvo em"
        if era_edicao:
            self.mostrar("lista")
            self.atualizar_lista(novo)
        else:
            self.abrir_form(Evento(*novo.grupo[:3], []), False)  # pronto para o próximo do mesmo dia
        self.avisar(f"✓ Evento {feito} {novo.data}. Para mandar ao GitHub, use Enviar (push).", OURO)

    def _aplicar(self, novo):
        return self.base.alterar(self.editando, novo) if self.editando else self.base.adicionar(novo)

    # ---------------------------------------------------------------- GitHub

    def _pagina_enviar(self):
        p = tk.Frame(self.area, bg=FUNDO)
        p.columnconfigure(0, weight=1)
        p.rowconfigure(2, weight=1)
        ttk.Label(p, text="Enviar ao GitHub", style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        self.resumo_envio = ttk.Label(p, style="Suave.TLabel")
        self.resumo_envio.grid(row=1, column=0, sticky="w", pady=self.px(10))
        moldura, self.lista_envio = self.caixa_texto(p, state="disabled", bg=PAINEL, height=10)
        self._estilos_de_leitura(self.lista_envio)
        moldura.grid(row=2, column=0, sticky="nsew")
        ttk.Label(p, text="Descrição do envio", style="Suave.TLabel").grid(
            row=3, column=0, sticky="w", pady=(self.px(12), self.px(2)))
        self.mensagem = tk.StringVar()
        ttk.Entry(p, textvariable=self.mensagem).grid(row=4, column=0, sticky="ew")
        self.b_enviar = ttk.Button(p, text="Enviar agora", style="Forte.TButton", command=self.enviar)
        self.b_enviar.grid(row=5, column=0, sticky="w", pady=(self.px(12), 0))
        return p

    def atualizar_envio(self):
        self.b_enviar.state(["disabled"])
        self.mensagem.set("")
        self.escrever(self.lista_envio, [])
        if self.ocupado:
            self.resumo_envio.configure(text="Aguarde a operação com o GitHub terminar.")
            return
        if not self.ligado:
            self.resumo_envio.configure(text="Esta pasta ainda não está ligada ao GitHub. Clique em Receber (pull).")
            return
        try:
            mudancas, enviar = self.repo.pendencias()
        except (ErroGit, ErroDados) as e:
            self.resumo_envio.configure(text=str(e))
            return
        partes = []
        for sinal, ev in mudancas:
            partes += [(sinal.capitalize(), "aviso"), (f"  ·  {ev.data}  ·  ", "suave"), (ev.tipo, ev.tipo),
                       (f"\n•  {ev.textos[-1]}\n", "item")]
        self.escrever(self.lista_envio, partes)
        if enviar:
            n = len(mudancas)
            self.resumo_envio.configure(text=f"{n} registro{'s' * (n != 1)} para enviar ao branch desenvolvimento."
                                        if n else "Há mudanças para enviar ao branch desenvolvimento.")
            self.mensagem.set("Eventos: " + "; ".join(f"{s} em {e.data}" for s, e in mudancas[:3])
                              + (f" e mais {n - 3}" if n > 3 else "") if n else "Atualiza eventos")
            self.b_enviar.state(["!disabled"])
        else:
            self.resumo_envio.configure(text="Tudo enviado. Não há mudanças pendentes.")

    def rodar(self, aviso, tarefa, depois):
        """Roda `tarefa` fora da janela, para ela não travar, e chama depois(resultado, erro)."""
        if self.ocupado:
            return
        self._ocupar(True)
        self.avisar(aviso, OURO)

        def trabalho():
            try:
                self.fila.put((depois, tarefa(), None))
            except (ErroGit, ErroDados) as e:
                self.fila.put((depois, None, e))
            except Exception as e:  # nunca deixar a janela presa em "ocupado"
                self.fila.put((depois, None, ErroGit(f"Erro inesperado: {e!r}")))
        threading.Thread(target=trabalho, daemon=True).start()

    def _ocupar(self, sim):
        self.ocupado = sim
        for b in (self.botoes["receber"], self.botoes["publicar"], self.b_salvar, self.b_enviar):
            b.state(["disabled" if sim else "!disabled"])
        self.ver_selecionado()

    def _ver_fila(self):
        while not self.fila.empty():
            depois, resultado, erro = self.fila.get()
            self._ocupar(False)
            depois(resultado, erro)
        self.after(80, self._ver_fila)

    def _recarregar(self):
        """Relê os arquivos depois do git, sem perder o que está no formulário."""
        aberto = self.editando
        try:
            self.base.carregar()
        except ErroDados as e:
            self.erro(e)
            return
        if aberto:
            self.editando = next((e for e in self.base.eventos if e.conteudo == aberto.conteudo), None)
            if not self.editando:
                self.titulo_form.configure(text="Adicionar evento")
                self.b_salvar.configure(text="Adicionar ao calendário")
                messagebox.showwarning("Editor de eventos", "O registro que você estava editando mudou no GitHub. "
                                       "Seu texto continua aqui, mas agora entra como evento novo.", parent=self)
        {"lista": self.atualizar_lista, "form": self.prever, "enviar": self.atualizar_envio}[self.pagina]()

    def conectar(self):
        """Ao abrir: confere a ligação com o GitHub e já recebe as novidades."""
        def tarefa():
            if not self.repo.ligado():
                return None
            self.ligado = True
            return self.repo.receber()

        def depois(chegaram, erro):
            self._recarregar()
            if erro:
                self.avisar("Sem sincronizar com o GitHub. " + str(erro).split("\n")[0], CARMESIM)
            elif chegaram is None:
                self.avisar("Esta pasta não está ligada ao GitHub. As edições ficam só neste computador.", CARMESIM)
                self.oferecer_copia()
            else:
                self._avisar_recebido(chegaram)
        self.rodar("Buscando novidades no GitHub…", tarefa, depois)

    def _avisar_recebido(self, n):
        self.avisar(f"✓ Atualizado com o GitHub: {n} novidade{'s' * (n != 1)} recebida{'s' * (n != 1)}."
                    if n else "✓ Em dia com o GitHub.")

    def receber(self):
        if not self.ligado:
            return self.conectar()

        def depois(chegaram, erro):
            self._recarregar()
            if erro:
                self.avisar("Não foi possível receber do GitHub.", CARMESIM)
                self.erro(erro)
            else:
                self._avisar_recebido(chegaram)
        if self._pedir_identidade():
            self.rodar("Recebendo do GitHub…", self.repo.receber, depois)

    def enviar(self):
        if not self._pedir_identidade():
            return
        mensagem = self.mensagem.get()

        def depois(_, erro):
            self._recarregar()
            if erro:
                self.avisar("O envio não foi concluído.", CARMESIM)
                self.erro(erro)
            else:
                self.avisar("✓ Enviado para o branch desenvolvimento. "
                            "Para aparecer no site, use Publicar no site.", OURO)
        self.rodar("Enviando ao GitHub… Se abrir uma janela de login, entre com a sua conta.",
                   lambda: self.repo.enviar(mensagem), depois)

    def _pedir_identidade(self):
        """O git exige nome e e-mail para assinar os commits; pergunta só na primeira vez."""
        try:
            if self.repo.identificado():
                return True
            nome = simpledialog.askstring("Primeiro envio", "Seu nome, para assinar as mudanças:", parent=self)
            email = nome and simpledialog.askstring(
                "Primeiro envio", "E-mail da sua conta do GitHub (fica visível no histórico público):", parent=self)
            if not (nome and nome.strip() and email and email.strip()):
                return False
            self.repo.identificar(nome.strip(), email.strip())
            return True
        except ErroGit as e:
            self.erro(e)
            return False

    def publicar(self):
        if messagebox.askokcancel(
                "Publicar no site", "O site mostra o branch main. Vou abrir no navegador a página do GitHub que leva "
                "o desenvolvimento para a main: clique em “Create pull request” e depois em “Merge”.\n\n"
                "Só vai junto o que já foi enviado.", parent=self):
            webbrowser.open(sincronizar.URL_PUBLICAR)

    def oferecer_copia(self):
        if not messagebox.askyesno(
                "Ligar ao GitHub", "Esta pasta não está ligada ao GitHub, então não dá para enviar nem receber.\n\n"
                "Quer baixar uma cópia ligada numa pasta nova e abrir o editor por ela? "
                "A pasta atual não é alterada.", parent=self):
            return
        onde = filedialog.askdirectory(title="Onde criar a pasta calendario-aedrim?", mustexist=True,
                                       initialdir=os.path.dirname(self.raiz), parent=self)
        if not onde:
            return
        destino = os.path.join(onde, "calendario-aedrim")

        def depois(_, erro):
            if erro:
                self.avisar("A cópia não foi baixada.", CARMESIM)
                self.erro(erro)
                return
            subprocess.Popen([sys.executable, os.path.join(destino, "ferramentas", "editor-eventos", "editor.pyw")],
                             cwd=destino)
            messagebox.showinfo("Pronto", f"O editor vai abrir pela pasta nova:\n{destino}\n\n"
                                "Use sempre essa a partir de agora.", parent=self)
            self.destroy()
        self.rodar("Baixando o calendário do GitHub…", lambda: sincronizar.baixar_copia(destino), depois)

    def fechar(self):
        if self.ocupado:
            messagebox.showinfo("Editor de eventos", "Espere a operação com o GitHub terminar.", parent=self)
        elif self.pagina != "form" or self.pode_sair_do_form():
            self.destroy()


def main():
    if sys.platform == "win32":  # texto nítido em telas com zoom
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    try:
        Editor().mainloop()
    except ErroDados as e:
        tk.Tk().withdraw()
        messagebox.showerror("Editor de eventos", f"Não consegui abrir os eventos.\n\n{e}")


if __name__ == "__main__":
    main()
