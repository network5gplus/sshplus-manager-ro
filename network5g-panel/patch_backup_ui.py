#!/usr/bin/env python3
import shutil
from pathlib import Path

ub_code = '''#!/bin/bash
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

BACKUP_DIR="/root/sshplus_backups"
CONF_FILE="/etc/SSHPlus/backup_auto.conf"
mkdir -p "$BACKUP_DIR" /etc/SSHPlus

do_backup() {
    local keep="${1:-7}"
    local stamp=$(date +"%Y-%m-%d_%H-%M-%S")
    local dest="${BACKUP_DIR}/backup_${stamp}.tar.gz"
    touch /etc/SSHPlus/users_data.db /etc/SSHPlus/traffic.db /etc/SSHPlus/domains.list 2>/dev/null
    mkdir -p /etc/SSHPlus/xray
    [[ ! -f /etc/SSHPlus/xray/users.json ]] && echo '[]' > /etc/SSHPlus/xray/users.json
    tar -czf "$dest" -C / etc/SSHPlus/users_data.db etc/SSHPlus/traffic.db etc/SSHPlus/domains.list etc/SSHPlus/xray 2>/dev/null
    if [[ "$keep" =~ ^[0-9]+$ ]] && [[ "$keep" -gt 0 ]]; then
        ls -1t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | tail -n +$((keep + 1)) | xargs -r rm -f
    fi
    echo "$dest"
}

restore_archive() {
    local chosen="$1"
    tar -xzf "$chosen" -C / 2>/dev/null
    local restored=0
    while IFS='|' read -r u p l e; do
        [[ -z "$u" ]] && continue
        id "$u" &>/dev/null || useradd -M -s /bin/false -e "$e" "$u" 2>/dev/null || useradd -M -s /bin/false "$u" 2>/dev/null
        [[ -n "$p" && "$p" != "Nesetata" ]] && echo "${u}:${p}" | chpasswd 2>/dev/null || true
        [[ -n "$e" && "$e" != "N/A" ]] && chage -E "$e" "$u" 2>/dev/null || true
        ((restored++))
    done < /etc/SSHPlus/users_data.db
    local v2_cnt=0
    if [[ -f /etc/SSHPlus/xray/users.json ]] && command -v python3 >/dev/null 2>&1; then
        v2_cnt=$(python3 -c 'import json; print(len(json.load(open("/etc/SSHPlus/xray/users.json"))))' 2>/dev/null || echo 0)
        python3 /etc/SSHPlus/xray_guard.py --sync 2>/dev/null || true
    fi
    printf "\\n${_em_G}✔ RESTAURARE COMPLETA (%s SSH + %s V2RAY) DIN: ${_em_W}%s${_em_N}\\n" "$restored" "$v2_cnt" "$(basename "$chosen")"
}

if [[ "$1" == "--auto" ]]; then
    KEEP_CNT=7; [[ -f "$CONF_FILE" ]] && source "$CONF_FILE"
    do_backup "${KEEP_CNT:-7}" >/dev/null 2>&1; exit 0
fi

page=1; per_page=10
while true; do
    printf "\\033[H\\033[2J\\033[3J"
    _em_top; _em_row "$(printf '%-43s %12s' 'COPIE DE SIGURANTA & RESTAURARE' '[network5G+]')" "${_em_G}$(printf '%-43s' 'COPIE DE SIGURANTA & RESTAURARE')${_em_N} ${_em_BADGE}"; _em_bot
    printf "\\n"; _em_top
    if crontab -l 2>/dev/null | grep -q "#SSHPLUS_AUTO_BACKUP"; then
        source "$CONF_FILE" 2>/dev/null
        st_txt=$(printf "ACTIV ● (ZILNIC LA %02d:%02d | PASTREAZA %s)" "${B_HOUR:-03}" "${B_MIN:-00}" "${KEEP_CNT:-7}")
        _em_row "BACKUP AUTOMAT: ${st_txt}" "${_em_G}BACKUP AUTOMAT:${_em_N} ${_em_G}ACTIV ●${_em_N} ${_em_W}(ZILNIC LA $(printf '%02d:%02d' "${B_HOUR:-03}" "${B_MIN:-00}") | PASTREAZA ${KEEP_CNT:-7})${_em_N}"
    else
        _em_row "BACKUP AUTOMAT: OPRIT ○" "${_em_G}BACKUP AUTOMAT:${_em_N} ${_em_RED}OPRIT ○${_em_N}"
    fi
    _em_bot; printf "\\n"; _em_top
    _em_row "[01] CREEAZA COPIE DE SIGURANTA ACUM (SSH + V2RAY)" "${_em_G}[01]${_em_N} ${_em_W}CREEAZA COPIE DE SIGURANTA ACUM (SSH + V2RAY)${_em_N}"
    _em_row "[02] RESTAUREAZA UN BACKUP DIN LISTA (SSH + V2RAY)" "${_em_G}[02]${_em_N} ${_em_W}RESTAUREAZA UN BACKUP DIN LISTA (SSH + V2RAY)${_em_N}"
    _em_row "[03] CONFIGUREAZA BACKUP AUTOMAT ZILNIC & CURATARE" "${_em_G}[03]${_em_N} ${_em_W}CONFIGUREAZA BACKUP AUTOMAT ZILNIC & CURATARE${_em_N}"
    _em_row "[04] STERGE UN BACKUP DIN LISTA" "${_em_G}[04]${_em_N} ${_em_W}STERGE UN BACKUP DIN LISTA${_em_N}"
    _em_row "[05] STERGE BACKUP-URILE VECHI (PASTREAZA ULTIMUL)" "${_em_G}[05]${_em_N} ${_em_W}STERGE BACKUP-URILE VECHI (PASTREAZA ULTIMUL)${_em_N}"
    _em_row "[06] DESCARCA UN BACKUP DIN LISTA (TELEFON / PC)" "${_em_G}[06]${_em_N} ${_em_W}DESCARCA UN BACKUP DIN LISTA (TELEFON / PC)${_em_N}"
    _em_row "[07] INCARCA (UPLOAD) BACKUP DE PE TELEFON / PC" "${_em_G}[07]${_em_N} ${_em_W}INCARCA (UPLOAD) BACKUP DE PE TELEFON / PC${_em_N}"
    _em_bot; printf "\\n"

    mapfile -t bfiles < <(ls -1t "$BACKUP_DIR"/*.tar.gz 2>/dev/null)
    total_b=${#bfiles[@]}; total_p=$(( (total_b + per_page - 1) / per_page )); (( total_p < 1 )) && total_p=1
    (( page > total_p )) && page=$total_p; (( page < 1 )) && page=1
    start_i=$(( (page - 1) * per_page )); end_i=$(( start_i + per_page )); (( end_i > total_b )) && end_i=$total_b

    _em_top
    hdr_b="BACKUP-URI SALVATE ($total_b)"; (( total_p > 1 )) && hdr_b="BACKUP-URI SALVATE ($total_b) — PAGINA $page/$total_p"
    _em_row "$hdr_b" "${_em_G}${hdr_b}${_em_N}"
    _em_mid
    if [[ $total_b -eq 0 ]]; then _em_row "NICIUN BACKUP CREAT MOMENTAN." "${_em_RED}NICIUN BACKUP CREAT MOMENTAN.${_em_N}"
    else
        for (( idx=start_i; idx<end_i; idx++ )); do
            f="${bfiles[$idx]}"; num=$(printf "%02d" "$((idx + 1))"); bn=$(basename "$f")
            sz=$(du -sh "$f" 2>/dev/null | awk '{print $1}'); [[ -z "$sz" ]] && sz="0K"
            _em_row "$(printf '[%s] %-38.38s %11s' "$num" "$bn" "($sz)")" "$(printf "${_em_G}[%s]${_em_N} ${_em_W}%-38.38s${_em_N} ${_em_C}%11s${_em_N}" "$num" "$bn" "($sz)")"
        done
    fi
    _em_bot; printf "\\n"; _em_top
    (( total_p > 1 )) && _em_row "[P] INAPOI                                 [N] INAINTE" "${_em_G}[P]${_em_N} ${_em_W}INAPOI${_em_N}                                 ${_em_G}[N]${_em_N} ${_em_W}INAINTE${_em_N}"
    _em_row "[0] MENIU                               [00] IESIRE <<<" "${_em_G}[0]${_em_N} ${_em_W}MENIU${_em_N}                               ${_em_G}[00]${_em_N} ${_em_W}IESIRE <<<${_em_N}"
    _em_bot; printf "\\n${_em_G}ALEGE OPTIUNEA > ${_em_N}"
'''

