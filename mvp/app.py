import hashlib, hmac, json, os, re, secrets, sqlite3, sys, urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LANDING_DIR = BASE_DIR / "landing"
DB_PATH = BASE_DIR / "waitlist.db"
ROOT = BASE_DIR.parent.parent
sys.path.insert(0, str(ROOT))

try:
    from gateway.router import ask_llm as _local_ask_llm
except ImportError:
    _local_ask_llm = None

def get_secret(name, default=""):
    cred_dir = os.environ.get("CREDENTIALS_DIRECTORY", "").strip()
    for p in ([Path(cred_dir) / "cm_secrets.json"] if cred_dir else []) + [BASE_DIR / "secrets.json"]:
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if data.get(name):
                    return str(data[name]).strip()
            except Exception:
                pass
    val = os.environ.get(name, "").strip()
    if val:
        return val
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return default

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE IF NOT EXISTS waitlist (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL, intent TEXT NOT NULL, created_at TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, note TEXT, uses_left INTEGER DEFAULT 1, created_at TEXT NOT NULL)")
    conn.commit()
    conn.close()

def notify_telegram(text):
    token, chat_id = get_secret("TELEGRAM_BOT_TOKEN"), get_secret("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    try:
        url = f"https://telegram.org{token}/sendMessage"
        payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=4)
    except Exception:
        pass

def call_coach_llm(msg, system_prompt):
    if _local_ask_llm is not None:
        return _local_ask_llm(msg, system=system_prompt, role="hands", max_tok=400)
    api_key = get_secret("OPENAI_API_KEY") or get_secret("OPENROUTER_API_KEY")
    is_or = bool(get_secret("OPENROUTER_API_KEY") and not get_secret("OPENAI_API_KEY"))
    base_url = "https://openrouter.ai" if is_or else "https://openai.com"
    model = get_secret("COACH_MODEL", "gpt-4o-mini")
    if not api_key:
        return "Momentum Sprint (Offline Mode): Break your task into one 15-minute distraction-free block now. Log completion to advance your baseline."
    payload = json.dumps({"model": model, "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": msg}], "max_tokens": 400}).encode("utf-8")
    req = urllib.request.Request(base_url, data=payload, headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]

L, G = chr(60), chr(62)
def el(tag, body="", attrs=""):
    a = (" " + attrs) if attrs else ""
    return f"{L}{tag}{a}{G}{body}{L}/{tag}{G}"

BANNED_RE = re.compile(r"\b(diagnos(is|e|ing)|prescri(be|ption)|cure|treat(ment|ing)?|therap(y|ist)|medication|antidepressant|clinical|disorder|psychiatr(y|ist))\b", re.IGNORECASE)
SAFE_FALLBACK = "As a non-clinical wellness and habit optimization tool, I focus strictly on behavioral momentum and productivity routines. For medical or mental health concerns, please consult a licensed professional."
SYSTEM_COACH = "You are Cognitive Momentum AI, a non-clinical productivity and habit integration coach. Help the user build small daily habits using Momentum Score M = (M_old * 0.8) + (Today * 0.2). STRICT COMPLIANCE RULE: Never use medical words (diagnosis, prescription, cure, treatment, therapy, medication, clinical). Keep advice actionable, concise (under 140 words), and focused on behavioral execution."

def filter_output(text):
    return (SAFE_FALLBACK, True) if BANNED_RE.search(text) else (text, False)

