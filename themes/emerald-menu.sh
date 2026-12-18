#!/usr/bin/env bash

# --- Iesire globala instant pe 00 ---
if [ -f /tmp/.sshplus_exit ]; then
  rm -f /tmp/.sshplus_exit
  clear
  exit 0
fi


G='\033[1;32m'
D='\033[0;32m'
W='\033[1;37m'
M='\033[38;5;245m'
A='\033[1;37m'
R='\033[0m'
BADGE='\033[1;32mᴿ▂▄▆█\033[0m [48;5;48;1;38;5;16m[network5G+]\033[0m'

anim() {
  printf "${G}>>> %s...${R}\n" "$1"
}

set_width() {
  INNER="$1"
  (( INNER > 56 )) && INNER=56

_term_cols="$(tput cols 2>/dev/null || echo "${COLUMNS:-60}")"
[[ "$_term_cols" =~ ^[0-9]+$ ]] || _term_cols=60
_max_in=$(( _term_cols - 4 ))
(( _max_in < 36 )) && _max_in=36
(( INNER > _max_in )) && INNER="$_max_in"

  printf -v LINE "%*s" "$((INNER + 2))" ""; LINE="${LINE// /─}"
}

sep_top() { printf "${D}┌%s┐${R}\n" "$LINE"; }
sep_bot() { printf "${D}└%s┘${R}\n" "$LINE"; }

row() {
  local plain="$1" styled="${2:-$1}" pad
  pad=$(( INNER - ${#plain} ))
  (( pad < 0 )) && pad=0
  printf "${D}│${R} %b%*s ${D}│${R}\n" "$styled" "$pad" ""
}

_dot_for() {
  local id="$1" active=0
  case "$id" in
    17) systemctl is-active --quiet badvpn-udpgw 2>/dev/null && active=1 ;;
    20) [[ "$(< /proc/sys/net/ipv4/tcp_congestion_control)" == "bbr" ]] && active=1 ;;
    22) systemctl is-active --quiet sshplus-adblock.service 2>/dev/null && active=1 ;;
    23) (systemctl is-active --quiet xray 2>/dev/null || systemctl is-active --quiet v2ray 2>/dev/null) && active=1 ;;
    *) return 0 ;;
  esac
  if (( active == 1 )); then
    printf '%b' "${G}●${R}"
  else
    printf '%b' '[1;38;5;203m●[0m'
  fi
}

row_lr() {
  local lplain="$1" lstyled="$2" rplain="$3" rstyled="$4" gap
  gap=$(( INNER - ${#lplain} - ${#rplain} ))
  (( gap < 1 )) && gap=1
  local sp; printf -v sp "%*s" "$gap" ""
  row "${lplain}${sp}${rplain}" "${lstyled}${sp}${rstyled}"
}

ITEMS=(
  ""
  "[01] CREEAZA UTILIZATOR"
  "[02] MODIFICA LIMITA"
  "[03] STERGE UTILIZATOR"
  "[04] MONITOR CONEXIUNI"
  "[05] MODIFICA DATA"
  "[06] IP-URI CONECTATE"
  "[07] SCHIMBA PAROLA"
  "[08] INFORMATII VPS"
  "[09] AUTO-START"
  "[10] MOD CONECTARE"
  "[11] TEST VITEZA"
  "[12] BANNER"
  "[13] TRAFIC VPS"
  "[14] RESTART SERVICII"
  "[15] COPIE SIGURANTA"
  "[16] SETARI SERVER"
  "[17] BADVPN"
  "[18] REBOOT SISTEM"
  "[19] ACTUALIZARE SCRIPT"
  "[20] TCP BBR"
  "[21] DOMENII SSL"
  "[22] ADBLOCK DNS"
  "[23] V2RAY / XRAY"
  "[24] DEZINSTALARE SCRIPT"
)


svc_dot() {
  local idx="$1" on=0
  case "$idx" in
    17) (systemctl is-active --quiet badvpn-udpgw 2>/dev/null || pgrep -x badvpn-udpgw >/dev/null 2>&1) && on=1 ;;
    20) [[ "$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null)" == "bbr" ]] && on=1 ;;
    22) systemctl is-active --quiet sshplus-adblock 2>/dev/null && on=1 ;;
    23) systemctl is-active --quiet xray 2>/dev/null && on=1 ;;
    *) return 0 ;;
  esac
  if (( on == 1 )); then
    printf "%s●%s" "${G}" "${R}"
  else
    printf "\033[1;31m●%s" "${R}"
  fi
}

