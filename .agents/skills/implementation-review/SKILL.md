---
name: implementation-review
description: "Revisa a implementação quanto a corretude, regressões, requisitos faltantes, manutenibilidade, segurança e cobertura de testes. Use depois das mudanças de código e antes da validação final."
---

# Skill: Implementation Review

## Objetivo

Realizar uma revisão técnica completa da implementação antes da validação final. Esta skill atua como um Senior Engineer Reviewer.

Seu objetivo não é validar requisitos de negócio, nem validar cobertura do PRD (isso é `$validate-delivery`). Seu objetivo é validar a qualidade técnica da implementação.

---

## Referências Obrigatórias

* `AGENTS.md`
* `.ai/context/architecture.md`
* `.ai/context/coding-standards.md`
* `.ai/context/testing-standards.md`
* `.agents/skills/ub-mode/SKILL.md`
* `docs/padrao-de-projeto.md`, seção 10
* Intent, PRD, Impact Analysis, ADR (quando existir)

## Entrada / Saída

Entrada: `intent/<slug>.md`, `intent/<slug>_prd.md`, `intent/<slug>_impact.md`, mais toda a implementação.
Saída: `intent/<slug>_implementation-review.md`

---

## Processo

1. **Ler os artefatos** — Intent, PRD, Impact Analysis, ADR.
2. **Revisar as alterações** — arquivos criados, alterados, removidos.
3. **Complexidade** — a implementação é mais complexa do que deveria? Classificar baixa/média/alta.
4. **Reutilização** — o código reutiliza implementações existentes (serviços, utilitários, componentes)? Reprovar duplicação desnecessária.
5. **Aderência à stack e camadas** — conforme `.ai/context/coding-standards.md` e `.ai/context/architecture.md`. Reprovar regra de negócio na camada errada (ex.: em endpoint/controller ou em camada de persistência).
6. **Dados/banco** — migrations presentes quando necessário, índices adequados; existe N+1, consulta desnecessária, loop acessando banco?
7. **Manutenção** — percorrer a [Lista de Manutenção](#lista-de-manutenção) no diff. "Outro desenvolvedor conseguiria manter isso?"
8. **Segurança** — checklist: autenticação, autorização e permissões preservadas; dados sensíveis protegidos; logs adequados.
9. **Multi-tenancy** (quando aplicável) — checklist: identificador de tenant validado, isolamento preservado, sem vazamento de dados.
10. **Performance** — classificar baixa/média/alta.
11. **Dependências novas** — eram realmente necessárias? O ganho compensa o custo?
12. **Débito técnico** — identificar atalhos/workarounds/limitações e documentar motivo, impacto e plano futuro.
13. **Aplicação do `$ub-mode`** — confrontar o diff com os padrões, Test Plan e evidências: comportamento validado, causa corrigida, refatoração no escopo e gates configurados executados. Registrar por gate comando/resultado/evidência ou motivo de ausência/não aplicabilidade. Gate obrigatório ausente ou falho reprova, salvo exceção expressamente aprovada e registrada na governança; gate não obrigatório pendente permanece como limitação no Validation Report. Cobertura, CRAP, duplicação e mutação não se substituem entre si.

---

## Lista de Manutenção

Vem da seção 10 do [padrão de projeto](../../../docs/padrao-de-projeto.md#10-código-limpo-e-arquitetura-limpa) e vale também para a revisão do diff no fluxo simplificado. Defeito aqui é motivo para devolver, como bug: diga o arquivo, a linha, o que fica difícil de mudar e o conserto. Preferência de estilo, sem esse custo, não é defeito.

Arquitetura:

* [ ] a regra de negócio não conhece web, banco, fila, arquivo nem framework, e não foi escondida numa borda para passar na CI
* [ ] o que a regra precisa de fora entra por uma interface que ela define, implementada na borda
* [ ] as peças são montadas num só lugar, na entrada do programa
* [ ] pacotes divididos por assunto do negócio, sem ciclo e sem depósito (`utils`, `common`, `helpers`)
* [ ] nenhuma interface ou camada sem fronteira real, nem camada que só repassa chamada

Código:

* [ ] cada função e cada tipo tem um motivo para mudar, e o nome diz o que faz
* [ ] cada regra está num lugar só
* [ ] erro tratado onde dá para fazer algo com ele, com o contexto junto
* [ ] comentário diz o porquê, e não o que o código já mostra
* [ ] sem código morto nem opção que ninguém usa
* [ ] o que foi mexido saiu igual ou melhor, e arrumação grande ficou em MR separado da mudança de comportamento
* [ ] nenhuma regra de arquitetura, limite ou configuração de CI foi afrouxada sem uma pessoa aprovar

---

## Checklist de Qualidade

* [ ] arquitetura respeitada
* [ ] Lista de Manutenção percorrida, com os achados registrados
* [ ] padrões respeitados
* [ ] `$ub-mode` verificado; resultados dos gates e limitações registrados
* [ ] código reutilizado
* [ ] segurança revisada
* [ ] multi-tenancy revisada (quando aplicável)
* [ ] performance revisada
* [ ] dependências revisadas
* [ ] débito técnico identificado

## Critérios de Reprovação

Quebra arquitetural, regra de negócio na camada errada, defeito da Lista de Manutenção, duplicação relevante, falha de segurança ou multi-tenancy, problema crítico de performance.

## Critérios de Aprovação

Implementação simples, sustentável, segura e aderente à arquitetura.

---

## Classificação Final

Qualidade técnica (excelente/boa/regular/ruim), risco técnico (baixo/médio/alto), débito técnico (nenhum/baixo/médio/alto).

## Parecer Final

Status (APROVADO / APROVADO COM RESSALVAS / REPROVADO), justificativa, recomendações.

## Próxima Etapa

Se aprovado, executar a revisão da interface com `$ux-ui` quando aplicável, conforme AGENTS.md. Prosseguir com `$security-review` e `$observability-review`, seguidas de `$reintegrar-main` e `$validate-delivery`.

---

## Regra Suprema

Código que funciona não é necessariamente código aprovado. Uma implementação só é concluída quando funciona, é sustentável, é segura, respeita a arquitetura e pode ser mantida pela equipe.
