#!/usr/bin/env python3
"""Exporta lo programado en TikTok (Metricool) a calendar/tiktok.json para que lo vea el panel del servidor.

Uso: python3 publisher/tiktok_export.py salida1.json [salida2.json ...]
Cada archivo es la respuesta de getScheduledPosts de Metricool (tal cual la da el conector, o solo {"data": [...]}).
Sustituye las entradas del rango cubierto por los archivos y conserva las de fuera de ese rango."""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "calendar/tiktok.json"


def cargar(p):
    j = json.loads(Path(p).read_text())
    if isinstance(j, list):  # formato del conector: [{"type":"text","text":"{...}"}]
        j = json.loads(j[0]["text"])
    return j["data"]


def main(paths):
    nuevos = {}
    for p in paths:
        for x in cargar(p):
            prov = next((v for v in x.get("providers", []) if v.get("network") == "tiktok"), None)
            if not prov:
                continue
            media = x.get("media") or []
            nuevos[str(x["id"])] = {
                "id": x["id"], "when": x["publicationDate"]["dateTime"][:16], "title": (x.get("tiktokData") or {}).get("title", ""),
                "text": x.get("text", "").split("━━━━━━━━━━")[0].strip(), "video": next((m for m in media if m.endswith(".mp4")), ""),
                "cover": x.get("videoThumbnailUrl") or next((m for m in media if not m.endswith(".mp4")), ""),
                "status": prov.get("status", "PENDING"), "draft": bool(x.get("draft")),
            }
    old = json.loads(OUT.read_text()).get("posts", []) if OUT.exists() else []
    if nuevos:
        lo = min(v["when"] for v in nuevos.values())[:10]
        hi = max(v["when"] for v in nuevos.values())[:10]
        old = [o for o in old if not (lo <= o["when"][:10] <= hi) and str(o["id"]) not in nuevos]
    posts = sorted(old + list(nuevos.values()), key=lambda v: v["when"])
    OUT.write_text(json.dumps({"actualizado": dt.datetime.now().strftime("%Y-%m-%dT%H:%M"), "posts": posts},
                              ensure_ascii=False, indent=1) + "\n")
    print(f"{len(posts)} publicaciones de TikTok en {OUT.relative_to(ROOT)} ({sum(1 for p in posts if not p['draft'])} programadas)")


if __name__ == "__main__":
    main(sys.argv[1:])
