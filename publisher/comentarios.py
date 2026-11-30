#!/usr/bin/env python3
"""Respuestas automáticas a comentarios con palabra clave (versión 1.2).

Los vídeos terminan con "Comenta PELU y te enseño cómo quedaría la tuya". Este módulo busca
esos comentarios en las publicaciones de los últimos 30 días (Instagram y Facebook) y contesta
una sola vez a cada uno con el enlace a la demo de su sector.

- Solo actúa si piloto/config.json tiene "respuestas": true (el panel lo activa o lo apaga).
- Como mucho "max_respuestas" respuestas por ejecución (10 por defecto) y nunca a comentarios
  de más de 7 días ni a los de la propia cuenta.
- Registro en calendar/respuestas.json (qué comentario, qué palabra, cuándo, dónde), que el
  panel lee para enseñarlo.
- Lo llama publisher/ig_publish.py al final de cada ejecución, con sus mismas claves:
  Instagram necesita el permiso de gestionar comentarios y Facebook pages_manage_engagement.
  Sin permiso, se anota el motivo y no se reintenta hasta 6 h después.
"""
import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "piloto" / "config.json"
LOG = ROOT / "calendar" / "respuestas.json"
DEMO = "https://citasweb.es/app?demo={s}&forma=premium"
WEB = "https://citasweb.es"

# palabra clave → (demo del sector o None, cómo llamarlo)
CLAVES = {
    "PELU": ("peluqueria", "tu peluquería"),
    "BARBER": ("barberia", "tu barbería"),
    "BEAUTY": ("estetica", "tu centro"),
    "FISIO": ("fisio", "tu consulta"),
    "DENTAL": ("dentista", "tu clínica"),
    "VET": ("veterinario", "tu clínica"),
    "TALLER": ("mecanico", "tu taller"),
    "LIMPIEZA": ("limpieza", "tu empresa"),
    "MESA": ("restaurante", "tu restaurante"),
    "NUTRI": (None, "tu consulta"),
    "ENTRENO": (None, "tus entrenos"),
    "RELAX": (None, "tu centro"),
    "TATTOO": (None, "tu estudio"),
    "CLASE": (None, "tus clases"),
    "SERVICIOS": (None, "tu negocio"),
    "CITA": (None, "tu negocio"),
}
PATRON = re.compile(r"(?<![A-Za-zÁÉÍÓÚÑáéíóúñ])(" + "|".join(sorted(CLAVES, key=len, reverse=True)) + r")(?![A-Za-zÁÉÍÓÚÑáéíóúñ])", re.I)

PLANTILLAS = [
    "¡Hola{u}! Aquí tienes cómo quedaría en {quien}: {link} 👉 La pruebas 15 días gratis, sin tarjeta.",
    "¡Gracias por comentar{u}! Mira esta demo de {quien}: {link} Si te encaja, te la dejamos configurada con tus servicios.",
    "¡Hecho{u}! Así se vería {quien} con reservas online: {link} Sin permanencia y lista en 24-48 h.",
    "¡Hola{u}! Te dejo la demo para {quien}: {link} Cualquier duda, escríbenos por privado 😊",
    "¡Ahí va{u}! {link} Así reservan tus clientes en {quien} sin llamarte. 15 días gratis para probarla.",
]
PLANTILLAS_GENERAL = [
    "¡Hola{u}! Escríbenos por privado y te enseñamos cómo quedaría {quien}. Más info en {link} 😊",
    "¡Gracias por comentar{u}! Te preparamos un ejemplo para {quien}: escríbenos por privado o mira {link}",
    "¡Hola{u}! Te contamos cómo funcionaría en {quien}: mira {link} y escríbenos por privado. 15 días gratis, sin tarjeta.",
]

DEFAULT = {"respuestas": False, "max_respuestas": 10}


