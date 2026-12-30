# Esteira: a CI que não deixa a IA se dar nota

Para projeto em que **a IA escreve e ninguém lê linha por linha**. A pergunta que ela responde é: "se o código estivesse errado, algo ficaria vermelho?".

O juiz mora **aqui**, e não no projeto. O projeto aponta para um commit fixo deste repositório, e quem escreve o código lá não tem acesso a este. Baixar um mínimo no `pom.xml`, desligar uma
ferramenta ou esconder uma classe do relatório não adianta: o [`conferir.py`](conferir.py) refaz a conta a partir dos relatórios, com os limites dele. Em Go, quem faz isso é o [`conferir_go.py`](conferir_go.py), com os mesmos limites.

## O que ela exige (Java)
| Trava | Exige | Por quê |
| --- | --- | --- |
| Testes | todos passam, **nenhum pulado** | teste desligado é teste que não existe |
| Cobertura | 90% das linhas e 85% dos desvios, com todas as classes na conta | mostra o que nenhum teste toca |
| Mutação | 90% dos defeitos plantados são percebidos (PIT) | cobertura diz que a linha rodou; mutação diz que o teste perceberia o erro |
| Análise do código | zero achado de Checkstyle, duplicação e SpotBugs com FindSecBugs | defeito e falha de segurança comuns, **antes** do merge |
| Arquitetura | regra de negócio não usa web, banco, framework nem borda; pacotes sem círculo; injeção pelo construtor; exceção com tipo próprio | é o que mantém o código fácil de mudar e de testar |
| Complexidade | método com até 10 caminhos, 30 linhas, 4 parâmetros e 4 níveis de aninhamento; arquivo com até 300 linhas | código que não cabe na cabeça esconde erro |
| Atalhos | nenhum `@Disabled`, `NOPMD`, `skipTests`, exclusão nova | é por onde se passa sem consertar |
| Regras de negócio | cada regra de `docs/REGRAS.md` tem um teste que cita o número dela | liga o que foi pedido ao que foi provado |
| Tela | projeto com página tem teste que a abre num navegador (`*E2ETest`) | a tela é o que a pessoa usa |
| Dependências | nenhuma com falha grave (nota 7 ou mais) que já tenha correção, contando as indiretas | é a brecha que mais aparece sem ninguém ter escrito nada errado |
| Segredos | nenhuma senha ou token em nenhum commit | apagar depois não resolve |
| Scripts | shellcheck limpo | |

Relatório que falta reprova. "Não olhei" nunca vira "está tudo bem".

**A mutação só roda em MR que muda algum arquivo que não seja `.md`** (e em pipeline aberto à mão, em Build > Pipelines). É o job mais demorado, e gastava metade do tempo da CI, em parte repetindo no `main` o que o MR já tinha medido.
Nos outros pipelines o juiz mostra "não se aplica". O resto roda sempre. O que se perde: dois MRs aprovados separados podem, juntos, deixar um trecho mal testado no `main`, e só o próximo MR de código vai acusar.

### Arquitetura em Java: o que é borda
O juiz lê o código compilado com as regras de [`Arquitetura.java`](Arquitetura.java), que não estão no projeto. Apagar o `ArquiteturaTest` de lá não muda o resultado.

**Tudo é regra de negócio, menos as bordas**, e o projeto não tem onde declarar exceção. São borda a classe `*Application` da raiz e os pacotes chamados `web`, `banco`, `fila`, `arquivo`, `integracao`, `comando` ou `config`, em qualquer nível abaixo da raiz (`pedido.banco`, por exemplo).
- Em Spring, isso quer dizer: `@Entity`, `@Repository`, `@Service` e `@Component` só nas bordas. A regra de negócio é uma classe Java comum, e quem a transforma em bean é um `@Bean` em `config`.
- O que a regra precisa do banco ou da web entra por uma interface que ela define e a borda implementa.
- Leitura de arquivo e biblioteca que não seja de web, banco, fila ou framework não são barradas: ficam para a revisão. Pôr regra de negócio dentro de uma borda também.

As regras que são só do projeto continuam no `ArquiteturaTest` dele. Os limites de complexidade ficam em [`complexidade.xml`](complexidade.xml) e valem para código e testes.

Avaliado e deixado de fora: o plugin de ArchUnit para Maven, porque roda pelo `pom.xml`, que é do projeto, e as regras próprias ainda pediriam uma classe nossa.

