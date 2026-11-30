"""Vista de los datos del repositorio (lo que el worker sincroniza) para el panel y el conector."""
import calendar as calmod
import datetime as dt
import json
import re
import time
from zoneinfo import ZoneInfo

from . import config, db, gh

TZ = ZoneInfo(config.ZONA)
CAL = "calendar/instagram.json"
TIKTOK = "calendar/tiktok.json"
VOZ = "voz/indice.json"
ESTADO = "calendar/ESTADO.md"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def ahora():
    return dt.datetime.now(TZ)


def _leer(path, as_json=True):
    data, _, ts = db.cache_get("file:" + path)
    if data and data.get("data") is not None:
        return data["data"]
    if gh.configurado():
        try:
            return gh.leer_archivo(path, as_json=as_json)[0]
        except gh.GitHubError:
            return None
    return None


def calendario():
    return _leer(CAL) or []


def tiktok():
    return (_leer(TIKTOK) or {}).get("posts", [])


def voz():
    return _leer(VOZ) or []


def estado_md():
    return _leer(ESTADO, as_json=False) or ""


def arbol():
    v, _, _ = db.cache_get("tree")
    return v or []


def ultima_sync():
    return float(db.ajuste("ultima_sync", "0") or 0)


def _fecha_ok(s):
    try:
        dt.datetime.fromisoformat(str(s)[:16])
        return True
    except ValueError:
        return False


def _dt(s):
    return dt.datetime.fromisoformat(s[:16]).replace(tzinfo=TZ)


def publicaciones():
    """Instagram/Facebook (calendario) + TikTok (Metricool), normalizadas."""
    out = []
    for e in calendario():
        if not isinstance(e, dict) or not e.get("id") or not _fecha_ok(e.get("when")):
            continue
        st = e.get("status", "pending")
        out.append({
            "id": e["id"], "when": e["when"][:16], "dt": _dt(e["when"]), "tipo": e.get("type", "REELS"),
            "caption": e.get("caption", ""), "cover": e.get("cover") or next((m for m in e.get("media", []) if not m.endswith(".mp4")), ""),
            "video": next((m for m in e.get("media", []) if m.endswith(".mp4")), ""), "media": e.get("media", []),
            "estado": st, "error": e.get("error", ""), "permalink": e.get("permalink", ""),
            "fb": e.get("facebook") is not False, "fb_estado": e.get("fb_status", "pending" if e.get("facebook") is not False else ""),
            "fb_permalink": e.get("fb_permalink", ""), "stats": e.get("stats") or {}, "fb_stats": e.get("fb_stats") or {}, "origen_cal": e.get("origen", ""), "redes": ["ig"] + (["fb"] if e.get("facebook") is not False else []) + (["tt"] if e.get("tiktok") else []),
            "origen": "calendario", "tt_estado": e.get("tt_status", "pending") if e.get("tiktok") else "", "tt_error": e.get("tt_error", ""),
            "tt_privacidad": e.get("tt_privacy", ""), "reserva": bool(e.get("reserva")),
        })
    for t in tiktok():
        if not isinstance(t, dict) or not _fecha_ok(t.get("when")):
            continue
        out.append({
            "id": "tt-" + str(t.get("id")), "when": t["when"][:16], "dt": _dt(t["when"]), "tipo": "TIKTOK",
            "caption": t.get("text", ""), "cover": t.get("cover", ""), "video": t.get("video", ""), "media": [],
            "estado": "published" if t.get("status") == "PUBLISHED" else ("draft" if t.get("draft") else "pending"),
            "error": "", "permalink": t.get("permalink", ""), "fb": False, "fb_estado": "", "fb_permalink": "",
            "stats": {}, "redes": ["tt"], "origen": "metricool", "titulo": t.get("title", ""),
        })
    out.sort(key=lambda p: p["when"])
    return out


def por_id(pid):
    return next((p for p in publicaciones() if p["id"] == pid), None)


