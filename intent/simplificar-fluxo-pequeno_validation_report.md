# Validação da simplificação do fluxo

Gustavo autorizou ajustar o template para manter o `grilling` e o PRD em projetos novos e simplificar as mudanças pequenas. A manutenção preserva `bootstrap: pending` e usa a auditoria em modo `--template`.

## Aceite conferido

- **Projeto novo.** O fluxo completo mantém a pesquisa de soluções existentes, o entendimento confirmado com `grilling` e o PRD antes de implementar. O entendimento já confirmado no bootstrap pode ser reaproveitado.
- **Mudança pequena de baixo risco.** A issue ou o pedido claro registra escopo e aceite. O MR reúne a revisão do diff, os resultados dos testes e as verificações pertinentes. Mudança com impacto relevante volta ao fluxo completo.
- **Issue de um PRD já confirmado.** Segue sem repetir entrevista, Intent ou PRD, com testes, gates e revisões conforme o risco. Decisão fora do PRD volta à pessoa.
- **Consistência.** Conferidos o `AGENTS.md`, a matriz do `orchestrator`, o README e as instruções de bootstrap, implementação, testes, validação e reintegração para os dois caminhos, incluindo uma correção pontual de interface.

## Evidências

- `python3 -B -m unittest discover -s scripts/tests -p 'test_*.py'` passou com 43 testes.
- `scripts/governance-audit.sh --template`, `bash -n scripts/governance-audit.sh` e `git diff --check` passaram. As referências locais dos documentos alterados foram conferidas.
- Mudança documental do template. Build, ambiente e E2E de aplicação ficam fora do escopo da validação local. A CI do repositório roda no PR.
