#!/usr/bin/env python3
"""
Relatório TXT dos incidentes EscTP da Torre de Controle.

Uso (Windows): dê dois cliques em um dos .bat na mesma pasta:
gerar-so-esctp.bat / gerar-esctp-e-pd.bat (formato completo) ou
gerar-limpo.bat / gerar-limpo-so-esctp.bat (formato limpo).
Uso (terminal): python relatorio_torre.py [esctp|esctp-pd|limpo|limpo-esctp]

Não precisa instalar nada: usa só a biblioteca padrão do Python.
O script pede o endereço da Torre e o cookie da sua sessão logada.
Ele faz apenas GET em /api/stream e /api/manutencoes, lê o primeiro
snapshot, desconecta e gera relatorio.txt (um arquivo só, os dois
modos sobrescrevem) com host, status, problema, próximos passos
(a última observação registrada no incidente, campo msgs) e a
seção de manutenções ativas no final.
Nenhuma alteração é feita na Torre.

O endereço da Torre fica salvo em torre_config.txt (só o endereço,
NUNCA o cookie), então nas próximas vezes é só colar o cookie.
"""

import getpass
import html
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(AQUI, "torre_config.txt")
SAIDA = os.path.join(AQUI, "relatorio.txt")

# === PREENCHA AQUI PRA NÃO DIGITAR TODA VEZ (opcional) ===
# Endereço da Torre, ex.: "https://torre.exemplo.local"
TORRE_FIXA = ""
# Cookie da sua sessão logada, ex.: "nome=valor"
# ATENÇÃO: cookie é como senha. Quem abrir este arquivo entra na Torre
# como você. Só fixe se o PC for só seu. Ele expira: quando parar de
# funcionar, pegue um novo no F12 e troque aqui.
COOKIE_FIXO = ""
# ==========================================================
# Notas 'Aguardando:' preenchidas à mão, guardadas à parte pra não se
# perderem ao trocar de modo (ex.: limpo -> limpo só EscTP -> limpo,
# ou rodar um .bat completo no meio). Só as notas, nada da Torre.
NOTAS = os.path.join(AQUI, "aguardando_notas.json")


def _texto_de(valor) -> str:
    """Extrai o texto de uma observação, venha ela como texto ou objeto."""
    if isinstance(valor, str):
        return valor.strip()
    if isinstance(valor, dict):
        for chave in ("mensagem", "texto", "observacao", "obs", "comentario", "descricao"):
            texto = valor.get(chave)
            if isinstance(texto, str) and texto.strip():
                return texto.strip()
    return ""


def _clock_de(msg):
    """Momento da mensagem pra ordenar; aceita número ou texto numérico/ISO."""
    clock = msg.get("clock") if isinstance(msg, dict) else None
    if isinstance(clock, (int, float)):
        return (1, float(clock), "")
    if isinstance(clock, str) and clock.strip():
        try:
            return (1, float(clock), "")
        except ValueError:
            return (1, 0.0, clock)
    return (0, 0.0, "")


def proximos_passos(incidente) -> str:
    """
    Próximos passos = última observação registrada no incidente.

    A observação fica em msgs: lista de {clock, usuario, mensagem}.
    Pegamos a mensagem mais recente pelo clock (não confiamos só na
    ordem da lista). Se msgs estiver vazio, tentamos trat.ultima como
    reserva. Se não houver nenhuma, registramos que não há observação.
    """
    msgs = [m for m in (incidente.get("msgs") or []) if _texto_de(m)]
    if msgs:
        # max pelo clock; em empate, fica a última da lista
        mais_recente = max(enumerate(msgs), key=lambda par: (_clock_de(par[1]), par[0]))[1]
        return _texto_de(mais_recente)

    trat = incidente.get("trat")
    if isinstance(trat, dict):
        texto = _texto_de(trat.get("ultima"))
        if texto:
            return texto

    return "Sem observação registrada."


