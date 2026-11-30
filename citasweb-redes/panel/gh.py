"""Cliente mínimo de la API REST de GitHub (el repositorio es la fuente de verdad)."""
import base64
import json
import time

import requests

from . import config, db

API = "https://api.github.com"


class GitHubError(Exception):
    pass


def _h(etag=None):
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
         "User-Agent": "citasweb-redes-panel"}
    if config.GITHUB_TOKEN:
        h["Authorization"] = "Bearer " + config.GITHUB_TOKEN
    if etag:
        h["If-None-Match"] = etag
    return h


def _url(path):
    base = f"{API}/repos/{config.GITHUB_REPO}"
    return f"{base}/{path}" if path else base


def configurado():
    return bool(config.GITHUB_TOKEN)


def leer_archivo(path, cache_key=None, as_json=True):
    """Lee un archivo del repo con caché por ETag. Devuelve (contenido, sha)."""
    key = cache_key or "file:" + path
    cached, etag, _ = db.cache_get(key)
    r = requests.get(_url(f"contents/{path}"), headers=_h(etag if cached else None),
                     params={"ref": config.GITHUB_BRANCH}, timeout=30)
    if r.status_code == 304 and cached is not None:
        return cached["data"], cached["sha"]
    if r.status_code == 404:
        return None, None
    if r.status_code != 200:
        raise GitHubError(f"{path}: HTTP {r.status_code} {r.text[:200]}")
    j = r.json()
    if j.get("encoding") == "base64" and j.get("content"):
        raw = base64.b64decode(j["content"])
    else:  # archivos de más de 1 MB: pedir el contenido en bruto
        rr = requests.get(_url(f"contents/{path}"), headers=dict(_h(), Accept="application/vnd.github.raw"),
                          params={"ref": config.GITHUB_BRANCH}, timeout=60)
        rr.raise_for_status()
        raw = rr.content
    text = raw.decode("utf-8")
    data = json.loads(text) if as_json else text
    db.cache_put(key, {"data": data, "sha": j["sha"]}, r.headers.get("ETag"))
    return data, j["sha"]


def escribir_archivo(path, contenido_bytes, mensaje, sha=None):
    body = {"message": mensaje, "content": base64.b64encode(contenido_bytes).decode(), "branch": config.GITHUB_BRANCH}
    if sha:
        body["sha"] = sha
    r = requests.put(_url(f"contents/{path}"), headers=_h(), json=body, timeout=120)
    if r.status_code == 409 or r.status_code == 422 and "sha" in r.text:
        raise ConflictoError(path)
    if r.status_code not in (200, 201):
        raise GitHubError(f"No se pudo guardar {path}: HTTP {r.status_code} {r.text[:200]}")
    return r.json()["content"]["sha"]


class ConflictoError(GitHubError):
    pass


def modificar_json(path, cambio, mensaje, intentos=4):
    """Lee, aplica cambio(data) y guarda; si otro (el publicador) guardó antes, reintenta."""
    for i in range(intentos):
        db.cache_put("file:" + path, {"data": None, "sha": None}, None)  # forzar lectura fresca
        data, sha = leer_archivo(path)
        resultado = cambio(data)
        texto = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
        try:
            escribir_archivo(path, texto.encode("utf-8"), mensaje, sha)
            db.cache_put("file:" + path, {"data": data, "sha": None}, None)
            return resultado
        except ConflictoError:
            time.sleep(2 + i * 2)
    raise GitHubError(f"{path}: otro proceso lo está cambiando, prueba en un momento")


def arbol():
    """Lista de rutas del repositorio (un solo llamado, con caché)."""
    cached, etag, _ = db.cache_get("tree")
    r = requests.get(_url(f"git/trees/{config.GITHUB_BRANCH}"), headers=_h(etag if cached else None),
                     params={"recursive": "1"}, timeout=60)
    if r.status_code == 304 and cached is not None:
        return cached
    if r.status_code != 200:
        raise GitHubError(f"árbol: HTTP {r.status_code}")
    paths = [t["path"] for t in r.json().get("tree", []) if t.get("type") == "blob"]
    db.cache_put("tree", paths, r.headers.get("ETag"))
    return paths


def lanzar_workflow(workflow, inputs=None):
    body = {"ref": config.GITHUB_BRANCH}
    if inputs:
        body["inputs"] = inputs
    r = requests.post(_url(f"actions/workflows/{workflow}/dispatches"), headers=_h(), json=body, timeout=30)
    if r.status_code != 204:
        raise GitHubError(f"No se pudo lanzar {workflow}: HTTP {r.status_code} {r.text[:200]}")


def lanzar_publicador(only_id=""):
    lanzar_workflow(config.WORKFLOW, {"only_id": only_id} if only_id else None)


def ejecuciones(n=10, workflow=None):
    r = requests.get(_url(f"actions/workflows/{workflow or config.WORKFLOW}/runs"), headers=_h(), params={"per_page": n}, timeout=30)
    if r.status_code == 404 and workflow:
        return []  # el flujo aún no existe en la rama (piloto sin activar)
    if r.status_code != 200:
        raise GitHubError(f"ejecuciones: HTTP {r.status_code}")
    return [{"id": x["id"], "estado": x["status"], "resultado": x.get("conclusion"), "evento": x["event"],
             "inicio": x["created_at"], "url": x["html_url"]} for x in r.json().get("workflow_runs", [])]


def comprobar():
    """(ok, mensaje) del acceso al repositorio."""
    if not configurado():
        return False, "Falta el token de GitHub (variable GITHUB_TOKEN)."
    try:
        r = requests.get(_url(""), headers=_h(), timeout=20)
    except requests.RequestException as e:
        return False, f"Sin conexión con GitHub: {e.__class__.__name__}"
    if r.status_code == 200:
        p = r.json().get("permissions") or {}
        if p and not p.get("push"):
            return False, "El token puede leer pero no escribir en el repositorio."
        return True, "Conectado a " + config.GITHUB_REPO
    if r.status_code in (401, 403):
        return False, "El token de GitHub no es válido o ha caducado."
    if r.status_code == 404:
        return False, "El token no tiene acceso al repositorio " + config.GITHUB_REPO
    return False, f"GitHub respondió HTTP {r.status_code}"
