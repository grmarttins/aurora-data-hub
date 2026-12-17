# Tutorial: montar o Aurora Data Hub do zero

Passo a passo para recriar o ambiente (Azure + Microsoft Fabric) a partir deste repositório. Escrito durante a migração para a conta da faculdade, em dez/2026, e atualizado a cada etapa concluída.

> **Status:** etapas 1 e 2 em andamento. As seguintes estão como roteiro e serão detalhadas quando forem executadas.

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
   - Nome `aurora-data-hub`.
   - **Avançado → Modo de licença: Fabric → `fabauroraf2`**.
   - **Aplicar**.
5. Anotar o ID do workspace (na URL: `…/groups/<id-do-workspace>/…`).

> ⚠️ Não conectar o Git ainda: antes, o repositório precisa receber os IDs novos (etapa 4).

---

## 🐙 3. Importar os itens pelo Git integration *(a detalhar)*

Roteiro: 🧵 **Configurações do workspace → Integração com o Git → GitHub** → `grmarttins/aurora-data-hub`, branch `main`, pasta `fabric`. Importa Lakehouse, Warehouse, notebooks, pipeline, modelo semântico e relatório, **sem dados**.

## 💻 4. Religar o que depende de IDs do workspace *(a detalhar)*

| Item | Ajuste |
|---|---|
| `rel_aurora/rel_aurorav2.SemanticModel/definition/expressions.tmdl` | URL OneLake do Direct Lake com o ID do workspace e do `wh_aurora` novos |
| `notebooks/*/notebook-content.py` | `default_lakehouse` e `default_lakehouse_workspace_id` do `lh_aurora` novo |
| Atalho `entrada-email` do `lh_aurora` | Recriar a conexão com o Data Lake `staurorahub2026` |
| Pipeline `pl_aurora_diario` | Sem ajuste: referencia os itens por ID lógico |

## 🧵 5. Carregar os dados *(a detalhar)*

Rodar o `pl_aurora_diario` (Bronze → Silver → Gold) e conferir o relatório.

## 🧵 6. Fabric App *(a detalhar)*

Ver `docs/app-e-data-agent.md`, seção 3.

## 🧵 7. Data Agent *(a detalhar)*

Ver `docs/app-e-data-agent.md`, seção 2. Tipo de item: **Agente de dados** (não *Agente de operações*, que é para dados em tempo real).

---

## 🛠️ Problemas já encontrados

| Sintoma | Causa | Solução |
|---|---|---|
| "Não é possível criar agentes de dados nesse espaço de trabalho: um administrador precisa alterar o tipo de SKU" | Workspace na capacidade trial | Usar capacidade paga F2+ |
| Aba **Capacidade da Malha** só mostra **Comprar** | Capacidade criada em outro tenant | Usar Azure e Fabric no mesmo tenant |
| Opção **Fabric** cinza em Tipo de workspace | Nenhuma capacidade Fabric visível para a conta | Ver as duas linhas acima |
| Power BI Desktop: "Os metadados de PBIP e modelo semântico não correspondem" e tela branca | Fluxo de edição remota do Direct Lake pelo `.pbip` | Editar o relatório no navegador |
