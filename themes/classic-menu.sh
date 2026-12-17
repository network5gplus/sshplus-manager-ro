#!/bin/bash

# --- Iesire globala instant pe 00 ---
if [ -f /tmp/.sshplus_exit ]; then
  rm -f /tmp/.sshplus_exit
  clear
  exit 0
fi



_mod_dir="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
_repo_root="$(cd "${_mod_dir}/.." 2>/dev/null && pwd)"
if [[ -f "${_repo_root}/install.sh" ]] && [[ -f "${_repo_root}/version" ]]; then
    export SSHPLUS_FROM_REPO=1
fi

if [[ -f "${_mod_dir}/colors" ]]; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; then
    source "${_mod_dir}/colors"; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }
elif [[ -f /etc/SSHPlus/colors ]]; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; then
    source /etc/SSHPlus/colors; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }
elif [[ -f /bin/colors ]]; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; then
    source /bin/colors; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }
fi

if [[ -f "${_mod_dir}/db" ]]; then
    source "${_mod_dir}/db"
elif [[ -f /etc/SSHPlus/db ]]; then
    source /etc/SSHPlus/db
elif [[ -f /bin/db ]]; then
    source /bin/db
fi
unset -v _mod_dir _repo_root

fun_bar() {
    local command1="$1"
    local command2="$2"
    (
        [[ -e $HOME/fim ]] && rm $HOME/fim
        $command1 -y > /dev/null 2>&1
        $command2 -y > /dev/null 2>&1
        touch $HOME/fim
    ) > /dev/null 2>&1 &
    tput civis
    echo -ne "  \033[1;33mASTEPTATI \033[1;37m- \033[1;33m["
    while true; do
        if systemctl is-active --quiet xray 2>/dev/null; then _xry_st="${G}●${N}"; else _xry_st="${R}●${N}"; fi
        for ((i = 0; i < 18; i++)); do
            echo -ne "\033[1;31m#"
            sleep 0.1s
        done
        [[ -e $HOME/fim ]] && rm $HOME/fim && break
        echo -e "\033[1;33m]"
        sleep 1s
        tput cuu1
        tput dl1
        echo -ne "  \033[1;33mASTEPTATI \033[1;37m- \033[1;33m["
    done
    echo -e "\033[1;33m]\033[1;37m -\033[1;32m OK !\033[1;37m"
    tput cnorm
}

get_refresh_interval() {
    local default_interval=30
    local config_file="/etc/SSHPlus/menu_refresh"
    if [[ -n "${SSHPLUS_MENU_REFRESH:-}" ]] && [[ "${SSHPLUS_MENU_REFRESH}" =~ ^[0-9]+$ ]] && [[ "${SSHPLUS_MENU_REFRESH}" -ge 5 ]] && [[ "${SSHPLUS_MENU_REFRESH}" -le 300 ]]; then
        echo "${SSHPLUS_MENU_REFRESH}"
        return
    fi
    if [[ -f "$config_file" ]] && [[ -s "$config_file" ]]; then
        local interval
        interval=$(tr -d '\r\n' < "$config_file" 2>/dev/null | grep -E '^[0-9]+$' | head -1)
        if [[ -n "$interval" ]] && [[ "$interval" -ge 5 ]] && [[ "$interval" -le 300 ]]; then
            echo "$interval"
            return
        fi
    fi
    echo "$default_interval"
}

