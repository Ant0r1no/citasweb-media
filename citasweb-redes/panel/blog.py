"""Blog de los lunes (1.2): hace en el servidor lo que hacía la tarea «CitasWeb · 6».

- Avisa (en el panel y por Telegram) 3 días antes de cada lunes cuyo artículo aún no está en la web,
  y el mismo lunes por la mañana.
- El lunes a partir de las 17:15, si el artículo sigue sin publicar, pone en espera su vídeo (18:00) y su
  historia (18:30) para que nadie llegue a un enlace roto.
- Cuando el artículo aparece en la web, vuelve a programar lo que estaba en espera para el día siguiente.
"""
import datetime as dt
import re
import time

import requests

from . import config, datos, db, gh

NOTA = "Esperando a que se publique el artículo del blog"
CADA = 30 * 60  # mirar el sitemap como mucho cada 30 min


def publicados(forzar=False):
    cache, _, ts = db.cache_get("blog_sitemap")
    if cache is not None and not forzar and ts and time.time() - ts < CADA:
        return set(cache)
    try:
        r = requests.get(config.SITEMAP, timeout=20)
        r.raise_for_status()
        slugs = sorted(set(re.findall(r"/blog/([a-z0-9\-]+)</loc>", r.text)))
    except requests.RequestException:
        return set(cache or [])
    db.cache_put("blog_sitemap", slugs)
    return set(slugs)


def _titulo(slug):
    return slug.replace("-", " ").capitalize()


def pendientes(cal=None, pub=None):
    """Lunes de los próximos 3 días (y hoy) cuyo artículo aún no está en la web."""
    cal = datos.calendario() if cal is None else cal
    pub = publicados() if pub is None else pub
    hoy = datos.ahora().date()
    out = []
    for e in cal:
        if e.get("origen") != "blog" or e.get("status") == "published" or not e.get("blog_slug"):
            continue
        d = dt.date.fromisoformat(e["when"][:10])
        if 0 <= (d - hoy).days <= 3 and e["blog_slug"] not in pub:
            out.append({"slug": e["blog_slug"], "dia": d, "hoy": d == hoy, "id": e["id"], "hold": e.get("status") == "hold",
                        "titulo": e.get("blog_titulo") or _titulo(e["blog_slug"])})
    return out


def alertas():
    out = []
    try:
        for p in pendientes():
            if p["hold"]:
                out.append({"nivel": "rojo", "texto": f"Vídeo del blog en espera: publica «{p['titulo']}» en tu web y lo reprogramo solo.", "id": p["id"]})
            elif p["hoy"]:
                out.append({"nivel": "naranja", "texto": f"Hoy es lunes de blog: publica en tu panel «{p['titulo']}». Su vídeo sale a las 18:00.", "id": p["id"]})
            else:
                out.append({"nivel": "azul", "texto": f"El lunes {p['dia'].strftime('%d/%m')} toca publicar «{p['titulo']}» (ya está en tu panel como borrador).", "id": p["id"]})
    except Exception:
        pass
    return out


def revisar():
    """Lo llama el worker. Devuelve un texto si ha cambiado algo."""
    if not gh.configurado():
        return ""
    cal = datos.calendario()
    pub = publicados()
    ahora = datos.ahora()
    poner, reprogramar = set(), set()
    if ahora.weekday() == 0 and (ahora.hour, ahora.minute) >= (17, 15):
        for p in pendientes(cal, pub):
            if p["hoy"] and not p["hold"]:
                poner.add(p["slug"])
    for e in cal:
        if e.get("status") == "hold" and e.get("nota") == NOTA and e.get("blog_slug") in pub:
            reprogramar.add(e["blog_slug"])
    if not poner and not reprogramar:
        return ""
    manana = (ahora + dt.timedelta(days=1)).date().isoformat()

    def cambio(c):
        for e in c:
            s = e.get("blog_slug")
            if e.get("origen") not in ("blog", "blog-historia") or not s:
                continue
            if s in poner and e.get("status") == "pending" and e["when"][:10] == ahora.date().isoformat():
                e["status"], e["nota"] = "hold", NOTA
            elif s in reprogramar and e.get("status") == "hold" and e.get("nota") == NOTA:
                e["when"] = f"{manana}T{'18:30' if e.get('origen') == 'blog-historia' else '18:00'}"
                e["status"] = "pending"
                e.pop("nota", None)
        c.sort(key=lambda x: x["when"])
    gh.modificar_json(datos.CAL, cambio, "Panel: blog del lunes (espera o reprogramación)")
    gh.leer_archivo(datos.CAL)
    txt = []
    if poner:
        txt.append("en espera: " + ", ".join(sorted(poner)))
    if reprogramar:
        txt.append("reprogramados para mañana: " + ", ".join(sorted(reprogramar)))
    db.actividad("blog", "Blog del lunes · " + " · ".join(txt))
    return " · ".join(txt)
