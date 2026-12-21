# Tutorial: montar o Aurora Data Hub do zero

Passo a passo para recriar o ambiente (Azure + Microsoft Fabric) do zero, criando cada item à mão. Escrito durante a migração para a conta da faculdade, em dez/2026, e atualizado a cada etapa concluída.

> **Status:** etapas 1 a 11 e 14 concluídas (capacidade, workspace, lakehouse, Data Lake, atalho, Logic App gravando por setor com registro, envio da confirmação pela gerência (função `udf_aurora` + tabela `gold.confirmacoes`), notebooks Bronze e Silver, Warehouse com a Gold e os insights por setor, pipeline, modelo semântico, relatório com as páginas Recebimentos e Insights e seus botões, Fabric App, diagrama de arquitetura). Etapa 12 (Data Agent) bloqueada por configuração do tenant da faculdade. As seguintes estão como roteiro e serão detalhadas quando forem executadas.

![Arquitetura](docs/arquitetura.png)

> Visão geral do que este tutorial monta. Como atualizar o diagrama: etapa 14.

## 📋 Antes de começar

| Item | Observação |
|---|---|
| Conta | **A mesma conta (ou o mesmo tenant) no Azure e no Fabric.** A capacidade criada no Azure só aparece no Fabric do mesmo tenant do Microsoft Entra ID. |
| Assinatura Azure | Azure for Students (crédito de estudante, sem cobrança no cartão enquanto não houver upgrade). |
| Repositório | `grmarttins/aurora-data-hub` no GitHub, branch `main`, itens do Fabric na pasta `fabric/`. |
| Capacidade | **Paga, F2 ou maior.** A capacidade de avaliação (trial) não permite Copilot nem Data Agent. |

✅ **Conferir o tenant:** 🧵 **? → Sobre o Fabric → ID do locatário** e ☁️ **Microsoft Entra ID → Visão geral → ID do locatário**. Os dois precisam ser iguais.

---

## ☁️ 1. Capacidade Fabric F2 no Azure

### 1.1 Registrar o provedor de recursos

Sem isso, o formulário de criação mostra *"Unable to retrieve the quota limit… Ensure the Microsoft.Fabric resource provider is registered"*.

1. ☁️ **Assinaturas → Azure for Students → Provedores de recursos**.
2. Buscar `Microsoft.Fabric` → selecionar → **Registrar**.
3. ✅ Status **Registered** (1 a 2 min).

### 1.2 Criar a capacidade

☁️ **Microsoft Fabric → + Criar**.

| Campo | Valor |
|---|---|
| Subscription | Azure for Students |
| Resource group | **Create new** → `rg-aurora-data-hub` |
| Capacity name | `fabauroraf2` (só letras minúsculas e números) |
| Region | **Brazil South** |
| Size | **Change size → F2** (2 capacity units) |
| Overage protection | **Off** ⚠️ com On, o excedente acima da F2 é cobrado à parte |
| Capacity administrator | a conta que será usada no Fabric |
| Tags (opcional) | `projeto` = `aurora-data-hub` |

**Review + create → Create.** ✅ Implantação em cerca de 2 minutos. 💰 A cobrança começa a partir daí.

### 💰 1.3 Custo de referência (Brazil South, dez/2026)

| Modo | Preço |
|---|---|
| Pago por uso | US$ 0,28 por CU/hora → **F2 = US$ 0,56/h** (≈ US$ 409/mês ligada 24/7) |
| Reserva 1 ano | US$ 2.916/ano para F2 (≈ US$ 243/mês) |
| OneLake (hot) | US$ 0,0407 por GB/mês |

Fonte: API de preços do Azure (`prices.azure.com/api/retail/prices`, serviço *Microsoft Fabric*, região `brazilsouth`). Cobrança em dólar: no cartão brasileiro entram câmbio e IOF.

### 1.4 Orçamento e alerta de gasto

1. ☁️ **Gerenciamento de Custos → Orçamentos → + Adicionar**.
2. Name `orcamento-aurora`, Reset period **Monthly**, Amount **20** (US$).
3. Opcional: **Add filter → Resource group → `rg-aurora-data-hub`**.
4. **Next** → alertas do tipo **Actual** em **50%, 80% e 100%** → seu e-mail → **Create**.

⚠️ O orçamento **só avisa**, não pausa nada. Na Azure for Students, o limite real é o crédito: quando acaba, os recursos são desligados e nada é cobrado (salvo upgrade para pago por uso). Saldo do crédito: portal → **Educação**.

### ⏸️ 1.5 Pausar e retomar

- **Pausar:** ☁️ **Microsoft Fabric → `fabauroraf2` → Visão geral → Pausar**.
- **Retomar:** ☁️ **Microsoft Fabric → `fabauroraf2` → Visão geral → Retomar** (cerca de 1 minuto).
- Pausada: sem cobrança de computação, mas o workspace fica inacessível (relatório, app, agente) e o pipeline diário não roda.
- ⚠️ **Regra:** pausar sempre ao terminar de usar.

---

## 🧵 2. Workspace no Fabric

1. Retomar a `fabauroraf2` no Azure, se estiver pausada.
2. Entrar em app.fabric.microsoft.com com a conta do mesmo tenant (de preferência em janela anônima, para não misturar contas).
3. ✅ Conferir a capacidade: 🧵 **Engrenagem → Portal de administração → Configurações de capacidade → Capacidade da Malha**. A `fabauroraf2` deve aparecer.
   - 🛠️ Se só aparecer o botão **Comprar**, a capacidade está em outro tenant (ver *Antes de começar*).
   - 🛠️ Se a capacidade aparecer mas não puder ser usada: **`fabauroraf2` → Permissões de colaborador** → adicionar a conta.
4. 🧵 **Workspaces → + Novo workspace**:

| Campo | Valor |
|---|---|
| Nome | `aurora-data-hub` |
| Descrição | Pipeline end-to-end: Outlook → Azure → Fabric → Power BI |
| **Avançado → Modo de licença** | **Fabric** → `fabauroraf2` |

5. **Aplicar**.
6. ✅ Anotar o ID do workspace, que está na URL: `…/groups/<id-do-workspace>/list…`.

> Os itens são criados à mão, na ordem do fluxo dos dados (etapas 3 a 12). O Git entra no fim (etapa 13).

---

## 🧵 3. Lakehouse `lh_aurora`

Recebe os arquivos brutos (pasta `Files`) e guarda as tabelas Delta das camadas Bronze e Silver.

1. 🧵 **Workspace `aurora-data-hub` → + Novo item → Lakehouse**.

| Campo | Valor |
|---|---|
| Nome | `lh_aurora` |
| **Esquemas do Lakehouse** | ✅ marcado |

2. **Criar**.
3. ✅ O lakehouse abre com as pastas **Tables** (esquema `dbo`) e **Files**.

> ⚠️ Os esquemas não podem ser ativados depois. Sem eles, os notebooks falham em `CREATE SCHEMA` e nas tabelas `bronze.*` e `silver.*`.

## ☁️ 4. Data Lake Gen2 e atalho OneLake

