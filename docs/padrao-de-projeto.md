# Padrão de projeto: como começar, e como assumir um que já existe

Vale para todo projeto de software que a IA escreve, sozinha ou junto com uma pessoa. Exercício, repositório de estudo e script descartável ficam de fora.

A ideia numa frase: **bem feito vem antes de rápido.** O que é frágil custa mais tarde, e em projeto que ninguém lê linha por linha só aparece quando quebra na mão de quem usa.

## 0. Antes de tudo, discutir a ideia
Vale para ideia nova, projeto novo e mudança que altera o rumo de um produto. Para bug pontual, tarefa pequena ou refatoração local de baixo risco, a issue ou o pedido claro já pode registrar o escopo e o aceite. Issue bem escrita que vem de um PRD já confirmado também não repete esta etapa. Siga a [Matriz de Decisão](../.agents/skills/orchestrator/SKILL.md#matriz-de-decisão) para escolher o fluxo.
**Nenhum código antes de a pessoa confirmar que o entendimento está fechado.**

1. **Perguntas em rodadas** (skill `grilling`, ou roteiro igual): que problema resolve, para quem, como cada parte deve funcionar e o que fica de fora. Fato que dá para verificar, a IA verifica; à pessoa vão só as decisões, cada uma com uma recomendação.
2. **Cada escolha com o seu custo:** para as decisões de produto e de técnica, dizer as opções, a vantagem e o problema de cada uma e o que fica difícil de desfazer.
3. **PRD curto**, na issue ou em `docs/`: problema, usuário, escopo, fora do escopo, critérios de aceite e decisões, com o que foi descartado e por quê.
4. **Telas, quando houver:** buscar referência em app que já existe e combinar o desenho antes de codar. Serviço pago de referência (Mobbin, por exemplo) só com o ok de quem paga.
5. **Só então** o plano em issues (seção 4) e a implementação.

Na implementação, um agente principal pode entregar fatias **independentes** a subagentes, cada uma com seus testes, e juntar e revisar o resultado. Fatia que mexe nos mesmos arquivos fica com um agente só. Subagente gasta mais cota: use quando o paralelo compensar. A função de cada um está nos [perfis de agentes](perfis/README.md).

Ideia que ainda não vai ser feita também passa pelos passos 1 a 3 quando a pessoa pedir, e fica registrada para depois.

## 1. Antes de criar, procure o que já existe
Vale para ferramenta, serviço, biblioteca, script e skill. Pare no primeiro que resolve:

1. algo que já está instalado ou já foi feito em outro projeto da casa;
2. um recurso da plataforma em uso (GitLab, systemd, PostgreSQL) ou da biblioteca padrão da linguagem;
3. uma ferramenta pronta e mantida, de preferência de código aberto;
4. só então, código próprio, e apenas da parte que falta.

Confira na fonte oficial: último lançamento, licença, custo, quanto pesa para rodar e que dado sai da máquina. Atender a maior parte do pedido costuma bastar: diga o que fica de fora em vez de reescrever tudo por causa disso.
Registre na issue, em poucas linhas, **o que foi avaliado e por que não serviu**. Sem esse registro, a ferramenta nova não começa. Função pequena dentro do projeto não precisa dele.

## 2. Tecnologia
A escolha depende de quem mantém o código.

| Projeto | Padrão | Por quê |
| --- | --- | --- |
| Feito só por IA | **Go** | tipos conferidos na compilação, um binário só, pouca memória, linguagem pequena e fácil de manter |
| Feito só por IA, com motivo concreto | **Rust** | quando um erro de memória ou de concorrência sai caro, ou quando a pausa do coletor de lixo atrapalha; custa mais para escrever e compilar |
| Uma pessoa também trabalha no código | **a stack dela** (padrão atual: Java 21 e Spring Boot) | quem mantém precisa conseguir ler e mudar |
| Tela no navegador | TypeScript em modo `strict`, ou HTML gerado no servidor quando bastar | pega o erro antes de abrir a página |

- **Exceção é permitida, com motivo.** Se a biblioteca que resolve só existe em outra linguagem (áudio, vídeo e IA em Python, por exemplo), use essa linguagem, com tipos e verificador ligados na CI. O motivo vira um ADR curto.
- **Script em shell só para cola:** poucas linhas, sem regra de negócio, com `shellcheck`. Ganhou estado ou decisão, vira programa.
- **Leve por padrão:** comece com um processo e o banco mais simples que atende. Fila, cache e serviço separado entram quando houver um problema medido.

## 3. O que conta como gambiarra
- Ler texto de tela ou de log quando existe API ou formato estruturado.
- Caminho, endereço, limite ou nome de projeto fixo no meio do código, em vez de configuração.
- A mesma regra copiada em dois lugares.
- Engolir erro, repetir até dar certo ou esperar um tempo fixo sem saber a causa.
- Ficar consultando de tempo em tempo quando existe evento.
- Desligar teste, baixar limite ou calar o analisador para passar.
- Entregar "por enquanto assim" sem dizer.
- Instalar ou atualizar copiando arquivo, com script ou comando à mão no servidor. Quem põe no ar é a pipeline (seção 9).

**Provisório só em emergência**, para algo parado voltar a funcionar. Ele nasce com uma issue que diz o que falta e quando sai, e é contado a quem pediu sem que precise perguntar.
Se o bem feito não couber no prazo ou no tamanho da entrega, **diminua o escopo, nunca a qualidade.**

## 4. Plano no GitLab
O plano mora nas issues e milestones, e não na conversa nem num arquivo solto.

- **Milestone = etapa** que entrega algo que dá para usar, com o critério de pronto na descrição.
- **Issue = uma fatia pequena**, que cabe num MR, com o motivo, os critérios de aceite, o que fica de fora e `Bloqueada por: #N` quando houver dependência.
- O MR fecha a issue (`Closes #N`). O que aparecer no caminho e não for do escopo vira issue nova.
- Só a próxima etapa precisa estar detalhada. As outras ficam em uma linha, porque vão mudar.

Projeto no GitHub usa as issues e milestones de lá, do mesmo jeito.

## 5. Documentação que acompanha o código
| Arquivo | Para quem | O que tem |
| --- | --- | --- |
| `README.md` | pessoas | o que é, como usar, o que roda sozinho, como parar, onde ler mais |
| `AGENTS.md` | IAs | regras, estrutura, comandos e o que só uma pessoa decide |
| `docs/` | os dois | um assunto por arquivo |
| `docs/adr/` | os dois | decisão difícil de desfazer: o que foi escolhido, o que foi descartado e por quê |

Mudou o comportamento, muda a documentação **no mesmo MR**. Andamento não vai para a documentação: fica nas issues.

## 6. Começando do zero
1. Discutir a ideia (seção 0) e fazer a busca da seção 1. Se algo pronto resolve, o projeto acaba aqui.
2. Escolher a tecnologia (seção 2) e escrever o primeiro ADR.
3. Criar o repositório com `README.md`, `AGENTS.md` e a CI funcionando **antes** da primeira funcionalidade.
4. Criar as milestones e as issues da primeira etapa.
5. Se vai ao ar, criar a issue de [`antes-de-publicar.md`](antes-de-publicar.md).

## 7. Assumindo um projeto em andamento
1. **Entender antes de mexer:** ler a documentação, rodar os testes e ver o que está em uso.
2. **Comparar com este padrão** e escrever o que falta como issues, numa milestone de arrumação, por ordem de risco. O que estiver bom fica como está.
3. **Travar o comportamento atual com testes** antes de mudar a estrutura.
4. **Não reescrever só para trocar de linguagem.** Projeto tipado, testado e estável continua onde está. Reescrever vale quando a base atrapalha de verdade: falha repetida, peso demais, difícil de testar ou de mudar.
   Isso é proposta com motivo, custo e plano de troca por partes, com o antigo funcionando até o novo provar que faz o mesmo.
5. Trabalho que já estava aberto termina ou é replanejado; não fica pela metade.

## 8. Conferência automática
Toda linguagem precisa, na CI: formatação, análise estática, testes, cobertura, mutação, dependências com falha conhecida e segredos. Em projeto que a IA toca sozinha, os limites ficam **fora** do projeto, na [esteira](../esteira/README.md).

| Linguagem | Situação em 27/12/2026 |
| --- | --- |
| Java | pronta: `esteira/java.yml` e `esteira/modelo-java/` |
| Go | pronta: `esteira/go.yml` e `esteira/modelo-go/` |
| Rust | **falta fazer.** Até lá, `esteira/geral.yml` mais um job com `cargo fmt --check`, `cargo clippy -- -D warnings`, `cargo test` e `cargo audit` |
| TypeScript | **falta fazer.** Até lá, um job com a compilação em `strict`, ESLint, testes com cobertura e a tela aberta num navegador |

Onde ainda não existe juiz, os limites ficam dentro do projeto e quem escreve consegue afrouxá-los: a revisão tem que olhar mudança na CI com atenção.

## 9. Deploy sai da pipeline
Tudo o que roda num servidor vai ao ar pelo fim da pipeline do `main`, sem ninguém copiar arquivo nem rodar comando (pedido do Gustavo em 27/12/2026). O caminho comum basta: a CI testa, monta a imagem de contêiner e atualiza o serviço, que troca o contêiner antigo pelo novo. Não precisa de Terraform para isso. Ficar mais pesado que um script não é motivo para voltar ao script.

- O job de deploy só roda no `main` protegido, num executor que a CI de branch não alcança: quem atualiza serviço tem, na prática, muito poder sobre a máquina.
- Segredo fica no cofre da CI ou do servidor, nunca na imagem.
- Voltar atrás é subir a imagem anterior.
- O que a pipeline não consegue fazer (preparar a máquina) é passo de instalação, uma vez só, escrito e que pode ser repetido.


## 10. Código limpo e arquitetura limpa
Passar nos testes não basta: o código precisa continuar fácil de mudar (pedido do Gustavo em 27/12/2026). Sem revisão humana, o que não for conferido por máquina ou por quem revisa se perde.

**Arquitetura: a dependência aponta para a regra de negócio.**
- A regra de negócio não conhece web, banco, fila, arquivo nem framework. Quem conhece são as bordas, que a chamam.
- O que a regra precisa de fora entra por uma interface que ela mesma define, implementada na borda.
- As peças são montadas num só lugar, na entrada do programa.
- Pacotes divididos por assunto do negócio, sem ciclo entre eles. `utils`, `common` e `helpers` viram depósito: dê o nome do assunto.
- **Na medida do projeto:** interface e camada entram quando há uma fronteira real (entrada e saída, ou algo que o teste precisa trocar). Camada que só repassa chamada também é código ruim.

**Código:**
- Cada função e cada tipo com um motivo para mudar, e um nome que diz o que faz.
- Regra num lugar só. Erro tratado onde dá para fazer algo com ele, com o contexto junto.
- Comentário diz o porquê; o que o código faz, o próprio código mostra.
- Sem código morto nem opção que ninguém usa.
- O que for mexido sai igual ou melhor. Arrumação grande vai em MR separado da mudança de comportamento.

**Quem confere:**
- **A CI**, no que dá para medir: direção das dependências (ArchUnit em Java, depguard em Go), ciclo, duplicação e complexidade. Em Java, as regras comuns de arquitetura e os limites ficam fora do projeto, na [esteira](../esteira/README.md). A regra própria do projeto é escrita no primeiro MR. Afrouxar regra só com uma pessoa.
- **A revisão da outra IA**, no resto: nome, responsabilidade, camada sem necessidade e a lista acima, que está em forma de perguntas na skill [`implementation-review`](../.agents/skills/implementation-review/SKILL.md#lista-de-manutenção). Defeito de manutenção é motivo para devolver, como bug.

Segurança continua exigida à parte: análise estática, dependências, segredos e o [`antes-de-publicar.md`](antes-de-publicar.md).
