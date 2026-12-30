"""Testes do juiz da esteira (esteira/conferir.py), com relatórios de mentira. Cada teste estraga uma coisa num projeto que passaria."""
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
import conferir as c

JACOCO = "GROUP,PACKAGE,CLASS,INSTRUCTION_MISSED,INSTRUCTION_COVERED,BRANCH_MISSED,BRANCH_COVERED,LINE_MISSED,LINE_COVERED\n"
POM = """<project><build><plugins>
<plugin><artifactId>jacoco-maven-plugin</artifactId><configuration><excludes><exclude>**/*Application.class</exclude></excludes></configuration></plugin>
<plugin><artifactId>pitest-maven</artifactId><configuration><excludedClasses><param>*Application</param><param>br.x.config.*</param></excludedClasses>
<excludedTestClasses><param>*IntegrationTest</param></excludedTestClasses></configuration></plugin></plugins></build></project>"""
FONTES = ["main/java/br/x/Soma.java", "main/java/br/x/AppApplication.java", "main/java/br/x/Item.java", "test/java/br/x/SomaTest.java"]
TESTE = 'class SomaTest { @Test @DisplayName("RN-01 soma") void sums() { } }'


def osv(nota, corrigida=True):
    eventos = [{"introduced": "0"}] + ([{"fixed": "1.10"}] if corrigida else [])
    return {"results": [{"packages": [{"package": {"name": "x:y", "version": "1.9"}, "groups": [{"ids": ["GHSA-1"], "max_severity": nota}],
                                       "vulnerabilities": [{"id": "GHSA-1", "affected": [{"ranges": [{"events": eventos}]}]}]}]}]}


