#!/usr/bin/env bash
# Gera os relatórios da esteira de Go, em relatorios/. A CI e o ./conferir do projeto chamam este mesmo arquivo.
# Uso, na raiz do projeto: go.sh testes|analise|falhas|mutacao
set -euo pipefail
esteira=$(cd "$(dirname "$0")" && pwd)
# A ferramenta que já estiver na máquina na versão certa é usada; as outras o próprio Go baixa, compila e guarda.
GOLANGCI=2.16.0
GOTESTSUM=v1.13.0
COBERTURA=v1.6.0
GOVULNCHECK=v1.11.0
GREMLINS=v0.10.2
export GOWORK=off
r=relatorios
mkdir -p "$r"

golangci() {
  if [[ "$(golangci-lint version --short 2>/dev/null)" == "$GOLANGCI" ]]; then
    golangci-lint "$@"
  else
    go run "github.com/golangci/golangci-lint/v2/cmd/golangci-lint@v$GOLANGCI" "$@"
  fi
}

testes() {
  rm -f "$r"/testes.xml "$r"/cobertura.*
  # A lista explícita inclui pacotes sem testes e exclui módulos baixados no cache dentro do projeto.
  local pacotes
  pacotes=$(go list ./... | paste -sd, -)
  go run "gotest.tools/gotestsum@$GOTESTSUM" --format pkgname-and-test-fails --junitfile "$r/testes.xml" -- \
    -race -shuffle=on -count=1 -timeout 10m -covermode=atomic -coverpkg="$pacotes" -coverprofile="$r/cobertura.out" ./...
  go run "github.com/boumenot/gocover-cobertura@$COBERTURA" < "$r/cobertura.out" > "$r/cobertura.xml"
}

analise() {
  local ruim=0
  rm -f "$r"/analise.json "$r"/arquitetura.json
  go mod tidy -diff || ruim=1
  golangci run --config "$esteira/golangci.yml" --output.text.path stdout --output.json.path "$r/analise.json" ./... || ruim=1
  # O desenho do projeto é dele: quem importa quem fica em config/arquitetura.yml, que só uma pessoa muda.
  if [ -f config/arquitetura.yml ]; then
    golangci run --config config/arquitetura.yml --output.text.path stdout --output.json.path "$r/arquitetura.json" ./... || ruim=1
  fi
  return "$ruim"
}

falhas() {
  go run "golang.org/x/vuln/cmd/govulncheck@$GOVULNCHECK" -format json ./... > "$r/falhas.json"
}

mutacao() {
  rm -f "$r/mutacao.json"
  go run "github.com/go-gremlins/gremlins/cmd/gremlins@$GREMLINS" unleash --config "$esteira/gremlins.yml" \
    --workers "${MUTACAO_AO_MESMO_TEMPO:-0}" --output "$r/mutacao.json" .
}

case "${1:-}" in
  testes | analise | falhas | mutacao) "$1" ;;
  *) echo "uso: go.sh testes|analise|falhas|mutacao" >&2; exit 2 ;;
esac
