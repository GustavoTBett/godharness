# Regras de negócio

Cada regra tem um número. O teste que a prova cita o número no nome: `t.Run("RN-01 pedido sem item é recusado", ...)` ou `func TestRN01PedidoSemItem`. A CI cruza esta tabela com os testes e
reprova regra `coberta` sem teste, regra `pendente` que já tem teste e teste que cita regra inexistente. Regra nova entra aqui no mesmo MR do código.

| ID | Regra | Estado | Origem |
|---|---|---|---|
| RN-01 | O endereço `/saude` responde que o programa está no ar | coberta | modelo |
