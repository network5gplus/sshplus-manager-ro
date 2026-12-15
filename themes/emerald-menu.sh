#!/usr/bin/env bash
for _mp in $(pgrep -f "/usr/bin/menu" 2>/dev/null); do [ "$_mp" != "$$" ] && [ "$_mp" != "$PPID" ] && kill -9 "$_mp" 2>/dev/null; done
G='\033[1;32m'
D='\033[0;32m'
W='\033[1;37m'
M='\033[38;5;245m'
A='\033[1;37m'
R='\033[0m'
BADGE='\033[1;32mᴿ▂▄▆█\033[0m \033[48;5;48;1;38;5;16m[network5G+]\033[0m'

anim() {
  printf "${G}>>> %s...${R}\n" "$1"
}

set_width() {
  INNER="$1"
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
  "[10] MOD CONECTARE (PORTURI)"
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

fmt_item_1c() {
  local idx="$1" txt name
  txt="${ITEMS[$idx]}"
  name="${txt:5}"
  if [[ "$idx" == "17" || "$idx" == "20" || "$idx" == "22" || "$idx" == "23" ]]; then
    row "$txt ●" "${G}[$(printf '%02d' "$idx")]${R} ${W}${name}${R} ${G}●${R}"
  else
    row "$txt" "${G}[$(printf '%02d' "$idx")]${R} ${W}${name}${R}"
  fi
}

fmt_pair_2c() {
  local li="$1" ri="$2" lt rt ln rn ldot="" rdot="" lplain rplain lstyled rstyled col_w pad
  lt="${ITEMS[$li]}"; ln="${lt:5}"
  rt="${ITEMS[$ri]}"; rn="${rt:5}"
  [[ "$li" == "17" || "$li" == "20" || "$li" == "22" || "$li" == "23" ]] && ldot=" ●"
  [[ "$ri" == "17" || "$ri" == "20" || "$ri" == "22" || "$ri" == "23" ]] && rdot=" ●"
  lplain="${lt}${ldot}"
  rplain="${rt}${rdot}"
  lstyled="${G}[$(printf '%02d' "$li")]${R} ${W}${ln}${R}${ldot:+ ${G}●${R}}"
  rstyled="${G}[$(printf '%02d' "$ri")]${R} ${W}${rn}${R}${rdot:+ ${G}●${R}}"
  col_w=$(( (INNER + 2) / 2 ))
  pad=$(( col_w - ${#lplain} ))
  (( pad < 1 )) && pad=1
  row "$(printf '%s%*s%s' "$lplain" "$pad" '' "$rplain")" \
      "${lstyled}$(printf '%*s' "$pad" '')${rstyled}"
}

count_online_users() {
  python3 - <<'PYCNT'
import json, pathlib, re, subprocess

db_users = set()
db_path = pathlib.Path("/root/usuarios.db")
if db_path.exists():
    for line in db_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.strip().split()
        if parts:
            db_users.add(parts[0])

# 1. SSH (OpenSSH + Dropbear + OpenVPN status)
ssh_count = 0
ps_out = subprocess.run(["ps", "-eo", "comm=,args="], capture_output=True, text=True).stdout
for line in ps_out.splitlines():
    m = re.match(r"^sshd\s+sshd:\s+([^\s\[@]+)", line.strip())
    if m:
        u = m.group(1)
        if u != "root" and (not db_users or u in db_users):
            ssh_count += 1

db_out = subprocess.run(["pgrep", "-x", "dropbear"], capture_output=True, text=True).stdout.splitlines()
if len(db_out) > 1:
    ssh_count += len(db_out) - 1

for ovpn in ("/etc/openvpn/openvpn-status.log", "/var/log/openvpn-status.log"):
    op = pathlib.Path(ovpn)
    if op.exists():
        txt = op.read_text(encoding="utf-8", errors="ignore")
        ssh_count += len(re.findall(r"^CLIENT_LIST,", txt, flags=re.M))

# 2. V2Ray / Xray (IP-uri unice conectate pe porturile inbound active)
v2_ports = set()
for cfg in (
    "/etc/v2ray/config.json",
    "/usr/local/etc/v2ray/config.json",
    "/etc/xray/config.json",
    "/usr/local/etc/xray/config.json",
):
    cp = pathlib.Path(cfg)
    if not cp.exists():
        continue
    try:
        data = json.loads(cp.read_text(encoding="utf-8", errors="ignore"))
        for inb in data.get("inbounds", []):
            port = inb.get("port")
            if isinstance(port, int) and port not in (22, 80, 443) or inb.get("protocol") in ("vmess", "vless", "trojan", "shadowsocks"):
                if isinstance(port, int):
                    v2_ports.add(str(port))
    except Exception:
        pass

v2_ips = set()
if v2_ports:
    ss_out = subprocess.run(["ss", "-Htn", "state", "established"], capture_output=True, text=True).stdout
    for line in ss_out.splitlines():
        cols = line.split()
        if len(cols) < 4:
            continue
        local_addr, peer_addr = cols[2], cols[3]
        lport = local_addr.rsplit(":", 1)[-1]
        if lport in v2_ports:
            pip = peer_addr.rsplit(":", 1)[0].strip("[]")
            if pip not in ("127.0.0.1", "::1"):
                v2_ips.add(pip)

print(ssh_count + len(v2_ips))
PYCNT
}

while true; do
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

  OS_NAME="$(. /etc/os-release 2>/dev/null; printf '%s %s' "${NAME%% *}" "${VERSION_ID%%.*}")"
  NOW_TIME="$(date +%H:%M:%S)"
  RAM_TOT="$(free -h | awk '/Mem:/ {print $2}')"
  RAM_PCT="$(free | awk '/Mem:/ {printf "%.2f%%", $3/$2*100}')"
  CPU_CORES="$(nproc 2>/dev/null || echo 1)"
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
    row "On: ${U_ONLINE} | Exp: ${U_EXP} | TOTAL: ${U_TOT}" \
        "${G}On:${R} ${W}${U_ONLINE}${R} ${D}│${R} ${G}Exp:${R} ${W}${U_EXP}${R} ${D}│${R} ${G}TOTAL:${R} ${W}${U_TOT}${R}"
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
    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 2 COL" "${G}[S]${R} ${W}2 COL${R}"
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
    row "$(printf '%-*s%-*s%-*s' "$S1" "CONECTATI: ${U_ONLINE}" "$S2" "EXPIRATI: ${U_EXP}" "$S3" "TOTAL: ${U_TOT}")" \
        "${G}$(printf '%-*s' "$S1" "CONECTATI: ${U_ONLINE}")${R}${G}$(printf '%-*s' "$S2" "EXPIRATI: ${U_EXP}")${R}${G}$(printf '%-*s' "$S3" "TOTAL: ${U_TOT}")${R}"
    sep_bot
    printf "\n"

    sep_top
    for i in $(seq 1 12); do
      fmt_pair_2c "$i" "$((i + 12))"
    done
    sep_bot
    printf "\n"

    sep_top
    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 1 COL" "${G}[S]${R} ${W}1 COL${R}"
    sep_bot
  fi

  printf "\n${G}ALEGE OPTIUNEA > ${R}"
  read -r opt

  case "$opt" in
    s|S) if [[ "$MENU_COLS" == "1" ]]; then echo 2 > /etc/SSHPlus/.cols; else echo 1 > /etc/SSHPlus/.cols; fi; continue ;;
    0|00|q|Q) clear; exit 0 ;;
    1|01) anim "CREEAZA UTILIZATOR"; createuser ;;
    2|02) anim "MODIFICA LIMITA"; changelimit ;;
    3|03) anim "STERGE UTILIZATOR"; removeuser ;;
    4|04) anim "MONITOR CONEXIUNI"; sshmonitor ;;
    5|05) anim "MODIFICA DATA"; expirationmanager ;;
    6|06) anim "IP-URI CONECTATE"; userips ;;
    7|07) anim "SCHIMBA PAROLA"; changepassword ;;
    8|08) anim "INFORMATII VPS"; vpsinfo; read -rp " Enter..." ;;
    9|09) anim "AUTO-START"; autorun ;;
    10) anim "MOD CONECTARE"; connections ;;
    11) anim "TEST VITEZA"; /etc/SSHPlus/sub_emerald/speedtest ;;
    12) anim "BANNER"; bannersetup ;;
    13) anim "TRAFIC VPS"; vpstraffic ;;
    14) anim "RESTART SERVICII"; restartservices ;;
    15) anim "COPIE SIGURANTA"; userbackup ;;
    16) anim "SETARI SERVER"; serversettings ;;
    17) anim "BADVPN"; systemctl is-active --quiet badvpn-udpgw && systemctl stop badvpn-udpgw || systemctl enable --now badvpn-udpgw ;;
    18) anim "REBOOT SISTEM"; rebootsystem ;;
    19) anim "ACTUALIZARE SCRIPT"; /usr/bin/updatescript; exec /usr/bin/menu ;;
    20) anim "TCP BBR"; [[ "$d20" == 1 ]] && sysctl -w net.core.default_qdisc=pfifo_fast net.ipv4.tcp_congestion_control=cubic >/dev/null || sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr >/dev/null ;;
    21) anim "DOMENII SSL"; domainmanager ;;
    22) anim "ADBLOCK DNS"; adblockdns ;;
    23) anim "V2RAY / XRAY"; v2raymanager ;;
    24) anim "DEZINSTALARE SCRIPT"; exec removescript ;;
  esac
done
