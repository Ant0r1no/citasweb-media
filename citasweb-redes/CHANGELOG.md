# Cambios

## 1.0.0 · 2026-11-30
- Primera versión del panel CitasWeb Redes.
- Inicio con próxima publicación, métricas del mes, cobertura de 60 días y gráfico por mes y red (Instagram, Facebook y TikTok).
- Calendario mensual y en lista con miniaturas y vídeo. Desde cada publicación: publicar ahora, pausar o reactivar, y editar texto, día y hora.
- Buzón para ideas, audios, fotos y vídeos, que se suben al repositorio para que los procese Claude, con su respuesta visible.
- Recursos: banco de voz con reproductor, fotos y vídeos.
- Conexiones: estado de GitHub y de las redes, ejecuciones del publicador, lanzamiento manual y conector MCP para Claude.
- Worker que sincroniza con GitHub cada 2 minutos, lanza el publicador cuando toca y sube el buzón. Se cierra limpio con SIGTERM.
- Contraseña con hash, sesiones seguras, límite de 5 intentos cada 15 minutos y protección CSRF.
