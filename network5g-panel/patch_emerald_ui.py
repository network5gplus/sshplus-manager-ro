#!/usr/bin/env python3
import re, shutil
from pathlib import Path

HDR = '''#!/bin/bash
_em_G="\\033[1;32m"; _em_D="\\033[0;32m"; _em_W="\\033[1;37m"; _em_M="\\033[0;37m"
_em_C="\\033[1;36m"; _em_Y="\\033[1;33m"; _em_RED="\\033[1;38;5;203m"
_em_BADGE="\\033[48;5;48;1;38;5;16m[network5G+]\\033[0m"; _em_N="\\033[0m"; _em_IN=56
printf -v _em_LN '%*s' "$((_em_IN + 2))" ''; _em_LN="${_em_LN// /─}"
_em_top() { printf "${_em_D}┌%s┐${_em_N}\\n" "$_em_LN"; }
_em_bot() { printf "${_em_D}└%s┘${_em_N}\\n" "$_em_LN"; }
_em_mid() { printf "${_em_D}├%s┤${_em_N}\\n" "$_em_LN"; }
_em_row() {
    local plain="$1" styled="${2:-$1}" pad=$(( _em_IN - ${#1} ))
    (( pad < 0 )) && pad=0
    printf "${_em_D}│${_em_N} %b%*s ${_em_D}│${_em_N}\\n" "$styled" "$pad" ""
}
'''

def install_script(name: str, content: str):
    for d in ["/bin", "/usr/bin", "/etc/SSHPlus/sub_emerald", "/etc/SSHPlus/sub_classic"]:
        p = Path(d) / name
        if p.exists():
            p.write_text(content, encoding="utf-8")
            p.chmod(0o755)

changelimit_code = HDR + '''
source /etc/SSHPlus/get_vpn_users.sh
mapfile -t users < <(get_vpn_users)
if [[ ${#users[@]} -eq 0 ]]; then
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'MODIFICA LIMITA CONEXIUNI' '[network5G+]')" "${_em_G}$(printf '%-43s' 'MODIFICA LIMITA CONEXIUNI')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top; _em_row "NU EXISTA UTILIZATORI VPN!" "${_em_RED}NU EXISTA UTILIZATORI VPN!${_em_N}"; _em_bot
    sleep 2; exit 0
fi
page=1; per_page=12; total_usr=${#users[@]}; total_pages=$(( (total_usr + per_page - 1) / per_page ))
while true; do
    (( page > total_pages )) && page=$total_pages; (( page < 1 )) && page=1
    start_idx=$(( (page - 1) * per_page )); end_idx=$(( start_idx + per_page )); (( end_idx > total_usr )) && end_idx=$total_usr
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'MODIFICA LIMITA CONEXIUNI' '[network5G+]')" "${_em_G}$(printf '%-43s' 'MODIFICA LIMITA CONEXIUNI')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    _em_row "$(printf 'TOTAL USERI: %-22s PAGINA: %s / %s' "$total_usr" "$page" "$total_pages")" "$(printf "${_em_G}TOTAL USERI:${_em_N} ${_em_W}%-22s${_em_N} ${_em_G}PAGINA:${_em_N} ${_em_W}%s / %s${_em_N}" "$total_usr" "$page" "$total_pages")"
    _em_bot; printf "\\n"; _em_top
    _em_row "$(printf '%-6s %-24s %-24s' 'NR' 'UTILIZATOR' 'LIMITA CURENTA')" "$(printf "${_em_G}%-6s %-24s %-24s${_em_N}" 'NR' 'UTILIZATOR' 'LIMITA CURENTA')"
    _em_mid
    for (( idx=start_idx; idx<end_idx; idx++ )); do
        u="${users[$idx]}"; num=$(printf "%02d" "$((idx + 1))"); l_str="$(get_user_field "$u" 3 "1") CONEXIUNI"
        _em_row "$(printf '[%s]   %-24.24s %-24.24s' "$num" "$u" "$l_str")" "$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-24.24s${_em_N} ${_em_C}%-24.24s${_em_N}" "$num" "$u" "$l_str")"
    done
    _em_bot; printf "\\n"; _em_top
    (( total_pages > 1 )) && _em_row "[P] INAPOI                                 [N] INAINTE" "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    read -r sel; sel="${sel//[[:space:]]/}"
    case "${sel,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages; continue ;;
        0|"") exit 0 ;; 00) exit 99 ;;
    esac
    if ! [[ "$sel" =~ ^[0-9]+$ ]] || [[ "$sel" -lt 1 ]] || [[ "$sel" -gt "$total_usr" ]]; then
        printf "\\n${_em_RED}● SELECTIE INVALIDA!${_em_N}\\n"; sleep 1.5; continue
    fi
    target="${users[$((sel-1))]}"
    printf "\\n${_em_C}NOUA LIMITA DE CONEXIUNI PENTRU ${_em_W}%s${_em_C}: ${_em_N}" "$target"
    read -r newlim; [[ "$newlim" == "0" ]] && exit 0; [[ "$newlim" == "00" ]] && exit 99
    if [[ "$newlim" =~ ^[0-9]+$ ]] && [[ "$newlim" -ge 1 ]]; then
        pass=$(get_user_field "$target" 2 "123456"); exp=$(get_user_field "$target" 4 "$(date -d '+30 days' +'%Y-%m-%d')")
        save_user_data "$target" "$pass" "$newlim" "$exp"
        printf "\\n${_em_G}✔ LIMITA ACTUALIZATA LA %s CONEXIUNI PENTRU %s!${_em_N}\\n" "$newlim" "$target"
    else
        printf "\\n${_em_RED}✖ VALOARE INVALIDA!${_em_N}\\n"
    fi
    read -rp "APASA ENTER PENTRU A CONTINUA..."; break
done
'''

