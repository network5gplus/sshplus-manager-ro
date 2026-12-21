import sqlite3
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

DB = "/opt/network5g-panel/panel.db"
HTML = """<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clienti & Operatori</title><style>body{background:#050c09;color:#daf2e8;font-family:system-ui;padding:16px}
.c{max-width:520px;margin:auto;background:#0b1712;border:1px solid #1e3d2f;border-radius:14px;padding:14px}
button{background:#10b981;color:#04110b;border:0;border-radius:8px;padding:6px 10px;font-weight:700;margin:2px}
.d{background:#ef4444;color:#fff}input{background:#07110d;color:#daf2e8;border:1px solid #264d3b;border-radius:8px;padding:6px}</style></head>
<body><div class="c"><h3>Clienti & Operatori platiti</h3><div id="L"></div><a href="/" style="color:#10b981">Inapoi</a></div><script>
const H=()=>{const t=localStorage.getItem("n5g_tok")||"";return t?{"Authorization":"Bearer "+t,"X-Admin-Token":t,"X-Token":t,"Content-Type":"application/json"}:{"Content-Type":"application/json"}};
async function ld(){const r=await fetch("/admin/api/users-ops",{headers:H()});const j=await r.json();const L=document.getElementById("L");L.innerHTML="";
j.users.forEach(u=>{const d=document.createElement("div");d.style.cssText="border-top:1px solid #1e3d2f;padding:8px 0";
d.innerHTML=`<b>${u.username}</b> (${u.days_left}z, ${u.active_devices}/${u.max_devices}) <input id="o_${u.username}" value="${u.ops}" placeholder="aldi_de,blau_de">
<button onclick="sv('${u.username}')">Salveaza op</button><button class="d" onclick="dl('${u.username}')">Sterge</button>`;L.append(d);});}
async function sv(u){await fetch("/admin/api/users/"+encodeURIComponent(u)+"/ops",{method:"POST",headers:H(),body:JSON.stringify({ops:document.getElementById("o_"+u).value})});ld();}
async function dl(u){await fetch("/admin/api/users/"+encodeURIComponent(u),{method:"DELETE",headers:H()});ld();}
ld();</script></body></html>"""

class OpsIn(BaseModel):
    ops: str = ""

def make_router(req_adm):
    with sqlite3.connect(DB) as c:
        c.execute("CREATE TABLE IF NOT EXISTS user_ops (username TEXT PRIMARY KEY, ops TEXT)")
    r = APIRouter()
    @r.get("/clients", response_class=HTMLResponse)
    def page(): return HTML
    @r.get("/admin/api/users-ops", dependencies=[Depends(req_adm)])
    def lst():
        with sqlite3.connect(DB) as c:
            c.row_factory = sqlite3.Row
            mp = {x["username"]: x["ops"] for x in c.execute("SELECT username,ops FROM user_ops")}
            out = [{"username": u["username"], "max_devices": u["max_devices"],
                    "active_devices": c.execute("SELECT COUNT(*) FROM user_devices WHERE username=?", (u["username"],)).fetchone()[0],
                    "days_left": 999 if u["expires_at"] == 0 else 30, "ops": mp.get(u["username"], "")}
                   for u in c.execute("SELECT username,max_devices,expires_at FROM users")]
        return {"users": out}
    @r.post("/admin/api/users/{u}/ops", dependencies=[Depends(req_adm)])
    def set_ops(u: str, b: OpsIn):
        with sqlite3.connect(DB) as c:
            c.execute("INSERT OR REPLACE INTO user_ops VALUES (?,?)", (u, b.ops.strip()))
        return {"ok": True}
    @r.delete("/admin/api/users/{u}", dependencies=[Depends(req_adm)])
    def del_u(u: str):
        with sqlite3.connect(DB) as c:
            c.execute("DELETE FROM users WHERE username=?", (u,))
            c.execute("DELETE FROM user_devices WHERE username=?", (u,))
            c.execute("DELETE FROM user_ops WHERE username=?", (u,))
        return {"ok": True}
    return r
