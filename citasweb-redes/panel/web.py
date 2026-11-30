import datetime as dt
import json
import time
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

from . import __version__, acciones, auth, config, datos, db, gh, graficos, ia, mcp, md, piloto, reserva, telegram, tiktok

RAIZ = Path(__file__).resolve().parent.parent
EXT_OK = {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".opus", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic",
          ".mp4", ".mov", ".webm", ".m4v", ".txt", ".pdf"}
TIPOS = {"serie": "Serie de varios días", "idea": "Idea para una publicación", "audio": "Audio con mi voz para un vídeo",
         "musica": "Música para los vídeos", "foto": "Fotos para usar en vídeos", "video": "Vídeo grabado por mí", "otro": "Otra cosa"}
ESTADOS = {"pending": ("Programada", "azul"), "published": ("Publicada", "verde"), "error": ("Reintentando", "naranja"),
           "missed": ("No salió", "rojo"), "hold": ("Pausada", "gris"), "draft": ("Borrador", "gris")}


def _alertas_seguras():
    try:
        return datos.alertas()
    except Exception as e:  # si el repositorio cambia de formato, el panel sigue funcionando
        return [{"nivel": "rojo", "texto": f"No se pueden leer los datos del repositorio ({e.__class__.__name__})", "id": ""}]


