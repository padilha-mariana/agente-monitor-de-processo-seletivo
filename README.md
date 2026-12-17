# Monitor de Concursos e Processos Seletivos

Automação gratuita em Python + GitHub Actions criada para monitorar páginas de bancas de concurso (Cebraspe, FGV, FCC, IBFC, etc.) e processos seletivos.

O robô acessa os sites configurados 2 vezes ao dia (08h e 18h – horário de Brasília), compara os links e documentos publicados com a verificação anterior e envia um e-mail em HTML apenas quando houver novidade real — evitando spam e alertas falsos.

## Funcionalidades

* **Monitoramento automático na nuvem:** roda direto no GitHub Actions, sem precisar deixar o computador ligado nem pagar servidor.
* **Detecção inteligente de mudanças:** salva o estado atual em `state.json` e compara apenas os novos links/PDFs adicionados na página.
* **Redução de ruído:** ignora menus, scripts, estilos e rodapés.
* **Alertas por e-mail para vários destinatários:** ideal para compartilhar com grupos de estudo e colegas.
* **Execução manual:** permite testar ou rodar fora do horário agendado com um clique na aba Actions.

## Estrutura do Projeto

```text
monitor-concursos/
├── .github/
│   └── workflows/
│       └── monitor.yml   # Agendamento automático (GitHub Actions)
├── monitor.py            # Script principal de scraping e envio de e-mail
├── requirements.txt      # Dependências Python (requests, beautifulsoup4)
├── urls.json             # Lista de sites monitorados
└── state.json            # Gerado automaticamente para salvar o histórico
```
## Como configurar (em 5 minutos)
Copie o repositório: clique em Fork (no canto superior direito) ou suba os arquivos para o seu GitHub.

Edite o urls.json: adicione os nomes e URLs das páginas que deseja monitorar.

Crie uma Senha de App no Gmail: acesse sua Conta Google > Segurança > ative a Verificação em duas etapas > pesquise por Senhas de app e gere um código de 16 letras.

Configure os Secrets no GitHub: vá em Settings > Secrets and variables > Actions > New repository secret e crie:

EMAIL_USER: seu Gmail remetente.

EMAIL_PASS: a senha de app de 16 letras.

EMAIL_TO: e-mails que vão receber os alertas (separados por vírgula).

Primeira execução: vá em Actions > Monitor de Concursos e Processos Seletivos > Run workflow para criar o arquivo inicial state.json.
