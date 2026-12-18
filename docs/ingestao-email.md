# Ingestão automática: Outlook → Logic Apps → Data Lake Gen2 → Fabric

Este guia monta a etapa que leva as planilhas recebidas por e-mail até o Lakehouse `lh_aurora`, sem upload manual.

```
Outlook (pasta "aurora")
   │  e-mail "[Aurora][<Setor>] Relatório AAAA-MM" + anexo .xlsx
   ▼
Logic App  la-aurora-ingestao-email
   │  lê o setor no assunto e grava cada anexo .xlsx
   ▼
Data Lake Gen2  staurorahub2026 / contêiner entrada-email / <setor>/<arquivo>.xlsx
   │  atalho OneLake (sem cópia)
   ▼
Fabric  lh_aurora / Files/entrada-email/<setor>/
   │  notebook 01_bronze_ingestao
   ▼
Tabelas bronze.<setor>
```

**Por que o Data Lake no meio?** O Logic Apps não tem conector para gravar no OneLake. Ele grava num Data Lake Gen2, e o Lakehouse enxerga esse Data Lake por um atalho, sem copiar os dados.

| Recurso | Nome |
|---|---|
| Grupo de recursos | `rg-aurora-data-hub` |
| Storage Account (Data Lake Gen2) | `staurorahub2026` |
| Contêiner | `entrada-email` |
| Atalho no Fabric | `lh_aurora` → `Files/entrada-email` |
| Logic App | `la-aurora-ingestao-email` |
| Pasta no Outlook do gerente | `aurora` |

---

## Parte 1: Data Lake Gen2 (portal Azure)

1. Em **portal.azure.com**, abra **Contas de armazenamento** → **+ Criar**.
2. Na aba **Básico**:
   - **Assinatura:** Azure for Students.
   - **Grupo de recursos:** *Criar novo* → `rg-aurora-data-hub`.
   - **Nome da conta:** `staurorahub2026`. Só aceita minúsculas e números, e o nome precisa ser único no mundo.
   - **Região:** Brazil South, ou a mesma da capacidade do Fabric.
   - **Serviço primário:** *Armazenamento de Blobs do Azure ou Azure Data Lake Storage Gen2*.
   - **Desempenho:** Standard.
   - **Redundância:** LRS.
3. Marque **Habilitar namespace hierárquico**, que fica na aba Básico ou na aba Avançado.
   > ⚠️ É essa opção que transforma a conta em Data Lake Gen2. Ela não pode ser ligada depois.
4. Clique em **Revisar + criar** → **Criar**.
5. No recurso criado, abra **Contêineres** → **+ Contêiner** → `entrada-email`.

O custo fica em centavos por mês com esse volume.

---

## Parte 2: Atalho no `lh_aurora` (Fabric)

### 2.1 Chave de acesso
1. No portal Azure, abra `staurorahub2026` → **Segurança + rede** → **Chaves de acesso**.
2. Em **key1**, clique em **Mostrar** e copie a chave.
   > A chave dá acesso total à conta. Cole somente no Fabric e no Logic App, e nunca no repositório.

### 2.2 Criar o atalho
1. No `lh_aurora`, clique em **Files** → **⋯** → **Novo atalho** → **Azure Data Lake Storage Gen2**.
2. Preencha a conexão:
   - **URL:** `https://staurorahub2026.dfs.core.windows.net`. Use **dfs**, não blob.
   - **Conexão:** criar nova.
   - **Tipo de autenticação:** Chave da conta.
   - **Chave:** cole a key1.
3. Clique em **Avançar**, marque o contêiner `entrada-email` e conclua com **Avançar** → **Criar**.

Resultado: aparece a pasta `Files/entrada-email` com ícone de link. As pastas já existentes no Lakehouse não são afetadas.

> Melhoria futura (governança): trocar a chave da conta por identidade do workspace ou guardá-la no Key Vault.

---

## Parte 3: Logic App `la-aurora-ingestao-email`

### Antes: regra no Outlook (conta do gerente)
1. Abra **Configurações** → **Email** → **Regras**.
2. Crie **uma única regra**:
   - **Condição:** assunto inclui `[Aurora]`.
   - **Ação:** mover para a pasta `aurora`.
   - Marque **Parar de processar mais regras**.

Use uma pasta só. O gatilho do Logic App vigia apenas uma pasta, e a separação por setor acontece no Data Lake.

### 3.1 Criar o recurso
1. No portal, abra **Aplicativos Lógicos** → **+ Adicionar**.
2. Configure:
   - **Plano:** **Consumo**, cobrado por execução. Não use Standard, que tem custo fixo.
   - **Grupo de recursos:** `rg-aurora-data-hub`.
   - **Nome:** `la-aurora-ingestao-email`.
   - **Região:** a mesma do storage.
3. Clique em **Revisar + criar** → **Criar**. Depois abra **Designer do aplicativo lógico**.

### 3.2 Gatilho: "Quando chega um novo email (V2)" (Outlook.com)
1. Entre com a conta **do gerente**.
2. Preencha os parâmetros:

