#!/usr/bin/env python3
"""Historia de Instagram (1080x1920) para anunciar un artículo nuevo del blog.

Uso: python3 generator/story.py salida.jpg sector "Kicker" "Título con *resaltado*" [variante]
Variantes como en cover.py: puntos, rayas, anillos, claro, centro, barra, mancha (separadas por comas).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from render import LOGO, THEMES, esc  # noqa: E402

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;background:var(--bg);color:#fff;font-family:'Poppins','Inter',sans-serif;position:relative;overflow:hidden}
.glow{position:absolute;width:1300px;height:1300px;border-radius:50%;background:var(--ac);opacity:.16;filter:blur(160px);right:-500px;top:-400px}
.grid{position:absolute;inset:0;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:72px 72px}
.top{position:absolute;left:90px;right:90px;top:250px;display:flex;align-items:center;gap:18px;font-size:34px;font-weight:700;letter-spacing:4px;color:var(--ac)}
.top .dot{width:22px;height:22px;border-radius:50%;background:var(--ac);box-shadow:0 0 0 10px color-mix(in srgb,var(--ac) 25%,transparent)}
.wrap{position:absolute;left:90px;right:90px;top:520px;bottom:640px;display:flex;flex-direction:column;justify-content:center}
.kicker{align-self:flex-start;background:var(--ac);color:var(--bg);font-weight:700;font-size:34px;letter-spacing:4px;padding:12px 30px;border-radius:999px;margin-bottom:46px}
h1{font-size:104px;line-height:1.05;font-weight:800;letter-spacing:-2px}
h1 em{font-style:normal;color:var(--ac)}
.cta{position:absolute;left:90px;right:90px;bottom:330px;background:#ffffff12;border:2px solid #ffffff22;border-radius:40px;padding:44px 50px;font-size:44px;font-weight:700;line-height:1.25}
.cta span{display:block;font-size:34px;font-weight:500;color:#ffffffb0;margin-top:10px}
.foot{position:absolute;left:90px;right:90px;bottom:170px;display:flex;justify-content:space-between;align-items:center;font-size:36px;font-weight:600;color:#ffffffb3}
.brand{display:flex;align-items:center;gap:16px;color:#fff}.brand svg{color:var(--ac);width:44px;height:44px}
body.v-puntos .grid{background-image:radial-gradient(#ffffff1a 3px,transparent 3.5px);background-size:56px 56px}
body.v-rayas .grid{background-image:repeating-linear-gradient(135deg,#ffffff0a 0 36px,transparent 36px 72px)}
body.v-anillos .grid{background-image:repeating-radial-gradient(circle at 85% 15%,#ffffff10 0 3px,transparent 4px 110px)}
body.v-claro{background:#f6f4ef;color:#141414}body.v-claro .grid{background-image:radial-gradient(#00000012 3px,transparent 3.5px);background-size:56px 56px}
body.v-claro .foot,body.v-claro .cta span{color:#141414b0}body.v-claro .brand{color:#141414}body.v-claro .kicker{color:#fff}
body.v-claro .cta{background:#00000008;border-color:#00000018}
body.v-centro .wrap{align-items:center;text-align:center}body.v-centro .kicker{align-self:center}
body.v-barra .wrap{border-left:18px solid var(--ac);padding-left:60px}
body.v-mancha .glow{left:-500px;right:auto;top:auto;bottom:-500px;opacity:.24}
"""


def main(out, sector, kicker, title, variante=""):
    bg, ac = THEMES.get(sector, THEMES["general"])
    cls = " ".join("v-" + v for v in variante.split(",") if v)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>:root{{--bg:{bg};--ac:{ac}}}{CSS}</style></head>
<body class="{cls}"><div class="grid"></div><div class="glow"></div>
<div class="top"><div class="dot"></div>NUEVO EN EL BLOG</div>
<div class="wrap"><div class="kicker">{esc(kicker)}</div><h1>{esc(title)}</h1></div>
<div class="cta">Léelo gratis en el blog 👆<span>Enlace en la bio · citasweb.es/blog</span></div>
<div class="foot"><div class="brand">{LOGO}<span>CitasWeb</span></div><span>citasweb.es</span></div></body></html>"""
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        p = b.new_page(viewport={"width": 1080, "height": 1920})
        p.set_content(html, wait_until="networkidle")
        p.screenshot(path=out, type="jpeg", quality=88)
        b.close()


if __name__ == "__main__":
    main(*sys.argv[1:6])
