import urllib.request
import sys

def check_http(url, required_markers):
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

def check_mobile_viewports():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[MOBILE] Playwright not installed, skipping headless render check.")
        return True

    profiles = [
        ("iPhone_iOS", {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True, "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"}),
        ("Pixel_Android", {"viewport": {"width": 412, "height": 915}, "device_scale_factor": 2.6, "is_mobile": True, "has_touch": True, "user_agent": "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"})
    ]
    targets = [
        ("landing", "http://127.0.0.1:8767"),
        ("mvp", "http://127.0.0.1:8766")
    ]
    all_ok = True
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for dev_name, ctx_args in profiles:
            context = browser.new_context(**ctx_args)
            page = context.new_page()
            for page_name, url in targets:
                page.goto(url, wait_until="networkidle")
                overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                shot_path = f"/tmp/mobile_{dev_name}_{page_name}.png"
                page.screenshot(path=shot_path, full_page=False)
                status = "FAIL (horizontal overflow)" if overflow else f"OK ({shot_path})"
                print(f"[MOBILE] {dev_name} | {page_name} -> {status}")
                if overflow:
                    all_ok = False
            context.close()
        browser.close()
    return all_ok

def main():
    checks = [
        ("http://127.0.0.1:8767", ["Cognitive Momentum", "Safety Gate Membrane", "Non-Clinical Notice", "waitlist-form"]),
        ("http://127.0.0.1:8766", ["Cognitive Momentum AI", "PHQ-9 Safety Gate"])
    ]
    all_ok = True
    for url, markers in checks:
        ok, msg = check_http(url, markers)
        print(f"[VERIFY] {url} -> {msg}")
        if not ok:
            all_ok = False
    if all_ok:
        all_ok = check_mobile_viewports()
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