def normalizar_base(entrada: str) -> str:
    """Aceita 'torre.exemplo.local', 'https://torre.exemplo.local', 'https://.../api/stream' etc."""
    entrada = (entrada or "").strip().strip('"').strip("'")
    if not entrada:
        return ""
    if "://" not in entrada:
        entrada = "https://" + entrada
    partes = urllib.parse.urlparse(entrada)
    # Fica só com esquema + endereço; descarta caminho como /api/stream
    return f"{partes.scheme}://{partes.netloc}"


def normalizar_cookie(entrada: str) -> str:
    """Aceita colar a linha inteira 'Cookie: nome=valor' ou só 'nome=valor'."""
    cookie = (entrada or "").strip().strip('"').strip("'")
    if cookie.lower().startswith("cookie:"):
        cookie = cookie.split(":", 1)[1].strip()
    return cookie


def buscar_incidentes(base: str, cookie: str):
    url = base + "/api/stream"
    requisicao = urllib.request.Request(
        url,
        headers={"Cookie": cookie, "Accept": "text/event-stream"},
        method="GET",  # só leitura, não altera nada na Torre
    )
    # A Torre usa HTTPS interno com certificado não reconhecido ("Não seguro"
    # no navegador); sem isto o Python recusa a conexão.
    contexto = ssl._create_unverified_context()

    try:
        with urllib.request.urlopen(requisicao, timeout=30, context=contexto) as resposta:
            for linha_bruta in resposta:
                linha = linha_bruta.decode("utf-8", errors="replace").strip()
                if not linha.startswith("data:") or "incidentes" not in linha:
                    continue
                dados = json.loads(linha[5:].strip())
                return dados["incidentes"]  # primeiro snapshot completo
    except urllib.error.HTTPError as erro:
        if erro.code in (401, 403):
            raise RuntimeError(
                "A Torre recusou o cookie (provavelmente expirou). "
                "Recarregue a Torre no navegador, pegue o cookie de novo e rode outra vez."
            ) from erro
        raise RuntimeError(f"A Torre respondeu com erro HTTP {erro.code}.") from erro
    except urllib.error.URLError as erro:
        raise RuntimeError(
            "Não consegui conectar na Torre. Confira o endereço e se você está "
            f"na rede/VPN da empresa. Detalhe: {erro.reason}"
        ) from erro

    raise RuntimeError("Snapshot de incidentes não recebido. Confira endereço e cookie.")



def buscar_manutencoes(base: str, cookie: str):
    """GET /api/manutencoes -> lista de manutenções (itens). Só leitura."""
    url = base + "/api/manutencoes"
    requisicao = urllib.request.Request(
        url,
        headers={"Cookie": cookie, "Accept": "application/json"},
        method="GET",
    )
    contexto = ssl._create_unverified_context()
    with urllib.request.urlopen(requisicao, timeout=30, context=contexto) as resposta:
        dados = json.loads(resposta.read().decode("utf-8", errors="replace"))
    if isinstance(dados, dict):
        return dados.get("itens") or []
    return dados or []


def formatar_data(epoch) -> str:
    try:
        return datetime.fromtimestamp(int(epoch)).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError, OSError):
        return str(epoch or "Não informado")


