#!/usr/bin/env python3
"""Piloto automático sin IA (versión 1.2): rellena solo los días vacíos del calendario.

Si en los próximos "horizonte_dias" (21) hay días sin publicación en Instagram/Facebook,
monta un vídeo con la voz del dueño (generator/vozmix.py) combinando frases del banco de voz
y escribe el texto con el banco de piloto/textos.json. No usa IA ni servicios de pago.

- Solo actúa si piloto/config.json tiene "piloto": true (el panel lo enciende o lo apaga).
- Como mucho "por_ejecucion" vídeos por ejecución (cada uno tarda unos 10 min en renderizarse).
- Elige el sector que lleve más tiempo sin salir y evita repetir gancho y combinación de frases.
- Horas fijas por día: lun/mar/jue 18:00, mié/vie/sáb 10:00, dom 11:00.
- Cada entrada lleva "origen": "piloto" para distinguirla en el panel.

Uso: python3 piloto/piloto.py [--dry] [--hoy AAAA-MM-DD]
"""
import hashlib
import json
import random
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CAL = ROOT / "calendar" / "instagram.json"
CONFIG = ROOT / "piloto" / "config.json"
TEXTOS = ROOT / "piloto" / "textos.json"
USADOS = ROOT / "piloto" / "usados.json"
RAW = "https://raw.githubusercontent.com/Ant0r1no/citasweb-media/main/"
TZ = ZoneInfo("Europe/Madrid")
HORAS = {0: "18:00", 1: "18:00", 2: "10:00", 3: "18:00", 4: "10:00", 5: "10:00", 6: "11:00"}
DEFAULT = {"piloto": False, "horizonte_dias": 21, "cobertura_minima_dias": 14, "por_ejecucion": 3}

GANCHOS = list(range(1, 16))
# bloques de problema que suenan bien seguidos
PROBLEMAS = [[34, 35], [36], [37], [38], [39], [40], [41], [42], [36, 43], [42, 43], [37, 38]]
SOLUCIONES = list(range(44, 59))
OFERTAS = [59, 60, 61, 62, 63]
# ganchos que piden un problema o una solución concretos para tener sentido
GANCHO_PIDE = {6: [38], 14: [35, 37, 38], 8: [34], 9: [36, 43], 12: [41], 7: [35, 37, 38, 41]}


