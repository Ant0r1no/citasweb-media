"""Markdown mínimo y seguro (escapa todo el HTML) para informes y listas."""
import re

from markupsafe import Markup, escape


def _inline(t):
    t = str(escape(t))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"(?<![\"'>=])(https?://[^\s<)]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return t


def render(texto):
    out, lista, tabla = [], None, []

    def cerrar():
        nonlocal lista, tabla
        if lista:
            out.append(f"</{lista}>")
            lista = None
        if tabla:
            filas = [f for f in tabla if not re.fullmatch(r"\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?", f)]
            html = ['<table class="tabla">']
            for i, f in enumerate(filas):
                celdas = [c.strip() for c in f.strip().strip("|").split("|")]
                tag = "th" if i == 0 else "td"
                html.append("<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in celdas) + "</tr>")
            html.append("</table>")
            out.append("".join(html))
            tabla = []

    for linea in (texto or "").splitlines():
        s = linea.rstrip()
        if s.startswith("|"):
            if lista:
                out.append(f"</{lista}>")
                lista = None
            tabla.append(s)
            continue
        if tabla:
            cerrar()
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            cerrar()
            n = min(len(m.group(1)) + 1, 4)
            out.append(f"<h{n}>{_inline(m.group(2))}</h{n}>")
            continue
        m = re.match(r"^\s*(?:[-*]|(\d+)\.)\s+(.*)", s)
        if m:
            tipo = "ol" if m.group(1) else "ul"
            if lista != tipo:
                cerrar()
                out.append(f"<{tipo}>")
                lista = tipo
            out.append(f"<li>{_inline(m.group(2))}</li>")
            continue
        cerrar()
        if s.strip():
            out.append(f"<p>{_inline(s)}</p>")
    cerrar()
    return Markup("\n".join(out))


def enlaces(texto):
    return re.findall(r"https?://[^\s)\]>]+", texto or "")