def gerar_relatorio(incidentes, caminho=SAIDA, status=("EscTP", "PD"), manutencoes=None):
    # Antes de sobrescrever, guarda as notas manuais de um relatório
    # limpo anterior, pra elas voltarem na próxima geração limpa
    _sincronizar_notas(incidentes, caminho)
    # Estado atual do incidente fica em ultTag; tags guarda o histórico.
    escalados = [i for i in incidentes if i.get("ultTag") in status]

    linhas = [
        "RELATÓRIO DE INCIDENTES (" + " + ".join(status) + ")",
        f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "=" * 60,
        "",
    ]

    for i in escalados:
        host = i.get("host") or "Não informado"
        cliente = i.get("cliente") or ""
        problema = i.get("problema") or "Não informado"
        # Evita duplicar o cliente se o host já começar com ele
        nome = host if (not cliente or host.lower().startswith(cliente.lower())) else f"{cliente} - {host}"

        linhas.append(f"Host: {nome}")
        linhas.append(f"Status: {i.get('ultTag')}")
        linhas.append(f"Problema: {problema}")
        # Observação com várias linhas: indenta as continuações
        obs = proximos_passos(i).replace("\r\n", "\n").replace("\n", "\n   ")
        linhas.append(f"Próximos passos: {obs}")
        linhas.append("-" * 60)
        linhas.append("")  # linha em branco depois da separação

    linhas.append("=" * 60)
    linhas.append("MANUTENÇÕES ATIVAS")
    linhas.append("=" * 60)
    linhas.append("")

    if manutencoes:
        for m in manutencoes:
            linhas.append(f"Título: {m.get('titulo') or 'Não informado'}")
            if m.get("descricao"):
                linhas.append(f"Descrição: {m['descricao']}")
            hosts = m.get("hosts") or []
            if hosts:
                linhas.append("Hosts: " + ", ".join(str(h) for h in hosts))
            elif m.get("alvo"):
                linhas.append(f"Alvo: {m['alvo']}")
            linhas.append(f"Início: {formatar_data(m.get('inicio'))}")
            linhas.append(f"Fim: {formatar_data(m.get('fim'))}")
            linhas.append(f"Status: {m.get('status') or 'Não informado'}")
            linhas.append("-" * 60)
            linhas.append("")
    else:
        linhas.append("Nenhuma manutenção ativa.")
        linhas.append("")

    linhas.append(f"Total de manutenções ativas: {len(manutencoes or [])}")
    linhas.append(f"Total de incidentes ({' + '.join(status)}): {len(escalados)}")

    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    return len(escalados)



# ---------- Versão limpa (passagem de turno) ----------

_MENSAGENS_GENERICAS = {
    "ok", "ok.", "verificando", "verificando.", "em análise", "em analise",
    "analisando", "aguardando", "aguardando retorno", "ciente", "ack",
    "reconhecido", "escalado", "escalado para terceiros", "pendente",
}

_SEVERIDADES = {
    0: "Não classificada", 1: "Informação", 2: "Aviso",
    3: "Média", 4: "Alta", 5: "Desastre",
    "0": "Não classificada", "1": "Informação", "2": "Aviso",
    "3": "Média", "4": "Alta", "5": "Desastre",
}


def _severidade_numero(incidente) -> int:
    sev = incidente.get("sev")
    try:
        return int(sev)
    except (TypeError, ValueError):
        texto = str(sev or "").lower()
        for numero, nome in [(5, "desastre"), (4, "alta"), (3, "média"),
                             (3, "media"), (2, "aviso"), (1, "informação")]:
            if nome in texto:
                return numero
        return 0


def _tempo_aberto(incidente) -> str:
    inicio = incidente.get("inicio")
    try:
        segundos = int(datetime.now().timestamp()) - int(inicio)
    except (TypeError, ValueError):
        return ""
    if segundos < 0:
        return ""
    dias, resto = divmod(segundos, 86400)
    horas, resto = divmod(resto, 3600)
    minutos = resto // 60
    if dias:
        return f"há {dias}d{horas}h"
    if horas:
        return f"há {horas}h{minutos:02d}"
    return f"há {minutos}min"



_OPERADORAS = [
    "Claro", "Embratel", "VERO", "Vivo", "TIM", "Oi", "Algar", "V.tal",
    "Americanet", "Desktop", "Brisanet", "Unifique", "Ligga", "Copel",
]