fmt_item_1c() {
  local idx="$1" txt name dot
  txt="${ITEMS[$idx]}"
  name="${txt:5}"
  dot="$(_dot_for "$idx")"
  if [[ -n "$dot" ]]; then
    row "$txt ●" "${G}[$(printf '%02d' "$idx")]${R} ${W}${name}${R} ${dot}"
  else
    row "$txt" "${G}[$(printf '%02d' "$idx")]${R} ${W}${name}${R}"
  fi
}

fmt_pair_2c() {
  local li="$1" ri="$2" lt rt ln rn ldot="" rdot="" ldc="" rdc="" lplain rplain lstyled rstyled col_w pad
  lt="${ITEMS[$li]}"; ln="${lt:5}"
  rt="${ITEMS[$ri]}"; rn="${rt:5}"
  ldc="$(_dot_for "$li")"; [[ -n "$ldc" ]] && ldot=" ●"
  rdc="$(_dot_for "$ri")"; [[ -n "$rdc" ]] && rdot=" ●"
  lplain="${lt}${ldot}"
  rplain="${rt}${rdot}"
  lstyled="${G}[$(printf '%02d' "$li")]${R} ${W}${ln}${R}${ldc:+ ${ldc}}"
  rstyled="${G}[$(printf '%02d' "$ri")]${R} ${W}${rn}${R}${rdc:+ ${rdc}}"
  col_w=$(( (INNER + 2) / 2 ))
  pad=$(( col_w - ${#lplain} ))
  (( pad < 1 )) && pad=1
  row "$(printf '%s%*s%s' "$lplain" "$pad" '' "$rplain")" \
      "$(printf '%b%*s%b' "$lstyled" "$pad" '' "$rstyled")"
}

count_online_users() {
  local ssh_c db_c ovpn_c v2_c
  ssh_c="$(ps -eo args= | awk '
    /sshd(-session)?: / && !/\[priv\]/ && !/\[net\]/ && !/sshd(-session)?: root([@\[ ]|$)/ { c++ }
    END { print c + 0 }
  ')"
  db_c="$(pgrep -xc dropbear 2>/dev/null || echo 0)"
  (( db_c > 1 )) && db_c=$(( db_c - 1 )) || db_c=0
  ovpn_c=0
  for f in /etc/openvpn/openvpn-status.log /var/log/openvpn-status.log; do
    [[ -f "$f" ]] && ovpn_c=$(( ovpn_c + $(grep -c '^CLIENT_LIST,' "$f" 2>/dev/null || echo 0) ))
  done
  v2_c="$(ss -Htnp state established 2>/dev/null | awk '
    /"(xray|v2ray)"/ {
      n = split($5, r, ":")
      ip = $5
      sub(":" r[n] "$", "", ip)
      gsub(/[\[\]]/, "", ip)
      if (ip != "" && ip != "127.0.0.1" && ip != "::1") seen[ip] = 1
    }
    END { print length(seen) + 0 }
  ')"
  echo $(( ssh_c + db_c + ovpn_c + v2_c ))
}

while true; do
  MENU_COLS="$(tr -d "[:space:]" < /etc/SSHPlus/.cols 2>/dev/null || echo 2)"
  [[ "$MENU_COLS" == "1" ]] || MENU_COLS="2"
  CUR_COLS="$(stty size </dev/tty 2>/dev/null | awk '{print $2}')"
  [[ ! "$CUR_COLS" =~ ^[0-9]+$ ]] && CUR_COLS="${COLUMNS:-62}"
  if [[ -f /etc/SSHPlus/.cols ]]; then
    MENU_COLS="$(cat /etc/SSHPlus/.cols 2>/dev/null)"
  elif (( CUR_COLS < 62 )); then
    MENU_COLS=1
  else
    MENU_COLS=2
  fi
  [[ "$MENU_COLS" != "1" ]] && MENU_COLS=2

  [[ -z "${OS_NAME:-}" ]] && OS_NAME="$(. /etc/os-release 2>/dev/null; printf '%s %s' "${NAME%% *}" "${VERSION_ID%%.*}")"
  NOW_TIME="$(date +%H:%M:%S)"
  RAM_TOT="$(free -h | awk '/Mem:/ {print $2}')"
  RAM_PCT="$(free | awk '/Mem:/ {printf "%.2f%%", $3/$2*100}')"
  [[ -z "${CPU_CORES:-}" ]] && CPU_CORES="$(nproc 2>/dev/null || echo 1)"
  CPU_PCT="$(awk '/^cpu / {u=$2+$4; t=$2+$4+$5; if (t>0) printf "%.0f%%", u*100/t; else print "0%"}' /proc/stat)"
  U_ONLINE="$(count_online_users 2>/dev/null || echo 0)"
  U_EXP=0
  U_TOT="$(if [[ -s /root/usuarios.db ]]; then grep -cve '^[[:space:]]*$' /root/usuarios.db; else awk -F: '$3>=1000 && $1!="nobody"{c++} END{print c+0}' /etc/passwd; fi)"

  clear
  if [[ "$MENU_COLS" == "1" ]]; then
    TARGET_W=$(( CUR_COLS - 4 ))
    (( TARGET_W < 36 )) && TARGET_W=36
    set_width "$TARGET_W"

    sep_top
    row_lr "SSHPLUS v2.5 RO" "${G}SSHPLUS v2.5 RO${R}" "ᴿ▂▄▆█ [network5G+]" "${BADGE}"
    sep_bot
    printf "\n"

    sep_top
    row "SISTEM: ${OS_NAME} | ${NOW_TIME}" \
        "${G}SISTEM:${R} ${W}${OS_NAME}${R} ${D}│${R} ${W}${NOW_TIME}${R}"
    row "RAM: ${RAM_TOT} (${RAM_PCT})" \
        "${G}RAM:${R} ${W}${RAM_TOT}${R} ${M}(${RAM_PCT})${R}"
    row "CPU: ${CPU_CORES} NUCLEE (${CPU_PCT})" \
        "${G}CPU:${R} ${W}${CPU_CORES} NUCLEE${R} ${M}(${CPU_PCT})${R}"
    sep_bot
    printf "\n"

    sep_top
    read -r _CS_ON _CS_TOT < <(/etc/SSHPlus/count_stats.sh 2>/dev/null || echo "0 0")
    row "On: ${_CS_ON} | Exp: ${U_EXP} | TOTAL: ${_CS_TOT}" \
        "${G}On: ${_CS_ON}${R} ${D}│${R} ${G}Exp: ${U_EXP}${R} ${D}│${R} ${G}TOTAL: ${_CS_TOT}${R}"
    sep_bot
    printf "\n"

    sep_top
    for i in $(seq 1 12); do
      fmt_item_1c "$i"
      fmt_item_1c "$((i + 12))"
    done
    sep_bot
    printf "\n"

    sep_top
    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 2/2" "${G}[S]${R} ${W}2/2${R}"
    sep_bot
  else
    TARGET_W=$(( CUR_COLS - 4 ))
    (( TARGET_W < 58 )) && TARGET_W=58
    set_width "$TARGET_W"

    sep_top
    row_lr "SSHPLUS MANAGER v2.5 RO PRO" "${G}SSHPLUS MANAGER v2.5 RO PRO${R}" "ᴿ▂▄▆█ [network5G+]" "${BADGE}"
    sep_bot
    printf "\n"

    C1=$(( (INNER - 6) / 3 ))
    C2=$(( (INNER - 6) / 3 ))
    C3=$(( INNER - 6 - C1 - C2 ))
    sep_top
    row "$(printf '%-*s │ %-*s │ %-*s' "$C1" 'SISTEM' "$C2" 'MEMORIE RAM' "$C3" 'PROCESOR')" \
        "${G}$(printf '%-*s' "$C1" 'SISTEM')${R} ${D}│${R} ${G}$(printf '%-*s' "$C2" 'MEMORIE RAM')${R} ${D}│${R} ${G}$(printf '%-*s' "$C3" 'PROCESOR')${R}"
    row "$(printf '%-*s │ %-*s │ %-*s' "$C1" "OS: ${OS_NAME}" "$C2" "TOTAL: ${RAM_TOT}" "$C3" "NUCLEE: ${CPU_CORES}")" \
        "${W}$(printf '%-*s' "$C1" "OS: ${OS_NAME}")${R} ${D}│${R} ${W}$(printf '%-*s' "$C2" "TOTAL: ${RAM_TOT}")${R} ${D}│${R} ${W}$(printf '%-*s' "$C3" "NUCLEE: ${CPU_CORES}")${R}"
    row "$(printf '%-*s │ %-*s │ %-*s' "$C1" "ORA: ${NOW_TIME}" "$C2" "UTILIZAT: ${RAM_PCT}" "$C3" "UTILIZAT: ${CPU_PCT}")" \
        "${M}$(printf '%-*s' "$C1" "ORA: ${NOW_TIME}")${R} ${D}│${R} ${M}$(printf '%-*s' "$C2" "UTILIZAT: ${RAM_PCT}")${R} ${D}│${R} ${M}$(printf '%-*s' "$C3" "UTILIZAT: ${CPU_PCT}")${R}"
    sep_bot
    printf "\n"

    S1=$(( INNER / 3 ))
    S2=$(( INNER / 3 ))
    S3=$(( INNER - S1 - S2 ))
    sep_top
    read -r _CS_ON _CS_TOT < <(/etc/SSHPlus/count_stats.sh 2>/dev/null || echo "0 0")
    row "$(printf '%-*s%-*s%-*s' "$S1" "CONECTATI: ${_CS_ON}" "$S2" "EXPIRATI: ${U_EXP}" "$S3" "TOTAL: ${_CS_TOT}")" \
        "${G}$(printf '%-*s' "$S1" "CONECTATI: ${_CS_ON}")${R}${G}$(printf '%-*s' "$S2" "EXPIRATI: ${U_EXP}")${R}${G}$(printf '%-*s' "$S3" "TOTAL: ${_CS_TOT}")${R}"
    sep_bot
    printf "\n"

    sep_top
    for i in $(seq 1 12); do
      fmt_pair_2c "$i" "$((i + 12))"
    done
    sep_bot
    printf "\n"

    sep_top
    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 1/2" "${G}[S]${R} ${W}1/2${R}"
    sep_bot
  fi

  printf "\n${G}ALEGE OPTIUNEA > ${R}"
  read -r opt

  case "$opt" in
    s|S) if [[ "$MENU_COLS" == "1" ]]; then echo 2 > /etc/SSHPlus/.cols; else echo 1 > /etc/SSHPlus/.cols; fi; continue ;;
    0|00|q|Q) clear; exit 0 ;;
    1|01) anim "CREEAZA UTILIZATOR"; createuser ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    2|02) anim "MODIFICA LIMITA"; changelimit ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    3|03) anim "STERGE UTILIZATOR"; removeuser ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    4|04) anim "MONITOR CONEXIUNI"; sshmonitor ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    5|05) anim "MODIFICA DATA"; expirationmanager ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    6|06) anim "IP-URI CONECTATE"; userips ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    7|07) anim "SCHIMBA PAROLA"; changepassword ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    8|08) anim "INFORMATII VPS"; vpsinfo; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; read -rp " Enter..." ;;
    9|09) anim "AUTO-START"; autorun ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    10) anim "MOD CONECTARE"; connections ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    11) anim "TEST VITEZA"; /etc/SSHPlus/sub_emerald/speedtest ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    12) anim "BANNER"; bannersetup ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    13) anim "TRAFIC VPS"; vpstraffic ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    14) anim "RESTART SERVICII"; restartservices ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    15) anim "COPIE SIGURANTA"; userbackup ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    16) anim "SETARI SERVER"; serversettings ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    17) anim "BADVPN"; systemctl is-active --quiet badvpn-udpgw && systemctl stop badvpn-udpgw || systemctl enable --now badvpn-udpgw ;;
    18) anim "REBOOT SISTEM"; rebootsystem ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    19) anim "ACTUALIZARE SCRIPT"; exec /usr/bin/updatescript; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; exec /usr/bin/menu ;;
    20) anim "TCP BBR"; [[ "$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null)" == "bbr" ]] && sysctl -w net.core.default_qdisc=pfifo_fast net.ipv4.tcp_congestion_control=cubic >/dev/null || sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr >/dev/null ;;
    21) anim "DOMENII SSL"; domainmanager ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    22) anim "ADBLOCK DNS"; adblockdns ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    23) anim "V2RAY / XRAY"; v2raymanager ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
    24) anim "DEZINSTALARE SCRIPT"; exec removescript ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
  esac
done
