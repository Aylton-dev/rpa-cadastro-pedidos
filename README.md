# RPA de cadastro de pedidos

Automação em Python que lê pedidos de uma planilha Excel e realiza o checkout de cada item no [SauceDemo](https://www.saucedemo.com), uma loja virtual de demonstração. Ao final, gera outra planilha com o resultado de cada pedido, registra a execução em log e salva capturas de tela para pedidos que falharem.

> Este projeto interage com um site de demonstração. O identificador do pedido (`id_pedido`) serve para rastreamento na planilha; o site não recebe esse identificador como parte do checkout.

## O que a automação faz

1. Lê `data/entrada.xlsx`. Se o arquivo não existir, cria uma planilha de exemplo.
2. Abre o Chrome, acessa o SauceDemo e autentica com as credenciais configuradas.
3. Para cada linha que ainda não estiver marcada como `SUCESSO`, procura o produto pelo nome, adiciona-o ao carrinho e preenche os dados de entrega.
4. Tenta processar o pedido até o limite definido em `MAX_RETRIES`.
5. Registra o status, o número de tentativas, a mensagem e a data de processamento.
6. Salva `data/relatorio_final.xlsx`, com cabeçalho e status formatados. Em caso de falha, tenta salvar uma captura em `screenshots/`.

Pedidos já marcados como `SUCESSO` são ignorados nas próximas execuções. Pedidos com erro podem ser tentados novamente ao executar o programa outra vez. O relatório é recriado a cada execução; mantenha uma cópia se precisar preservar resultados anteriores.

## Tecnologias

- **Python**
- **Selenium** para controlar o navegador Chrome
- **pandas** para ler e atualizar os dados tabulares
- **openpyxl** para ler, escrever e formatar arquivos Excel
- **python-dotenv** para carregar configurações de um arquivo `.env`

As dependências estão listadas em [`requirements.txt`](requirements.txt). É necessário ter o Google Chrome instalado. O Selenium 4 gerencia o driver do navegador conforme a instalação local e a disponibilidade do ambiente.

## Requisitos

- Windows (os comandos abaixo usam PowerShell)
- Python 3.10 ou superior
- Google Chrome
- Acesso à internet para abrir o SauceDemo e, quando necessário, obter o driver do Chrome

## Instalação e execução

No PowerShell, na pasta do projeto:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python src\main.py
```

## Planilha de entrada

O arquivo de entrada é `data/entrada.xlsx`, na primeira aba. Cada linha representa um pedido. A planilha de exemplo incluída no projeto usa estas colunas:

| Coluna | Obrigatória para processar | Descrição |
| --- | --- | --- |
| `id_pedido` | Sim | Identificador usado para relacionar o pedido ao log e à captura de tela. |
| `nome` | Sim | Nome para o formulário de checkout. |
| `sobrenome` | Sim | Sobrenome para o formulário de checkout. |
| `cep` | Sim | CEP para o formulário de checkout. |
| `produto` | Sim | Nome exato do produto como aparece no catálogo do SauceDemo. |
| `status` | Não | Resultado do processamento. `SUCESSO` faz com que a linha seja ignorada na próxima execução. |
| `tentativas` | Não | Número de tentativas registrado. |
| `mensagem` | Não | Mensagem de confirmação ou detalhe do erro. |
| `processado_em` | Não | Data e hora do processamento. |

As colunas de resultado são criadas automaticamente se estiverem ausentes. Linhas com `nome`, `sobrenome`, `cep` ou `produto` vazios são marcadas com erro. Para CEPs que começam com zero, formate a coluna como **Texto** no Excel para preservar o valor.

## Configuração

As variáveis são carregadas de `.env`. Os valores padrão também estão definidos em `src/config.py`.

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `BASE_URL` | `https://www.saucedemo.com` | Endereço do site de demonstração. |
| `APP_USER` | `standard_user` | Usuário do SauceDemo. |
| `APP_PASSWORD` | `secret_sauce` | Senha do usuário do SauceDemo. |
| `HEADLESS` | `false` | Use `true` para executar o Chrome sem janela visível. |
| `TIMEOUT_SECONDS` | `10` | Tempo máximo de espera por elementos da página. |
| `MAX_RETRIES` | `2` | Número máximo de tentativas por pedido em uma execução. |

## Arquivos gerados

- `data/relatorio_final.xlsx` — relatório da execução; substituído na próxima execução.
- `logs/execucao.log` — eventos e erros registrados no console e no arquivo.
- `screenshots/` — capturas de tela associadas a pedidos que falharam.

O programa cria os diretórios necessários ao iniciar. Logs, capturas e o relatório gerado são saídas locais e estão ignorados pelo Git.

## Estrutura do projeto

```text
.
├── data/
│   ├── entrada.xlsx
│   └── relatorio_final.xlsx
├── logs/
├── screenshots/
├── src/
│   ├── browser.py      # Inicialização e opções do Chrome
│   ├── config.py       # Caminhos, variáveis de ambiente e logger
│   ├── main.py         # Leitura da planilha e fluxo de processamento
│   └── pages.py        # Interações com as páginas de login e checkout
├── .env.example        # Exemplo de configuração local
└── requirements.txt    # Dependências Python
```
