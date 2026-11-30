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

- Aprende de las métricas sin IA: elige más a menudo los sectores y ganchos con más alcance
  (nunca deja de probar los demás). Las publicaciones del blog de los lunes no cuentan como diaria.
- IA opcional (publisher/ia.py, APAGADA de serie): si se enciende, escribe el texto con la API de Claude
  respetando las normas; si falla o no hay clave, usa el banco de textos.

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


EXTRA = ("blog", "blog-historia")  # las del blog de los lunes van ADEMÁS de la diaria


def ocupado(e):
    if e.get("origen") in EXTRA or e.get("type") == "STORIES":
        return False
    return e.get("status") not in ("hold", "missed") and not (e.get("status") == "error" and e.get("tries", 0) >= 3)


def alcance(e):
    """Lo que mejor mide si gustó: visualizaciones o alcance de Instagram + Facebook."""
    st, fb = e.get("stats") or {}, e.get("fb_stats") or {}
    return (st.get("views") or st.get("reach") or 0) + (fb.get("views") or 0) + 3 * (st.get("likes", 0) + fb.get("likes", 0))


def puntuaciones(cal, sectores, usados):
    """Aprende de las métricas (sin IA): media de alcance por sector y por gancho de lo ya publicado."""
    por_sector, por_gancho = {}, {}
    pub = [e for e in cal if e.get("status") == "published" and (e.get("stats") or e.get("fb_stats"))]
    for e in pub:
        sid = e["id"].lower()
        for s, info in sectores.items():
            if s in sid or info["clave"].lower() in sid:
                por_sector.setdefault(s, []).append(alcance(e))
    by_id = {e["id"]: e for e in pub}
    for u in usados:
        e = by_id.get(u["slug"])
        if e:
            por_gancho.setdefault(u["frases"][0], []).append(alcance(e))
    media = lambda d: {k: sum(v) / len(v) for k, v in d.items() if v}
    return media(por_sector), media(por_gancho)


def peso(valor, medias):
    """1 si no hay datos; hasta 3 si es de lo mejor; nunca menos de 0,5 para no dejar de probar."""
    if valor is None or not medias:
        return 1.0
    top = max(medias.values()) or 1
    return max(0.5, min(3.0, 0.5 + 2.5 * valor / top))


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


def elegir_sector(sectores, cal, usados, rng, medias=None):
    """Entre los 5 sectores que llevan más tiempo sin salir, elige con más probabilidad los que mejor funcionan."""
    ultimo = {}
    for e in cal:
        sid = e.get("id", "").lower()
        for s in sectores:
            if s in sid or sectores[s]["clave"].lower() in sid:
                ultimo[s] = max(ultimo.get(s, ""), e["when"][:10])
    for u in usados:
        ultimo[u["sector"]] = max(ultimo.get(u["sector"], ""), u["dia"])
    orden = sorted(sectores, key=lambda s: (ultimo.get(s, ""), rng.random()))[:5]
    medias = medias or {}
    pesos = [peso(medias.get(s), medias) for s in orden]
    return rng.choices(orden, weights=pesos, k=1)[0]


def elegir_frases(sector, info, usados, rng, medias_g=None):
    recientes = usados[-12:]
    g_rec = {u["frases"][0] for u in recientes}
    combos = {tuple(u["frases"]) for u in usados}
    sin = set(info.get("sin", []))
    medias_g = medias_g or {}
    for _ in range(200):
        libres = [x for x in GANCHOS if x not in g_rec] or GANCHOS
        g = rng.choices(libres, weights=[peso(medias_g.get(x), medias_g) for x in libres], k=1)[0]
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


def texto_ia(sector, info, frases, bank):
    """Si la IA opcional está encendida (y hay clave y tope), escribe el texto; si no, None."""
    sys.path.insert(0, str(ROOT / "publisher"))
    try:
        import ia
    except ImportError:
        return None
    voz = {i["n"]: i["texto"] for i in json.loads((ROOT / "voz/indice.json").read_text(encoding="utf-8"))}
    dice = " / ".join(voz.get(n, "") for n in frases)
    clave = info["clave"]
    pedido = (f"Escribe el texto para Instagram y Facebook de un vídeo corto para {info['quien']} ({sector}). "
              f"En el vídeo se oye: «{dice}». Formato: 1 frase gancho con 1 emoji; línea en blanco; 2-3 frases "
              f"cortas sobre el problema y cómo lo resuelve CitasWeb; línea en blanco; una oferta real; línea en blanco; "
              f"exactamente estas dos líneas: 💬 Comenta \"{clave}\" y te enseño cómo quedaría la tuya / 👉 https://citasweb.es/ ; "
              f"línea en blanco; estas 5 etiquetas: {' '.join(info['tags'][:5])}. Máximo 900 caracteres. Solo el texto.")
    t = ia.pedir(pedido, max_tokens=450)
    if t and ia.texto_valido(t) and clave in t and "citasweb.es" in t:
        return t.replace(" / 👉", "\n👉")
    return None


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
    medias_s, medias_g = puntuaciones(cal, sectores, usados)
    if medias_s:
        mejor = max(medias_s, key=medias_s.get)
        print(f"Aprendido de las métricas: el sector que mejor funciona ahora es «{mejor}»")
    for d in vacios[: int(cfg["por_ejecucion"])]:
        rng = random.Random(int(hashlib.sha1(d.isoformat().encode()).hexdigest(), 16))
        sector = elegir_sector(sectores, cal, usados, rng, medias_s)
        info = sectores[sector]
        frases = elegir_frases(sector, info, usados, rng, medias_g)
        gancho = next(i["texto"] for i in json.loads((ROOT / "voz/indice.json").read_text()) if i["n"] == frases[0])
        slug = f"{d.isoformat()}-piloto-{sector}"
        cap = (None if dry else texto_ia(sector, info, frases, bank)) or texto(sector, info, frases, bank, rng)
        try:
            comprobar_texto(cap)
        except AssertionError:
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
