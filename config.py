# Тохиргоо уншиж, гадны сервисүүдтэй (Supabase, OpenAI) ярих нийтлэг хэсэг.
#
# Тохиргоог хаанаас уншдаг вэ:
#   - Өөрийн компьютер дээр: .env файлаас
#   - Интернетэд байршуулсан сервер дээр: тухайн платформын "Environment variables" хэсгээс
#     (.env файл GitHub руу ордоггүй тул сервер дээр байхгүй)

import json
import os
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).parent


def load_env(path):
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


_file_env = load_env(BASE_DIR / ".env")


def setting(name):
    """Эхлээд серверийн тохиргооноос, байхгүй бол .env файлаас уншина."""
    return (os.environ.get(name) or _file_env.get(name, "")).strip()


SUPABASE_URL = setting("SUPABASE_URL").rstrip("/")
SUPABASE_ANON_KEY = setting("SUPABASE_ANON_KEY")      # Нийтийн хуудсанд (зөвхөн унших)
SUPABASE_SECRET_KEY = setting("SUPABASE_SECRET_KEY")  # Админ хэсэгт (бүх эрхтэй)
OPENAI_API_KEY = setting("OPENAI_API_KEY")

missing = [k for k, v in {
    "SUPABASE_URL": SUPABASE_URL, "SUPABASE_ANON_KEY": SUPABASE_ANON_KEY,
    "SUPABASE_SECRET_KEY": SUPABASE_SECRET_KEY, "OPENAI_API_KEY": OPENAI_API_KEY,
}.items() if not v]
if missing:
    raise SystemExit("Дараах тохиргоо бөглөгдөөгүй байна (.env эсвэл серверийн Environment variables): "
                     + ", ".join(missing))
if not SUPABASE_URL.startswith("https://"):
    raise SystemExit("SUPABASE_URL нь https:// гэж эхлэх ёстой.")


def open_https(request, timeout):
    """Гадны сервис рүү ЗӨВХӨН https:// хаягаар хүсэлт илгээнэ.
    file:// гэх мэт аюултай хаягийг хориглоно (bandit B310)."""
    if not request.full_url.startswith("https://"):
        raise ValueError("Зөвхөн https:// хаяг зөвшөөрөгдөнө: " + request.full_url[:40])
    # Дээр хаягийн эхлэлийг шалгасан тул аюулгүй
    return urllib.request.urlopen(request, timeout=timeout)  # nosec B310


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
    with open_https(request, timeout=15) as response:
        raw = response.read()
        return json.loads(raw) if raw else None
