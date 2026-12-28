"""ورود مدیر پنل وب. نشست‌ها با راه‌اندازی مجدد سرور باطل می‌شوند."""

import secrets
import time
from pathlib import Path

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from divar_rent_radar import config

router = APIRouter(include_in_schema=False)
LOGIN_HTML = Path(__file__).with_name("login.html").read_text(encoding="utf-8")
COOKIE = "radar_session"
SESSION_TTL = 12 * 60 * 60
_sessions: dict[str, float] = {}


async def require_admin(request: Request, call_next):
    path = request.scope["path"]
    # لینک آگهی در تلگرام و فایل‌های لازم برای صفحه ورود عمومی‌اند.
    if path.startswith("/go/") or path == "/static/css/app.css" or (
        path.startswith("/static/fonts/") and path.endswith(".woff2")
    ):
        return await call_next(request)

    if not config.ADMIN_USERNAME or not config.ADMIN_PASSWORD.strip():
        return JSONResponse({"detail": "Set ADMIN_USERNAME and ADMIN_PASSWORD in .env"}, 503)

    origin = request.headers.get("origin")
    if (request.method not in ("GET", "HEAD") and origin
            and origin != f"{request.url.scheme}://{request.url.netloc}"):
        return JSONResponse({"detail": "Invalid origin"}, 403)

    token = request.cookies.get(COOKIE)
    logged_in = _sessions.get(token, 0) > time.monotonic()
    if not logged_in and path not in ("/login", "/logout"):
        if path.startswith("/api/"):
            # خطای ۴۰۱ خود دیوار در دریافت شماره نباید باعث خروج از پنل شود.
            return JSONResponse({"detail": "ابتدا وارد پنل شوید"}, 401,
                                headers={"WWW-Authenticate": "Session"})
        return RedirectResponse("/login", 303)
    if logged_in and path == "/login" and request.method == "GET":
        return RedirectResponse("/", 303)

    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/login")
async def login_page():
    return HTMLResponse(LOGIN_HTML.replace("__ERROR__", ""))


@router.post("/login")
async def login(request: Request, username: str = Form(""), password: str = Form("")):
    username_ok = secrets.compare_digest(username.encode(), config.ADMIN_USERNAME.encode())
    password_ok = secrets.compare_digest(password.encode(), config.ADMIN_PASSWORD.encode())
    if not (username_ok and password_ok):
        error = "نام کاربری یا رمز عبور اشتباه است."
        return HTMLResponse(LOGIN_HTML.replace("__ERROR__", error), 401)

    now = time.monotonic()
    for token, expiry in list(_sessions.items()):
        if expiry <= now:
            del _sessions[token]
    _sessions.pop(request.cookies.get(COOKIE), None)
    token = secrets.token_urlsafe(32)
    _sessions[token] = now + SESSION_TTL
    response = RedirectResponse("/", 303)
    response.set_cookie(COOKIE, token, max_age=SESSION_TTL, httponly=True,
                        samesite="strict", secure=request.url.scheme == "https")
    return response


@router.post("/logout")
async def logout(request: Request):
    _sessions.pop(request.cookies.get(COOKIE), None)
    response = RedirectResponse("/login", 303)
    response.delete_cookie(COOKIE)
    return response