O Logic App não grava direto no OneLake. Ele grava num Data Lake Gen2, e o `lh_aurora` enxerga esse Data Lake por um atalho, sem copiar os dados.

> ⚠️ A conta de armazenamento e o Logic App precisam estar na **mesma assinatura e tenant** da capacidade. Na montagem original eles estavam em outra conta e tiveram de ser recriados.

### 4.1 ☁️ Criar a conta de armazenamento (Data Lake Gen2)

1. ☁️ **Contas de armazenamento → + Criar**.
2. Aba **Básico**:

| Campo | Valor |
|---|---|
| Assinatura | Azure for Students |
| Grupo de recursos | `rg-aurora-data-hub` |
| Nome da conta de armazenamento | ex.: `staurorahub2026` — ⚠️ o nome é **único no mundo**; se já existir (inclusive em outra conta sua), use outro, ex.: `stauroraedu2026` |
| Região | **Brazil South** |
| Serviço primário | Armazenamento de Blobs do Azure ou Azure Data Lake Storage Gen2 |
| Desempenho | Standard |
| Redundância | LRS |

3. Aba **Avançado** → ✅ **Habilitar namespace hierárquico**. ⚠️ É isso que faz a conta ser Data Lake Gen2, e não dá para ligar depois.
4. **Revisar + criar → Criar**.
5. ☁️ **`<conta>` → Armazenamento de dados → Contêineres → + Contêiner** → nome `entrada-email` → **Criar**.
6. 💰 Custo: centavos por mês com esse volume.

### 4.2 Onde encontrar os valores do atalho

| Valor | Onde encontrar |
|---|---|
| **URL** | ☁️ **`<conta>` → Configurações → Pontos de extremidade → Data Lake Storage** (formato `https://<conta>.dfs.core.windows.net`) |
| **Chave da conta** | ☁️ **`<conta>` → Segurança + rede → Chaves de acesso → key1 → Mostrar → copiar** |

> ⚠️ A chave dá acesso total à conta: cole só no Fabric e no Logic App, nunca no repositório.

### 4.3 🧵 Criar o atalho

1. 🧵 **`lh_aurora` → Files → ⋯ → Novo atalho → Azure Data Lake Storage Gen2**.
2. Conexão: URL e chave da tabela 4.2, tipo de autenticação **Chave da conta**, nome `conn-<conta>`.
3. **Avançar** → marcar o contêiner `entrada-email` → **Avançar → Criar**.
4. ✅ Aparece `Files/entrada-email` com ícone de link (vazia até o Logic App gravar os primeiros arquivos).

> 🛠️ Se o contêiner não aparecer no assistente: conferir se ele existe (☁️ **`<conta>` → Armazenamento de dados → Contêineres**), se a URL é da conta nova e se **Namespace hierárquico** está **Habilitado** em ☁️ **`<conta>` → Visão geral**.

### 4.4 ☁️ Logic App de ingestão

O Logic App vigia uma pasta do Outlook do gerente e grava cada anexo `.xlsx` em `entrada-email/<setor>/`. O setor sai do assunto do e-mail (`[Aurora][Vendas] Relatório 2026-01` → `vendas`).

#### 4.4.1 💻 Regra no Outlook (conta do gerente)

1. **Outlook.com → Configurações → Email → Regras → + Adicionar nova regra**.
2. Uma única regra:

| Campo | Valor |
|---|---|
| Condição | Assunto inclui `[Aurora]` |
| Ação | Mover para a pasta `aurora` (criar a pasta se não existir) |
| Parar de processar mais regras | ✅ marcado |

#### 4.4.2 ☁️ Criar o recurso

1. ☁️ **Aplicativos Lógicos → + Adicionar**.
2. Formulário:

| Campo | Valor |
|---|---|
| Plano | **Consumo** (💰 cobrado por execução; Standard tem custo fixo) |
| Assinatura | Azure for Students |
| Grupo de recursos | `rg-aurora-data-hub` |
| Nome | `la-aurora-ingestao-email` |
| Região | **Brazil South** (a mesma do storage) |

3. **Revisar + criar → Criar → Ir para o recurso**.
4. ☁️ **`la-aurora-ingestao-email` → Ferramentas de desenvolvimento → Designer do aplicativo lógico**.

#### 4.4.3 Gatilho Outlook.com

1. **Adicionar um gatilho** → buscar `Outlook.com` → **Quando chega um novo email (V2)** (*When a new email arrives (V2)*).
2. **Entrar** com a conta do gerente (a mesma do `EMAIL_GERENTE` no `.env`).
3. Parâmetros (os escondidos ficam em **Parâmetros avançados → Mostrar tudo**):

| Parâmetro | Valor |
|---|---|
| Pasta | `aurora` |
| Filtro de assunto | `[Aurora]` |
| Somente com Anexos | Sim |
| Incluir Anexos | Sim |
| De | vazio |
| Importância | Any |

#### 4.4.4 Ação Compor `setor`

1. **+** abaixo do gatilho → **Adicionar uma ação** → **Compor** (*Compose*).
2. Clicar no título da ação e renomear para `setor`.
3. **Entradas** → **fx** → colar → **Adicionar**:

```
toLower(replace(split(split(triggerBody()?['subject'], '][')[1], ']')[0], 'í', 'i'))
```

#### 4.4.5 Loop For each

1. **+** abaixo de `setor` → **Adicionar uma ação** → **For each** (Controle).
2. **Selecionar uma Saída de Etapas Anteriores** → **fx** → `triggerBody()?['Attachments']` → **Adicionar**.

> ⚠️ Usar `triggerBody()`, não `item()`. Confira o nome do loop no título: aqui ele ficou **For each**, que nas expressões vira `For_each`.

#### 4.4.6 Condição: só `.xlsx`

Dentro do loop: **+** → **Condição** (Controle).

| Lado | Valor |
|---|---|
| Esquerda | **fx** `items('For_each')?['Name']` |
| Operador | **termina com** |
| Direita | `.xlsx` |

O ramo **Falso** fica vazio.

#### 4.4.7 Carregar blob (ramo Verdadeiro)

1. Ramo **Verdadeiro** → **+** → buscar **Armazenamento de Blobs do Azure** → **Carregar blob no armazenamento**.
2. Conexão:

| Campo | Valor | Onde encontrar |
|---|---|---|
| Tipo de autenticação | **Chave de Acesso** | — |
| Nome da conta | nome da conta criada em 4.1 | ☁️ **Contas de armazenamento → lista → coluna Nome** |
| Chave de acesso | key1 | ☁️ **`<conta>` → Segurança + rede → Chaves de acesso → key1 → Mostrar** |

3. Parâmetros (expressões sempre pelo **fx**):

| Campo | Valor |
|---|---|
| Nome da conta de armazenamento | *Use connection settings (`<conta>`)* |
| Caminho da pasta | digitar `/entrada-email/` e, logo depois, **fx** `outputs('setor')` → **Adicionar** |
| Nome do blob | ⚡ **Anexos Nome** (ou **fx** `items('For_each')?['Name']`) |
| Conteúdo do blob | **fx** `base64ToBinary(items('For_each')?['ContentBytes'])` |