menu() {
    local R="\033[1;31m"
    local G="\033[1;32m"
    local Y="\033[1;33m"
    local B="\033[1;34m"
    local C="\033[1;36m"
    local W="\033[1;37m"
    local BG_R="[48;5;48;1;38;5;16m"
    local N="\033[0m"

    while true; do
        # Sistem de operare
        if grep -qi "Ubuntu" /etc/os-release 2>/dev/null; then
            _os="Ubuntu $(grep -oP '(?<=VERSION_ID=")[0-9]+' /etc/os-release | head -1)"
        elif grep -qi "Debian" /etc/os-release 2>/dev/null; then
            _os="Debian $(grep -oP '(?<=VERSION_ID=")[0-9]+' /etc/os-release | head -1)"
        else
            _os="Linux"
        fi

        # Resurse sistem
        _ram_tot=$(free -h | awk '/^Mem:/ {print $2}')
        _ram_use=$(free -m | awk 'NR==2 {printf "%.2f%%", $3*100/$2}')
        _cpu_cor=$(grep -c '^processor' /proc/cpuinfo 2>/dev/null || echo "1")
        _cpu_use=$(awk -v c="$_cpu_cor" '{p=int(($1/c)*100); if(p>100)p=100; printf "%d%%", p}' /proc/loadavg 2>/dev/null || echo "0%")
        _hora=$(date +"%H:%M:%S")

        # Contoare utilizatori
        _ons=$(for _u in $(awk -F: '$3>=1000 && $1 !~ /^(nobody|ubuntu|opc|admin|debian|centos|ec2-user|snap.*)$/ {print $1}' /etc/passwd); do pgrep -u "$_u" sshd >/dev/null 2>&1 && echo "$_u"; done | sort -u | wc -l)
        _onop=0
        [[ -e /etc/openvpn/openvpn-status.log ]] && _onop=$(awk -F, '/^CLIENT_LIST,/ && $2 != "Common Name" {print $2}' /etc/openvpn/openvpn-status.log 2>/dev/null | sort -u | wc -l)
        _ondrp=0
        if [[ -e /etc/default/dropbear ]]; then
            _drp=$(ps aux | grep dropbear | grep -v grep | wc -l)
            _ondrp=$((_drp > 0 ? _drp - 1 : 0))
        fi
        _onli=$((_ons + _onop + _ondrp))

        _expuser=0
        _today_ymd=$(date +"%Y%m%d")
        for _u in $(awk -F: '$3>=1000 {print $1}' /etc/passwd 2>/dev/null | grep -v nobody); do
            _line="$(sshplus_db_get_line "$_u" 2>/dev/null || true)"
            _exp="$(awk '{print $3}' <<<"${_line:-}" 2>/dev/null)"
            [[ -z "${_exp:-}" || "$_exp" == "never" ]] && continue
            _exp_ymd=$(date -d "$_exp" +"%Y%m%d" 2>/dev/null)
            [[ -n "$_exp_ymd" && "$_today_ymd" -ge "$_exp_ymd" ]] && _expuser=$((_expuser + 1))
        done
        _tuser=$(awk -F: '$3>=1000 && $1 !~ /^(nobody|ubuntu|opc|admin|debian|centos|ec2-user|snap.*)$/ {print $1}' /etc/passwd | wc -l)

        [[ "$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null)" == "bbr" ]] && _bbr_st="${G}◉${N}" || _bbr_st="${R}○${N}"
        # Status BadVPN (pentru indicatorul verde/rosu din meniu)
        if pgrep -f badvpn-udpgw >/dev/null 2>&1; then
            _bad_st="${G}◉${N}"
        else
            _bad_st="${R}○${N}"
        fi

        if systemctl is-active --quiet sshplus-adblock 2>/dev/null; then _adb_st="${G}◉${N}"; else _adb_st="${R}○${N}"; fi
        # Detectare latime ecran in timp real (telefon / tableta / desktop)
        _cols=$(tput cols 2>/dev/null || stty size 2>/dev/null | awk '{print $2}')
        [[ -z "$_cols" || "$_cols" -lt 34 ]] && _cols=34
        [[ "${_FORCE_WIDE:-0}" -eq 1 && "$_cols" -lt 62 ]] && _cols=62
        [[ "$_cols" -gt 160 ]] && _cols=160

        _line=$(printf '%*s' "$_cols" '' | tr ' ' '━')
        _title="⇱ SSHPLUS MANAGER v2.5 RO PRO ⇲"
        _tlen=${#_title}
        _lpad=$(( (_cols - _tlen) / 2 ))
        [[ $_lpad -lt 0 ]] && _lpad=0
        _rpad=$(( _cols - _tlen - _lpad ))
        [[ $_rpad -lt 0 ]] && _rpad=0

        if [[ "${_FORCE_WIDE:-0}" -eq 1 ]]; then
            tput rmam 2>/dev/null || true
        else
            tput smam 2>/dev/null || true
        fi

        printf "\033[H\033[2J\033[3J"
        echo -e "${B}${_line}${N}"
        printf "${BG_R}%*s%s%*s${N}\n" "$_lpad" "" "$_title" "$_rpad" ""
        echo -e "${B}${_line}${N}"

        if [[ "$_cols" -lt 58 ]]; then
            # MOD MOBIL (1 coloana, fara rupere de randuri)
            printf " ${C}OS:${W} %-13s ${C}Ora:${W} %s\n" "$_os" "$_hora"
            printf " ${C}RAM:${W} %-6s (%s)  ${C}CPU:${W} %s (%sc)\n" "$_ram_tot" "$_ram_use" "$_cpu_use" "$_cpu_cor"
            echo -e "${B}${_line}${N}"
            if [[ -f /etc/SSHPlus/xray/users.json ]]; then
                read -r _vx_on _vx_exp _vx_tot <<< $(python3 -c '
import json, datetime
try:
    u = json.load(open("/etc/SSHPlus/xray/users.json"))
    st = json.load(open("/etc/SSHPlus/xray/live_state.json")) if __import__("os").path.exists("/etc/SSHPlus/xray/live_state.json") else {}
    td = datetime.date.today().isoformat()
    on = sum(int(st.get(x["name"], {}).get("count", 0)) for x in u if not x.get("disabled"))
    ex = sum(1 for x in u if x.get("expiry", "2099-12-31") < td)
    print(on, ex, len(u))
except Exception:
    print(0, 0, 0)
' 2>/dev/null)
                _onli=$(( ${_onli:-0} + ${_vx_on:-0} ))
                _expuser=$(( ${_expuser:-0} + ${_vx_exp:-0} ))
                _tuser=$(( ${_tuser:-0} + ${_vx_tot:-0} ))
            fi
            printf " ${G}On:${W} %-4s ${R}Exp:${W} %-4s ${Y}Tot:${W} %s\n" "$_onli" "$_expuser" "$_tuser"
            echo -e "${B}${_line}${N}"
            echo -e " ${C}[01]${Y}•${W} CREEAZĂ UTILIZATOR"
            echo -e " ${C}[02]${Y}•${W} MODIFICĂ LIMITA"
            echo -e " ${C}[03]${Y}•${W} ȘTERGE UTILIZATOR"
            echo -e " ${C}[04]${Y}•${W} MONITORIZARE CONEXIUNI"
            echo -e " ${C}[05]${Y}•${W} MODIFICĂ DATA"
            echo -e " ${C}[06]${Y}•${W} IP-URI CONECTATE"
            echo -e " ${C}[07]${Y}•${W} SCHIMBĂ PAROLA"
            echo -e " ${C}[08]${Y}•${W} INFORMAȚII VPS"
            echo -e " ${C}[09]${Y}•${W} AUTO-START"
            echo -e " ${C}[10]${Y}•${W} MOD CONECTARE (PORTURI)"
            echo -e " ${C}[11]${Y}•${W} TEST VITEZĂ"
            echo -e " ${C}[12]${Y}•${W} BANNER"
            echo -e " ${C}[13]${Y}•${W} TRAFIC VPS"
            echo -e " ${C}[14]${Y}•${W} RESTART SERVICII"
            echo -e " ${C}[15]${Y}•${W} COPIE DE SIGURANȚĂ"
            echo -e " ${C}[16]${Y}•${W} SETĂRI SERVER"
            echo -e " ${C}[17]${Y}•${W} BAD VPN ${_bad_st}"
            echo -e " ${C}[18]${Y}•${W} REBOOT SISTEM"
            echo -e " ${C}[19]${Y}•${W} ACTUALIZARE SCRIPT"
            echo -e " ${C}[20]${Y}•${W} TCP BBR ${_bbr_st}"
            echo -e " ${C}[21]${Y}•${W} GESTIONARE DOMENII SSL"
            echo -e " ${C}[22]${Y}•${W} ADBLOCK DNS ${_adb_st}"
            echo -e " ${C}[23]${Y}•${W} V2RAY / XRAY (VLESS/VMESS)"
            echo -e " ${C}[24]${Y}•${R} DEZINSTALARE SCRIPT"
            echo -e " ${C}[S]${Y}•${C} MOD LAT (SCROLL STÂNGA-DREAPTA)"
            echo -e " ${C}[00]${Y}•${W} IEȘIRE <<<"
        else
            # MOD ORIZONTAL / TABLETA / LAPTOP / DESKTOP (100% din latimea ecranului)
            _w1=$(( (_cols / 2) - 8 ))
            [[ $_w1 -lt 24 ]] && _w1=24
            _cw=$(( _cols / 3 ))
            _row2() {
                local n1="$1" t1="$2" c1="$3" n2="$4" t2="$5"
                local pad=$(( _w1 - ${#t1} ))
                [[ $pad -lt 1 ]] && pad=1
                if [[ -z "$n2" ]]; then printf " ${C}%-5s${Y}• ${c1}%s${N}\n" "$n1" "$t1"; elif [[ -z "$n1" ]]; then printf " %-5s  %s%*s ${C}%-5s${Y}• ${W}%b\n" "" "" "$pad" "" "$n2" "$t2"; else printf " ${C}%-5s${Y}• ${c1}%s%*s ${C}%-5s${Y}• ${W}%b\n" "$n1" "$t1" "$pad" "" "$n2" "$t2"; fi
            }
            printf " ${G}%-*s ${G}%-*s ${G}%s${N}\n" $((_cw - 1)) "SISTEM" $((_cw - 1)) "MEMORIE RAM" "PROCESOR"
            printf " ${C}OS:${W} %-*s ${C}Total:${W} %-*s ${C}Nuclee:${W} %s\n" $((_cw - 5)) "$_os" $((_cw - 8)) "$_ram_tot" "$_cpu_cor"
            printf " ${C}Ora:${W} %-*s ${C}Utilizat:${W} %-*s ${C}Utilizat:${W} %s\n" $((_cw - 6)) "$_hora" $((_cw - 11)) "$_ram_use" "$_cpu_use"
            echo -e "${B}${_line}${N}"
            if [[ -f /etc/SSHPlus/xray/users.json ]]; then
                read -r _vx_on _vx_exp _vx_tot <<< $(python3 -c '
import json, datetime
try:
    u = json.load(open("/etc/SSHPlus/xray/users.json"))
    st = json.load(open("/etc/SSHPlus/xray/live_state.json")) if __import__("os").path.exists("/etc/SSHPlus/xray/live_state.json") else {}
    td = datetime.date.today().isoformat()
    on = sum(int(st.get(x["name"], {}).get("count", 0)) for x in u if not x.get("disabled"))
    ex = sum(1 for x in u if x.get("expiry", "2099-12-31") < td)
    print(on, ex, len(u))
except Exception:
    print(0, 0, 0)
' 2>/dev/null)
                _onli=$(( ${_onli:-0} + ${_vx_on:-0} ))
                _expuser=$(( ${_expuser:-0} + ${_vx_exp:-0} ))
                _tuser=$(( ${_tuser:-0} + ${_vx_tot:-0} ))
            fi
    read -r _CS_ON _CS_TOT < <(/etc/SSHPlus/count_stats.sh 2>/dev/null || echo "0 0")
            printf "  ${G}Conectați:${_CS_ON} %-*s ${R}Expirați:${W} %-*s ${Y}Total:${_CS_TOT} %s\n" $((_cw - 13)) "$_onli" $((_cw - 11)) "$_expuser" "$_tuser"
            echo -e "${B}${_line}${N}"
            echo ""
            if systemctl is-active --quiet xray 2>/dev/null; then _xry_st="${G}●${N}"; else _xry_st="${R}●${N}"; fi
            _row2 "[01]" "CREEAZĂ UTILIZATOR" "$W" "[13]" "TRAFIC VPS"
            _row2 "[02]" "MODIFICĂ LIMITA" "$W" "[14]" "RESTART SERVICII"
            _row2 "[03]" "ȘTERGE UTILIZATOR" "$W" "[15]" "COPIE DE SIGURANȚĂ"
            _row2 "[04]" "MONITORIZARE CONEXIUNI" "$W" "[16]" "SETĂRI SERVER"
            _row2 "[05]" "MODIFICĂ DATA" "$W" "[17]" "BAD VPN ${_bad_st}"
            _row2 "[06]" "IP-URI CONECTATE" "$W" "[18]" "REBOOT SISTEM"
            _row2 "[07]" "SCHIMBĂ PAROLA" "$W" "[19]" "ACTUALIZARE SCRIPT"
            _row2 "[08]" "INFORMAȚII VPS" "$W" "[20]" "TCP BBR ${_bbr_st}"
            _row2 "[09]" "AUTO-START" "$W" "[21]" "GESTIONARE DOMENII SSL"
            _row2 "[10]" "MOD CONECTARE (PORTURI)" "$W" "[22]" "ADBLOCK DNS ${_adb_st}"
            _row2 "[11]" "TEST VITEZĂ" "$W" "[23]" "V2RAY / XRAY ${_xry_st}"
            _row2 "[12]" "BANNER" "$W" "[24]" "${R}DEZINSTALARE SCRIPT${N}"
            _row2 "[00]" "IEȘIRE <<<" "$W" "" ""
            echo ""
        fi
        echo -e "${B}${_line}${N}"
        echo ""
        echo -ne " ${G}CE DOREȘTI SĂ FACI ?? : ${W}"

        refresh_interval=$(get_refresh_interval)
        x=""
        read -t "$refresh_interval" -r x || true
        if [[ "${x^^}" == "S" ]]; then
            _FORCE_WIDE=$(( 1 - ${_FORCE_WIDE:-0} ))
            continue
        fi
        [[ "$x" == "" ]] && continue

        case "$x" in
            1 | 01) clear; createuser; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0 ;;
            2 | 02) clear; changelimit; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0; sleep 3 ;;
            3 | 03) clear; removeuser; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0; sleep 3 ;;
            4 | 04) clear; sshmonitor ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            5 | 05) clear; expirationmanager; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0; sleep 1 ;;
            6 | 06) clear; userips; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0 ;;
            7 | 07) clear; changepassword; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0; sleep 3 ;;
            8 | 08) clear; vpsinfo; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; echo ""; read -p "Apasa Enter pentru a reveni la meniu..." ;;
            9 | 09) autorun; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0 ;;
            10) connections; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; exit 0 ;;
            11) clear; speedtest ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            12) clear; bannersetup ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            13) vpstraffic ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            14) clear; restartservices; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; sleep 5 ;;
            24 | 14R | 14r) clear; exec removescript ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            15) clear; userbackup ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            16) clear; serversettings; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; sleep 5 ;;
            17)
                clear
                if systemctl is-active --quiet badvpn-udpgw; then
                    systemctl stop badvpn-udpgw
                    echo -e "\n ${R}BadVPN (7300) a fost OPRIT!${N}"
                else
                    echo -e "
 ${Y}Se pregateste si porneste BadVPN (7300)...${N}"
