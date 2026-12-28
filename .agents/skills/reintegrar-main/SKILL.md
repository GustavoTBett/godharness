---
name: reintegrar-main
description: "Atualiza a branch da entrega com a origin/main, envia a branch e abre um MR para a main, preservando pendências externas do worktree. Use ao encerrar uma entrega versionável, depois dos testes e revisões. O merge é do solicitante."
---

# Skill: Reintegrar Main

Use esta skill depois dos testes e das revisões exigidas pelo fluxo escolhido.

## Resultado obrigatório

A entrega atual está numa branch própria, atualizada com a `origin/main`, enviada ao remoto e com um MR (merge request ou pull request no GitHub) aberto para a `main`. O merge do MR é a aprovação do solicitante. Pendências externas ao escopo ficam fora do commit e são registradas no Validation Report do fluxo completo ou na descrição do MR do fluxo simplificado.

## Delimitar o escopo

1. Ler o registro de escopo do fluxo escolhido: os artefatos da Intent no fluxo completo ou a issue/pedido no fluxo simplificado.
2. Listar `git status --short` e separar os arquivos da entrega dos itens externos.
3. Nunca usar `git add .`, `git commit -a` ou glob amplo. Adicionar ao índice somente caminhos pertencentes ao escopo registrado.
4. Não remover, substituir, rotacionar ou mascarar credenciais/configurações existentes. Quando valores forem versionados por orientação do projeto (ver `AGENTS.md`), não os exibir em comandos, logs ou relatórios.

## Sincronizar e abrir o MR

1. Executar `git fetch --prune origin` e registrar o SHA de `origin/main`.
2. Se a entrega não estiver em branch própria, criar uma (`git switch -c <branch>`) seguindo a convenção registrada no bootstrap em `AGENTS.md`. Nunca commitar a entrega na `main`.
3. Integrar a `origin/main` atual na branch. Em caso de conflito, executar `$resolving-merge-conflicts`, rastreando cada trecho ao escopo e rodando novamente as validações afetadas.
4. Commitar somente a entrega e enviar a branch com `git push -u origin <branch>`.
5. Abrir o MR da branch para a `main` com a ferramenta registrada no bootstrap (ex.: `glab mr create`, `gh pr create` ou as push options do GitLab `-o merge_request.create -o merge_request.target=main`). A descrição cita a Intent, a issue ou o pedido e lista os arquivos alterados. Se a branch já tiver MR aberto, atualize esse MR.
6. Se não for possível abrir o MR (sem ferramenta, permissão ou remoto), parar com a branch enviada e informar o solicitante. Nunca contornar com push ou merge na `main`.

Se a integração com a `origin/main` alterar a experiência validada, repetir `$ux-ui` e os testes afetados na branch antes de abrir o MR. Em caso de achado no escopo, corrigir na mesma branch e repetir as verificações afetadas.

## Depois de abrir o MR

No fluxo completo, commitar o Validation Report (`$validate-delivery`) na mesma branch e enviá-lo ao MR. No fluxo simplificado, registrar a validação na descrição do MR. Achados da revisão do MR e conflitos causados por avanço da `main` são tratados na mesma branch, repetindo a integração e as validações afetadas.

## Worktree com pendências externas

Pendências externas não bloqueiam esta etapa. Se impedirem trocar de branch na cópia principal, usar um worktree temporário criado a partir de `origin/main` para montar a branch de entrega, sem mover, apagar ou stashear alterações externas. Remover apenas o worktree temporário criado por esta execução, depois do último push da entrega.

## Evidência

Registrar no Validation Report (fluxo completo) ou no MR (fluxo simplificado):

* branch de entrega e SHA de `origin/main` usado na integração;
* SHA enviado e resultado do `git push` da branch;
* link do MR e branch de destino (`main`);
* arquivos/itens externos ainda pendentes, identificados como fora do escopo.

Não aprovar a entrega sem evidência de que a branch foi enviada e de que o MR está aberto para a `main`. Para o agente, a entrega termina com o MR aberto; o merge e a publicação na `main` são do solicitante.