> 💡 `outputs('setor')` é o resultado do que está em **Entradas** da ação `setor` (ex.: `vendas`), então o caminho fica `/entrada-email/vendas`. ✅ Em **Modo de exibição de código**, a linha deve ser `"folderPath": "/entrada-email/@{outputs('setor')}"`. O primeiro trecho do caminho é o **contêiner**: se `entrada-email` aparecer duas vezes, cria-se uma pasta repetida dentro do atalho.

4. **Salvar** → **Publicar**.

#### 4.4.8 ✅ Testar

1. 💻 Na raiz do projeto: `python scripts/enviar_emails.py --setor vendas --mes 2026-01 --enviar`
2. Conferir:

| Onde | Resultado esperado |
|---|---|
| 💻 Outlook do gerente | e-mail na pasta **aurora** |
| ☁️ **`la-aurora-ingestao-email` → Visão geral → Histórico de execuções** | execução **Bem-sucedido**; ao abrir, a saída de `setor` é `vendas` |
| 🧵 **`lh_aurora` → Files → entrada-email → vendas** | o `.xlsx` enviado |

3. Repetir com os outros setores (`financeiro`, `rh`, `logistica`, `marketing`) e conferir que cada um cai na sua pasta.

> ⚠️ O gatilho só lê e-mails que chegam **depois** da publicação. Clicar em **Executar** sem e-mail novo não gera execução: aparece só como **Ignorado** em **Visão geral → Histórico de gatilhos**.

### 4.5 ☁️ Registro de recebimento e envio da confirmação pela gerência

O setor **não** recebe resposta automática: quem responde é a gerência, pelo painel (botão **Confirmar e enviar** da página Recebimentos). Por isso são dois Logic Apps:

- `la-aurora` (4.4): salva os anexos e grava o registro do e-mail.
- `la-aurora-envio`: envia ao setor a mensagem pedida pelo painel.

Os dois se falam por arquivos JSON na própria conta de armazenamento, sem URL secreta.

**`la-aurora`**: definição completa em `logicapp/la-aurora.definition.json`.

| Ação (depois de `setor`) | O que faz |
|---|---|
| `Inicializar_anexos_ok` / `Inicializar_anexos_invalidos` | variáveis do tipo matriz, vazias |
| `For_each` (simultaneidade **1**) | `.xlsx` → grava o blob e adiciona o nome em `anexos_ok`; outros → adiciona em `anexos_invalidos` |
| `status_recebimento` | `recebido`, `parcial` ou `invalido` |
| `Gravar_log_recebimento` | JSON em `entrada-email/_log/recebimentos/`: quando chegou, remetente, setor, anexos, status, `message_id` (ID do e-mail, para responder na mesma conversa) e `confirmacao: pendente` |

**`la-aurora-envio`**: definição em `logicapp/la-aurora-envio.definition.json`.

| Passo | O que faz |
|---|---|
| Gatilho `Pedido_de_envio_criado` | Blob **Quando um blob é adicionado ou modificado (V2)** na pasta `/entrada-email/_saida`, a cada **1 minuto** |
| `Ler_pedido` + `pedido` | lê o JSON do pedido: `setor`, `destinatario`, `assunto`, `mensagem`, `message_id`, `confirmado_por` |
| `texto_html` | quebras de linha da mensagem viram `<br>` e é acrescentado o rodapé "Enviada pela gerência pelo painel Aurora Data Hub" |
| `Tem_message_id` | com ID → Outlook.com **Responder ao email (V3)** na conversa original; sem ID (e-mails antigos) → **Enviar um email (V2)** com assunto `RE: …` |
| `Gravar_log_mensagem` | JSON em `entrada-email/_log/mensagens/` (tipo `confirmacao_gerencia`, status `enviado`/`falhou`, quem confirmou) |
| `Apagar_pedido` | remove o pedido de `_saida` |

Antes de publicar, criar a pasta 🧵 **`lh_aurora` → Files → entrada-email → ⋯ → Nova subpasta** → `_saida` (pelo atalho ela é criada no Data Lake). O gatilho não aceita pasta inexistente.

Para aplicar as definições sem o designer (💻, com `az login` feito):

1. Baixar a atual: `az rest --method get --url https://management.azure.com/subscriptions/<ASSINATURA>/resourceGroups/rg-aurora-data-hub/providers/Microsoft.Logic/workflows/la-aurora?api-version=2019-05-01 > la.json`
   - `<ASSINATURA>`: 💻 `az account show --query id -o tsv`.
2. Trocar `properties.definition` pelo conteúdo de `logicapp/la-aurora.definition.json`, colocando no lugar de `<ID_DA_PASTA_aurora>` o ID que já estava no `la.json` baixado.
3. `az rest --method put --url <mesma URL> --body @la.json`.
4. `la-aurora-envio`: mesmo `PUT`, trocando `la-aurora` por `la-aurora-envio` na URL. Usar como corpo o `la.json` com `properties.definition` = `logicapp/la-aurora-envio.definition.json` e `properties.state` = `Enabled`. As conexões (`properties.parameters`) são as mesmas do `la-aurora`; o `PUT` cria o recurso.

💰 O gatilho a cada 1 minuto faz ~43 mil verificações por mês, menos de US$ 1 no plano Consumo.

✅ Conferências:
- Enviar um e-mail de teste: o remetente **não** recebe resposta, e aparece um JSON em 🧵 **`lh_aurora` → Files → entrada-email → _log → recebimentos**.
- Gravar um pedido de teste em `_saida` (ver `logicapp/la-aurora-envio.definition.json` para os campos): em até 1 minuto o setor recebe a mensagem, o pedido some de `_saida` e aparece um JSON em **_log → mensagens**.
- Com o `message_id` de um recebimento novo no pedido, a execução mostra `Responder_email` ✅ e `Enviar_email` ignorado, e a mensagem chega **na mesma conversa** do e-mail do setor.
- Histórico: ☁️ **Grupos de recursos → rg-aurora-data-hub → `la-aurora-envio` → Visão geral → Histórico de execuções**.

## 🧵 5. Notebook Bronze

Lê os `.xlsx` de `Files/entrada-email/<setor>/` e grava uma tabela `bronze.<setor>` por setor, mais o registro `bronze.log_cargas`. A carga é incremental: arquivo já carregado (pelo nome) não é lido de novo. Também carrega os registros do Logic App (4.5) de `Files/entrada-email/_log/` em `bronze.log_emails` e `bronze.log_mensagens` (recarga completa).

> 💡 Para atualizar o notebook já importado sem reimportar: baixar a definição pela API (`notebooks/{id}/getDefinition?format=ipynb`), editar as células e enviar com `updateDefinition`. Assim o lakehouse anexado é preservado.

