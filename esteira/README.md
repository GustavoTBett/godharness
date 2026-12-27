# Esteira: a CI que não deixa a IA se dar nota

Para projeto em que **a IA escreve e ninguém lê linha por linha**. A pergunta que ela responde é: "se o código estivesse errado, algo ficaria vermelho?".

O juiz mora **aqui**, e não no projeto. O projeto aponta para um commit fixo deste repositório, e quem escreve o código lá não tem acesso a este. Baixar um mínimo no `pom.xml`, desligar uma
ferramenta ou esconder uma classe do relatório não adianta: o [`conferir.py`](conferir.py) refaz a conta a partir dos relatórios, com os limites dele.

## O que ela exige (Java)
| Trava | Exige | Por quê |
| --- | --- | --- |
| Testes | todos passam, **nenhum pulado** | teste desligado é teste que não existe |
| Cobertura | 90% das linhas e 85% dos desvios, com todas as classes na conta | mostra o que nenhum teste toca |
| Mutação | 90% dos defeitos plantados são percebidos (PIT) | cobertura diz que a linha rodou; mutação diz que o teste perceberia o erro |
| Análise do código | zero achado de Checkstyle, duplicação e SpotBugs com FindSecBugs | defeito e falha de segurança comuns, **antes** do merge |
| Atalhos | nenhum `@Disabled`, `NOPMD`, `skipTests`, exclusão nova | é por onde se passa sem consertar |
| Regras de negócio | cada regra de `docs/REGRAS.md` tem um teste que cita o número dela | liga o que foi pedido ao que foi provado |
| Tela | projeto com página tem teste que a abre num navegador (`*E2ETest`) | a tela é o que a pessoa usa |
| Dependências | nenhuma com falha grave (nota 7 ou mais) que já tenha correção, contando as indiretas | é a brecha que mais aparece sem ninguém ter escrito nada errado |
| Segredos | nenhuma senha ou token em nenhum commit | apagar depois não resolve |
| Scripts | shellcheck limpo | |

Relatório que falta reprova. "Não olhei" nunca vira "está tudo bem".

## Projeto novo em Java
1. Copie o conteúdo de [`modelo-java/`](modelo-java) para o repositório. Ele já passa em tudo.
2. Troque `br.com.exemplo` e `app` pelo pacote e pelo nome do projeto (`pom.xml`, `src/` e `ArquiteturaTest`).
3. No `.gitlab-ci.yml`, troque os dois `VERSAO` pelo commit mais novo deste repositório.
4. Proteja no repositório: `.gitlab-ci.yml`, `config/` e `conferir`. São as peças que só uma pessoa muda.
5. No GitLab: "Pipelines must succeed" ligado e "Skipped pipelines are considered successful" desligado.
6. Se o projeto vai ao ar, crie já a issue com a lista de [`antes-de-publicar.md`](../docs/antes-de-publicar.md), bloqueando a de publicação. A CI não vê nada daquilo.

Localmente, `./conferir` roda o mesmo que a CI.

**Banco e navegador nos testes** vêm do Testcontainers, então a imagem do job não muda, mas o runner precisa montar o socket do Docker no job. Se o Docker do runner for **sem root**, ponha também no
`config.toml` dele `network_mode = "host"` (ali é a rede interna daquele Docker, não a da máquina) e `environment = ["TESTCONTAINERS_HOST_OVERRIDE=127.0.0.1", "TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/run/user/<uid>/docker.sock"]`.
Sem isso o primeiro teste com contêiner trava. Conferido em 26/12/2026 com Testcontainers 2.0.5.

## Painel no SonarQube (opcional)
O job `sonar` manda cada `main` para um SonarQube: histórico, code smells e cobertura linha a linha. **Ele não aprova nem reprova nada.** A edição Community só guarda uma branch, então ele só vê o código
depois do merge. Quem barra antes é o julgamento.

Para ligar:
1. No SonarQube, crie um projeto local com a chave igual ao nome do repositório no GitLab, a branch `main` e um token de análise **desse projeto**.
2. No GitLab, em Settings → CI/CD → Variables, crie `SONAR_HOST_URL` e `SONAR_TOKEN`, as duas protegidas e o token também mascarado.

Sem as duas variáveis o job nem aparece. O token fica ao alcance de qualquer código que rode na `main`, por isso ele só pode servir para enviar análise de um projeto.
Se o job falhar, o pipeline continua aprovado, só com um aviso amarelo.

## Projeto que não é um app Java
Go e Rust ainda não têm esteira própria; o que usar até lá está na seção 8 do [padrão de projeto](../docs/padrao-de-projeto.md).

Inclua só o [`geral.yml`](geral.yml) (segredos e scripts) e acrescente um job com a prova que faz sentido ali. A ideia da mutação vale para qualquer projeto: estrague de propósito e veja se alguém percebe.

## Junto com o harness
O fluxo completo do harness (Intent, PRD, revisões) é para quando uma pessoa acompanha a entrega. Num projeto que a IA toca sozinha, a issue bem escrita faz o papel da Intent e do PRD, outra IA faz a revisão,
e a esteira é o conjunto de gates que o [`testing-standards.md`](../.ai/context/testing-standards.md) pede.

## O que ela não garante
- Que o código faz o que a pessoa queria: isso é a issue, a revisão e o uso.
- Que a regra escrita está certa. Se a regra veio errada, o teste prova a regra errada.
- Mutação não roda em código que só teste de integração toca: ele conta como não percebido. Ponha a regra em classe que dá para testar sozinha.

Testes do juiz: `python3 -B -m unittest discover -s scripts/tests -p 'test_*.py'`.
