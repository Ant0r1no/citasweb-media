"""Piloto automático y respuestas a comentarios (1.2), vistos desde el servidor.

Los interruptores viven en el repositorio (piloto/config.json) para que los lean los flujos de
GitHub. El servidor los cambia, mira cuántos días hay cubiertos y lanza el flujo piloto.yml cuando
quedan menos de "cobertura_minima_dias".
"""
import datetime as dt
import time

from . import config, datos, db, gh

DEFAULT = {"respuestas": False, "max_respuestas": 10, "piloto": False, "horizonte_dias": 21,
           "cobertura_minima_dias": 14, "por_ejecucion": 3, "ia": False, "ia_tope_eur": 5,
           "ia_modelo": "claude-haiku-5-5", "ia_precio_entrada": 1.0, "ia_precio_salida": 5.0}
NOMBRES = {"respuestas": "Respuestas a comentarios", "piloto": "Piloto automático", "ia": "IA (API de Claude)"}
ESPERA = 6 * 3600   # como mucho un lanzamiento del piloto cada 6 h


def ajustes():
    return {**DEFAULT, **(datos._leer(config.PILOTO_CONFIG) or {})}


def poner(clave, valor):
    if clave not in NOMBRES:
        raise ValueError("Ajuste desconocido")

    def cambio(cfg):
        cfg[clave] = bool(valor)
    gh.modificar_json(config.PILOTO_CONFIG, cambio, f"Panel: {clave} {'activado' if valor else 'desactivado'}")
    gh.leer_archivo(config.PILOTO_CONFIG)
    db.actividad("piloto", f"{NOMBRES[clave]}: {'activado' if valor else 'apagado'}")


def _ocupado(e):
    if e.get("origen") in ("blog", "blog-historia") or e.get("type") == "STORIES":
        return False  # las del blog de los lunes van además de la diaria
    return e.get("status") not in ("hold", "missed") and not (e.get("status") == "error" and e.get("tries", 0) >= 3)


def cobertura(cal=None):
    """Días seguidos cubiertos desde mañana en Instagram/Facebook."""
    cal = datos.calendario() if cal is None else cal
    llenos = {e.get("when", "")[:10] for e in cal if _ocupado(e)}
    hoy = datos.ahora().date()
    n = 0
    while (hoy + dt.timedelta(days=n + 1)).isoformat() in llenos and n < 400:
        n += 1
    return n


def respuestas(n=20):
    d = datos._leer(config.RESPUESTAS) or {}
    lista = sorted(d.get("respondidos", {}).items(), key=lambda kv: kv[1].get("ts", ""), reverse=True)
    return {"ultimo": d.get("ultimo"), "resultado": d.get("ultimo_resultado") or {}, "bloqueo": d.get("bloqueo") or {},
            "lista": [dict(v, id=k) for k, v in lista[:n]], "total": len(lista)}


def lanzar(motivo):
    gh.lanzar_workflow(config.WORKFLOW_PILOTO)
    db.poner_ajuste("ultimo_piloto", str(time.time()))
    db.actividad("piloto", "Piloto lanzado: " + motivo)


def en_marcha():
    runs = db.cache_get("runs_piloto")[0] or []
    return any(r["estado"] in ("queued", "in_progress", "waiting", "requested", "pending") for r in runs)


def revisar():
    """Lo llama el worker: si el piloto está encendido y hay poco calendario, lo lanza."""
    cfg = ajustes()
    if not cfg.get("piloto"):
        return False
    cob = cobertura()
    if cob >= int(cfg.get("cobertura_minima_dias", 14)):
        return False
    if time.time() - float(db.ajuste("ultimo_piloto", "0") or 0) < ESPERA or en_marcha():
        return False
    lanzar(f"solo quedan {cob} días cubiertos")
    return True


def estado():
    cfg = ajustes()
    return {"ajustes": cfg, "cobertura": cobertura(), "runs": db.cache_get("runs_piloto")[0] or [],
            "ultimo": float(db.ajuste("ultimo_piloto", "0") or 0), "respuestas": respuestas()}


def alertas():
    """Avisos propios de la 1.2 (se suman a los del panel)."""
    out = []
    try:
        cfg = ajustes()
        r = respuestas(0)
        for red, b in (r.get("bloqueo") or {}).items():
            if cfg.get("respuestas"):
                out.append({"nivel": "naranja", "texto": f"Respuestas a comentarios paradas en {'Instagram' if red == 'ig' else 'Facebook'}: {b.get('motivo', '')[:100]}", "id": ""})
        runs = db.cache_get("runs_piloto")[0] or []
        if cfg.get("piloto") and runs and runs[0].get("resultado") not in (None, "success", "cancelled", "skipped"):
            out.append({"nivel": "rojo", "texto": "La última ejecución del piloto automático falló", "id": ""})
        if cfg.get("piloto") and cobertura() < 3:
            out.append({"nivel": "rojo", "texto": "Quedan menos de 3 días de calendario aunque el piloto está encendido", "id": ""})
    except Exception:
        pass
    return out


def poner_tope(eur):
    eur = float(eur)
    if not 0 <= eur <= 100:
        raise ValueError("El tope debe estar entre 0 y 100 €")

    def cambio(cfg):
        cfg["ia_tope_eur"] = round(eur, 2)
    gh.modificar_json(config.PILOTO_CONFIG, cambio, f"Panel: tope de IA {eur} €")
    gh.leer_archivo(config.PILOTO_CONFIG)
    db.actividad("piloto", f"Tope de gasto de la IA: {eur} €/mes")