ub_code += '''
    read -r opt; opt="${opt//[[:space:]]/}"
    case "${opt,,}" in
        n|+) (( page < total_p )) && page=$((page + 1)) || page=1; continue ;;
        p|-) (( page > 1 )) && page=$((page - 1)) || page=$total_p; continue ;;
        00) rm -f /tmp/.sshplus_exit; touch /tmp/.sshplus_exit; kill -TERM $PPID 2>/dev/null || true; clear; exit 0 ;;
        0|"") exit 0 ;;
        1|01) KEEP_CNT=7; [[ -f "$CONF_FILE" ]] && source "$CONF_FILE"; dest=$(do_backup "${KEEP_CNT:-7}"); printf "\\n${_em_G}✔ BACKUP CREAT: ${_em_W}%s${_em_N}\\n" "$(basename "$dest")"; read -rp "APASA ENTER..." ;;
        2|02) printf "\\n${_em_G}NUMAR BACKUP DE RESTAURAT (0=ANULARE): ${_em_N}"; read -r sel
              [[ "$sel" =~ ^[0-9]+$ && "$sel" -ge 1 && "$sel" -le ${#bfiles[@]} ]] && restore_archive "${bfiles[$((sel-1))]}" || printf "\\n${_em_RED}✖ INVALID!${_em_N}\\n"; read -rp "APASA ENTER..." ;;
        3|03) printf "\\n${_em_G}[01]${_em_N} ${_em_W}ACTIVEAZA${_em_N}   ${_em_G}[02]${_em_N} ${_em_W}DEZACTIVEAZA${_em_N} > "; read -r a_opt
              if [[ "$a_opt" =~ ^(1|01)$ ]]; then
                  read -rp "ORA (0-23): " bh; read -rp "MINUT (0-59): " bm; read -rp "PASTREAZA: " kc; bh=${bh:-3}; bm=${bm:-0}; kc=${kc:-7}
                  printf "B_HOUR=%s\\nB_MIN=%s\\nKEEP_CNT=%s\\n" "$bh" "$bm" "$kc" > "$CONF_FILE"
                  (crontab -l 2>/dev/null | grep -v "#SSHPLUS_AUTO_BACKUP"; echo "$bm $bh * * * /usr/bin/userbackup --auto #SSHPLUS_AUTO_BACKUP") | crontab -
                  printf "${_em_G}✔ ACTIVAT!${_em_N}\\n"
              elif [[ "$a_opt" =~ ^(2|02)$ ]]; then crontab -l 2>/dev/null | grep -v "#SSHPLUS_AUTO_BACKUP" | crontab -; printf "${_em_Y}✔ DEZACTIVAT!${_em_N}\\n"; fi; sleep 1.5 ;;
        4|04) printf "\\n${_em_G}NUMAR BACKUP DE STERS (0=ANULARE): ${_em_N}"; read -r sel; [[ "$sel" =~ ^[0-9]+$ && "$sel" -ge 1 && "$sel" -le ${#bfiles[@]} ]] && rm -f "${bfiles[$((sel-1))]}" && printf "${_em_G}✔ STERS!${_em_N}\\n"; sleep 1 ;;
        5|05) ls -1t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | tail -n +2 | xargs -r rm -f; printf "${_em_G}✔ CURATAT!${_em_N}\\n"; sleep 1 ;;
        6|06)
            [[ ${#bfiles[@]} -eq 0 ]] && printf "\\n${_em_RED}✖ NICIUN BACKUP!${_em_N}\\n" && sleep 1.5 && continue
            printf "\\n${_em_G}NUMAR BACKUP DE DESCARCAT (0=ANULARE): ${_em_N}"; read -r sel
            [[ ! "$sel" =~ ^[0-9]+$ || "$sel" -lt 1 || "$sel" -gt ${#bfiles[@]} ]] && continue
            fname=$(basename "${bfiles[$((sel-1))]}")
            IP=$(curl -s4 ifconfig.me || hostname -I | awk '{print $1}')
            iptables -I INPUT -p tcp --dport 8899 -j ACCEPT 2>/dev/null || true
            (python3 -m http.server 8899 --directory "$BACKUP_DIR" >/dev/null 2>&1) &
            HPID=$!; disown $HPID 2>/dev/null || true
            URL="http://${IP}:8899/${fname}"
            printf "\\n${_em_G}✔ APASA DIRECT PE LINK PENTRU DESCARCARE:${_em_N}\\n"
            printf "\\E]8;;${URL}\\A${_em_C}${URL}\\E]8;;\\A${_em_N}\\n"
            printf "${_em_Y}(SAU DIN SFTP: ${_em_W}${BACKUP_DIR}/${fname}${_em_Y})${_em_N}\\n"
            read -rp "APASA ENTER DUPA DESCARCARE..."
            kill -9 $HPID >/dev/null 2>&1 || true
            iptables -D INPUT -p tcp --dport 8899 -j ACCEPT 2>/dev/null || true ;;
        7|07)
            IP=$(curl -s4 ifconfig.me || hostname -I | awk '{print $1}')
            rm -f /tmp/sshplus_up.txt
            iptables -I INPUT -p tcp --dport 8899 -j ACCEPT 2>/dev/null || true
            python3 /opt/network5g-panel/up_srv.py &
            UPID=$!; disown $UPID 2>/dev/null || true
            URL="http://${IP}:8899"
            printf "\\n${_em_G}✔ APASA DIRECT PE LINK PENTRU INCARCARE:${_em_N}\\n"
            printf "\\E]8;;${URL}\\A${_em_C}${URL}\\E]8;;\\A${_em_N}\\n"
            read -rp "APASA ENTER DUPA INCARCARE..."
            kill -9 $UPID >/dev/null 2>&1 || true
            iptables -D INPUT -p tcp --dport 8899 -j ACCEPT 2>/dev/null || true
            if [[ -f /tmp/sshplus_up.txt ]]; then
                UF=$(cat /tmp/sshplus_up.txt); rm -f /tmp/sshplus_up.txt
                printf "\\n${_em_Y}RESTAUREZI SERVERUL ACUM DIN %s? (D/n): ${_em_N}" "$(basename "$UF")"; read -r ans
                [[ "$ans" =~ ^(d|D|y|Y)$ ]] && restore_archive "$UF" && read -rp "APASA ENTER..."
            fi ;;
        *) printf "\\n${_em_RED}● OPTIUNE INVALIDA!${_em_N}\\n"; sleep 1 ;;
    esac
done
'''

for d in ["/bin", "/usr/bin", "/etc/SSHPlus/sub_emerald", "/etc/SSHPlus/sub_classic"]:
    p = Path(d) / "userbackup"
    if p.exists():
        p.write_text(ub_code, encoding="utf-8")
        p.chmod(0o755)
print("Meniul 15 (COPIE SIGURANTA) actualizat in chenare Emerald!")
