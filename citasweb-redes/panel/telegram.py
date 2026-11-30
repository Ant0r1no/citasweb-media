"""Avisos al móvil por Telegram (1.2): cada aviso nuevo del panel se manda una sola vez.

Hace falta un bot propio (se crea gratis hablando con @BotFather) y el número de tu chat.
Variables del Gestor: TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID. Sin ellas, no se manda nada.
"""
import hashlib
import time

import requests

from . import config, datos, db

API = "https://api.telegram.org/bot{t}/{m}"
ICONO = {"rojo": "🔴", "naranja": "🟠", "azul": "🔵"}
GUARDAR_DIAS = 7


class TelegramError(Exception):
    pass


def configurado():
    return bool(config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID)


def enviar(texto):
    if not configurado():
        raise TelegramError("Faltan TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID en el Gestor")
    try:
        r = requests.post(API.format(t=config.TELEGRAM_BOT_TOKEN, m="sendMessage"),
                          json={"chat_id": config.TELEGRAM_CHAT_ID, "text": texto[:4000], "disable_web_page_preview": True},
                          timeout=20)
    except requests.RequestException as e:
        raise TelegramError(f"Sin conexión con Telegram ({e.__class__.__name__})")
    if r.status_code != 200:
        try:
            d = r.json().get("description", "")
        except ValueError:
            d = ""
        raise TelegramError(f"Telegram respondió {r.status_code} {d}".strip())


def _clave(a):
    # el texto identifica el aviso; los que llevan la hora de la sincronización se agrupan en uno
    t = a["texto"]
    if t.startswith("Hace más de 15 minutos"):
        t = "sync"
    return hashlib.sha1(f"{a.get('id', '')}|{t}".encode()).hexdigest()


def avisar(alertas=None):
    """Manda los avisos nuevos. Devuelve cuántos se mandaron."""
    if not configurado():
        return 0
    alertas = datos.alertas() if alertas is None else alertas
    with db.conn() as c:
        c.execute("DELETE FROM avisos_enviados WHERE ts < ?", (time.time() - GUARDAR_DIAS * 86400,))
        ya = {r["clave"] for r in c.execute("SELECT clave FROM avisos_enviados")}
    nuevos = [(a, _clave(a)) for a in alertas if _clave(a) not in ya]
    if not nuevos:
        return 0
    lineas = [f"{ICONO.get(a['nivel'], '•')} {a['texto']}" for a, _ in nuevos[:15]]
    if len(nuevos) > 15:
        lineas.append(f"… y {len(nuevos) - 15} más")
    url = config.URL_PUBLICA
    texto = "CitasWeb Redes\n\n" + "\n".join(lineas) + (f"\n\nPanel: {url}" if url else "")
    enviar(texto)
    with db.conn() as c:
        c.executemany("INSERT OR REPLACE INTO avisos_enviados (clave, ts) VALUES (?, ?)",
                      [(k, time.time()) for _, k in nuevos])
    db.actividad("telegram", f"Avisos enviados por Telegram: {len(nuevos)}")
    return len(nuevos)
