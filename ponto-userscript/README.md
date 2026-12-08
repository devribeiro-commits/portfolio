# ponto-userscript

Userscript de controle de ponto, com lembretes automáticos diários de marcação de turno. Criado em maio de 2026.

## Problema

Em escala 12x36, é fácil esquecer de marcar o ponto no início ou no fim do turno — e aí o registro fica incompleto e precisa ser corrigido depois.

## Solução

Um userscript em JavaScript, rodando no Tampermonkey, que mostra lembretes automáticos na página do sistema de ponto, nos horários de marcação de turno, e destaca o botão / campo de marcação para não passar batido.

> Este repositório é um template genérico. Não contém URL interna, login, senha ou dado de nenhuma empresa. Ajuste o `@match` e os horários para o seu sistema de ponto.

## Stack

- JavaScript (vanilla)
- Tampermonkey
- HTML/CSS (para o lembrete na página)

## Como funciona

1. O script roda quando a página do sistema de ponto é carregada.
2. Verifica o horário atual e compara com os horários de marcação configurados.
3. Se estiver perto do horário de marcar o ponto, exibe um lembrete fixo na tela, com o horário e um botão para ir direto à marcação.
4. O lembrete pode ser dispensado depois de marcar, e só volta no próximo horário configurado.

## Como instalar

1. Instale a extensão Tampermonkey no navegador.
2. No Tampermonkey, crie um novo script e cole o conteúdo de `ponto-reminder.user.js`.
3. Ajuste no cabeçalho do script:
   - `@match` — o endereço do seu sistema de ponto
   - `HORARIOS` — os horários de marcação do seu turno
4. Salve, recarregue a página do ponto e teste.

## Configuração

No início do arquivo `ponto-reminder.user.js`:

```js
const HORARIOS = ["06:00", "18:00"]; // horários de marcação do turno
const MINUTOS_ANTECEDENCIA = 15;     // avisar 15 min antes
```

Ajuste os horários para a sua escala. O script não envia, não lê e não guarda nenhuma credencial — só mostra o lembrete na tela.

## Arquivos

- `ponto-reminder.user.js` — userscript principal
