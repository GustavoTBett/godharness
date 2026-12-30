"""Testes do juiz de Go (esteira/conferir_go.py), com relatórios de mentira. Cada teste estraga uma coisa num projeto que passaria."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "esteira"))
import conferir_go as c

SOMA = "package soma\n\nfunc Soma(a, b int) int {\n\treturn a + b\n}\n"
TESTE = 'package soma\n\nfunc TestSoma(t *testing.T) { t.Run("RN-01 soma", func(t *testing.T) {}) }\n'
LINTERS = ["errcheck", "gosec", "govet", "nolintlint", "staticcheck"]


def relatorio(ligados, *achados):
    return json.dumps({"Issues": [{"FromLinter": l, "Text": "ruim", "Pos": {"Filename": "soma.go", "Line": 3}} for l in achados],
                       "Report": {"Linters": [{"Name": l, "Enabled": True} for l in ligados] + [{"Name": "dupl"}]}})


def achado(corrigida="v1.2.0", funcao="Ler"):
    return {"finding": {"osv": "GO-2026-1", "fixed_version": corrigida, "trace": [{"module": "x.com/y", "function": funcao}]}}


class JuizGo(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        self.poe("go.mod", "module ex.com/p\n\ngo 1.27\n")
        self.poe("internal/soma/soma.go", SOMA)
        self.poe("internal/soma/tipos.go", "package soma\n\ntype Item struct{ Nome string }\n\nfunc vazia() {\n}\n")
        self.poe("internal/soma/soma_test.go", TESTE)
        self.poe("config/arquitetura.yml", "version: '2'")
        self.poe("docs/REGRAS.md", "| ID | Regra | Estado | Origem |\n|---|---|---|---|\n| RN-01 | Soma | coberta | #1 |\n| RN-02 | Outra | pendente | #2 |\n")
        self.casos("TestSoma", "TestSoma/RN-01_soma")
        self.cobre("ex.com/p/internal/soma/soma.go:3.29,5.2 1 0", "ex.com/p/internal/soma/soma.go:3.29,5.2 1 4")
        self.muta(KILLED=10)
        self.poe("relatorios/analise.json", relatorio(LINTERS))
        self.poe("relatorios/arquitetura.json", relatorio(["depguard"]))
        self.falhas()

    def poe(self, nome, texto):
        a = self.raiz / nome
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_text(texto, encoding="utf-8")

    def tira(self, nome):
        (self.raiz / nome).unlink()

    def casos(self, *nomes, dentro=""):
        self.poe("relatorios/testes.xml", "<testsuites><testsuite>%s</testsuite></testsuites>" % "".join('<testcase name="%s">%s</testcase>' % (n, dentro) for n in nomes))

    def cobre(self, *linhas):
        self.poe("relatorios/cobertura.out", "mode: atomic\n" + "\n".join(linhas) + "\n")

    def muta(self, original="\treturn a + b", tipo="CONDITIONALS_NEGATION", coluna=11, **estados):
        lista = [{"status": e.replace("_", " "), "line": 4, "column": coluna, "type": tipo, "original": original} for e, n in estados.items() for _ in range(n)]
        self.poe("relatorios/mutacao.json", json.dumps({"files": [{"file_name": "internal/soma/soma.go", "mutations": lista}]}))

    def falhas(self, *achados, nivel="symbol", modulos=2):
        mensagens = [{"config": {"scan_level": nivel}}, {"SBOM": {"modules": [{}] * modulos}}, *achados]
        self.poe("relatorios/falhas.json", "\n".join(json.dumps(m, indent=2) for m in mensagens) + "\n")

    def julga(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = c.julgar(c.Projeto(self.raiz), c.TRAVAS)
        return codigo, saida.getvalue()

    def reprova(self, trava, texto=""):
        codigo, saida = self.julga()
        self.assertEqual(codigo, 1, saida)
        self.assertIn("NÃO PASSOU: %s\n" % trava, saida)
        self.assertIn(texto, saida)

    def passa(self, texto=""):
        codigo, saida = self.julga()
        self.assertEqual(codigo, 0, saida)
        self.assertIn(texto, saida)

    def test_projeto_em_ordem_passa(self):
        self.passa("Cobertura de linhas: 100.0%")

    def test_teste_que_falha_ou_e_pulado(self):
        for marca in ("failure", "error", "skipped"):
            with self.subTest(marca):
                self.casos("TestSoma/RN-01_soma", dentro="<%s/>" % marca)
                self.reprova("Testes")
        self.casos()
        self.reprova("Testes, Regras de negócio", "0 rodaram")
        self.tira("relatorios/testes.xml")
        self.reprova("Testes, Regras de negócio", "falta o relatório")

    def test_cobertura(self):
        self.cobre("ex.com/p/internal/soma/soma.go:3.29,5.2 9 1", "ex.com/p/internal/soma/soma.go:6.1,7.2 1 0")
        self.passa("90.0%")
        self.cobre("ex.com/p/internal/soma/soma.go:3.29,5.2 8 1", "ex.com/p/internal/soma/soma.go:6.1,7.2 2 0")
        self.reprova("Cobertura", "internal/soma/soma.go (2)")
        self.cobre("ex.com/p/outro.go:3.29,5.2 9 1")
        self.reprova("Cobertura", "fora do relatório: internal/soma/soma.go")
        self.tira("relatorios/cobertura.out")
        self.reprova("Cobertura", "falta o relatório")

    def test_cobertura_conta_so_arquivos_do_projeto(self):
        propria = "ex.com/p/internal/soma/soma.go:3.29,5.2"
        dependencia = "ex.com/dependencia/pacote.go:3.29,5.2"
        modulo_vizinho = "ex.com/p/extensao/modulo.go:3.29,5.2"

        self.cobre(f"{propria} 1 1", f"{dependencia} 99 0", f"{modulo_vizinho} 99 0")
        self.passa("Cobertura de linhas: 100.0%")

    def test_cobertura_externa_nao_compensa_codigo_proprio_sem_teste(self):
        propria = "ex.com/p/internal/soma/soma.go:3.29,5.2"
        dependencia = "ex.com/dependencia/pacote.go:3.29,5.2"

        self.cobre(f"{propria} 1 0", f"{dependencia} 99 1")
        self.reprova("Cobertura", "0.0% dos comandos")

    def test_cobertura_externa_nao_substitui_arquivo_local_de_mesmo_caminho(self):
        self.poe("ex.com/dependencia/pacote.go", SOMA)
        self.cobre("ex.com/p/internal/soma/soma.go:3.29,5.2 1 1",
                   "ex.com/dependencia/pacote.go:3.29,5.2 9 1")
        self.reprova("Cobertura", "fora do relatório: ex.com/dependencia/pacote.go")

    def test_mutacao(self):
        self.muta(KILLED=9, LIVED=1)
        self.passa("90.0%")
        for estado in ("LIVED", "NOT_COVERED", "SKIPPED", "ERRORED", "FLAKY"):
            with self.subTest(estado):
                self.muta(KILLED=8, **{estado: 2})
                self.reprova("Mutação", "soma.go:4 conditionals negation")
        self.muta(KILLED=8, TIMED_OUT=1, RUN_TIMED_OUT=1, NOT_VIABLE=5)
        self.passa("100.0% de 10")
        self.muta()
        self.reprova("Mutação", "nenhum defeito plantado")
        self.tira("relatorios/mutacao.json")
        self.reprova("Mutação", "falta o relatório")

    def test_mutacao_dispensada(self):
        with mock.patch.dict(os.environ, MUTACAO="dispensada"):
            self.muta(KILLED=8, LIVED=2)
            self.reprova("Mutação")         # se mediu, vale a nota
            self.tira("relatorios/mutacao.json")
            self.passa("não medida")
        for valor in ("exigida", ""):
            with self.subTest(valor), mock.patch.dict(os.environ, MUTACAO=valor):
                self.reprova("Mutação", "falta o relatório")

    def test_mutacao_em_prazo_nao_conta(self):
        lista = [{"status": s, "line": 4, "column": col, "type": "ARITHMETIC_BASE", "original": o}
                 for s, col, o in (("KILLED", 11, "\treturn a + b"), ("LIVED", 13, "\tprazo := 5 * time.Second"))]
        self.poe("relatorios/mutacao.json", json.dumps({"files": [{"file_name": "a.go", "mutations": lista}]}))
        self.passa("100.0% de 1 ")
        lista[1]["original"] = "\tprazo := 5 * n + time.Second"
        self.poe("relatorios/mutacao.json", json.dumps({"files": [{"file_name": "a.go", "mutations": lista}]}))
        self.reprova("Mutação")

    def test_analise_precisa_ter_rodado(self):
        self.poe("relatorios/analise.json", relatorio(LINTERS, "gosec", "gosec", "errcheck"))
        self.reprova("Análise do código", "3 achados: 2 de gosec, 1 de errcheck")
        self.poe("relatorios/analise.json", relatorio(LINTERS[1:]))
        self.reprova("Análise do código", "sem errcheck")
        self.tira("relatorios/analise.json")
        self.reprova("Análise do código", "não rodou")

    def test_aviso_calado_aparece_no_resultado(self):
        self.poe("internal/soma/soma.go", SOMA + "\n//nolint:gosec // o arquivo é nosso\nvar x = 1\n")
        self.passa("1 avisos calados")

    def test_arquitetura(self):
        self.poe("relatorios/arquitetura.json", relatorio(["depguard"], "depguard"))
        self.reprova("Arquitetura", "soma.go:3 ruim")
        self.poe("relatorios/arquitetura.json", relatorio([]))
        self.reprova("Arquitetura", "sem depguard")
        self.tira("config/arquitetura.yml")
        self.reprova("Arquitetura", "falta config/arquitetura.yml")

    def test_atalhos(self):
        for ruim in ('func TestB(t *testing.T) { t.Skip("depois") }', "func f() { if testing.Short() { return } }", "//nomutant:all\nfunc f() {}", "// nomutant\n",
                     "//line outro.go:1", "//go:build lento", "//go:build linux && ignore", "// +build ignore"):
            with self.subTest(ruim):
                self.poe("internal/soma/b_test.go", ruim)
                self.reprova("Atalhos", "b_test.go:1")
        for bom in ('var s = "t.Skip()" // t.Skip()', "var s = `t.Skip()`", "//go:build linux && !cgo", "func f() { iterador.SkipLinha() }"):
            with self.subTest(bom):
                self.poe("internal/soma/b_test.go", bom)
                self.passa()

    def test_modulo_escondido(self):
        self.poe("testdata/x/go.mod", "module x")
        self.passa()
        self.poe("ferramentas/go.mod", "module x")
        self.reprova("Atalhos", "ferramentas/go.mod")

    def test_regras(self):
        self.casos("TestSoma")
        self.reprova("Regras de negócio", "RN-01 está coberta na tabela, mas nenhum teste a cita")
        self.casos("TestRN01Soma")
        self.passa("1 regras cobertas, 1 pendentes")
        self.casos("TestRN01Soma", "TestTudo/RN-02_x", "TestTudo/RN-09_x")
        self.reprova("Regras de negócio", "RN-02 tem teste, mas está pendente na tabela; RN-09 é citada")

    def test_tela(self):
        self.poe("internal/web/casa.html", "<html/>")
        self.reprova("Tela", "crie um TestE2E")
        self.casos("TestRN01Soma", "TestE2ECasa")
        self.passa("1 testes no navegador")
        self.tira("internal/web/casa.html")
        self.poe("tela/package.json", "{}")
        self.poe("tela/index.html", "<html/>")
        self.passa("ATENÇÃO")

    def test_dependencias(self):
        self.falhas(achado())
        self.reprova("Dependências", "atualize: GO-2026-1 em x.com/y (corrigida na v1.2.0)")
        self.falhas(achado(corrigida=""))
        self.passa("sem correção publicada: GO-2026-1")
        self.falhas(achado(funcao=""))
        self.passa("nenhuma falha alcançada")
        for errado in ({"nivel": "module"}, {"modulos": 0}):
            self.falhas(**errado)
            self.reprova("Dependências", "não olhou")
        self.poe("relatorios/falhas.json", "{")
        self.reprova("Dependências", "quebrado")

    def test_projeto_que_acabou_de_nascer(self):
        self.tira("internal/soma/soma.go")
        for a in ("docs/REGRAS.md", "relatorios/cobertura.out", "relatorios/mutacao.json"):
            self.tira(a)
        self.passa("ainda não há função com código")


if __name__ == "__main__":
    unittest.main()
