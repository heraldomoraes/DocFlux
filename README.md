# DocFlux | Triagem incremental de documentos

## Demonstração individual de Heraldo Moraes

[Vídeo de 1min20s com legendas em português e sem áudio](03-heraldo/Heraldo_03.mp4) · [Relatório e evidências de falhas e revisão](03-heraldo/README.md)

Este trecho individual integra a apresentação de DocFlux. O pitch completo da equipe é uma entrega separada.


Projeto final de Orquestração de Workflow • Iara, Igor e Heraldo

**Vídeo de 5 a 10 minutos** — pendente de gravação. Antes de entregar, substitua esta frase pelo link e pelas instruções de acesso. Teste em uma janela anônima ou com a conta autorizada.

## Problema e escopo

Uma equipe recebe PDFs em uma pasta. Há cópias com nomes diferentes, documentos incompletos e arquivos ilegíveis. O objetivo é reduzir a conferência repetitiva e separar as exceções sem duplicar os resultados. O exemplo usa somente dados sintéticos, sem uma API paga. O tema escolhido é arquitetura Medalhão com ingestão incremental por conteúdo.

## Comecem aqui

No Windows, extraiam a pasta inteira, abram o Docker Desktop com containers Linux e executem INICIAR_WINDOWS.cmd. O script inicia os serviços locais e aguarda as interfaces. Para parar sem apagar os volumes, usem PARAR_WINDOWS.cmd. No Linux usem bash iniciar.sh. Os comandos manuais estão abaixo.

Para ver a cópia compartilhada do portal, usem o link individualmente autorizado pela Iara e dados fictícios. Os botões do Prefect e do MLflow apontam para o computador de quem clica, por isso usem esses botões apenas na instalação local.

## Executar do zero

Em uma máquina com Docker Engine e Compose v2.20 ou superior, entre na pasta que contém compose.yaml. A primeira construção baixa a imagem Python e as dependências. Para facilitar a reprodução, use Linux x86-64.

```bash
docker compose config -q
docker compose build prefect
docker compose up -d --no-build
docker compose ps
docker compose logs -f fluxo
```

Aguarde o servidor Prefect ficar saudável e o primeiro lote terminar. Ctrl+C encerra a visualização do log. A primeira inicialização gera dez PDFs. Um temporizador em Python chama o fluxo Prefect, aguarda o término e espera 30 segundos antes do próximo lote. Assim as execuções não se sobrepõem. O painel tem um botão de atualização.