1. 🧵 **Workspace → Importar → Notebook → Deste computador** → `notebooks/01_bronze_ingestao.ipynb` (do repositório).
2. Abrir o notebook → **Explorer → Lakehouses → + Lakehouses → Lakehouse existente → `lh_aurora` → Adicionar**.
3. ✅ O `lh_aurora` aparece no Explorer com o 📌 de **lakehouse padrão** (se não: **⋯ → Definir como lakehouse padrão**).
4. ⚠️ Se a sessão já estava aberta antes de anexar o lakehouse: **Página Inicial → Parar sessão**.
5. **Página Inicial → Executar tudo**.
6. ✅ Conferir:
   - a célula de log lista cada arquivo com status **carregado**;
   - a célula **Conferência** mostra linhas e arquivos por tabela;
   - 🧵 **`lh_aurora` → Tables → bronze** tem as tabelas dos setores e `log_cargas`.

> 💡 Ao chegar um mês novo, basta rodar o notebook de novo: só os arquivos novos são carregados. Mais tarde o pipeline (etapa 8) faz isso sozinho.

## 🧵 6. Notebook Silver

Lê `bronze.<setor>` e grava `silver.<setor>` limpo e tipado (datas, decimais, clientes padronizados, duplicadas removidas, frete unificado), mais o resumo `silver.log_qualidade`. Reconstrói tudo a cada execução (`overwrite`), então pode rodar quantas vezes quiser.

1. 🧵 **Workspace → Importar → Notebook → Deste computador** → `notebooks/02_silver_transformacao.ipynb`.
2. Abrir o notebook → **Explorer → Lakehouses → + Lakehouses → Lakehouse existente → `lh_aurora` → Adicionar** (✅ com o 📌 de padrão).
3. **Página Inicial → Executar tudo**.
4. ✅ 🧵 **`lh_aurora` → Tables → silver** tem as tabelas dos setores e `log_qualidade`.

## 🧵 7. Warehouse `wh_aurora` e camada Gold

Modelo estrela (dimensões `dim_*` e fatos `fato_*`) em T-SQL. A procedure `gold.sp_carregar_gold` lê `lh_aurora.silver.*` direto (sem copiar arquivos) e reconstrói a Gold a cada execução.

> 💡 Por que Warehouse: Bronze e Silver ficam no Lakehouse (arquivos `.xlsx` e limpeza em Python); a Gold, que é modelo estrela, fica em SQL, como é comum no mercado. O Lakehouse e o Warehouse precisam estar no **mesmo workspace** para a consulta entre os dois funcionar.

1. 🧵 **Workspace → + Novo item → Warehouse** → nome `wh_aurora` → **Criar**.
2. **`wh_aurora` → Página Inicial → Nova consulta SQL** → colar `sql/gold/01_criar_schema.sql` (`CREATE SCHEMA gold;`) → **Executar**.
3. **Nova consulta SQL** → colar **todo** o `sql/gold/04_sp_carregar_registros.sql` → **Executar**. É a procedure dos registros do Logic App (e-mails recebidos e mensagens enviadas); vem antes da 02 porque a 02 a chama no final.
4. **Nova consulta SQL** → colar **todo** o `sql/gold/02_sp_carregar_gold.sql` → **Executar**.
   - ✅ Aparecem em **Explorer → Esquemas → gold → Procedimentos armazenados**: `sp_carregar_gold` e `sp_carregar_registros` (se não, **Atualizar**).
5. **Nova consulta SQL** → colar `sql/gold/05_confirmacoes.sql` → **Executar**. Cria `gold.confirmacoes`, onde o painel grava as confirmações da gerência (10.2). É a única tabela da Gold que as procedures **não** recriam, para não perder o histórico.
6. **Nova consulta SQL** → colar **todo** o `sql/gold/06_sp_gerar_insights.sql` → **Executar**. Cria `gold.insights_envios` (mensagens de insights enviadas aos gestores; também não é recriada) e a procedure `gold.sp_gerar_insights`, que a `sp_carregar_gold` chama no final para recriar `gold.insights`.
7. **Nova consulta SQL** → `EXEC gold.sp_carregar_gold;` → **Executar**.
8. ✅ **Nova consulta SQL** → colar `sql/gold/03_conferencia.sql` → **Executar**:
   - todas as `fato_*` e `dim_*` com linhas;
   - colunas `vendas_sem_...` iguais a **0**.
9. ✅ `SELECT * FROM gold.fato_recebimentos;` → uma linha por e-mail processado, com `competencia` (`AAAA-MM`, tirada do nome do anexo), `message_id` (preenchido nos e-mails recebidos depois da 4.5) e `segundos_ate_confirmacao`. `gold.fato_mensagens` tem as respostas automáticas e `gold.dim_setor` os 5 setores.

10. ✅ `SELECT setor, competencia, situacao, texto FROM gold.insights ORDER BY competencia DESC, setor, ordem;` → 2 indicadores por setor e competência, cada um com `situacao` **alerta** (pior que a base) ou **ok**. Base: média dos 3 meses anteriores (no faturamento semanal, das 4 semanas anteriores); no Financeiro, o orçado. O primeiro mês sem base fica de fora.

| Setor | Indicadores | Exemplo (abril/2026) |
|---|---|---|
| Vendas | faturamento da última semana completa · faturamento do mês | ✅ Faturamento da semana 20/04–26/04: R$ 106 mil, 28,2% acima da média das 4 semanas anteriores (R$ 82,4 mil). |
| Logística | % de entregas no prazo · frete por kg | ⚠️ Entregas no prazo em abril/2026: 73,0% (média 75,4%). Precisamos de +2,4 p.p.; quem mais atrasou: Rodonaves Sul (27% dos atrasos). |
| Financeiro | despesa realizada vs orçada · valores em atraso | ⚠️ Despesas de abril/2026: R$ 2.359 mil, 2,8% acima do orçado (R$ 63,4 mil a mais). Maior desvio: Pessoal (R$ 31,3 mil acima). |
| RH | turnover · horas extras | ⚠️ Turnover de 3,2% em abril/2026 (média 1,0%). Mais desligamentos: Vendas (2). |
| Marketing | custo por lead · conversão de leads | ⚠️ Conversão de leads em 22,8% em abril/2026 (média 24,6%). Precisamos de +1,9 p.p.; canal com menor conversão: Meta Ads (22,3%). |

> 💡 As tabelas de registros só são montadas quando `lh_aurora.bronze.log_emails` e `log_mensagens` existem (depois do primeiro e-mail com o Logic App da 4.5 + Bronze). Antes disso a `sp_carregar_gold` simplesmente pula essa parte.

## 🧵 8. Data Pipeline `pl_aurora_diario`

Roda a cadeia inteira: **Bronze → Silver → espera 60 s → Gold**. A espera dá tempo para o endpoint SQL do Lakehouse enxergar as tabelas Silver recém-gravadas antes de a procedure lê-las.

1. 🧵 **Workspace → + Novo item → Pipeline de dados** → nome `pl_aurora_diario` → **Criar**.
2. Adicionar as atividades pela aba **Atividades** (nome na aba **Geral**, parâmetros na aba **Configurações**):

| # | Atividade | Nome | Configurações |
|---|---|---|---|
| 1 | **Notebook** | `Bronze` | Notebook: `01_bronze_ingestao` |
| 2 | **Notebook** | `Silver` | Notebook: `02_silver_transformacao` |
| 3 | **Aguardar** (*Wait*) | `Sync SQL endpoint` | Tempo de espera: `60` s |
| 4 | **Procedimento armazenado** | `Gold` | Tipo **Warehouse** · `wh_aurora` · `[gold].[sp_carregar_gold]` |

