# Cambios

## 1.2.0 · 2026-11-30
- **Inteligencia propia opcional (API de Claude), APAGADA de serie.** Con la clave ANTHROPIC_API_KEY (Gestor y secreto de GitHub) y el interruptor «IA» de la sección Piloto: el piloto escribe los textos con IA, las respuestas a comentarios suenan naturales y cada publicación tiene «Proponer otro texto con IA». Tope de gasto mensual (5 € de serie, editable) y gasto estimado a la alta a la vista. Si falla, no hay clave o se llega al tope, todo sigue con las plantillas.
- **El piloto aprende de las métricas (sin IA):** elige más a menudo los sectores y ganchos con más alcance en Instagram y Facebook, sin dejar de probar los demás.
- **Blog de los lunes en el servidor:** avisos 3 días antes y el mismo lunes (panel y Telegram); a las 17:15 del lunes pone en espera el vídeo y la historia si el artículo no está en la web, y los reprograma solos cuando aparece. Sustituye a la tarea «CitasWeb · 6» de Claude.
- Las publicaciones del blog y las historias cuentan aparte de la diaria (no tapan días vacíos). Métricas de Facebook en cada publicación.
- **Piloto automático sin IA** (sección Piloto): cuando quedan menos de 14 días cubiertos, el servidor lanza el flujo `piloto.yml` de GitHub, que monta vídeos con la voz del dueño (banco de frases) y estilos distintos, escribe el texto con un banco de frases propio y los programa en Instagram y Facebook. Además se lanza solo una vez al día en GitHub, por si el servidor está apagado. Interruptor en el panel (apagado de serie).
- **Respuestas a comentarios**: quien comenta la palabra del vídeo (PELU, BARBER, MESA…) recibe una respuesta con la demo de su sector, una sola vez, en Instagram y Facebook. Máximo 10 por ejecución. Interruptor en el panel (apagado de serie) y lista de las últimas respuestas.
- **Avisos por Telegram**: cada aviso nuevo del panel llega una vez al móvil. Variables nuevas (opcionales): TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID. Botón de mensaje de prueba en Conexiones.
- Conector de Claude: herramientas nuevas `ver_piloto` y `ajustar_piloto`; `estado_panel` incluye los avisos del piloto.
- Migración nueva (solo añade la tabla `avisos_enviados`): la 1.1.0 sigue abriendo los datos.
- Necesita en el repositorio la rama de la versión 1.2 (`publisher/comentarios.py`, `piloto/`, `.github/workflows/piloto.yml`). Sin ella, el panel funciona igual que la 1.1.0 y la sección Piloto sale vacía.

## 1.1.0 · 2026-11-30
- **TikTok desde el servidor**: conexión oficial (Content Posting API) desde Conexiones y subida automática de las publicaciones del calendario marcadas con TikTok, con seguimiento del estado. Variables nuevas: TIKTOK_CLIENT_KEY y TIKTOK_CLIENT_SECRET.
- **Vídeos de reserva**: si en los próximos 3 días queda un día sin publicación en Instagram/Facebook, el servidor mete un vídeo de `reserva/` en el calendario él solo.
- **Informes**: el informe semanal de Claude se lee en el panel (sección Informes).
- **Seguir**: la lista diaria de cuentas a seguir, con casillas para marcar las que ya sigues.
- **Avisos**: el panel avisa en todas las páginas si algo no ha salido (Instagram, Facebook, TikTok), si el publicador falla, si hay días vacíos o si se pierde la conexión con GitHub. Claude los ve por el conector.
- **Buzón para series**: tipo «Serie de varios días» y «Música para los vídeos», con número de días, fecha de inicio y redes.
- Migraciones nuevas (solo añaden la tabla `seguidos` y la columna `subidas.extra`): la 1.0.0 sigue abriendo los datos.

## 1.0.0 · 2026-11-30
- Primera versión del panel CitasWeb Redes.
- Inicio con próxima publicación, métricas del mes, cobertura de 60 días y gráfico por mes y red (Instagram, Facebook y TikTok).
- Calendario mensual y en lista con miniaturas y vídeo. Desde cada publicación: publicar ahora, pausar o reactivar, y editar texto, día y hora.
- Buzón para ideas, audios, fotos y vídeos, que se suben al repositorio para que los procese Claude, con su respuesta visible.
- Recursos: banco de voz con reproductor, fotos y vídeos.
- Conexiones: estado de GitHub y de las redes, ejecuciones del publicador, lanzamiento manual y conector MCP para Claude.
- Worker que sincroniza con GitHub cada 2 minutos, lanza el publicador cuando toca y sube el buzón. Se cierra limpio con SIGTERM.
- Contraseña con hash, sesiones seguras, límite de 5 intentos cada 15 minutos y protección CSRF.
