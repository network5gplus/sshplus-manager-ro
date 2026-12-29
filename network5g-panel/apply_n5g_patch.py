#!/usr/bin/env python3
import re, shutil
from datetime import datetime
from pathlib import Path

BASE = Path("/opt/network5g-panel")
BKP_DIR = Path("/root/n5g_safe_backup")
BKP_DIR.mkdir(parents=True, exist_ok=True)
TS = datetime.now().strftime("%Y-%m-%d_%H%M%S")

for fn in ["panel.db", "universal_routes.py", "universal.html", "menu_n5g.sh"]:
    src = BASE / fn
    if src.exists():
        shutil.copy2(src, BKP_DIR / f"{fn}.bak.{TS}")

upd_sh = Path("/root/update.sh")
if upd_sh.exists():
    shutil.copy2(upd_sh, BKP_DIR / f"update.sh.bak.{TS}")

routes_file = BASE / "universal_routes.py"
rc = routes_file.read_text(encoding="utf-8")

helper_code = '''
import math as _math
from datetime import datetime as _dt

def _calc_validity(u: dict, now_ts: int = None) -> tuple:
    if now_ts is None: now_ts = int(time.time())
    c_at = int(u.get("created_at") or now_ts)
    u_at = int(u.get("updated_at") or c_at)
    raw_days = int(u.get("days") or 0)
    init_days = int(u.get("initial_days") or raw_days or 30)
    exp_at = u.get("expires_at")
    exp_at = (c_at + raw_days * 86400) if exp_at is None else int(exp_at)
    rem_sec = exp_at - now_ts
    days_left = max(0, _math.ceil(rem_sec / 86400)) if rem_sec > 0 else 0
    return days_left, init_days, exp_at, c_at, u_at

def _fmt_dt(ts: int) -> str:
    return _dt.fromtimestamp(int(ts)).strftime("%d.%m.%Y %H:%M") if ts else "—"
'''

if "_calc_validity" not in rc:
    rc = rc.replace("import threading", helper_code + "\nimport threading", 1)

if "active_ops = []" not in rc:
    rc = rc.replace("is_on = False\n            dev_count = 0\n            delta_bytes = 0", "is_on = False\n            dev_count = 0\n            delta_bytes = 0\n            active_ops = []", 1)
    rc = rc.replace('if xs["online"]:\n                        is_on = True\n                        dev_count += xs["count"]', 'if xs["online"]:\n                        is_on = True\n                        dev_count += xs["count"]\n                        if oid not in active_ops: active_ops.append(oid)', 1)
    rc = rc.replace('if sc > 0:\n                        is_on = True\n                        dev_count += sc', 'if sc > 0:\n                        is_on = True\n                        dev_count += sc\n                        if oid not in active_ops: active_ops.append(oid)', 1)
    rc = rc.replace('"traffic_gb": stored_gb\n            }', '"traffic_gb": stored_gb,\n                "active_ops": active_ops\n            }', 1)

old_state = '''        for u in raw_usrs:
            m = metrics.get(u.get("name", ""), {})
            u["online"] = bool(m.get("online", False))
            u["active_devices"] = int(m.get("active_devices", 0))
            u["traffic_gb"] = float(m.get("traffic_gb", u.get("traffic_gb", 0.0)))
            usrs.append(u)'''
new_state = '''        now_ts = int(time.time())
        for u in raw_usrs:
            m = metrics.get(u.get("name", ""), {})
            d_left, init_d, exp_at, c_at, u_at = _calc_validity(u, now_ts)
            if u.get("expires_at") is None or u.get("initial_days") is None:
                u["expires_at"], u["initial_days"], u["created_at"], u["updated_at"] = exp_at, init_d, c_at, u_at
                with db() as c_upd: c_upd.execute("REPLACE INTO uni_users VALUES (?,?)", (u["id"], json.dumps(u, ensure_ascii=False)))
            u["days"], u["initial_days"], u["created_str"], u["updated_str"] = d_left, init_d, _fmt_dt(c_at), _fmt_dt(u_at)
            u["online"] = bool(m.get("online", False))
            u["active_devices"] = int(m.get("active_devices", 0))
            u["active_ops"] = list(m.get("active_ops") or [])
            u["traffic_gb"] = float(m.get("traffic_gb", u.get("traffic_gb", 0.0)))
            usrs.append(u)'''
