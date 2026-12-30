# Perfis de agentes

Para quando um agente principal comanda outros. Cada perfil é uma **função com limites e entrega**, e não uma personalidade.

| Perfil | Faz | Não faz |
| --- | --- | --- |
| [`dev`](dev.md) | escreve código e testes | não aprova o próprio trabalho |
| [`qa`](qa.md) | tenta provar que não está pronto | não conserta |
| [`infra`](infra.md) | CI, imagem, deploy e diagnóstico | não altera servidor à mão |

## Como o agente principal usa

1. **Decida se precisa de outro agente.** Cada um começa sem contexto e gasta cota para entender tudo de novo. Tarefa pequena fica com um agente só. Ter um perfil aqui não autoriza abrir agentes: valem as regras da pessoa e da ferramenta.
2. **Monte o pedido** com o texto inteiro do perfil, seguido da tarefa: objetivo, critérios de aceite numerados, pasta ou branch, o que fica de fora. Cole o texto, porque o agente pode não alcançar este arquivo.
3. **Ponha o cargo no título**, no formato `[DEV] Criar login`, `[QA] Conferir login` ou `[INFRA] Publicar imagem`. É assim que a pessoa vê quem faz o quê.
4. **Separe as cópias.** Agentes que escrevem ao mesmo tempo ficam em worktrees diferentes. O `qa` recebe um commit que ele consiga abrir.
5. **Junte o resultado.** O `qa` devolve ao `dev` no máximo uma vez. O que sobrar vai escrito no MR. O agente principal responde pela entrega e é quem abre o MR, salvo se o pedido disser outra coisa.

Trabalho que não cabe em nenhum perfil vai sem cargo. Perfil novo só entra quando esse trabalho se repetir.

## O que o perfil não garante

Limite escrito é instrução, e um agente pode desobedecer. O que protege de verdade é a permissão do usuário, a CI e a branch protegida. Se a ferramenta permitir restringir o que cada agente usa, restrinja também.

Perfil não guarda memória. O que vale para o próximo trabalho vai para o `AGENTS.md` ou para `docs/` do projeto, onde dá para ler e revisar.

Projeto que já define os próprios cargos usa os dele.