def build_html():
    css = "body{font-family:system-ui,sans-serif;background:#0b0f19;color:#e5e7eb;max-width:760px;margin:24px auto;padding:16px}.card{background:#111827;border:1px solid #1f2937;border-radius:10px;padding:18px;margin-bottom:16px}h1,h2{color:#60a5fa;margin-top:0}button{background:#2563eb;color:#fff;border:none;padding:10px 16px;border-radius:6px;cursor:pointer;font-size:14px}button.sec{background:#374151;margin-left:8px}select,textarea{width:100%;background:#1f2937;color:#f9fafb;border:1px solid #374151;border-radius:6px;padding:10px;margin:6px 0 12px;box-sizing:border-box;font-size:16px}.alert{background:#7f1d1d;border:1px solid #ef4444;padding:14px;border-radius:8px}.badge{display:inline-block;background:#065f46;color:#6ee7b7;padding:3px 8px;border-radius:4px;font-size:12px}.top-nav{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}.back-link{color:#9ca3af;text-decoration:none;font-size:14px}"
    js = 'const questions=["1. Little interest or pleasure in doing regular tasks","2. Feeling down, heavy, or discouraged","3. Trouble falling or staying asleep, or sleeping too much","4. Feeling tired or having very little energy","5. Poor appetite or overeating under stress","6. Feeling bad about yourself or letting yourself down","7. Trouble concentrating on reading or work","8. Moving or speaking noticeably slowly, or restless agitation","9. Thoughts that you would be better off not here or hurting yourself"];const qsDiv=document.getElementById("qs");for(let i=0;i<questions.length;i++){const lbl=document.createElement("div");lbl.style.fontSize="13px";lbl.style.marginTop="8px";lbl.textContent=questions[i];const sel=document.createElement("select");sel.id="q"+i;const opts=["0 - Not at all","1 - Several days","2 - More than half the days","3 - Nearly every day"];for(let v=0;v<opts.length;v++){const o=document.createElement("option");o.value=v;o.textContent=opts[v];sel.appendChild(o);}qsDiv.appendChild(lbl);qsDiv.appendChild(sel);}let momentum=50.0,lastAnswer="";function evalBaseline(){let total=0,q9=parseInt(document.getElementById("q8").value);for(let i=0;i<9;i++)total+=parseInt(document.getElementById("q"+i).value);document.getElementById("gateCard").style.display="none";if(total>=15||q9>=1){document.getElementById("scVal").textContent=total;document.getElementById("stopCard").style.display="block";}else{document.getElementById("coachCard").style.display="block";}}async function askCoach(){const msg=document.getElementById("usrMsg").value.trim();if(!msg)return;const rep=document.getElementById("reply");rep.style.display="block";rep.textContent="Calculating Momentum Sprint...";const r=await fetch("/coach",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:msg,momentum,invite:activeInvite})});const d=await r.json();momentum=d.momentum;lastAnswer=d.reply;document.getElementById("mScore").textContent="Momentum: "+momentum.toFixed(1);rep.textContent=d.reply+(d.filtered?"\\n\\n[Compliance Filter Active]":"");}window.addEventListener("DOMContentLoaded",()=>{const p=new URLSearchParams(window.location.search).get("code");if(p){document.getElementById("invCode").value=p.toUpperCase();checkInvite();}});let activeInvite="";async function checkInvite(){const c=document.getElementById("invCode").value.trim().toUpperCase();if(!c)return;const r=await fetch("/verify_invite",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code:c})});const d=await r.json();if(d.ok){activeInvite=c;document.getElementById("invCard").style.display="none";document.getElementById("gateCard").style.display="block";}else{document.getElementById("invErr").textContent=d.error||"Invalid or expired invite code.";}}window.addEventListener("DOMContentLoaded",()=>{const p=new URLSearchParams(window.location.search).get("code");if(p){document.getElementById("invCode").value=p.toUpperCase();checkInvite();}});function copyAudit(){if(!lastAnswer)return alert("Ask the coach first.");navigator.clipboard.writeText("Please fact-check this non-clinical habit coaching advice:\\n\\n"+lastAnswer);alert("Verification prompt copied!");}'
    nav = el("div", el("a", "&larr; Back to Overview", "href='/' class='back-link'"), "class='top-nav'")
    inv_card = el("div", el("h2", "Access Gate: Enter Sprint Invite Code") + el("p", "Enter the invite code received after enrollment to unlock your 7-day Momentum Sprint.", "style='font-size:13px;color:#9ca3af'") + f"{L}input id='invCode' type='text' placeholder='CM-XXXX-XXXX' style='width:100%;background:#1f2937;color:#f9fafb;border:1px solid #374151;border-radius:6px;padding:10px;margin:6px 0 12px;box-sizing:border-box;font-size:16px;text-transform:uppercase'{G}" + el("button", "Unlock Sprint", "onclick='checkInvite()'") + el("div", "", "id='invErr' style='color:#f87171;font-size:13px;margin-top:8px'"), "class='card' id='invCard'")
    gate = el("div", el("h2", "Step 1: Focus Baseline Calibration (PHQ-9 Safety Gate)") + el("p", "Over the last 2 weeks, how often have you experienced low energy, lack of focus, or overwhelm?", "style='font-size:13px;color:#9ca3af'") + el("div", "", "id='qs'") + el("button", "Complete Calibration", "onclick='evalBaseline()'"), "class='card' id='gateCard' style='display:none'")
    stop = el("div", el("div", el("h2", "Coaching Paused — Professional Support Recommended") + el("p", "Your baseline score (" + el("b", "", "id='scVal'") + "/27) exceeds our non-clinical wellness threshold (15+).") + el("p", "Per our Safety Protocol, AI coaching is paused. Please connect with a licensed specialist or emergency services.") + el("button", "Save / Print PDF Safety Report", "onclick='window.print()'"), "class='alert'"), "class='card' id='stopCard' style='display:none'")
    coach = el("div", el("h2", "AI Habit & Momentum Coach " + el("span", "Momentum: 50.0", "class='badge' id='mScore'")) + el("textarea", "", "id='usrMsg' rows='3' placeholder='Describe one habit or focus block you want to build today...'") + el("button", "Get Momentum Sprint", "onclick='askCoach()'") + el("button", "Verify in ChatGPT / Claude", "class='sec' onclick='copyAudit()'") + el("div", "", "id='reply' style='white-space:pre-wrap;margin-top:14px;padding:12px;background:#0f172a;border-radius:6px;display:none'"), "class='card' id='coachCard' style='display:none'")
    body = nav + el("h1", "Cognitive Momentum AI " + el("span", "Wellness & Productivity MVP", "class='badge'")) + inv_card + gate + stop + coach + el("script", js)
    head = el("head", f"{L}meta charset='utf-8'{G}{L}meta name='viewport' content='width=device-width,initial-scale=1'{G}" + el("title", "Cognitive Momentum AI — MVP") + el("style", css))
    return f"{L}!doctype html{G}" + el("html", head + el("body", body), "lang='en'")

class MVPHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json(self, code, obj):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode("utf-8"))
    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/", "/index.html") and (LANDING_DIR / "index.html").exists():
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write((LANDING_DIR / "index.html").read_bytes())
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(build_html().encode("utf-8"))
    def do_POST(self):
        raw_body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8", errors="ignore")
        if self.path == "/waitlist":
            data = json.loads(raw_body)
            email, intent = str(data.get("email", "")).strip()[:160], str(data.get("intent", "")).strip()[:300]
            if not email or "@" not in email or not intent:
                return self.send_json(400, {"ok": False})
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO waitlist (email, intent, created_at) VALUES (?, ?, ?)", (email, intent, datetime.now(timezone.utc).isoformat()))
            conn.commit()
            conn.close()
            notify_telegram(f"[Cognitive Momentum Waitlist]\nEmail: {email}\nGoal: {intent}")
            return self.send_json(200, {"ok": True})
        if self.path == "/webhook/payment":
            wh_secret = get_secret("PAYMENT_WEBHOOK_SECRET")
            sig = self.headers.get("X-Signature", "") or self.headers.get("X-Whop-Signature", "")
            if wh_secret:
                expected = hmac.new(wh_secret.encode("utf-8"), raw_body.encode("utf-8"), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, sig.strip()):
                    return self.send_json(401, {"ok": False, "error": "Invalid signature"})
            data = json.loads(raw_body) if raw_body else {}
            buyer = str(data.get("email") or data.get("data", {}).get("email") or "client").strip()[:120]
            code = f"CM-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO invites (code, note, uses_left, created_at) VALUES (?, ?, ?, ?)", (code, f"Auto-paid: {buyer}", 100, datetime.now(timezone.utc).isoformat()))
            conn.commit()
            conn.close()
            notify_telegram(f"💰 [AUTO-SALE] {buyer}\nКод {code} активовано автоматично.")
            return self.send_json(200, {"ok": True, "code": code, "magic_link": f"/app?code={code}"})
        if self.path == "/verify_invite":
            data = json.loads(raw_body)
            code = str(data.get("code", "")).strip().upper()
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT uses_left FROM invites WHERE code = ?", (code,)).fetchone()
            conn.close()
            if not row or row[0] <= 0:
                return self.send_json(403, {"ok": False, "error": "Invalid or used invite code."})
            return self.send_json(200, {"ok": True})
        if self.path == "/coach":
            data = json.loads(raw_body)
            code = str(data.get("invite", "")).strip().upper()
            conn = sqlite3.connect(DB_PATH)
            row = conn.execute("SELECT uses_left FROM invites WHERE code = ?", (code,)).fetchone()
            conn.close()
            if not row or row[0] <= 0:
                return self.send_json(403, {"reply": "Access denied: valid invite code required.", "momentum": 50.0, "filtered": True})
            m_new = round((float(data.get("momentum", 50.0)) * 0.8) + 20.0, 1)
            clean, filtered = filter_output(call_coach_llm(data.get("message", ""), SYSTEM_COACH))
            return self.send_json(200, {"reply": clean, "momentum": m_new, "filtered": filtered})

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8766))
    print(f"MVP_STARTED_PORT_{port}")
    ThreadingHTTPServer(("0.0.0.0", port), MVPHandler).serve_forever()
