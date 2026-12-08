// ==UserScript==
// @name         Lembrete de Ponto — Marcação de Turno
// @namespace    https://github.com/guilherme-ribeiro
// @version      1.0
// @description  Mostra lembretes automáticos de marcação de ponto nos horários do turno.
// @author       Guilherme Ribeiro
// @match        *://*.dataplace.com.br/*
// @grant        none
// ==/UserScript==
//
// TEMPLATE GENÉRICO — ajuste o @match para o endereço do seu sistema
// de ponto e os horários abaixo para a sua escala. O script não lê,
// não envia e não guarda nenhuma credencial.

(function () {
  'use strict';

  // --- Configuração: ajuste para o seu turno ---
  const HORARIOS = ["06:00", "18:00"]; // horários de marcação
  const MINUTOS_ANTECEDENCIA = 15;     // avisar X minutos antes
  const MINUTOS_TOLERANCIA = 30;       // manter o lembrete por X min após o horário
  // --------------------------------------------

  const STORAGE_KEY = "ponto-reminder-dispensado";

  function minutosDesdeMeiaNoite(horaStr) {
    const [h, m] = horaStr.split(":").map(Number);
    return h * 60 + m;
  }

  function horarioAtualMin() {
    const agora = new Date();
    return agora.getHours() * 60 + agora.getMinutes();
  }

  function horarioAtivo() {
    const agora = horarioAtualMin();
    for (const h of HORARIOS) {
      const alvo = minutosDesdeMeiaNoite(h);
      if (agora >= alvo - MINUTOS_ANTECEDENCIA && agora <= alvo + MINUTOS_TOLERANCIA) {
        return h;
      }
    }
    return null;
  }

  function dispensadoHoje(horario) {
    try {
      const salvo = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
      const hoje = new Date().toISOString().slice(0, 10);
      return salvo[hoje] === horario;
    } catch (e) {
      return false;
    }
  }

  function marcarDispensado(horario) {
    try {
      const salvo = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
      const hoje = new Date().toISOString().slice(0, 10);
      salvo[hoje] = horario;
      localStorage.setItem(STORAGE_KEY, JSON.stringify(salvo));
    } catch (e) { /* ignora */ }
  }

  function mostrarLembrete(horario) {
    if (document.getElementById("ponto-reminder")) return;

    const div = document.createElement("div");
    div.id = "ponto-reminder";
    div.style.cssText = [
      "position: fixed",
      "top: 16px",
      "right: 16px",
      "z-index: 99999",
      "max-width: 320px",
      "padding: 16px",
      "background: #1a73e8",
      "color: #fff",
      "border-radius: 8px",
      "font-family: sans-serif",
      "font-size: 14px",
      "line-height: 1.4",
      "box-shadow: 0 4px 16px rgba(0,0,0,0.3)",
    ].join(";");
    div.innerHTML =
      "<strong>⏰ Hora de marcar o ponto</strong><br>" +
      "Horário de marcação: <strong>" + horario + "</strong><br>" +
      "<span style='opacity:0.9'>Não esqueça de registrar seu turno.</span><br><br>" +
      "<button id='ponto-reminder-ok' style='padding:6px 12px;border:none;border-radius:4px;background:#fff;color:#1a73e8;cursor:pointer;font-weight:bold'>Já marquei</button>";

    document.body.appendChild(div);
    document.getElementById("ponto-reminder-ok").addEventListener("click", function () {
      marcarDispensado(horario);
      div.remove();
    });
  }

  function verificar() {
    const horario = horarioAtivo();
    if (!horario) return;
    if (dispensadoHoje(horario)) return;
    mostrarLembrete(horario);
  }

  // Verifica ao carregar e a cada minuto
  verificar();
  setInterval(verificar, 60 * 1000);
})();
