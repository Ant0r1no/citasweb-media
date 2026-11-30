"""Conector MCP (HTTP) para que Claude vea y gestione el panel desde claude.ai.
Dirección: <PANEL_URL_PUBLICA>/mcp?clave=<PANEL_MCP_TOKEN> (no la compartas). La clave va en la consulta para que
no aparezca en el registro de accesos (gunicorn solo registra la ruta). También vale la cabecera Authorization: Bearer."""
import hmac
import json

from flask import Blueprint, Response, jsonify, request

from . import __version__, acciones, config, datos, piloto

bp = Blueprint("mcp", __name__)
PROTOCOLOS = ("2025-06-18", "2025-03-26", "2024-11-05")


def _pub(p):
    return {k: p[k] for k in ("id", "when", "tipo", "estado", "redes", "permalink", "fb_estado", "fb_permalink", "stats")} | \
        {"texto": p["caption"][:400], "video": p["video"]}


HERRAMIENTAS = [
    {"name": "estado_panel", "description": "Resumen del panel de redes de CitasWeb: próxima publicación, pendientes, problemas, días sin cubrir en los próximos 60 días, hasta cuándo hay calendario en cada red y estado de las conexiones.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ver_calendario", "description": "Publicaciones (Instagram+Facebook del calendario y TikTok de Metricool) entre dos fechas AAAA-MM-DD.",
     "inputSchema": {"type": "object", "properties": {"desde": {"type": "string"}, "hasta": {"type": "string"}}, "required": ["desde", "hasta"]}},
    {"name": "ver_buzon", "description": "Entradas del buzón (ideas, audios e imágenes que el dueño ha subido desde el panel) con su estado.",
     "inputSchema": {"type": "object", "properties": {"estado": {"type": "string", "description": "pendiente, en proceso, hecho, descartado o vacío para todas"}}}},
    {"name": "responder_buzon", "description": "Cambia el estado de una entrada del buzón y deja una respuesta para el dueño (qué se ha hecho con ella).",
     "inputSchema": {"type": "object", "properties": {"carpeta": {"type": "string"}, "estado": {"type": "string", "enum": ["pendiente", "en proceso", "hecho", "descartado"]},
                                                     "respuesta": {"type": "string"}}, "required": ["carpeta", "estado"]}},
    {"name": "nueva_idea", "description": "Añade una idea al buzón del panel.",
     "inputSchema": {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]}},
    {"name": "publicar_ahora", "description": "Lanza el publicador para una publicación concreta del calendario (Instagram+Facebook) aunque no sea su hora.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "pausar_publicacion", "description": "Pausa (pausar=true) o reactiva (pausar=false) una publicación pendiente del calendario.",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}, "pausar": {"type": "boolean"}}, "required": ["id", "pausar"]}},
    {"name": "ver_piloto", "description": "Estado del piloto automático (rellenar días vacíos con vídeos del banco de voz) y de las respuestas automáticas a comentarios: interruptores, días cubiertos, últimas ejecuciones y últimas respuestas.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ajustar_piloto", "description": "Enciende o apaga el piloto automático (clave=piloto), las respuestas a comentarios (clave=respuestas) o la IA opcional por API (clave=ia).",
     "inputSchema": {"type": "object", "properties": {"clave": {"type": "string", "enum": ["piloto", "respuestas", "ia"]}, "activo": {"type": "boolean"}}, "required": ["clave", "activo"]}},
]


def _llamar(nombre, a):
    if nombre == "estado_panel":
        r = datos.resumen()
        return {"proxima": _pub(r["proxima"]) if r["proxima"] else None, "pendientes": r["pendientes"],
                "publicadas_este_mes": r["publicadas_mes"], "problemas": [_pub(p) for p in r["problemas"]],
                "dias_sin_instagram_facebook_60d": r["huecos"], "calendario_ig_fb_hasta": r["hasta_ig"],
                "tiktok_hasta": r["hasta_tt"], "por_mes": r["meses"], "conexiones": datos.estado_conexiones(),
                "alertas": datos.alertas()}
    if nombre == "ver_calendario":
        d, h = a.get("desde", ""), a.get("hasta", "") + "T99"
        return [_pub(p) for p in datos.publicaciones() if d <= p["when"] <= h][:200]
    if nombre == "ver_buzon":
        est = a.get("estado") or ""
        return [x for x in datos.buzon() if not est or x["estado"] == est][:50]
    if nombre == "responder_buzon":
        acciones.responder_buzon(a["carpeta"], a["estado"], a.get("respuesta", ""))
        return {"ok": True}
    if nombre == "nueva_idea":
        return {"ok": True, "carpeta": acciones.nueva_idea(a["texto"])}
    if nombre == "publicar_ahora":
        acciones.publicar_ahora(a["id"])
        return {"ok": True, "aviso": "Publicador lanzado; tarda 1-2 minutos."}
    if nombre == "pausar_publicacion":
        acciones.pausar(a["id"], bool(a.get("pausar", True)))
        return {"ok": True}
    if nombre == "ver_piloto":
        from . import ia
        return {**piloto.estado(), "ia": ia.estado()}
    if nombre == "ajustar_piloto":
        piloto.poner(a["clave"], bool(a["activo"]))
        return {"ok": True}
    raise KeyError(nombre)


def _res(i, result=None, error=None):
    body = {"jsonrpc": "2.0", "id": i}
    if error:
        body["error"] = error
    else:
        body["result"] = result
    return body


@bp.route("/mcp", methods=["POST", "GET", "DELETE"])
def mcp():
    token = request.args.get("clave", "") or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not config.MCP_TOKEN or not hmac.compare_digest(token, config.MCP_TOKEN):
        return Response("No encontrado", status=404)
    if request.method != "POST":
        return Response(status=405, headers={"Allow": "POST"})
    try:
        msg = request.get_json(force=True)
    except Exception:
        return jsonify(_res(None, error={"code": -32700, "message": "JSON no válido"})), 400
    if isinstance(msg, list):
        out = [r for r in (_uno(m) for m in msg) if r is not None]
        return (jsonify(out), 200) if out else Response(status=202)
    r = _uno(msg)
    return (jsonify(r), 200) if r is not None else Response(status=202)


def _uno(m):
    metodo, i = m.get("method"), m.get("id")
    if i is None:  # notificación
        return None
    if metodo == "initialize":
        pv = (m.get("params") or {}).get("protocolVersion")
        return _res(i, {"protocolVersion": pv if pv in PROTOCOLOS else PROTOCOLOS[0],
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "citasweb-redes", "version": __version__},
                        "instructions": "Panel de redes de CitasWeb. Úsalo para ver el calendario de Instagram, Facebook y TikTok, "
                                        "el buzón de ideas y archivos del dueño, y para publicar o pausar publicaciones."})
    if metodo == "ping":
        return _res(i, {})
    if metodo == "tools/list":
        return _res(i, {"tools": HERRAMIENTAS})
    if metodo == "tools/call":
        p = m.get("params") or {}
        try:
            out = _llamar(p.get("name"), p.get("arguments") or {})
            return _res(i, {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, default=str)}], "isError": False})
        except KeyError as e:
            return _res(i, error={"code": -32602, "message": f"Herramienta o dato desconocido: {e}"})
        except Exception as e:
            return _res(i, {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True})
    return _res(i, error={"code": -32601, "message": f"Método no soportado: {metodo}"})