**Ao atualizar o commit da esteira num projeto que já existe**, copie também o [`conferir`](modelo-java/conferir) novo. Sem isso, a CI funciona, mas o `./conferir` acusa relatório faltando.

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

## O que ela exige (Go)
As mesmas travas, com ferramentas prontas do mundo Go. O que muda:

| Trava | Ferramenta | Diferença para o Java |
| --- | --- | --- |
| Testes | `go test -race`, pelo gotestsum | também acusa corrida entre goroutines, e a ordem é sorteada para mostrar teste que depende de outro |
| Cobertura | a do próprio Go | 90% dos **comandos do projeto**, incluindo pacotes sem testes. A mutação verifica os desvios |
| Mutação | gremlins | 90%. Prazo (`10 * time.Second`) não conta, porque só um teste que esperasse o tempo passar perceberia |
| Análise do código | golangci-lint, com gosec, duplicação e formatação | a configuração vem **daqui** ([`golangci.yml`](golangci.yml)); um `.golangci.yml` no projeto não tem efeito |
| Arquitetura | depguard, dentro do golangci-lint | que pacote pode usar qual fica em `config/arquitetura.yml`, no projeto, e o arquivo é obrigatório |
| Atalhos | o juiz | nenhum `t.Skip`, `testing.Short`, `//nomutant`, `//line` nem arquivo escondido por `//go:build`. `//nolint` só com o nome da ferramenta e o motivo, e a quantidade aparece no resultado |
| Dependências | govulncheck | qualquer falha que o código **alcança** e já tem correção, inclusive na biblioteca padrão |

Avaliados e deixados de fora: gobco (desvios), sem versão nova desde março de 2024; go-test-coverage, que faria a conta da cobertura, mas aceita exclusão escrita no próprio código; osv-scanner, porque o
govulncheck é o oficial do Go e só acusa o que o projeto usa; go-arch-lint, porque o depguard já vem no golangci-lint.

## Projeto novo em Go
1. Copie o conteúdo de [`modelo-go/`](modelo-go) para o repositório. Ele já passa em tudo.
2. Troque `exemplo.com.br/app` pelo módulo do projeto (`go.mod`, `config/arquitetura.yml` e os `import`).
3. No `.gitlab-ci.yml`, troque os dois `VERSAO` pelo commit mais novo deste repositório.
4. Proteja no repositório: `.gitlab-ci.yml`, `config/` e `conferir`.
5. Os passos 5 e 6 do Java valem igual.

**Tempo e máquina.** A mutação é o job mais lento, e cresce com o projeto: num de 4,7 mil linhas, com 516 defeitos, 4 núcleos e 3 GB, levou 24 minutos (27/12/2026), quase tudo esperando teste que trava ou demora. Teste com prazo apertado falha em máquina cheia: espere pelo acontecimento, e não por um tempo fixo.
Teste que grava na pasta do projeto deixa a mutação muito mais lenta, porque ela passa a rodar um defeito por vez: use `t.TempDir()`.

**Go novo:** a versão vem da imagem do golangci-lint, em `go.yml`. Falha na biblioteca padrão se resolve atualizando a imagem lá e o commit no projeto.

## Projeto que não é um app Java nem Go
Rust e TypeScript ainda não têm esteira própria; para Rust, o que usar até lá está na seção 8 do [padrão de projeto](../docs/padrao-de-projeto.md). Num projeto Go com tela em TypeScript, o juiz avisa que não olhou a tela.

Inclua só o [`geral.yml`](geral.yml) (segredos e scripts) e acrescente um job com a prova que faz sentido ali. A ideia da mutação vale para qualquer projeto: estrague de propósito e veja se alguém percebe.

## Junto com o harness
O fluxo completo do harness (Intent, PRD, revisões) é para quando uma pessoa acompanha a entrega. Num projeto que a IA toca sozinha, a issue bem escrita faz o papel da Intent e do PRD, outra IA faz a revisão,
e a esteira é o conjunto de gates que o [`testing-standards.md`](../.ai/context/testing-standards.md) pede.

## O que ela não garante
- Que o código faz o que a pessoa queria: isso é a issue, a revisão e o uso.
- Que a regra escrita está certa. Se a regra veio errada, o teste prova a regra errada.
- Mutação não roda em código que só teste de integração toca: ele conta como não percebido. Ponha a regra em classe que dá para testar sozinha.

Testes do juiz: `python3 -B -m unittest discover -s scripts/tests -p 'test_*.py'`.
Os que plantam violações de verdade no juiz de Java pedem Java 21: `python3 -B -m unittest discover -s scripts/tests_java`.
