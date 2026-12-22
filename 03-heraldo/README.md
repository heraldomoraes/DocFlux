# DocFlux · 03 — Falhas e revisão
**Heraldo Moraes** · Orquestração de Workflow

[Vídeo com legendas em português, sem áudio, 1min20s](Heraldo_03.mp4) · [Relatório, comandos e roteiro](Relatorio_Heraldo.txt)

## Como o modelo tratou os documentos

| Arquivo | Valor | Resultado do modelo v1 |
| --- | ---: | --- |
| [05-teste-ml.pdf](evidencias/boleto.png) | R$ 643,20 | Boleto com 99,5% de confiança. Classificação automática. |
| [06-teste-ml.pdf](evidencias/ambiguo.png) | R$ 190,80 | Contrato com 58,4% de confiança. O limite de 76% exigiu revisão. |

O 06 mistura termos de contrato e de apólice. [Confirmei Contrato](evidencias/decisao.png) pela referência a cláusula e contrato e pela ausência de seguradora e número de apólice. A escolha é didática.

## Recuperação e quarentena

1. A falha temporária simulada em duvida.pdf acionou [Retry 1/2 no Prefect](evidencias/retry.png). A tarefa voltou a executar, encaminhou o documento para revisão e terminou com sucesso.
2. O fluxo isolou invalido.pdf após um erro de leitura. [Vinculei a nota fictícia 04-corrigido.pdf](evidencias/vinculo.png), de R$ 320,00, sem duplicar o valor.
3. A [auditoria](evidencias/auditoriaqua.png) preserva as duas decisões. O [histórico de lotes](evidencias/lotes.png) mantém as contagens anteriores às decisões manuais.

Todos os exemplos são fictícios. A demonstração foi executada localmente com Docker Compose.
