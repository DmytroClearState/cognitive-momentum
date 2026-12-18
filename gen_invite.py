import secrets, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "waitlist.db"
count = int(sys.argv[1]) if len(sys.argv) > 1 else 1
uses = int(sys.argv[2]) if len(sys.argv) > 2 else 100
note = sys.argv[3] if len(sys.argv) > 3 else "Auto_Pool"

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA journal_mode=WAL;")
conn.execute("CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, note TEXT, uses_left INTEGER DEFAULT 1, created_at TEXT NOT NULL)")
codes = []
for _ in range(count):
    code = f"CM-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
    conn.execute("INSERT INTO invites (code, note, uses_left, created_at) VALUES (?, ?, ?, ?)", (code, note, uses, datetime.now(timezone.utc).isoformat()))
    codes.append(code)
conn.commit()
conn.close()
print("\n".join(codes))
