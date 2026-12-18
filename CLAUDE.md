# Aurora Data Hub: instruções para o Claude

## Commits

- **Nunca** incluir `Co-Authored-By: Claude`, "Generated with Claude Code" ou qualquer marca de autoria do Claude em commits ou PRs. A autoria é só do dono do repositório.

## Tutorial vivo (`tutorial.md`)

- O `tutorial.md`, na raiz, é o passo a passo para recriar o ambiente do zero (Azure + Fabric) num projeto futuro.
- **A cada etapa concluída na conversa, atualize o `tutorial.md`** com o que foi feito de verdade: cliques, nomes, valores usados.
- **Só fica no tutorial o que deu certo.** Se um passo der errado, apague-o e escreva no lugar o caminho que funcionou. Nada de tentativas que falharam no meio do passo a passo.
- Erros que alguém pode encontrar de novo vão só na tabela "Problemas já encontrados" (sintoma → causa → solução), nunca como passo.
- Troque "*(a detalhar)*" pelo passo a passo real quando a etapa for executada, e atualize a linha de **Status** no topo.
- Não invente passos que ainda não foram executados: o que não foi feito continua como roteiro.

### Formato

- **Caminhos de navegação** sempre no formato `Tela → Menu → Opção`, em negrito. Ex.: **Configurações do workspace → Integração com o Git → GitHub**.
- **Emojis** para facilitar a leitura quando ajudarem, de forma consistente:
  - ☁️ Azure · 🧵 Fabric · 🐙 GitHub · 💻 terminal/local
  - ✅ resultado esperado / conferência · ⚠️ atenção · 💰 custo · ⏸️ pausar/retomar · 🛠️ solução de problema
- Use tabelas para formulários (campo → valor).
- **Todo valor pedido num passo (URL, chave, ID, nome de servidor, etc.) vem com onde encontrá-lo**, no formato de caminho. Ex.: "URL: ☁️ **Contas de armazenamento → `<conta>` → Configurações → Pontos de extremidade → Data Lake Storage**". Nunca pedir um valor sem dizer de onde ele sai.
