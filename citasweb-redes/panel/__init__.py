"""Panel de control de las redes de CitasWeb."""
import json
from pathlib import Path

try:
    __version__ = json.loads((Path(__file__).resolve().parent.parent / "proyecto.json").read_text(encoding="utf-8"))["version"]
except (OSError, ValueError, KeyError):
    __version__ = "?"