3. Ligar com o ✅ verde (**Após êxito**): **Bronze → Silver → Sync SQL endpoint → Gold**.
4. **Página Inicial → Salvar → Executar**.
5. ✅ Aba **Saída**: as 4 atividades **Com êxito** (alguns minutos, por causa da inicialização do Spark).

**Agendamento** *(a confirmar)*: **Página Inicial → Agendar** → Ativado · Diariamente · horário · `(UTC-03:00) Brasília` → **Aplicar**. ⏸️ Com a capacidade pausada a execução agendada falha.

## 🧵 9. Modelo semântico `sm_aurora` (Direct Lake)

O modelo lê as tabelas `gold.*` do `wh_aurora` em Direct Lake (sem copiar dados). Criado **pelo navegador**: o Power BI Desktop recusa criar modelo Direct Lake com licença base gratuita, mesmo com a avaliação ativa (ver Problemas).

> 💰 Power BI numa capacidade menor que F64 exige licença **Pro/PPU** de quem cria e de quem vê. Itens do Fabric (lakehouse, notebooks, warehouse, pipeline) não. Conferir em 🧵 **foto (canto superior direito) → Status da avaliação do Power BI**.

### 9.1 Criar o modelo

1. 🧵 **Workspace → `wh_aurora` → Relatórios → Novo modelo semântico**.
2. Nome `sm_aurora` → workspace do projeto → marcar as **11 tabelas** do esquema `gold` → **Confirmar**.
3. ✅ O modelo abre no editor web, na exibição de diagrama.

### 9.2 Relacionamentos

🧵 **`sm_aurora` → Abrir modelo de dados** → no diagrama, arrastar a coluna da fato até a da dimensão. Sempre **Muitos para um (*:1)** e filtro **Única**.

| # | Fato | Coluna | → Dimensão[coluna] | Ativo |
|---|---|---|---|---|
| 1 | fato_vendas | data_key | dim_data[data_key] | ✅ |
| 2 | fato_vendas | cliente_key | dim_cliente[cliente_key] | ✅ |
| 3 | fato_vendas | produto_key | dim_produto[produto_key] | ✅ |
| 4 | fato_vendas | filial_key | dim_filial[filial_key] | ✅ |
| 5 | fato_vendas | vendedor_key | dim_vendedor[vendedor_key] | ✅ |
| 6 | fato_entregas | data_envio_key | dim_data[data_key] | ✅ |
| 7 | fato_entregas | data_prevista_key | dim_data[data_key] | ❌ |
| 8 | fato_entregas | data_entrega_key | dim_data[data_key] | ❌ |
| 9 | fato_entregas | filial_key | dim_filial[filial_key] | ✅ |
| 10 | fato_financeiro | data_key | dim_data[data_key] | ✅ |
| 11 | fato_financeiro | filial_key | dim_filial[filial_key] | ✅ |
| 12 | fato_rh | data_key | dim_data[data_key] | ✅ |
| 13 | fato_rh | filial_key | dim_filial[filial_key] | ✅ |
| 14 | fato_marketing | data_key | dim_data[data_key] | ✅ |
| 15 | fato_marketing | campanha_key | dim_campanha[campanha_key] | ✅ |
| 16 | fato_recebimentos | competencia_key | dim_data[data_key] | ✅ |
| 17 | fato_recebimentos | setor | dim_setor[setor] | ✅ |
| 18 | fato_mensagens | setor | dim_setor[setor] | ✅ |
| 19 | confirmacoes | recebimento_id | fato_recebimentos[recebimento_id] | ✅ |
| 20 | insights | competencia_key | dim_data[data_key] | ✅ |
| 21 | insights | setor | dim_setor[setor] | ✅ |

Só uma ligação entre `fato_entregas` e `dim_data` pode ficar ativa; as datas prevista e de entrega são usadas nas medidas com `USERELATIONSHIP`. A 16 liga o e-mail ao **mês de competência** (1º dia do mês), não à data de recebimento: assim o filtro de ano do relatório mostra quem mandou os dados daquele período. `fato_mensagens` não liga em `dim_data` (o histórico de mensagens aparece sempre completo). A 19 liga cada confirmação da gerência ao e-mail confirmado; o filtro de setor e de ano chega nela passando pela `fato_recebimentos`.

✅ **Página Inicial → Gerenciar relacionamentos** lista os 21; as linhas 7 e 8 aparecem tracejadas no diagrama.

> ⚠️ No tenant da faculdade os relacionamentos feitos no editor web **não foram salvos** (o TMDL baixado veio sem `relationships.tmdl`). Conferir em **Página Inicial → Gerenciar relacionamentos**; se estiver vazio, aplicá-los pelo TMDL (9.3).

### 9.3 Ajustes e medidas pelo TMDL (API REST)

Sem Git integration (GitHub desativado no tenant), o modelo é editado como arquivos TMDL e enviado pela API REST do Fabric com `scripts/fabric_modelo.py`.

1. 💻 `az login` → escolher a conta de estudante e a assinatura **Azure for Students**.
2. No script, conferir `WORKSPACE_ID` e `MODELO_ID`:

| Valor | Onde encontrar |
|---|---|
| `WORKSPACE_ID` | 🧵 URL do workspace: `app.fabric.microsoft.com/groups/<WORKSPACE_ID>/...` |
| `MODELO_ID` | 🧵 abrir o modelo; URL `.../datasets/<MODELO_ID>/...` (ou 💻 `az rest --method get --resource https://api.fabric.microsoft.com --url https://api.fabric.microsoft.com/v1/workspaces/<WORKSPACE_ID>/items`) |

3. 💻 `python scripts/fabric_modelo.py baixar` → grava o TMDL em `fabric/sm_aurora.SemanticModel/`.
4. Editar os arquivos. Conteúdo aplicado aqui (referência: `docs/modelo-semantico.md`):
   - `relationships.tmdl` com os 15 relacionamentos;
   - descrições das tabelas, colunas `*_key` ocultas, `dim_data` como tabela de data (`dataCategory: Time`, `data` como chave), `nome_mes` ordenado por `mes` e `dia_semana` por `dia_semana_num`;
   - tabela `_Medidas` com as 38 medidas em pastas por setor (e `ref table _Medidas` no `model.tmdl`);
   - tabelas `dim_setor`, `fato_recebimentos` e `fato_mensagens` (partição `directLake`, `schemaName: gold`) com `ref table` no `model.tmdl` e os relacionamentos 16 a 18;
   - tabelas `insights` (relacionamentos 20 e 21) e `insights_envios` (sem relacionamento: as medidas ligam por setor e competência com `TREATAS`), e na `_Medidas` a pasta **Insights**: `Alertas`, `Insights setor selecionado`, `Insights competência selecionada`, `Insights enviado em`, `Situação envio insights` e `Rascunho insights` (o mesmo texto da função `fn_enviar_insights`);
   - tabela `confirmacoes` (mesmo formato) com o relacionamento 19, e na `_Medidas` a pasta **Recebimentos**: `Recebimentos confirmados`, `Recebimentos pendentes`, `Horas até confirmar`, `Status confirmação` e `Rascunho mensagem` (o mesmo texto padrão que a função da 10.2 envia).
