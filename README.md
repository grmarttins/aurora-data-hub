# Aurora Data Hub

> Do Outlook ao dashboard: pipeline end-to-end com Azure, Microsoft Fabric e IA.

Projeto de portfólio de **Analytics Engineering**. Cinco setores da *Distribuidora Aurora* (empresa fictícia) enviam planilhas `.xlsx` por e-mail para o gerente. O pipeline captura os anexos, valida com um agente de IA, transforma os dados em camadas (medalhão) no Microsoft Fabric e entrega um app interativo em Power BI.

## Problema de negócio

O gerente recebe, todo mês, planilhas de Vendas, Financeiro, RH, Logística e Marketing em formatos inconsistentes. Hoje ele consolida tudo à mão. O objetivo é:

- automatizar a ingestão dos anexos;
- rejeitar arquivos inválidos e avisar o remetente;
- cruzar os setores (por exemplo, vendas × entregas × marketing × custos);
- permitir que o gerente explore os dados e faça perguntas em linguagem natural.

## Arquitetura

![Arquitetura](docs/arquitetura.png)

> Diagrama editável: `docs/arquitetura.drawio` *(exportar do draw.io)*.

| # | Etapa | Tecnologia |
|---|---|---|
| 1 | Setores (remetentes) | Planilhas `.xlsx` enviadas por e-mail (Gmail) para o Outlook do gerente |
| 2 | Ingestão + Agente de IA | Azure Logic Apps, Azure AI Foundry (GPT) |
| 3 | Lakehouse (Medalhão) | Microsoft Fabric: OneLake, Notebooks PySpark, Data Pipeline, Warehouse |
| 4 | Consumo | Modelo semântico (Direct Lake), Power BI, Fabric App, Data Agent |
| 5 | Usuário | Gerente |
| T | Transversal | GitHub Actions, Purview, Key Vault + Entra ID, Azure Monitor + Data Activator |

### Fluxo

1. Cada setor envia o `.xlsx` para a caixa do gerente (pasta `aurora-entrada`).
2. O Logic Apps dispara a cada novo e-mail e salva o anexo.
3. O agente de IA identifica o setor, valida colunas e tipos e detecta anomalias.
   - **Válido:** segue para a camada Bronze.
   - **Inválido:** vai para quarentena e o remetente recebe um e-mail de retorno.
4. O Data Pipeline orquestra Bronze → Silver → Gold.
5. O modelo semântico alimenta o relatório, o Fabric App e o Data Agent.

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
- Arquivos com layout errado, vazios ou com valores inválidos (para testar o agente).

## Estrutura do repositório

```
.
├── data/raw/<setor>/          # planilhas geradas (entrada simulada)
├── scripts/
│   ├── gerar_dados.py         # gerador de dados sintéticos
│   ├── enviar_emails.py       # envio simulado pelos setores
│   ├── fabric_modelo.py       # baixa/envia o modelo (TMDL) e o relatório (PBIR) pela API REST do Fabric
│   └── relatorio_html.py      # gera o layout do relatório: medidas DAX com HTML/SVG animado (tabela _Html) e os visuais
├── notebooks/
│   ├── 01_bronze_ingestao.ipynb     # xlsx -> tabelas Delta bronze.* (Fabric)
│   └── 02_silver_transformacao.ipynb # limpeza, tipagem e deduplicação -> silver.*
├── sql/gold/                  # star schema no Warehouse (T-SQL)
├── docs/                      # diagramas e documentação
│   ├── ingestao-email.md      # passo a passo da ingestão automática
│   ├── modelo-semantico.md    # relacionamentos e medidas DAX (Direct Lake)
│   └── app-e-data-agent.md    # app do Power BI e Data Agent (passo a passo)
├── fabric/                    # definições dos itens do workspace (sincronizadas pela API REST)
│   ├── sm_aurora.SemanticModel/   # modelo semântico em TMDL (tabelas, relacionamentos, 38 medidas)
│   └── rel_aurora.Report/         # relatório Power BI (PBIR), ligado ao sm_aurora pelo ID
├── tutorial.md                # passo a passo para recriar o ambiente do zero (Azure + Fabric)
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

## Roadmap

- [x] Definir tema e arquitetura
- [x] Gerar dados sintéticos
- [x] Simular o envio por e-mail (`scripts/enviar_emails.py`)
- [x] Criar workspace e Lakehouse no Fabric (capacidade F2, Azure for Students)
- [x] Camada Bronze: notebook de carga incremental (`notebooks/01_bronze_ingestao.ipynb`)
- [x] Ingestão automática: Outlook → Logic Apps → Data Lake Gen2 → atalho OneLake (`docs/ingestao-email.md`)
- [x] Camada Silver: limpeza e padronização (`notebooks/02_silver_transformacao.ipynb`)
- [x] Camada Gold: star schema no Warehouse (`sql/gold/`)
- [x] Data Pipeline: Bronze → Silver → Gold, agendado diariamente (`pl_aurora_diario`)
- [x] Versionamento: modelo e relatório em `/fabric`, sincronizados pela API REST do Fabric (`scripts/fabric_modelo.py`); o Git integration com GitHub está desativado no tenant
- [x] Modelo semântico `sm_aurora` (Direct Lake): relacionamentos, medidas DAX e ajustes (`docs/modelo-semantico.md`)
- [x] Relatório Power BI `rel_aurora` (5 páginas, `fabric/rel_aurora.Report`)
- [x] Visual de app desktop: barra lateral, KPIs, gráficos e tabelas em HTML/SVG animado (visual HTML Content, `scripts/relatorio_html.py`)
- [x] Fabric App `Aurora Data Hub` publicado (audiência Gerência)
- [ ] Data Agent `da_aurora` (bloqueado: o tenant não libera a criação de agentes de dados)
- [ ] Logic Apps + agente de IA de validação
- [ ] CI/CD com GitHub Actions
- [ ] Governança, segurança e monitoramento

## Decisões de projeto

- **Dados sintéticos:** nenhuma informação real é usada.
- **Custo:** o trial de 60 dias do Fabric e o crédito de estudante Azure cobrem a construção. Depois, a capacidade F2 deve ser pausada quando não estiver em uso.
- **Remetente em Gmail:** o envio automatizado a partir de uma conta Outlook.com nova foi bloqueado pelo antispam da Microsoft, então o simulador passou a usar Gmail. O SMTP do Gmail recusou logins vindos da rede local, então o envio usa a Gmail API (HTTPS + OAuth), que também dispensa senhas no `.env`. A ingestão continua no Outlook do gerente.
- **Plano B de ingestão:** se o conector Outlook.com do Logic Apps não atender, usar Azure Function (Python) com a Microsoft Graph API.

## Autor

Gusttavo Martins