removeuser_code = HDR + '''
source /etc/SSHPlus/get_vpn_users.sh
mapfile -t users < <(get_vpn_users)
if [[ ${#users[@]} -eq 0 ]]; then
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'STERGERE UTILIZATOR SSH' '[network5G+]')" "${_em_G}$(printf '%-43s' 'STERGERE UTILIZATOR SSH')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top; _em_row "NU EXISTA NICIUN UTILIZATOR VPN CREAT!" "${_em_RED}NU EXISTA NICIUN UTILIZATOR VPN CREAT!${_em_N}"; _em_bot
    sleep 2; exit 0
fi
page=1; per_page=12; total_usr=${#users[@]}; total_pages=$(( (total_usr + per_page - 1) / per_page ))
while true; do
    (( page > total_pages )) && page=$total_pages; (( page < 1 )) && page=1
    start_idx=$(( (page - 1) * per_page )); end_idx=$(( start_idx + per_page )); (( end_idx > total_usr )) && end_idx=$total_usr
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'STERGERE UTILIZATOR SSH' '[network5G+]')" "${_em_G}$(printf '%-43s' 'STERGERE UTILIZATOR SSH')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    _em_row "$(printf 'TOTAL USERI: %-22s PAGINA: %s / %s' "$total_usr" "$page" "$total_pages")" "$(printf "${_em_G}TOTAL USERI:${_em_N} ${_em_W}%-22s${_em_N} ${_em_G}PAGINA:${_em_N} ${_em_W}%s / %s${_em_N}" "$total_usr" "$page" "$total_pages")"
    _em_bot; printf "\\n"; _em_top
    _em_row "$(printf '%-6s %-20s %-16s %11s' 'NR' 'UTILIZATOR' 'EXPIRA' 'LIMITA')" "$(printf "${_em_G}%-6s %-20s %-16s %11s${_em_N}" 'NR' 'UTILIZATOR' 'EXPIRA' 'LIMITA')"
    _em_mid
    for (( idx=start_idx; idx<end_idx; idx++ )); do
        u="${users[$idx]}"; num=$(printf "%02d" "$((idx + 1))"); lim=$(get_user_field "$u" 3 "1"); exp=$(get_user_field "$u" 4 "N/A")
        _em_row "$(printf '[%s]   %-20.20s %-16.16s %11s' "$num" "$u" "$exp" "$lim")" "$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-20.20s${_em_N} ${_em_C}%-16.16s${_em_N} ${_em_Y}%11s${_em_N}" "$num" "$u" "$exp" "$lim")"
    done
    _em_bot; printf "\\n"; _em_top
    (( total_pages > 1 )) && _em_row "[P] INAPOI                                 [N] INAINTE" "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    read -r sel; sel="${sel//[[:space:]]/}"
    case "${sel,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages; continue ;;
        0|"") exit 0 ;; 00) exit 99 ;;
    esac
    if [[ "$sel" =~ ^[0-9]+$ ]] && [[ "$sel" -ge 1 ]] && [[ "$sel" -le "$total_usr" ]]; then target="${users[$((sel-1))]}"; else target="$sel"; fi
    if id "$target" &>/dev/null; then
        uid=$(id -u "$target" 2>/dev/null); pkill -9 -u "$target" 2>/dev/null || true; sleep 0.5
        userdel -f -r "$target" 2>/dev/null || userdel -f "$target" 2>/dev/null
        sed -i "/^${target}|/d" /etc/SSHPlus/users_data.db /etc/SSHPlus/traffic.db 2>/dev/null
        [[ -n "$uid" ]] && iptables -D VPN_TRAFFIC -m owner --uid-owner "$uid" -j RETURN 2>/dev/null || true
        [[ -f /etc/SSHPlus/db ]] && (source /etc/SSHPlus/db 2>/dev/null; set +u; sshplus_with_db_lock sshplus_db_delete_user "$target") >/dev/null 2>&1 || true
        printf "\\n${_em_G}✔ UTILIZATORUL '%s' A FOST STERS COMPLET!${_em_N}\\n" "$target"
    else
        printf "\\n${_em_RED}✖ UTILIZATORUL '%s' NU EXISTA!${_em_N}\\n" "$target"
    fi
    read -rp "APASA ENTER PENTRU A CONTINUA..."; break
done
'''