def _resumo_por_regras(texto: str) -> str:
    """
    Resume a observação extraindo chamado, operadora/terceiro, prazo e
    quem está aguardando. Se não achar peças suficientes, devolve o
    texto cortado (quem chama decide).
    """
    partes = []

    # Quem está aguardando / com quem está a bola
    aguardando = re.search(
        r"aguardando\s+(?:o\s+|a\s+|os\s+|as\s+)?"
        r"(retorno\s+(?:da|do|de)\s+[\wÀ-ÿ]+(?:\s+(?:de|da|do)\s+[\wÀ-ÿ]+)?|operadora|cliente|terceiro|"
        r"equipe\s+de\s+campo|janela\s+de\s+manutenção|aprovação|peça|"
        r"fornecedor|responsável|retorno)",
        texto, re.IGNORECASE,
    )
    if aguardando:
        partes.append("Aguardando " + " ".join(aguardando.group(1).split()).lower())

    # Operadora citada
    for operadora in _OPERADORAS:
        if re.search(r"\b" + re.escape(operadora) + r"\b", texto, re.IGNORECASE):
            if not any(operadora.lower() in parte.lower() for parte in partes):
                partes.append(operadora)
            break

    # Número de chamado / protocolo
    chamado = re.search(
        r"(chamado|protocolo|ticket|incidente)\s*(?:n[ºo.]?\s*)?[:#]?\s*([A-Za-z0-9\-./]*\d[A-Za-z0-9\-./]*)",
        texto, re.IGNORECASE,
    )
    if chamado:
        partes.append(f"{chamado.group(1).lower()} {chamado.group(2).rstrip('.')}")

    # Prazo / previsão / janela com hora ou data
    prazo = re.search(
        r"(?:previsão|prazo|janela|retorno|normaliza\w*)[^.]{0,40}?"
        r"(\d{1,2}[:h]\d{0,2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?)",
        texto, re.IGNORECASE,
    )
    if prazo:
        partes.append(f"previsão {prazo.group(1)}")

    if len(partes) >= 2:
        resumo = ", ".join(partes)
        return resumo[0].upper() + resumo[1:] + "."
    return ""


def _observacao_limpa(incidente, limite=220) -> str:
    """Última observação com conteúdo de verdade, resumida em até 2 linhas."""
    msgs = [m for m in (incidente.get("msgs") or []) if isinstance(m, dict)]
    msgs.sort(key=lambda m: m.get("clock") or 0)
    for msg in reversed(msgs):
        texto = " ".join(str(msg.get("mensagem") or "").split())
        if not texto or texto.lower() in _MENSAGENS_GENERICAS or len(texto) < 8:
            continue
        resumo = _resumo_por_regras(texto)
        if resumo:
            texto = resumo
        elif len(texto) > limite:
            texto = texto[:limite].rsplit(" ", 1)[0] + "..."
        hora = ""
        try:
            hora = datetime.fromtimestamp(int(msg["clock"])).strftime(" (%d/%m %H:%M)")
        except (KeyError, TypeError, ValueError, OSError):
            pass
        return texto + hora
    return "Sem observação registrada."


def _chave_incidente(incidente):
    """Chave 'nome | problema' usada pra casar nota manual com incidente."""
    host = incidente.get("host") or "Não informado"
    cliente = incidente.get("cliente") or ""
    nome = host if (not cliente or host.lower().startswith(cliente.lower())) else f"{cliente} - {host}"
    problema = " ".join(str(incidente.get("problema") or "Não informado").split())
    return nome, problema, f"{nome} | {problema}"


def _ler_aguardando_anterior(caminho):
    """
    Lê os 'Aguardando:' de um relatorio.txt limpo anterior, na ordem em
    que aparecem: [(chave, texto), ...], com texto vazio quando o campo
    está em branco. A chave é 'nome | problema' (os dois primeiros
    trechos do cabeçalho), porque tempo aberto e severidade mudam a
    cada geração. Campo em branco presente no arquivo é diferente de
    incidente ausente: em branco significa que o operador apagou (ou
    nunca preencheu); ausente pode ser só troca de modo.
    """
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().splitlines()
    except OSError:
        return []

    entradas = []
    for indice, linha in enumerate(linhas[:-1]):
        if " | " not in linha:
            continue
        seguinte = linhas[indice + 1]
        if not seguinte.startswith("Aguardando:"):
            continue
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) < 2:
            continue
        chave = partes[0].strip("*") + " | " + partes[1]  # tira negrito do WhatsApp
        texto = [seguinte[len("Aguardando:"):].strip()]
        # Continuação em várias linhas, até a linha em branco
        for extra in linhas[indice + 2:]:
            if not extra.strip():
                break
            texto.append(extra.strip())
        entradas.append((chave, "\n".join(t for t in texto if t)))
    return entradas


