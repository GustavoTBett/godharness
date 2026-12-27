// O programa. Só chama o pacote app, porque daqui nada dá para testar.
package main

import (
	"context"
	"os"

	"exemplo.com.br/app/internal/app"
)

func main() {
	os.Exit(app.Principal(context.Background(), os.Getenv, os.Stderr))
}
