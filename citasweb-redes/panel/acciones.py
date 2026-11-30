"""Acciones que cambian el repositorio; las usan el panel y el conector de Claude."""
import datetime as dt
import json
import re
import secrets

from . import config, datos, db, gh

EDITABLE = ("pending", "error", "hold")


def _buscar(cal, pid):
    for e in cal:
        if e.get("id") == pid:
            return e
    raise ValueError("No existe esa publicación en el calendario.")


def pausar(pid, pausar=True):
    def cambio(cal):
        e = _buscar(cal, pid)
        if e.get("status") not in EDITABLE:
            raise ValueError("Solo se pueden pausar publicaciones que aún no han salido.")
        e["status"] = "hold" if pausar else "pending"
    gh.modificar_json(datos.CAL, cambio, f"Panel: {'pausar' if pausar else 'reactivar'} {pid}")
    db.actividad("calendario", f"{'Pausada' if pausar else 'Reactivada'}: {pid}")


def editar(pid, fecha=None, hora=None, texto=None):
    if hora and hora not in config.HORAS_PUBLICACION:
        raise ValueError("Hora no válida. Usa una de: " + ", ".join(config.HORAS_PUBLICACION))
    if fecha:
        dt.date.fromisoformat(fecha)

    def cambio(cal):
        e = _buscar(cal, pid)
        if e.get("status") not in EDITABLE:
            raise ValueError("Esa publicación ya ha salido; no se puede cambiar.")
        if fecha or hora:
            f = fecha or e["when"][:10]
            h = hora or e["when"][11:16]
            nuevo = dt.datetime.fromisoformat(f"{f}T{h}").replace(tzinfo=datos.TZ)
            if nuevo < datos.ahora():
                raise ValueError("La nueva fecha ya ha pasado.")
            e["when"] = f"{f}T{h}"
            for k in ("tries", "fb_tries", "error"):
                e.pop(k, None)
            if e.get("status") == "error":
                e["status"] = "pending"
        if texto is not None:
            if not texto.strip():
                raise ValueError("El texto no puede quedar vacío.")
            if len(texto) > 2200:
                raise ValueError("Instagram admite como mucho 2200 caracteres.")
            e["caption"] = texto.replace("\r\n", "\n")
        cal.sort(key=lambda x: x["when"])
    gh.modificar_json(datos.CAL, cambio, f"Panel: editar {pid}")
    db.actividad("calendario", f"Editada: {pid}")


def publicar_ahora(pid):
    e = next((x for x in datos.calendario() if x.get("id") == pid), None)
    if not e:
        raise ValueError("No existe esa publicación en el calendario.")
    if e.get("status") == "published" and (e.get("facebook") is False or e.get("fb_status") == "published"):
        raise ValueError("Ya está publicada en todas sus redes.")
    gh.lanzar_publicador(pid)
    db.poner_ajuste("ultimo_lanzamiento", str(__import__("time").time()))
    db.actividad("publicador", f"Publicar ahora: {pid}")


def slug(texto, n=40):
    t = texto.lower()
    for a, b in zip("áéíóúüñ", "aeiouun"):
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:n].strip("-") or "entrada"


def nueva_carpeta(titulo):
    return datos.ahora().strftime("%Y-%m-%d-%H%M") + "-" + slug(titulo) + "-" + secrets.token_hex(2)


def nueva_idea(texto, tipo="idea", extra=None):
    if not texto.strip():
        raise ValueError("Escribe la idea.")
    carpeta = nueva_carpeta(texto)
    nota = {"fecha": datos.ahora().strftime("%Y-%m-%dT%H:%M"), "tipo": tipo, "nota": texto.strip(), "archivos": [],
            "estado": "pendiente", "respuesta": ""}
    nota.update(extra or {})
    gh.escribir_archivo(f"buzon/{carpeta}/nota.json", (json.dumps(nota, ensure_ascii=False, indent=1) + "\n").encode(),
                        f"Buzón: nueva idea {carpeta}")
    db.actividad("buzon", f"Nueva idea: {texto.strip()[:60]}")
    return carpeta


def responder_buzon(carpeta, estado, respuesta=""):
    if estado not in ("pendiente", "en proceso", "hecho", "descartado"):
        raise ValueError("Estado no válido (pendiente, en proceso, hecho o descartado).")

    def cambio(n):
        if n is None:
            raise ValueError("No existe esa entrada del buzón.")
        n["estado"] = estado
        if respuesta:
            n["respuesta"] = respuesta
        n["actualizado"] = datos.ahora().strftime("%Y-%m-%dT%H:%M")
    gh.modificar_json(f"buzon/{carpeta}/nota.json", cambio, f"Buzón: {carpeta} → {estado}")
    db.actividad("buzon", f"Buzón «{carpeta}»: {estado}")