def _carregar_notas():
    try:
        with open(NOTAS, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(dados, dict):
        return {}
    return {str(k): [str(t) for t in v if str(t).strip()]
            for k, v in dados.items() if isinstance(v, list)}


def _salvar_notas(notas):
    try:
        with open(NOTAS, "w", encoding="utf-8") as f:
            json.dump(notas, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def _sincronizar_notas(incidentes, caminho=SAIDA):
    """
    Junta as notas guardadas com o que está no relatorio.txt atual e
    devolve {chave: [texto, ...]} pra usar na próxima geração limpa.

    - Nota preenchida no TXT atual vence a guardada (edição mais nova).
    - 'Aguardando:' em branco no TXT atual apaga a nota guardada
      daquela ocorrência (o operador limpou de propósito).
    - Incidente ausente do TXT atual (ex.: PD ao rodar o limpo só
      EscTP, ou qualquer nota ao rodar um .bat completo) mantém a
      nota guardada, desde que o incidente ainda exista na Torre.
    - Nota de incidente que sumiu da Torre é descartada, pra não
      ressuscitar num incidente futuro de mesmo host e problema.
    """
    notas = _carregar_notas()
    ocorrencias = {}
    for chave, texto in _ler_aguardando_anterior(caminho):
        indice = ocorrencias.get(chave, 0)
        ocorrencias[chave] = indice + 1
        fila = notas.setdefault(chave, [])
        while len(fila) <= indice:
            fila.append("")
        fila[indice] = texto
    notas = {k: [t for t in v if t.strip()] for k, v in notas.items()}
    notas = {k: v for k, v in notas.items() if v}

    existentes = {_chave_incidente(i)[2] for i in incidentes
                  if i.get("ultTag") in ("EscTP", "PD")}
    notas = {k: v for k, v in notas.items() if k in existentes}
    _salvar_notas(notas)
    return notas


def gerar_relatorio_limpo(incidentes, caminho=SAIDA, manutencoes=None, status=("EscTP", "PD"), whatsapp=False):
    """Formato enxuto pra passagem de turno: EscTP, PD e manutenções."""
    # Antes de sobrescrever, guarda o que já foi preenchido à mão,
    # incluindo notas de incidentes fora deste modo (ex.: PD)
    anteriores = _sincronizar_notas(incidentes, caminho)
    titulo_geral = f"Passagem de turno - {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    linhas = [f"*{titulo_geral}*" if whatsapp else titulo_geral, ""]
    secoes = [("EscTP", "Escalados para terceiros"), ("PD", "Pendentes")]
    for status_secao, titulo in [x for x in secoes if x[0] in status]:
        grupo = [i for i in incidentes if i.get("ultTag") == status_secao]
        grupo.sort(key=lambda i: (-_severidade_numero(i), i.get("inicio") or 0))
        cabecalho_secao = f"{titulo} ({status_secao}): {len(grupo)}"
        linhas.append(f"*{cabecalho_secao}*" if whatsapp else cabecalho_secao)
        linhas.append("-" * 40)
        if not grupo:
            linhas.append("Nenhum.")
        for i in grupo:
            nome, problema, chave = _chave_incidente(i)
            cabecalho = f"*{nome}* | {problema}" if whatsapp else chave
            tempo = _tempo_aberto(i)
            if tempo:
                cabecalho += f" | {tempo}"
            sev = _severidade_numero(i)
            if sev >= 4:
                cabecalho += f" | {_SEVERIDADES.get(sev, '')}"
            linhas.append(cabecalho)
            # Preenchido manualmente pelo operador; se ele já tinha
            # escrito algo pra esse incidente, mantém em vez de apagar
            fila = anteriores.get(chave) or []
            preenchido = fila.pop(0) if fila else ""
            if preenchido:
                linhas.append(f"Aguardando: {preenchido}")
            else:
                linhas.append("Aguardando: ")
            linhas.append("")
        linhas.append("")

    titulo_man = f"Manutenções ativas: {len(manutencoes or [])}"
    linhas.append(f"*{titulo_man}*" if whatsapp else titulo_man)
    linhas.append("-" * 40)
    if manutencoes:
        for m in manutencoes:
            hosts = ", ".join(str(h) for h in (m.get("hosts") or [])) or m.get("alvo") or ""
            titulo_m = " ".join(str(m.get("titulo") or "Manutenção").split())
            linhas.append(f"{hosts} | {titulo_m} | fim {formatar_data(m.get('fim'))}")
    else:
        linhas.append("Nenhuma.")

    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    return sum(1 for i in incidentes if i.get("ultTag") in status)



def gerar_relatorio_html(incidentes, manutencoes=None, status=("EscTP", "PD")):
    """
    Versão formatada pra colar no bloco de notas da Torre.

    Gera relatorio.html com EscTP em negrito roxo e PD em negrito
    amarelo/âmbar. Abra no navegador, Ctrl+A, Ctrl+C e cole no bloco
    de notas da Torre: a formatação vai junto.
    As notas 'Aguardando:' já preenchidas são preservadas.
    """
    anteriores = _sincronizar_notas(incidentes, SAIDA)
    cores = {"EscTP": "#7b1fa2", "PD": "#b8860b"}
    partes = [
        "<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>",
        "<title>Passagem de turno</title></head>",
        "<body style='font-family: Arial, sans-serif; font-size: 14px;'>",
        f"<p><strong>Passagem de turno - {datetime.now().strftime('%d/%m/%Y %H:%M')}</strong></p>",
    ]
    secoes = [("EscTP", "Escalados para terceiros"), ("PD", "Pendentes")]
    for status_secao, titulo in [x for x in secoes if x[0] in status]:
        grupo = [i for i in incidentes if i.get("ultTag") == status_secao]
        grupo.sort(key=lambda i: (-_severidade_numero(i), i.get("inicio") or 0))
        cor = cores[status_secao]
        partes.append(
            f"<p><strong style='color:{cor}'>{html.escape(titulo)} "
            f"({status_secao}): {len(grupo)}</strong></p>"
        )
        if not grupo:
            partes.append("<p>Nenhum.</p>")
        for i in grupo:
            nome, problema, chave = _chave_incidente(i)
            tempo = _tempo_aberto(i)
            sev = _severidade_numero(i)
            extra = f" | {tempo}" if tempo else ""
            if sev >= 4:
                extra += f" | {_SEVERIDADES.get(sev, '')}"
            fila = anteriores.get(chave) or []
            preenchido = fila.pop(0) if fila else ""
            aguardando = html.escape(preenchido).replace("\n", "<br>") if preenchido else ""
            partes.append(
                f"<p><strong style='color:{cor}'>{html.escape(nome)}</strong> | "
                f"{html.escape(problema)}{html.escape(extra)}<br>"
                f"Aguardando: {aguardando}</p>"
            )
    partes.append(f"<p><strong>Manutenções ativas: {len(manutencoes or [])}</strong></p>")
    if manutencoes:
        for m in manutencoes:
            hosts = ", ".join(str(h) for h in (m.get("hosts") or [])) or m.get("alvo") or ""
            titulo_m = " ".join(str(m.get("titulo") or "Manutenção").split())
            partes.append(
                f"<p>{html.escape(hosts)} | {html.escape(titulo_m)} | "
                f"fim {html.escape(formatar_data(m.get('fim')))}</p>"
            )
    else:
        partes.append("<p>Nenhuma.</p>")
    partes.append("</body></html>")

    caminho_html = os.path.join(AQUI, "relatorio.html")
    with open(caminho_html, "w", encoding="utf-8") as f:
        f.write("\n".join(partes))
    return sum(1 for i in incidentes if i.get("ultTag") in status)



def _html_nota(incidentes, manutencoes=None, status=("EscTP", "PD")):
    """Relatório no HTML interno do bloco de notas da Torre.

    Formato descoberto no editor: <b style="color: rgb(...)">texto</b>
    EscTP no roxo do próprio editor, PD em amarelo.
    """
    anteriores = _sincronizar_notas(incidentes, SAIDA)
    cores = {"EscTP": "rgb(191, 148, 255)", "PD": "rgb(255, 213, 79)"}
    partes = [f"<b>Passagem de turno - {datetime.now().strftime('%d/%m/%Y %H:%M')}</b><br><br>"]
    secoes = [("EscTP", "Escalados para terceiros"), ("PD", "Pendentes")]
    for status_secao, titulo in [x for x in secoes if x[0] in status]:
        grupo = [i for i in incidentes if i.get("ultTag") == status_secao]
        grupo.sort(key=lambda i: (-_severidade_numero(i), i.get("inicio") or 0))
        cor = cores[status_secao]
        partes.append(f'<b style="color: {cor}">{html.escape(titulo)} ({status_secao}): {len(grupo)}</b><br>')
        if not grupo:
            partes.append("Nenhum.<br>")
        for i in grupo:
            nome, problema, chave = _chave_incidente(i)
            tempo = _tempo_aberto(i)
            sev = _severidade_numero(i)
            extra = f" | {tempo}" if tempo else ""
            if sev >= 4:
                extra += f" | {_SEVERIDADES.get(sev, '')}"
            fila = anteriores.get(chave) or []
            preenchido = fila.pop(0) if fila else ""
            aguardando = html.escape(preenchido).replace("\n", "<br>") if preenchido else ""
            partes.append(
                f'<b style="color: {cor}">{html.escape(nome)}</b> | '
                f"{html.escape(problema)}{html.escape(extra)}<br>"
                f"Aguardando: {aguardando}<br><br>"
            )
        partes.append("<br>")
    partes.append(f"<b>Manutenções ativas: {len(manutencoes or [])}</b><br>")
    if manutencoes:
        for m in manutencoes:
            hosts = ", ".join(str(h) for h in (m.get("hosts") or [])) or m.get("alvo") or ""
            titulo_m = " ".join(str(m.get("titulo") or "Manutenção").split())
            partes.append(
                f"{html.escape(hosts)} | {html.escape(titulo_m)} | "
                f"fim {html.escape(formatar_data(m.get('fim')))}<br>"
            )
    else:
        partes.append("Nenhuma.<br>")
    return "".join(partes)


def gravar_na_torre(base, cookie, incidentes, manutencoes=None, status=("EscTP", "PD")):
    """
    Grava o relatório formatado direto no bloco de notas do operador.

    Lê a nota atual, salva backup local, pergunta se sobrescreve ou
    acrescenta, e grava com PUT /api/notas {"texto": ...}, do mesmo
    jeito que o editor da Torre salva.
    """
    contexto = ssl._create_unverified_context()
    url = base + "/api/notas"

    leitura = urllib.request.Request(
        url, headers={"Cookie": cookie, "Accept": "application/json"}, method="GET")
    with urllib.request.urlopen(leitura, timeout=30, context=contexto) as resposta:
        atual = json.loads(resposta.read().decode("utf-8", errors="replace"))
    texto_atual = atual.get("texto") or ""

    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(AQUI, f"backup-nota-torre-{carimbo}.txt")
    with open(backup, "w", encoding="utf-8") as f:
        f.write(texto_atual)
    print(f"Backup da nota atual salvo em {os.path.basename(backup)}")

    relatorio = _html_nota(incidentes, manutencoes=manutencoes, status=status)
    print()
    print("Gravar o relatório no seu bloco de notas da Torre?")
    escolha = input("Enter = sobrescrever | A = acrescentar no final | C = cancelar: ").strip().lower()
    if escolha == "c":
        print("Cancelado, nada foi gravado.")
        return 0
    novo_texto = (texto_atual + "<br><br>" + relatorio) if escolha == "a" and texto_atual else relatorio

    corpo = json.dumps({"texto": novo_texto}, ensure_ascii=False).encode("utf-8")
    gravacao = urllib.request.Request(
        url,
        data=corpo,
        headers={
            "Cookie": cookie,
            "Content-Type": "application/json",
            "Accept": "application/json",
            # O navegador manda Origin/Referer nas gravações; sem eles
            # a Torre responde 403 Forbidden no PUT.
            "Origin": base,
            # Cabeçalho que o editor manda ao salvar; sem ele, 403
            "x-noc": "1",
            "Referer": base + "/",
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(gravacao, timeout=30, context=contexto) as resposta:
            resposta.read()
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", errors="replace")[:300]
        print(f"A Torre recusou a gravação: HTTP {erro.code}. {detalhe}")
        print("Nada foi gravado. Seu bloco continua como estava e o backup local foi mantido.")
        return 0

    # Confere relendo a nota
    with urllib.request.urlopen(leitura, timeout=30, context=contexto) as resposta:
        conferido = json.loads(resposta.read().decode("utf-8", errors="replace"))
    if (conferido.get("texto") or "") == novo_texto:
        print("Gravado e conferido no bloco de notas da Torre.")
    else:
        print("Aviso: gravei, mas a conferência voltou diferente. Confira o bloco na Torre.")
    return sum(1 for i in incidentes if i.get("ultTag") in status)


def ler_base_salva() -> str:
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return normalizar_base(f.read())
    except OSError:
        return ""


def main():
    modo = sys.argv[1].lower() if len(sys.argv) > 1 else "esctp-pd"
    status = ("EscTP",) if modo == "esctp" else ("EscTP", "PD")

    salva = normalizar_base(TORRE_FIXA) or ler_base_salva()
    if TORRE_FIXA:
        base = salva
    elif salva:
        entrada = input(f"Endereço da Torre [{salva}] (Enter pra usar esse): ")
        base = normalizar_base(entrada) or salva
    else:
        base = normalizar_base(input("Endereço da Torre (ex.: https://torre.exemplo.local): "))

    if not base:
        print("Endereço vazio, nada feito.")
        return 1

    # Salva só o endereço, nunca o cookie
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            f.write(base)
    except OSError:
        pass

    if not COOKIE_FIXO:
        print()
        print("Pra pegar o cookie: F12 > Rede > clica em 'stream' > Cabeçalhos >")
        print("linha 'Cookie:' nos cabeçalhos de solicitação. Copie tudo depois")
        print("dos dois pontos e cole aqui. Não compartilhe esse cookie com ninguém.")
        print("(Ao colar, nada aparece na tela. É normal, é pra não ficar visível.)")
    cookie = normalizar_cookie(COOKIE_FIXO) or normalizar_cookie(getpass.getpass("Cookie: "))

    if not cookie:
        print("Cookie vazio, nada feito.")
        return 1

    try:
        incidentes = buscar_incidentes(base, cookie)
    except RuntimeError as erro:
        print()
        print(f"Erro: {erro}")
        return 1

    try:
        manutencoes = buscar_manutencoes(base, cookie)
    except Exception:
        manutencoes = []
        print("Aviso: não consegui buscar as manutenções, relatório gerado sem elas.")
    if modo == "limpo":
        total = gerar_relatorio_limpo(incidentes, manutencoes=manutencoes)
    elif modo == "limpo-esctp":
        total = gerar_relatorio_limpo(incidentes, manutencoes=manutencoes, status=("EscTP",))
    elif modo == "whatsapp":
        total = gerar_relatorio_limpo(incidentes, manutencoes=manutencoes, whatsapp=True)
    elif modo == "whatsapp-esctp":
        total = gerar_relatorio_limpo(incidentes, manutencoes=manutencoes, status=("EscTP",), whatsapp=True)
    elif modo == "html":
        total = gerar_relatorio_html(incidentes, manutencoes=manutencoes)
    elif modo == "html-esctp":
        total = gerar_relatorio_html(incidentes, manutencoes=manutencoes, status=("EscTP",))
    elif modo == "torre":
        total = gravar_na_torre(base, cookie, incidentes, manutencoes=manutencoes)
    elif modo == "torre-esctp":
        total = gravar_na_torre(base, cookie, incidentes, manutencoes=manutencoes, status=("EscTP",))
    else:
        total = gerar_relatorio(incidentes, status=status, manutencoes=manutencoes)
    print()
    arquivo = "relatorio.html" if modo.startswith("html") else "relatorio.txt"
    print(f"Relatório gerado: {arquivo} ({total} incidentes de {len(incidentes)} no total, {len(manutencoes)} manutenções ativas).")

    # Abre o TXT automaticamente no Windows
    if sys.platform.startswith("win"):
        try:
            os.startfile(os.path.join(AQUI, "relatorio.html")) if modo.startswith("html") else (
            None if modo.startswith("torre") else os.startfile(SAIDA))  # noqa: S606 - abre o relatório que acabamos de gerar
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