| Parâmetro | Valor |
|---|---|
| Pasta | `aurora` |
| Filtro de assunto | `[Aurora]` |
| Somente com Anexos | Sim |
| Incluir Anexos | Sim |
| De | **vazio** (o filtro de assunto já basta, e na história do projeto há vários remetentes) |
| Importância | Any |

> **Não há frequência para configurar.** O gatilho é do tipo `ApiConnectionNotification`: o Outlook avisa o Logic App assim que o e-mail chega. Com `splitOn`, cada e-mail vira uma execução separada.

### 3.3 Compor `setor`
1. Clique em **+** abaixo do gatilho → **Adicionar uma ação** → **Compor** (*Compose*).
2. Renomeie a ação para `setor`.
3. Em **Entradas**, clique em **fx**, cole a expressão abaixo e clique em **Adicionar**:

```
toLower(replace(split(split(triggerBody()?['subject'], '][')[1], ']')[0], 'í', 'i'))
```

A expressão pega o texto entre o segundo `[` e o `]` seguinte, passa para minúsculas e tira o acento:

| Assunto | Saída |
|---|---|
| `[Aurora][Vendas] Relatório 2026-01` | `vendas` |
| `[Aurora][Financeiro] ...` | `financeiro` |
| `[Aurora][RH] ...` | `rh` |
| `[Aurora][Logística] ...` | `logistica` |
| `[Aurora][Marketing] ...` | `marketing` |

### 3.4 Para cada anexo
1. Clique em **+** abaixo de `setor` → **Controle** → **Para cada** (*For each*).
2. No campo **Selecionar uma Saída de Etapas Anteriores**, use uma destas opções:
   - **fx:** `triggerBody()?['Attachments']`;
   - **⚡** → grupo do gatilho → **Ver mais** → **Anexos**.

### 3.5 Condição (dentro do Para cada)
1. Clique em **+** dentro do loop → **Controle** → **Condição**.
2. Monte a comparação:
   - **Esquerda:** ⚡ **Nome dos anexos**, ou **fx** `items('Para_cada')?['Name']`.
   - **Operador:** **termina com** (*ends with*).
   - **Direita:** `.xlsx`.

### 3.6 Carregar blob (ramo Verdadeiro)
1. Clique em **+** no ramo **Verdadeiro** → **Armazenamento de Blobs do Azure** → **Carregar blob no armazenamento**. Nas versões antigas, a ação se chama "Criar blob (V2)".
2. Crie a conexão:
   - **Autenticação:** Chave de Acesso.
   - **Conta:** `staurorahub2026`.
   - **Chave:** key1.
3. Preencha os campos:

| Campo | Valor |
|---|---|
| Nome da conta de armazenamento | *Usar configurações de conexão* |
| Caminho da pasta | digite `/entrada-email/` e insira **fx** `outputs('setor')` (clicar em ⚡ `setor` nesse campo pode não funcionar) |
| Nome do blob | ⚡ **Nome dos anexos**, ou **fx** `items('Para_cada')?['Name']` |
| Conteúdo do blob | ⚡ **Conteúdo dos anexos**, ou **fx** `base64ToBinary(items('Para_cada')?['ContentBytes'])` |

> ⚠️ Nas expressões, `Para_cada` é o nome exato do loop, com `_` no lugar dos espaços. Se o loop se chamar "For each", use `items('For_each')`.

O ramo **Falso** fica vazio por enquanto. Ele está reservado para o agente de IA avisar o remetente quando o anexo não for `.xlsx`.

### 3.7 Testar
1. No designer, clique em **Run draft**.
2. Envie um e-mail de teste:
   ```
   python scripts/enviar_emails.py --setor vendas --mes 2026-01 --enviar
   ```
3. Verifique:
   - **Outlook:** o e-mail está na pasta `aurora`.
   - **Run history:** todas as etapas aparecem em verde, e a saída de `setor` é `vendas`.
   - **Fabric:** existe `lh_aurora` → `Files/entrada-email/vendas/vendas_2026-01.xlsx`.
4. Se o `.xlsx` chegar corrompido, use a expressão com `base64ToBinary` no *Conteúdo do blob*.

### 3.8 Publicar
Com o teste verde, clique em **Publish**. O designer trabalha com rascunho (*Draft*), e sem publicar o fluxo não roda sozinho.

---

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| O Logic App não dispara | O fluxo não foi publicado, a regra do Outlook move o e-mail para outra pasta ou o campo **De** está filtrando o remetente |
| Erro ao conectar o Outlook.com | Bloqueio da conta pessoal no conector. Plano B: Azure Function (Python) + Microsoft Graph |
| Pasta com nome estranho no Data Lake | O assunto fugiu do padrão `[Aurora][Setor]`. Confira a saída de `setor` no Run history |
| Arquivo não aparece no Fabric | O atalho aponta para outro contêiner ou a URL usa `blob` em vez de `dfs` |
| `.xlsx` corrompido | Use `base64ToBinary(...)` no conteúdo do blob |

## Próximos passos
- Ajustar o notebook `01_bronze_ingestao` para ler de `Files/entrada-email/<setor>/`.
- Agendar o notebook com um pipeline do Fabric.
- Inserir o agente de IA para validar os arquivos antes da carga.
