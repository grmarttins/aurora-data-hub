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
| 1 | Setores (remetentes) | Planilhas `.xlsx` enviadas por Outlook |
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
│   └── enviar_emails.py       # envio simulado pelos setores
├── docs/                      # diagramas e documentação
├── projeto-cmp.pbip           # projeto Power BI (formato PBIP)
├── projeto-cmp.SemanticModel/
├── projeto-cmp.Report/
└── README.md
```

## Como executar

Pré-requisitos: Python 3.12+.

```bash
pip install pandas openpyxl faker msal requests python-dotenv
python scripts/gerar_dados.py
```

As planilhas são criadas em `data/raw/`.

### Envio por e-mail (teste)

Cinco contas Outlook fazem o papel dos setores e enviam para a caixa do gerente pela Microsoft Graph API.

1. No portal do Azure, crie um *app registration*:
   - tipo de conta: contas pessoais Microsoft;
   - plataforma: cliente móvel e desktop, com o redirecionamento `http://localhost`;
   - permissão delegada: Microsoft Graph `Mail.Send` (sem segredo do cliente).
2. Copie `.env.example` para `.env` e preencha os valores.
3. Rode o teste e, no navegador, entre com a conta do setor:

```bash
python scripts/enviar_emails.py --setor vendas
```

Por enquanto o script envia um e-mail sem anexo. O login de cada setor fica em `token_<setor>.json`, ignorado pelo Git.

## Roadmap

- [x] Definir tema e arquitetura
- [x] Gerar dados sintéticos
- [ ] Simular o envio por Outlook (`scripts/enviar_emails.py`)
- [ ] Criar workspace e Lakehouse no Fabric (trial)
- [ ] Camada Bronze: carga dos arquivos
- [ ] Camada Silver: limpeza e padronização (PySpark)
- [ ] Camada Gold: modelo dimensional (star schema)
- [ ] Modelo semântico + relatório Power BI
- [ ] Fabric App e Data Agent
- [ ] Logic Apps + agente de IA de validação
- [ ] CI/CD com GitHub Actions
- [ ] Governança, segurança e monitoramento

## Decisões de projeto

- **Dados sintéticos:** nenhuma informação real é usada.
- **Custo:** o trial de 60 dias do Fabric e o crédito de estudante Azure cobrem a construção. Depois, a capacidade F2 deve ser pausada quando não estiver em uso.
- **Plano B de ingestão:** se o conector Outlook.com do Logic Apps não atender, usar Azure Function (Python) com a Microsoft Graph API.

## Autor

Gusttavo Martins
