# Tutorial: montar o Aurora Data Hub do zero

Passo a passo para recriar o ambiente (Azure + Microsoft Fabric) do zero, criando cada item à mão. Escrito durante a migração para a conta da faculdade, em dez/2026, e atualizado a cada etapa concluída.

> **Status:** etapas 1 a 9 concluídas (capacidade, workspace, lakehouse, Data Lake, atalho, Logic App gravando por setor, notebooks Bronze e Silver, Warehouse com a Gold, pipeline, modelo semântico, relatório, Fabric App). Etapa 12 (Data Agent) bloqueada por configuração do tenant da faculdade. As seguintes estão como roteiro e serão detalhadas quando forem executadas.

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

## 🧵 5. Notebook Bronze

Lê os `.xlsx` de `Files/entrada-email/<setor>/` e grava uma tabela `bronze.<setor>` por setor, mais o registro `bronze.log_cargas`. A carga é incremental: arquivo já carregado (pelo nome) não é lido de novo.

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
3. **Nova consulta SQL** → colar **todo** o `sql/gold/02_sp_carregar_gold.sql` → **Executar**.
   - ✅ Aparece em **Explorer → Esquemas → gold → Procedimentos armazenados → sp_carregar_gold** (se não, **Atualizar**).
4. **Nova consulta SQL** → `EXEC gold.sp_carregar_gold;` → **Executar**.
5. ✅ **Nova consulta SQL** → colar `sql/gold/03_conferencia.sql` → **Executar**:
   - todas as `fato_*` e `dim_*` com linhas;
   - colunas `vendas_sem_...` iguais a **0**.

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

Só uma ligação entre `fato_entregas` e `dim_data` pode ficar ativa; as datas prevista e de entrega são usadas nas medidas com `USERELATIONSHIP`.

✅ **Página Inicial → Gerenciar relacionamentos** lista os 15; as linhas 7 e 8 aparecem tracejadas no diagrama.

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
   - tabela `_Medidas` com as 38 medidas em pastas por setor (e `ref table _Medidas` no `model.tmdl`).
5. 💻 `python scripts/fabric_modelo.py enviar`.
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

## 🛠️ Problemas já encontrados

| Sintoma | Causa | Solução |
|---|---|---|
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
