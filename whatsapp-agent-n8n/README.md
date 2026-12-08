# whatsapp-agent-n8n

Agente de atendimento no WhatsApp com n8n + OpenAI. Projeto de estudo da formação Engenheiro de Agentes de IA (Asimov Academy).

## Problema

Pequenos negócios perdem leads porque não conseguem responder no WhatsApp fora do horário comercial, qualificar o cliente ou agendar um atendimento — tudo manualmente.

## Solução

Um workflow no n8n que recebe mensagens do WhatsApp, usa um agente de IA (OpenAI) para entender a intenção do cliente, responde de forma contextual, consulta a agenda (Google Agenda) e registra o contato (Google Sheets).

> Este repositório é um workflow de exemplo para estudo. Não contém tokens, chaves de API, números de telefone ou dados reais. Configure as credenciais no seu próprio n8n.

## Stack

- n8n (self-hosted ou cloud)
- OpenAI (GPT)
- WhatsApp (via webhook / Evolution API ou API oficial — configure no seu ambiente)
- Google Agenda
- Google Sheets

## Fluxo

```
WhatsApp (webhook)
  → n8n: recebe a mensagem
  → OpenAI Agent: entende a intenção, mantém o contexto da conversa
  → Se for agendamento: consulta / cria evento no Google Agenda
  → Registra o contato e o resumo no Google Sheets
  → Responde o cliente no WhatsApp
```

Nodes do workflow de exemplo (`workflow-whatsapp-agent.json`):

1. **Webhook — WhatsApp** — recebe a mensagem
2. **AI Agent (OpenAI)** — interpreta a mensagem e decide a resposta
3. **Google Calendar** — verifica disponibilidade e cria o agendamento
4. **Google Sheets** — registra nome, telefone, intenção e resumo
5. **WhatsApp — Enviar mensagem** — responde o cliente

## Como importar no n8n

1. No n8n, vá em **Workflows → Import from File**.
2. Selecione `workflow-whatsapp-agent.json`.
3. Conecte suas credenciais em cada node:
   - OpenAI API
   - Google Agenda
   - Google Sheets
   - WhatsApp (webhook / provedor da sua escolha)
4. Ative o workflow e teste com uma mensagem de exemplo.

## Configuração

- Crie as credenciais no n8n — nunca coloque chaves diretamente no JSON do workflow.
- Ajuste o prompt do agente no node OpenAI para o seu negócio (tom, serviços, horários).
- Ajuste a planilha e a agenda para os seus dados.

## Arquivos

- `workflow-whatsapp-agent.json` — workflow n8n de exemplo
