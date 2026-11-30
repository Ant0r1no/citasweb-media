"""IA opcional del panel (1.2): la API de Claude, APAGADA de serie.

Se usa solo si piloto/config.json tiene "ia": true, el Gestor tiene ANTHROPIC_API_KEY y el gasto del mes
(GitHub + panel) no ha llegado al tope "ia_tope_eur". Sin eso, el panel funciona igual que sin IA.
Hoy la usa el botón «Proponer otro texto con IA» de cada publicación; el piloto y las respuestas a
comentarios la usan desde GitHub (publisher/ia.py) con el secreto ANTHROPIC_API_KEY del repositorio.
"""
import datetime as dt

import requests

from . import config, datos, db, piloto

API = "https://api.anthropic.com/v1/messages"
NORMAS = (
    "Escribes en español de España para CitasWeb (citasweb.es): web propia con agenda de reservas online para negocios "
    "locales. Datos que puedes usar (y ningún otro): reservas 24 h desde el móvil, recordatorios automáticos, si alguien cancela "
    "el hueco se libera, servicios con precio y duración, varios profesionales, ficha de cliente, web propia con dominio "
    "opcional, sin comisiones, sin permanencia, lista en 24-48 h y configurada con sus servicios, 15 días gratis sin tarjeta, "
    "planes de 50, 60 y 80 €/mes + IVA. Prohibido: inventar testimonios, cifras o clientes; prometer cumplimiento legal; "
    "«mismo día»; #murcia; más de 5 etiquetas. Tono cercano, frases cortas."
)


class IAError(Exception):
    pass


def _mes():
    return datos.ahora().strftime("%Y-%m")


def gasto_mes():
    panel = float(db.ajuste(f"ia_gasto_{_mes()}", "0") or 0)
    github = float(((datos._leer("piloto/ia_uso.json") or {}).get(_mes()) or {}).get("eur", 0))
    return round(panel + github, 4)


def estado():
    a = piloto.ajustes()
    return {"encendida": bool(a.get("ia")), "clave_panel": bool(config.ANTHROPIC_API_KEY),
            "tope": float(a.get("ia_tope_eur", 5)), "gasto": gasto_mes(), "modelo": a.get("ia_modelo", "claude-haiku-5-5"),
            "activa": activa()}


def activa():
    a = piloto.ajustes()
    return bool(a.get("ia") and config.ANTHROPIC_API_KEY and gasto_mes() < float(a.get("ia_tope_eur", 5)))


def pedir(instruccion, max_tokens=500):
    if not activa():
        raise IAError("La IA está apagada, falta la clave ANTHROPIC_API_KEY en el Gestor o se ha llegado al tope del mes.")
    a = piloto.ajustes()
    try:
        r = requests.post(API, timeout=60, headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
                                                     "content-type": "application/json"},
                          json={"model": a.get("ia_modelo", "claude-haiku-5-5"), "max_tokens": max_tokens, "system": NORMAS,
                                "messages": [{"role": "user", "content": instruccion}]})
    except requests.RequestException as e:
        raise IAError(f"Sin conexión con la IA ({e.__class__.__name__})")
    if r.status_code != 200:
        raise IAError(f"La IA respondió {r.status_code}")
    d = r.json()
    u = d.get("usage") or {}
    eur = (u.get("input_tokens", 0) * float(a.get("ia_precio_entrada", 1.0)) +
           u.get("output_tokens", 0) * float(a.get("ia_precio_salida", 5.0))) / 1_000_000
    clave = f"ia_gasto_{_mes()}"
    db.poner_ajuste(clave, str(round(float(db.ajuste(clave, "0") or 0) + eur, 6)))
    texto = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text").strip()
    if not texto:
        raise IAError("La IA no devolvió texto")
    return texto


def sugerir_texto(p):
    """Propone otro texto para una publicación, manteniendo su palabra clave y el enlace."""
    cap = p.get("caption", "")
    pedido = (f"Reescribe este texto de una publicación de Instagram y Facebook con otro gancho y otras palabras, "
              f"misma idea, misma palabra para comentar y mismo enlace, máximo 5 etiquetas y 900 caracteres. "
              f"Solo el texto nuevo.\n\n{cap}")
    t = pedir(pedido, max_tokens=500)
    low = t.lower()
    if t.count("#") > 5 or "#murcia" in low or "mismo día" in low:
        raise IAError("La propuesta no cumplía las normas; inténtalo de nuevo.")
    return t
