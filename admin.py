# =====================================================
# «Админ» хэсэг: нэвтрэх, аялал нэмэх / засах / устгах
# Бүх хуудас /admin-аар эхэлнэ. Нэвтрээгүй бол нэвтрэх хуудас руу шилжүүлнэ.
# =====================================================

import html
import secrets
import time
import urllib.error
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, quote, urlsplit

from config import supabase
from passwords import DUMMY_HASH, verify_password

COOKIE = "tt_admin"
SESSION_SECONDS = 8 * 60 * 60     # 8 цагийн дараа автоматаар гарна
MAX_FAILS = 5                     # Буруу нууц үг 5 удаа оруулбал...
LOCK_SECONDS = 5 * 60             # ...5 минут түр хаана

SESSIONS = {}   # token -> {"user", "csrf", "expires"}
FAILS = {}      # ip -> (тоо, анхны алдааны цаг)


# ---------- Нэвтрэлт ----------

def current_session(handler):
    cookie = SimpleCookie(handler.headers.get("Cookie", ""))
    token = cookie[COOKIE].value if COOKIE in cookie else None
    session = SESSIONS.get(token)
    if session and session["expires"] > time.time():
        return token, session
    SESSIONS.pop(token, None)
    return None, None


def is_locked(ip):
    count, first = FAILS.get(ip, (0, 0))
    if time.time() - first > LOCK_SECONDS:
        FAILS.pop(ip, None)
        return False
    return count >= MAX_FAILS


def record_fail(ip):
    count, first = FAILS.get(ip, (0, time.time()))
    FAILS[ip] = (count + 1, first)


def check_login(username, password):
    try:
        rows = supabase("GET", f"admins?select=password_hash&username=eq.{quote(username)}", secret=True)
    except urllib.error.URLError as error:
        print("Админ шалгах алдаа:", error)
        return False
    stored = rows[0]["password_hash"] if rows else DUMMY_HASH
    ok = verify_password(password, stored)
    return ok and bool(rows)


# ---------- Туслах функцууд ----------

def send(handler, body, status=200, headers=None):
    data = body.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Frame-Options", "DENY")
    for key, value in (headers or {}).items():
        handler.send_header(key, value)
    handler.end_headers()
    handler.wfile.write(data)


def redirect(handler, location, cookie=None):
    handler.send_response(303)
    handler.send_header("Location", location)
    handler.send_header("Cache-Control", "no-store")
    if cookie:
        handler.send_header("Set-Cookie", cookie)
    handler.end_headers()


def read_form(handler):
    try:
        length = max(0, min(int(handler.headers.get("Content-Length") or 0), 20_000))
    except ValueError:
        length = 0
    form = parse_qs(handler.rfile.read(length).decode("utf-8", "replace"))
    return {k: v[0] for k, v in form.items()}


def e(value):
    return html.escape(str(value if value is not None else ""))


def layout(title, body, session=None):
    logout = ""
    if session:
        logout = f"""
        <form method="post" action="/admin/logout" class="inline">
          <input type="hidden" name="csrf" value="{e(session['csrf'])}">
          <span class="who">👤 {e(session['user'])}</span>
          <button class="btn btn-secondary btn-sm" type="submit">Гарах</button>
        </form>"""
    return f"""<!doctype html>
<html lang="mn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{e(title)} · Админ · Tenger Travel</title>
<link rel="icon" href="/assets/logo.png">
<link rel="stylesheet" href="/styles/brand.css">
<link rel="stylesheet" href="/styles/admin.css">
</head><body class="admin">
<header class="site-header"><div class="container">
  <a class="logo" href="/admin"><img src="/assets/logo.png" alt="Tenger Travel"></a>
  <nav><span class="pill">Админ</span>{logout}</nav>
</div></header>
<main class="container admin-main">{body}</main>
</body></html>"""


def notice(text, kind="ok"):
    return f'<p class="notice notice-{kind}">{e(text)}</p>' if text else ""


# ---------- Аяллын маягт ----------

def validate_trip(form):
    errors, trip = [], {}
    trip["name"] = form.get("name", "").strip()
    trip["description"] = form.get("description", "").strip()
    if not trip["name"] or len(trip["name"]) > 120:
        errors.append("Аяллын нэрийг бөглөнө үү (120 тэмдэгтээс ихгүй).")
    if len(trip["description"]) > 1000:
        errors.append("Тайлбар 1000 тэмдэгтээс ихгүй байна.")
    try:
        trip["days"] = int(form.get("days", ""))
        if not 1 <= trip["days"] <= 365:
            raise ValueError
    except ValueError:
        errors.append("Хоногийг 1-365 хооронд бүхэл тоогоор оруулна уу.")
        trip["days"] = form.get("days", "")
    try:
        trip["price"] = int(form.get("price", "").replace(" ", "").replace(",", ""))
        if trip["price"] < 0:
            raise ValueError
    except ValueError:
        errors.append("Үнийг төгрөгөөр, зөвхөн тоогоор оруулна уу.")
        trip["price"] = form.get("price", "")
    return trip, errors


