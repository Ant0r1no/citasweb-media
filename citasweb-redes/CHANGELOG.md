# Cambios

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
