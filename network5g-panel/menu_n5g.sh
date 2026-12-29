#!/usr/bin/env bash
DIR="/opt/network5g-panel"
REPO="${N5G_REPO:-https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/network5g-panel}"
_SRV_B='\033[0;32m'
_SRV_G='\033[1;32m'
_SRV_T='\033[0;38;2;218;242;232m'
_SRV_R='\033[0m'
while true; do
  clear
  ST=$(systemctl is-active network5g-panel 2>/dev/null | tr 'a-z' 'A-Z')
  DOM=""
  [ -f "$DIR/domain.txt" ] && ! grep -qiE "<html|302|found" "$DIR/domain.txt" && DOM="$(tr -d ' \r\n' < "$DIR/domain.txt")"
  [ -z "$DOM" ] && DOM="$(curl -4fsS --max-time 3 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')"
  _N5G_W=58
  _N5G_L="$(printf '─%.0s' $(seq 1 "$_N5G_W"))"
  _n5g_opt() {
    local code="$1" label="$2" inner pad
    inner="[${code}] ${label}"
    pad=$((_N5G_W - 1 - ${#inner}))
    (( pad < 0 )) && pad=0
    printf "${_SRV_B}│${_SRV_G} [%s]${_SRV_T} %s%*s${_SRV_B}│${_SRV_R}\n" "$code" "$label" "$pad" ""
  }
  echo -e "${_SRV_B}┌${_N5G_L}┐${_SRV_R}"
  printf "${_SRV_B}│${_SRV_G} %-56s ${_SRV_B}│${_SRV_R}\n" "                   PANOU WEB NETWORK5G+"
  echo -e "${_SRV_B}└${_N5G_L}┘\n\n${_SRV_B}┌${_N5G_L}┐${_SRV_R}"
  _n5g_opt "ST" "STARE: ${ST:-OPRIT}"
  _n5g_opt "01" "PORNESTE / REPORNESTE PANOU WEB"
  _n5g_opt "02" "OPRESTE PANOU WEB"
  _n5g_opt "03" "SETEAZA DOMENIU PANOU"
  _n5g_opt "04" "JURNAL ULTIMELOR 20 LINII"
  _n5g_opt "05" "SCHIMBA USER / PAROLA PANOU"
  _n5g_opt "06" "COPIAZA LINK PANOU WEB"
  _n5g_opt "07" "ACTUALIZEAZA PANOU UNIVERSAL (GITHUB)"
  _n5g_opt "08" "AFISEAZA LINK UNIVERSAL PANOU"
  _n5g_opt "09" "ACTUALIZEAZA VALABILITATE & UI TABEL"
  echo -e "${_SRV_B}└${_N5G_L}┘\n\n${_SRV_B}┌${_N5G_L}┐${_SRV_R}"
  _n5g_opt " 0" "INAPOI <<<"
  echo -e "${_SRV_B}└${_N5G_L}┘\n\n${_SRV_B}${_N5G_L}${_SRV_R}\n"
  echo -e "${_SRV_G}PANOU WEB:${_SRV_T} https://${DOM}:2096${_SRV_R}"
  read -rp $'\033[1;32mALEGE OPTIUNEA >  \033[0m' opt
  case "$opt" in
    01|1) systemctl restart network5g-panel ;;
    02|2) systemctl stop network5g-panel ;;
    03|3) read -rp "Domeniu: " d && echo "$d" > "$DIR/domain.txt" && systemctl restart network5g-panel ;;
    04|4) journalctl -u network5g-panel -n 20 --no-pager ;;
    05|5) read -rp "User: " u && read -rsp "Parola: " p && echo && echo "$u:$p" > "$DIR/.admin" ;;
    06|6) echo "https://${DOM}:2096" ;;
    07|7) for f in panel.py universal_routes.py client_routes.py auto_scan.py profile_schema.py index.html universal.html menu_n5g.sh install-n5g.sh; do
            curl -fsSL "$REPO/$f?v=$(date +%s)" -o "$DIR/$f"
          done && python3 "$DIR/apply_n5g_patch.py" && chmod +x "$DIR"/*.sh "$DIR"/*.py && systemctl restart network5g-panel && echo "Sincronizat." ;;
    08|8) echo "https://${DOM}:2096/api/app/sync" ;;
    09|9) python3 "$DIR/apply_n5g_patch.py" && systemctl restart network5g-panel && echo "Actualizat cu succes!" ;;
    0|00) break ;;
  esac
  read -rp "Enter pentru continuare..." _
done
