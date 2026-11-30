"""Publicación directa en TikTok desde el servidor (Content Posting API oficial).

Requisitos: una app en developers.tiktok.com con Login Kit + Content Posting API, y en el Gestor las variables
TIKTOK_CLIENT_KEY y TIKTOK_CLIENT_SECRET. Redirect URI de la app: <PANEL_URL_PUBLICA>/tiktok/callback
Mientras TikTok no apruebe (audite) la app, solo deja publicar en privado («Solo yo»): el panel lo indica."""
import json
import math
import secrets
import time
import urllib.parse

import requests

from . import config, db

AUTH = "https://www.tiktok.com/v2/auth/authorize/"
API = "https://open.tiktokapis.com/v2"
SCOPES = "user.info.basic,video.publish,video.upload"


class TikTokError(Exception):
    pass


def configurado():
    return bool(config.TIKTOK_CLIENT_KEY and config.TIKTOK_CLIENT_SECRET)


def redirect_uri():
    return config.URL_PUBLICA + "/tiktok/callback"


def url_conectar():
    estado = secrets.token_urlsafe(16)
    db.poner_ajuste("tiktok_estado_oauth", estado)
    q = {"client_key": config.TIKTOK_CLIENT_KEY, "scope": SCOPES, "response_type": "code",
         "redirect_uri": redirect_uri(), "state": estado}
    return AUTH + "?" + urllib.parse.urlencode(q)


def _guardar_token(j):
    if "access_token" not in j:
        raise TikTokError(j.get("error_description") or j.get("error") or "TikTok no devolvió el token")
    tok = {"access_token": j["access_token"], "refresh_token": j.get("refresh_token", ""), "open_id": j.get("open_id", ""),
           "caduca": time.time() + int(j.get("expires_in", 86400)) - 300,
           "refresh_caduca": time.time() + int(j.get("refresh_expires_in", 31536000)) - 3600, "scope": j.get("scope", "")}
    db.poner_ajuste("tiktok_token", json.dumps(tok))
    return tok


def intercambiar_codigo(code, estado):
    if not estado or estado != db.ajuste("tiktok_estado_oauth"):
        raise TikTokError("La conexión con TikTok ha caducado; vuelve a pulsar «Conectar TikTok».")
    r = requests.post(API + "/oauth/token/", data={"client_key": config.TIKTOK_CLIENT_KEY, "client_secret": config.TIKTOK_CLIENT_SECRET,
                                                   "code": code, "grant_type": "authorization_code", "redirect_uri": redirect_uri()},
                      headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
    tok = _guardar_token(r.json())
    db.actividad("tiktok", "TikTok conectado")
    try:
        info = usuario()
        db.poner_ajuste("tiktok_usuario", json.dumps(info))
    except TikTokError:
        pass
    return tok


def token():
    raw = db.ajuste("tiktok_token")
    if not raw:
        raise TikTokError("TikTok no está conectado.")
    tok = json.loads(raw)
    if time.time() < tok["caduca"]:
        return tok["access_token"]
    if not tok.get("refresh_token") or time.time() > tok.get("refresh_caduca", 0):
        raise TikTokError("La conexión con TikTok ha caducado: hay que volver a conectarla.")
    r = requests.post(API + "/oauth/token/", data={"client_key": config.TIKTOK_CLIENT_KEY, "client_secret": config.TIKTOK_CLIENT_SECRET,
                                                   "grant_type": "refresh_token", "refresh_token": tok["refresh_token"]},
                      headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
    return _guardar_token(r.json())["access_token"]


def conectado():
    return bool(db.ajuste("tiktok_token"))


def desconectar():
    db.poner_ajuste("tiktok_token", "")
    db.actividad("tiktok", "TikTok desconectado")


def _post(path, body, tok=None):
    r = requests.post(API + path, headers={"Authorization": "Bearer " + (tok or token()),
                                           "Content-Type": "application/json; charset=UTF-8"}, json=body, timeout=60)
    try:
        j = r.json()
    except ValueError:
        raise TikTokError(f"HTTP {r.status_code}")
    err = j.get("error") or {}
    if err.get("code") not in (None, "", "ok"):
        raise TikTokError(f"{err.get('code')}: {err.get('message', '')}")
    return j.get("data") or {}


def usuario():
    r = requests.get(API + "/user/info/", params={"fields": "open_id,display_name,avatar_url"},
                     headers={"Authorization": "Bearer " + token()}, timeout=30)
    j = r.json()
    if (j.get("error") or {}).get("code") not in (None, "", "ok"):
        raise TikTokError(j["error"].get("message", "error"))
    return (j.get("data") or {}).get("user", {})


def creador():
    return _post("/post/publish/creator_info/query/", {})


def publicar(video_url, texto):
    """Descarga el vídeo del repositorio y lo sube a TikTok. Devuelve (publish_id, privacidad usada)."""
    tok = token()
    info = creador()
    opciones = info.get("privacy_level_options") or ["SELF_ONLY"]
    privacidad = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opciones else opciones[0]
    v = requests.get(video_url, timeout=120)
    v.raise_for_status()
    datos = v.content
    tam = len(datos)
    if tam > 64 * 1024 * 1024:
        trozo = 10 * 1024 * 1024
        n = tam // trozo  # el último trozo se lleva el resto (TikTok lo permite hasta 128 MB)
    else:
        trozo, n = tam, 1
    titulo = texto.strip()[:2200]
    d = _post("/post/publish/video/init/", {
        "post_info": {"title": titulo, "privacy_level": privacidad, "disable_comment": bool(info.get("comment_disabled")),
                      "disable_duet": bool(info.get("duet_disabled")), "disable_stitch": bool(info.get("stitch_disabled")),
                      "brand_content_toggle": False, "brand_organic_toggle": True, "is_aigc": True},
        "source_info": {"source": "FILE_UPLOAD", "video_size": tam, "chunk_size": trozo, "total_chunk_count": max(n, 1)}}, tok)
    up, pid = d.get("upload_url"), d.get("publish_id")
    if not up or not pid:
        raise TikTokError("TikTok no dio dirección de subida")
    for i in range(max(n, 1)):
        ini = i * trozo
        fin = tam - 1 if i == max(n, 1) - 1 else ini + trozo - 1
        r = requests.put(up, data=datos[ini:fin + 1], headers={"Content-Type": "video/mp4", "Content-Length": str(fin - ini + 1),
                                                              "Content-Range": f"bytes {ini}-{fin}/{tam}"}, timeout=300)
        if r.status_code not in (200, 201, 206):
            raise TikTokError(f"Subida del vídeo: HTTP {r.status_code}")
    return pid, privacidad


def estado_publicacion(pid):
    d = _post("/post/publish/status/fetch/", {"publish_id": pid})
    return d.get("status", ""), d.get("fail_reason", ""), d.get("publicaly_available_post_id") or d.get("publicly_available_post_id") or []
