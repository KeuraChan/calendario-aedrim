"""Lê e grava os eventos de data/eventos-fixos.js e data/campanha.js.

Os arquivos são JavaScript escrito à mão, com comentários e estilos diferentes.
Por isso nada é regravado por inteiro: cada operação troca só o trecho do evento
mexido e o resto do arquivo (comentários, espaços, CRLF) fica como estava.
"""
import json
import os
import re
from collections import Counter

DIAS = {"Primavera": 91, "Verão": 91, "Outono": 91, "Inverno": 92}
ESTACOES = list(DIAS)
FIXOS = "data/eventos-fixos.js"
CAMPANHA = "data/campanha.js"
CONFIG = "data/config.js"
LISTAS = {FIXOS: "eventosFixos", CAMPANHA: "eventosCampanha"}


class ErroDados(Exception):
    """Problema que a pessoa precisa resolver; o texto aparece na tela."""


class AnoForaDoLimite(ErroDados):
    def __init__(self, ano, minimo, maximo):
        super().__init__(f"O ano {ano} está fora dos limites do calendário ({minimo} a {maximo}).")
        self.ano = ano


# ---------------------------------------------------------------- leitura do JS

class No:
    """Um valor do arquivo e a posição dele no texto (ini até fim)."""

    def __init__(self, tipo, ini, fim, valor):
        self.tipo, self.ini, self.fim, self.valor = tipo, ini, fim, valor


class Leitor:
    ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}

    def __init__(self, texto, arquivo=""):
        self.t, self.arquivo = texto, arquivo

    def erro(self, i, msg):
        linha = self.t.count("\n", 0, i) + 1
        raise ErroDados(f"{self.arquivo}, linha {linha}: {msg}")

    def pular(self, i):
        """Avança espaços e comentários."""
        while i < len(self.t):
            if self.t[i].isspace() or self.t[i] == "\ufeff":
                i += 1
            elif self.t.startswith("//", i):
                f = self.t.find("\n", i)
                i = len(self.t) if f < 0 else f
            elif self.t.startswith("/*", i):
                f = self.t.find("*/", i)
                if f < 0:
                    self.erro(i, "comentário /* sem fechamento")
                i = f + 2
            else:
                break
        return i

    def valor(self, i):
        i = self.pular(i)
        c = self.t[i:i + 1]
        if c in ('"', "'", "`") and c:
            return self.string(i)
        if c == "[":
            return self.lista(i)
        if c == "{":
            return self.objeto(i)
        m = re.compile(r"-?\d+(?![\w.])").match(self.t, i)
        if m:
            return No("numero", i, m.end(), int(m.group()))
        m = re.compile(r"(true|false)\b").match(self.t, i)
        if m:
            return No("bool", i, m.end(), m.group() == "true")
        self.erro(i, "valor inesperado (vírgula, chave ou aspas faltando?)")

    def string(self, i):
        aspas, j, partes = self.t[i], i + 1, []
        while True:
            c = self.t[j:j + 1]
            if not c or (c == "\n" and aspas != "`"):
                self.erro(i, "texto sem aspas no final")
            if c == aspas:
                return No("texto", i, j + 1, "".join(partes))
            if aspas == "`" and self.t.startswith("${", j):
                self.erro(j, "o editor não entende ${...} dentro de um texto")
            if c != "\\":
                partes.append(c)
                j += 1
                continue
            e = self.t[j + 1:j + 2]
            m = re.compile(r"u\{([0-9a-fA-F]+)\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})").match(self.t, j + 1)
            if m:
                partes.append(chr(int(m.group(1) or m.group(2) or m.group(3), 16)))
                j = m.end()
            elif e in ("\r", "\n"):  # texto continuado na linha seguinte
                j += 3 if self.t.startswith("\r\n", j + 1) else 2
            else:
                partes.append(self.ESCAPES.get(e, e))
                j += 2

    def _itens(self, i, fecha, ler_item):
        itens, i = [], self.pular(i + 1)
        while self.t[i:i + 1] != fecha:
            item, i = ler_item(i)
            itens.append(item)
            i = self.pular(i)
            if self.t[i:i + 1] == ",":
                i = self.pular(i + 1)
            elif self.t[i:i + 1] != fecha:
                self.erro(i, f'esperava "," ou "{fecha}"')
        return itens, i + 1

    def lista(self, i):
        def item(j):
            no = self.valor(j)
            return no, no.fim
        itens, fim = self._itens(i, "]", item)
        return No("lista", i, fim, itens)

    def objeto(self, i):
        """valor = {campo: No}; No.ini_campo é onde começa o nome do campo."""
        def item(j):
            m = re.compile(r"[A-Za-z_$][\w$]*").match(self.t, j)
            if m:
                nome, k = m.group(), m.end()
            elif self.t[j:j + 1] in ('"', "'"):
                s = self.string(j)
                nome, k = s.valor, s.fim
            else:
                self.erro(j, "nome de campo esperado")
            k = self.pular(k)
            if self.t[k:k + 1] != ":":
                self.erro(k, f'esperava ":" depois de {nome}')
            no = self.valor(k + 1)
            no.ini_campo = j
            return (nome, no), no.fim
        itens, fim = self._itens(i, "}", item)
        return No("objeto", i, fim, dict(itens))