5. 💻 `python scripts/fabric_modelo.py enviar`.
   - Ao **adicionar tabelas** novas, disparar depois uma atualização do modelo: 🧵 **Workspace → `sm_aurora` → ⋯ → Atualizar agora** (ou 💻 `POST https://api.powerbi.com/v1.0/myorg/datasets/<MODELO_ID>/refreshes` com o token do `az`). Sem isso as tabelas novas ainda não existem para as consultas.
6. ✅ Baixar de novo e conferir: 15 relacionamentos e 38 medidas; no editor web, **Gerenciar relacionamentos** lista os 15 e a tabela `_Medidas` aparece com as pastas Vendas, Logística, Financeiro, RH e Marketing.

## 🧵 10. Relatório `rel_aurora`

5 páginas (Vendas, Logística, Financeiro, RH e Marketing) e 40 visuais, em formato PBIR na pasta `fabric/rel_aurora.Report/`. Criado pela API REST a partir do PBIR do projeto, ligado ao modelo pelo ID.

1. Em `fabric/rel_aurora.Report/definition.pbir`, apontar para o modelo:

```json
"datasetReference": { "byConnection": { "connectionString": "semanticmodelid=<MODELO_ID>" } }
```

   `<MODELO_ID>`: o mesmo da etapa 9.3.
2. 💻 `python scripts/fabric_modelo.py criar-relatorio` → cria o `rel_aurora` no workspace.
3. ✅ 🧵 **Workspace → `rel_aurora`** abre na página **Vendas**, com as 5 abas e os visuais com valores.

Alterações visuais depois: editar o PBIR e `python scripts/fabric_modelo.py enviar-relatorio` (ou `baixar-relatorio` para trazer o que foi editado no navegador).

### 10.1 Página "Recebimentos" (interação com o gerente)

Página na seção **OPERAÇÃO** da barra lateral, gerada por `scripts/relatorio_html.py`. Layout próprio (protótipo em `docs/prototipos/recebimentos-v2.html`), com as mesmas cores e cartões de KPI das outras páginas:

| Bloco | Tipo | O que mostra |
|---|---|---|
| KPIs | HTML | setores que enviaram na competência mais recente, e-mails recebidos, **a conferir** (sem confirmação da gerência), **tempo até confirmar** (horas da chegada à confirmação), mensagens enviadas |
| Caixa de entrada | tabela nativa (`recCaixaEntrada`) | um e-mail por linha: setor, competência, recebido em, arquivo e situação (**A conferir** / **✓ Confirmado**). Clicar numa linha seleciona o e-mail |
| Envios por competência | HTML | grade setor × mês do ano: ✓ recebido por e-mail, • carregado sem registro, ! pendente |
| Detalhe do recebimento | HTML | assunto, arquivo, linha do tempo (recebido → salvo no Data Lake → carregado no painel → confirmação da gerência) e a mensagem: o rascunho automático, ou o texto enviado se já confirmado |
| Editar mensagem | segmentação de entrada (`recEditarMensagem`) | texto opcional; em branco, vai o rascunho |
| Confirmar e enviar mensagem | botão (`recBotaoConfirmar`) | chama a função `fn_confirmar_recebimento` (10.2) |

A caixa de entrada filtra só o detalhe e o botão (as interações com KPIs e grade ficam desligadas no `page.json`). O gerador recria a página inteira a cada execução, inclusive a ação do botão (`visualLink` do tipo `DataFunction`):

| Campo da ação (🧵 **Editar → botão → Formatar botão → Ação**) | Valor |
|---|---|
| Tipo | **Função de dados** |
| Workspace · Conjunto de funções · Função de dados | workspace do projeto · `udf_aurora` · `fn_confirmar_recebimento` |
| Atualize o relatório após um resultado bem-sucedido | ativado |
| `recebimentoId` | **fx** → medida **`_Medidas` → Recebimentos → Recebimento selecionado** |
| `mensagem` | segmentação `recEditarMensagem` |
| Limpar automaticamente | ativado (o texto editado some depois do envio) |

No script, `WORKSPACE_ID` e `UDF_ID` (no `scripts/relatorio_html.py`) apontam para o item: 🧵 abrir o `udf_aurora`; URL `.../groups/<WORKSPACE_ID>/userdatafunctions/<UDF_ID>/...`. Em outro workspace, trocar os dois (o botão não se religa sozinho).

1. 💻 Antes de gerar, trazer o que está publicado: `python scripts/fabric_modelo.py baixar-relatorio`.
2. 💻 `python scripts/relatorio_html.py` → cria a página (copiando o filtro de ano da **Visão geral**) e regera as medidas.
3. 💻 `python scripts/fabric_modelo.py enviar` → atualização do modelo (9.3, passo 5) → `python scripts/fabric_modelo.py enviar-relatorio`.
4. ✅ 🧵 **`rel_aurora` → Visão geral → barra lateral → Recebimentos**: caixa de entrada com os e-mails; ao clicar num deles, o detalhe mostra a linha do tempo e o rascunho da mensagem.
5. ✅ Teste do botão: clicar num e-mail **A conferir** → (opcional) escrever em **Editar mensagem** → **Confirmar e enviar mensagem**.
   - Mensagem de ação enviada com êxito; linha nova em `gold.confirmacoes`.
   - Em até 1 minuto o setor recebe a resposta **na mesma conversa** do e-mail; em ~45 s (atualização automática do Direct Lake) a linha passa a **✓ Confirmado** e o detalhe mostra o texto enviado.
6. 🧵 **Apps → Aurora Data Hub → Editar aplicativo → Atualizar aplicativo** para a página chegar ao app.

> ⚠️ Segundo a documentação, quem usa o botão precisa da permissão **Execute Functions** no `udf_aurora`; sem ela, aparece "Algo deu errado". Membros e administradores do workspace já têm (aqui só o dono do workspace usou o botão).

### 10.2 Função `udf_aurora` (ações do painel)

Item **User Data Functions** (Python) com a função `fn_confirmar_recebimento`, chamada pelo botão da página Recebimentos. Código em `fabric/udf_aurora.UserDataFunction/function_app.py`.

| Passo da função | O que faz |
|---|---|
| 1 | busca o recebimento em `gold.fato_recebimentos` (setor, remetente, assunto, `message_id`, anexo, competência) |
| 2 | se já existe linha em `gold.confirmacoes` para ele, só avisa (não envia de novo) |
| 3 | usa a mensagem digitada pela gerência ou, se vier vazia, o rascunho padrão |
| 4 | grava o pedido em `lh_aurora` **Files → entrada-email → _saida** → o `la-aurora-envio` (4.5) envia ao setor em até 1 minuto |
| 5 | grava a confirmação em `gold.confirmacoes` (quem clicou, quando, texto, se foi editado) |

Parâmetros: `recebimentoId` (texto, obrigatório) e `mensagem` (texto, opcional).

