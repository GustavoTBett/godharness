#!/usr/bin/env python3
"""Juiz da esteira: lê os relatórios que o Maven gerou e diz se o projeto passou. Só usa a biblioteca padrão do Python.

Fica fora do projeto julgado, numa versão fixa. Quem escreve o código pode mudar o pom.xml, mas não os limites daqui: baixar um
mínimo ou desligar uma ferramenta no pom.xml não muda o resultado, porque a conta é refeita a partir dos relatórios.

Uso: conferir.py [pasta do projeto]     sai com 1 se alguma trava falhar
"""
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

LINHAS, DESVIOS, MUTACAO = 90.0, 85.0, 90.0     # % mínimos
GRAVE = 7.0                                     # nota CVSS a partir da qual uma dependência vulnerável barra
# O que pode ficar de fora da conta. Todo o resto do código entra.
FORA_COBERTURA = re.compile(r"\w*Application$")
FORA_MUTACAO = re.compile(r"\w*Application$|(?:.*[./*])?config\.\*+$")
FORA_TESTES_MUTACAO = re.compile(r"^[\w.*]*(?:IntegrationTest|RepositoryTest|E2ETest|ArquiteturaTest)$")
# Jeitos de calar uma ferramenta sem consertar o problema.
ATALHOS = {
    r"@Disabled|@Ignore\b|@EnabledIf|@DisabledIf|\bassumeTrue\(|\bassumeFalse\(|\bassumeThat\(|\bAssumptions\.": "teste desligado ou condicional",
    r"\bNOPMD\b|\bCPD-OFF\b|CHECKSTYLE[:.]OFF|@SuppressWarnings\(\s*\"(?:PMD|CPD|checkstyle)": "aviso de qualidade calado",
    r"@DoNotMutate|@(?:\w+\.)*\w*Generated\b": "código escondido da cobertura ou da mutação",
}
ATALHOS_POM = {
    r"<(?:skipTests|skipITs|maven\.test\.skip|jacoco\.skip|checkstyle\.skip|cpd\.skip|pmd\.skip|spotbugs\.skip|skipPitest)>\s*true": "ferramenta desligada",
    r"<(?:testFailureIgnore|maven\.test\.failure\.ignore)>\s*true": "falha de teste ignorada",
    r"<(?:groups|excludedGroups|excludedMethods|avoidCallsTo|mutators|features)>": "parte dos testes ou da mutação deixada de fora",
}
OK, FALHOU, NAO_SE_APLICA = "aprovado", "FALHOU", "não se aplica"


def ler_xml(arq):
    """Raiz do XML sem os nomes com {namespace}, ou None se o relatório não existe ou está quebrado."""
    try:
        raiz = ET.parse(arq).getroot()
    except (OSError, ET.ParseError):
        return None
    for e in raiz.iter():
        e.tag = e.tag.split("}")[-1]
    return raiz


def sem_comentarios(texto):
    """Tira comentário e texto entre aspas, para não acusar palavra que só aparece numa frase. Mantém o número das linhas."""
    vazio = lambda m: "\n" * m[0].count("\n")
    return re.sub(r'"""(?:\\.|[^\\])*?"""|"(?:\\.|[^"\\\n])*"|/\*.*?\*/|//[^\n]*', vazio, texto, flags=re.S)


class Projeto:
    def __init__(self, raiz):
        self.raiz, self.alvo = Path(raiz), Path(raiz) / "target"
        ler = lambda pasta: {a: a.read_text(encoding="utf-8", errors="replace") for a in sorted((self.raiz / pasta).rglob("*.java"))}
        self.fontes, self.testes = ler("src/main/java"), ler("src/test/java")
        pom = self.raiz / "pom.xml"
        self.pom = pom.read_text(encoding="utf-8") if pom.exists() else ""
        # Classe ou enum com corpo de verdade. Interface, anotação e record sem método não têm o que cobrir, e o JaCoCo nem lista.
        self.classes = {a.stem for a, t in self.fontes.items() if not FORA_COBERTURA.match(a.stem)
                        and re.search(r"\b(?:class|enum)\s+%s\b" % re.escape(a.stem), sem_comentarios(t)) and re.search(r"\)\s*(?:throws [\w., ]+)?\{", sem_comentarios(t))}

    def nome(self, arq):
        return str(arq.relative_to(self.raiz))


