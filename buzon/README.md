# Buzón del panel

El panel del servidor (app «CitasWeb Redes» del Gestor) deja aquí lo que el dueño envía:
una carpeta por entrada (`AAAA-MM-DD-HHMM-titulo-xxxx/`) con sus archivos y `nota.json`:

```json
{"fecha": "2026-12-01T12:30", "tipo": "idea|audio|foto|video|serie|otro", "nota": "texto del dueño",
 "archivos": ["audio.mp3"], "estado": "pendiente", "respuesta": ""}
```

Claude las procesa (ver PLAYBOOK.md, «Buzón del panel») y cambia `estado` a `en proceso`, `hecho` o `descartado`,
escribiendo en `respuesta` qué ha hecho, en una o dos frases para el dueño. El panel lo muestra.