install_script("changelimit", changelimit_code)
install_script("removeuser", removeuser_code)

expmanager_code = HDR + '''
source /etc/SSHPlus/get_vpn_users.sh; [[ -f /etc/SSHPlus/db ]] && source /etc/SSHPlus/db; set +u
mapfile -t users < <(get_vpn_users)
if [[ ${#users[@]} -eq 0 ]]; then
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'MODIFICA DATA EXPIRARII' '[network5G+]')" "${_em_G}$(printf '%-43s' 'MODIFICA DATA EXPIRARII')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top; _em_row "NU EXISTA UTILIZATORI VPN!" "${_em_RED}NU EXISTA UTILIZATORI VPN!${_em_N}"; _em_bot
    sleep 2; exit 0
fi
page=1; per_page=12; total_usr=${#users[@]}; total_pages=$(( (total_usr + per_page - 1) / per_page ))
while true; do
    (( page > total_pages )) && page=$total_pages; (( page < 1 )) && page=1
    start_idx=$(( (page - 1) * per_page )); end_idx=$(( start_idx + per_page )); (( end_idx > total_usr )) && end_idx=$total_usr
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'MODIFICA DATA EXPIRARII' '[network5G+]')" "${_em_G}$(printf '%-43s' 'MODIFICA DATA EXPIRARII')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    _em_row "$(printf 'TOTAL USERI: %-22s PAGINA: %s / %s' "$total_usr" "$page" "$total_pages")" "$(printf "${_em_G}TOTAL USERI:${_em_N} ${_em_W}%-22s${_em_N} ${_em_G}PAGINA:${_em_N} ${_em_W}%s / %s${_em_N}" "$total_usr" "$page" "$total_pages")"
    _em_bot; printf "\\n"; _em_top
    _em_row "$(printf '%-6s %-24s %-24s' 'NR' 'UTILIZATOR' 'EXPIRA LA')" "$(printf "${_em_G}%-6s %-24s %-24s${_em_N}" 'NR' 'UTILIZATOR' 'EXPIRA LA')"
    _em_mid
    for (( idx=start_idx; idx<end_idx; idx++ )); do
        u="${users[$idx]}"; num=$(printf "%02d" "$((idx + 1))"); exp=$(get_user_field "$u" 4 "N/A"); [[ -z "$exp" ]] && exp="N/A"
        _em_row "$(printf '[%s]   %-24.24s %-24.24s' "$num" "$u" "$exp")" "$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-24.24s${_em_N} ${_em_C}%-24.24s${_em_N}" "$num" "$u" "$exp")"
    done
    _em_bot; printf "\\n"; _em_top
    (( total_pages > 1 )) && _em_row "[P] INAPOI                                 [N] INAINTE" "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    read -r sel; sel="${sel//[[:space:]]/}"
    case "${sel,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages; continue ;;
        0|"") exit 0 ;; 00) exit 99 ;;
    esac
    if ! [[ "$sel" =~ ^[0-9]+$ ]] || [[ "$sel" -lt 1 ]] || [[ "$sel" -gt "$total_usr" ]]; then
        printf "\\n${_em_RED}● SELECTIE INVALIDA!${_em_N}\\n"; sleep 1.5; continue
    fi
    target="${users[$((sel-1))]}"
    printf "\\n${_em_C}NUMAR DE ZILE DE AZI INAINTE (EX: 30): ${_em_N}"
    read -r days; [[ "$days" == "0" ]] && exit 0; [[ "$days" == "00" ]] && exit 99
    if [[ "$days" =~ ^[0-9]+$ ]] && [[ "$days" -ge 1 ]]; then
        newexp=$(date -d "+${days} days" +"%Y-%m-%d"); chage -E "$newexp" "$target"
        pass=$(get_user_field "$target" 2 "Nesetata"); lim=$(get_user_field "$target" 3 "2"); save_user_data "$target" "$pass" "$lim" "$newexp"
        printf "\\n${_em_G}✔ NOUA DATA DE EXPIRARE PENTRU %s: %s!${_em_N}\\n" "$target" "$newexp"
    else
        printf "\\n${_em_RED}✖ VALOARE INVALIDA!${_em_N}\\n"
    fi
    read -rp "APASA ENTER PENTRU A CONTINUA..."; break
done
'''
install_script("expirationmanager", expmanager_code)