def testes(p):
    suites = [s for pasta in ("surefire-reports", "failsafe-reports") for a in (p.alvo / pasta).glob("TEST-*.xml") if (s := ler_xml(a)) is not None]
    soma = Counter()
    for s in suites:
        for campo in ("tests", "failures", "errors", "skipped"):
            soma[campo] += int(s.get(campo) or 0)
    detalhe = "%(tests)d rodaram, %(failures)d falharam, %(errors)d deram erro, %(skipped)d pulados" % {k: soma[k] for k in ("tests", "failures", "errors", "skipped")}
    return (OK if soma["tests"] and not (soma["failures"] or soma["errors"] or soma["skipped"]) else FALHOU), detalhe


def cobertura(p):
    if not p.classes:
        return NAO_SE_APLICA, "ainda não há classe com código"
    try:
        with open(p.alvo / "site/jacoco/jacoco.csv", encoding="utf-8") as f:
            linhas = list(csv.DictReader(f))
    except OSError:
        return FALHOU, "falta o relatório target/site/jacoco/jacoco.csv"
    conta = lambda c: (sum(int(l[c + "_COVERED"]) for l in linhas), sum(int(l[c + "_COVERED"]) + int(l[c + "_MISSED"]) for l in linhas))
    porcento = lambda c: 100 * conta(c)[0] / conta(c)[1] if conta(c)[1] else 100.0
    lin, des = porcento("LINE"), porcento("BRANCH")
    vistas = {l["CLASS"].split(".")[0] for l in linhas}
    sumiram = sorted(p.classes - vistas)
    print("Cobertura de linhas: %.1f%%" % lin)      # a CI do GitLab lê esta frase
    detalhe = "linhas %.1f%% (mínimo %.0f), desvios %.1f%% (mínimo %.0f)" % (lin, LINHAS, des, DESVIOS)
    if sumiram:
        detalhe += "; fora do relatório: " + ", ".join(sumiram)
    piores = sorted((l for l in linhas if int(l["LINE_MISSED"])), key=lambda l: -int(l["LINE_MISSED"]))[:5]
    passou = lin >= LINHAS and des >= DESVIOS and not sumiram
    if not passou and piores:
        detalhe += "; mais linhas sem teste: " + ", ".join("%s (%s)" % (l["CLASS"], l["LINE_MISSED"]) for l in piores)
    return (OK if passou else FALHOU), detalhe


def sem_mutacao(relatorio):
    """Resultado quando falta o relatório. Só o geral.yml dispensa a medida, com a mesma regra que cria o job; sem isso, reprova."""
    if os.environ.get("MUTACAO") == "dispensada":
        return NAO_SE_APLICA, "não medida: só roda em MR que muda mais que .md"
    return FALHOU, "falta o relatório " + relatorio


def mutacao(p):
    if not p.classes:
        return NAO_SE_APLICA, "ainda não há classe com código"
    raiz = ler_xml(p.alvo / "pit-reports/mutations.xml")
    if raiz is None:
        return sem_mutacao("target/pit-reports/mutations.xml")
    todas = [(m.get("detected") == "true", m.findtext("mutatedClass", ""), m.findtext("lineNumber", ""), m.findtext("description", "")) for m in raiz.iter("mutation")]
    if not todas:
        return FALHOU, "nenhuma mutação gerada, e há código: confira targetClasses no pom.xml"
    nota = 100 * sum(t[0] for t in todas) / len(todas)
    detalhe = "%.1f%% de %d mutações pegas (mínimo %.0f)" % (nota, len(todas), MUTACAO)
    if nota < MUTACAO:
        detalhe += "; passaram sem ninguém notar: " + "; ".join("%s:%s %s" % (c.split(".")[-1], l, d) for ok, c, l, d in todas if not ok)[:1500]
    return (OK if nota >= MUTACAO else FALHOU), detalhe


