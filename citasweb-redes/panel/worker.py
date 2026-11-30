"""Trabajo en segundo plano: sincroniza con GitHub, lanza el publicador a su hora y sube el buzón."""
import datetime as dt
import json
import re
import shutil
import signal
import time

from . import blog, config, datos, db, gh, piloto, reserva, telegram, tiktok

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
    for path, as_json in ((datos.CAL, True), (datos.TIKTOK, True), (datos.VOZ, True), (datos.ESTADO, False), (reserva.INDICE, True), ("informes/avisos.md", False),
                          (config.PILOTO_CONFIG, True), (config.RESPUESTAS, True), ("piloto/ia_uso.json", True)):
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
    try:
        db.cache_put("runs_piloto", gh.ejecuciones(5, config.WORKFLOW_PILOTO))
    except gh.GitHubError as e:
        log(f"sync runs piloto: {e}")
    for p in sorted([p for p in paths if re.match(r"(informes|seguir)/\d{4}-\d{2}-\d{2}[^/]*\.md$", p)], reverse=True)[:12]:
        try:
            gh.leer_archivo(p, as_json=False)
        except gh.GitHubError as e:
            log(f"sync {p}: {e}")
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
        fb = (e.get("facebook") is not False and e.get("fb_status", "pending") in ("pending", "error") and e.get("fb_tries", 0) < 3
              and "Facebook sin conectar" not in datos.estado_md())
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


def publicar_tiktok():
    """TikTok directo desde el servidor: entradas del calendario con "tiktok": true."""
    if not tiktok.configurado() or not tiktok.conectado():
        return
    now = datos.ahora()
    for e in datos.calendario():
        if not e.get("tiktok"):
            continue
        st = e.get("tt_status", "pending")
        try:
            when = dt.datetime.fromisoformat(e["when"][:16]).replace(tzinfo=datos.TZ)
        except (KeyError, ValueError):
            continue
        if st == "processing" and e.get("tt_publish_id"):
            try:
                estado, fallo, ids = tiktok.estado_publicacion(e["tt_publish_id"])
            except tiktok.TikTokError as ex:
                log(f"tiktok estado {e['id']}: {ex}")
                continue
            if estado == "PUBLISH_COMPLETE":
                _tt_actualizar(e["id"], tt_status="published", tt_post_id=(ids or [""])[0],
                               tt_published_at=now.isoformat(timespec="minutes"))
                db.actividad("tiktok", f"Publicado en TikTok: {e['id']}")
            elif estado == "FAILED":
                _tt_actualizar(e["id"], tt_status="error", tt_error=fallo or "TikTok rechazó el vídeo", tt_tries=e.get("tt_tries", 0) + 1)
                db.actividad("tiktok", f"TikTok rechazó {e['id']}: {fallo}")
            continue
        if st not in ("pending", "error") or e.get("tt_tries", 0) >= 3 or e.get("status") == "hold":
            continue
        if when > now or now - when > MAX_TARDE:
            continue
        video = next((m for m in e.get("media", []) if m.endswith(".mp4")), "")
        if not video:
            continue
        try:
            pid, priv = tiktok.publicar(video, e.get("tt_caption") or e.get("caption", ""), ia=bool(e.get("ai")))
            _tt_actualizar(e["id"], tt_status="processing", tt_publish_id=pid, tt_privacy=priv)
            db.actividad("tiktok", f"Subido a TikTok: {e['id']}" + (" (privado)" if priv == "SELF_ONLY" else ""))
            log(f"tiktok {e['id']}: subido ({priv})")
        except Exception as ex:
            msg = str(ex)
            if "unaudited_client" in msg:
                msg = "TikTok aún no ha aprobado la app: hasta entonces no deja publicar en una cuenta pública"
            _tt_actualizar(e["id"], tt_status="error", tt_error=msg[:300], tt_tries=e.get("tt_tries", 0) + 1)
            log(f"tiktok {e['id']}: {ex}")
        break  # una subida por vuelta


def _tt_actualizar(pid, **campos):
    def cambio(cal):
        for x in cal:
            if x.get("id") == pid:
                x.update(campos)
    gh.modificar_json(datos.CAL, cambio, f"Panel: TikTok {pid} → {campos.get('tt_status')}")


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
            nota.update(json.loads(f.get("extra") or "{}"))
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
                    if reserva.rellenar_huecos():
                        gh.leer_archivo(datos.CAL)
                    if piloto.revisar():
                        log("piloto lanzado")
                    try:
                        b = blog.revisar()
                        if b:
                            log("blog: " + b)
                    except gh.GitHubError as e:
                        log(f"blog: {e}")
                    try:
                        telegram.avisar()
                    except telegram.TelegramError as e:
                        log(f"telegram: {e}")
                revisar_publicaciones()
                publicar_tiktok()
                subir_buzon()
            except Exception as e:  # nunca tirar el worker por un fallo puntual de red
                log(f"error en la vuelta: {e.__class__.__name__}: {e}")
        for _ in range(INTERVALO):
            if PARAR:
                break
            time.sleep(1)
    log("worker detenido")
