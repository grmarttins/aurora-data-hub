# Fabric App e Data Agent

Esta é a camada de consumo do projeto. O gerente usa dois caminhos sobre o mesmo modelo `sm_aurora`:

- **App** (aplicativo do Power BI): o relatório `rel_aurora` publicado para a audiência, com um link só.
- **Data Agent**: perguntas em português sobre os dados ("qual a receita de março por região?").

O Data Agent usa o modelo semântico como fonte. Por isso as medidas e as tabelas do `sm_aurora` têm **descrições** (no TMDL, linhas `///`): o agente escolhe a medida certa lendo o nome e a descrição.

## 1. Pré-requisitos do tenant

Em **Portal de administração → Configurações de locatário**, confirme (os nomes podem variar, pois o recurso está em prévia):

| Configuração | Estado |
|---|---|
| Os usuários podem criar e compartilhar itens do tipo Data agent | Habilitado |
| Copilot e Azure OpenAI Service | Habilitado |
| Os dados enviados ao Azure OpenAI podem ser processados fora da região geográfica da capacidade | Habilitado (a capacidade está em Brazil South) |
| Pontos de extremidade XMLA | Já habilitado |

A capacidade precisa ser Fabric **paga (F2 ou maior)**. A capacidade trial **não** permite criar Data Agent ("Não é possível criar agentes de dados nesse espaço de trabalho: um administrador precisa alterar o tipo de SKU"). O Fabric App funciona no trial.

## 2. Data Agent

1. No workspace `aurora-data-hub`: **Novo item → Data agent**. Nome sugerido: `da_aurora`.
2. **Adicionar fonte de dados** → modelo semântico `sm_aurora`. Selecione todas as tabelas, incluindo a `_Medidas`.
3. Abra **Instruções do agente** e cole o texto abaixo.
4. Teste com as perguntas da seção 4 e ajuste as instruções se alguma resposta vier errada.
5. Publique o agente e compartilhe com a audiência.

### Instruções do agente

```text
Você é o assistente de dados da Distribuidora Aurora. Responda sempre em português do Brasil, de forma curta, citando o período e a unidade (R$, %, quantidade).

Regras de negócio:
- Use sempre as medidas da tabela _Medidas. Não some colunas das tabelas de fato quando já existe uma medida para o indicador.
- Receita considera só pedidos com status Faturado. Pedidos Cancelados não entram na receita.
- Headcount e Folha Mensal são fotos mensais: nunca some entre meses. Para um período, use o último mês.
- ROAS é um indicador geral (receita total dividida pelo investimento), não é por campanha.
- "Entregas" usa a data de envio. "Entregas por Data de Entrega" usa a data em que foi entregue.
- Quando a pergunta não informar período, use todo o período disponível e diga isso na resposta.
- Se a pergunta não puder ser respondida com os dados do modelo, diga isso em vez de estimar.

Setores: Vendas, Logística, Financeiro, RH e Marketing. Filiais são agrupadas por região (dim_filial).
```

## 3. Fabric App (aplicativo do Power BI)

1. No workspace: **Criar aplicativo**.
2. **Configuração:** nome `Aurora Data Hub`, descrição curta e cor do tema.
3. **Conteúdo:** adicione o relatório `rel_aurora` e defina-o como página inicial.
4. **Audiência:** crie a audiência "Gerência" e dê acesso às pessoas ou ao grupo.
5. **Publicar.** Compartilhe o link do app.

Antes de publicar, revise as 5 páginas do relatório (cores, títulos e formatos). Depois de publicado, a atualização do app é manual: ajuste o relatório e use **Atualizar aplicativo**.

## 4. Perguntas para validar o agente

| Pergunta | Medida esperada |
|---|---|
| Qual foi a receita por mês? | `Receita` |
| Qual o ticket médio por categoria de produto? | `Ticket Médio` |
| Qual a taxa de cancelamento por filial? | `Taxa de Cancelamento` |
| Qual o percentual de entregas no prazo por transportadora? | `% No Prazo` |
| Quanto gastamos de despesa acima do orçado? | `Desvio Orçamento Despesa %` |
| Qual o headcount atual por departamento? | `Headcount` |
| Qual o turnover do último trimestre? | `Turnover %` |
| Qual campanha teve o menor custo por lead? | `CPL` |

Para cada pergunta, confira o número contra o relatório. Se divergir, o problema costuma estar nas instruções ou na descrição da medida.

## 5. Versionamento

O Data Agent e o app também podem ser versionados pelo Git integration, mas o suporte ainda é parcial por estar em prévia. Se o item aparecer em **Controle do código-fonte**, confirme e faça o pull para o repositório.