def trip_form(session, action, trip, errors, submit_label):
    error_html = "".join(notice(err, "error") for err in errors)
    price = trip.get("price", "")
    if isinstance(price, float):
        price = int(price)
    return f"""
    {error_html}
    <form method="post" action="{action}" class="card admin-form">
      <input type="hidden" name="csrf" value="{e(session['csrf'])}">
      <label>Аяллын нэр
        <input type="text" name="name" required maxlength="120" value="{e(trip.get('name'))}">
      </label>
      <div class="row">
        <label>Хэдэн хоног
          <input type="number" name="days" required min="1" max="365" value="{e(trip.get('days'))}">
        </label>
        <label>Үнэ (₮)
          <input type="number" name="price" required min="0" step="1" value="{e(price)}">
        </label>
      </div>
      <label>Товч тайлбар
        <textarea name="description" rows="4" maxlength="1000">{e(trip.get('description'))}</textarea>
      </label>
      <div class="actions">
        <button class="btn btn-primary" type="submit">{e(submit_label)}</button>
        <a class="btn btn-secondary" href="/admin">Болих</a>
      </div>
    </form>"""


def get_trip(trip_id):
    rows = supabase("GET", f"trips?select=id,name,days,price,description&id=eq.{trip_id}", secret=True)
    return rows[0] if rows else None


def money(value):
    return f"{int(float(value)):,}".replace(",", " ") + "₮"


# ---------- Хуудаснууд ----------

def page_login(handler, error=""):
    body = f"""
    <section class="login">
      <h1 class="h2">Админ нэвтрэх</h1>
      <p class="muted">Аяллын мэдээллийг удирдахын тулд нэвтэрнэ үү.</p>
      {notice(error, "error")}
      <form method="post" action="/admin/login" class="card admin-form">
        <label>Нэвтрэх нэр
          <input type="text" name="username" required autocomplete="username" autofocus>
        </label>
        <label>Нууц үг
          <input type="password" name="password" required autocomplete="current-password">
        </label>
        <button class="btn btn-primary" type="submit">Нэвтрэх</button>
      </form>
      <p><a href="/">← Нүүр хуудас руу буцах</a></p>
    </section>"""
    send(handler, layout("Нэвтрэх", body), status=401 if error else 200)


def page_list(handler, session, message=""):
    try:
        trips = supabase("GET", "trips?select=id,name,days,price,description&order=id", secret=True)
    except urllib.error.URLError as error:
        print("Аялал унших алдаа:", error)
        trips, message = [], ""
        message_html = notice("Аяллын мэдээллийг уншиж чадсангүй.", "error")
    else:
        message_html = notice(message)
    rows = "".join(f"""
      <tr>
        <td><strong>{e(t['name'])}</strong><br><small class="muted">{e(t.get('description'))}</small></td>
        <td>{e(t['days'])} хоног</td>
        <td class="num">{money(t['price'])}</td>
        <td class="tools">
          <a class="btn btn-secondary btn-sm" href="/admin/edit?id={t['id']}">Засах</a>
          <a class="btn btn-danger btn-sm" href="/admin/delete?id={t['id']}">Устгах</a>
        </td>
      </tr>""" for t in trips) or '<tr><td colspan="4" class="muted">Аялал бүртгэгдээгүй байна.</td></tr>'
    body = f"""
    <div class="admin-head">
      <div><span class="eyebrow">Админ</span><h1 class="h2">Аяллууд</h1></div>
      <a class="btn btn-primary" href="/admin/new">+ Шинэ аялал нэмэх</a>
    </div>
    {message_html}
    <div class="card table-wrap">
      <table>
        <thead><tr><th>Аялал</th><th>Хугацаа</th><th class="num">Үнэ</th><th></th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>"""
    send(handler, layout("Аяллууд", body, session))


def page_form(handler, session, title, action, trip, errors, submit_label):
    body = f'<a href="/admin" class="back">← Буцах</a><h1 class="h2">{e(title)}</h1>' + \
        trip_form(session, action, trip, errors, submit_label)
    send(handler, layout(title, body, session), status=400 if errors else 200)


def page_confirm_delete(handler, session, trip):
    body = f"""
    <section class="confirm card">
      <h1 class="h2">Устгахдаа итгэлтэй байна уу?</h1>
      <p>Та <strong>«{e(trip['name'])}»</strong> ({e(trip['days'])} хоног, {money(trip['price'])}) аяллыг устгах гэж байна.</p>
      <p class="notice notice-error">Устгасан аяллыг буцааж сэргээх боломжгүй.</p>
      <form method="post" action="/admin/delete?id={trip['id']}" class="actions">
        <input type="hidden" name="csrf" value="{e(session['csrf'])}">
        <button class="btn btn-danger" type="submit">Тийм, устга</button>
        <a class="btn btn-secondary" href="/admin">Үгүй, болих</a>
      </form>
    </section>"""
    send(handler, layout("Устгах", body, session))