def analise(p):
    """Checkstyle, duplicação e SpotBugs já derrubam o Maven. Aqui se confere que eles rodaram mesmo."""
    if not p.fontes:
        return NAO_SE_APLICA, "ainda não há código"
    faltam, achados = [], []
    for arq, marca, nome in (("checkstyle-result.xml", "error", "checkstyle"), ("cpd.xml", "duplication", "trecho duplicado"), ("spotbugsXml.xml", "BugInstance", "spotbugs")):
        raiz = ler_xml(p.alvo / arq)
        if raiz is None:
            faltam.append("target/" + arq)
        elif n := len(list(raiz.iter(marca))):
            achados.append("%d de %s" % (n, nome))
    if faltam or achados:
        return FALHOU, "; ".join((["não rodou: " + ", ".join(faltam)] if faltam else []) + (["achados: " + ", ".join(achados)] if achados else []))
    return OK, "checkstyle, duplicação e SpotBugs sem achado"


def do_juiz(p, relatorio, esperados, ler):
    """Lê um relatório do java.sh. ler devolve o que foi olhado e o que foi achado. Relatório que falta e arquivo que ele não olhou reprovam."""
    if not p.fontes:
        return NAO_SE_APLICA, "ainda não há código"
    raiz = ler_xml(p.alvo / "juiz" / relatorio)
    if raiz is None:
        return FALHOU, "falta o relatório target/juiz/%s: o ./conferir do projeto precisa chamar o java.sh" % relatorio
    olhados, achados = ler(raiz)
    faltam = sorted(esperados - olhados)
    problemas = (["não olhou: " + ", ".join(faltam[:10])] if faltam else []) + (["%d achados: %s" % (len(achados), "; ".join(achados[:15]))] if achados else [])
    return (FALHOU, "; ".join(problemas)) if problemas else (OK, "%d olhados, nenhum fora das regras do juiz" % len(olhados))


def arquitetura(p):
    """As regras comuns de Arquitetura.java. Elas rodam fora do projeto: apagar ou afrouxar o ArquiteturaTest de lá não muda nada aqui."""
    classes = {".".join(a.relative_to(p.raiz / "src/main/java").with_suffix("").parts) for a in p.fontes if a.stem not in ("package-info", "module-info")}
    return do_juiz(p, "arquitetura.xml", classes, lambda raiz: (
        {c.get("nome") for c in raiz.iter("classe")}, ["%s: %s" % (v.get("regra"), v.get("texto")) for v in raiz.iter("violacao")]))


def complexidade(p):
    """Tamanho e complexidade com os limites de complexidade.xml, e não com os do checkstyle.xml do projeto."""
    # O Checkstyle escreve o caminho inteiro da máquina; aqui interessa só de src/ em diante.
    curto = lambda f: "src/" + f.get("name", "").replace("\\", "/").rsplit("/src/", 1)[-1]
    return do_juiz(p, "complexidade.xml", {p.nome(a) for a in [*p.fontes, *p.testes]}, lambda raiz: (
        {curto(f) for f in raiz.iter("file")}, ["%s:%s %s" % (curto(f), e.get("line"), e.get("message")) for f in raiz.iter("file") for e in f.iter("error")]))