if [[ ! -x /usr/local/bin/badvpn-udpgw ]]; then
    mkdir -p /usr/local/bin
    ARCH=$(uname -m)
    if [[ "$ARCH" == "x86_64" ]]; then
        curl -fsSL --connect-timeout 10 --max-time 25 "https://raw.githubusercontent.com/powermx/badvpn/master/badvpn-udpgw" -o /usr/local/bin/badvpn-udpgw 2>/dev/null || true
    fi
    if [[ ! -s /usr/local/bin/badvpn-udpgw ]]; then
        apt-get update -qq && apt-get install -y -qq cmake build-essential git >/dev/null 2>&1 || true
        rm -rf /tmp/badvpn && git clone --depth 1 https://github.com/ambrop72/badvpn.git /tmp/badvpn >/dev/null 2>&1 || true
        if [[ -d /tmp/badvpn ]]; then
            mkdir -p /tmp/badvpn/build && (cd /tmp/badvpn/build && cmake .. -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_C_FLAGS="-O2 -Wno-error -Wno-implicit-function-declaration -Wno-int-conversion -Wno-incompatible-pointer-types" -DBUILD_NOTHING_BY_DEFAULT=1 -DBUILD_UDPGW=1 >/dev/null 2>&1 && make -j$(nproc) >/dev/null 2>&1 && cp udpgw/badvpn-udpgw /usr/local/bin/badvpn-udpgw)
            rm -rf /tmp/badvpn
        fi
    fi
    chmod +x /usr/local/bin/badvpn-udpgw 2>/dev/null || true