def create_app():
    app = Flask(__name__, static_folder=str(RAIZ / "static"), static_url_path="/static",
                template_folder=str(RAIZ / "panel" / "templates"))
    app.secret_key = config.SECRET_KEY or __import__("secrets").token_hex(32)
    app.config.update(MAX_CONTENT_LENGTH=config.SUBIDA_MAX_MB * 1024 * 1024 * 4, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=config.URL_PUBLICA.startswith("https://"),
                      PERMANENT_SESSION_LIFETIME=dt.timedelta(days=14))
    db.migrar()
    app.register_blueprint(mcp.bp)

    @app.context_processor
    def ctx():
        return {"version": __version__, "csrf": session.get("csrf", ""), "ESTADOS": ESTADOS, "fmt": datos.fmt_fecha,
                "ahora": datos.ahora(), "sync": datos.ultima_sync(), "gh_ok": gh.configurado(), "repo": config.GITHUB_REPO,
                "seccion": request.endpoint, "alertas": _alertas_seguras() if auth.dentro() else []}

    @app.template_filter("hace")
    def hace(ts):
        if not ts:
            return "nunca"
        s = int(time.time() - float(ts))
        if s < 90:
            return "hace un momento"
        if s < 3600:
            return f"hace {s // 60} min"
        if s < 86400:
            return f"hace {s // 3600} h"
        return f"hace {s // 86400} días"

    @app.template_filter("iso_hace")
    def iso_hace(s):
        try:
            return hace(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
        except Exception:
            return s

    @app.route("/healthz")
    def healthz():
        if not db.ok():
            return jsonify(ok=False, bd="error"), 503
        return jsonify(ok=True, version=__version__)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not auth.hay_clave():
            return render_template("login.html", sin_clave=True)
        if request.method == "POST":
            if auth.bloqueado():
                flash("Demasiados intentos. Espera 15 minutos.", "error")
            elif auth.comprobar(request.form.get("clave", "")):
                auth.iniciar()
                db.actividad("acceso", "Entrada al panel")
                sig = request.args.get("siguiente", "/")
                ok_sig = sig.startswith("/") and not sig.startswith(("//", "/\\")) and "\\" not in sig
                return redirect(sig if ok_sig else "/")
            else:
                flash("Contraseña incorrecta.", "error")
        return render_template("login.html", sin_clave=False)

    @app.route("/salir", methods=["POST"])
    @auth.requiere
    def salir():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/")
    @auth.requiere
    def inicio():
        r = datos.resumen()
        hoy_ig = sum(1 for c in r["cobertura"] if c["ig"])
        return render_template("inicio.html", r=r, res=reserva.estado(), ultimo_informe=(datos.informes() or [None])[0], chart=graficos.barras_meses(r["meses"]),
                               ring=graficos.anillo(hoy_ig, 60, f"{hoy_ig}/60"), conex=datos.estado_conexiones(),
                               actividad=db.ultimas_actividades(8), runs=(db.cache_get("runs")[0] or [])[:5])

    @app.route("/calendario")
    @auth.requiere
    def calendario():
        ym = request.args.get("mes") or datos.ahora().strftime("%Y-%m")
        try:
            dt.date.fromisoformat(ym + "-01")
        except ValueError:
            abort(404)
        vista = request.args.get("vista", "mes")
        lista = [p for p in datos.publicaciones() if p["when"].startswith(ym)] if vista == "lista" else []
        return render_template("calendario.html", g=datos.mes_grid(ym), vista=vista, lista=lista)

    @app.route("/publicacion/<pid>")
    @auth.requiere
    def publicacion(pid):
        p = datos.por_id(pid)
        if not p:
            abort(404)
        return render_template("publicacion.html", p=p, horas=config.HORAS_PUBLICACION,
                               editable=p["origen"] == "calendario" and p["estado"] in acciones.EDITABLE,
                               ia_activa=ia.activa(), sugerido=session.pop("sugerido_" + pid, None))

    @app.route("/publicacion/<pid>/sugerir", methods=["POST"])
    @auth.requiere
    def sugerir_texto(pid):
        p = datos.por_id(pid)
        if not p:
            abort(404)
        try:
            session["sugerido_" + pid] = ia.sugerir_texto(p)
            flash("La IA ha propuesto un texto nuevo. Revísalo y guarda si te gusta.", "ok")
        except ia.IAError as e:
            flash(str(e), "error")
        return redirect(url_for("publicacion", pid=pid))

    def _accion(fn, ok_msg, destino):
        try:
            fn()
            flash(ok_msg, "ok")
        except (ValueError, gh.GitHubError) as e:
            flash(str(e), "error")
        return redirect(destino)

    @app.route("/publicacion/<pid>/publicar", methods=["POST"])
    @auth.requiere
    def publicar(pid):
        return _accion(lambda: acciones.publicar_ahora(pid), "Publicador lanzado: en 1-2 minutos estará publicada.",
                       url_for("publicacion", pid=pid))

    @app.route("/publicacion/<pid>/pausar", methods=["POST"])
    @auth.requiere
    def pausar(pid):
        p = request.form.get("pausar") == "1"
        return _accion(lambda: acciones.pausar(pid, p), "Publicación pausada." if p else "Publicación reactivada.",
                       url_for("publicacion", pid=pid))

    @app.route("/publicacion/<pid>/editar", methods=["POST"])
    @auth.requiere
    def editar(pid):
        f = request.form
        return _accion(lambda: acciones.editar(pid, f.get("fecha") or None, f.get("hora") or None, f.get("texto")),
                       "Cambios guardados en el calendario.", url_for("publicacion", pid=pid))

    @app.route("/buzon", methods=["GET", "POST"])
    @auth.requiere
    def buzon():
        if request.method == "POST":
            tipo = request.form.get("tipo", "idea")
            nota = (request.form.get("nota") or "").strip()
            archivos = [a for a in request.files.getlist("archivos") if a and a.filename]
            if tipo not in TIPOS:
                tipo = "otro"
            if not nota and not archivos:
                flash("Escribe algo o adjunta un archivo.", "error")
                return redirect(url_for("buzon"))
            extra = {"redes": [r for r in request.form.getlist("redes") if r in ("instagram", "facebook", "tiktok")]}
            try:
                if request.form.get("dias"):
                    extra["dias"] = max(1, min(90, int(request.form["dias"])))
                if request.form.get("inicio"):
                    extra["inicio"] = dt.date.fromisoformat(request.form["inicio"]).isoformat()
            except ValueError:
                flash("Revisa los días o la fecha de inicio.", "error")
                return redirect(url_for("buzon"))
            if not archivos:
                return _accion(lambda: acciones.nueva_idea(nota, tipo, extra), "Enviado. Claude lo pondrá en marcha en su próxima revisión.", url_for("buzon"))
            carpeta = acciones.nueva_carpeta(nota or archivos[0].filename)
            destino = config.UPLOAD_DIR / carpeta
            destino.mkdir(parents=True, exist_ok=True)
            nombres = []
            for a in archivos[:10]:
                nombre = secure_filename(a.filename) or "archivo"
                if Path(nombre).suffix.lower() not in EXT_OK:
                    flash(f"Tipo de archivo no admitido: {a.filename}", "error")
                    continue
                a.save(destino / nombre)
                if (destino / nombre).stat().st_size > config.SUBIDA_MAX_MB * 1024 * 1024:
                    (destino / nombre).unlink()
                    flash(f"{a.filename} pasa de {config.SUBIDA_MAX_MB} MB.", "error")
                    continue
                nombres.append(nombre)
            if not nombres:
                return redirect(url_for("buzon"))
            with db.conn() as c:
                c.execute("INSERT INTO subidas (ts, carpeta, tipo, nota, archivos, extra) VALUES (?, ?, ?, ?, ?, ?)",
                          (time.time(), carpeta, tipo, nota, json.dumps(nombres), json.dumps(extra)))
            db.actividad("buzon", f"Archivos recibidos: {', '.join(nombres)}")
            flash("Recibido. Se sube al repositorio en menos de un minuto y Claude lo procesará en su próxima revisión.", "ok")
            return redirect(url_for("buzon"))
        return render_template("buzon.html", items=datos.buzon(), tipos=TIPOS, hoy=datos.ahora().date().isoformat())

    @app.route("/recursos")
    @auth.requiere
    def recursos():
        return render_template("recursos.html", r=datos.recursos(), filtro=request.args.get("tipo", ""))

    @app.route("/conexiones")
    @auth.requiere
    def conexiones():
        ok, msg = gh.comprobar()
        mcp_url = (config.URL_PUBLICA or request.host_url.rstrip("/")) + "/mcp?clave=" + config.MCP_TOKEN if config.MCP_TOKEN else ""
        with db.conn() as c:
            lanz = [dict(r) for r in c.execute("SELECT * FROM lanzamientos ORDER BY id DESC LIMIT 8")]
        tt_user = {}
        try:
            tt_user = json.loads(db.ajuste("tiktok_usuario") or "{}")
        except ValueError:
            pass
        return render_template("conexiones.html", gh_estado=(ok, msg), conex=datos.estado_conexiones(), mcp_url=mcp_url,
                               runs=db.cache_get("runs")[0] or [], lanz=lanz, horas=config.HORAS_PUBLICACION,
                               tt={"configurado": tiktok.configurado(), "conectado": tiktok.conectado(), "usuario": tt_user,
                                   "redirect": tiktok.redirect_uri()}, res=reserva.estado(),
                               tg={"configurado": telegram.configurado()})

    @app.route("/conexiones/telegram", methods=["POST"])
    @auth.requiere
    def telegram_probar():
        def f():
            try:
                telegram.enviar("✅ CitasWeb Redes: los avisos del panel llegarán a este chat.")
            except telegram.TelegramError as e:
                raise ValueError(str(e))
        return _accion(f, "Mensaje de prueba enviado a Telegram.", url_for("conexiones"))

    @app.route("/piloto")
    @auth.requiere
    def piloto_ver():
        return render_template("piloto.html", p=piloto.estado(), ia=ia.estado())

    @app.route("/piloto/tope", methods=["POST"])
    @auth.requiere
    def piloto_tope():
        return _accion(lambda: piloto.poner_tope(request.form.get("tope", "5").replace(",", ".")),
                       "Tope de gasto de la IA guardado.", url_for("piloto_ver"))

    @app.route("/piloto/ajuste", methods=["POST"])
    @auth.requiere
    def piloto_ajuste():
        clave, valor = request.form.get("clave", ""), request.form.get("valor") == "1"
        nombre = piloto.NOMBRES.get(clave, "Ajuste")
        return _accion(lambda: piloto.poner(clave, valor), f"{nombre}: {'activado' if valor else 'apagado'}.", url_for("piloto_ver"))

    @app.route("/piloto/lanzar", methods=["POST"])
    @auth.requiere
    def piloto_lanzar():
        return _accion(lambda: piloto.lanzar("lanzado a mano desde el panel"),
                       "Piloto lanzado: en unos minutos aparecerán los vídeos nuevos en el calendario.", url_for("piloto_ver"))

    @app.route("/conexiones/sincronizar", methods=["POST"])
    @auth.requiere
    def sincronizar():
        from . import worker
        return _accion(worker.sincronizar, "Datos actualizados desde GitHub.", url_for("conexiones"))

    @app.route("/conexiones/lanzar", methods=["POST"])
    @auth.requiere
    def lanzar():
        def f():
            from . import worker
            ok, det = worker.lanzar("lanzado a mano desde el panel")
            if not ok:
                raise gh.GitHubError(det)
        return _accion(f, "Publicador lanzado.", url_for("conexiones"))

    @app.route("/informes")
    @auth.requiere
    def informes():
        lista = datos.informes()
        sel = request.args.get("fecha") or (lista[0]["fecha"] if lista else "")
        actual = next((i for i in lista if i["fecha"] == sel), None)
        return render_template("informes.html", lista=lista, actual=actual, html=md.render(actual["texto"]) if actual else "")

    @app.route("/seguir")
    @auth.requiere
    def seguir():
        f = request.args.get("fecha")
        s_ = datos.seguir_fecha(f) if f else datos.seguir()
        hechos = set()
        with db.conn() as c:
            hechos = {r["url"] for r in c.execute("SELECT url FROM seguidos")}
        cuentas = []
        if s_:
            red = ""
            for linea in s_["texto"].splitlines():
                l = linea.lower()
                if l.startswith("#") and "instagram" in l:
                    red = "ig"
                elif l.startswith("#") and "facebook" in l:
                    red = "fb"
                for u in md.enlaces(linea):
                    nombre = linea.split("http")[0].strip(" -*0123456789.|:–—").replace("**", "").strip() or u
                    cuentas.append({"url": u.rstrip(".,;"), "nombre": nombre[:90], "red": red or ("ig" if "instagram.com" in u else "fb"),
                                    "hecho": u.rstrip(".,;") in hechos})
        return render_template("seguir.html", s=s_, cuentas=cuentas)

    @app.route("/seguir/marcar", methods=["POST"])
    @auth.requiere
    def seguir_marcar():
        url = request.form.get("url", "")[:500]
        with db.conn() as c:
            if request.form.get("hecho") == "1":
                c.execute("INSERT OR REPLACE INTO seguidos (url, ts) VALUES (?, ?)", (url, time.time()))
            else:
                c.execute("DELETE FROM seguidos WHERE url = ?", (url,))
        return jsonify(ok=True)

    @app.route("/tiktok/conectar", methods=["POST"])
    @auth.requiere
    def tiktok_conectar():
        if not tiktok.configurado():
            flash("Faltan las variables TIKTOK_CLIENT_KEY y TIKTOK_CLIENT_SECRET en el Gestor.", "error")
            return redirect(url_for("conexiones"))
        if not config.URL_PUBLICA.startswith("https://"):
            flash("Para conectar TikTok hace falta la variable PANEL_URL_PUBLICA con https.", "error")
            return redirect(url_for("conexiones"))
        return redirect(tiktok.url_conectar())

    @app.route("/tiktok/callback")
    @auth.requiere
    def tiktok_callback():
        if request.args.get("error"):
            flash("TikTok no dio permiso: " + request.args.get("error_description", request.args["error"]), "error")
        else:
            try:
                tiktok.intercambiar_codigo(request.args.get("code", ""), request.args.get("state", ""))
                flash("TikTok conectado. Las publicaciones con TikTok se subirán desde el servidor.", "ok")
            except (tiktok.TikTokError, Exception) as e:
                flash(f"No se pudo conectar TikTok: {e}", "error")
        return redirect(url_for("conexiones"))

    @app.route("/tiktok/desconectar", methods=["POST"])
    @auth.requiere
    def tiktok_desconectar():
        tiktok.desconectar()
        flash("TikTok desconectado.", "ok")
        return redirect(url_for("conexiones"))

    @app.errorhandler(404)
    def no(e):
        return render_template("error.html", titulo="No encontrado", texto="Esa página no existe."), 404

    @app.errorhandler(413)
    def grande(e):
        flash(f"Los archivos pasan del máximo permitido ({config.SUBIDA_MAX_MB} MB cada uno).", "error")
        return redirect(url_for("buzon"))

    return app