def config():
    try:
        return {**DEFAULT, **json.loads(CONFIG.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def palabra(texto):
    m = PATRON.search(texto or "")
    return m.group(1).upper() if m else None


def respuesta_ia(clave, texto, usuario, link):
    """IA opcional (publisher/ia.py, apagada de serie): respuesta natural al comentario, con el enlace."""
    try:
        import ia
    except ImportError:
        return None
    pedido = (f"Un usuario{(' @' + usuario) if usuario else ''} ha comentado «{(texto or '')[:200]}» en un vídeo de CitasWeb "
              f"(palabra clave {clave}). Contesta en 1-2 frases, cercano, sin inventar nada, e incluye exactamente este enlace: {link} . "
              f"Máximo 280 caracteres, sin etiquetas. Solo la respuesta.")
    t = ia.pedir(pedido, max_tokens=150)
    if t and link in t and len(t) <= 300 and "#" not in t and ia.texto_valido(t):
        return t
    return None


def respuesta(clave, cid, usuario=None, texto=None):
    demo, quien = CLAVES[clave]
    link_ia = DEMO.format(s=demo) if demo else WEB
    t = respuesta_ia(clave, texto, usuario, link_ia)
    if t:
        return t
    h = int(hashlib.sha1(str(cid).encode()).hexdigest(), 16)
    if demo:
        tpl, link = PLANTILLAS[h % len(PLANTILLAS)], DEMO.format(s=demo)
    else:
        tpl, link = PLANTILLAS_GENERAL[h % len(PLANTILLAS_GENERAL)], WEB
    u = f" @{usuario}" if usuario else ""
    return tpl.format(u=u, quien=quien, link=link)


def _cargar_log():
    try:
        d = json.loads(LOG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d.setdefault("respondidos", {})
    d.setdefault("bloqueo", {})
    return d


def _guardar_log(d):
    # se guardan como mucho los 600 últimos para que el archivo no crezca sin fin
    r = sorted(d["respondidos"].items(), key=lambda kv: kv[1].get("ts", ""))[-600:]
    d["respondidos"] = dict(r)
    LOG.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _reciente(ts, now, dias):
    if not ts:
        return False
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00").replace("+0000", "+00:00"))
    except ValueError:
        return False
    return now - t <= timedelta(days=dias)


def _bloqueada(log, red, now):
    b = log["bloqueo"].get(red)
    return bool(b and _reciente(b.get("ts"), now, 0.25))


def responder(cal, now, ig_api=None, ig_user=None, fb=None, dry=False, limpio=str):
    """Contesta comentarios nuevos con palabra clave. Devuelve una línea de resumen.
    ig_api(method, path, **params) y fb.call(method, path, **params) son los del publicador."""
    cfg = config()
    if not cfg.get("respuestas"):
        return ""
    log = _cargar_log()
    hechos, errores, maximo = 0, [], int(cfg.get("max_respuestas", 10))
    pubs = [e for e in cal if _reciente(e.get("published_at"), now, 30)]
    pubs.sort(key=lambda e: e.get("published_at", ""), reverse=True)

    def contestar(red, cid, texto, usuario, post, enviar):
        nonlocal hechos
        if hechos >= maximo or cid in log["respondidos"]:
            return
        clave = palabra(texto)
        if not clave:
            return
        msg = respuesta(clave, cid, usuario, None if dry else texto)
        if not dry:
            try:
                enviar(msg)
            except Exception as ex:
                txt = limpio(ex)
                if re.match(r"^(3|10|190|200|2\d\d):", txt):
                    raise  # falta de permiso: se para esa red y se avisa
                errores.append(f"{red} {cid}: {txt[:100]}")
                log["respondidos"][cid] = {"red": red, "post": post, "clave": clave, "error": txt[:150],
                                           "ts": now.isoformat(timespec="minutes")}
                return
        log["respondidos"][cid] = {"red": red, "post": post, "clave": clave, "usuario": usuario or "",
                                   "comentario": (texto or "")[:120], "respuesta": msg,
                                   "ts": now.isoformat(timespec="minutes")}
        hechos += 1

    # Instagram
    if ig_api and not _bloqueada(log, "ig", now):
        try:
            for e in pubs:
                mid = e.get("ig_media_id")
                if not mid or hechos >= maximo:
                    continue
                if not (e.get("stats") or {}).get("comments", 1):
                    continue  # las métricas dicen que no tiene comentarios: no se gasta una llamada
                data = ig_api("GET", f"{mid}/comments", fields="id,text,username,timestamp,from").get("data", [])
                for c in data:
                    if not _reciente(c.get("timestamp"), now, 7):
                        continue
                    autor = (c.get("from") or {}).get("id") or ""
                    if ig_user and autor == str(ig_user):
                        continue
                    if (c.get("username") or "").lower() == "citasweb.es":
                        continue
                    contestar("instagram", c["id"], c.get("text"), c.get("username"), e["id"],
                              lambda m, c=c: ig_api("POST", f"{c['id']}/replies", message=m))
            log["bloqueo"].pop("ig", None)
        except Exception as ex:  # nunca debe romper la publicación
            log["bloqueo"]["ig"] = {"ts": now.isoformat(timespec="minutes"), "motivo": limpio(ex)[:200]}
            errores.append(f"Instagram: {limpio(ex)[:120]}")

    # Facebook
    if fb and fb.page and not _bloqueada(log, "fb", now):
        try:
            for e in pubs:
                pid = e.get("fb_post_id")
                if not pid or hechos >= maximo:
                    continue
                data = fb.call("GET", f"{pid}/comments", fields="id,message,from,created_time",
                               filter="stream").get("data", [])
                for c in data:
                    if not _reciente(c.get("created_time"), now, 7):
                        continue
                    if (c.get("from") or {}).get("id") == str(fb.page):
                        continue
                    contestar("facebook", c["id"], c.get("message"), None, e["id"],
                              lambda m, c=c: fb.call("POST", f"{c['id']}/comments", message=m))
            log["bloqueo"].pop("fb", None)
        except Exception as ex:
            log["bloqueo"]["fb"] = {"ts": now.isoformat(timespec="minutes"), "motivo": limpio(ex)[:200]}
            errores.append(f"Facebook: {limpio(ex)[:120]}")

    log["ultimo"] = now.isoformat(timespec="minutes")
    log["ultimo_resultado"] = {"respondidos": hechos, "errores": errores}
    if not dry:
        _guardar_log(log)
    linea = f"Respuestas a comentarios: {hechos}"
    if errores:
        linea += " · " + "; ".join(errores)
    return linea
