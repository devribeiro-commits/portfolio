# zabbix-ack-automation

Automação de ACK (reconhecimento) de alertas no Zabbix, em produção desde julho de 2026.

## Problema

Em plantões de 12h, a fila de monitoramento acumula alertas que precisam ser reconhecidos (ACK) para indicar que já estão em tratamento. Fazer isso manualmente, alerta por alerta, toma tempo e atrasa a triagem dos incidentes que realmente precisam de atenção.

## Solução

Script em Python que consome a Zabbix API para listar problemas não reconhecidos e reconhecer automaticamente apenas os alertas elegíveis, seguindo um padrão definido pela equipe. O script roda via Batch (.bat) no Windows, em plantões de 12h.

> Este repositório é um template genérico. Não contém URL, usuário, token ou qualquer dado real de ambiente. Configure tudo por variáveis de ambiente (veja `.env.example`).

## Stack

- Python 3.10+
- Zabbix API (JSON-RPC)
- Batch (.bat) — Windows
- `requests`

## Como funciona

1. Autentica na Zabbix API com token (variável de ambiente).
2. Busca problemas ativos e não reconhecidos.
3. Filtra apenas os alertas elegíveis — por exemplo, por severidade e por nome do host/trigger, conforme configurado em `ack_alerts.py`.
4. Envia o ACK com uma mensagem padrão, registrando quem reconheceu.
5. Exibe um resumo no console: quantos alertas foram encontrados, quantos foram reconhecidos e quantos foram ignorados.

## Como rodar

```bash
# 1. Copie o arquivo de exemplo e preencha com os dados do seu ambiente
cp .env.example .env

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Rode em modo simulação primeiro (não faz ACK de verdade)
python ack_alerts.py --dry-run

# 4. Rode de verdade
python ack_alerts.py
```

No Windows, dá para agendar / rodar pelo `run_ack.bat`.

## Configuração

Variáveis de ambiente (arquivo `.env`):

| Variável | Descrição |
|---|---|
| `ZABBIX_URL` | URL base da API do Zabbix, ex.: `https://zabbix.exemplo.com/api_jsonrpc.php` |
| `ZABBIX_TOKEN` | Token de API do Zabbix |
| `ZABBIX_ACK_MESSAGE` | Mensagem padrão do ACK (opcional) |
| `ACK_MIN_SEVERITY` | Severidade mínima para reconhecer (0–5, padrão: 2) |
| `ACK_DRY_RUN` | `true` para simular sem reconhecer |

Nunca commite o arquivo `.env` com credenciais reais.

## Arquivos

- `ack_alerts.py` — script principal
- `run_ack.bat` — atalho para rodar no Windows
- `.env.example` — exemplo de configuração
- `requirements.txt` — dependências Python
