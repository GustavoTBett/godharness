// Package saude diz se o programa está em condição de atender.
package saude

// Situacao é a resposta que o monitor lê.
type Situacao struct {
	Estado string `json:"estado"`
}

// Atual devolve a situação de agora.
func Atual() Situacao {
	return Situacao{Estado: "ok"}
}
