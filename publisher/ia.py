#!/usr/bin/env python3
"""IA opcional para CitasWeb (versión 1.2) con la API de Claude. APAGADA de serie.

Solo se usa si se cumplen las tres cosas:
  1. piloto/config.json tiene "ia": true (se enciende desde el panel),
  2. existe la clave ANTHROPIC_API_KEY (secreto de GitHub o variable del Gestor),
  3. el gasto del mes no ha llegado al tope ("ia_tope_eur", 5 € de serie).
Si falta cualquiera, o la API falla, devuelve None y quien la llama sigue con sus plantillas,
exactamente igual que sin IA. El gasto se apunta en piloto/ia_uso.json (estimado a la alta).
"""
import json
import os
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:  # el renderizado del piloto no siempre lo instala
    requests = None

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "piloto" / "config.json"
USO = ROOT / "piloto" / "ia_uso.json"
API = "https://api.anthropic.com/v1/messages"
DEFAULT = {"ia": False, "ia_tope_eur": 5, "ia_modelo": "claude-haiku-5-5",
           # precios por millón de tokens usados para el tope; puestos a la alta a propósito
           "ia_precio_entrada": 1.0, "ia_precio_salida": 5.0}

NORMAS = (
    "Escribes en español de España para CitasWeb (citasweb.es): web propia con agenda de reservas online "
    "para negocios locales (peluquerías, barberías, estética, fisios, dentistas, psicólogos, talleres, "
    "restaurantes, limpieza, veterinarias, autoescuelas, entrenadores, tatuadores y profesionales a domicilio). "
    "Datos que puedes usar (y ningún otro): reservas 24 h desde el móvil, recordatorios automáticos, si alguien "
    "cancela el hueco se libera, cada servicio con su precio y duración, varios profesionales con su agenda, "
    "ficha de cliente con notas, web propia con dominio propio opcional, sin comisiones, sin permanencia, "
    "lista en 24-48 h y configurada con sus servicios, 15 días gratis sin tarjeta, planes de 50, 60 y 80 €/mes + IVA. "
    "Prohibido: inventar testimonios, cifras o clientes; prometer cumplimiento legal; decir «mismo día»; "
    "la etiqueta #murcia; más de 5 etiquetas. Tono cercano, frases cortas, sin tecnicismos."
)


def _cfg():
    try:
        return {**DEFAULT, **json.loads(CONFIG.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def _uso():
    try:
        return json.loads(USO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def gasto_mes(mes=None):
    return float(_uso().get(mes or datetime.now().strftime("%Y-%m"), {}).get("eur", 0.0))


def activa():
    cfg = _cfg()
    return bool(cfg.get("ia") and os.environ.get("ANTHROPIC_API_KEY") and requests
                and gasto_mes() < float(cfg.get("ia_tope_eur", 5)))


def pedir(instruccion, max_tokens=500, sistema=NORMAS):
    """Devuelve el texto de la IA o None (apagada, sin clave, sin saldo del tope o error)."""
    if not activa():
        return None
    cfg = _cfg()
    try:
        r = requests.post(API, timeout=60, headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
            "content-type": "application/json"},
            json={"model": cfg["ia_modelo"], "max_tokens": max_tokens, "system": sistema,
                  "messages": [{"role": "user", "content": instruccion}]})
        if r.status_code != 200:
            print(f"IA: la API respondió {r.status_code}; sigo con plantillas")
            return None
        d = r.json()
    except Exception as ex:  # cualquier fallo → plantillas
        print(f"IA: {ex.__class__.__name__}; sigo con plantillas")
        return None
    u = d.get("usage") or {}
    eur = (u.get("input_tokens", 0) * float(cfg["ia_precio_entrada"]) +
           u.get("output_tokens", 0) * float(cfg["ia_precio_salida"])) / 1_000_000
    uso = _uso()
    mes = datetime.now().strftime("%Y-%m")
    m = uso.setdefault(mes, {"llamadas": 0, "entrada": 0, "salida": 0, "eur": 0.0})
    m["llamadas"] += 1
    m["entrada"] += u.get("input_tokens", 0)
    m["salida"] += u.get("output_tokens", 0)
    m["eur"] = round(m["eur"] + eur, 4)
    try:
        USO.write_text(json.dumps(uso, indent=1) + "\n", encoding="utf-8")
    except OSError:
        pass
    partes = [b.get("text", "") for b in d.get("content", []) if b.get("type") == "text"]
    texto = "".join(partes).strip()
    return texto or None


def texto_valido(t, max_hashtags=5):
    low = (t or "").lower()
    malo = ["#murcia", "mismo día", "rgpd", "garantiz", "4,9", "4.9", "testimonio"]
    return bool(t) and not any(m in low for m in malo) and t.count("#") <= max_hashtags
