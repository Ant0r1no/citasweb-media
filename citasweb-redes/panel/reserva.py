"""Colchón de vídeos de reserva: si en las próximas 48 h queda un día sin publicación en Instagram/Facebook,
el servidor mete uno de reserva/indice.json en el calendario (así nunca hay un día vacío, aunque nadie haga nada)."""
import datetime as dt

from . import config, datos, db, gh

INDICE = "reserva/indice.json"


def _libres():
    data = datos._leer(INDICE) or []
    return [r for r in data if not r.get("usado_en")]


def rellenar_huecos():
    """Devuelve la lista de ids añadidos al calendario."""
    if not gh.configurado():
        return []
    now = datos.ahora()
    cal = datos.calendario()
    dias_ocupados = {e["when"][:10] for e in cal if e.get("status") in ("pending", "published", "error")}
    objetivos = []
    for i in range(3):
        d = (now + dt.timedelta(days=i)).date()
        if d.isoformat() in dias_ocupados:
            continue
        hora = next((h for h in config.HORAS_PUBLICACION
                     if dt.datetime.fromisoformat(f"{d.isoformat()}T{h}").replace(tzinfo=datos.TZ) > now + dt.timedelta(minutes=20)), None)
        if hora:
            objetivos.append(f"{d.isoformat()}T{hora}")
    if not objetivos:
        return []
    libres = _libres()
    if not libres:
        if db.ajuste("aviso_reserva_vacia") != now.date().isoformat():
            db.actividad("reserva", "⚠️ Hay días sin publicación y no quedan vídeos de reserva")
            db.poner_ajuste("aviso_reserva_vacia", now.date().isoformat())
        return []
    usados = []
    for when, r in zip(objetivos, libres):
        usados.append((when, r))

    def marcar(indice):
        for when, r in usados:
            for x in indice:
                if x["id"] == r["id"]:
                    x["usado_en"] = when[:10]
    gh.modificar_json(INDICE, marcar, "Reserva: vídeos usados para cubrir huecos")

    def anadir(c):
        ocupados = {e["when"][:10] for e in c if e.get("status") in ("pending", "published", "error")}
        for when, r in usados:
            if when[:10] in ocupados:
                continue
            c.append({"id": f"{when[:10]}-reserva-{r['id']}", "when": when, "type": "REELS",
                      "media": [config.RAW + r["video"]], "cover": config.RAW + r["cover"], "caption": r["caption"],
                      "ai": False, "status": "pending", "facebook": True, "reserva": True})
        c.sort(key=lambda x: x["when"])
    gh.modificar_json(datos.CAL, anadir, "Panel: hueco cubierto con un vídeo de reserva")
    ids = [f"{w[:10]}-reserva-{r['id']}" for w, r in usados]
    for i in ids:
        db.actividad("reserva", f"Día sin publicación cubierto con un vídeo de reserva: {i}")
    return ids


def estado():
    data = datos._leer(INDICE) or []
    return {"total": len(data), "libres": sum(1 for r in data if not r.get("usado_en"))}