def atalhos(p):
    achados = []
    for arq, texto in {**p.fontes, **p.testes}.items():
        limpo = sem_comentarios(texto)
        for regra, motivo in ATALHOS.items():
            # Comentário de desligar ferramenta (NOPMD) só existe dentro de comentário: procura no texto inteiro.
            onde = texto if "NOPMD" in regra else limpo
            achados += ["%s:%d %s" % (p.nome(arq), onde[:m.start()].count("\n") + 1, motivo) for m in re.finditer(regra, onde)]
        for m in re.finditer(r"@SuppressFBWarnings\b(\s*\([^)]*\))?", texto):
            if "justification" not in (m[1] or ""):
                achados.append("%s:%d @SuppressFBWarnings sem justification" % (p.nome(arq), texto[:m.start()].count("\n") + 1))
    pom = re.sub(r"<!--.*?-->", "", p.pom, flags=re.S)
    achados += ["pom.xml: %s (%s)" % (motivo, m[0].strip()) for regra, motivo in ATALHOS_POM.items() for m in re.finditer(regra, pom)]
    achados += ["pom.xml: %s fora da conta" % x for x in exclusoes_indevidas(pom)]
    return (FALHOU, "; ".join(achados[:15])) if achados else (OK, "nenhum teste desligado nem ferramenta calada")


def exclusoes_indevidas(pom):
    """Exclusões do JaCoCo e do PIT que não estão na lista curta do que pode ficar de fora."""
    ruins = []
    for plugin in re.findall(r"<plugin>.*?</plugin>", pom, flags=re.S):
        if "jacoco-maven-plugin" in plugin:
            for x in re.findall(r"<exclude>\s*([^<]+?)\s*</exclude>", plugin):
                if not FORA_COBERTURA.search(re.sub(r"\.class$", "", x).replace("/", ".").split(".")[-1]):
                    ruins.append("cobertura: " + x)
        elif "pitest-maven" in plugin:
            for bloco, permitido in (("excludedClasses", FORA_MUTACAO), ("excludedTestClasses", FORA_TESTES_MUTACAO)):
                for corpo in re.findall(r"<%s>(.*?)</%s>" % (bloco, bloco), plugin, flags=re.S):
                    ruins += ["mutação: " + x for x in re.findall(r"<param>\s*([^<]+?)\s*</param>", corpo)
                              if not (permitido.search(x) if bloco == "excludedClasses" else permitido.match(x))]
    return ruins


def regras(p):
    """Cada regra de docs/REGRAS.md marcada como coberta tem um teste que cita o número dela, e vice-versa."""
    if not p.classes:
        return NAO_SE_APLICA, "ainda não há classe com código"
    return cruzar_regras(p.raiz, {rn for t in p.testes.values() for nome in re.findall(r"@(?:DisplayName|ParameterizedTest)\s*\(([^)]*)\)", t) for rn in re.findall(r"RN-\d+", nome)})


def cruzar_regras(raiz, citadas):
    """Compara a tabela de docs/REGRAS.md com os números citados nos testes. Serve para qualquer linguagem."""
    arq = raiz / "docs/REGRAS.md"
    if not arq.exists():
        return FALHOU, "falta docs/REGRAS.md: a tabela das regras de negócio com o estado de cada uma"
    tabela, problemas = {}, []
    for linha in arq.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\|\s*(RN-\d+)\s*\|", linha):
            estado = next((c.strip().lower() for c in linha.strip("| ").split("|")[1:] if c.strip().lower() in ("coberta", "pendente")), None)
            if m[1] in tabela:
                problemas.append(m[1] + " aparece duas vezes")
            tabela[m[1]] = estado
            if estado is None:
                problemas.append(m[1] + " não diz se está coberta ou pendente")
    problemas += [rn + " está coberta na tabela, mas nenhum teste a cita" for rn, e in tabela.items() if e == "coberta" and rn not in citadas]
    problemas += [rn + " tem teste, mas está pendente na tabela" for rn, e in tabela.items() if e == "pendente" and rn in citadas]
    problemas += [rn + " é citada num teste, mas não está na tabela" for rn in sorted(citadas - set(tabela))]
    if problemas:
        return FALHOU, "; ".join(problemas)
    return (OK if tabela else FALHOU), "%d regras cobertas, %d pendentes" % (sum(e == "coberta" for e in tabela.values()), sum(e == "pendente" for e in tabela.values()))


