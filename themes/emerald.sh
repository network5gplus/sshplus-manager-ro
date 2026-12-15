#!/usr/bin/env bash
# /etc/SSHPlus/theme.sh — Emerald Matrix responsive (network5G+)

RST='\033[0m'
BOLD='\033[1m'
DIM='\033[2m'
INV='\033[7m'

if [[ "${COLORTERM:-}" == "truecolor" || "${COLORTERM:-}" == "24bit" ]]; then
  BDR='\033[38;2;16;185;129m'
  ACC='\033[38;2;52;211;153m'
  TXT='\033[38;2;226;232;240m'
  MUT='\033[38;2;100;116;139m'
  OKC='\033[38;2;16;185;129m'
  ERR='\033[38;2;248;113;113m'
else
  BDR='\033[38;5;36m'
  ACC='\033[38;5;79m'
  TXT='\033[38;5;254m'
  MUT='\033[38;5;244m'
  OKC='\033[38;5;42m'
  ERR='\033[38;5;203m'
fi

detect_layout() {
  local cols
  cols="$(tput cols 2>/dev/null || echo "${COLUMNS:-60}")"
  [[ "$cols" =~ ^[0-9]+$ ]] || cols=60
  W=$(( cols - 2 ))
  (( W < 36 )) && W=36
  (( W > 72 )) && W=72
  if (( W >= 54 )); then
    MENU_COLS=2
  else
    MENU_COLS=1
  fi
  BAR_W=$(( W - 26 ))
  (( BAR_W < 10 )) && BAR_W=10
  (( BAR_W > 34 )) && BAR_W=34
}

trap 'detect_layout' WINCH
detect_layout

hr_top() { detect_layout; printf "${BDR}╭%s╮${RST}\n" "$(printf '─%.0s' $(seq 1 $W))"; }
hr_mid() { detect_layout; printf "${BDR}├%s┤${RST}\n" "$(printf '─%.0s' $(seq 1 $W))"; }
hr_bot() { detect_layout; printf "${BDR}╰%s╯${RST}\n" "$(printf '─%.0s' $(seq 1 $W))"; }

sub_header() {
  detect_layout
  local title="$1"
  local badge=" network5G+ "
  local max_title=$(( W - ${#badge} - 3 ))
  (( max_title < 10 )) && max_title=10
  title="${title:0:$max_title}"
  clear
  hr_top
  printf "${BDR}│${RST} ${ACC}${BOLD}%-${max_title}s${RST} ${BDR}${INV}%s${RST} ${BDR}│${RST}\n" "$title" "$badge"
  hr_mid
}

run_with_progress() {
  detect_layout
  local label="$1"
  shift
  local frames=('⠋' '⠙' '⠹' '⠸' '⠼' '⠴' '⠦' '⠧' '⠇' '⠏')
  local i=0 pct=10 filled empty
  ("$@") >/tmp/sshplus_task.log 2>&1 &
  local pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    pct=$(( pct < 92 ? pct + 6 : 92 ))
    filled=$(( pct * BAR_W / 100 ))
    empty=$(( BAR_W - filled ))
    printf "\r${ACC}%s${RST} ${TXT}%s${RST} [${BDR}%s${MUT}%s${RST}] %3d%%" \
      "${frames[$((i % 10))]}" "$label" \
      "$(printf '━%.0s' $(seq 1 $filled))" \
      "$(printf '─%.0s' $(seq 1 $empty))" "$pct"
    i=$((i + 1))
    sleep 0.12
  done
  wait "$pid"
  local rc=$?
  printf "\r${OKC}✔${RST} ${TXT}%s${RST} [${BDR}%s${RST}] 100%%\n" \
    "$label" "$(printf '━%.0s' $(seq 1 $BAR_W))"
  return "$rc"
}
