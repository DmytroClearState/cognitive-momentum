import urllib.request, sys

BASE = "http://localhost:" + str(8766)

def check(path, markers):
    try:
        with urllib.request.urlopen(BASE + path, timeout=5) as r:
            body = r.read().decode("utf-8", errors="ignore")
            missing = [m for m in markers if m not in body]
            return (r.getcode() == 200 and not missing), ("OK" if not missing else f"Missing: {missing}")
    except Exception as e:
        return False, str(e)

ok1, m1 = check("/", ["Cognitive Momentum", "Safety Gate Membrane", "waitlist-form"])
ok2, m2 = check("/app", ["Cognitive Momentum AI", "PHQ-9 Safety Gate"])
print(f"[VERIFY] /     -> {m1}")
print(f"[VERIFY] /app  -> {m2}")
sys.exit(0 if (ok1 and ok2) else 1)
