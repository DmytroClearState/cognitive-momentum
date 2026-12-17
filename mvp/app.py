import json, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT))
from gateway.router import ask_llm

L, G = chr(60), chr(62)

def el(tag, body="", attrs=""):
    a = (" " + attrs) if attrs else ""
    return f"{L}{tag}{a}{G}{body}{L}/{tag}{G}"

BANNED_RE = re.compile(
    r"\b(diagnos(is|e|ing)|prescri(be|ption)|cure|treat(ment|ing)?|therap(y|ist)|medication|antidepressant|clinical|disorder|psychiatr(y|ist))\b",
    re.IGNORECASE
)
SAFE_FALLBACK = (
    "As a non-clinical wellness and habit optimization tool, I focus strictly on behavioral momentum "
    "and productivity routines. For medical or mental health concerns, please consult a licensed professional."
)

SYSTEM_COACH = (
    "You are Cognitive Momentum AI, a non-clinical productivity and habit integration coach. "
    "Help the user build small daily habits using Momentum Score M = (M_old * 0.8) + (Today * 0.2). "
    "STRICT COMPLIANCE RULE: Never use medical words (diagnosis, prescription, cure, treatment, therapy, medication, clinical). "
    "Keep advice actionable, concise (under 140 words), and focused on behavioral execution."
)

def filter_output(text):
    if BANNED_RE.search(text):
        return SAFE_FALLBACK, True
    return text, False