def config():
    try:
        return {**DEFAULT, **json.loads(CONFIG.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def ocupado(e):
    return e.get("status") not in ("hold", "missed") and not (e.get("status") == "error" and e.get("tries", 0) >= 3)


def dias_vacios(cal, hoy, horizonte):
    llenos = {e["when"][:10] for e in cal if ocupado(e)}
    out = []
    for i in range(1, horizonte + 1):  # desde mañana: hoy ya no da tiempo a renderizar y publicar
        d = hoy + timedelta(days=i)
        if d.isoformat() not in llenos:
            out.append(d)
    return out


def cobertura(cal, hoy):
    """Días seguidos cubiertos desde mañana (lo que mira el panel para lanzar el piloto)."""
    llenos = {e["when"][:10] for e in cal if ocupado(e)}
    n = 0
    while (hoy + timedelta(days=n + 1)).isoformat() in llenos:
        n += 1
    return n


def cargar_usados():
    try:
        return json.loads(USADOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def elegir_sector(sectores, cal, usados, rng):
    """El sector que lleve más tiempo sin salir (mirando calendario y piloto)."""
    ultimo = {}
    for e in cal:
        sid = e.get("id", "").lower()
        for s in sectores:
            if s in sid or sectores[s]["clave"].lower() in sid:
                ultimo[s] = max(ultimo.get(s, ""), e["when"][:10])
    for u in usados:
        ultimo[u["sector"]] = max(ultimo.get(u["sector"], ""), u["dia"])
    orden = sorted(sectores, key=lambda s: (ultimo.get(s, ""), rng.random()))
    return orden[0]


def elegir_frases(sector, info, usados, rng):
    recientes = usados[-12:]
    g_rec = {u["frases"][0] for u in recientes}
    combos = {tuple(u["frases"]) for u in usados}
    sin = set(info.get("sin", []))
    for _ in range(200):
        g = rng.choice([x for x in GANCHOS if x not in g_rec] or GANCHOS)
        pide = GANCHO_PIDE.get(g)
        bloques = [b for b in PROBLEMAS if not pide or set(b) & set(pide)] or PROBLEMAS
        prob = rng.choice(bloques)
        nsol = 3 if g == 10 else 2
        sols = [s for s in SOLUCIONES if s not in sin]
        if g == 12:
            sol = sorted([53] + rng.sample([s for s in sols if s != 53], nsol - 1))
        else:
            sol = sorted(rng.sample(sols, nsol))
        if g != 12 and sol[0] != 44 and rng.random() < 0.5:
            sol = [44] + sol[:nsol - 1]
        frases = [g, info["prof"]] + prob + sol + [rng.choice(OFERTAS), info["cierre"]]
        if len(prob) == 2 and len(sol) == 3:
            frases.pop(-2)  # sin oferta si ya va largo (máximo 8 frases, unos 30 s)
        if tuple(frases) not in combos:
            return frases
    return frases


def texto(sector, info, frases, bank, rng):
    e = info["emoji"]
    apertura = rng.choice(info["aperturas"]).format(e=e)
    dolor = next((bank["dolor"][str(n)] for n in frases if str(n) in bank["dolor"]), "")
    bens = [bank["beneficio"][str(n)] for n in frases if str(n) in bank["beneficio"]]
    if bens and not bens[0].startswith("Con CitasWeb"):
        bens.insert(0, "Con CitasWeb tus clientes reservan solos")
    cuerpo = bens[0] + (": " + ", ".join(bens[1:]) if len(bens) > 1 else "") + "."
    ofertas = [bank["oferta"][str(n)] for n in frases if str(n) in bank["oferta"]]
    extra = rng.choice([o for o in bank["oferta"].values() if o not in ofertas])
    oferta = " ".join(ofertas + [extra])
    clave = info["clave"]
    cta = (f"💬 Comenta \"{clave}\" y te enseño cómo quedaría la tuya" if clave != "CITA"
           else "💬 Comenta \"CITA\" y te enseño cómo funciona")
    tags = " ".join(info["tags"][:5])
    partes = [apertura, dolor, cuerpo, oferta, cta + "\n👉 https://citasweb.es/", tags]
    return "\n\n".join(p for p in partes if p)


def comprobar_texto(t):
    malo = ["#murcia", "mismo día", "rgpd", "garantiz", "4,9", "4.9"]
    low = t.lower()
    assert not any(m in low for m in malo), "texto con palabras prohibidas"
    assert t.count("#") <= 5, "más de 5 etiquetas"


def main(argv):
    dry = "--dry" in argv
    hoy = datetime.now(TZ).date()
    if "--hoy" in argv:
        hoy = date.fromisoformat(argv[argv.index("--hoy") + 1])
    cfg = config()
    if not cfg.get("piloto") and not dry:
        print("Piloto apagado (piloto/config.json). No se hace nada.")
        return 0
    cal = json.loads(CAL.read_text(encoding="utf-8"))
    bank = json.loads(TEXTOS.read_text(encoding="utf-8"))
    sectores = bank["sectores"]
    usados = cargar_usados()
    vacios = dias_vacios(cal, hoy, int(cfg["horizonte_dias"]))
    print(f"{hoy} · cobertura {cobertura(cal, hoy)} días · vacíos en {cfg['horizonte_dias']} días: {len(vacios)}")
    hechos = []
    for d in vacios[: int(cfg["por_ejecucion"])]:
        rng = random.Random(int(hashlib.sha1(d.isoformat().encode()).hexdigest(), 16))
        sector = elegir_sector(sectores, cal, usados, rng)
        info = sectores[sector]
        frases = elegir_frases(sector, info, usados, rng)
        gancho = next(i["texto"] for i in json.loads((ROOT / "voz/indice.json").read_text()) if i["n"] == frases[0])
        slug = f"{d.isoformat()}-piloto-{sector}"
        cap = texto(sector, info, frases, bank, rng)
        comprobar_texto(cap)
        print(f"→ {slug}: {frases}")
        if dry:
            print("   " + cap.replace("\n", "\n   "))
        else:
            subprocess.run([sys.executable, str(ROOT / "generator/vozmix.py"), slug, info["vm"], gancho]
                           + [str(n) for n in frases], check=True, cwd=ROOT)
            if not (ROOT / "videos" / slug / "video.mp4").exists():
                print(f"   no se generó el vídeo de {slug}")
                continue
        entrada = {"id": slug, "when": f"{d.isoformat()}T{HORAS[d.weekday()]}", "type": "REELS",
                   "media": [RAW + f"videos/{slug}/video.mp4"], "cover": RAW + f"videos/{slug}/cover.jpg",
                   "caption": cap, "ai": False, "status": "pending", "facebook": True, "origen": "piloto"}
        cal.append(entrada)
        usados.append({"slug": slug, "dia": d.isoformat(), "sector": sector, "frases": frases})
        hechos.append(slug)
        if not dry:  # guardar después de cada vídeo: si el siguiente falla, este no se pierde
            cal.sort(key=lambda e: e["when"])
            CAL.write_text(json.dumps(cal, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            USADOS.write_text(json.dumps(usados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            vu = ROOT / "voz" / "usadas.json"
            try:
                lista = json.loads(vu.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                lista = []
            lista.append({"slug": slug, "frases": frases})
            vu.write_text(json.dumps(lista, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Piloto: {len(hechos)} vídeo(s) nuevos" + (" (simulación)" if dry else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