def resumen():
    now = ahora()
    pubs = publicaciones()
    cal = [p for p in pubs if p["origen"] == "calendario"]
    proximas = [p for p in pubs if p["dt"] >= now and p["estado"] in ("pending", "error")]
    mes = now.strftime("%Y-%m")
    problemas = [p for p in cal if p["estado"] in ("error", "missed") or p["fb_estado"] in ("error", "missed")]
    # cobertura de los próximos 60 días en Instagram/Facebook
    dias_cal = {p["when"][:10] for p in cal if p["estado"] in ("pending", "published", "error", "hold")}
    dias_tt = {p["when"][:10] for p in pubs if p["origen"] == "metricool" and p["estado"] != "draft"}
    cobertura = []
    for i in range(60):
        d = (now + dt.timedelta(days=i)).date()
        cobertura.append({"fecha": d.isoformat(), "dia": d.day, "dsem": DIAS[d.weekday()], "ig": d.isoformat() in dias_cal,
                          "tt": d.isoformat() in dias_tt, "mes": MESES[d.month - 1][:3]})
    huecos = [c["fecha"] for c in cobertura if not c["ig"]]
    # recuento por mes (6 meses desde el actual) y red
    meses = []
    y, m = now.year, now.month
    for _ in range(6):
        k = f"{y}-{m:02d}"
        meses.append({"mes": k, "nombre": MESES[m - 1][:3], "ig": sum(1 for p in cal if p["when"].startswith(k) and p["estado"] != "hold"),
                      "fb": sum(1 for p in cal if p["when"].startswith(k) and p["fb"] and p["estado"] != "hold"),
                      "tt": sum(1 for p in pubs if p["origen"] == "metricool" and p["when"].startswith(k) and p["estado"] != "draft")})
        m += 1
        if m > 12:
            y, m = y + 1, 1
    stats = [p for p in cal if p["stats"]]
    return {
        "proxima": proximas[0] if proximas else None, "proximas": proximas[:6],
        "publicadas_mes": sum(1 for p in pubs if p["when"].startswith(mes) and p["estado"] == "published"),
        "pendientes": sum(1 for p in pubs if p["estado"] in ("pending", "error") and p["dt"] >= now),
        "problemas": problemas, "cobertura": cobertura, "huecos": huecos, "meses": meses,
        "hasta_ig": max((p["when"][:10] for p in cal), default=""),
        "hasta_tt": max((p["when"][:10] for p in pubs if p["origen"] == "metricool"), default=""),
        "recientes": [p for p in reversed(cal) if p["estado"] == "published"][:6],
        "alcance_total": sum(int(p["stats"].get("reach", 0) or 0) for p in stats),
        "likes_total": sum(int(p["stats"].get("likes", 0) or 0) for p in stats),
        "estado_md": estado_md(),
    }


def mes_grid(ym):
    y, m = map(int, ym.split("-"))
    pubs = [p for p in publicaciones() if p["when"].startswith(ym)]
    hoy = ahora().date().isoformat()
    semanas = []
    for semana in calmod.Calendar(0).monthdatescalendar(y, m):
        fila = []
        for d in semana:
            iso = d.isoformat()
            fila.append({"fecha": iso, "dia": d.day, "fuera": d.month != m, "hoy": iso == hoy,
                         "pubs": [p for p in pubs if p["when"][:10] == iso]})
        semanas.append(fila)
    prev = (dt.date(y, m, 1) - dt.timedelta(days=1)).strftime("%Y-%m")
    nxt = (dt.date(y, m, 28) + dt.timedelta(days=4)).strftime("%Y-%m")
    return {"semanas": semanas, "titulo": f"{MESES[m - 1].capitalize()} {y}", "prev": prev, "next": nxt, "ym": ym,
            "total": len(pubs)}


def buzon():
    """Entradas del buzón en el repo (buzon/<carpeta>/nota.json) + las que aún están en cola en el servidor."""
    items = {}
    for path in arbol():
        mm = re.match(r"buzon/([^/]+)/(.+)$", path)
        if not mm:
            continue
        it = items.setdefault(mm.group(1), {"carpeta": mm.group(1), "archivos": [], "nota": None})
        if mm.group(2) == "nota.json":
            it["nota"] = path
        else:
            it["archivos"].append(path)
    notas = db.cache_get("buzon_notas")[0] or {}
    out = []
    for k, it in items.items():
        n = notas.get(k) or {}
        out.append({"carpeta": k, "archivos": [{"path": a, "url": config.RAW + a, "nombre": a.rsplit("/", 1)[-1],
                                                 "clase": clase_archivo(a)} for a in sorted(it["archivos"])],
                    "estado": n.get("estado", "pendiente"), "tipo": n.get("tipo", ""), "nota": n.get("nota", ""),
                    "respuesta": n.get("respuesta", ""), "fecha": n.get("fecha", k[:16]), "en_repo": True,
                    "dias": n.get("dias"), "inicio": n.get("inicio"), "redes": n.get("redes") or []})
    with db.conn() as c:
        for r in c.execute("SELECT * FROM subidas WHERE estado != 'subido' ORDER BY id DESC"):
            out.append({"carpeta": r["carpeta"], "archivos": [{"path": a, "url": "", "nombre": a, "clase": clase_archivo(a)}
                                                               for a in json.loads(r["archivos"])],
                        "estado": ("reintentando" if r["error"] else "subiendo") if r["estado"] == "en cola" else "error al subir", "tipo": r["tipo"],
                        "nota": r["nota"], "respuesta": r["error"] or "", "fecha": r["carpeta"][:16], "en_repo": False})
    out.sort(key=lambda x: x["carpeta"], reverse=True)
    return out


def clase_archivo(nombre):
    n = nombre.lower()
    if n.endswith((".mp3", ".wav", ".m4a", ".ogg", ".aac", ".opus")):
        return "audio"
    if n.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic")):
        return "imagen"
    if n.endswith((".mp4", ".mov", ".webm", ".m4v")):
        return "video"
    return "otro"


