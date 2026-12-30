#!/usr/bin/env bash
# Gera os relatórios do juiz de Java, em target/juiz/: arquitetura e complexidade. A CI e o ./conferir do projeto chamam este mesmo arquivo.
# Uso, na raiz do projeto já compilado: java.sh
# Não passa pelo Maven de propósito: o pom.xml, a pasta .mvn e o cache do projeto não têm como mudar o que roda aqui.
set -euo pipefail
esteira=$(cd "$(dirname "$0")" && pwd)
ARCHUNIT=1.5.1
SLF4J=2.0.19
CHECKSTYLE=14.5.0
jars="${XDG_CACHE_HOME:-$HOME/.cache}/esteira/jars"
r=target/juiz
mkdir -p "$jars"

# Baixa uma vez e confere a soma sempre, para um arquivo trocado no caminho ou no cache não virar o juiz.
baixar() {
  local url=$1 soma=$2 destino="$jars/${1##*/}"
  if ! echo "$soma  $destino" | sha256sum --check --status > /dev/null 2>&1; then
    curl -fsSL --retry 3 "$url" -o "$destino.parcial"
    echo "$soma  $destino.parcial" | sha256sum --check --quiet
    mv "$destino.parcial" "$destino"
  fi
}

central=https://repo1.maven.org/maven2
baixar "$central/com/tngtech/archunit/archunit/$ARCHUNIT/archunit-$ARCHUNIT.jar" a4dbfc51c90005ad6ac9967672a7efb43aa6928287a57238b28e60e0a75c5c6f
baixar "$central/org/slf4j/slf4j-api/$SLF4J/slf4j-api-$SLF4J.jar" e91ff6d720609e7a194ffe758c3ed5c84e798617ae07b0a0f6a4fe229741b4bb
baixar "https://github.com/checkstyle/checkstyle/releases/download/checkstyle-$CHECKSTYLE/checkstyle-$CHECKSTYLE-all.jar" 7c0244e749b5265b0ee0c5af17b9eedfe89cb67224b7b25403953d0fa98f2b01

rm -rf "$r"
mkdir -p "$r"
java -cp "$jars/archunit-$ARCHUNIT.jar:$jars/slf4j-api-$SLF4J.jar" "$esteira/Arquitetura.java" target/classes "$r/arquitetura.xml"
# A pasta src inteira: código posto fora de src/main/java também conta.
java -jar "$jars/checkstyle-$CHECKSTYLE-all.jar" -c "$esteira/complexidade.xml" -f xml -o "$r/complexidade.xml" src
