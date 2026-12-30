"""O juiz de Java contra violações de verdade: cada caso compila um projeto pequeno com um defeito plantado, roda o java.sh e exige a reprovação.

Precisa de Java 21 (javac e java). As bibliotecas são de mentira: o juiz reconhece web, banco e framework pelo nome do pacote.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ESTEIRA = Path(__file__).resolve().parents[2] / "esteira"
sys.path.insert(0, str(ESTEIRA))
import conferir as c

# São dezenas de execuções curtas do Java: sem a otimização para programa longo e sem coletor de lixo paralelo, gastam bem menos processador.
LEVE = {**os.environ, "JAVA_TOOL_OPTIONS": "-XX:TieredStopAtLevel=1 -XX:+UseSerialGC"}
BIBLIOTECAS = {
    "org.springframework.stereotype.Service": "public @interface Service { }",
    "org.springframework.web.client.RestClient": "public class RestClient { }",
    "org.springframework.beans.factory.annotation.Autowired": "public @interface Autowired { }",
    "jakarta.persistence.Entity": "public @interface Entity { }",
}
# Um projeto em ordem: a regra define a interface, a borda implementa, e a Application junta as peças.
BASE = {
    "br.x.LojaApplication": "public class LojaApplication { br.x.pedido.banco.PedidosNoBanco p; br.x.web.Tela t; }",
    "br.x.pedido.Pedidos": "public interface Pedidos { int total(); }",
    "br.x.pedido.Fechamento": """public class Fechamento {
        private final Pedidos pedidos;
        public Fechamento(Pedidos pedidos) { this.pedidos = pedidos; }
        public int fechar() { if (pedidos.total() < 0) { throw new SemPedido(); } return pedidos.total(); }
        static class SemPedido extends RuntimeException { SemPedido() { super("sem pedido"); } } }""",
    "br.x.pedido.banco.PedidosNoBanco": """@jakarta.persistence.Entity public class PedidosNoBanco implements br.x.pedido.Pedidos {
        java.sql.Connection conexao; public int total() { return 1; } }""",
    "br.x.web.Tela": "@org.springframework.stereotype.Service public class Tela { br.x.pedido.Fechamento f; org.springframework.web.client.RestClient r; }",
    "br.x.web.web.Repetida": "class Repetida { java.sql.Connection c; }",
}
FRAMEWORK, BORDA = "regra de negócio usa web, banco ou framework", "regra de negócio usa uma borda"


def metodo(corpo, parametros=""):
    return "class Ruim { int m(%s) {\n%s\nreturn 0; } }" % (parametros, corpo)


# nome do caso: (classes a mais, trava que reprova, texto que tem que aparecer)
PLANTADAS = {
    "domínio usa banco": ({"br.x.pedido.Ruim": "class Ruim { java.sql.Connection c; }"}, "Arquitetura", FRAMEWORK),
    "domínio é entidade JPA": ({"br.x.pedido.Ruim": "@jakarta.persistence.Entity class Ruim { }"}, "Arquitetura", FRAMEWORK),
    "domínio usa web": ({"br.x.pedido.Ruim": "class Ruim { org.springframework.web.client.RestClient r; }"}, "Arquitetura", FRAMEWORK),
    "domínio usa web do próprio Java": ({"br.x.pedido.Ruim": "class Ruim { java.net.http.HttpClient h; }"}, "Arquitetura", FRAMEWORK),
    "domínio é bean do framework": ({"br.x.pedido.Ruim": "@org.springframework.stereotype.Service class Ruim { }"}, "Arquitetura", FRAMEWORK),
    "pacote novo já nasce cobrado": ({"br.x.qualquernome.Ruim": "class Ruim { java.sql.Connection c; }"}, "Arquitetura", FRAMEWORK),
    "classe solta na raiz não é borda": ({"br.x.Ruim": "class Ruim { java.sql.Connection c; }"}, "Arquitetura", FRAMEWORK),
    "Application fora da raiz não é borda": ({"br.x.pedido.RuimApplication": "class RuimApplication { java.sql.Connection c; }"}, "Arquitetura", FRAMEWORK),
    "classe interna segue a de fora": ({"br.x.pedido.Ruim": "class Ruim { static class Dentro { java.sql.Connection c; } }"}, "Arquitetura", FRAMEWORK),
    "domínio usa a borda": ({"br.x.pedido.Ruim": "class Ruim { br.x.web.Tela t; }"}, "Arquitetura", BORDA),
    "domínio usa a entrada": ({"br.x.pedido.Ruim": "class Ruim { br.x.LojaApplication a; }"}, "Arquitetura", BORDA),
    "círculo entre pacotes": ({"br.x.cliente.Um": "public class Um { br.x.estoque.Dois d; }", "br.x.estoque.Dois": "public class Dois { br.x.cliente.Um u; }"},
                              "Arquitetura", "pacotes em círculo"),
    "injeção no atributo": ({"br.x.web.Ruim": "class Ruim { @org.springframework.beans.factory.annotation.Autowired Tela t; }"}, "Arquitetura", "(atributo)"),
    "injeção no método": ({"br.x.web.Ruim": "class Ruim { @org.springframework.beans.factory.annotation.Autowired void poe(Tela t) { } }"}, "Arquitetura", "(método"),
    "exceção genérica": ({"br.x.web.Ruim": metodo('if (true) { throw new RuntimeException("x"); }')}, "Arquitetura", "exceção genérica"),
    "caminhos demais": ({"br.x.pedido.Ruim": metodo("if (a > 0) { a--; }\n" * 10, "int a")}, "Complexidade", "Ruim.java:"),
    "aviso calado não cala": ({"br.x.pedido.Ruim": '@SuppressWarnings("all") ' + metodo("if (a > 0) { a--; }\n" * 10, "int a")}, "Complexidade", "Ruim.java:"),
    "método comprido": ({"br.x.pedido.Ruim": metodo("a++;\n" * 30, "int a")}, "Complexidade", "Ruim.java:"),
    "parâmetros demais": ({"br.x.pedido.Ruim": metodo("", "int a, int b, int c, int d, int e")}, "Complexidade", "Ruim.java:"),
    "aninhamento demais": ({"br.x.pedido.Ruim": metodo("if (a > 0) { if (a > 1) { if (a > 2) { if (a > 3) { if (a > 4) { a++; } } } } }", "int a")}, "Complexidade", "Ruim.java:"),
    "arquivo comprido": ({"br.x.pedido.Ruim": "class Ruim {\n" + "int a%d;\n" * 300 % tuple(range(300)) + "}"}, "Complexidade", "Ruim.java:"),
}


def escrever(pasta, classes):
    arquivos = []
    for nome, corpo in classes.items():
        a = pasta / (nome.replace(".", "/") + ".java")
        a.parent.mkdir(parents=True, exist_ok=True)
        a.write_text("package %s;\n%s\n" % (nome.rpartition(".")[0], corpo), encoding="utf-8")
        arquivos.append(str(a))
    return arquivos


def rodar(*comando, pasta):
    r = subprocess.run(comando, cwd=pasta, capture_output=True, text=True, encoding="utf-8", env=LEVE)
    if r.returncode:
        raise AssertionError("%s saiu com %d\n%s%s" % (comando[0], r.returncode, r.stdout, r.stderr))


def julgar(classes):
    """Compila, roda o java.sh e devolve o que cada trava do conferir.py disse."""
    with tempfile.TemporaryDirectory() as t:
        raiz = Path(t) / "projeto"
        fontes = escrever(raiz / "src/main/java", classes)
        libs = escrever(Path(t) / "libs", BIBLIOTECAS)
        rodar("javac", "-d", str(Path(t) / "libs-prontas"), *libs, pasta=t)
        rodar("javac", "-cp", str(Path(t) / "libs-prontas"), "-d", "target/classes", *fontes, pasta=raiz)
        rodar("bash", str(ESTEIRA / "java.sh"), pasta=raiz)
        p = c.Projeto(raiz)
        return {"Arquitetura": c.arquitetura(p), "Complexidade": c.complexidade(p)}


class JuizDeJava(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.em_ordem = julgar(BASE)     # sozinho primeiro: é ele que baixa as ferramentas
        with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as fila:
            cls.plantadas = dict(zip(PLANTADAS, fila.map(lambda caso: julgar({**BASE, **caso[0]}), PLANTADAS.values())))

    def test_projeto_em_ordem_passa(self):
        for trava, (estado, detalhe) in self.em_ordem.items():
            self.assertEqual(estado, c.OK, "%s: %s" % (trava, detalhe))

    def test_cada_violacao_plantada_reprova(self):
        for nome, (_, trava, texto) in PLANTADAS.items():
            with self.subTest(nome):
                estado, detalhe = self.plantadas[nome][trava]
                self.assertEqual(estado, c.FALHOU, detalhe)
                self.assertIn(texto, detalhe)
                outra = {"Arquitetura": "Complexidade", "Complexidade": "Arquitetura"}[trava]
                self.assertEqual(self.plantadas[nome][outra][0], c.OK, self.plantadas[nome][outra][1])


if __name__ == "__main__":
    unittest.main()