def _depois_do_item(leitor, no):
    """(precisa_virgula, posição após a vírgula, True se nada mais vem na linha)."""
    t = leitor.t
    i = leitor.pular(no.fim)
    tem_virgula = t[i:i + 1] == ","
    pos = i + 1 if tem_virgula else no.fim
    m = re.compile(r"[ \t]*(//[^\r\n]*)?(?=\r?\n|$)").match(t, pos)
    return not tem_virgula, (m.end() if m else pos), bool(m)


def _inicio_da_linha(t, i):
    """Começo da linha, se só houver espaço antes de i; senão o próprio i."""
    ini = t.rfind("\n", 0, i) + 1
    return ini if not t[ini:i].strip() else i


def _trecho_remocao(leitor, ini, no):
    _, fim, livre = _depois_do_item(leitor, no)
    comeco = _inicio_da_linha(leitor.t, ini)
    if livre and leitor.t[comeco - 1] == "\n":
        m = re.compile(r"\r?\n").match(leitor.t, fim)  # a linha some por inteiro
        return comeco, m.end() if m else fim
    return ini, fim


def _aplicar(t, trocas):
    for ini, fim, novo in sorted(trocas, key=lambda x: x[0], reverse=True):
        t = t[:ini] + novo + t[fim:]
    return t


# ------------------------------------------------------------------- os eventos

def escrever_texto(s):
    return json.dumps(s, ensure_ascii=False)


def limpar_textos(textos):
    limpos = (re.sub(r"\s+", " ", t).strip() for t in textos)
    return [t for t in limpos if t]


class Evento:
    """Um registro: uma data, um tipo e um ou mais textos."""

    def __init__(self, ano, estacao, dia, textos, feriado=False, definidor=False, duracao=1,
                 arquivo=None, no=None):
        self.ano, self.estacao, self.dia = ano, estacao, dia
        self.textos = list(textos)
        self.feriado, self.definidor, self.duracao = bool(feriado), bool(definidor), duracao or 1
        self.arquivo, self.no = arquivo, no

    @property
    def grupo(self):
        return self.ano, self.estacao, self.dia, self.feriado, self.definidor

    @property
    def conteudo(self):
        return self.grupo + (self.duracao, tuple(self.textos))

    @property
    def tipo(self):
        return "Definidor" if self.definidor else "Feriado" if self.feriado else "Único"

    @property
    def destino(self):
        """Feriados e definidores são história do mundo; o resto é da campanha."""
        return FIXOS if self.feriado or self.definidor else CAMPANHA

    @property
    def data(self):
        return f"{self.dia} de {self.estacao}, ano {self.ano}"

    @property
    def ordem(self):
        return self.ano, ESTACOES.index(self.estacao), self.dia


def _posicao_no_arquivo(ev):
    """Feriados ficam agrupados por estação no arquivo; os outros, em ordem de data."""
    return ev.ordem[1:] if ev.feriado and not ev.definidor else ev.ordem