A segunda função, `fn_enviar_insights(setor, competencia, mensagem)`, é a do botão **Enviar ao gestor** (10.3): lê os indicadores em `gold.insights`, usa a mensagem editada ou o rascunho (pontos de atenção, destaques e fechamento), grava o pedido em `_saida` com `tipo: insight` (resposta na conversa do e-mail da planilha daquela competência) e o envio em `gold.insights_envios`. Se a análise já foi enviada, só avisa.

 As conexões com o warehouse e o lakehouse ficam no `definition.json` (`connectedDataSources`), com os aliases `whaurora` e `lhaurora`. Não precisa criar conexão no portal.

| Valor no `definition.json` | Onde encontrar |
|---|---|
| `workspaceId` | o mesmo `WORKSPACE_ID` da 9.3 |
| `artifactId` do `wh_aurora` | 🧵 abrir o warehouse; URL `.../warehouses/<ID>/...` |
| `artifactId` do `lh_aurora` | 🧵 abrir o lakehouse; URL `.../lakehouses/<ID>/...` |

1. 💻 `python scripts/fabric_modelo.py enviar-udf` → cria o item `udf_aurora` no workspace (se não existir) e publica as funções.
2. ✅ 🧵 **Workspace → `udf_aurora`** abre com a função `fn_confirmar_recebimento` na lista **Funções**.
3. ✅ Testar pela API: 💻 `POST https://api.fabric.microsoft.com/v1/workspaces/<WORKSPACE_ID>/userDataFunctions/<ID_DA_UDF>/functions/fn_confirmar_recebimento/invoke` com corpo `{"recebimentoId": "<recebimento_id>"}` e o token do `az` (recurso `https://api.fabric.microsoft.com`).
   - `<ID_DA_UDF>`: 🧵 abrir o `udf_aurora`; URL `.../userdatafunctions/<ID>/...` (ou a lista de itens da 9.3).
   - `<recebimento_id>`: `SELECT recebimento_id, setor, competencia FROM gold.fato_recebimentos WHERE message_id IS NOT NULL;` no `wh_aurora`.
   - Saída `✅ <Setor> confirmado...`; uma linha nova em `gold.confirmacoes`; em até 1 minuto o setor recebe a resposta **na mesma conversa** do e-mail.
   - Executar de novo com o mesmo ID → `já foi confirmado em ...`, sem novo envio.

> ⚠️ As regras das User Data Functions: alias de conexão só com letras e números, parâmetros sem `_` (por isso `recebimentoId`), parâmetro opcional com padrão `""` (não `None`), e intervalo de cerca de 1–2 minutos entre duas publicações.

### 10.3 Página "Insights" (mensagem ao gestor de cada setor)

Página na seção **OPERAÇÃO**, abaixo de Recebimentos, gerada pelo mesmo `scripts/relatorio_html.py` e com o mesmo layout:

| Bloco | Tipo | O que mostra |
|---|---|---|
| KPIs | HTML | alertas e destaques da competência mais recente, setores com alerta, análises a enviar, mensagens enviadas |
| Análises por setor | tabela nativa (`insLista`) | setor, competência, nº de alertas e situação (**A enviar** / **✓ Enviado**) |
| Alertas por competência | HTML | grade setor × mês: ✓ sem alertas, nº de alertas, vazio sem análise |
| Análise do setor | HTML | os indicadores (⚠️/✓) e a mensagem para o gestor: o rascunho ou o texto já enviado |
| Editar mensagem · Enviar ao gestor | segmentação de entrada (`insEditarMensagem`) e botão (`insBotaoEnviar`) | o botão chama `fn_enviar_insights` com `setor` = medida **Insights setor selecionado**, `competencia` = **Insights competência selecionada** e `mensagem` = o campo de edição |

A gerência decide: só sai mensagem ao gestor quando ela clica no botão.

1. 💻 `python scripts/fabric_modelo.py baixar-relatorio` → `python scripts/relatorio_html.py` → `python scripts/fabric_modelo.py enviar` (com a atualização do modelo da 9.3) → `python scripts/fabric_modelo.py enviar-relatorio`.
2. ✅ 🧵 **`rel_aurora` → barra lateral → Insights**: lista de análises; ao clicar numa, o detalhe mostra os indicadores e o rascunho.

## 🧵 11. Fabric App

1. 🧵 **Workspace → Criar aplicativo**.
2. Aba **Configuração**:

| Campo | Valor |
|---|---|
| Nome | `Aurora Data Hub` |
| Descrição | `Indicadores de Vendas, Logística, Financeiro, RH e Marketing da Aurora` |

3. Aba **Conteúdo** → **Adicionar conteúdo** → `rel_aurora`.
4. Aba **Público-alvo** → público `Gerência` → **Conceder acesso a**: quem vai ver o app.
5. **Publicar aplicativo**.
6. ✅ O link do app (mostrado ao publicar; depois em 🧵 **Apps → Aurora Data Hub → Compartilhar**) abre o relatório com as 5 páginas.

> 💰 Numa capacidade menor que F64, quem abre o app também precisa de licença Pro (ou avaliação).

## 🧵 12. Data Agent *(a detalhar)*

Ver `docs/app-e-data-agent.md`, seção 2. Tipo de item: **Agente de dados** (não *Agente de operações*, que é para dados em tempo real).

## 🐙 13. Versionamento com Git integration *(a detalhar)*

Conectar o workspace ao GitHub depois que os itens existirem.

---

## 💻 14. Diagrama de arquitetura

O diagrama fica em dois arquivos: `docs/arquitetura.drawio` (editável no draw.io) e `docs/arquitetura.png` (a imagem do README). Os dois são gerados pelo script `scripts/diagrama_arquitetura.py`, então a forma certa de mudar o diagrama é editar o script e rodar de novo, sem arrastar caixas à mão.

| Item | Onde está |
|---|---|
| Ícones do Fabric (Lakehouse, Warehouse, Pipeline, Modelo, Notebook, Fabric App) | biblioteca do draw.io, conjunto **Microsoft Fabric** (`icons.diagrams.net/assets/microsoft-fabric/1/…`) |
| Ícones do Azure e do Office (Logic Apps, Data Lake, Conexões de API, Custos, Outlook, Excel, Power BI) | biblioteca do draw.io (`app.diagrams.net/img/lib/azure2/…` e `icons.diagrams.net/assets/…`) |
| Logo da Apache Spark | `scripts/assets/apache_spark.svg`, baixado do Wikimedia Commons (arquivo `Apache_Spark_logo.svg`) e embutido no `.drawio` |
| Camadas Bronze, Silver e Gold | forma **cilindro** do draw.io (`shape=cylinder3`), uma cor por camada |

1. 💻 Na raiz do repositório, gerar o `.drawio` e uma página HTML de visualização:
   `python scripts/diagrama_arquitetura.py docs/arquitetura.drawio <pasta temporária>/render.html`
   - ✅ O script imprime `ok` e o número de formas.
