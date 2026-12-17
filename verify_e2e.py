import urllib.request
import sys

def check_url(url, required_markers):
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            code = resp.getcode()
            body = resp.read().decode("utf-8", errors="ignore")
            if code != 200:
                return False, f"HTTP {code}"
            missing = [m for m in required_markers if m not in body]
            if missing:
                return False, f"Missing markers: {missing}"
            return True, "OK"
    except Exception as exc:
        return False, str(exc)

def main():
    checks = [
        ("http://127.0.0.1:8767", ["Cognitive Momentum", "Safety Gate Membrane", "Non-Clinical Notice", "waitlist-form"]),
        ("http://127.0.0.1:8766", ["Cognitive Momentum AI", "PHQ-9 Safety Gate"])
    ]
    all_ok = True
    for url, markers in checks:
        ok, msg = check_url(url, markers)
        print(f"[VERIFY] {url} -> {msg}")
        if not ok:
            all_ok = False
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