def ler_eventos(texto, arquivo):
    leitor = Leitor(texto, arquivo)
    m = re.search(r"^[ \t]*const\s+" + LISTAS[arquivo] + r"\s*=\s*", texto, re.M)
    if not m:
        raise ErroDados(f"{arquivo}: não encontrei a lista {LISTAS[arquivo]}.")
    lista = leitor.valor(m.end())
    if lista.tipo != "lista":
        leitor.erro(lista.ini, "esperava uma lista de eventos")
    eventos = []
    for no in lista.valor:
        c = no.valor if no.tipo == "objeto" else {}

        def campo(nome, tipo, padrao=None):
            if nome not in c:
                if padrao is None:
                    leitor.erro(no.ini, f'evento sem o campo "{nome}"')
                return padrao
            if c[nome].tipo != tipo:
                leitor.erro(c[nome].ini, f'valor inválido no campo "{nome}"')
            return c[nome].valor

        textos = campo("eventos", "lista")
        for t in textos:
            if t.tipo != "texto":
                leitor.erro(t.ini, 'a lista "eventos" só pode ter textos')
        ev = Evento(campo("ano", "numero"), campo("estacao", "texto"), campo("dia", "numero"),
                    [t.valor for t in textos], campo("comemorativa", "bool"),
                    campo("definidor", "bool", False), campo("duracao", "numero", 1), arquivo, no)
        if ev.estacao not in DIAS:
            leitor.erro(no.ini, f'estação "{ev.estacao}" inválida')
        eventos.append(ev)
    return leitor, lista, eventos


def _escrever_evento(ev, nl):
    if ev.definidor and len(ev.textos) == 1:  # os definidores do arquivo usam uma linha só
        extra = f", duracao: {ev.duracao}" if ev.duracao > 1 else ""
        return (f'{{ ano: {ev.ano}, estacao: "{ev.estacao}", dia: {ev.dia}, eventos: [{escrever_texto(ev.textos[0])}], '
                f"comemorativa: {str(ev.feriado).lower()}, definidor: true{extra} }}")
    linhas = ["{", f"    ano: {ev.ano},", f'    estacao: "{ev.estacao}",', f"    dia: {ev.dia},", "    eventos: ["]
    linhas += [f"      {escrever_texto(t)}," for t in ev.textos]
    linhas += ["    ],", f"    comemorativa: {str(ev.feriado).lower()},"]
    if ev.definidor:
        linhas.append("    definidor: true,")
    if ev.duracao > 1:
        linhas.append(f"    duracao: {ev.duracao},")
    return nl.join(linhas + ["  }"])


def _acrescentar(leitor, ultimo, codigo, nl):
    """Trocas que põem mais um item ou campo depois de `ultimo`, no mesmo estilo."""
    t = leitor.t
    ini = getattr(ultimo, "ini_campo", ultimo.ini)
    falta, pos, livre = _depois_do_item(leitor, ultimo)
    trocas = [(ultimo.fim, ultimo.fim, ",")] if falta else []
    comeco = _inicio_da_linha(t, ini)
    if livre and t[comeco - 1] == "\n":
        novo = nl + t[comeco:ini] + codigo + ","
    else:
        novo = " " + codigo + ("" if falta else ",")
    if falta and pos == ultimo.fim:
        return [(pos, pos, "," + novo)]
    return trocas + [(pos, pos, novo)]


