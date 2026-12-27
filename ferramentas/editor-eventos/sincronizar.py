"""Conversa com o GitHub usando o git instalado no computador.

O editor só trabalha no branch `desenvolvimento` e só faz commit dos arquivos de
eventos. A `main` (o site no ar) recebe as mudanças por pull request.
"""
import os
import re
import subprocess
from collections import Counter

from dados import CAMPANHA, CONFIG, FIXOS, LISTAS, Base, ErroDados, ler_eventos

BRANCH = "desenvolvimento"
REMOTO = f"origin/{BRANCH}"
REPO = "https://github.com/KeuraChan/calendario-aedrim"
URL_PUBLICAR = f"{REPO}/compare/main...{BRANCH}?expand=1"
ARQUIVOS = [FIXOS, CAMPANHA, CONFIG]


class ErroGit(Exception):
    pass


def _executar(args, pasta, limite=300):
    # Sem terminal, o git não pode pedir senha: no Windows quem abre a janela de
    # login é o Git Credential Manager, que vem junto com o Git.
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_EDITOR="true", LC_ALL="C")
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=pasta, env=env,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           encoding="utf-8", errors="replace", timeout=limite,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except FileNotFoundError:
        raise ErroGit("O Git não está instalado neste computador.\nBaixe em https://git-scm.com/downloads "
                      "e abra o editor de novo.")
    except subprocess.TimeoutExpired:
        raise ErroGit("O GitHub demorou demais para responder. Tente de novo.")
    return r


def _explicar(saida):
    s = saida.lower()
    if "could not resolve host" in s or "unable to access" in s and "403" not in s or "timed out" in s:
        return "Não consegui falar com o GitHub. Confira a internet e tente de novo."
    if "terminal prompts disabled" in s or "authentication failed" in s or "403" in s or "permission denied" in s:
        return "O GitHub não aceitou o login. Entre com a conta KeuraChan na janela do Git e tente de novo."
    if "[rejected]" in s or "non-fast-forward" in s:
        return "Chegou uma mudança nova no GitHub durante o envio. Clique em Enviar outra vez."
    return "O git respondeu com um erro:\n" + saida.strip()[-600:]


def baixar_copia(destino):
    """Clona o repositório numa pasta nova."""
    if os.path.exists(destino):
        raise ErroGit(f"A pasta já existe: {destino}")
    r = _executar(["clone", "--branch", BRANCH, REPO + ".git", destino], os.path.dirname(destino), 900)
    if r.returncode:
        raise ErroGit(_explicar(r.stderr))