def recursos():
    paths = arbol()
    fotos = {}
    for p in paths:
        mm = re.match(r"marca/fotos/([^/]+)/(.+\.(jpg|jpeg|png|webp))$", p, re.I)
        if mm:
            fotos.setdefault(mm.group(1), []).append(config.RAW + p)
    videos = sorted({p.rsplit("/", 1)[0] for p in paths if p.startswith("posts/") and p.endswith("video.mp4")}, reverse=True)
    return {
        "voz": [dict(v, url=config.RAW + v["archivo"]) for v in voz()],
        "fotos": fotos,
        "videos": [{"carpeta": v.split("/", 1)[1], "video": config.RAW + v + "/video.mp4", "cover": config.RAW + v + "/cover.jpg"}
                   for v in videos[:60]],
    }


def estado_conexiones():
    md = estado_md()
    ig = re.search(r"Cuenta: (.+)", md)
    fb = re.search(r"Facebook: (.+)", md)
    rev = re.search(r"Última revisión: (.+)", md)
    return {"instagram": (ig.group(1).strip() if ig else "Sin datos todavía"),
            "facebook": (fb.group(1).strip() if fb else "Sin datos todavía"),
            "revision": rev.group(1).strip() if rev else ""}


def fmt_fecha(s):
    d = _dt(s)
    return f"{DIAS[d.weekday()]} {d.day} {MESES[d.month - 1][:3]} · {d.strftime('%H:%M')}"


def _md_archivos(carpeta):
    return sorted([p for p in arbol() if re.match(carpeta + r"/\d{4}-\d{2}-\d{2}[^/]*\.md$", p)], reverse=True)


def informes():
    out = []
    for p in _md_archivos("informes")[:12]:
        out.append({"path": p, "fecha": p.split("/")[-1][:10], "texto": _leer(p, as_json=False) or ""})
    return out


def seguir():
    ps = _md_archivos("seguir")
    if not ps:
        return None
    p = ps[0]
    return {"path": p, "fecha": p.split("/")[-1][:10], "texto": _leer(p, as_json=False) or "", "anteriores": [x.split("/")[-1][:10] for x in ps[1:8]]}


def seguir_fecha(fecha):
    p = f"seguir/{fecha}.md"
    if p not in arbol():
        return None
    return {"path": p, "fecha": fecha, "texto": _leer(p, as_json=False) or "", "anteriores": []}


def alertas():
    """Lo que no ha salido o puede fallar, para avisar en el panel (y a Claude por el conector)."""
    now = ahora()
    out = []
    for p in publicaciones():
        if p["origen"] != "calendario" or p["dt"] < now - dt.timedelta(days=7):
            continue
        nombre = fmt_fecha(p["when"])
        if p["estado"] == "missed":
            out.append({"nivel": "rojo", "texto": f"No salió en Instagram: {nombre}", "id": p["id"]})
        elif p["estado"] == "error":
            out.append({"nivel": "naranja", "texto": f"Instagram está reintentando: {nombre}", "id": p["id"]})
        elif p["estado"] == "pending" and p["dt"] < now - dt.timedelta(minutes=30):
            out.append({"nivel": "rojo", "texto": f"Lleva más de 30 min sin salir: {nombre}", "id": p["id"]})
        if p["fb_estado"] in ("missed", "error"):
            out.append({"nivel": "rojo" if p["fb_estado"] == "missed" else "naranja",
                        "texto": f"Facebook {'no la publicó' if p['fb_estado'] == 'missed' else 'está reintentando'}: {nombre}", "id": p["id"]})
        if p.get("tt_estado") == "error":
            out.append({"nivel": "rojo", "texto": f"TikTok falló: {nombre}", "id": p["id"]})
    runs = db.cache_get("runs")[0] or []
    if runs and runs[0].get("resultado") not in (None, "success", "cancelled", "skipped"):
        out.append({"nivel": "rojo", "texto": "La última ejecución del publicador falló", "id": ""})
    cal = calendario()
    ocupados = {e["when"][:10] for e in cal if e.get("status") in ("pending", "published", "error")}
    vacios = [(now + dt.timedelta(days=i)).date().isoformat() for i in range(3)]
    vacios = [d for d in vacios if d not in ocupados]
    if vacios:
        out.append({"nivel": "naranja", "texto": "Días sin publicación (se cubrirán con vídeos de reserva): " + ", ".join(v[8:10] + "/" + v[5:7] for v in vacios), "id": ""})
    hace3 = (now - dt.timedelta(days=3)).date().isoformat()
    for linea in (_leer("informes/avisos.md", as_json=False) or "").splitlines():
        m = re.match(r"^\s*[-*]\s*\**(\d{4}-\d{2}-\d{2})\**\s*[:·—-]?\s*(.+)", linea)
        if m and m.group(1) >= hace3:
            out.append({"nivel": "azul", "texto": "Claude: " + m.group(2).replace("**", "")[:160], "id": ""})
    from . import blog, piloto  # 1.2
    out += piloto.alertas() + blog.alertas()
    s = ultima_sync()
    if gh.configurado() and s and time.time() - s > 15 * 60:
        out.append({"nivel": "naranja", "texto": "Hace más de 15 minutos que el panel no se sincroniza con GitHub", "id": ""})
    return out
