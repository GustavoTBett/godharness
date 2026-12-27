// Package app junta as peças: lê a configuração, abre a porta e encerra sem cortar pedido pela metade.
package app

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os/signal"
	"syscall"
	"time"

	"exemplo.com.br/app/internal/saude"
)

const (
	enderecoPadrao = "127.0.0.1:8080"
	prazoCabecalho = 5 * time.Second
	prazoParar     = 10 * time.Second
)

// Principal roda até receber o sinal de parar e devolve o código de saída do processo.
func Principal(ctx context.Context, ambiente func(string) string, registro io.Writer) int {
	ctx, parar := signal.NotifyContext(ctx, syscall.SIGINT, syscall.SIGTERM)
	defer parar()
	log := slog.New(slog.NewJSONHandler(registro, nil))
	if err := servir(ctx, endereco(ambiente), log); err != nil {
		log.ErrorContext(ctx, "parou com erro", "erro", err)
		return 1
	}
	return 0
}

func endereco(ambiente func(string) string) string {
	if e := ambiente("ENDERECO"); e != "" {
		return e
	}
	return enderecoPadrao
}

func servir(ctx context.Context, endereco string, log *slog.Logger) error {
	porta, err := new(net.ListenConfig).Listen(ctx, "tcp", endereco)
	if err != nil {
		return fmt.Errorf("abrir a porta: %w", err)
	}
	log.InfoContext(ctx, "atendendo", "endereco", porta.Addr().String())
	servidor := &http.Server{Handler: Rotas(log), ReadHeaderTimeout: prazoCabecalho}
	parou := make(chan error, 1)
	// AfterFunc roda quando chega o sinal: para de aceitar pedido novo e espera os que estão no meio.
	desistir := context.AfterFunc(ctx, func() {
		prazo, cancelar := context.WithTimeout(context.WithoutCancel(ctx), prazoParar)
		defer cancelar()
		parou <- servidor.Shutdown(prazo)
	})
	defer desistir()
	if err := servidor.Serve(porta); !errors.Is(err, http.ErrServerClosed) {
		return fmt.Errorf("atender: %w", err)
	}
	return <-parou
}

// Rotas são os endereços que o programa atende.
func Rotas(log *slog.Logger) http.Handler {
	rotas := http.NewServeMux()
	rotas.HandleFunc("GET /saude", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if err := json.NewEncoder(w).Encode(saude.Atual()); err != nil {
			log.WarnContext(r.Context(), "resposta não chegou", "erro", err)
		}
	})
	return rotas
}
