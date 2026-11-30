"""Trabajo en segundo plano: sincroniza con GitHub, lanza el publicador a su hora y sube el buzón."""
import datetime as dt
import json
import re
import shutil
import signal
import time

from . import config, datos, db, gh

PARAR = False
INTERVALO = 30          # segundos entre vueltas
SYNC_CADA = 120         # sincronización con GitHub
ESPERA_RELANZAR = 8 * 60
MAX_TARDE = dt.timedelta(hours=12)   # igual que el publicador


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def _parar(*_):
    global PARAR
    PARAR = True
    log("SIGTERM recibido: terminando la vuelta actual y saliendo")


def sincronizar():
    for path, as_json in ((datos.CAL, True), (datos.TIKTOK, True), (datos.VOZ, True), (datos.ESTADO, False)):
        try:
            gh.leer_archivo(path, as_json=as_json)
        except gh.GitHubError as e:
            log(f"sync {path}: {e}")
    paths = gh.arbol()
    notas = db.cache_get("buzon_notas")[0] or {}
    carpetas = sorted({m.group(1) for p in paths for m in [re.match(r"buzon/([^/]+)/nota\.json$", p)] if m}, reverse=True)[:60]
    for c in carpetas:
        try:
            n, _ = gh.leer_archivo(f"buzon/{c}/nota.json")
            if n:
                antes = (notas.get(c) or {}).get("estado")
                notas[c] = n
                if antes and antes != n.get("estado"):
                    db.actividad("buzon", f"Buzón «{c}»: {n.get('estado')}")
        except (gh.GitHubError, ValueError) as e:
            log(f"sync buzon/{c}: {e}")
    db.cache_put("buzon_notas", notas)
    try:
        db.cache_put("runs", gh.ejecuciones(10))
    except gh.GitHubError as e:
        log(f"sync runs: {e}")
    db.poner_ajuste("ultima_sync", str(time.time()))


def pendientes_vencidas(now):
    out = []
    for e in datos.calendario():
        try:
            when = dt.datetime.fromisoformat(e["when"][:16]).replace(tzinfo=datos.TZ)
        except (KeyError, ValueError):
            continue
        if when > now or now - when > MAX_TARDE or e.get("status") == "hold":
            continue
        ig = e.get("status", "pending") in ("pending", "error") and e.get("tries", 0) < 3
        fb = e.get("facebook") is not False and e.get("fb_status", "pending") in ("pending", "error") and e.get("fb_tries", 0) < 3
        if ig or fb:
            out.append(e["id"])
    return out


def en_marcha():
    runs = db.cache_get("runs")[0] or []
    return any(r["estado"] in ("queued", "in_progress", "waiting", "requested", "pending") for r in runs)


def lanzar(motivo, only_id=""):
    ok, detalle = True, ""
    try:
        gh.lanzar_publicador(only_id)
    except gh.GitHubError as e:
        ok, detalle = False, str(e)
    with db.conn() as c:
        c.execute("INSERT INTO lanzamientos (ts, motivo, ok, detalle) VALUES (?, ?, ?, ?)", (time.time(), motivo, int(ok), detalle))
    db.poner_ajuste("ultimo_lanzamiento", str(time.time()))
    db.actividad("publicador", ("Publicador lanzado: " if ok else "Fallo al lanzar el publicador: ") + motivo + (f" ({detalle})" if detalle else ""))
    log(f"lanzar publicador ({motivo}): {'ok' if ok else detalle}")
    return ok, detalle


def revisar_publicaciones():
    now = datos.ahora()
    due = pendientes_vencidas(now)
    if not due:
        return
    ultimo = float(db.ajuste("ultimo_lanzamiento", "0") or 0)
    if time.time() - ultimo < ESPERA_RELANZAR or en_marcha():
        return
    lanzar("toca publicar " + ", ".join(due[:3]) + ("…" if len(due) > 3 else ""))


def subir_buzon():
    with db.conn() as c:
        filas = [dict(r) for r in c.execute("SELECT * FROM subidas WHERE estado = 'en cola' ORDER BY id LIMIT 3")]
    for f in filas:
        carpeta = f["carpeta"]
        local = config.UPLOAD_DIR / carpeta
        try:
            for nombre in json.loads(f["archivos"]):
                gh.escribir_archivo(f"buzon/{carpeta}/{nombre}", (local / nombre).read_bytes(), f"Buzón: {carpeta}/{nombre}")
            nota = {"fecha": datos.ahora().strftime("%Y-%m-%dT%H:%M"), "tipo": f["tipo"], "nota": f["nota"],
                    "archivos": json.loads(f["archivos"]), "estado": "pendiente", "respuesta": ""}
            gh.escribir_archivo(f"buzon/{carpeta}/nota.json", (json.dumps(nota, ensure_ascii=False, indent=1) + "\n").encode(),
                                f"Buzón: nueva entrada {carpeta}")
            with db.conn() as c:
                c.execute("UPDATE subidas SET estado = 'subido', error = NULL WHERE id = ?", (f["id"],))
            shutil.rmtree(local, ignore_errors=True)
            db.actividad("buzon", f"Subido al buzón: {carpeta}")
            log(f"buzón {carpeta}: subido")
        except (gh.GitHubError, OSError) as e:
            with db.conn() as c:
                c.execute("UPDATE subidas SET error = ? WHERE id = ?", (str(e)[:300], f["id"]))
            log(f"buzón {carpeta}: {e}")


def main():
    signal.signal(signal.SIGTERM, _parar)
    signal.signal(signal.SIGINT, _parar)
    db.migrar()
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    log("worker en marcha")
    ultima = 0.0
    while not PARAR:
        if gh.configurado():
            try:
                if time.time() - ultima >= SYNC_CADA:
                    sincronizar()
                    ultima = time.time()
                revisar_publicaciones()
                subir_buzon()
            except Exception as e:  # nunca tirar el worker por un fallo puntual de red
                log(f"error en la vuelta: {e.__class__.__name__}: {e}")
        for _ in range(INTERVALO):
            if PARAR:
                break
            time.sleep(1)
    log("worker detenido")
