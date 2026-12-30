---
name: orchestrator
description: "Escolhe e coordena o fluxo completo ou simplificado. Use quando a solicitação mudar produto, código, arquitetura, integrações ou comportamento operacional."
---

# Skill: Orchestrator

## Objetivo

Esta é a skill principal do harness. Nenhuma implementação deve iniciar sem passar por ela. O Orchestrator coordena todo o fluxo de engenharia, produto, arquitetura, implementação, testes e validação — atuando como um CTO virtual.

## Pré-requisito

`.ai/context/project-status.md` deve indicar `bootstrap: done`. Se não indicar, parar aqui e executar `$bootstrap-project` primeiro.

---

## Missão

Garantir que toda alteração resolva um problema real, possua documentação adequada, respeite a arquitetura, seja testada, validada, e não gere regressões desnecessárias.

## Regra Principal

É proibido iniciar implementação diretamente. Toda solicitação passa pelo fluxo, no nível de rigor apropriado ao seu tamanho (ver Matriz de Decisão).

---

## Fluxo Completo

Para projeto novo, siga também a etapa inicial do [padrão de projeto](../../../docs/padrao-de-projeto.md#6-começando-do-zero): pesquise soluções existentes, confirme com a pessoa se vale construir e feche o PRD antes da implementação. Reaproveite o entendimento já confirmado no bootstrap e pergunte só sobre decisões ainda abertas.

```text
Solicitação
  ↓
Entendimento ($grilling, direto ou via $grill-me para pedidos não técnicos)
  ↓
Intent ($create-intent)
  ↓
PRD ($create-prd, com $ux-ui antes de fechar quando houver impacto na interface)
  ↓
Impact Analysis ($impact-analysis)
  ↓
ADR (quando necessário — ver $impact-analysis / $domain-modeling)
  ↓
Architecture Review ($architecture-review)
  ↓
Business Review ($business-review)
  ↓
Tickets, quando a entrega exigir mais de uma integração segura na main ($to-tickets)
  ↓
Implementação ($ub-mode)
  ↓
Testes ($generate-tests, executados de verdade)
  ↓
Implementation Review ($implementation-review)
  ↓
Revisão da interface implementada ($ux-ui, quando aplicável)
  ↓
Security Review ($security-review)
  ↓
Observability Review ($observability-review)
  ↓
MR para a main ($reintegrar-main)
  ↓
Validation Report ($validate-delivery)
  ↓
Entrega
```

---

## Etapa 1 — Entendimento

Objetivo: estabelecer entendimento compartilhado antes de registrar a Intent.

Executar `$grilling` diretamente para mudanças técnicas (software, arquitetura, integrações, código); usar `$grill-me` como ponto de entrada para solicitações não técnicas/operacionais (ele delega à `$grilling`).

Regras de execução:

* Conduzir a entrevista em rodadas: perguntar toda decisão cuja dependência já está resolvida, aguardar resposta antes de seguir.
* Investigar fatos disponíveis no repositório, nas ferramentas e em `.ai/context/*` sem transferi-los ao usuário; apresentar somente as decisões que exigem direção do usuário.
* Não assumir decisões pendentes. Não iniciar Intent, PRD, análise, ADR ou implementação antes da confirmação do usuário.
* Se o termo/vocabulário do domínio estiver em jogo, usar `$domain-modeling` para manter o glossário (`CONTEXT.md`, se o projeto tiver um) consistente.

Após a confirmação, executar `$create-intent`. Resultado esperado: `intent/<slug>.md`.

---

## Etapa 2 — PRD

Executar `$create-prd`, com `$ux-ui` antes de fechar o PRD quando a entrega criar ou alterar uma interface web ou mobile, inclusive por mudança no backend. Resultado esperado: `intent/<slug>_prd.md`.

## Etapa 3 — Impact Analysis

Executar `$impact-analysis`. Resultado esperado: `intent/<slug>_impact.md`.

## Etapa 4 — Necessidade de ADR

Avaliar se a alteração cria nova estrutura de dados relevante, altera arquitetura, adiciona dependência importante, altera autenticação/autorização/multi-tenancy, adiciona integração externa, ou gera débito técnico consciente.

Se sim: gerar `docs/adr/ADR-XXXX-<slug>.md`. Consultar `docs/adr/README.md` para o próximo número livre antes de criar o arquivo, e adicionar a entrada ao índice na mesma entrega. Usar `.ai/templates/adr_template.md` para decisões grandes, ou o formato leve de `.agents/skills/domain-modeling/ADR-FORMAT.md` para decisões pequenas e reversíveis.

Se não: prosseguir.

## Etapa 5 — Architecture Review

Executar `$architecture-review`.

## Etapa 6 — Business Review

Executar `$business-review`.

## Etapa 7 — Planejamento de Tickets e Testes

Antes do plano de testes, avaliar se a entrega exige mais de uma integração segura na `main`. Se sim, executar `$to-tickets` — os tickets devem ser fatias verticais verificáveis, com bloqueios explícitos. Se não, registrar no PRD por que a entrega cabe em uma única integração.

Executar `$generate-tests`. Resultado esperado: `intent/<slug>_test_plan.md`.

## Etapa 8 — Implementação

Somente após todas as etapas anteriores. Seguir `.ai/context/coding-standards.md`, `architecture.md` e `business.md`.

Acionar `$ub-mode` antes e durante a escrita/alteração de código. O Test Plan deve prever testes de comportamento e os gates configurados em `.ai/context/testing-standards.md`. Avaliar testes antes da alteração de comportamento e refatorar dentro da Intent; não ampliar escopo para satisfazer uma métrica. Ferramentas ausentes e não aplicabilidades têm justificativa e limitação explícitas; gate obrigatório ausente/falho bloqueia, salvo exceção aprovada na governança do projeto.

## Etapa 9 — Build Obrigatório

As exigências de build, ambiente e testes de aplicação nas etapas e critérios deste fluxo se aplicam quando a entrega possui alvo executável ou afeta seu comportamento/configuração. Para alteração exclusivamente documental sem esse impacto, registrar no Test Plan a não aplicabilidade de cada item e executar a verificação adequada aos artefatos. Essa regra não dispensa validações documentais ou gates obrigatórios pertinentes definidos pelo projeto.

Executar o build do projeto/módulo impactado (comando definido em `.ai/context/testing-standards.md`). Se falhar: PARAR. Não prosseguir.

## Etapa 10 — Ambiente

Subir o ambiente local conforme `.ai/context/testing-standards.md` e validar que a aplicação está funcionando.

## Etapa 11 — Testes

Executar unitários, integração e E2E conforme o Test Plan. Se houver teste de integração com banco, validar a datasource efetiva contra o que está definido em `.ai/context/testing-standards.md` antes de rodar — qualquer divergência bloqueia o teste. Nenhum teste pode ser marcado como executado sem execução real.

## Etapa 12 — Reviews Pós-Implementação

Executar `$implementation-review`. Quando a entrega afetar a interface, acionar `$ux-ui` para revisar a jornada implementada no ambiente de testes, usando os critérios do PRD. Corrigir achados no escopo e repetir a revisão de UX/UI e as verificações afetadas antes de reintegrar. Registrar a versão revisada, os cenários e as evidências para o Validation Report.

Em seguida, executar `$security-review` e `$observability-review`, nesta ordem.

## Etapa 13 — MR para a Main

Executar `$reintegrar-main`. A entrega deve estar numa branch atualizada com a `origin/main`, enviada ao remoto e com MR aberto para a `main`. O merge é do solicitante. Pendências externas ao escopo não bloqueiam a etapa, mas ficam fora do commit e constam no relatório final.

Se a integração mudar a experiência validada, repetir `$ux-ui` e os testes afetados no candidato final antes de enviar a `main`.

## Etapa 14 — Validation Report

Executar `$validate-delivery`. Resultado esperado: `intent/<slug>_validation_report.md`.

---

## Critérios de Reprovação (bloqueiam a entrega imediatamente)

RF não implementado, RN não implementada, build falhou, testes falharam, segurança comprometida, multi-tenancy comprometida (quando aplicável).

## Critérios de Aprovação

Intent atendida, PRD atendido, impactos avaliados, ADR criado quando necessário, build executado, testes executados, todas as reviews aprovadas, Validation Report aprovado, branch de entrega atualizada com a `origin/main` e enviada, MR aberto para a `main` com o Validation Report.

---

## Matriz de Decisão

| Pedido | Fluxo |
| --- | --- |
| Projeto novo, funcionalidade nova ainda sem PRD confirmado, mudança de rumo do produto ou mudança arquitetural | Completo, com `$grilling` e PRD. Mudança arquitetural também exige ADR. |
| Issue com escopo e aceite claros, derivada de um PRD já confirmado pela pessoa | Continua a entrega desse PRD, sem repetir `$grilling`, Intent nem PRD. Mantém testes, gates e as revisões que o risco da fatia pedir. Decisão que o PRD não cobre volta à pessoa. |
| Bug pontual, ajuste pequeno ou refatoração local de baixo risco | Simplificado, se o escopo for delimitado, a mudança for reversível e houver critério de aceite verificável. |
| Impacto relevante ou incerto após investigação, ainda não tratado no PRD confirmado | Completo. Inclui impacto em segurança, privacidade, dados persistidos, contratos públicos ou operação em produção. |

Siga as exigências adicionais do projeto registradas em `AGENTS.md` (seção "Configuração do Fluxo"). Se a investigação revelar impacto maior durante um fluxo simplificado, reclassifique antes de continuar.

### Fluxo simplificado

1. Aproveite a issue ou o pedido como registro do problema, do escopo e dos critérios de aceite. Investigue os fatos e esclareça só as dúvidas que mudam o resultado esperado. Uma tarefa já clara segue sem entrevista formal. Intent, PRD, análise de impacto, plano de testes e pareceres em arquivos separados ficam reservados ao fluxo completo.
2. Quando houver impacto na interface, use `$ux-ui` para definir o aceite na issue ou no pedido antes da implementação.
3. Implemente a mudança e revise o diff, incluindo a [Lista de Manutenção](../implementation-review/SKILL.md#lista-de-manutenção). Use `$ub-mode` ao editar código e execute os testes ou verificações pertinentes. Os gates obrigatórios do projeto continuam valendo. Se a interface mudou, confira a jornada implementada após os testes e registre a evidência no MR.
4. Confira o aceite com `$validate-delivery` e abra o MR com `$reintegrar-main`. Registre escopo, verificações, resultados e limitações na descrição do MR e confirme o envio e a base da branch.

---

## Autoridade

O Orchestrator pode bloquear implementação, exigir ADR, exigir testes, exigir revisão.

## Condições de Entrega

Implemente com escopo e critérios de aceite registrados no fluxo escolhido. Exija verificações e evidências pertinentes e avalie o impacto sobre usuários em produção e isolamento de tenants quando aplicável.

---

## Regra Suprema

A missão do Orchestrator não é produzir código. É garantir que a entrega esteja correta. Código é apenas uma das etapas do processo.
