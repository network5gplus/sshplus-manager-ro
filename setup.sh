#!/usr/bin/env bash
set +e
GH_HOST="api.github.com"
GH_API="https://api.github.com/repos/network5gplus/sshplus-manager-ro/contents"
GH_HDR="Accept: application/vnd.github.raw"
GH_IP="140.82.121.6"

fetch_gh() {
  local path="$1" out="$2" ip=""
  local url="${GH_API}/${path}?ref=main"
  curl -4 -fsSL --connect-timeout 2 --max-time 20 --resolve "${GH_HOST}:443:${GH_IP}" -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]] && return 0
  curl -4 -fsSL --connect-timeout 2 --max-time 20 -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]] && return 0
  ip="$(timeout 2 curl -4 -fsSL -H 'accept: application/dns-json' 'https://1.1.1.1/dns-query?name=api.github.com&type=A' 2>/dev/null | python3 -c 'import sys,json; print(next(a["data"] for a in json.load(sys.stdin).get("Answer",[]) if a.get("type")==1))' 2>/dev/null)"
  [[ -n "$ip" ]] && curl -4 -fsSL --connect-timeout 3 --max-time 20 --resolve "${GH_HOST}:443:${ip}" -H "$GH_HDR" "$url" -o "$out" 2>/dev/null && [[ -s "$out" ]]
}

RST='\033[0m'
BOLD='\033[1m'
INV='\033[7m'
if [[ "${COLORTERM:-}" == "truecolor" || "${COLORTERM:-}" == "24bit" ]]; then
  BDR='\033[38;2;16;185;129m'
  ACC='\033[38;2;52;211;153m'
  TXT='\033[38;2;226;232;240m'
  MUT='\033[38;2;100;116;139m'
else
  BDR='\033[38;5;36m'
  ACC='\033[38;5;79m'
  TXT='\033[38;5;254m'
  MUT='\033[38;5;244m'
fi

cols="$(tput cols 2>/dev/null || echo "${COLUMNS:-52}")"
[[ "$cols" =~ ^[0-9]+$ ]] || cols=52
W=$(( cols - 2 ))
(( W < 36 )) && W=36
(( W > 68 )) && W=68

bar_line="$(printf '─%.0s' $(seq 1 "$W"))"
pad_row() {
  local plain="$1" colored="$2"
  local pad=$(( W - ${#plain} - 2 ))
  (( pad < 0 )) && pad=0
  printf "${BDR}│${RST} %b%*s ${BDR}│${RST}\n" "$colored" "$pad" ""
}

CUR_ED="classic"
[[ -f /etc/SSHPlus/.edition ]] && CUR_ED="$(cat /etc/SSHPlus/.edition)"

clear
printf "${BDR}╭%s╮${RST}\n" "$bar_line"
pad_row "ACTUALIZARE SSHPLUS RO  network5G+" "${ACC}${BOLD}ACTUALIZARE SSHPLUS RO${RST}  ${BDR}${INV} network5G+ ${RST}"
printf "${BDR}├%s┤${RST}\n" "$bar_line"
pad_row "Editie curenta: ${CUR_ED}" "${MUT}Editie curenta:${RST} ${TXT}${BOLD}${CUR_ED}${RST}"
pad_row "[1] Versiunea Clasica (actuala)" "${ACC}[1]${RST} ${TXT}Versiunea Clasica (actuala)${RST}"
pad_row "[2] Emerald Matrix (animatii)" "${ACC}[2]${RST} ${TXT}Emerald Matrix (animatii)${RST}"
pad_row "[0] Inapoi la meniu" "${MUT}[0] Inapoi la meniu${RST}"
printf "${BDR}╰%s╯${RST}\n" "$bar_line"
printf "  ${ACC}>${RST} ${TXT}Alege versiunea [1/2/0]:${RST} "
read -r choice

case "$choice" in
  0|q|Q|"") exit 0 ;;
  2)
    TARGET="update-emerald.sh"
    echo "emerald" > /etc/SSHPlus/.edition 2>/dev/null || true
    ;;
  1)
    TARGET="update.sh"
    echo "classic" > /etc/SSHPlus/.edition 2>/dev/null || true
    rm -f /etc/SSHPlus/theme.sh
    ;;
  *) exit 0 ;;
esac

echo ""
echo "Se descarca ${TARGET}..."
if fetch_gh "$TARGET" "/tmp/${TARGET}"; then
  bash "/tmp/${TARGET}"
else
  echo "Eroare la descarcarea ${TARGET}!"
  exit 1
fi