userips_code = HDR + '''
source /etc/SSHPlus/get_vpn_users.sh
fmt_bytes() { awk -v b="${1:-0}" 'BEGIN{if(b>=1073741824)printf "%.2fGB",b/1073741824;else if(b>=1048576)printf "%.1fMB",b/1048576;else printf "%.0fKB",b/1024}'; }
fmt_speed() { awk -v b="${1:-0}" 'BEGIN{if(b>=1048576)printf "%.1fMB/s",b/1048576;else printf "%.0fKB/s",b/1024}'; }

monitor_user_detail() {
    local target="$1"; declare -A prev_dl prev_ul; local prev_ts=$(date +%s)
    printf "\\033[H\\033[2J\\033[3J"
    while true; do
        local now_ts=$(date +%s); local dt=$((now_ts - prev_ts)); [[ $dt -lt 1 ]] && dt=1
        local pids=$(pgrep -u "$target" sshd 2>/dev/null); local con_cnt=$(echo "$pids" | wc -w); local ss_out=$(ss -tnp 2>/dev/null)
        declare -A ip_con ip_dl ip_ul
        for pid in $pids; do
            local rport=$(echo "$ss_out" | grep "pid=$pid," | awk '{print $5}' | cut -d: -f2 | head -1)
            local ext_ip="Tunel-SSH" dl=0 ul=0
            if [[ -n "$rport" ]]; then
                local fmatch=$(ls /run/sshplus_conn/${rport}_* 2>/dev/null | head -1)
                if [[ -n "$fmatch" ]]; then ext_ip="${fmatch##*/${rport}_}"; IFS='|' read -r dl ul _ < "$fmatch"
                else ext_ip=$(echo "$ss_out" | grep "pid=$pid," | awk '{print $5}' | cut -d: -f1 | head -1); [[ "$ext_ip" == "127.0.0.1" ]] && ext_ip="WS-Port80"; fi
            fi
            ip_con["$ext_ip"]=$(( ${ip_con["$ext_ip"]:-0} + 1 )); ip_dl["$ext_ip"]=$(( ${ip_dl["$ext_ip"]:-0} + ${dl:-0} )); ip_ul["$ext_ip"]=$(( ${ip_ul["$ext_ip"]:-0} + ${ul:-0} ))
        done
        local frame=$(
            _em_top; _em_row "$(printf '%-43s %12s' "DETALII LIVE: ${target}" '[network5G+]')" "${_em_G}$(printf '%-43s' "DETALII LIVE: ${target}")${_em_N} ${_em_BADGE}"; _em_bot
            printf "\\n"; _em_top
            _em_row "$(printf 'CONEXIUNI ACTIVE: %-22s REFRESH: 2S' "$con_cnt")" "$(printf "${_em_G}CONEXIUNI ACTIVE:${_em_N} ${_em_W}%-22s${_em_N} ${_em_M}REFRESH: 2S${_em_N}" "$con_cnt")"
            _em_bot; printf "\\n"; _em_top
            _em_row "$(printf '%-16s %-6s %-15s %16s' 'IP CONECTAT' 'CON' 'CONSUM DL/UL' 'VITEZA DL/UL')" "$(printf "${_em_G}%-16s %-6s %-15s %16s${_em_N}" 'IP CONECTAT' 'CON' 'CONSUM DL/UL' 'VITEZA DL/UL')"
            _em_mid
            if [[ ${#ip_con[@]} -eq 0 ]]; then _em_row "Utilizatorul nu are conexiuni active." "${_em_RED}Utilizatorul nu are conexiuni active.${_em_N}"
            else
                for ip in "${!ip_con[@]}"; do
                    local c=${ip_con[$ip]} d=${ip_dl[$ip]} u=${ip_ul[$ip]} pd=${prev_dl[$ip]:-$d} pu=${prev_ul[$ip]:-$u}
                    local spd_d=$(( (d - pd) / dt )); [[ $spd_d -lt 0 ]] && spd_d=0; local spd_u=$(( (u - pu) / dt )); [[ $spd_u -lt 0 ]] && spd_u=0
                    prev_dl[$ip]=$d; prev_ul[$ip]=$u
                    local cons_str="$(fmt_bytes $d)/$(fmt_bytes $u)" spd_str="$(fmt_speed $spd_d)/$(fmt_speed $spd_u)"
                    _em_row "$(printf '%-16.16s %-6s %-15.15s %16.16s' "$ip" "$c" "$cons_str" "$spd_str")" "$(printf "${_em_W}%-16.16s${_em_N} ${_em_C}%-6s${_em_N} ${_em_G}%-15.15s${_em_N} ${_em_Y}%16.16s${_em_N}" "$ip" "$c" "$cons_str" "$spd_str")"
                done
            fi
            _em_bot; printf "\\n"; _em_top
            _em_row "[0] INAPOI LA LISTA                     [00] MENIU <<<" "${_em_G}[0]${_em_N} ${_em_W}INAPOI LA LISTA${_em_N}                     ${_em_G}[00]${_em_N} ${_em_W}MENIU <<<${_em_N}"
            _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
        )
        prev_ts=$now_ts; printf "\\033[H\\033[2J\\033[3J%b" "$frame"
        read -t 2 -r subopt || subopt=""
        [[ "$subopt" == "0" ]] && break; [[ "$subopt" == "00" ]] && exit 0
    done
}

page=1; per_page=12
while true; do
    mapfile -t raw_users < <(get_vpn_users)
    if [[ ${#raw_users[@]} -eq 0 ]]; then
        printf "\\033[H\\033[2J\\033[3J"
        _em_top; _em_row "$(printf '%-43s %12s' 'IP-URI CONECTATE (DETALII)' '[network5G+]')" "${_em_G}$(printf '%-43s' 'IP-URI CONECTATE (DETALII)')${_em_N} ${_em_BADGE}"; _em_bot
        printf "\\n"; _em_top; _em_row "NU EXISTA UTILIZATORI VPN!" "${_em_RED}NU EXISTA UTILIZATORI VPN!${_em_N}"; _em_bot; sleep 2; exit 0
    fi
    on_u=(); off_u=()
    for u in "${raw_users[@]}"; do c=$(pgrep -u "$u" sshd 2>/dev/null | wc -l); if [[ "$c" -gt 0 ]]; then on_u+=("$u"); else off_u+=("$u"); fi; done
    users=("${on_u[@]}" "${off_u[@]}"); total_usr=${#users[@]}; total_pages=$(( (total_usr + per_page - 1) / per_page ))
    (( page > total_pages )) && page=$total_pages; (( page < 1 )) && page=1
    start_idx=$(( (page - 1) * per_page )); end_idx=$(( start_idx + per_page )); (( end_idx > total_usr )) && end_idx=$total_usr
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'IP-URI CONECTATE (DETALII)' '[network5G+]')" "${_em_G}$(printf '%-43s' 'IP-URI CONECTATE (DETALII)')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    _em_row "$(printf 'ONLINE: %-10s TOTAL: %-10s PAGINA: %s / %s' "${#on_u[@]}" "$total_usr" "$page" "$total_pages")" "$(printf "${_em_G}ONLINE:${_em_N} ${_em_W}%-10s${_em_N} ${_em_G}TOTAL:${_em_N} ${_em_W}%-10s${_em_N} ${_em_M}PAGINA: %s / %s${_em_N}" "${#on_u[@]}" "$total_usr" "$page" "$total_pages")"
    _em_bot; printf "\\n"; _em_top
    _em_row "$(printf '%-6s %-22s %-10s %15s' 'NR' 'UTILIZATOR' 'CON' 'STATUS')" "$(printf "${_em_G}%-6s %-22s %-10s %15s${_em_N}" 'NR' 'UTILIZATOR' 'CON' 'STATUS')"
    _em_mid
    for (( idx=start_idx; idx<end_idx; idx++ )); do
        u="${users[$idx]}"; num=$(printf "%02d" "$((idx + 1))"); con=$(pgrep -u "$u" sshd 2>/dev/null | wc -l)
        if [[ "$con" -gt 0 ]]; then st_p="ONLINE "; st_s="${_em_G}ONLINE ${_em_N}"; else st_p="OFFLINE"; st_s="${_em_RED}OFFLINE${_em_N}"; fi
        _em_row "$(printf '[%s]   %-22.22s %-10s %15s' "$num" "$u" "$con" "$st_p")" "$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-22.22s${_em_N} ${_em_C}%-10s${_em_N}         %b" "$num" "$u" "$con" "$st_s")"
    done
    _em_bot; printf "\\n"; _em_top
    (( total_pages > 1 )) && _em_row "[P] INAPOI                                 [N] INAINTE" "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    read -r sel; sel="${sel//[[:space:]]/}"
    case "${sel,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages; continue ;;
        0|"") exit 0 ;; 00) exit 99 ;;
    esac
    if [[ "$sel" =~ ^[0-9]+$ ]] && [[ "$sel" -ge 1 ]] && [[ "$sel" -le "$total_usr" ]]; then monitor_user_detail "${users[$((sel-1))]}"; else printf "\\n${_em_RED}● SELECTIE INVALIDA!${_em_N}\\n"; sleep 1; fi
done
'''
install_script("userips", userips_code)

