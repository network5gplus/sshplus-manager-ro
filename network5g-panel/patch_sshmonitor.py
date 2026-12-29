#!/usr/bin/env python3
import shutil
from pathlib import Path

new_sshmonitor = '''#!/bin/bash

_em_G="\\033[1;32m"
_em_D="\\033[0;32m"
_em_W="\\033[1;37m"
_em_M="\\033[0;37m"
_em_C="\\033[1;36m"
_em_Y="\\033[1;33m"
_em_RED="\\033[1;38;5;203m"
_em_BADGE="\\033[48;5;48;1;38;5;16m[network5G+]\\033[0m"
_em_N="\\033[0m"
_em_IN=56
printf -v _em_LN '%*s' "$((_em_IN + 2))" ''
_em_LN="${_em_LN// /─}"

_em_top() { printf "${_em_D}┌%s┐${_em_N}\\n" "$_em_LN"; }
_em_bot() { printf "${_em_D}└%s┘${_em_N}\\n" "$_em_LN"; }
_em_mid() { printf "${_em_D}├%s┤${_em_N}\\n" "$_em_LN"; }
_em_row() {
    local plain="$1" styled="${2:-$1}" pad
    pad=$(( _em_IN - ${#plain} ))
    (( pad < 0 )) && pad=0
    printf "${_em_D}│${_em_N} %b%*s ${_em_D}│${_em_N}\\n" "$styled" "$pad" ""
}

source /etc/SSHPlus/get_vpn_users.sh

format_bytes() {
    local b="${1:-0}"
    awk -v b="$b" 'BEGIN {
        if (b >= 1073741824) printf "%.2fGB", b/1073741824;
        else if (b >= 1048576) printf "%.1fMB", b/1048576;
        else printf "%.0fKB", b/1024;
    }'
}

trap 'tput cnorm 2>/dev/null || true' EXIT
printf "\\033[H\\033[2J\\033[3J"

page=1
per_page=12

while true; do
    /etc/SSHPlus/traffic_tracker.sh >/dev/null 2>&1
    users_list=$(get_vpn_users)
    total_on=0
    online_rows=()
    offline_rows=()

    for u in $users_list; do
        con=$(pgrep -u "$u" sshd 2>/dev/null | wc -l)
        lim=$(get_user_field "$u" 3 "1")
        bytes=$(grep "^${u}|" /etc/SSHPlus/traffic.db 2>/dev/null | tail -1 | cut -d'|' -f2)
        traf=$(format_bytes "${bytes:-0}")
        cl_str="${con}/${lim}"
        if [[ "$con" -gt 0 ]]; then
            st_plain="ONLINE"
            st_styled="${_em_G}ONLINE${_em_N}"
            total_on=$((total_on + con))
            p_line=$(printf "%-16.16s %-10s %-11s %16s" "$u" "$cl_str" "$st_plain" "$traf")
            s_line=$(printf "${_em_W}%-16.16s${_em_N} ${_em_C}%-10s${_em_N} %b      ${_em_Y}%16s${_em_N}" "$u" "$cl_str" "$st_styled" "$traf")
            online_rows+=("$(_em_row "$p_line" "$s_line")")
        else
            st_plain="OFF   "
            st_styled="${_em_RED}OFF   ${_em_N}"
            p_line=$(printf "%-16.16s %-10s %-11s %16s" "$u" "$cl_str" "$st_plain" "$traf")
            s_line=$(printf "${_em_W}%-16.16s${_em_N} ${_em_C}%-10s${_em_N} %b      ${_em_Y}%16s${_em_N}" "$u" "$cl_str" "$st_styled" "$traf")
            offline_rows+=("$(_em_row "$p_line" "$s_line")")
        fi
    done

    all_rows=("${online_rows[@]}" "${offline_rows[@]}")
    total_usr=${#all_rows[@]}
    total_pages=$(( (total_usr + per_page - 1) / per_page ))
    (( total_pages < 1 )) && total_pages=1
    (( page > total_pages )) && page=$total_pages
    (( page < 1 )) && page=1

    start_idx=$(( (page - 1) * per_page ))
    page_rows=("${all_rows[@]:$start_idx:$per_page}")

    frame=$(
        _em_top
        _em_row "$(printf '%-43s %12s' 'MONITORIZARE CONEXIUNI SSH' '[network5G+]')" \
                "${_em_G}$(printf '%-43s' 'MONITORIZARE CONEXIUNI SSH')${_em_N} ${_em_BADGE}"
        _em_bot
        printf "\\n"
        _em_top
        sum_p=$(printf "CONECTATI: %-8s USERI: %-8s PAG: %s/%s (3S)" "$total_on" "$total_usr" "$page" "$total_pages")
        sum_s=$(printf "${_em_G}CONECTATI:${_em_N} ${_em_W}%-8s${_em_N} ${_em_G}USERI:${_em_N} ${_em_W}%-8s${_em_N} ${_em_M}PAG: %s/%s (3S)${_em_N}" "$total_on" "$total_usr" "$page" "$total_pages")
        _em_row "$sum_p" "$sum_s"
        _em_bot
        printf "\\n"
        _em_top
        hdr_p=$(printf "%-16s %-10s %-11s %16s" "USER" "CON" "STATUS" "TRAFIC")
        hdr_s=$(printf "${_em_G}%-16s %-10s %-11s %16s${_em_N}" "USER" "CON" "STATUS" "TRAFIC")
        _em_row "$hdr_p" "$hdr_s"
        _em_mid
        if [[ ${#page_rows[@]} -gt 0 ]]; then
            for r in "${page_rows[@]}"; do
                printf "%s\\n" "$r"
            done
        else
            _em_row "Niciun utilizator creat" "${_em_M}Niciun utilizator creat${_em_N}"
        fi
        _em_bot
        printf "\\n"
        _em_top
        if (( total_pages > 1 )); then
            _em_row "[P] INAPOI                                 [N] INAINTE" \
                    "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
        fi
        _em_row "[0] MENIU                               [00] IESIRE <<<" \
                "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
        _em_bot
        printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
    )

    printf "\\033[H\\033[2J\\033[3J%b" "$frame"
    read -t 3 -r opt || opt=""
    case "${opt,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1 ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages ;;
        0) exit 0 ;;
        00) exit 99 ;;
    esac
done
'''