- [MLflow](http://127.0.0.1:15051) — veja o experimento DocFlux - Classificacao e o modelo docflux-documentos em Models.
- [Painel](http://127.0.0.1:18512) — indicadores, categorias, revisões e lotes.
- [Prefect](http://127.0.0.1:14221) — em Runs, abra uma execução para ver tarefas, estados e logs. O gatilho é externo ao agendador do servidor. Consulte Runs, sem depender de Deployments.
Os serviços devem permanecer restritos ao ambiente local.
- Para interromper, use `docker compose stop`. Para retomar, use `docker compose start`. Os volumes dados e historico mantêm os resultados e os metadados do Prefect. Não remova esses volumes para preservar o histórico.

## Arquitetura

```mermaid
flowchart TD
 A[Pasta de entrada] --> B[Prefect lista os PDFs]
 B --> C{Conteúdo conhecido?}
 C -->|Sim| D[Contabilizar repetição]
 C -->|Não| E[Bronze • PDF original]
 E --> F[Silver • extração e normalização]
 F -->|Erro de leitura| G[Quarentena]
 T[Prefect • treinamento] --> R[MLflow • champion]
 R --> M[Classificar com TF-IDF]
 F -->|Texto| M
 M --> H{Critérios atendidos?}
 H -->|Não| I[Revisão humana]
 H -->|Sim| J[Gold • totais por categoria]
 J --> K[Streamlit]
 I --> K
 G --> K
```

1. **Bronze** mantém o original em data/bronze por SHA-256. O conteúdo é lido para calcular a chave em cada passagem. Extração e classificação só ocorrem para conteúdo novo. Alterações binárias criam versões distintas e não apagam as anteriores.
2. **Silver** usa pypdf e normaliza espaços. O modelo sugere uma categoria. Se o registro ou o modelo falhar, as regras originais assumem a classificação e a inferência registra Contingência. O primeiro valor em reais é guardado em centavos. Empate ou valor ausente exige revisão. O SQLite guarda os registros individuais em documentos. Texto ausente, arquivo protegido, mais de 20 páginas ou erro de leitura tratado levam à quarentena.
3. **Gold** é uma visão SQL que agrupa apenas classificados por tipo e soma seus valores. A tabela lotes registra o ID de execução e as contagens. Compare o ID com o Prefect. Datas armazenadas em UTC e exibidas em horário de Brasília.

## Decisões e limites

Prefect permite reutilizar funções Python e coordenar tarefas, retentativas e rastreamento, sem um pool distribuído. A alternativa Airflow seria útil em um ambiente com muitas DAGs. O SQLite atende à baixa concorrência desta demonstração. O painel e o fluxo compartilham o volume, com gravações curtas serializadas pelo banco. Prefect mantém seu próprio banco separado. Para maior concorrência, avaliar PostgreSQL. As regras de contingência exigem ao menos duas expressões e uma única categoria vencedora.

A chave primária e INSERT ON CONFLICT evitam duplicidade. Cada documento é confirmado separadamente. Em caso de falha parcial, a repetição preserva os já gravados. O resumo de lote só é gravado ao final. A Bronze e o banco não formam uma transação única. Falhas de infraestrutura nas tarefas admitem duas novas tentativas após três segundos cada. Erros de PDF previstos são resultados de negócio, sem interromper o lote. Os arquivos permanecem na entrada, então a contagem de repetidos é por execução. Corrija um PDF em quarentena e envie uma nova versão. Use somente arquivos confiáveis, pequenos e sintéticos. Sem OCR, validação fiscal ou suporte a dados reais sensíveis.

## Modelagem e MLOps

![Relatório no portal](DocFlux_ML.png)

O fluxo docflux-treinamento gera 1.500 textos sintéticos, 300 por classe. Os dez formatos de texto são divididos por grupo antes da vetorização. Seis formatos compõem o treino, dois a validação e dois o teste. O código verifica se há exemplos idênticos após retirar números. Os grupos compartilham vocabulário. As frases de ruído foram incluídas para representar referências a outros tipos de documento. Os dados não vêm de clientes. Não há reaprendizado automático com revisões.

Com semente 2027, cada candidato usa TF-IDF de palavras e pares de palavras. A seleção maximiza F1 macro na validação para dar o mesmo peso às cinco categorias. O vencedor é ajustado de forma determinística apenas nos 900 textos de treino, avaliado ao final em 300 textos de teste e registrado em formato skops. A publicação verifica o carregamento e a forma das probabilidades antes de atribuir o alias champion. O fluxo salva a versão usada em cada nova previsão. Os 293 acertos em 300 exemplos no ensaio local medem o texto sintético antes do encaminhamento para revisão. Não representam a precisão de leitura de PDFs reais.

Na primeira inicialização o serviço fluxo treina automaticamente se faltar o alias. Para um novo ciclo explícito, execute `docker compose exec fluxo python treinar.py`. Cada execução promove a versão vencedora do ciclo, sem comparação com a versão anterior. O modelo é consultado no primeiro documento novo de cada lote e recarregado se a versão mudar. A indisponibilidade em tempo de execução leva a regras locais. Documentos já persistidos não recebem uma segunda inferência automática.

A aprovação automática exige probabilidade estimada de pelo menos 76%, duas expressões da classe e valor legível. O limite é uma escolha didática. O SVM utiliza calibração com três divisões internas. A classificação manual pode alterar o resultado atual, mas a sugestão e a confiança originais permanecem registradas.

Envie 05-teste-ml.pdf e 06-teste-ml.pdf em Enviar PDFs. Confira a previsão de boleto e o encaminhamento do documento ambíguo para revisão. Na página Inteligência artificial, consulte as abas de comparação, matriz e uso no portal. Execute apenas com registros e artefatos de confiança. A interface local do MLflow também permite alterar o registro.

## Demonstração reproduzível

Parta de um volume novo e aguarde cada execução antes de iniciar outra. O botão de atualização do painel somente relê os dados.

| Etapa | Resultado esperado |
|---|---|
| Primeiro lote | 10 únicos, 10 classificados, 2 por categoria |
| Repetição | 10 repetidos e nenhum novo |
| Extras | 11 repetidos, 1 revisão e 1 quarentena. Total de 12 únicos |
| Nova repetição | 13 repetidos, 12 únicos no banco |

```bash
docker compose exec -e DOCFLUX_ML=0 fluxo python -m unittest -v
docker compose exec fluxo python documentos.py --extras
docker compose exec fluxo touch data/simular-falha
docker compose logs --tail 80 fluxo
```

Os extras introduzem uma cópia renomeada, um PDF ambíguo e um inválido. O marcador simula uma falha transitória na próxima tarefa tratar. Confira Retry 1/2 e a recuperação no histórico. Se o agendamento consumiu os extras antes da gravação, abra o lote correspondente na interface. Para inserir um arquivo adicional use `docker compose cp exemplo.pdf fluxo:/app/data/entrada/exemplo.pdf` com permissão de leitura. Para editar a aplicação, refaça o build.

## Entrega

Confira o acesso do professor antes da entrega.

## Portal e demonstração para a turma

![Visão geral com dados sintéticos, após os extras](DocFlux_Portal.png)

Em uma instalação nova, executem a demonstração de extras antes dos testes manuais para reproduzir as contagens do guia. Se alguém já usou os arquivos no portal compartilhado, eles podem aparecer como repetidos. Os documentos 07 e 08 são exemplos adicionais para Igor e Heraldo, respectivamente.

1. Extraia o ZIP também no computador usado para gravar. Em **Enviar PDFs**, escolha 01-boleto.pdf e 02-copia.pdf da pasta demonstracao. São cópias idênticas. Só uma entra na fila, mesmo se trocar o nome. A página acompanha o último envio a cada cinco segundos enquanto estiver aberta.
2. Em **Documentos**, localize o boleto, navegue pela prévia, abra o texto e confira o valor de R$ 850,45. Os filtros de nome, categoria e situação afetam o CSV. O portal permite até dez PDFs por envio de até 5 MB cada. Arquivos com cabeçalho inválido são recusados pelo portal. A quarentena do fluxo é testada com o gerador de extras.
3. Envie 03-revisao.pdf. Depois do próximo lote, selecione o arquivo em **Revisão**. O exemplo de instrumento particular tem apenas uma pista de contrato. Confirme Contrato, 430,00, responsável e justificativa. O resultado atual muda na visão Gold. O registro do lote anterior permanece igual.
4. Envie 04-corrigido.pdf. Após a classificação, em **Quarentena**, escolha invalido.pdf e associe a nota de R$ 320,00 como substituta fictícia. Confira o nome e o conteúdo antes de confirmar. A associação é manual e não verifica equivalência documental. O arquivo problemático fica no histórico, mas sai da lista de pendências. A substituição não soma o valor duas vezes.
5. Consulte **Auditoria** para ver as decisões e **Execuções** para comparar os lotes. O responsável é autodeclarado. Eventos são persistidos no SQLite, sem assinatura nem garantia de imutabilidade. Não há autenticação própria. Use somente em ambiente privado com PDFs sintéticos de confiança. Mantenha a interface protegida e sem exposição direta à internet.

Execute `bash verificar.sh` na pasta do projeto para testar as interfaces, os 15 testes automatizados e dois lotes.  Antes de publicar, confira o acesso ao vídeo e ao repositório. Para interromper apenas esta versão, use `docker compose stop` nesta pasta.