autorun_code = HDR + '''
services=("ws-proxy-80" "ws-proxy-8080" "stunnel4" "badvpn-udpgw")
names=("WEBSOCKET PROXY (80)" "WEBSOCKET PROXY (8080)" "STUNNEL4 SSL (443)" "BADVPN UDPGW (7300)")
while true; do
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'AUTO-START SERVICII LA REBOOT' '[network5G+]')" "${_em_G}$(printf '%-43s' 'AUTO-START SERVICII LA REBOOT')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    _em_row "$(printf '%-6s %-32s %16s' 'NR' 'SERVICIU' 'AUTO-START')" "$(printf "${_em_G}%-6s %-32s %16s${_em_N}" 'NR' 'SERVICIU' 'AUTO-START')"
    _em_mid
    for i in "${!services[@]}"; do
        svc="${services[$i]}"; num=$(printf "%02d" "$((i+1))")
        if systemctl is-enabled "$svc" 2>/dev/null | grep -qiE "enabled|generated|static"; then st_p="ON (ACTIV) "; st_s="${_em_G}ON (ACTIV) ${_em_N}"; else st_p="OFF (Oprit)"; st_s="${_em_RED}OFF (Oprit)${_em_N}"; fi
        _em_row "$(printf '[%s]   %-32.32s %16s' "$num" "${names[$i]}" "$st_p")" "$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-32.32s${_em_N}      %b" "$num" "${names[$i]}" "$st_s")"
    done
    _em_bot; printf "\\n"; _em_top
    _em_row "[05] ACTIVEAZA TOATE LA REBOOT" "${_em_G}[05]${_em_N} ${_em_W}ACTIVEAZA TOATE LA REBOOT${_em_N}"
    _em_row "[06] DEZACTIVEAZA TOATE" "${_em_G}[06]${_em_N} ${_em_W}DEZACTIVEAZA TOATE${_em_N}"
    _em_bot; printf "\\n"; _em_top
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    read -r sel
    case "$sel" in
        0|"") exit 0 ;; 00) rm -f /tmp/.sshplus_exit; touch /tmp/.sshplus_exit; clear; exit 0 ;;
        1|01|2|02|3|03|4|04)
            idx=$((10#$sel - 1)); svc="${services[$idx]}"
            if systemctl is-enabled "$svc" 2>/dev/null | grep -qiE "enabled|generated"; then systemctl disable "$svc" >/dev/null 2>&1; printf "\\n${_em_RED}✖ AUTO-START DEZACTIVAT PENTRU %s${_em_N}\\n" "${names[$idx]}"
            else systemctl enable "$svc" >/dev/null 2>&1; printf "\\n${_em_G}✔ AUTO-START ACTIVAT PENTRU %s${_em_N}\\n" "${names[$idx]}"; fi
            sleep 1 ;;
        5|05) for svc in "${services[@]}"; do systemctl enable "$svc" >/dev/null 2>&1; done; printf "\\n${_em_G}✔ TOATE SERVICIILE PE AUTO-START ON!${_em_N}\\n"; sleep 1 ;;
        6|06) for svc in "${services[@]}"; do systemctl disable "$svc" >/dev/null 2>&1; done; printf "\\n${_em_RED}✖ AUTO-START DEZACTIVAT PENTRU TOATE!${_em_N}\\n"; sleep 1 ;;
        *) printf "\\n${_em_RED}● OPTIUNE INVALIDA!${_em_N}\\n"; sleep 1 ;;
    esac
done
'''
install_script("autorun", autorun_code)

