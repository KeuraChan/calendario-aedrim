"""Testes do editor. Rodar com:  python ferramentas/editor-eventos/testes.py

Usam cópias temporárias dos arquivos reais e um "GitHub" de mentira em disco.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import sincronizar
from dados import CAMPANHA, CONFIG, DIAS, ESTACOES, FIXOS, AnoForaDoLimite, Base, ErroDados, Evento
from sincronizar import ErroGit, Repositorio

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def copiar_dados(destino):
    shutil.copytree(os.path.join(RAIZ, "data"), os.path.join(destino, "data"))


def linhas_mudadas(antes, depois):
    import difflib
    return [d for d in difflib.ndiff(antes.splitlines(), depois.splitlines()) if d[0] in "+-"]


class TesteDados(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta, True)
        copiar_dados(self.pasta)
        self.base = Base(self.pasta)

    def em(self, *grupo):
        return next(e for e in self.base.eventos if e.grupo == grupo)

    def test_junta_no_registro_do_dia(self):
        antes, n = self.base.textos[CAMPANHA], len(self.base.eventos)
        self.assertTrue(self.base.adicionar(Evento(4900, "Verão", 30, ['Texto "novo" \\ com acentuação'])))
        self.assertEqual(len(self.base.eventos), n)
        self.assertEqual(self.em(4900, "Verão", 30, False, False).textos[-1], 'Texto "novo" \\ com acentuação')
        self.assertLessEqual(len(linhas_mudadas(antes, self.base.textos[CAMPANHA])), 3)

    def test_cria_registro_na_ordem(self):
        self.assertFalse(self.base.adicionar(Evento(4891, "Outono", 5, ["Novo"])))
        campanha = [e for e in self.base.eventos if e.arquivo == CAMPANHA]
        i = [e.textos for e in campanha].index(["Novo"])
        self.assertEqual(campanha[i - 1].ano, 4890)
        self.assertLess(i, min(k for k, e in enumerate(campanha) if e.ano == 4892))

    def test_tipo_diferente_nao_junta(self):
        # 28 de Verão tem registro único; o definidor precisa do próprio registro
        self.assertFalse(self.base.adicionar(Evento(4900, "Verão", 28, ["Marco"], definidor=True)))
        self.assertEqual(self.em(4900, "Verão", 28, False, True).arquivo, FIXOS)

    def test_feriado_fica_na_secao_da_estacao(self):
        self.base.adicionar(Evento(4000, "Outono", 2, ["Feriado novo"], feriado=True))
        t = self.base.textos[FIXOS]
        self.assertLess(t.index("// Outono"), t.index("Feriado novo"))
        self.assertLess(t.index("Feriado novo"), t.index("Dia dos Trovadores"))

    def test_primeiro_feriado_da_estacao_fica_abaixo_do_comentario(self):
        self.base.excluir(self.em(500, "Verão", 1, True, False))
        self.base.adicionar(Evento(10, "Verão", 1, ["Primeiro"], feriado=True))
        t = self.base.textos[FIXOS]
        self.assertLess(t.index("// Verão"), t.index("Primeiro"))

    def test_mudar_tipo_troca_de_arquivo(self):
        ev = self.em(4900, "Verão", 30, False, False)
        self.base.alterar(ev, Evento(4900, "Verão", 30, ev.textos, definidor=True))
        self.assertEqual(self.em(4900, "Verão", 30, False, True).arquivo, FIXOS)

    def test_duracao_e_comentarios(self):
        ev = self.em(2484, "Verão", 40, True, False)
        self.base.alterar(ev, Evento(2484, "Verão", 40, ev.textos, feriado=True, duracao=7))
        self.assertIn("duracao: 7, // ⚠", self.base.textos[FIXOS])
        ev = self.em(2484, "Verão", 40, True, False)
        self.base.alterar(ev, Evento(2484, "Verão", 40, ev.textos, feriado=True))
        self.assertNotIn("duracao", self.base.textos[FIXOS])

    def test_recusas(self):
        antes = dict(self.base.textos)
        for ruim in (Evento(4900, "Verão", 92, ["x"]), Evento(4900, "Verão", 1, [" "]),
                     Evento(4900, "Verão", 30, self.em(4900, "Verão", 30, False, False).textos[:1])):
            with self.assertRaises(ErroDados):
                self.base.adicionar(ruim)
        with self.assertRaises(AnoForaDoLimite):
            self.base.adicionar(Evento(4901, "Verão", 1, ["x"]))
        self.assertEqual(antes, self.base.textos)
        self.base.ampliar_limite(4901)
        self.base.adicionar(Evento(4901, "Verão", 1, ["x"]))
        self.assertIn("const anoMaximo = 4901;", self.base.textos[CONFIG])

    def test_arquivo_mudado_por_fora(self):
        with open(os.path.join(self.pasta, CAMPANHA), "a", encoding="utf-8", newline="") as f:
            f.write("// nota\r\n")
        with self.assertRaises(ErroDados):
            self.base.adicionar(Evento(4900, "Verão", 31, ["x"]))
        self.base.adicionar(Evento(4900, "Verão", 31, ["x"]))
        self.assertIn("// nota", self.base.textos[CAMPANHA])

    def test_sequencia_aleatoria(self):
        """Muitas operações seguidas: o _gravar confere o resultado de cada uma."""
        sorte = random.Random(7)

        def novo(i, textos=None):
            est = sorte.choice(ESTACOES)
            return Evento(sorte.choice([4890, 4892, 4900, sorte.randint(-1500, 4900)]), est,
                          sorte.randint(1, DIAS[est]), textos or [f"Texto {i}.{k}" for k in range(sorte.randint(1, 3))],
                          sorte.random() < .3, sorte.random() < .3, sorte.choice([1, 1, 1, 4]))

        for i in range(400):
            ev = sorte.choice(self.base.eventos)
            op = sorte.randrange(5)
            if op == 0:
                self.base.adicionar(novo(i))
            elif op == 1:
                self.base.adicionar(Evento(*ev.grupo[:3], [f"Junto {i}"], ev.feriado, ev.definidor))
            elif op == 2:
                self.base.alterar(ev, novo(i, ev.textos))
            elif op == 3:
                textos = ev.textos[:]
                sorte.shuffle(textos)
                textos = textos[sorte.randint(0, 1):] + [f"Mais {i}"] * sorte.randint(0, 1) or [f"Resto {i}"]
                self.base.alterar(ev, Evento(*ev.grupo[:3], textos, sorte.random() < .5, sorte.random() < .5,
                                             sorte.choice([1, 3])))
            else:
                self.base.excluir(ev)
        for a in (FIXOS, CAMPANHA):
            self.assertEqual(self.base.textos[a].count("\n"), self.base.textos[a].count("\r\n"))
        self.assertEqual(self.base.problemas(), [])
        self.assertIn("// EVENTOS DEFINIDORES", self.base.textos[FIXOS])
        if os.path.isfile(os.path.join(RAIZ, "scripts", "validar-eventos.js")) and shutil.which("node"):
            os.mkdir(os.path.join(self.pasta, "scripts"))
            shutil.copy(os.path.join(RAIZ, "scripts", "validar-eventos.js"), os.path.join(self.pasta, "scripts"))
            r = subprocess.run(["node", os.path.join(self.pasta, "scripts", "validar-eventos.js")],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn(f"{len(self.base.eventos)} eventos conferidos", r.stdout)


class TesteGit(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta, True)
        isolado = mock.patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        isolado.start()
        self.addCleanup(isolado.stop)
        self.remoto = os.path.join(self.pasta, "remoto.git")
        inicio = os.path.join(self.pasta, "inicio")
        os.mkdir(inicio)
        copiar_dados(inicio)
        self.git(inicio, "init", "-q", "-b", "main")
        self.git(inicio, "add", ".")
        self.git(inicio, "-c", "user.name=T", "-c", "user.email=t@t", "commit", "-qm", "inicio")
        self.git(inicio, "branch", "desenvolvimento")
        self.git(self.pasta, "clone", "-q", "--bare", inicio, self.remoto)
        self.a, self.b = self.clonar("a"), self.clonar("b")

    def git(self, pasta, *args):
        return subprocess.run(["git", *args], cwd=pasta, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8").stdout

    def clonar(self, nome):
        destino = os.path.join(self.pasta, nome)
        self.git(self.pasta, "clone", "-q", self.remoto, destino)
        repo = Repositorio(destino)
        repo.identificar("Teste", "teste@exemplo")
        return repo

    def textos(self, repo):
        return [t for e in Base(repo.raiz).eventos for t in e.textos]

    def test_enviar_e_receber(self):
        self.assertTrue(self.a.ligado())
        self.assertEqual(self.a.branch(), "main")
        Base(self.a.raiz).adicionar(Evento(4900, "Verão", 31, ["Do A"]))
        self.a.enviar("Teste")
        self.assertEqual(self.a.branch(), "desenvolvimento")
        self.assertEqual(self.a.pendencias(), ([], False))
        self.assertEqual(self.b.receber(), 1)
        self.assertIn("Do A", self.textos(self.b))
        self.assertNotIn("Do A", self.git(self.remoto, "show", "main:" + CAMPANHA))

    def test_edicoes_dos_dois_lados(self):
        Base(self.a.raiz).adicionar(Evento(4900, "Verão", 31, ["Do A"]))
        self.a.enviar("A")
        Base(self.b.raiz).adicionar(Evento(4000, "Verão", 31, ["Do B"], feriado=True))
        with open(os.path.join(self.b.raiz, "anotacao.txt"), "w") as f:
            f.write("fora do editor")
        self.b.enviar("B")
        self.a.receber()
        self.assertLessEqual({"Do A", "Do B"}, set(self.textos(self.a)))
        self.assertFalse(os.path.exists(os.path.join(self.a.raiz, "anotacao.txt")))

    def test_conflito_nao_perde_nada(self):
        for repo, texto in ((self.a, "Do A"), (self.b, "Do B")):
            Base(repo.raiz).adicionar(Evento(4900, "Verão", 30, [texto]))
        self.a.enviar("A")
        with self.assertRaises(ErroGit):
            self.b.enviar("B")
        self.assertIn("Do B", self.textos(self.b))
        self.assertNotIn("Do B", self.git(self.remoto, "show", "desenvolvimento:" + CAMPANHA))

    def test_mudancas(self):
        self.a.ir_para_desenvolvimento()
        base = Base(self.a.raiz)
        base.adicionar(Evento(4900, "Verão", 30, ["Junto"]))
        base.adicionar(Evento(4900, "Verão", 31, ["Novo"]))
        base.excluir(next(e for e in base.eventos if e.textos == ["Cores do Oceano"]))
        lista, enviar = self.a.pendencias()
        self.assertEqual(sorted(s for s, _ in lista), ["alterado", "excluído", "novo"])
        self.assertTrue(enviar)

    def test_arquivo_quebrado_nao_sai(self):
        self.a.ir_para_desenvolvimento()
        caminho = os.path.join(self.a.raiz, CAMPANHA)
        with open(caminho, encoding="utf-8", newline="") as f:
            t = f.read()
        with open(caminho, "w", encoding="utf-8", newline="") as f:
            f.write(t.replace("dia: 28,", "dia: 280,", 1))
        with self.assertRaises(ErroGit):
            self.a.enviar("x")

    def test_pasta_sem_git(self):
        solta = os.path.join(self.a.raiz, "solta")
        os.mkdir(solta)
        self.assertFalse(Repositorio(solta).ligado())
        with mock.patch.object(sincronizar, "REPO", self.remoto[:-4]):
            sincronizar.baixar_copia(os.path.join(self.pasta, "copia"))
        self.assertTrue(Repositorio(os.path.join(self.pasta, "copia")).ligado())


if __name__ == "__main__":
    sys.exit(unittest.main())
