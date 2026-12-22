#!/usr/bin/env bash
# Confere os avisos da Marinha e publica o boletim.json, repetindo de tempos em tempos.
# O agendamento do GitHub pula rodadas (chegou a ficar 9 h sem rodar), por isso cada
# rodada continua conferindo por algumas horas. Uso: ciclo_boletim.sh [vezes] [segundos]
set -u

uma_vez() {
  git fetch -q origin main && git reset -q --hard origin/main || return 1
  "${PY:-python3}" scripts/atualizar_boletim.py || return 1
  git add boletim.json
  git diff --cached --quiet && return 0
  git commit -q -m "boletim da Marinha atualizado" || return 1
  git push -q origin HEAD:main
}

principal() {
  local vezes="${1:-1}" intervalo="${2:-3600}" i ultima=1
  git config user.name "boletim-bot"
  git config user.email "actions@github.com"
  for ((i = 1; i <= vezes; i++)); do
    # segunda tentativa cobre falha passageira da pagina ou outro envio no mesmo instante
    if uma_vez || { sleep "${ESPERA_ERRO:-60}"; uma_vez; }; then
      ultima=0; echo "conferencia $i/$vezes: ok"
    else
      ultima=1; echo "::warning::conferencia $i/$vezes falhou; o boletim anterior continua no ar"
    fi
    if ((i < vezes)); then sleep "$intervalo"; fi
  done
  return "$ultima"
}

# tudo em funcoes: o arquivo pode ser trocado pelo git no meio da rodada
principal "$@"; exit $?
