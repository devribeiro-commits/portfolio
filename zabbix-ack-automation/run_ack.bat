@echo off
REM run_ack.bat — Executa a automação de ACK do Zabbix (template)
REM Configure ZABBIX_URL e ZABBIX_TOKEN no arquivo .env antes de rodar.
REM Para simular sem reconhecer nada, use: run_ack.bat --dry-run

cd /d %~dp0
python ack_alerts.py %*
pause