for t in [Path("/bin/sshmonitor"), Path("/usr/bin/sshmonitor"), Path("/etc/SSHPlus/sub_emerald/sshmonitor"), Path("/etc/SSHPlus/sub_classic/sshmonitor")]:
    if t.exists():
        t.write_text(new_sshmonitor, encoding="utf-8")
        t.chmod(0o755)

shutil.copy2("/opt/network5g-panel/patch_sshmonitor.py", "/root/gh-upload/network5g-panel/patch_sshmonitor.py")
print("PATCH_SSHMONITOR ACTUALIZAT SI COPIAT IN /root/gh-upload/!")

new_changepass = '''#!/bin/bash

_em_G="\\033[1;32m"
_em_D="\\033[0;32m"
_em_W="\\033[1;37m"
_em_M="\\033[0;37m"
_em_C="\\033[1;36m"
_em_Y="\\033[1;33m"
_em_RED="\\033[1;38;5;203m"
_em_BADGE="\\033[48;5;48;1;38;5;16m[network5G+]\\033[0m"
_em_N="\\033[0m"
_em_IN=56
printf -v _em_LN '%*s' "$((_em_IN + 2))" ''
_em_LN="${_em_LN// /─}"

_em_top() { printf "${_em_D}┌%s┐${_em_N}\\n" "$_em_LN"; }
_em_bot() { printf "${_em_D}└%s┘${_em_N}\\n" "$_em_LN"; }
_em_mid() { printf "${_em_D}├%s┤${_em_N}\\n" "$_em_LN"; }
_em_row() {
    local plain="$1" styled="${2:-$1}" pad
    pad=$(( _em_IN - ${#plain} ))
    (( pad < 0 )) && pad=0
    printf "${_em_D}│${_em_N} %b%*s ${_em_D}│${_em_N}\\n" "$styled" "$pad" ""
}

source /etc/SSHPlus/get_vpn_users.sh

mapfile -t users < <(get_vpn_users)
if [[ ${#users[@]} -eq 0 ]]; then
    printf "\\033[H\\033[2J\\033[3J"
    _em_top
    _em_row "$(printf '%-43s %12s' 'SCHIMBA PAROLA UTILIZATOR' '[network5G+]')" \
            "${_em_G}$(printf '%-43s' 'SCHIMBA PAROLA UTILIZATOR')${_em_N} ${_em_BADGE}"
    _em_bot
    printf "\\n"
    _em_top
    _em_row "NU EXISTA UTILIZATORI VPN!" "${_em_RED}NU EXISTA UTILIZATORI VPN!${_em_N}"
    _em_bot
    sleep 2
    exit 0
fi

page=1
per_page=12
total_usr=${#users[@]}
total_pages=$(( (total_usr + per_page - 1) / per_page ))
(( total_pages < 1 )) && total_pages=1

while true; do
    (( page > total_pages )) && page=$total_pages
    (( page < 1 )) && page=1
    start_idx=$(( (page - 1) * per_page ))
    end_idx=$(( start_idx + per_page ))
    (( end_idx > total_usr )) && end_idx=$total_usr

    printf "\\033[H\\033[2J\\033[3J"
    _em_top
    _em_row "$(printf '%-43s %12s' 'SCHIMBA PAROLA UTILIZATOR' '[network5G+]')" \
            "${_em_G}$(printf '%-43s' 'SCHIMBA PAROLA UTILIZATOR')${_em_N} ${_em_BADGE}"
    _em_bot
    printf "\\n"

    _em_top
    sum_p=$(printf "TOTAL USERI: %-22s PAGINA: %s / %s" "$total_usr" "$page" "$total_pages")
    sum_s=$(printf "${_em_G}TOTAL USERI:${_em_N} ${_em_W}%-22s${_em_N} ${_em_G}PAGINA:${_em_N} ${_em_W}%s / %s${_em_N}" "$total_usr" "$page" "$total_pages")
    _em_row "$sum_p" "$sum_s"
    _em_bot
    printf "\\n"

    _em_top
    hdr_p=$(printf "%-6s %-24s %-24s" "NR" "UTILIZATOR" "PAROLA CURENTA")
    hdr_s=$(printf "${_em_G}%-6s %-24s %-24s${_em_N}" "NR" "UTILIZATOR" "PAROLA CURENTA")
    _em_row "$hdr_p" "$hdr_s"
    _em_mid
    for (( idx=start_idx; idx<end_idx; idx++ )); do
        u="${users[$idx]}"
        num=$(printf "%02d" "$((idx + 1))")
        pass=$(get_user_field "$u" 2 "Nesetata")
        p_line=$(printf "[%s]   %-24.24s %-24.24s" "$num" "$u" "$pass")
        s_line=$(printf "${_em_G}[%s]${_em_N}   ${_em_W}%-24.24s${_em_N} ${_em_C}%-24.24s${_em_N}" "$num" "$u" "$pass")
        _em_row "$p_line" "$s_line"
    done
    _em_bot
    printf "\\n"

    _em_top
    if (( total_pages > 1 )); then
        _em_row "[P] INAPOI                                 [N] INAINTE" \
                "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    fi
    _em_row "[0] MENIU                               [00] IESIRE <<<" \
            "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot
    printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"

    read -r sel
    sel="${sel//[[:space:]]/}"
    case "${sel,,}" in
        n|+) (( page < total_pages )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_pages; continue ;;
        0|"") exit 0 ;;
        00) exit 99 ;;
    esac

    if ! [[ "$sel" =~ ^[0-9]+$ ]] || [[ "$sel" -lt 1 ]] || [[ "$sel" -gt "$total_usr" ]]; then
        printf "\\n${_em_RED}● SELECTIE INVALIDA!${_em_N}\\n"
        sleep 1.5
        continue
    fi

    target="${users[$((sel-1))]}"
    printf "\\n${_em_C}NOUA PAROLA PENTRU ${_em_W}%s${_em_C}: ${_em_N}" "$target"
    read -r newpass
    [[ "$newpass" == "0" ]] && exit 0
    [[ "$newpass" == "00" ]] && exit 99

    if [[ -n "$newpass" ]]; then
        echo "${target}:${newpass}" | chpasswd
        lim=$(get_user_field "$target" 3 "2")
        exp=$(get_user_field "$target" 4 "$(date -d '+30 days' +'%Y-%m-%d')")
        save_user_data "$target" "$newpass" "$lim" "$exp"
        printf "\\n${_em_G}✔ PAROLA PENTRU '%s' A FOST SCHIMBATA IN: ${_em_W}%s${_em_N}\\n" "$target" "$newpass"
    else
        printf "\\n${_em_RED}✖ PAROLA NU POATE FI GOALA!${_em_N}\\n"
    fi
    read -rp "APASA ENTER PENTRU A CONTINUA..."
    break
done
'''

for ct in [Path("/bin/changepassword"), Path("/usr/bin/changepassword"), Path("/etc/SSHPlus/sub_emerald/changepassword"), Path("/etc/SSHPlus/sub_classic/changepassword")]:
    if ct.exists():
        ct.write_text(new_changepass, encoding="utf-8")
        ct.chmod(0o755)
