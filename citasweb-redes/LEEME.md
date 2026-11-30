# CitasWeb Redes · panel de control

Panel para tu servidor que lo une todo: el calendario de Instagram, Facebook y TikTok, el publicador, tus archivos e ideas y Claude.

## Qué hace
- **Inicio:** próxima publicación con cuenta atrás, publicadas este mes, problemas, cobertura de los próximos 60 días y gráfico por mes y red.
- **Calendario:** mes o lista con miniaturas. En cada publicación puedes ver el vídeo, **publicarla ya**, **pausarla**, cambiar día y hora o editar el texto.
- **Buzón:** subes ideas, audios con tu voz, fotos o vídeos (hasta 50 MB). Claude los procesa y te deja la respuesta aquí.
- **Informes y Seguir:** el informe semanal de Claude y la lista diaria de cuentas a seguir, con casillas para marcar las que ya sigues.
- **Vídeos de reserva:** si un día de los 3 próximos se queda sin publicación, el servidor pone él solo un vídeo de reserva.
- **TikTok desde el servidor:** con la app de TikTok conectada (en Conexiones), las publicaciones marcadas con TikTok se suben solas. Funciona en cuanto TikTok apruebe (audite) la app; antes, TikTok no deja publicar por la API en cuentas públicas.
- **Piloto (1.2):** dos interruptores. *Rellenar días vacíos*: cuando quedan menos de 14 días cubiertos, se crean vídeos con tu voz y estilos distintos y se programan solos (sin IA, sin coste). *Respuestas a comentarios*: quien comenta la palabra del vídeo recibe la demo de su sector, una vez. Los dos vienen apagados.
- **Avisos por Telegram (1.2, opcional):** cada aviso nuevo del panel te llega al móvil.
- **Blog de los lunes (1.2):** te recuerda el artículo que toca publicar y, si un lunes a las 17:15 no está en la web, retrasa su vídeo e historia hasta que lo publiques.
- **IA opcional (1.2, apagada):** con una clave de la API de Claude (`ANTHROPIC_API_KEY`), el panel escribe textos y respuestas por sí solo, con un tope de gasto al mes. Sin clave, todo funciona igual con plantillas.
- **Recursos:** banco de voz (80 frases con reproductor), fotos y vídeos creados.
- **Conexiones:** estado de GitHub, Instagram y Facebook, últimas ejecuciones, botón para lanzar el publicador y la dirección del **conector de Claude**.
- **Trabajo en segundo plano (worker):** cada 2 minutos se sincroniza con GitHub, lanza el publicador en cuanto toca publicar algo y sube el buzón.

## Instalar (Gestor del servidor 4.x)
1. **Crea un token de GitHub** (gratis): github.com → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token.
   - Repository access: *Only select repositories* → `Ant0r1no/citasweb-media`.
   - Permissions → Repository: **Contents: Read and write** y **Actions: Read and write**.
   - Caducidad: la más larga que te deje (y apúntate renovarlo).
2. En el Gestor: **Catálogo → Subir** → elige `citasweb-redes-1.2.0.zip`.
3. Rellena las variables:
   - `GITHUB_TOKEN`: el token del paso 1.
   - `GITHUB_REPO`, `GITHUB_BRANCH` y `PANEL_ZONA`: deja lo que viene.
   - `PANEL_URL_PUBLICA`: la dirección con https con la que abres el panel (por ejemplo `https://redes.tudominio.es`). Hace falta para el conector de Claude.
   - `ANTHROPIC_API_KEY` (opcional, de pago por uso): solo si quieres la IA propia del panel. Déjala vacía si no.
   - `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` (opcionales): para recibir los avisos en Telegram. Claude te guía para crear el bot con @BotFather.
4. Instala y usa la acción **Acceso** del Gestor para poner tu contraseña (mínimo 8 caracteres).
5. Entra en el panel. En 1-2 minutos aparecen el calendario y todo lo demás.

## Conectar Claude al panel
En el panel, abre **Conexiones** y copia la dirección del conector. Después, en claude.ai: **Ajustes → Conectores → Añadir conector personalizado**, con el nombre *CitasWeb Redes* y esa dirección.
Desde entonces, en cualquier chat (también en el de siempre) Claude puede ver el panel, leer el buzón, publicar o pausar publicaciones.
No compartas esa dirección: lleva una clave dentro.

## Cómo encaja todo
- **Tu servidor (este panel):** el reloj y el mando. Decide cuándo se publica, guarda tus archivos y te lo enseña todo.
- **GitHub (`Ant0r1no/citasweb-media`):** guarda el calendario, los vídeos y el publicador. Las claves de Instagram y Facebook siguen allí como secretos, no en el servidor.
- **Claude:** crea los vídeos y los textos, rellena el calendario, procesa el buzón y programa TikTok en Metricool.

## Respuestas a comentarios: permisos
Las respuestas usan la misma clave de Instagram/Facebook que el publicador (secretos de GitHub). Si a esa clave le falta el permiso de gestionar comentarios (Instagram) o `pages_manage_engagement` (Facebook), la sección Piloto lo dice y se para esa red hasta regenerar la clave con ese permiso.

## Datos
Todo lo del servidor va en la carpeta de datos del Gestor (`panel.db`, SQLite, y los archivos en espera de subir). Las migraciones solo añaden, así que puedes volver a la versión anterior sin perder nada.
`/healthz` responde sin contraseña y comprueba la base de datos.
