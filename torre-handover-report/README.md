# Torre Handover Report

Script em Python que automatiza a montagem da passagem de turno em uma
Torre de Controle de NOC integrada ao Zabbix.

Ele lê os incidentes da Torre, filtra os escalados para terceiros
(**EscTP**) e os pendentes (**PD**), e monta o relatório já formatado
no bloco de notas pessoal do operador. O operador só preenche as
observações ("Aguardando:") e transfere para o handover.

## Lógica

1. Conecta na Torre com o login do próprio operador (cookie de sessão).
2. `GET /api/stream` — lê a lista atual de incidentes, da mesma forma
   que a tela da Torre faz ao abrir (SSE, primeiro snapshot).
3. Filtra os incidentes pelo status atual (`ultTag`): apenas EscTP e PD.
4. `GET /api/manutencoes` — lê as manutenções ativas.
5. Monta o relatório: agrupa por status, ordena por severidade e tempo
   aberto, EscTP em roxo e PD em amarelo, com "Aguardando:" em branco.
6. `GET /api/notas` — lê o bloco atual e salva um backup local antes
   de qualquer alteração.
7. Pede confirmação: sobrescrever, acrescentar ou cancelar.
8. `PUT /api/notas` — grava o relatório formatado no bloco pessoal do
   operador, pela mesma rota que o editor da Torre usa ao digitar.
9. Relê o bloco para conferir a gravação.

## Modos

| Arquivo | O que faz |
|---|---|
| `gerar-na-torre.bat` | EscTP + PD direto no bloco de notas da Torre |
| `gerar-na-torre-so-esctp.bat` | Só EscTP direto no bloco |
| `gerar-limpo.bat` | EscTP + PD em `relatorio.txt` limpo |
| `gerar-limpo-so-esctp.bat` | Só EscTP em `relatorio.txt` limpo |

Notas já preenchidas em "Aguardando:" são preservadas entre gerações
(arquivo local `aguardando_notas.json`).

## Segurança e limites

- Nos incidentes, o script só lê (GET). Não altera incidente, ACK,
  escalação, observação nem métrica de ninguém.
- A única escrita é no bloco de notas pessoal do próprio operador,
  com o login dele, sem conta de administrador.
- Antes de gravar, salva backup local e pede confirmação.
- O script não decide nada sozinho: observações e transferência para
  o handover continuam sendo feitas pelo operador.
- Apenas biblioteca padrão do Python (`urllib`, `json`, `ssl`,
  `datetime` etc.), sem `pip install` e sem enviar dados para fora.

## Uso

1. Deixe o `.py` e os `.bat` na mesma pasta.
2. Rode o `.bat` desejado.
3. Informe o endereço da Torre e cole o cookie da sua sessão
   (F12 > Rede > `stream` > Cabeçalhos > `Cookie:`). O cookie nunca
   é salvo em arquivo, a menos que você o fixe manualmente no código.

> Desenvolvido com apoio de IA, testado e validado em uso real no turno.