if 'u["created_str"]' not in rc:
    rc = rc.replace(old_state, new_state, 1)

old_save = '''            usr = {
                "id": uid,
                "name": str(d.get("name") or "").strip(),
                "password": str(d.get("password") or prev.get("password") or ""),
                "phone": str(d.get("phone") or "").strip(),
                "limit": int(d.get("limit") or 2),
                "days": int(d.get("days") or 30),
                "operators": list(d.get("operators") or []),
                "enabled": bool(prev.get("enabled", True)),
                "traffic_gb": float(prev.get("traffic_gb", 0.0)),
                "created_at": int(prev.get("created_at") or time.time()),
            }'''
new_save = '''            now_ts = int(time.time())
            new_days = int(d.get("days") if d.get("days") is not None else 30)
            c_at = int(prev.get("created_at") or now_ts)
            old_rem, old_init, old_exp, _, _ = _calc_validity(prev, now_ts) if prev else (new_days, new_days, now_ts + new_days * 86400, now_ts, now_ts)
            exp_at = (now_ts + new_days * 86400) if (not prev or new_days != old_rem) else old_exp
            init_d = (new_days if not prev else max(old_init, new_days)) if (not prev or new_days != old_rem) else old_init
            usr = {
                "id": uid, "name": str(d.get("name") or "").strip(),
                "password": str(d.get("password") or prev.get("password") or ""),
                "phone": str(d.get("phone") or "").strip(), "limit": int(d.get("limit") or 2),
                "days": new_days, "initial_days": init_d, "expires_at": exp_at,
                "operators": list(d.get("operators") or []), "enabled": bool(prev.get("enabled", True)),
                "traffic_gb": float(prev.get("traffic_gb", 0.0)), "created_at": c_at, "updated_at": now_ts,
            }'''
if '"expires_at": exp_at' not in rc:
    rc = rc.replace(old_save, new_save, 1)

old_bonus = '''                        u["days"] = int(u.get("days") or 0) + bonus_days
                        c.execute("REPLACE INTO uni_users VALUES (?,?)", (row["id"], json.dumps(u, ensure_ascii=False)))'''
new_bonus = '''                        now_ts = int(time.time())
                        d_left, init_d, exp_at, _, _ = _calc_validity(u, now_ts)
                        u["expires_at"] = max(now_ts, exp_at) + (bonus_days * 86400)
                        u["days"], u["initial_days"], u["updated_at"] = d_left + bonus_days, init_d + bonus_days, now_ts
                        c.execute("REPLACE INTO uni_users VALUES (?,?)", (row["id"], json.dumps(u, ensure_ascii=False)))'''
if 'u["expires_at"] = max' not in rc:
    rc = rc.replace(old_bonus, new_bonus, 1)

rc = rc.replace('"days_left": usr.get("days", 30)', '"days_left": _calc_validity(usr)[0]')
rc = rc.replace('d_left = int(usr.get("days") or 0)', 'd_left = _calc_validity(usr)[0]')
routes_file.write_text(rc, encoding="utf-8")

html_file = BASE / "universal.html"
hc = html_file.read_text(encoding="utf-8")