conn_p = Path("/bin/connections")
if conn_p.exists():
    ct = conn_p.read_text(encoding="utf-8", errors="ignore")
    new_fun_conn = '''fun_connections() {
    _em_mid() { printf "${_em_D}├%s┤${_em_N}
" "$_em_LN"; }
    _em_C="[1;36m"
    while true; do
        [[ ! -e '/home/sshplus' ]] && exit 0
        printf "[H[2J[3J"
        _em_top; _em_row "$(printf '%-43s %12s' 'MOD CONECTARE & PORTURI' '[network5G+]')" "${_em_G}$(printf '%-43s' 'MOD CONECTARE & PORTURI')${_em_N} ${_em_BADGE}"; _em_bot
        printf "
"

        p_ssh=$(grep -E '^[[:space:]]*Port[[:space:]]+[0-9]+' /etc/ssh/sshd_config 2>/dev/null | awk '{print $2}' | xargs); [[ -z "$p_ssh" ]] && p_ssh="22"
        p_sq=$(netstat -nplt 2>/dev/null | grep 'squid' | awk -F ":" '{print $4}' | xargs)
        p_db=$(netstat -nplt 2>/dev/null | grep 'dropbear' | awk -F ":" '{print $4}' | xargs)
        p_ov=$(netstat -nplt 2>/dev/null | grep 'openvpn' | awk '{print $4}' | cut -d: -f2 | xargs)
        p_sk=$(netstat -nplt 2>/dev/null | grep 'python' | awk '{print $4}' | cut -d: -f2 | xargs)
        p_st=$(netstat -nplt 2>/dev/null | grep 'stunnel' | awk '{print $4}' | cut -d: -f2 | xargs)
        [[ ! -e "/etc/stunnel/stunnel.conf" ]] && p_st=""
        p_sl=$(netstat -nplt 2>/dev/null | grep 'sslh' | awk '{print $4}' | cut -d: -f2 | xargs)

        # Chenar 1: Servicii active si porturile lor
        _em_top
        _em_row "SERVICII ACTIVE & PORTURI" "${_em_G}SERVICII ACTIVE & PORTURI${_em_N}"
        _em_mid
        _em_row "$(printf '%-20s : %s' 'OPENSSH' "$p_ssh")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'OPENSSH' "$p_ssh")"
        [[ -n "$p_sq" ]] && _em_row "$(printf '%-20s : %s' 'SQUID PROXY' "$p_sq")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'SQUID PROXY' "$p_sq")"
        [[ -n "$p_db" ]] && _em_row "$(printf '%-20s : %s' 'DROPBEAR' "$p_db")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'DROPBEAR' "$p_db")"
        [[ -n "$p_ov" ]] && _em_row "$(printf '%-20s : %s' 'OPENVPN' "$p_ov")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'OPENVPN' "$p_ov")"
        [[ -n "$p_sk" ]] && _em_row "$(printf '%-20s : %s' 'SOCKS PROXY' "$p_sk")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'SOCKS PROXY' "$p_sk")"
        [[ -n "$p_st" ]] && _em_row "$(printf '%-20s : %s' 'SSL TUNNEL' "$p_st")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'SSL TUNNEL' "$p_st")"
        [[ -n "$p_sl" ]] && _em_row "$(printf '%-20s : %s' 'SSLH MULTIPLEX' "$p_sl")" "$(printf "${_em_W}%-20s${_em_N} : ${_em_C}%s${_em_N}" 'SSLH MULTIPLEX' "$p_sl")"
        _em_bot
        printf "
"

        # Chenar 2: Lista serviciilor cu ACTIV / OPRIT
        _em_top
        for item in "01|OPENSSH|$p_ssh" "02|SQUID PROXY|$p_sq" "03|DROPBEAR|$p_db" "04|OPENVPN|$p_ov" "05|SOCKS PROXY|$p_sk" "06|SSL TUNNEL|$p_st" "07|SSLH MULTIPLEX|$p_sl"; do
            IFS='|' read -r nr nm prt <<< "$item"
            if [[ -n "$prt" ]]; then st_p="ACTIV"; st_s="${_em_G}ACTIV${_em_N}"; else st_p="OPRIT"; st_s="${_em_RED}OPRIT${_em_N}"; fi
            _em_row "$(printf '[%s] %-42.42s %7s' "$nr" "$nm" "$st_p")" "$(printf "${_em_G}[%s]${_em_N} ${_em_W}%-42.42s${_em_N}   %b" "$nr" "$nm" "$st_s")"
        done
        _em_bot
        printf "
"

        _em_top
        _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
        _em_bot
        printf "
${_em_G}ALEGE OPTIUNEA > ${_em_N}"
        read x; clear
        case $x in
            1|01) fun_openssh ;; 2|02) fun_squid ;; 3|03) fun_drop ;; 4|04) fun_openvpn ;;
            5|05) fun_socks ;; 6|06) inst_ssl ;; 7|07) fun_sslh ;; 0|"") exit 0 ;;
            00) echo -e "[1;38;5;203mEXITING...[0m"; sleep 1; clear; exit ;;
            *) msg_err "Invalid option !"; sleep 1 ;;
        esac
    done
}
fun_connections
}'''
    ct_new = re.sub(r'fun_connections\(\)\s*\{.*\Z', new_fun_conn, ct, flags=re.S)
    if ct_new != ct:
        install_script("connections", ct_new)