# ---------- Хүсэлт чиглүүлэх ----------

def handle(handler, method):
    """Сервер /admin-аар эхэлсэн хүсэлт бүрийг энд дамжуулна."""
    parts = urlsplit(handler.path)
    path = parts.path.rstrip("/") or "/"
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    ip = handler.client_address[0]

    # Нэвтрэх хуудас: нэвтрээгүй хүнд нээлттэй цорын ганц хуудас
    if path == "/admin/login":
        if method == "GET":
            return page_login(handler)
        if is_locked(ip):
            return page_login(handler, "Олон удаа буруу оруулсан тул 5 минутын дараа дахин оролдоно уу.")
        form = read_form(handler)
        username = form.get("username", "").strip()
        if check_login(username, form.get("password", "")):
            FAILS.pop(ip, None)
            token = secrets.token_urlsafe(32)
            SESSIONS[token] = {"user": username, "csrf": secrets.token_urlsafe(24),
                               "expires": time.time() + SESSION_SECONDS}
            cookie = f"{COOKIE}={token}; HttpOnly; SameSite=Strict; Path=/admin; Max-Age={SESSION_SECONDS}"
            if handler.headers.get("X-Forwarded-Proto") == "https":
                cookie += "; Secure"  # HTTPS сервер дээр cookie зөвхөн шифрлэгдсэн холболтоор явна
            return redirect(handler, "/admin", cookie)
        record_fail(ip)
        return page_login(handler, "Нэвтрэх нэр эсвэл нууц үг буруу байна.")

    # Бусад бүх админ хуудсанд нэвтэрсэн байх ёстой
    token, session = current_session(handler)
    if not session:
        return redirect(handler, "/admin/login")

    form = read_form(handler) if method == "POST" else {}
    if method == "POST" and not secrets.compare_digest(form.get("csrf", ""), session["csrf"]):
        return send(handler, layout("Алдаа", notice("Хүсэлт хүчингүй байна. Хуудсаа шинэчлээд дахин оролдоно уу.", "error"), session), 403)

    try:
        if path == "/admin/logout" and method == "POST":
            SESSIONS.pop(token, None)
            return redirect(handler, "/admin/login", f"{COOKIE}=; HttpOnly; SameSite=Strict; Path=/admin; Max-Age=0")

        if path == "/admin" and method == "GET":
            return page_list(handler, session, {"added": "✅ Аялал нэмэгдлээ.", "saved": "✅ Өөрчлөлт хадгалагдлаа.",
                                                 "deleted": "🗑️ Аялал устгагдлаа."}.get(query.get("msg"), ""))

        if path == "/admin/new":
            if method == "GET":
                return page_form(handler, session, "Шинэ аялал нэмэх", "/admin/new", {}, [], "Нэмэх")
            trip, errors = validate_trip(form)
            if errors:
                return page_form(handler, session, "Шинэ аялал нэмэх", "/admin/new", trip, errors, "Нэмэх")
            supabase("POST", "trips", body=trip, secret=True, prefer="return=minimal")
            return redirect(handler, "/admin?msg=added")

        if path in ("/admin/edit", "/admin/delete"):
            trip_id = int(query.get("id", "0")) if query.get("id", "").isdigit() else 0
            existing = get_trip(trip_id) if trip_id else None
            if not existing:
                return send(handler, layout("Олдсонгүй", notice("Ийм аялал олдсонгүй.", "error") +
                                            '<a href="/admin">← Буцах</a>', session), 404)

            if path == "/admin/edit":
                action = f"/admin/edit?id={trip_id}"
                if method == "GET":
                    return page_form(handler, session, "Аялал засах", action, existing, [], "Хадгалах")
                trip, errors = validate_trip(form)
                if errors:
                    return page_form(handler, session, "Аялал засах", action, trip, errors, "Хадгалах")
                supabase("PATCH", f"trips?id=eq.{trip_id}", body=trip, secret=True, prefer="return=minimal")
                return redirect(handler, "/admin?msg=saved")

            # Устгах: GET бол эхлээд асууна, зөвхөн "Тийм" дарсан үед (POST) устгана
            if method == "GET":
                return page_confirm_delete(handler, session, existing)
            supabase("DELETE", f"trips?id=eq.{trip_id}", secret=True, prefer="return=minimal")
            return redirect(handler, "/admin?msg=deleted")

    except urllib.error.URLError as error:
        print("Админ үйлдлийн алдаа:", error)
        return send(handler, layout("Алдаа", notice("Supabase-тэй холбогдож чадсангүй. Дахин оролдоно уу.", "error") +
                                    '<a href="/admin">← Буцах</a>', session), 502)

    send(handler, layout("Олдсонгүй", notice("Хуудас олдсонгүй.", "error"), session), 404)