custom_css = '''<style id="n5g-table-enhancements">
.n5g-dd-box{background:rgba(4,14,24,.6);border:1px solid rgba(0,229,255,.24);border-radius:8px;padding:4px 7px;min-width:155px;max-width:210px}
.n5g-dd-head{display:flex;align-items:center;justify-content:space-between;gap:6px;cursor:pointer;user-select:none}
.n5g-dd-arrow{font-size:10px;color:#22d3ee;background:rgba(0,229,255,.12);border:1px solid rgba(0,229,255,.28);border-radius:5px;padding:2px 6px;flex-shrink:0}
.n5g-dd-body{display:none;flex-direction:column;gap:4px;margin-top:5px;padding-top:5px;border-top:1px solid rgba(148,163,184,.16);max-height:110px;overflow-y:auto}
.n5g-dd-box.open .n5g-dd-body{display:flex}
.n5g-dd-box.open .n5g-dd-arrow{background:rgba(0,229,255,.28)}
.n5g-dd-body::-webkit-scrollbar{width:4px}
.n5g-dd-body::-webkit-scrollbar-thumb{background:rgba(0,229,255,.45);border-radius:4px}
.n5g-dd-box .bdg{display:flex!important;align-items:center!important;gap:6px!important;margin:0!important;padding:3px 6px!important;font-size:11px!important;white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis}
.op-dot-on{width:8px;height:8px;border-radius:50%;background:#00e676;flex-shrink:0;animation:n5gPulseOp 1.5s infinite}
.op-dot-off{width:7px;height:7px;border-radius:50%;background:#475569;flex-shrink:0}
.op-bdg-active{border-color:rgba(0,230,118,.65)!important;background:rgba(0,230,118,.12)!important}
.u-meta-line{display:block;font-size:11px;color:#cbd5e1;line-height:1.4;white-space:nowrap}
.u-val-pill{display:inline-block;padding:4px 8px;border-radius:7px;font-size:11.5px;font-weight:700;background:rgba(0,229,255,.12);color:#22d3ee;border:1px solid rgba(0,229,255,.28);white-space:nowrap}

#uBody tr td, table th { text-align: center !important; vertical-align: middle !important; }
#uBody .n5g-dd-box { margin: 0 auto !important; }
#uBody .bar { margin: 4px auto 0 !important; }

@keyframes n5gPulseOp{0%{transform:scale(.95);box-shadow:0 0 0 0 rgba(0,230,118,.8)}70%{transform:scale(1.05);box-shadow:0 0 0 6px rgba(0,230,118,0)}100%{transform:scale(.95);box-shadow:0 0 0 0 rgba(0,230,118,0)}}
</style>'''

hc = re.sub(r'<style id="n5g-table-enhancements">.*?</style>', '', hc, flags=re.S)
hc = hc.replace("</head>", custom_css + "\n</head>", 1)

# Actualizeaza capul de tabel (thead)
hc = re.sub(
    r'<th>Client\s*/\s*Telefon</th>\s*(?:<th>Date\s*Cont</th>\s*)?(?:<th>Valabilitate</th>\s*)?<th>Operatori</th>',
    '<th>Client</th><th>Date Cont</th><th>Valabilitate</th><th>Operatori</th>',
    hc,
    count=1
)

old_ubody_pattern = re.compile(r"(?:window\._n5gOpenDD.*?\n)?uBody\.innerHTML\s*=\s*ST\.users\.map\(u\s*=>\s*\{.*?\}\)\.join\(''\);", re.S)

