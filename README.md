# Aurora Data Hub

> Do Outlook ao dashboard, e de volta: pipeline end-to-end com Azure, Microsoft Fabric e Power BI.

Projeto de portfólio de **Analytics Engineering**. Cinco setores da *Distribuidora Aurora* (empresa fictícia) enviam planilhas `.xlsx` por e-mail para o gerente. O pipeline captura os anexos, transforma os dados em camadas (medalhão) no Microsoft Fabric e entrega um app em Power BI no qual o gerente confirma cada recebimento e envia análises aos setores com um clique.

## Problema de negócio

O gerente recebe, todo mês, planilhas de Vendas, Financeiro, RH, Logística e Marketing em formatos inconsistentes. Hoje ele consolida tudo à mão. O objetivo é:

- automatizar a ingestão dos anexos;
- registrar cada e-mail recebido e responder ao setor só depois que a gerência conferir;
- cruzar os setores (por exemplo, vendas × entregas × marketing × custos);
- apontar o que piorou em cada setor e mandar a análise ao gestor responsável.

## Arquitetura

![Arquitetura](docs/arquitetura-visao-geral.png)

> Diagramas editáveis em `docs/*.drawio` (abrem no [draw.io](https://app.diagrams.net)), com os ícones oficiais do Microsoft Fabric e do Azure.

| # | Etapa | Tecnologia |
|---|---|---|
| — | Setores (remetentes) | Planilhas `.xlsx` enviadas por e-mail para o Outlook do gerente (Gmail neste projeto; pode ser Outlook ou outro e-mail) |
| 1 | Captura e resposta | Azure Logic Apps (`la-aurora` e `la-aurora-envio`), Data Lake Gen2 |
| 2 | Dados (medalhão) | Microsoft Fabric: atalho OneLake, Lakehouse, notebooks PySpark, Data Pipeline, Warehouse (T-SQL) |
| 3 | Consumo e ação | Modelo semântico (Direct Lake), relatório Power BI, User Data Function (botões), Fabric App |
| — | Transversal | GitHub (código, TMDL e PBIR versionados), API REST do Fabric |

### Fluxo

**Entrada (diária)**
1. Cada setor envia o `.xlsx` para a caixa do gerente (pasta `aurora`).
2. O `la-aurora` dispara a cada novo e-mail, salva o anexo no Data Lake e grava um registro do e-mail.
3. O `pl_aurora_diario` roda Bronze → Silver → Gold; no fim, a Gold recalcula os insights por setor.
4. O modelo semântico (Direct Lake) atualiza o relatório e o Fabric App.

**Confirmação** (página Recebimentos)
1. O gerente escolhe o e-mail, revisa o rascunho e clica **Confirmar e enviar**.
2. A função `udf_aurora` grava a confirmação na Gold e deixa um pedido de envio no Data Lake.
3. O `la-aurora-envio` responde ao setor na mesma conversa, em até 1 minuto.

**Insights** (página Insights)
1. Dois indicadores por setor são comparados com a média dos meses anteriores (no Financeiro, com o orçado).
2. O gerente vê os alertas e clica **Enviar ao gestor**: a análise segue por e-mail pelo mesmo caminho.

## Dados

Os dados são sintéticos, gerados por `scripts/gerar_dados.py` (seed fixa, reproduzível).

| Setor | Conteúdo | Linhas (aprox.) |
|---|---|---|
| `vendas` | Pedidos, itens, clientes, vendedores, canais, descontos | 11 mil |
| `logistica` | Entregas ligadas ao `pedido_id`, transportadoras, prazos, frete | 4 mil |
| `financeiro` | Orçado × realizado, centros de custo, status de pagamento | 3 mil |
| `rh` | Headcount, salários, desligamentos, faltas, avaliação | 1,3 mil |
| `marketing` | Campanhas, investimento, impressões, leads, conversões | 1,4 mil |

Período: jan a nov/2026, um arquivo por setor por mês (55 arquivos), mais 3 arquivos inválidos em `data/raw/_arquivos_invalidos/`.

### Problemas de qualidade injetados (de propósito)

- Linhas duplicadas e valores nulos.
- Nomes de cliente em maiúsculas e com espaços sobrando.
- Datas de vendas em mar, jun e set gravadas como texto `dd/mm/aaaa`.
- Logística em abr e jul com a coluna de frete renomeada para `Frete (R$)`.
- Arquivos com layout errado, vazios ou com valores inválidos (para testar a validação).

## Estrutura do repositório

```
.
├── data/raw/<setor>/          # planilhas geradas (entrada simulada)
├── scripts/
│   ├── gerar_dados.py         # gerador de dados sintéticos
│   ├── enviar_emails.py       # envio simulado pelos setores
│   ├── fabric_modelo.py       # baixa/envia o modelo (TMDL), o relatório (PBIR) e a função (UDF) pela API REST do Fabric
│   └── relatorio_html.py      # gera o layout do relatório: medidas DAX com HTML/SVG animado (tabela _Html), visuais e botões
├── notebooks/
│   ├── 01_bronze_ingestao.ipynb     # xlsx -> tabelas Delta bronze.* (Fabric)
│   └── 02_silver_transformacao.ipynb # limpeza, tipagem e deduplicação -> silver.*
├── logicapp/                  # definições dos Logic Apps la-aurora e la-aurora-envio
├── sql/gold/                  # star schema, registros, confirmações e insights no Warehouse (T-SQL)
├── docs/                      # diagrama de arquitetura (draw.io e PNG) e logo
├── fabric/                    # definições dos itens do workspace (sincronizadas pela API REST)
│   ├── sm_aurora.SemanticModel/   # modelo semântico em TMDL (17 tabelas, 21 relacionamentos, medidas)
│   ├── rel_aurora.Report/         # relatório Power BI (PBIR), ligado ao sm_aurora pelo ID
│   └── udf_aurora.UserDataFunction/ # função Python dos botões do painel
└── README.md
```

## Como executar

Pré-requisitos: Python 3.12+.

```bash
pip install pandas openpyxl faker python-dotenv google-api-python-client google-auth-oauthlib
python scripts/gerar_dados.py
```

As planilhas são criadas em `data/raw/`.

### Envio por e-mail (simulação dos setores)

Uma conta Gmail faz o papel dos cinco setores, diferenciados pelo nome de exibição e pelo assunto, e envia para a caixa Outlook do gerente pela **Gmail API** (OAuth 2.0, escopo `gmail.send`). Em produção, cada setor usaria o próprio e-mail corporativo.

> **Gmail foi uma escolha deste projeto, não um requisito.** O envio automático por uma conta Outlook.com nova foi bloqueado pelo antispam da Microsoft (veja as [Decisões de projeto](#decisões-de-projeto)), por isso o simulador usa Gmail e a configuração abaixo é do Google. Você pode usar o **Outlook** ou qualquer outro e-mail como remetente: a ingestão só depende de a mensagem chegar na caixa do gerente com a planilha `.xlsx` anexada e o assunto no formato `[Aurora][<Setor>] Relatório <AAAA-MM>` (ex.: `[Aurora][Vendas] Relatório 2026-01`). Nesse caso, pule a configuração do Google e envie os arquivos de `data/raw/<setor>/` pelo seu próprio e-mail.

Configuração do Gmail (só se for usar o simulador):

1. No [Google Cloud Console](https://console.cloud.google.com/):
   - crie um projeto e ative a **Gmail API**;
   - configure a tela de consentimento OAuth como **Externo**, em modo de teste, e adicione a conta remetente como usuário de teste;
   - crie uma credencial **ID do cliente OAuth** do tipo **App para computador** e baixe o JSON como `client_secret.json` na raiz do projeto.
2. Copie `.env.example` para `.env` e preencha `GMAIL_REMETENTE` e `EMAIL_GERENTE`.
3. Simule e depois envie. Na primeira vez, o navegador abre para autorizar:

```bash
python scripts/enviar_emails.py --setor vendas --mes 2026-01
python scripts/enviar_emails.py --setor vendas --mes 2026-01 --enviar
```

Sem `--setor`, são enviados os cinco arquivos do mês. O login fica em `token_gmail.json`; `client_secret.json` e o token são ignorados pelo Git. Em modo de teste, o Google expira o login a cada 7 dias, e o script pede autorização de novo.

## CI/CD

![CI/CD com GitHub Actions](docs/cicd.png)

- **CI** (`.github/workflows/ci.yml`): a cada push e pull request, o job `validar` compila o Python, valida os JSON, roda o gerador do relatório, checa os notebooks com o Ruff e procura segredos com o gitleaks. A `main` é protegida por ruleset: o merge só é liberado com o CI aprovado.
- **CD** (`.github/workflows/cd-logicapps.yml`): a cada merge que muda `logicapp/`, o GitHub entra no Azure por OIDC (identidade gerenciada, sem senha guardada) e publica os dois Logic Apps. O deploy dos itens do Fabric segue pelo `scripts/fabric_modelo.py`, porque o tenant da faculdade não permite registrar aplicativos.

### O que cada um cobre

O CI e o CD só enxergam o que está no repositório. Mudanças feitas direto no Fabric (navegador) entram no GitHub quando são baixadas com `scripts/fabric_modelo.py baixar` (relatório e modelo) ou exportadas (notebooks).

| Arquivo alterado | CI | CD |
|---|---|---|
| Relatório (`fabric/rel_aurora.Report/`) | valida os JSON e roda o gerador do relatório | não publica no Fabric |
| Modelo semântico (`fabric/sm_aurora.SemanticModel/`) | valida os `.json` (os `.tmdl` não são checados) | não publica no Fabric |
| Função dos botões (`fabric/udf_aurora.UserDataFunction/`) | compila o Python e valida o `definition.json` | não publica no Fabric |
| Notebooks (`notebooks/*.ipynb`) | checa sintaxe e nomes não definidos (Ruff) e barra notebook salvo com saídas | não publica no Fabric |
| Logic Apps (`logicapp/*.json`) | valida os JSON | publica no Azure |

### Benefícios

**CI**

| Benefício | Exemplo no projeto |
|---|---|
| Pegar erro antes de chegar ao Fabric | Um `SyntaxError` no `function_app.py` já derrubou os botões do painel, porque a publicação no Fabric não valida o Python. Hoje o CI barra isso no pull request. |
| Proteger os arquivos gerados | O relatório tem 170 JSON; uma vírgula errada e o Fabric recusa a importação. O CI valida todos a cada mudança. |
| Garantir que o gerador funciona | O `relatorio_html.py` tem cerca de 1.100 linhas. Se uma alteração quebrar o script, o erro aparece no pull request, e não na hora de regenerar o painel. |
| Evitar vazamento de segredos | O projeto lida com chave do Storage, token do Gmail e `client_secret.json`. O gitleaks e o bloqueio de arquivos proibidos impedem que eles cheguem ao repositório público. |
| Pegar erro nos notebooks antes do pipeline | Um nome digitado errado (`ORIGEN` em vez de `ORIGEM`) só apareceria quando o `pl_aurora_diario` rodasse de madrugada. O Ruff acusa no pull request, e o CI também barra notebook salvo com saídas, que podem conter dados das planilhas. |
| Histórico confiável | Com o ruleset, nada entra na `main` sem passar pelo CI, e cada mudança tem um pull request mostrando o que mudou. |

**CD**

| Benefício | Por que importa |
|---|---|
| Repositório como fonte da verdade dos Logic Apps | Ninguém edita no portal do Azure: mudou o JSON no Git e fez o merge, o Azure fica igual ao repositório. |
| Deploy sem senha | O login por OIDC não guarda segredo de longa duração no GitHub; se o repositório vazar, não há chave do Azure para roubar. |
| Menor privilégio | A identidade só mexe nos Logic Apps do grupo de recursos; não consegue apagar o storage nem a capacidade. |
| Configuração separada do código | O ID da pasta do Outlook fica num secret e é injetado na hora do deploy; o código público não expõe dados da conta. |

**Limite atual:** o relatório, o modelo e os notebooks dependem de baixar e publicar manualmente (`scripts/fabric_modelo.py`), porque o tenant não permite entidade de serviço para o Fabric. O CI checa o código dos notebooks, mas não os executa: erros que dependem dos dados (coluna que não existe, tabela vazia) só aparecem no Fabric.

## Roadmap

- [x] Definir tema e arquitetura
- [x] Gerar dados sintéticos
- [x] Simular o envio por e-mail (`scripts/enviar_emails.py`)
- [x] Criar workspace e Lakehouse no Fabric (capacidade F2, Azure for Students)
- [x] Camada Bronze: notebook de carga incremental (`notebooks/01_bronze_ingestao.ipynb`)
- [x] Ingestão automática: Outlook → Logic Apps → Data Lake Gen2 → atalho OneLake
- [x] Camada Silver: limpeza e padronização (`notebooks/02_silver_transformacao.ipynb`)
- [x] Camada Gold: star schema no Warehouse (`sql/gold/`)
- [x] Data Pipeline: Bronze → Silver → Gold, agendado diariamente (`pl_aurora_diario`)
- [x] Versionamento: modelo e relatório em `/fabric`, sincronizados pela API REST do Fabric (`scripts/fabric_modelo.py`); o Git integration com GitHub está desativado no tenant
- [x] Modelo semântico `sm_aurora` (Direct Lake): relacionamentos, medidas DAX e ajustes
- [x] Relatório Power BI `rel_aurora` (8 páginas, `fabric/rel_aurora.Report`)
- [x] Visual de app desktop: barra lateral, KPIs, gráficos e tabelas em HTML/SVG animado (visual HTML Content, `scripts/relatorio_html.py`)
- [x] Fabric App `Aurora Data Hub` publicado (audiência Gerência)
- [x] Registro dos e-mails e resposta ao setor só após a confirmação da gerência (página Recebimentos + `udf_aurora` + `la-aurora-envio`)
- [x] Insights por setor com envio ao gestor pelo botão (página Insights)
- [x] CI/CD com GitHub Actions (CI com ruleset na `main`; CD dos Logic Apps por OIDC)
- [x] Validar os notebooks no CI (Ruff + bloqueio de saídas salvas)
- [x] Governança, segurança e monitoramento

## Decisões de projeto

- **Dados sintéticos:** nenhuma informação real é usada.
- **Custo:** o trial de 60 dias do Fabric e o crédito de estudante Azure cobrem a construção. Depois, a capacidade F2 deve ser pausada quando não estiver em uso.
- **Remetente em Gmail:** o envio automatizado a partir de uma conta Outlook.com nova foi bloqueado pelo antispam da Microsoft, então o simulador passou a usar Gmail. O SMTP do Gmail recusou logins vindos da rede local, então o envio usa a Gmail API (HTTPS + OAuth), que também dispensa senhas no `.env`. A ingestão continua no Outlook do gerente.
- **Plano B de ingestão:** se o conector Outlook.com do Logic Apps não atender, usar Azure Function (Python) com a Microsoft Graph API.

## Autor

Gusttavo Martins