class Juiz(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        self.poe("pom.xml", POM)
        self.poe("src/main/java/br/x/Soma.java", "class Soma {\n int soma(int a) {\n return a; } }")
        self.poe("src/main/java/br/x/AppApplication.java", "class AppApplication { static void main(String[] a) { } }")
        self.poe("src/main/java/br/x/Item.java", "record Item(String nome) { }")
        self.poe("src/test/java/br/x/SomaTest.java", TESTE)
        self.poe("docs/REGRAS.md", "| ID | Regra | Estado | Origem |\n|---|---|---|---|\n| RN-01 | Soma | coberta | #1 |\n| RN-02 | Outra | pendente | #2 |\n")
        self.poe("target/surefire-reports/TEST-br.x.SomaTest.xml", '<testsuite tests="3" failures="0" errors="0" skipped="0"/>')
        self.jacoco("a,br.x,Soma,0,9,0,2,0,3")
        self.mutacoes(10, 0)
        for r in ("checkstyle-result.xml", "cpd.xml", "spotbugsXml.xml"):
            self.poe("target/" + r, '<r xmlns="http://x"/>')
        self.arquitetura("br.x.Soma", "br.x.AppApplication", "br.x.Item")
        self.complexidade(*FONTES)
        self.poe("osv.json", json.dumps({"results": []}))
        self.poe("target/bom.json", '{"components": []}')

    def poe(self, nome, texto):
        a = self.raiz / nome
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_text(texto, encoding="utf-8")

    def jacoco(self, *linhas):
        self.poe("target/site/jacoco/jacoco.csv", JACOCO + "\n".join(linhas) + "\n")

    def mutacoes(self, pegas, vivas):
        m = "<mutation detected='%s'><mutatedClass>br.x.Soma</mutatedClass><lineNumber>3</lineNumber><description>trocou o retorno</description></mutation>"
        self.poe("target/pit-reports/mutations.xml", "<mutations>" + m % "true" * pegas + m % "false" * vivas + "</mutations>")

    def arquitetura(self, *classes, violacoes=""):
        self.poe("target/juiz/arquitetura.xml", "<arquitetura>" + "".join('<classe nome="%s"/>' % n for n in classes) + violacoes + "</arquitetura>")

    def complexidade(self, *arquivos, erro=""):
        self.poe("target/juiz/complexidade.xml", "<checkstyle>" + "".join('<file name="/outra/src/pasta/src/%s">%s</file>' % (a, erro) for a in arquivos) + "</checkstyle>")

    def julga(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = c.main(self.raiz)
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
        for campo in ("failures", "errors", "skipped"):
            self.poe("target/surefire-reports/TEST-b.xml", '<testsuite tests="1" %s="1"/>' % campo)
            self.reprova("Testes")
        for a in (self.raiz / "target/surefire-reports").iterdir():
            a.unlink()
        self.reprova("Testes", "0 rodaram")

    def test_cobertura(self):
        self.jacoco("a,br.x,Soma,0,9,0,2,2,8")
        self.reprova("Cobertura", "Soma (2)")
        self.jacoco("a,br.x,Soma,0,9,2,8,0,10")
        self.reprova("Cobertura", "desvios 80.0%")
        self.jacoco("a,br.x,Outra,0,9,0,2,0,3")          # classe tirada do relatório
        self.reprova("Cobertura", "fora do relatório: Soma")
        (self.raiz / "target/site/jacoco/jacoco.csv").unlink()
        self.reprova("Cobertura", "falta o relatório")

    def test_mutacao(self):
        self.mutacoes(9, 1)
        self.passa("90.0%")
        self.mutacoes(8, 2)
        self.reprova("Mutação", "Soma:3 trocou o retorno")
        self.mutacoes(0, 0)
        self.reprova("Mutação", "nenhuma mutação")

    def test_mutacao_dispensada(self):
        with mock.patch.dict(os.environ, MUTACAO="dispensada"):
            self.mutacoes(8, 2)
            self.reprova("Mutação")         # se mediu, vale a nota
            (self.raiz / "target/pit-reports/mutations.xml").unlink()
            self.passa("não medida")
        for valor in ("exigida", ""):
            with self.subTest(valor), mock.patch.dict(os.environ, MUTACAO=valor):
                self.reprova("Mutação", "falta o relatório")

    def test_analise_precisa_ter_rodado(self):
        self.poe("target/spotbugsXml.xml", "<r><BugInstance/></r>")
        self.reprova("Análise do código", "1 de spotbugs")
        (self.raiz / "target/spotbugsXml.xml").unlink()
        self.reprova("Análise do código", "não rodou: target/spotbugsXml.xml")

    def test_arquitetura(self):
        self.arquitetura("br.x.Soma", "br.x.AppApplication", "br.x.Item", violacoes='<violacao regra="exceção genérica" texto="em Soma.java:3"/>')
        self.reprova("Arquitetura", "1 achados: exceção genérica: em Soma.java:3")
        self.arquitetura("br.x.AppApplication", "br.x.Item")                  # classe tirada da compilação
        self.reprova("Arquitetura", "não olhou: br.x.Soma")
        self.poe("src/main/java/br/x/package-info.java", "package br.x;")
        self.arquitetura("br.x.Soma", "br.x.AppApplication", "br.x.Item")
        self.complexidade(*FONTES, "main/java/br/x/package-info.java")
        self.passa("3 olhados")
        (self.raiz / "target/juiz/arquitetura.xml").unlink()
        self.reprova("Arquitetura", "falta o relatório target/juiz/arquitetura.xml")

    def test_complexidade(self):
        self.complexidade(*FONTES[:1], erro='<error line="7" message="Complexidade 11"/>')
        self.reprova("Complexidade", "src/main/java/br/x/Soma.java:7 Complexidade 11")
        self.complexidade(*FONTES[:-1])                                       # teste que ficou de fora
        self.reprova("Complexidade", "não olhou: src/test/java/br/x/SomaTest.java")
        (self.raiz / "target/juiz/complexidade.xml").unlink()
        self.reprova("Complexidade", "falta o relatório target/juiz/complexidade.xml")

    def test_atalhos_no_codigo(self):
        for ruim in ("@Disabled class B { }", "@Disabled(\"depois\") class B { }", "class B { void a() { assumeTrue(x); } }", "class B { } // NOPMD",
                     "@Generated class B { }", "@lombok.Generated class B { }", "@SuppressFBWarnings(\"X\") class B { }", "@SuppressFBWarnings class B { }"):
            with self.subTest(ruim):
                self.poe("src/test/java/br/x/B.java", "\n" + ruim)
                self.complexidade(*FONTES, "test/java/br/x/B.java")
                self.reprova("Atalhos", "B.java:2")
        for bom in ('class B { /* @Disabled */ String s = "@Disabled"; }', '@SuppressFBWarnings(value = "X", justification = "o arquivo é nosso") class B { }'):
            with self.subTest(bom):
                self.poe("src/test/java/br/x/B.java", bom)
                self.passa()

    def test_atalhos_no_pom(self):
        for ruim in ("<skipTests>true</skipTests>", "<jacoco.skip> true</jacoco.skip>", "<testFailureIgnore>true</testFailureIgnore>", "<excludedGroups>lento</excludedGroups>"):
            with self.subTest(ruim):
                self.poe("pom.xml", POM + ruim)
                self.reprova("Atalhos", "pom.xml")
        for velho, novo in (("**/*Application.class", "**/calculo/**"), ("*Application<", "br.x.Soma<"), ("*IntegrationTest", "*Test"), ("**/*Application.class", "**/*.class")):
            with self.subTest(novo):
                self.poe("pom.xml", POM.replace(velho, novo))
                self.reprova("Atalhos", "fora da conta")
        self.poe("pom.xml", POM + "<!-- <skipTests>true</skipTests> -->")
        self.passa()

    def test_regras(self):
        self.poe("src/test/java/br/x/SomaTest.java", TESTE.replace("RN-01", ""))
        self.reprova("Regras de negócio", "RN-01 está coberta na tabela, mas nenhum teste a cita")
        self.poe("src/test/java/br/x/SomaTest.java", TESTE.replace("RN-01", "RN-01 RN-02 RN-09"))
        self.reprova("Regras de negócio", "RN-02 tem teste, mas está pendente na tabela; RN-09 é citada")
        (self.raiz / "docs/REGRAS.md").unlink()
        self.reprova("Regras de negócio", "falta docs/REGRAS.md")

    def test_tela_pede_teste_no_navegador(self):
        self.poe("src/main/resources/templates/casa.html", "<html/>")
        self.reprova("Tela", "crie um *E2ETest")
        self.poe("target/failsafe-reports/TEST-br.x.CasaE2ETest.xml", '<testsuite tests="1"/>')
        self.passa("1 testes no navegador")

    def test_dependencias(self):
        self.poe("osv.json", json.dumps(osv("9.8")))
        self.reprova("Dependências", "atualize: x:y 1.9")
        for nota, corrigida in (("5.0", True), ("9.8", False)):
            self.poe("osv.json", json.dumps(osv(nota, corrigida)))
            self.passa()
        self.poe("target/bom.json", '{"components": [{}, {}]}')
        self.reprova("Dependências", "só 1 das 2")
        (self.raiz / "target/bom.json").unlink()
        self.reprova("Dependências", "falta target/bom.json")
        (self.raiz / "osv.json").unlink()
        self.reprova("Dependências", "falta o relatório")

    def test_projeto_que_acabou_de_nascer(self):
        for a in ("Soma.java", "Item.java"):
            (self.raiz / "src/main/java/br/x" / a).unlink()
        for a in ("docs/REGRAS.md", "target/site/jacoco/jacoco.csv", "target/pit-reports/mutations.xml"):
            (self.raiz / a).unlink()
        self.passa("ainda não há classe com código")


if __name__ == "__main__":
    unittest.main()
