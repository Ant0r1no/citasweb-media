"""Contraseña de administrador (con hash), sesiones y límite de intentos."""
import hmac
import secrets
import time
from functools import wraps

from flask import abort, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db

MAX_INTENTOS = 5
VENTANA = 15 * 60


def fijar_clave(clave):
    if len(clave) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")
    db.poner_ajuste("clave_hash", generate_password_hash(clave))
    db.poner_ajuste("sesion_gen", secrets.token_hex(8))  # cierra las sesiones abiertas


def hay_clave():
    return bool(db.ajuste("clave_hash"))


def ip():
    # La última IP de X-Forwarded-For la pone el proxy del servidor (no se puede falsear desde fuera)
    xff = request.headers.get("X-Forwarded-For", "")
    return (xff.split(",")[-1].strip() if xff else "") or request.remote_addr or "?"


def bloqueado():
    with db.conn() as c:
        c.execute("DELETE FROM intentos WHERE ts < ?", (time.time() - VENTANA,))
        n = c.execute("SELECT COUNT(*) AS n FROM intentos WHERE ip = ?", (ip(),)).fetchone()["n"]
    return n >= MAX_INTENTOS


def comprobar(clave):
    h = db.ajuste("clave_hash")
    if h and check_password_hash(h, clave):
        with db.conn() as c:
            c.execute("DELETE FROM intentos WHERE ip = ?", (ip(),))
        return True
    with db.conn() as c:
        c.execute("INSERT INTO intentos (ip, ts) VALUES (?, ?)", (ip(), time.time()))
    return False


def iniciar():
    session.clear()
    session["ok"] = True
    session["gen"] = db.ajuste("sesion_gen", "")
    session["csrf"] = secrets.token_urlsafe(24)
    session.permanent = True


def dentro():
    return session.get("ok") and session.get("gen") == db.ajuste("sesion_gen", "")


def requiere(f):
    @wraps(f)
    def w(*a, **k):
        if not dentro():
            return redirect(url_for("login", siguiente=request.path))
        if request.method == "POST":
            t = request.form.get("csrf") or request.headers.get("X-CSRF", "")
            if not hmac.compare_digest(t, session.get("csrf", "")):
                abort(400)
        return f(*a, **k)
    return w
