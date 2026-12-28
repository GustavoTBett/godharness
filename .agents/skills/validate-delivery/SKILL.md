---
name: validate-delivery
description: "Valida uma entrega contra os critérios de aceite do fluxo escolhido e as evidências de verificação. Use ao final de uma mudança."
---

# Skill: Validate Delivery

## Objetivo

Validar se a entrega atende os critérios de aceite e de qualidade do projeto. Confirme o fluxo pela [Matriz de Decisão](../orchestrator/SKILL.md#matriz-de-decisão).

## Fluxo simplificado

1. Compare o diff e o resultado com o escopo e o aceite registrados na issue ou no pedido.
2. Confira resultados dos testes, verificações adequadas à mudança e gates obrigatórios. Para documentação, use as verificações pertinentes ao artefato. Para mudanças de interface, confira a evidência da jornada após a implementação.
3. Registre no MR o que foi atendido, os comandos ou evidências com resultados e as limitações. Confirme que o MR aponta para a `main` e que a branch enviada contém a base usada na validação. A descrição do MR é o registro de validação deste fluxo.

## Fluxo completo

As etapas e os artefatos abaixo se aplicam ao fluxo completo.

## Regra Principal

A implementação não é a fonte da verdade. A fonte da verdade é: Intent → PRD → Código. Em caso de divergência, o PRD prevalece.

---

## Referências Obrigatórias

* `AGENTS.md`
* `.ai/context/business.md`, `architecture.md`, `coding-standards.md`, `testing-standards.md`
* Intent, PRD, Impact Analysis, ADR (quando existir), Test Plan, Implementation Review

## Entrada / Saída

Entrada: `intent/<slug>.md`, `intent/<slug>_prd.md`, `intent/<slug>_impact.md`, `intent/<slug>_test_plan.md`, `intent/<slug>_implementation-review.md`, mais toda a implementação.
Saída: `intent/<slug>_validation_report.md`, usando `.ai/templates/validation_report_template.md`.

## Aplicabilidade das validações

As exigências de build, testes de aplicação e ambiente executado, inclusive nos critérios/checklists abaixo, pressupõem alvo executável ou impacto em seu comportamento/configuração. Para mudança exclusivamente documental sem esse impacto, aceitar não aplicabilidade fundamentada no Test Plan/Validation Report e exigir evidência da verificação dos artefatos alterados. Gates obrigatórios pertinentes, inclusive documentais, continuam bloqueantes; indisponibilidade não justifica não aplicabilidade.

---

## Processo

1. **Validar o problema original** — a implementação resolve o problema da Intent? Sim/parcialmente/não.
2. **Validar objetivos** — o resultado esperado foi alcançado?
3. **Validar Requisitos Funcionais** — para cada RF: implementado (sim/não), evidência, observações. Todo RF precisa de evidência (código, teste, execução, screenshot, log).
4. **Validar Regras de Negócio** — para cada RN: atendida (sim/não), evidência. Reprovar se qualquer RN não implementada.
5. **Validar Requisitos Não Funcionais** — segurança, multi-tenancy (quando aplicável), performance, compatibilidade, observabilidade.
6. **Validar Build** — foi executado? Resultado sucesso/falha. Sem build executado: STATUS = REPROVADO.
7. **Auditoria de governança** — se a entrega criou ou renomeou Intent, PRD, ADR ou skill, executar `scripts/governance-audit.sh`. Script falhando (código de saída ≠ 0): STATUS = REPROVADO até correção.
   Para manutenção do template expressamente autorizada pelo solicitante com bootstrap pendente, usar `scripts/governance-audit.sh --template`, registrar autorização, modo e resultado. Isso não dispensa bootstrap de aplicações. Nesta manutenção sem aplicação, build/ambiente/E2E de aplicação são não aplicáveis com justificativa; executar a validação dos artefatos e scripts alterados.
8. **Validar testes** — unitários, integração, E2E realmente executados (não apenas escritos). Reprovar se não executados, falhando ou inexistentes.
9. **Validar ambiente** — a aplicação foi de fato executada (não só compilada), conforme o procedimento em `.ai/context/testing-standards.md`.
10. **Validar multi-tenancy** (quando aplicável) — identificador de tenant validado, isolamento preservado, sem vazamento de dados.
11. **Validar segurança** — autenticação, autorização, permissões, dados sensíveis.
12. **Validar regressões** — comparar Impact Analysis com o resultado real; alguma regressão prevista ocorreu?
13. **Validar evidências** — screenshots, vídeos, logs, testes, build. Sem evidência, não considerar validado.
14. **Validar o MR para a main** — confirmar com evidência de Git que a branch de entrega contém a `origin/main` atual, foi enviada ao remoto e tem MR aberto para a `main`. Depois de aprovado, commitar este relatório na mesma branch e enviá-lo, para que entre no MR. Ver `$reintegrar-main`.
15. **Validar `$ub-mode`** — conferir a Implementation Review e evidências dos gates contra `.ai/context/testing-standards.md`. Exigir estado, resultado ou justificativa e limitações; gate obrigatório ausente/falho reprova sem exceção expressamente aprovada e registrada. Documentar gates não configurados/não aplicáveis e testes impraticáveis sem inventar aprovação.
16. **Validar `$ux-ui`** — quando houver impacto na interface, conferir as decisões e os critérios no PRD e a evidência da revisão pós-testes. Confirmar a correção dos achados no escopo, a nova execução dos testes afetados e a conferência do candidato final se a integração mudou a experiência validada. Revisão pendente, achado aberto no escopo ou evidência insuficiente reprova.

---

## Matriz de Aprovação

Intent, PRD, RF, RN, Segurança, Multi-Tenancy (quando aplicável), Build, Testes, Regressão, Reintegração na Main — cada item: OK / NOK.

## Checklist Final

* [ ] Intent e objetivos atendidos
* [ ] Todos RF implementados
* [ ] Todas RN implementadas
* [ ] Segurança validada
* [ ] Multi-tenancy validada (quando aplicável)
* [ ] Build executado
* [ ] Testes executados
* [ ] E2E executado quando aplicável
* [ ] Aplicação executada
* [ ] Evidências coletadas
* [ ] UX/UI prevista no PRD e verificada após os testes, quando aplicável
* [ ] Branch de entrega atualizada com a `origin/main` e enviada
* [ ] MR aberto para a `main`

## Critérios de Reprovação

RF ou RN não implementado, build ou testes falhando, aplicação não executada quando aplicável, falha de segurança ou multi-tenancy, ausência de evidências ou branch de entrega sem envio/MR.

## Critérios de Aprovação

Todos os requisitos e regras atendidos, todas as evidências presentes, todos os testes passando, reintegração comprovada quando aplicável.

---

## Pendências Externas ao Escopo

Alterações no worktree que não pertencem à Intent atual não reprovam a entrega por si só, desde que não tenham entrado no commit e estejam registradas no relatório para tratamento em Intent própria.

---

## Parecer Final

Status: APROVADO / APROVADO COM RESSALVAS / REPROVADO, com justificativa, pendências e recomendações.

---

## Regra Suprema

Código implementado não significa funcionalidade entregue. Funcionalidade entregue significa: problema resolvido, requisitos atendidos, testes executados, evidências coletadas, validação aprovada. Somente então a entrega pode ser considerada concluída.
