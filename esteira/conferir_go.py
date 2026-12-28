#!/usr/bin/env python3
"""Juiz da esteira para Go: lê os relatórios que o go.sh gerou em relatorios/ e diz se o projeto passou. Precisa do conferir.py na mesma pasta.

Fica fora do projeto julgado, numa versão fixa, como o de Java. Os limites são os mesmos do conferir.py.

Uso: conferir_go.py [pasta do projeto]     sai com 1 se alguma trava falhar
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from conferir import FALHOU, LINHAS, MUTACAO, NAO_SE_APLICA, OK, cruzar_regras, julgar, ler_xml

# Sistemas e arquiteturas que podem aparecer num //go:build. Outra marca tira o arquivo da compilação, e com isso da conta.
PLATAFORMAS = {"linux", "darwin", "windows", "freebsd", "unix", "amd64", "arm64", "cgo"}
ATALHOS = {
    r"\.(?:Skip|Skipf|SkipNow)\(|\btesting\.Short\(": "teste desligado ou condicional",
}
# Estes moram em comentário: a procura é no texto inteiro.
ATALHOS_EM_COMENTARIO = {
    r"//\s*nomutant\b": "código escondido da mutação",
    r"(?m)^//line\b|/\*line\b": "linha trocada nos relatórios",
}


def sem_comentarios(texto):
    """Tira comentário e texto entre aspas ou crases. Mantém o número das linhas."""
    vazio = lambda m: "\n" * m[0].count("\n")
    return re.sub(r'`[^`]*`|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|/\*.*?\*/|//[^\n]*', vazio, texto, flags=re.S)


class Projeto:
    def __init__(self, raiz):
        self.raiz, self.rel = Path(raiz), Path(raiz) / "relatorios"
        # O próprio Go ignora testdata e o que começa com _ ou ponto.
        todos = {a: a.read_text(encoding="utf-8", errors="replace") for a in self.procurar("*.go")}
        self.testes = {a: t for a, t in todos.items() if a.name.endswith("_test.go")}
        self.fontes = {a: t for a, t in todos.items() if a not in self.testes}
        # Arquivo com função de corpo não vazio: tem o que cobrir. Só tipos e constantes nem aparecem no relatório.
        self.com_codigo = {self.nome(a) for a, t in self.fontes.items()
                           if re.search(r"^func\b[^\n]*\{[ \t]*(?:\n\s*[^\s}]|[^\s}])", sem_comentarios(t), flags=re.M)}
        mod = self.raiz / "go.mod"
        m = re.search(r"^module\s+(\S+)", mod.read_text(encoding="utf-8"), flags=re.M) if mod.exists() else None
        self.modulo = m[1] if m else ""

    def procurar(self, padrao):
        """Arquivos do projeto, sem testdata, node_modules, relatórios e o que começa com _ ou ponto (o cache da CI, por exemplo)."""
        return [a for a in sorted(self.raiz.rglob(padrao))
                if not any(x in ("testdata", "node_modules", "relatorios") or x[0] in "_." for x in a.relative_to(self.raiz).parts)]

    def nome(self, arq):
        return arq.relative_to(self.raiz).as_posix()

    def json(self, nome):
        """O relatório, ou None se ele não existe ou está quebrado."""
        try:
            return json.loads((self.rel / nome).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None


def casos(p):
    raiz = ler_xml(p.rel / "testes.xml")
    return None if raiz is None else list(raiz.iter("testcase"))


def testes(p):
    todos = casos(p)
    if todos is None:
        return FALHOU, "falta o relatório relatorios/testes.xml"
    conta = lambda *marcas: sum(any(c.find(m) is not None for m in marcas) for c in todos)
    falharam, pulados = conta("failure", "error"), conta("skipped")
    return (OK if todos and not falharam and not pulados else FALHOU), "%d rodaram, %d falharam, %d pulados" % (len(todos), falharam, pulados)


def cobertura(p):
    if not p.com_codigo:
        return NAO_SE_APLICA, "ainda não há função com código"
    try:
        texto = (p.rel / "cobertura.out").read_text(encoding="utf-8")
    except OSError:
        return FALHOU, "falta o relatório relatorios/cobertura.out"
    # Com -coverpkg o mesmo trecho aparece uma vez por pacote testado: vale o melhor resultado.
    fontes = {f"{p.modulo}/{p.nome(a)}": p.nome(a) for a in p.fontes}
    trechos = {}
    for m in re.finditer(r"^(\S+):(\d+\.\d+,\d+\.\d+) (\d+) (\d+)$", texto, flags=re.M):
        arq = fontes.get(m[1])
        if arq is None:
            continue
        antes = trechos.get((arq, m[2]), (0, False))
        trechos[arq, m[2]] = (int(m[3]), antes[1] or int(m[4]) > 0)
    total, faltam = sum(n for n, _ in trechos.values()), Counter()
    for (arq, _), (n, rodou) in trechos.items():
        if not rodou:
            faltam[arq] += n
    nota = 100 * (total - sum(faltam.values())) / total if total else 0.0
    sumiram = sorted(p.com_codigo - {arq for arq, _ in trechos})
    print("Cobertura de linhas: %.1f%%" % nota)      # a CI do GitLab lê esta frase
    detalhe = "%.1f%% dos comandos (mínimo %.0f)" % (nota, LINHAS)
    if sumiram:
        detalhe += "; fora do relatório: " + ", ".join(sumiram)
    if nota < LINHAS:
        detalhe += "; mais comandos sem teste: " + ", ".join("%s (%d)" % x for x in faltam.most_common(5))
    return (OK if nota >= LINHAS and not sumiram else FALHOU), detalhe


def prazo(m):
    """10 * time.Second e parecidos: só um teste que esperasse o tempo passar perceberia. O PIT também não mexe em constante."""
    return m["type"] == "ARITHMETIC_BASE" and re.match(r"\*\s*time\.", m.get("original", "")[m["column"] - 1:])


def mutacao(p):
    if not p.com_codigo:
        return NAO_SE_APLICA, "ainda não há função com código"
    dados = p.json("mutacao.json")
    if dados is None:
        return FALHOU, "falta o relatório relatorios/mutacao.json"
    # NOT VIABLE nem compilou: não é defeito possível. Todo o resto entra, inclusive o que uma marca no código escondeu (SKIPPED).
    todas = [(m["status"], "%s:%s %s" % (arq["file_name"], m["line"], m["type"].lower().replace("_", " ")))
             for arq in dados.get("files") or [] for m in arq.get("mutations") or [] if m["status"] != "NOT VIABLE" and not prazo(m)]
    if not todas:
        return FALHOU, "nenhum defeito plantado, e há código"
    # Teste que trava também acusa o defeito, como no PIT. O gremlins já tentou de novo, sozinho, para não confundir com máquina lenta.
    vivas = [onde for estado, onde in todas if estado not in ("KILLED", "TIMED OUT", "RUN TIMED OUT")]
    nota = 100 * (len(todas) - len(vivas)) / len(todas)
    detalhe = "%.1f%% de %d defeitos plantados percebidos (mínimo %.0f)" % (nota, len(todas), MUTACAO)
    if nota < MUTACAO:
        detalhe += "; passaram sem ninguém notar: " + "; ".join(vivas)[:1500]
    return (OK if nota >= MUTACAO else FALHOU), detalhe


def achados(p, relatorio, *exigidos):
    """(lista de achados, None) ou (None, motivo) quando o relatório não prova que a análise rodou."""
    dados = p.json(relatorio)
    if dados is None:
        return None, "não rodou: falta relatorios/" + relatorio
    ligados = {l["Name"] for l in (dados.get("Report") or {}).get("Linters") or [] if l.get("Enabled")}
    if faltam := sorted(set(exigidos) - ligados):
        return None, "%s rodou sem %s" % (relatorio, ", ".join(faltam))
    return dados.get("Issues") or [], None


def analise(p):
    if not p.fontes:
        return NAO_SE_APLICA, "ainda não há código"
    lista, erro = achados(p, "analise.json", "errcheck", "gosec", "govet", "nolintlint", "staticcheck")
    if erro:
        return FALHOU, erro
    calados = sum(len(re.findall(r"//\s*nolint\b", t)) for t in {**p.fontes, **p.testes}.values())
    if lista:
        return FALHOU, "%d achados: " % len(lista) + ", ".join("%d de %s" % (n, l) for l, n in Counter(i["FromLinter"] for i in lista).most_common())
    return OK, "sem achado" + (", com %d avisos calados por escrito: a revisão confere o motivo" % calados if calados else "")


def arquitetura(p):
    if not p.fontes:
        return NAO_SE_APLICA, "ainda não há código"
    if not (p.raiz / "config/arquitetura.yml").exists():
        return FALHOU, "falta config/arquitetura.yml: que pacote pode usar qual"
    lista, erro = achados(p, "arquitetura.json", "depguard")
    if erro:
        return FALHOU, erro
    if lista:
        return FALHOU, "; ".join("%s:%s %s" % (i["Pos"]["Filename"], i["Pos"]["Line"], i["Text"]) for i in lista[:5])
    return OK, "nenhum pacote usa o que não pode"


def atalhos(p):
    ruins = []
    for arq, texto in {**p.fontes, **p.testes}.items():
        limpo = sem_comentarios(texto)
        for onde, regras in ((limpo, ATALHOS), (texto, ATALHOS_EM_COMENTARIO)):
            ruins += ["%s:%d %s" % (p.nome(arq), onde[:m.start()].count("\n") + 1, motivo) for regra, motivo in regras.items() for m in re.finditer(regra, onde)]
        for m in re.finditer(r"^//go:build (.+)$|^// \+build (.+)$", texto, flags=re.M):
            if marcas := sorted(set(re.findall(r"[\w.]+", m[1] or m[2])) - PLATAFORMAS):
                ruins.append("%s:%d arquivo fora da compilação normal (%s)" % (p.nome(arq), texto[:m.start()].count("\n") + 1, ", ".join(marcas)))
    ruins += ["%s: outro módulo dentro do projeto fica fora da conta" % p.nome(a) for a in p.procurar("go.mod") if a.parent != p.raiz]
    return (FALHOU, "; ".join(ruins[:15])) if ruins else (OK, "nenhum teste desligado nem código escondido")


def regras(p):
    """O número da regra vem do nome do teste que rodou: t.Run("RN-01 pedido sem item é recusado", ...) ou func TestRN01PedidoSemItem."""
    if not p.com_codigo:
        return NAO_SE_APLICA, "ainda não há função com código"
    return cruzar_regras(p.raiz, {"RN-" + n for c in casos(p) or [] for n in re.findall(r"RN[-_]?(\d+)", c.get("name") or "")})


def tela(p):
    """Página HTML servida pelo Go precisa de um teste que a abra num navegador. Tela em TypeScript ainda não é julgada aqui."""
    de_fora = [a.parent for a in p.procurar("package.json")]
    paginas = [a for a in p.procurar("*.html") if not any(d in a.parents for d in de_fora)]
    aviso = "; ATENÇÃO: há tela com package.json, que esta esteira não julga" if de_fora else ""
    if not paginas:
        return NAO_SE_APLICA, "o Go não serve página própria" + aviso
    rodaram = sum((c.get("name") or "").startswith("TestE2E") for c in casos(p) or [])
    return (OK if rodaram else FALHOU), "%d testes no navegador para %d páginas" % (rodaram, len(paginas)) + ("" if rodaram else ": crie um TestE2E...") + aviso


def dependencias(p):
    """Falha conhecida que o código do projeto alcança, em dependência ou na biblioteca padrão. Sem correção publicada, só avisa."""
    try:
        texto = (p.rel / "falhas.json").read_text(encoding="utf-8")
        leitor, i, mensagens = json.JSONDecoder(), 0, []
        while (i := len(texto) - len(texto[i:].lstrip())) < len(texto):      # são vários JSON, um depois do outro
            m, i = leitor.raw_decode(texto, i)
            mensagens.append(m)
    except (OSError, ValueError):
        return FALHOU, "falta o relatório relatorios/falhas.json, ou ele está quebrado"
    olhados = next((len(m["SBOM"].get("modules") or []) for m in mensagens if "SBOM" in m), 0)
    if not olhados or not any((m.get("config") or {}).get("scan_level") == "symbol" for m in mensagens):
        return FALHOU, "o govulncheck não olhou o código do projeto"
    com, sem = {}, {}
    for m in mensagens:
        f = m.get("finding")
        if f and f["trace"][0].get("function"):      # sem função, o módulo tem a falha, mas o projeto não passa por ela
            (com if f.get("fixed_version") else sem)[f["osv"]] = "%s em %s%s" % (f["osv"], f["trace"][0]["module"], " (corrigida na %s)" % f["fixed_version"] if f.get("fixed_version") else "")
    aviso = "; sem correção publicada: " + ", ".join(sem.values()) if sem else ""
    return (FALHOU, "atualize: " + ", ".join(com.values()) + aviso) if com else (OK, "%d módulos olhados, nenhuma falha alcançada que já tenha correção" % olhados + aviso)


TRAVAS = (("Testes", testes), ("Cobertura", cobertura), ("Mutação", mutacao), ("Análise do código", analise), ("Arquitetura", arquitetura),
          ("Atalhos", atalhos), ("Regras de negócio", regras), ("Tela", tela), ("Dependências", dependencias))


if __name__ == "__main__":
    sys.exit(julgar(Projeto(*(sys.argv[1:2] or ["."])), TRAVAS))