def _trocas_de_campos(leitor, antigo, novo, nl):
    campos, trocas = antigo.no.valor, []
    for nome, a, b, escrito in (
        ("ano", antigo.ano, novo.ano, str(novo.ano)),
        ("estacao", antigo.estacao, novo.estacao, f'"{novo.estacao}"'),
        ("dia", antigo.dia, novo.dia, str(novo.dia)),
        ("comemorativa", antigo.feriado, novo.feriado, str(novo.feriado).lower()),
    ):
        if a != b:
            trocas.append((campos[nome].ini, campos[nome].fim, escrito))

    # Campos opcionais: trocar, tirar ou acrescentar
    acrescentar = []
    for nome, a, b, vazio, escrito in (
        ("definidor", antigo.definidor, novo.definidor, False, "true"),
        ("duracao", antigo.duracao, novo.duracao, 1, str(novo.duracao)),
    ):
        if a == b:
            continue
        if nome not in campos:
            acrescentar.append(f"{nome}: {escrito}")
        elif b == vazio:
            ini, fim = _trecho_remocao(leitor, campos[nome].ini_campo, campos[nome])
            trocas.append((ini, fim, ""))
        else:
            trocas.append((campos[nome].ini, campos[nome].fim, escrito))
    if acrescentar:
        # depois de "comemorativa", que sempre existe e nunca é removido
        trocas += _acrescentar(leitor, campos["comemorativa"], acrescentar[0], nl)
        if len(acrescentar) > 1:
            i, f, texto = trocas.pop()
            virgula = "" if texto.rstrip().endswith(",") else ","
            trocas.append((i, f, texto + virgula + " " + acrescentar[1] + ("," if not virgula else "")))

    if antigo.textos != novo.textos:
        lista = campos["eventos"]
        itens, n = lista.valor, len(antigo.textos)
        if len(novo.textos) == n:
            trocas += [(no.ini, no.fim, escrever_texto(b))
                       for no, a, b in zip(itens, antigo.textos, novo.textos) if a != b]
        elif n and novo.textos[:n] == antigo.textos and len(novo.textos) == n + 1:
            trocas += _acrescentar(leitor, itens[-1], escrever_texto(novo.textos[-1]), nl)
        else:
            corpo = "".join(f"      {escrever_texto(t)},{nl}" for t in novo.textos)
            trocas.append((lista.ini, lista.fim, f"[{nl}{corpo}    ]"))
    return trocas


