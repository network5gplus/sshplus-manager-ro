#!/usr/bin/env bash
DIR="/opt/network5g-panel"
REPO="${N5G_REPO:-https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/network5g-panel}"
_SRV_B='\033[0;32m'
_SRV_G='\033[1;32m'
_SRV_T='\033[0;38;2;218;242;232m'
_SRV_R='\033[0m'
L="──────────────────────────────────────────────────────────"
_srv_opt() { printf "${_SRV_B}│${_SRV_G} [%2s]${_SRV_T} %-49s ${_SRV_B}│${_SRV_R}\n" "$1" "$2"; }
while true; do
  clear
  ST=$(systemctl is-active network5g-panel 2>/dev/null | tr 'a-z' 'A-Z')
  DOM=$(cat "$DIR/domain.txt" 2>/dev/null || echo "143.47.228.5")
  echo -e "${_SRV_B}┌${L}┐${_SRV_R}"
  printf "${_SRV_B}│${_SRV_G} %-56s ${_SRV_B}│${_SRV_R}\n" "                   PANOU WEB NETWORK5G+"
  echo -e "${_SRV_B}└${L}┘\n\n┌${L}┐${_SRV_R}"
  _srv_opt "ST" "STARE: ${ST:-OPRIT}"
  _srv_opt "01" "PORNESTE / REPORNESTE PANOU WEB"
  _srv_opt "02" "OPRESTE PANOU WEB"
  _srv_opt "03" "SETEAZA DOMENIU PANOU"
  _srv_opt "04" "JURNAL ULTIMELOR 20 LINII"
  _srv_opt "05" "SCHIMBA USER / PAROLA PANOU"
  _srv_opt "06" "COPIAZA LINK PANOU WEB"
  _srv_opt "07" "ACTUALIZEAZA PANOU UNIVERSAL (GITHUB)"
  _srv_opt "08" "AFISEAZA COD UNIVERSAL N5G"
  echo -e "${_SRV_B}└${L}┘\n\n┌${L}┐${_SRV_R}"
  _srv_opt "0" "INAPOI <<<"
  echo -e "${_SRV_B}└${L}┘\n\n${_SRV_B}${L}${_SRV_R}\n"
  echo -e "${_SRV_G}PANOU WEB:${_SRV_T} https://${DOM}:2096${_SRV_R}"
  read -rp $'\033[1;32mALEGE OPTIUNEA >  \033[0m?? ' opt
  case "$opt" in
    01|1) systemctl restart network5g-panel ;;
    02|2) systemctl stop network5g-panel ;;
    03|3) read -rp "Domeniu: " d && echo "$d" > "$DIR/domain.txt" && systemctl restart network5g-panel ;;
    04|4) journalctl -u network5g-panel -n 20 --no-pager ;;
    05|5) read -rp "User: " u && read -rsp "Parola: " p && echo && echo "$u:$p" > "$DIR/.admin" ;;
    06|6) echo "https://${DOM}:2096" ;;
    07|7) for f in panel.py universal_routes.py client_routes.py auto_scan.py profile_schema.py index.html universal.html menu_n5g.sh install-n5g.sh; do
            curl -fsSL "$REPO/$f" -o "$DIR/$f"
          done && chmod +x "$DIR"/*.sh && systemctl restart network5g-panel && echo "Sincronizat." ;;
    08|8) curl -kfsSL "https://127.0.0" && echo ;;
    0|00) break ;;
  esac
  read -rp "Enter pentru continuare..." _
done