fi
if [[ ! -f /etc/systemd/system/badvpn-udpgw.service ]]; then
    printf "[Unit]
Description=BadVPN UDPGW 7300
After=network.target
[Service]
ExecStart=/usr/local/bin/badvpn-udpgw --listen-addr 127.0.0.1:7300 --max-clients 1000 --max-connections-for-client 10; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
" > /etc/systemd/system/badvpn-udpgw.service
    systemctl daemon-reload
fi
                    systemctl enable --now badvpn-udpgw >/dev/null 2>&1
                    sleep 1
                    if pgrep -f badvpn-udpgw >/dev/null 2>&1; then
                        echo -e "
 ${G}BadVPN (7300) a fost PORNIT!${N}"
                    else
                        echo -e "
 ${R}Eroare la pornirea BadVPN! Verifica /usr/local/bin/badvpn-udpgw${N}"
                    fi
                fi
                sleep 2
                ;;
            18) clear; rebootsystem ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            21) clear; domainmanager; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; _ret=$?; [[ $_ret -eq 99 ]] && exit 0 ;;
            22) adblockdns ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            23) clear; v2raymanager ; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; };;
            19)
                clear; /usr/bin/updatescript; [ -f /tmp/.sshplus_exit ] && { rm -f /tmp/.sshplus_exit; clear; exit 0; }; echo ''; read -rp ' Apasa Enter pentru a reveni la meniu...' ;;
            20) clear; if [[ "$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null)" == "bbr" ]]; then sysctl -w net.core.default_qdisc=pfifo_fast net.ipv4.tcp_congestion_control=cubic >/dev/null; echo -e "\n ${R}TCP BBR a fost OPRIT (cubic)!${N}"; else sysctl -w net.core.default_qdisc=fq net.ipv4.tcp_congestion_control=bbr >/dev/null; echo -e "\n ${G}TCP BBR a fost PORNIT (adaptabil)!${N}"; fi; sleep 2 ;;
            0 | 00 | q | Q)
                echo -e "\n ${R}Ieșire...${N}"
                sleep 1
                clear
                exit 0
                ;;
            *)
                echo -e "\n ${R}Opțiune invalidă!${N}"
                sleep 2
                ;;
        esac
    done
}
menu
