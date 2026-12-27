package app

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// Com defeito no código, o teste tem que falhar, e não ficar esperando.
const prazoTeste = 5 * time.Second

// ambiente faz o papel das variáveis de ambiente.
func ambiente(valores map[string]string) func(string) string {
	return func(nome string) string { return valores[nome] }
}

func TestRN01SobeRespondeEPara(t *testing.T) {
	ctx, parar := context.WithTimeout(t.Context(), prazoTeste)
	defer parar()
	registro, escrita := io.Pipe()
	saida := make(chan int, 1)
	go func() {
		saida <- Principal(ctx, ambiente(map[string]string{"ENDERECO": "127.0.0.1:0"}), escrita)
		_ = escrita.Close() // o Close de um pipe nunca falha
	}()

	leitor := bufio.NewReader(registro)
	linha, err := leitor.ReadBytes('\n')
	if err != nil {
		t.Fatal(err)
	}
	var aviso struct{ Endereco string }
	if err := json.Unmarshal(linha, &aviso); err != nil {
		t.Fatal(err)
	}
	// Alguém tem que continuar lendo, senão o programa trava na próxima linha do registro.
	go func() { _, _ = io.Copy(io.Discard, leitor) }()
	pedido, err := http.NewRequestWithContext(ctx, http.MethodGet, "http://"+aviso.Endereco+"/saude", http.NoBody)
	if err != nil {
		t.Fatal(err)
	}
	resposta, err := http.DefaultClient.Do(pedido)
	if err != nil {
		t.Fatal(err)
	}
	corpo, err := io.ReadAll(resposta.Body)
	if err := errors.Join(err, resposta.Body.Close()); err != nil {
		t.Fatal(err)
	}
	if resposta.StatusCode != http.StatusOK || strings.TrimSpace(string(corpo)) != `{"estado":"ok"}` {
		t.Errorf("resposta %d: %s", resposta.StatusCode, corpo)
	}

	parar()
	if codigo := <-saida; codigo != 0 {
		t.Errorf("saiu com %d", codigo)
	}
}

func TestEnderecoInvalidoSaiComErro(t *testing.T) {
	ctx, cancelar := context.WithTimeout(t.Context(), prazoTeste)
	defer cancelar()
	var registro strings.Builder
	if codigo := Principal(ctx, ambiente(map[string]string{"ENDERECO": "nada"}), &registro); codigo != 1 {
		t.Errorf("saiu com %d", codigo)
	}
	if !strings.Contains(registro.String(), "abrir a porta") {
		t.Errorf("registro sem o motivo: %s", registro.String())
	}
}

func TestEnderecoPadrao(t *testing.T) {
	for nome, caso := range map[string]struct{ valor, quer string }{
		"sem variável": {"", enderecoPadrao},
		"com variável": {"127.0.0.1:9", "127.0.0.1:9"},
	} {
		t.Run(nome, func(t *testing.T) {
			if veio := endereco(ambiente(map[string]string{"ENDERECO": caso.valor})); veio != caso.quer {
				t.Errorf("veio %q", veio)
			}
		})
	}
}

// semRede é uma conexão que caiu antes da resposta.
type semRede struct{ *httptest.ResponseRecorder }

func (semRede) Write([]byte) (int, error) { return 0, errors.New("caiu") }

func TestRespostaQueNaoChegaFicaNoRegistro(t *testing.T) {
	var registro strings.Builder
	log := slog.New(slog.NewTextHandler(&registro, nil))
	Rotas(log).ServeHTTP(semRede{httptest.NewRecorder()}, httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/saude", http.NoBody))
	if !strings.Contains(registro.String(), "caiu") {
		t.Errorf("registro: %s", registro.String())
	}
}
