# SSH Plus Manager RO (Ubuntu 18.04 / 20.04 / 22.04 / 24.04 / 26.04)

Panou complet de administrare tunel **SSH / SSL / WebSocket + Xray-core (VLESS, VMess, Trojan)** în limba română, compatibil cu **Oracle Cloud (ARM64)**, **x86_64** și **Python 3.12+**.

---

## Funcționalități incluse
- **Port 443 (`stunnel4` + `dispatcher.py`):** Terminare SSL/TLS + SNI cu certificat Let's Encrypt, reînnoire automată și rutare inteligentă fără conflict între SSH și Xray (VLESS, VMess, Trojan).
- **Port 80 (`wsproxy.py`):** Proxy WebSocket partajat (SSH + Xray WS) compatibil Cloudflare (Proxied / CDN) și **orice tip de payload HTTP / WebSocket**.
- **Port 7300 (`badvpn-udpgw` — Meniu 17):** Suport UDP pentru apeluri și jocuri, cu indicator live activ/inactiv.
- **Meniu Principal (`menu`):**
  - Interfață adaptivă în română (mod mobil pe 1 coloană și mod desktop/tabletă pe 2 coloane: `01–12` stânga, `13–24` dreapta) cu indicatori live (`●`).
  - Bara de sus adună automat utilizatorii **SSH + V2Ray/Xray** la *Conectați*, *Expirați* și *Total*.
  - Monitorizare live trafic GB/MB fără pâlpâire, IP-uri conectate + viteză live DL/UL per user și Auto-Limiter.
- **Meniu 15 — Copie de siguranță & Restaurare (`userbackup`):**
  - Backup complet (**SSH + parole + date expirare + V2Ray/Xray + domenii**) într-o arhivă `.tar.gz`.
  - **Backup automat zilnic** programabil prin `cron` (oră/minut personalizabil) cu ștergere automată a copiilor vechi.
  - **Descărcare, Încărcare (Upload) și Restaurare completă** la stadiul din orice arhivă salvată.
- **Meniu 16 — Setări Server (`serversettings`):**
  - Administrare parolă root, dată/oră/fus orar, aspect tastatură, nume server, confidențialitate jurnale și interval auto-refresh.
  - **Submeniul 07 (Restart Servicii & Reboot Sistem):** Repornire instantă sau **programare zilnică automată** (restart servicii / reboot sistem) cu afișarea live a programărilor active.
- **Meniu 20 — TCP BBR:** Activare/dezactivare rapidă a algoritmului Google BBR (`fq` + `bbr`) pentru viteză maximă și latență redusă pe rețele mobile 4G/5G.
- **Meniu 21 — Gestionare Domenii SSL (`domainmanager`):** Adăugare, vizualizare și reînnoire certificate Let's Encrypt pentru mai multe domenii SNI/CDN pe același server.
- **Meniu 22 — AdBlock DNS (`adblockdns` + `adblock_proxy.py`):** Filtru DNS integrat pentru blocarea reclamelor și a domeniilor de tracking direct la nivel de tunel.
- **Meniu 23 — V2Ray / Xray Manager (`v2raymanager` + `xray_guard.py`):**
  - Suport complet **VLESS, VMess și Trojan** partajat pe porturile **80** și **443**, plus posibilitatea de a adăuga **porturi suplimentare** (cu sau fără TLS).
  - Selecție tip transport (`ws`, `httpupgrade`, `tcp`, `http`, `grpc`) și uTLS Fingerprint (`chrome`, `firefox`, `safari`, `ios`, `android`, `random`).
  - Card client cu **cod QR mare tactil** (atingere pe QR sau pe butonul **Copy** pentru copiere instantă în clipboard).
  - **Monitorizare live:** Status Online/Offline, IP-uri conectate, limită dispozitive simultane, trafic consumat (DL/UL) și blocare automată la expirare.

---

## 1. Instalare pe un server nou (de la zero)
Rulează această comandă în terminal (funcționează direct atât de pe contul `ubuntu`, cât și de pe `root`):

```
curl -fsSL https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/install-sshplus-ro.sh -o /tmp/install.sh && sudo bash /tmp/install.sh
```

## 2. Actualizare pe un server existent (păstrează utilizatorii, Xray și SSL-ul)
Actualizează orice versiune anterioară de SSHPlus (indiferent de limbă) fără să se blocheze la domeniul/SSL:

```
curl -fsSL https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/update.sh -o /tmp/update.sh && sudo bash /tmp/update.sh
```

### Comenzi directe pentru ediția Emerald Matrix (`network5G+`) 
Instalare nouă: 
```bash
curl -fsSL https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/install-emerald.sh -o /tmp/install-emerald.sh && sudo bash /tmp/install-emerald.sh
```
Actualizare peste o instalare existentă: 
```bash
curl -fsSL https://raw.githubusercontent.com/network5gplus/sshplus-manager-ro/main/update-emerald.sh -o /tmp/update-emerald.sh && sudo bash /tmp/update-emerald.sh
```
---

### 3. Configurare Payload (SSH WebSocket / SSL)
Serverul **acceptă orice payload HTTP / WebSocket** (Direct, Proxy, CDN / Cloudflare, SNI custom etc.) pe porturile **80** și **443**.

Exemplu orientativ de payload universal (înlocuiește `<DOMENIU_VPS>` și `<SNI>` cu datele tale):

```text
GET / HTTP/1.1[crlf]Host: <DOMENIU_VPS>[crlf]X-Online-Host: <SNI>[crlf]X-Forward-Host: <SNI>[crlf]User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36[crlf]Upgrade: websocket[crlf]Connection: Upgrade[crlf][crlf]
```
