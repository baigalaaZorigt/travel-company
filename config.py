# Нууц файлаас (.env) тохиргоо уншиж, Supabase-тэй ярих нийтлэг хэсэг

import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).parent


def load_env(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


env = load_env(BASE_DIR / ".env")
SUPABASE_URL = env.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = env.get("SUPABASE_ANON_KEY", "")      # Нийтийн хуудсанд (зөвхөн унших)
SUPABASE_SECRET_KEY = env.get("SUPABASE_SECRET_KEY", "")  # Админ хэсэгт (бүх эрхтэй)
OPENAI_API_KEY = env.get("OPENAI_API_KEY", "")

missing = [k for k, v in {
    "SUPABASE_URL": SUPABASE_URL, "SUPABASE_ANON_KEY": SUPABASE_ANON_KEY,
    "SUPABASE_SECRET_KEY": SUPABASE_SECRET_KEY, "OPENAI_API_KEY": OPENAI_API_KEY,
}.items() if not v]
if missing:
    raise SystemExit(".env файлд дараах утга бөглөгдөөгүй байна: " + ", ".join(missing))


def supabase(method, path, body=None, secret=False, prefer=None):
    """Supabase-ийн REST API руу хүсэлт илгээнэ. secret=True бол админы түлхүүр ашиглана."""
    headers = {"apikey": SUPABASE_SECRET_KEY if secret else SUPABASE_ANON_KEY}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if prefer:
        headers["Prefer"] = prefer
    request = urllib.request.Request(f"{SUPABASE_URL}/rest/v1/{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=15) as response:
        raw = response.read()
        return json.loads(raw) if raw else None
