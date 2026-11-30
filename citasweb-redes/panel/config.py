import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("PANEL_DATA_DIR", "./datos"))
DB_PATH = Path(os.environ.get("PANEL_DB_PATH", str(DATA_DIR / "panel.db")))
SECRET_KEY = os.environ.get("PANEL_SECRET_KEY", "")
MCP_TOKEN = os.environ.get("PANEL_MCP_TOKEN", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPO", "Ant0r1no/citasweb-media").strip() or "Ant0r1no/citasweb-media"
GITHUB_BRANCH = os.environ.get("GITHUB_BRANCH", "main").strip() or "main"
ZONA = os.environ.get("PANEL_ZONA", "Europe/Madrid").strip() or "Europe/Madrid"
URL_PUBLICA = os.environ.get("PANEL_URL_PUBLICA", "").strip().rstrip("/")
SUBIDA_MAX_MB = 50
UPLOAD_DIR = DATA_DIR / "subidas"
RAW = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_BRANCH}/"
WORKFLOW = "instagram.yml"
# horas a las que el publicador tiene publicaciones (las fija el PLAYBOOK del repositorio)
HORAS_PUBLICACION = ("10:00", "11:00", "13:30", "18:00")
TIKTOK_CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
TIKTOK_CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
# 1.2: piloto automático, respuestas a comentarios y avisos por Telegram
WORKFLOW_PILOTO = "piloto.yml"
PILOTO_CONFIG = "piloto/config.json"
RESPUESTAS = "calendar/respuestas.json"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()   # opcional: IA (apagada de serie)
SITEMAP = "https://citasweb.es/sitemap.xml"