print("Meniurile 02, 03, 05, 06, 09, 10 actualizate in chenar Emerald!")

# Optimizare deschidere instantanee menu.emerald (single-frame buffer, fara derulare)
for mp in ["/etc/SSHPlus/menu.emerald", "/bin/menu", "/usr/bin/menu"]:
    p = Path(mp)
    if not p.exists():
        continue
    mt = p.read_text(encoding="utf-8", errors="ignore")
    if "row_lr" not in mt:
        continue
    if "_menu_frame=$(" not in mt and "  clear\n  if [[ \"$MENU_COLS\" == \"1\" ]]; then" in mt:
        mt = mt.replace(
            '  clear\n  if [[ "$MENU_COLS" == "1" ]]; then',
            '  _menu_frame=$(\n  if [[ "$MENU_COLS" == "1" ]]; then',
            1
        )
        mt = mt.replace(
            '    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 1/2" "${G}[S]${R} ${W}1/2${R}"\n    sep_bot\n  fi',
            '    row_lr "[00] IESIRE <<<" "${G}[00]${R} ${W}IESIRE <<<${R}" "[S] 1/2" "${G}[S]${R} ${W}1/2${R}"\n    sep_bot\n  fi\n  )\n  printf "\\033[H\\033[2J\\033[3J%b\\n" "$_menu_frame"',
            1
        )
        p.write_text(mt, encoding="utf-8")