new_ubody_code = '''window._n5gOpenDD = window._n5gOpenDD || {};
  window.toggleN5gDD = function(key) {
    window._n5gOpenDD[key] = !window._n5gOpenDD[key];
    const el = document.getElementById('dd_' + key);
    if (el) {
      el.classList.toggle('open', !!window._n5gOpenDD[key]);
      const ar = el.querySelector('.n5g-dd-arrow');
      if (ar) ar.textContent = window._n5gOpenDD[key] ? '▲' : '▼';
    }
  };
  uBody.innerHTML = ST.users.map(u => {
    const activeOps = u.active_ops || [];
    const userCfgs = (u.operators || []).map(id => ST.configs.find(c => c.id === id)).filter(Boolean);
    userCfgs.sort((a, b) => (activeOps.includes(b.id) ? 1 : 0) - (activeOps.includes(a.id) ? 1 : 0));
    const renderOpBdg = (c) => {
      const isOpOn = u.online && activeOps.includes(c.id);
      const dot = isOpOn ? '<span class="op-dot-on" title="Conectat"></span>' : '<span class="op-dot-off"></span>';
      return `<span class="bdg ${isOpOn ? 'op-bdg-active' : ''}">${dot}${c.logo?`<img src="${c.logo}">`:''}${c.remark}</span>`;
    };
    let opsHtml = '—';
    if (userCfgs.length === 1) {
      opsHtml = `<div class="n5g-dd-box">${renderOpBdg(userCfgs[0])}</div>`;
    } else if (userCfgs.length > 1) {
      const opKey = 'op_' + u.id;
      const isOpen = !!window._n5gOpenDD[opKey];
      const restHtml = userCfgs.slice(1).map(renderOpBdg).join('');
      opsHtml = `<div id="dd_${opKey}" class="n5g-dd-box ${isOpen?'open':''}">
        <div class="n5g-dd-head" onclick="toggleN5gDD('${opKey}')">
          ${renderOpBdg(userCfgs[0])}
          <span class="n5g-dd-arrow" title="Vezi toți (${userCfgs.length})">${isOpen?'▲':'▼'}</span>
        </div>
        <div class="n5g-dd-body">${restHtml}</div>
      </div>`;
    }
    const ph = (u.phone || '').replace(/[^\\d]/g, '');
    const wa = ph ? `<a class="wa" target="_blank" href="https://wa.me{ph}?text=${encodeURIComponent('Salut ' + u.name + ', accesul network5G+ expira in ' + u.days + ' zile.')}">WA</a>` : '—';
    const dLeft = Number(u.days ?? 0);
    const dInit = Number(u.initial_days ?? dLeft);
    const trGb = Number(u.traffic_gb || 0).toFixed(2);
    const cStr = u.created_str || '—';
    const uStr = u.updated_str || cStr;
    const dtKey = 'dt_' + u.id;
    const dtOpen = !!window._n5gOpenDD[dtKey];
    const dtHtml = `<div id="dd_${dtKey}" class="n5g-dd-box ${dtOpen?'open':''}" style="min-width:148px">
      <div class="n5g-dd-head" onclick="toggleN5gDD('${dtKey}')">
        <span class="u-meta-line">✏️ ${uStr}</span>
        <span class="n5g-dd-arrow">${dtOpen?'▲':'▼'}</span>
      </div>
      <div class="n5g-dd-body">
        <span class="u-meta-line">📅 Creat: ${cStr}</span>
        <span class="u-meta-line">✏️ Modif: ${uStr}</span>
      </div>
    </div>`;
    return `<tr>
      <td><div id="dd_act_${u.id}" class="n5g-dd-box ${window._n5gOpenDD['act_'+u.id]?'open':''}" style="min-width:74px;max-width:86px;padding:4px 5px">
        <div class="n5g-dd-head" onclick="toggleN5gDD('act_${u.id}')">
          <button class="sm" title="Editează" onclick="event.stopPropagation();edUsr('${u.id}')">✎</button>
          <span class="n5g-dd-arrow">${window._n5gOpenDD['act_'+u.id]?'▲':'▼'}</span>
        </div>
        <div class="n5g-dd-body" style="align-items:center">
          <button class="sm" style="width:100%" title="Editează" onclick="edUsr('${u.id}')">✎ Edit</button>
          <button class="sm" style="width:100%" title="Trimite notificare" onclick="selNotifUser('${u.id}','${u.name}')">🔔 Notif</button>
          <button class="sm del" style="width:100%" title="Șterge" onclick="rmUsr('${u.id}')">🗑 Șterge</button>
        </div>
      </div></td>
      <td><label class="sw"><input type="checkbox" ${u.enabled?'checked':''} onchange="tgUsr('${u.id}')"><span class="sl"></span></label></td>
      <td><span class="st ${!u.enabled?'st-dis':(u.online?'st-on':'st-off')}">${!u.enabled?'Disabled':(u.online?'● Online':'Offline')}</span><br><small style="color:#8ea4bc">${Number(u.active_devices||0)} / ${Number(u.limit||2)} disp.</small></td>
      <td><b>${u.name}</b>${u.phone?`<br><small style="color:#8ea4bc">${u.phone}</small>`:''}</td>
      <td>${dtHtml}</td>
      <td><span class="u-val-pill">⏳ ${dLeft} / ${dInit} zile</span></td>
      <td>${opsHtml}</td>
      <td>${trGb} GB <button class="sm" title="Resetează trafic" onclick="rstTr('${u.id}')">↻</button><div class="bar"><i style="width:${Math.min(100,Number(u.traffic_gb||0)*2)}%"></i></div></td>
      <td>${wa}</td>
    </tr>`;
  }).join('');'''

if old_ubody_pattern.search(hc):
    hc = old_ubody_pattern.sub(lambda m: new_ubody_code, hc, count=1)
    html_file.write_text(hc, encoding="utf-8")
    print("PATCH APLICAT CU SUCCES!")
else:
    print("ATENTIE: Nu s-a gasit blocul uBody.innerHTML")