class Repositorio:
    def __init__(self, raiz):
        self.raiz = str(raiz)

    def git(self, *args, ok=(0,)):
        r = _executar(args, self.raiz)
        if r.returncode not in ok:
            raise ErroGit(_explicar(r.stderr or r.stdout))
        return r.stdout.strip("\r\n")

    def ligado(self):
        """A pasta do calendário é, ela mesma, um clone com o remoto do GitHub?"""
        r = _executar(["rev-parse", "--show-toplevel"], self.raiz)
        if r.returncode:
            if "dubious ownership" in r.stderr:
                raise ErroGit(_explicar(r.stderr))
            return False
        def igualar(p):  # no Windows, C:/Pasta e c:\\pasta são a mesma
            return os.path.normcase(os.path.realpath(p))
        return igualar(r.stdout.strip()) == igualar(self.raiz) and \
            _executar(["remote", "get-url", "origin"], self.raiz).returncode == 0

    def branch(self):
        return self.git("symbolic-ref", "--short", "-q", "HEAD", ok=(0, 1))

    def _pendente_em_disco(self):
        return bool(self.git("status", "--porcelain", "--", *ARQUIVOS))

    def distancia(self):
        """(commits só daqui, commits só do GitHub), segundo a última consulta."""
        a, b = self.git("rev-list", "--left-right", "--count", f"HEAD...{REMOTO}").split()
        return int(a), int(b)

    def buscar(self):
        self.git("fetch", "origin", BRANCH + ":refs/remotes/" + REMOTO)

    def mudancas(self):
        """O que mudou nos eventos em relação ao GitHub: [(sinal, evento)]."""
        antes, agora = {}, {}
        for a in LISTAS:
            antigo = self.git("show", f"{self._base()}:{a}")
            with open(os.path.join(self.raiz, *a.split("/")), encoding="utf-8", newline="") as f:
                atual = f.read()
            for texto, mapa in ((antigo, antes), (atual, agora)):
                for ev in ler_eventos(texto, a)[2]:
                    mapa.setdefault(ev.conteudo, []).append(ev)
        ca = Counter({k: len(v) for k, v in antes.items()})
        cb = Counter({k: len(v) for k, v in agora.items()})
        saiu = [antes[k][0] for k in (ca - cb).elements()]
        entrou = [agora[k][0] for k in (cb - ca).elements()]
        lista = []
        for ev in entrou:
            par = next((s for s in saiu if s.grupo == ev.grupo), None) or \
                next((s for s in saiu if set(s.textos) & set(ev.textos)), None)
            if par:
                saiu.remove(par)
            lista.append(("alterado" if par else "novo", ev))
        lista += [("excluído", ev) for ev in saiu]
        return sorted(lista, key=lambda x: x[1].ordem)

    def _base(self):
        return self.git("merge-base", "HEAD", REMOTO)

    def pendencias(self):
        """(mudanças, há algo para enviar?)"""
        if self.branch() != BRANCH:
            return [], False
        return self.mudancas(), self._pendente_em_disco() or self.distancia()[0] > 0

    def ir_para_desenvolvimento(self):
        if self.branch() == BRANCH:
            return
        r = _executar(["switch", BRANCH], self.raiz)
        if r.returncode:
            raise ErroGit(f"Esta pasta está no branch “{self.branch() or 'nenhum'}” e tem mudanças que impedem "
                          f"a troca para “{BRANCH}”. Nada foi alterado.\n\n" + r.stderr.strip()[-400:])

    def identificar(self, nome, email):
        self.git("config", "user.name", nome)
        self.git("config", "user.email", email)

    def identificado(self):
        return bool(self.git("config", "user.name", ok=(0, 1)) and self.git("config", "user.email", ok=(0, 1)))

    def _commit(self, mensagem):
        if self._pendente_em_disco():
            self.git("commit", "-m", mensagem, "--", *ARQUIVOS)

    def receber(self, mensagem="Atualiza eventos pelo editor"):
        """Pull: traz o que há de novo no GitHub. Devolve quantos commits chegaram."""
        self.buscar()
        chegaram = int(self.git("rev-list", "--count", f"HEAD..{REMOTO}"))
        self.ir_para_desenvolvimento()
        daqui, de_la = self.distancia()
        if not de_la:
            return chegaram
        if not daqui and _executar(["merge", "--ff-only", REMOTO], self.raiz).returncode == 0:
            return chegaram
        # Há edições dos dois lados: guarda as daqui num commit e deixa o git juntar.
        self._commit(mensagem)
        r = _executar(["merge", "--no-edit", REMOTO], self.raiz)
        if r.returncode:
            conflito = _executar(["rev-parse", "-q", "--verify", "MERGE_HEAD"], self.raiz).returncode == 0
            if conflito:
                self.git("merge", "--abort")
                raise ErroGit("O mesmo trecho foi mudado aqui e no GitHub, e o git não conseguiu juntar sozinho. "
                              "Suas edições continuam salvas neste computador e nada foi enviado.")
            raise ErroGit(_explicar(r.stderr or r.stdout))
        return chegaram

    def enviar(self, mensagem):
        """Commit dos eventos, pull e push para o desenvolvimento."""
        mensagem = re.sub(r"\s+", " ", mensagem).strip() or "Atualiza eventos pelo editor"
        self.ir_para_desenvolvimento()
        self._conferir()
        self._commit(mensagem)
        self.receber(mensagem)
        self._conferir()  # de novo, agora com o que veio do GitHub
        self.git("push", "origin", f"HEAD:refs/heads/{BRANCH}")

    def _conferir(self):
        try:
            erros = Base(self.raiz).problemas()
        except ErroDados as e:
            erros = [str(e)]
        if erros:
            raise ErroGit("Não enviei porque há erros nos eventos:\n\n" + "\n".join(erros[:8]))