class Base:
    """Os eventos do repositório em `raiz`. Toda mudança é conferida antes de gravar."""

    def __init__(self, raiz):
        self.raiz = str(raiz)
        self.carregar()

    def _caminho(self, arquivo):
        return os.path.join(self.raiz, *arquivo.split("/"))

    def _ler(self, arquivo):
        try:
            with open(self._caminho(arquivo), encoding="utf-8", newline="") as f:
                return f.read()
        except UnicodeDecodeError:
            raise ErroDados(f"{arquivo} não está em UTF-8.")
        except OSError as e:
            raise ErroDados(f"Não consegui ler {arquivo}: {e.strerror}")

    def carregar(self):
        textos = {a: self._ler(a) for a in (FIXOS, CAMPANHA, CONFIG)}
        self._montar(textos)

    def _montar(self, textos):
        eventos = [ev for a in LISTAS for ev in ler_eventos(textos[a], a)[2]]
        config = {}
        for nome, padrao in (("anoAtual", r"-?\d+"), ("anoMinimo", r"-?\d+"), ("anoMaximo", r"-?\d+"),
                             ("estacaoAtual", r'"[^"]*"')):
            m = re.search(rf"^[ \t]*(?:let|const)\s+{nome}\s*=\s*({padrao})", textos[CONFIG], re.M)
            if not m:
                raise ErroDados(f"{CONFIG}: não encontrei {nome}.")
            config[nome] = m.group(1).strip('"') if '"' in padrao else int(m.group(1))
        self.textos, self.eventos, self.config = textos, eventos, config

    # ---- consultas

    def do_dia(self, ano, estacao, dia):
        """O que o site mostra nesse dia: o ano exato e os feriados já criados."""
        return [e for e in self.eventos if (e.estacao, e.dia) == (estacao, dia)
                and (e.ano == ano or e.feriado and ano >= e.ano)]

    def registro_para_juntar(self, novo, ignorar=None):
        """Registro existente que recebe os textos de `novo`, ou None se é caso de criar outro.

        Só junta registros do mesmo tipo: um acontecimento da sessão posto dentro de um
        definidor viraria definidor também. Os que têm duração ficam separados porque o
        site usa o primeiro texto do registro como nome do festival.
        """
        if novo.duracao > 1:
            return None
        for ev in self.eventos:
            if ev is not ignorar and ev.grupo == novo.grupo and ev.duracao == 1:
                return ev
        return None

    def problemas(self):
        """Mesmas regras de scripts/validar-eventos.js que fazem o check falhar."""
        erros = []
        for ev in self.eventos:
            try:
                self.conferir(ev)
            except ErroDados as e:
                erros.append(f"{ev.arquivo} ({ev.data}): {e}")
        return erros

    def conferir(self, ev):
        if ev.estacao not in DIAS:
            raise ErroDados("Escolha a estação.")
        if not 1 <= ev.dia <= DIAS[ev.estacao]:
            raise ErroDados(f"{ev.estacao} vai do dia 1 ao {DIAS[ev.estacao]}.")
        if not 1 <= ev.duracao <= 365:
            raise ErroDados("A duração vai de 1 a 365 dias.")
        if not ev.textos or not all(t.strip() for t in ev.textos):
            raise ErroDados("Escreva pelo menos um acontecimento.")
        if not self.config["anoMinimo"] <= ev.ano <= self.config["anoMaximo"]:
            raise AnoForaDoLimite(ev.ano, self.config["anoMinimo"], self.config["anoMaximo"])

    # ---- mudanças

    def adicionar(self, novo):
        """Devolve True se juntou a um registro do dia, False se criou um registro."""
        novo.textos = limpar_textos(novo.textos)
        self.conferir(novo)
        self._sem_repetidos(novo, None)
        alvo = self.registro_para_juntar(novo)
        esperado = Counter(e.conteudo for e in self.eventos)
        textos = dict(self.textos)
        if alvo:
            self._juntar(textos, alvo, novo, esperado)
        else:
            nl = self._nl(textos[novo.destino])
            self._inserir(textos, novo, _escrever_evento(novo, nl))
            esperado[novo.conteudo] += 1
        self._gravar(textos, esperado)
        return bool(alvo)

    def alterar(self, antigo, novo):
        """Troca um registro. Se mudar de data ou tipo, vai para o lugar certo.

        Devolve True se ele foi juntado a outro registro que já existia no destino.
        """
        novo.textos = limpar_textos(novo.textos)
        self.conferir(novo)
        self._sem_repetidos(novo, antigo)
        if novo.conteudo == antigo.conteudo:
            return False
        esperado = Counter(e.conteudo for e in self.eventos)
        esperado[antigo.conteudo] -= 1
        textos = dict(self.textos)
        leitor = Leitor(textos[antigo.arquivo], antigo.arquivo)
        nl = self._nl(leitor.t)
        trocas = _trocas_de_campos(leitor, antigo, novo, nl)
        alvo = None
        if novo.grupo == antigo.grupo:
            textos[antigo.arquivo] = _aplicar(leitor.t, trocas)
            esperado[novo.conteudo] += 1
        else:
            alvo = self.registro_para_juntar(novo, ignorar=antigo)
            ini, fim = antigo.no.ini, antigo.no.fim
            bloco = _aplicar(leitor.t[ini:fim], [(a - ini, b - ini, s) for a, b, s in trocas])
            self._remover(textos, antigo)
            if alvo:
                # a remoção pode ter deslocado o alvo dentro do arquivo
                alvo = next(e for e in ler_eventos(textos[alvo.arquivo], alvo.arquivo)[2]
                            if e.conteudo == alvo.conteudo)
                self._juntar(textos, alvo, novo, esperado)
            else:
                self._inserir(textos, novo, bloco)
                esperado[novo.conteudo] += 1
        self._gravar(textos, esperado)
        return bool(alvo)

    def excluir(self, ev):
        esperado = Counter(e.conteudo for e in self.eventos)
        esperado[ev.conteudo] -= 1
        textos = dict(self.textos)
        self._remover(textos, ev)
        self._gravar(textos, esperado)

    def ampliar_limite(self, ano):
        """Faz o campo de ano do site alcançar `ano` (anoMinimo/anoMaximo no config.js)."""
        nome = "anoMaximo" if ano > self.config["anoMaximo"] else "anoMinimo"
        textos = dict(self.textos)
        textos[CONFIG] = re.sub(rf"^([ \t]*(?:let|const)\s+{nome}\s*=\s*)-?\d+", rf"\g<1>{ano}",
                                textos[CONFIG], count=1, flags=re.M)
        self._gravar(textos, Counter(e.conteudo for e in self.eventos))

    # ---- detalhes

    @staticmethod
    def _nl(texto):
        return "\r\n" if "\r\n" in texto else "\n"

    def _sem_repetidos(self, novo, ignorar):
        vistos = set()
        for t in novo.textos:
            if t in vistos:
                raise ErroDados(f"O mesmo texto aparece duas vezes: “{t[:80]}”")
            vistos.add(t)
        for ev in self.eventos:
            if ev is not ignorar and (ev.ano, ev.estacao, ev.dia) == (novo.ano, novo.estacao, novo.dia):
                for t in novo.textos:
                    if t in ev.textos:
                        raise ErroDados(f"Esse texto já está registrado nesse dia: “{t[:80]}”")

    def _juntar(self, textos, alvo, novo, esperado):
        esperado[alvo.conteudo] -= 1
        # um texto por vez, para acrescentar linhas sem reescrever as que já existem
        for t in novo.textos:
            leitor, _, eventos = ler_eventos(textos[alvo.arquivo], alvo.arquivo)
            atual = next(e for e in eventos if e.conteudo == alvo.conteudo)
            junto = Evento(*alvo.grupo[:3], alvo.textos + [t], alvo.feriado, alvo.definidor)
            textos[alvo.arquivo] = _aplicar(leitor.t, _trocas_de_campos(leitor, atual, junto, self._nl(leitor.t)))
            alvo = Evento(*junto.grupo[:3], junto.textos, junto.feriado, junto.definidor, arquivo=alvo.arquivo)
        esperado[alvo.conteudo] += 1

    @staticmethod
    def _remover(textos, ev):
        leitor = Leitor(textos[ev.arquivo], ev.arquivo)
        ini, fim = _trecho_remocao(leitor, ev.no.ini, ev.no)
        textos[ev.arquivo] = _aplicar(leitor.t, [(ini, fim, "")])

    def _inserir(self, textos, novo, bloco):
        arquivo = novo.destino
        leitor, lista, eventos = ler_eventos(textos[arquivo], arquivo)
        nl, t = self._nl(leitor.t), leitor.t
        # vizinhos do mesmo tipo: feriados e definidores ficam em seções separadas
        iguais = [e for e in eventos if e.definidor == novo.definidor] or eventos
        chave = _posicao_no_arquivo(novo)
        comparavel = [e for e in iguais if len(_posicao_no_arquivo(e)) == len(chave)]
        antes = [e for e in comparavel if _posicao_no_arquivo(e) <= chave]
        depois = [e for e in comparavel if _posicao_no_arquivo(e) > chave]
        anterior = seguinte = None
        if antes:
            maior = max(_posicao_no_arquivo(e) for e in antes)
            anterior = [e for e in antes if _posicao_no_arquivo(e) == maior][-1]
        if depois:
            menor = min(_posicao_no_arquivo(e) for e in depois)
            seguinte = next(e for e in depois if _posicao_no_arquivo(e) == menor)
        # primeiro feriado da estação: entra logo abaixo do comentário "// Verão"
        if len(chave) == 2 and seguinte and seguinte.estacao == novo.estacao and \
                (not anterior or anterior.estacao != novo.estacao):
            anterior = None
        if not anterior and not seguinte and eventos:
            anterior = eventos[-1]

        if anterior:
            falta, pos, livre = _depois_do_item(leitor, anterior.no)
            trocas = [(pos, pos, f"{nl}  {bloco}," + ("" if livre else nl))]
            if falta:
                fim = anterior.no.fim
                trocas = [(pos, pos, "," + trocas[0][2])] if pos == fim else trocas + [(fim, fim, ",")]
        elif seguinte:
            pos = _inicio_da_linha(t, seguinte.no.ini)
            trocas = [(pos, pos, f"  {bloco},{nl}")]
        else:
            trocas = [(lista.ini + 1, lista.ini + 1, f"{nl}  {bloco},")]
        textos[arquivo] = _aplicar(t, trocas)

    def _gravar(self, textos, esperado):
        for a in textos:
            if self._ler(a) != self.textos[a]:
                self.carregar()
                raise ErroDados("Os arquivos mudaram fora do editor. Já recarreguei a lista; "
                                "confira e tente de novo.")
        conferencia = Base.__new__(Base)
        conferencia._montar(textos)
        if Counter(e.conteudo for e in conferencia.eventos) != +esperado:
            raise ErroDados("A mudança não ficou como esperado, então nada foi gravado.")
        for a, t in textos.items():
            if t == self.textos[a]:
                continue
            tmp = self._caminho(a) + ".tmp"
            try:
                with open(tmp, "w", encoding="utf-8", newline="") as f:
                    f.write(t)
                os.replace(tmp, self._caminho(a))
            except OSError as e:
                raise ErroDados(f"Não consegui gravar {a}: {e.strerror}")
        self._montar(textos)