2. 💻 Exportar o PNG com o Chrome em modo headless (o HTML usa o visualizador oficial do draw.io, carregado da internet):
   `"C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=1930,1160 --virtual-time-budget=15000 --screenshot="<repositório>/docs/arquitetura.png" "file:///<pasta temporária>/render.html"`
   - ✅ Abrir o `docs/arquitetura.png` e conferir se nenhuma seta passa por cima de texto.
3. Para ver ou ajustar no editor: **app.diagrams.net → Arquivo → Abrir de → Dispositivo** → `docs/arquitetura.drawio`. Para guardar um ajuste feito ali: **Arquivo → Salvar como → Dispositivo**, por cima do mesmo arquivo.
   - ⚠️ Rodar o script de novo sobrescreve os ajustes feitos à mão. Se o ajuste for definitivo, leve-o também para o script.

---

## 🛠️ Problemas já encontrados

| Sintoma | Causa | Solução |
|---|---|---|
| Diagrama: a busca de formas do draw.io não acha o logo da Apache Spark (só o ícone preto de Spark do Fabric) | A biblioteca do draw.io não tem o logo oficial | Baixar o `Apache_Spark_logo.svg` do Wikimedia Commons para `scripts/assets/` e embutir no estilo como `image=data:image/svg+xml,<base64>` (o script já faz isso) |
| Diagrama: no PNG exportado as setas atravessam caixas e textos, mas no editor ficam certas | O visualizador do draw.io não aplica o roteamento automático de setas | Dar pontos fixos (`Array as="points"`) e pontos de saída/entrada (`exitX`/`entryX`) às setas no script |
| Publicar a User Data Function: `InvalidAlphaNumericString` | Alias de conexão com `_` (ex.: `wh_aurora`) | Alias só com letras e números (`whaurora`) |
| Publicar a User Data Function: `input parameter ... cannot contain an underscore` / `This default value is not allowed` | Parâmetro com `_` ou com padrão `None` | Nomes em camelCase (`recebimentoId`) e padrão `""` |
| Publicar a User Data Function: `FabricUdfLibraryNotFoundInImportList` | `libraries.public` vazio no `definition.json` | Incluir `{"name": "fabric-user-data-functions", "type": "PYPI", "version": "1.0"}` |
| Todas as funções do `udf_aurora` passam a responder `NotFound` ("invocation failed") depois de uma publicação aceita | Erro de sintaxe no `function_app.py` (a publicação não valida o Python) | `python -m py_compile function_app.py` antes de publicar; corrigir e publicar de novo |
| Texto de medida DAX embaralhado (letras somem) ao usar `SUBSTITUTE` com emoji (`"⚠️ "`) | Emoji com seletor de variação na busca do `SUBSTITUTE` | Cortar pela posição: `MID ( texto, FIND ( " ", texto ) + 1, 500 )` |
| Percentuais "redondos" (3,0% em vez de 3,2%) na `gold.insights` | `UNION ALL` de `decimal` com escalas diferentes trunca as casas | Converter o 1º ramo do `UNION` para `float` |
| Publicar a User Data Function: `DeployCooldownBlock` | Duas publicações seguidas | Esperar os segundos indicados na mensagem |
| `Invalid column name 'message_id'` ao alterar ou executar a `sp_carregar_registros` logo depois da coluna nova chegar na Bronze | Metadados da coluna ainda não sincronizados / `SELECT` da coluna nova no mesmo lote do `EXEC` | `DROP PROCEDURE gold.sp_carregar_registros;` e criar de novo; consultar a tabela num lote separado do `EXEC` |
| Consulta ao modelo: "Failed to resolve name 'fato_recebimentos'" e medidas novas com "cannot be determined", logo depois do `enviar` | Tabela Direct Lake adicionada pelo TMDL ainda não enquadrada | Atualizar o modelo (**`sm_aurora` → ⋯ → Atualizar agora** ou `POST .../datasets/<MODELO_ID>/refreshes`) |
| "Não é possível criar agentes de dados nesse espaço de trabalho: um administrador precisa alterar o tipo de SKU" | Workspace na capacidade trial | Usar capacidade paga F2+ |
| Aba **Capacidade da Malha** só mostra **Comprar** | Capacidade criada em outro tenant | Usar Azure e Fabric no mesmo tenant |
| Opção **Fabric** cinza em Tipo de workspace | Nenhuma capacidade Fabric visível para a conta | Ver as duas linhas acima |
| Logic App: `ExpressionEvaluationFailed` … `'@item()?['Attachments']' is of type 'Null'` | Entrada do For each montada com `item()`, que só existe dentro de um loop | Trocar por **fx** `triggerBody()?['Attachments']` |
| Logic App: clicar em **setor** no conteúdo dinâmico do **Caminho da pasta** não faz nada | Campo com seletor de pastas não aceita a pílula | Digitar `/entrada-email/` e inserir **fx** `outputs('setor')` |
| Pasta `entrada-email` dentro do atalho `entrada-email` | O nome do contêiner entrou duas vezes no **Caminho da pasta** | Deixar o campo só como `/entrada-email/` + **fx** `outputs('setor')`; apagar a pasta repetida em ☁️ **`<conta>` → Contêineres → entrada-email** |
| Logic App: **Executar** e nada acontece | Nenhum e-mail novo desde a publicação (gatilho **Ignorado**) | Enviar um e-mail novo pelo `scripts/enviar_emails.py` |
| Notebook Bronze: "nada novo" / `FileNotFoundError: '/lakehouse/default/Files/entrada-email/...'` | A sessão não enxerga a pasta do lakehouse (lakehouse padrão não definido ou sessão iniciada antes de anexá-lo) | Conferir o 📌 de padrão no `lh_aurora`, **Página Inicial → Parar sessão** e **Executar tudo** |
| Power BI Desktop: Hub de dados / Catálogo do OneLake vazio e "O modelo remoto associado à sua sessão não está disponível" | Desktop logado com **outro e-mail** que o do Fabric | Comparar o e-mail no canto superior direito do 💻 Desktop e do 🧵 Fabric; no Desktop **Sair → Entrar** com a conta de estudante (**Conta corporativa ou de estudante**) |
| Power BI Desktop: "Este recurso não está disponível para usuários do Power BI gratuito" (`UserHasFreeLicense`) ao criar modelo Direct Lake | Licença base **Conta gratuita**; o Desktop não considera a avaliação | Criar o modelo pelo navegador (**`wh_aurora` → Relatórios → Novo modelo semântico**) |
| "Não é possível criar agentes de dados nesse espaço de trabalho: um administrador precisa ativar uma configuração obrigatória" | Tenant (ex.: da faculdade) com Copilot/Azure OpenAI ou Data agent desligados; o usuário não é admin do tenant | Ativar em **Configurações delegadas do locatário** da capacidade, se a TI delegou; senão pedir à TI ou usar um tenant próprio |
| Integração com o Git: opção **GitHub** desativada | Configuração "sincronizar com repositórios do GitHub" desligada no tenant | Editar o modelo pela API REST (`scripts/fabric_modelo.py`, etapa 9.3) |
| Power BI Desktop: "Os metadados de PBIP e modelo semântico não correspondem" e tela branca | Fluxo de edição remota do Direct Lake pelo `.pbip` | Editar o relatório no navegador |