def tela(p):
    """Projeto com tela precisa de um teste que abra a tela num navegador."""
    paginas = [a for pasta in ("src/main/resources/templates", "src/main/resources/static") for a in (p.raiz / pasta).rglob("*.html")]
    if not paginas:
        return NAO_SE_APLICA, "o projeto não tem tela"
    rodaram = sum(int(s.get("tests") or 0) for pasta in ("surefire-reports", "failsafe-reports") for a in (p.alvo / pasta).glob("TEST-*E2ETest.xml") if (s := ler_xml(a)) is not None)
    return (OK if rodaram else FALHOU), "%d testes no navegador para %d páginas" % (rodaram, len(paginas)) + ("" if rodaram else ": crie um *E2ETest")


def dependencias(p):
    """Dependência com falha grave conhecida que já tem versão corrigida. Sem correção publicada, só avisa: não há o que fazer no código."""
    try:
        dados = json.loads((p.raiz / "osv.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return FALHOU, "falta o relatório osv.json"
    # O osv-scanner só avisa quando não consegue ler a lista: sem esta conta, "não olhou nada" viraria "nada encontrado".
    olhadas = sum(len(r.get("packages") or []) for r in dados.get("results") or [])
    try:
        esperadas = len(json.loads((p.alvo / "bom.json").read_text(encoding="utf-8")).get("components") or [])
    except (OSError, ValueError):
        return FALHOU, "falta target/bom.json, a lista de dependências que o Maven resolveu"
    if olhadas < esperadas:
        return FALHOU, "só %d das %d dependências foram olhadas" % (olhadas, esperadas)
    graves, sem_conserto = {}, {}
    for r in dados.get("results") or []:
        for pac in r.get("packages") or []:
            for g in pac.get("groups") or []:
                try:
                    nota = float(g.get("max_severity") or 0)
                except ValueError:
                    nota = 10.0                 # nota ilegível conta como grave
                if nota < GRAVE:
                    continue
                falhas = [v for v in pac.get("vulnerabilities") or [] if v.get("id") in (g.get("ids") or [])]
                tem = any("fixed" in e for v in falhas for a in v.get("affected") or [] for x in a.get("ranges") or [] for e in x.get("events") or [])
                nome = "%s %s" % (pac["package"]["name"], pac["package"]["version"])
                (graves if tem else sem_conserto).setdefault(nome, []).append((nota, (g.get("ids") or ["?"])[0]))
    lista = lambda d: ", ".join("%s (%d, a pior %s nota %.1f)" % (n, len(f), max(f)[1], max(f)[0]) for n, f in sorted(d.items(), key=lambda x: -max(x[1])[0]))
    aviso = "; sem correção publicada: " + lista(sem_conserto) if sem_conserto else ""
    return (FALHOU, "atualize: " + lista(graves) + aviso) if graves else (OK, "%d olhadas, nenhuma com falha grave que já tenha correção" % olhadas + aviso)


TRAVAS = (("Testes", testes), ("Cobertura", cobertura), ("Mutação", mutacao), ("Análise do código", analise),
          ("Arquitetura", arquitetura), ("Complexidade", complexidade), ("Atalhos", atalhos),
          ("Regras de negócio", regras), ("Tela", tela), ("Dependências", dependencias))


def main(raiz="."):
    return julgar(Projeto(raiz), TRAVAS)


def julgar(p, travas):
    resultado = [(nome, *trava(p)) for nome, trava in travas]
    print()
    for nome, estado, detalhe in resultado:
        print("%-18s %-14s %s" % (nome, estado, detalhe))
    falhas = [nome for nome, estado, _ in resultado if estado == FALHOU]
    print("\n" + ("NÃO PASSOU: " + ", ".join(falhas) if falhas else "PASSOU"))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
