"""Órdenes de consola. `python -m panel.cli acceso` fija la contraseña leyendo PJ_CLAVE."""
import os
import sys

from . import auth, db


def main(argv):
    if not argv or argv[0] != "acceso":
        print("Uso: python -m panel.cli acceso   (con la contraseña en la variable PJ_CLAVE)")
        return 2
    clave = os.environ.get("PJ_CLAVE", "")
    if not clave:
        print("Falta la variable PJ_CLAVE con la contraseña nueva.")
        return 2
    db.migrar()
    try:
        auth.fijar_clave(clave)
    except ValueError as e:
        print(e)
        return 2
    db.actividad("acceso", "Contraseña de administrador cambiada")
    print("Contraseña de administrador guardada.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
