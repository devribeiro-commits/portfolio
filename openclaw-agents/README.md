# openclaw-agents

Experimentação com OpenClaw, n8n e agentes de IA. Projeto de estudo da formação Engenheiro de Agentes de IA (Asimov Academy).

## O que foi estudado

- O que é um agente de IA e como ele decide o próximo passo
- OpenClaw: configuração de um agente local, com ferramentas e memória
- Integração de agentes com n8n: o agente decide, o n8n executa o workflow
- LLMs na prática: ChatGPT, Claude Desktop e Claude Code
- Prompts para atendimento, triagem e automação de tarefas repetitivas

## O que eu fiz

- Configurei um agente OpenClaw de exemplo, com ferramentas básicas e um prompt de atendimento
- Testei fluxos em que o agente recebe uma mensagem, consulta uma ferramenta e responde
- Estudei a integração com n8n para automatizar tarefas a partir da decisão do agente

> Este repositório é de estudo, não é um produto em produção. O exemplo abaixo é uma configuração genérica, sem chaves de API ou dados reais.

## Exemplo simples de configuração

Veja `openclaw.config.example.json`. Para usar:

1. Instale o OpenClaw seguindo a documentação oficial.
2. Copie o arquivo de exemplo para a sua configuração local.
3. Preencha suas credenciais no seu ambiente — nunca commite chaves reais.
4. Ajuste o prompt do agente para o seu caso de uso.

```json
{
  "agent": {
    "name": "assistente-exemplo",
    "instructions": "Você é um assistente que ajuda a organizar tarefas. Responda em português, de forma clara e objetiva."
  },
  "tools": ["web", "arquivos", "n8n-webhook"]
}
```

## Stack

- OpenClaw
- n8n
- LLMs: OpenAI / Claude
- JavaScript / JSON

## Arquivos

- `openclaw.config.example.json` — exemplo genérico de configuração
