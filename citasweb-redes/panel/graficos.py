"""Gráficos en SVG generados en el servidor (sin librerías externas)."""
from markupsafe import Markup

COL = {"ig": "#E1306C", "fb": "#1877F2", "tt": "#111827"}
NOM = {"ig": "Instagram", "fb": "Facebook", "tt": "TikTok"}


def barras_meses(meses, alto=190):
    ancho_grupo, barra, gap = 74, 18, 3
    w = 40 + ancho_grupo * len(meses)
    tope = max([1] + [m[k] for m in meses for k in ("ig", "fb", "tt")])
    tope = max(5, -(-tope // 5) * 5)
    h = alto - 34
    out = [f'<svg viewBox="0 0 {w} {alto}" class="chart" role="img" aria-label="Publicaciones por mes y red">']
    for i in range(0, 6):
        v = tope * i / 5
        y = 8 + h - h * i / 5
        out.append(f'<line x1="34" x2="{w}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="28" y="{y + 4:.1f}" class="ax" text-anchor="end">{int(v)}</text>')
    for gi, m in enumerate(meses):
        x0 = 44 + gi * ancho_grupo
        for bi, k in enumerate(("ig", "fb", "tt")):
            v = m[k]
            bh = h * v / tope
            x = x0 + bi * (barra + gap)
            y = 8 + h - bh
            out.append(f'<rect x="{x}" y="{y:.1f}" width="{barra}" height="{max(bh, 0.5):.1f}" rx="4" fill="{COL[k]}">'
                       f'<title>{NOM[k]} · {m["nombre"]}: {v}</title></rect>')
            if v:
                out.append(f'<text x="{x + barra / 2}" y="{y - 4:.1f}" class="val" text-anchor="middle">{v}</text>')
        out.append(f'<text x="{x0 + (3 * barra + 2 * gap) / 2}" y="{alto - 8}" class="ax" text-anchor="middle">{m["nombre"]}</text>')
    out.append("</svg>")
    return Markup("".join(out))


def anillo(valor, total, etiqueta, color="#3DDC97"):
    total = max(total, 1)
    p = min(valor / total, 1)
    r, c = 34, 2 * 3.14159 * 34
    return Markup(f'<svg viewBox="0 0 90 90" class="ring"><circle cx="45" cy="45" r="{r}" class="ring-bg"/>'
                  f'<circle cx="45" cy="45" r="{r}" stroke="{color}" stroke-dasharray="{c * p:.1f} {c:.1f}" class="ring-fg" '
                  f'transform="rotate(-90 45 45)"/><text x="45" y="50" text-anchor="middle" class="ring-t">{etiqueta}</text></svg>')
