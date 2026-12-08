"""
ack_alerts.py — Template genérico de automação de ACK de alertas no Zabbix.

Reconhece automaticamente alertas elegíveis via Zabbix API (JSON-RPC).

ATENÇÃO: este é um template. Não contém URL, usuário, token ou dados
reais de nenhum ambiente. Configure tudo por variáveis de ambiente.

Uso:
    python ack_alerts.py --dry-run   # simula, sem reconhecer nada
    python ack_alerts.py             # reconhece os alertas elegíveis
"""

import argparse
import json
import os
import sys

try:
    import requests
except ImportError:
    print("Instale as dependências: pip install -r requirements.txt")
    sys.exit(1)


def load_config():
    """Lê a configuração das variáveis de ambiente."""
    url = os.getenv("ZABBIX_URL", "").strip()
    token = os.getenv("ZABBIX_TOKEN", "").strip()
    if not url or not token:
        print("Erro: defina ZABBIX_URL e ZABBIX_TOKEN no ambiente ou no arquivo .env")
        print("Veja o arquivo .env.example")
        sys.exit(1)
    return {
        "url": url,
        "token": token,
        "message": os.getenv("ZABBIX_ACK_MESSAGE", "Reconhecido automaticamente — em tratamento."),
        "min_severity": int(os.getenv("ACK_MIN_SEVERITY", "2")),
    }


def zabbix_call(config, method, params):
    """Faz uma chamada JSON-RPC à Zabbix API usando token."""
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "auth": config["token"],
        "id": 1,
    }
    response = requests.post(config["url"], json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(f"Erro da Zabbix API: {data['error']}")
    return data.get("result")


def get_unacknowledged_problems(config):
    """Busca problemas ativos e não reconhecidos, acima da severidade mínima."""
    return zabbix_call(config, "problem.get", {
        "output": ["eventid", "name", "severity", "acknowledged"],
        "acknowledged": False,
        "severities": list(range(config["min_severity"], 6)),
        "sortfield": ["eventid"],
        "sortorder": "DESC",
        "limit": 100,
    }) or []


def is_eligible(problem):
    """
    Decide se um alerta é elegível para ACK automático.

    Ajuste esta função para a regra da sua equipe — por exemplo,
    reconhecer apenas determinados hosts, triggers ou severidades,
    e nunca reconhecer alertas críticos sem triagem humana.
    """
    # Exemplo: não reconhecer automaticamente severidade 5 (desastre).
    # Descomente / ajuste conforme a regra do seu time.
    # if int(problem.get("severity", 0)) >= 5:
    #     return False
    return True


def acknowledge(config, event_ids, dry_run):
    """Envia o ACK para uma lista de eventos."""
    if dry_run:
        print(f"[DRY-RUN] Reconheceria {len(event_ids)} alerta(s). Nenhum ACK foi enviado.")
        return len(event_ids)
    result = zabbix_call(config, "event.acknowledge", {
        "eventids": event_ids,
        "action": 2,  # 2 = acknowledge
        "message": config["message"],
    })
    return len(result) if isinstance(result, list) else len(event_ids)


def main():
    parser = argparse.ArgumentParser(description="ACK automático de alertas do Zabbix (template)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Simula sem enviar ACK de verdade")
    args = parser.parse_args()

    dry_run = args.dry_run or os.getenv("ACK_DRY_RUN", "").lower() == "true"
    config = load_config()

    problems = get_unacknowledged_problems(config)
    print(f"Alertas não reconhecidos encontrados: {len(problems)}")

    eligible = [p for p in problems if is_eligible(p)]
    ignored = len(problems) - len(eligible)
    print(f"Elegíveis para ACK automático: {len(eligible)}")
    print(f"Ignorados pela regra: {ignored}")

    if not eligible:
        print("Nada para reconhecer.")
        return

    event_ids = [p["eventid"] for p in eligible]
    acknowledged = acknowledge(config, event_ids, dry_run)
    print(f"ACK enviado para {acknowledged} alerta(s)." if not dry_run
          else f"[DRY-RUN] {acknowledged} alerta(s) seriam reconhecidos.")


if __name__ == "__main__":
    main()