def build_html():
    css = (
        "body{font-family:system-ui,sans-serif;background:#0b0f19;color:#e5e7eb;max-width:760px;margin:24px auto;padding:16px}"
        ".card{background:#111827;border:1px solid #1f2937;border-radius:10px;padding:18px;margin-bottom:16px}"
        "h1,h2{color:#60a5fa;margin-top:0}"
        "button{background:#2563eb;color:#fff;border:none;padding:10px 16px;border-radius:6px;cursor:pointer;font-size:14px}"
        "button.sec{background:#374151;margin-left:8px}"
        "select,textarea{width:100%;background:#1f2937;color:#f9fafb;border:1px solid #374151;border-radius:6px;padding:10px;margin:6px 0 12px;box-sizing:border-box}"
        ".alert{background:#7f1d1d;border:1px solid #ef4444;padding:14px;border-radius:8px}"
        ".badge{display:inline-block;background:#065f46;color:#6ee7b7;padding:3px 8px;border-radius:4px;font-size:12px}"
    )
    js = (
        "const questions=["
        "'1. Little interest or pleasure in doing regular tasks',"
        "'2. Feeling down, heavy, or discouraged',"
        "'3. Trouble falling or staying asleep, or sleeping too much',"
        "'4. Feeling tired or having very little energy',"
        "'5. Poor appetite or overeating under stress',"
        "'6. Feeling bad about yourself or letting yourself down',"
        "'7. Trouble concentrating on reading or work',"
        "'8. Moving or speaking noticeably slowly, or restless agitation',"
        "'9. Thoughts that you would be better off not here or hurting yourself'"
        "];"
        "const qsDiv=document.getElementById('qs');"
        "questions.forEach((q,i)=>{"
        "const lbl=document.createElement('label');lbl.style.fontSize='13px';lbl.textContent=q;"
        "const sel=document.createElement('select');sel.id='q'+i;"
        "['0 - Not at all','1 - Several days','2 - More than half the days','3 - Nearly every day'].forEach((t,v)=>{"
        "const opt=document.createElement('option');opt.value=v;opt.textContent=t;sel.appendChild(opt);});"
        "qsDiv.appendChild(lbl);qsDiv.appendChild(sel);});"
        "let momentum=50.0,lastAnswer='';"
        "function evalBaseline(){"
        "let total=0,q9=parseInt(document.getElementById('q8').value);"
        "for(let i=0;i<9;i++)total+=parseInt(document.getElementById('q'+i).value);"
        "document.getElementById('gateCard').style.display='none';"
        "if(total>=15||q9>=1){document.getElementById('scVal').textContent=total;document.getElementById('stopCard').style.display='block';}"
        "else{document.getElementById('coachCard').style.display='block';}}"
        "async function askCoach(){"
        "const msg=document.getElementById('usrMsg').value.trim();if(!msg)return;"
        "const rep=document.getElementById('reply');rep.style.display='block';rep.textContent='Calculating Momentum Sprint...';"
        "const r=await fetch('/coach',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:msg,momentum})});"
        "const d=await r.json();momentum=d.momentum;lastAnswer=d.reply;"
        "document.getElementById('mScore').textContent='Momentum: '+momentum.toFixed(1);"
        "rep.textContent=d.reply+(d.filtered?'\n\n[Compliance Filter Active]':'');}"
        "function copyAudit(){"
        "if(!lastAnswer)return alert('Ask the coach first.');"
        "const p='Please fact-check this non-clinical habit coaching advice for accuracy and behavioral science validity:\n\n'+lastAnswer;"
        "navigator.clipboard.writeText(p);alert('Verification prompt copied!');}"
    )
    gate = el("div",
        el("h2", "Step 1: Focus Baseline Calibration (PHQ-9 Safety Gate)") +
        el("p", "Over the last 2 weeks, how often have you experienced low energy, lack of focus, or overwhelm?", "style='font-size:13px;color:#9ca3af'") +
        el("div", "", "id='qs'") +
        el("button", "Complete Calibration", "onclick='evalBaseline()'"),
        "class='card' id='gateCard'"
    )
    stop = el("div",
        el("div",
            el("h2", "Coaching Paused — Professional Support Recommended") +
            el("p", "Your baseline score (" + el("b", "", "id='scVal'") + "/27) exceeds our non-clinical wellness threshold (15+).") +
            el("p", "Per our Safety Protocol, AI coaching is paused. Please connect with a licensed specialist or emergency services.") +
            el("button", "Save / Print PDF Safety Report", "onclick='window.print()'"),
            "class='alert'"
        ),
        "class='card' id='stopCard' style='display:none'"
    )
    coach = el("div",
        el("h2", "AI Habit & Momentum Coach " + el("span", "Momentum: 50.0", "class='badge' id='mScore'")) +
        el("textarea", "", "id='usrMsg' rows='3' placeholder='Describe one habit or focus block you want to build today...'") +
        el("button", "Get Momentum Sprint", "onclick='askCoach()'") +
        el("button", "Verify in ChatGPT / Claude", "class='sec' onclick='copyAudit()'") +
        el("div", "", "id='reply' style='white-space:pre-wrap;margin-top:14px;padding:12px;background:#0f172a;border-radius:6px;display:none'"),
        "class='card' id='coachCard' style='display:none'"
    )
    body = el("h1", "Cognitive Momentum AI " + el("span", "Wellness & Productivity MVP", "class='badge'")) + gate + stop + coach + el("script", js)
    head = el("head", f"{L}meta charset='utf-8'{G}{L}meta name='viewport' content='width=device-width,initial-scale=1'{G}" + el("title", "Cognitive Momentum AI — MVP") + el("style", css))
    return f"{L}!doctype html{G}" + el("html", head + el("body", body), "lang='en'")

class MVPHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(build_html().encode("utf-8"))
    def do_POST(self):
        if self.path == "/coach":
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
            msg = data.get("message", "")
            m_old = float(data.get("momentum", 50.0))
            m_new = round((m_old * 0.8) + (100.0 * 0.2), 1)
            raw = ask_llm(msg, system=SYSTEM_COACH, role="hands", max_tok=400)
            clean, filtered = filter_output(raw)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"reply": clean, "momentum": m_new, "filtered": filtered}).encode("utf-8"))

if __name__ == "__main__":
    print("MVP_STARTED_PORT_8766")
    ThreadingHTTPServer(("0.0.0.0", 8766), MVPHandler).serve_forever()
