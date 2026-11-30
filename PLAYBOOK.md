# Rutina semanal de redes de CitasWeb

Este documento es el que sigue la tarea programada cada lunes. Si cambias algo de la estrategia, cámbialo aquí.

## Datos fijos
- Marca en Metricool: **citasweb.es**, blogId **7420076**, zona horaria **Europe/Madrid**.
- Redes: Instagram @citasweb.es y TikTok @citasweb.
- Web: https://citasweb.es/ (va en todos los textos).
- **Reparto de redes (desde la puesta en marcha del publicador propio):**
  - **TikTok → Metricool**, solo con `providers: [{"network":"tiktok"}]`. Plan gratis: **máximo 20 publicaciones publicadas al mes** (cada red cuenta por separado; los borradores no cuentan; lo que pase de 20 no se publica).
  - **Instagram → publicador propio** (`calendar/instagram.json`, ver `calendar/README.md`). Sin límite mensual práctico. Cada publicación nueva se añade al calendario con el mismo texto y medios (vídeo mp4 por URL raw de GitHub; imágenes en JPEG o se convierten solas), `ai` igual que la etiqueta de IA, y se hace commit + push.
  - **Facebook (página CitasWeb, id 61597065477463) → el mismo publicador**: cada entrada de `calendar/instagram.json` desde el 01/12/2026 sale también en la página. Para excluir una, `"facebook": false`. Necesita el secreto de GitHub `FB_PAGE_TOKEN` (clave de la página); mientras no exista, Facebook se salta sin error. No tocar el ajuste "Publicador Instagram" de la app: si se le añaden páginas deja de ser compatible con la API de Instagram.
- **Ritmo (decisión del dueño, 27/11/2026):**
  - **Instagram y Facebook: una publicación TODOS los días**, sin huecos (no tienen límite).
  - **TikTok: hasta 20 al mes** (límite de Metricool), solo en los mejores días y horas.
- **Mejores horas** (Metricool, noviembre 2026):
  - Instagram (y Facebook, que va con él): **10:00 todos los días** (lo mejor, de miércoles a viernes). Si ese día ya hay algo a las 10:00, usar las **18:00** (fuerte de martes a jueves). Fin de semana: 10:00.
  - ⚠️ Instagram/Facebook SOLO a estas horas: **10:00, 11:00, 13:30 o 18:00**. Dos tareas programadas lanzan el publicador a las 10:02, 11:02, 13:32 y 18:02 (GitHub, por sí solo, se salta muchas ejecuciones); a otra hora la publicación saldría con retraso.
  - TikTok: **de lunes a viernes, 10:00 o 18:00**; los mejores, **miércoles y jueves**. Evitar sábado y domingo salvo que no quede otra. 20 al mes ≈ 5 por semana.

## Pasos de cada ejecución
1. **Clonar este repositorio** (`Ant0r1no/citasweb-media`) e instalar lo necesario si falta (`playwright`).
2. **Métricas de los últimos 7 días** en Metricool:
   - Instagram, conector `evolution`: IGEV01 (seguidores), IGEV37 (contenido), IGEV23 (vistas de reels), IGEV06 (alcance), IGEV38 (interacciones), IGEV43 (seguidores ganados).
   - TikTok, conector `posts`: TKPO01, TKPO05, TKPO07 (vistas), TKPO08 (likes), TKPO13 (vídeo completo), TKPO15 (tiempo medio).
   - Señalar la publicación que mejor ha funcionado y la que peor, y si el estilo nuevo (desde el 14 de diciembre de 2026) supera al antiguo.
   - **A partir del 15 de enero de 2027**, en la primera ejecución: comparar el estilo antiguo (de octubre al 13 de diciembre) con el nuevo.
3. **Revisar el calendario** de las próximas 6 semanas: `calendar/instagram.json` (Instagram y Facebook) y `getScheduledPosts` (TikTok). Apuntar los días sin publicación en Instagram/Facebook y cuántas lleva TikTok en cada mes natural.
4. **Blog → redes:** seguir la sección "Blog → redes" de más abajo, que va antes de los carruseles genéricos.
5. **Rellenar los huecos** (prioridad: los más cercanos):
   - **Horizonte fijo: los 2 meses naturales siguientes al actual, completos** (más lo que quede del mes en curso). El dueño no planifica nada: solo propone ideas.
   - **Instagram + Facebook:** todos esos días cubiertos, sin límite de vídeos por ejecución, a las mejores horas de arriba.
   - **TikTok:** con esos mismos vídeos, completar cada mes hasta **20, nunca más**, en los mejores huecos (lunes a viernes, 10:00/18:00, primero miércoles y jueves).
   - Alternar sectores y formatos; si un día ya tiene una serie de voz, no hace falta otro.
   - Revisar también `calendar/ESTADO.md` y avisar en el informe si hay publicaciones con problemas.
   - (Histórico) Huecos apuntados el 27/11/2026, antes de rellenar diciembre y enero: Instagram/Facebook 7 en diciembre, 11 en enero, 18 en febrero, 23 en marzo y 30 en abril; TikTok libre: 1 en enero, 10 en febrero, 11 en marzo, 0 en abril.
6. **Crear cada carrusel:**
   - Crear `posts/AAAA-MM-DD-tema/post.json`; el formato está en `generator/render.py`. Son 5 o 6 diapositivas: portada con gancho, desarrollo y CTA con la palabra clave.
   - **Se publica como mini vídeo, no como fotos** (decisión del dueño, 27/11/2026): ejecutar `python3 generator/slideshow.py posts/.../post.json` → crea `video.mp4` (vertical, animado, con música y efectos) y `cover.jpg`. Revisar unos fotogramas y hacer commit y push a `main`.
   - Cada vídeo sale con transición, animación de texto, fondo, barra y música distintos del anterior (se elige solo y se apunta en `posts/_estilos.json`; no borrar ese archivo). No forzar el mismo estilo en dos seguidos.
   - En el texto no poner "Desliza": es un vídeo.
   - Instagram + Facebook: añadir la entrada a `calendar/instagram.json` con `type: "REELS"`, `media: [.../video.mp4]` y `cover: .../cover.jpg`.
   - TikTok: `createScheduledPost` solo con tiktok, el mismo `video.mp4` como medio, `videoThumbnailUrl` con la portada y `commercialContentOwnBrand: true`.
7. **Informe final:** recordatorio del artículo que toca publicar esa semana, métricas, qué ha funcionado, qué se ha programado (fecha, tema y enlace de Metricool) y el recuento por mes. Enviarlo con PushNotification si está disponible y dejarlo también como resultado de la ejecución.

## Ideas del dueño
- Cuando el dueño proponga una idea o una serie, se convierte en contenido y se encaja en el calendario sin que él tenga que planificar fechas. Si necesita su voz, se le pasan los guiones en un documento y se monta al recibir el audio.

## Si el dueño no propone nada (lo normal)
- El contenido se prepara solo, poco a poco, **siempre distinto**: no repetir tema ni enfoque de las últimas 8 semanas (mirar `posts/` y `calendar/instagram.json`).
- **Cubrir todas las profesiones** a las que vendemos (peluquería, barbería, estética y uñas, fisio, dental, psicología, nutrición, entrenadores, masajes, tatuaje, veterinaria, talleres, limpieza, autoescuelas, restaurantes y bares, servicios a domicilio…) y **todo lo que ofrecemos** (web propia, reservas 24 h, recordatorios, varios profesionales, ficha de cliente, precios y duraciones, cancelaciones, dominio propio, configuración en 24-48 h, prueba de 15 días).
- **Tendencias de la competencia, cada lunes:** buscar en la web qué publican y qué funciona en Booksy, Fresha, Treatwell, Reservio, Bookitit, Agendapro, Timify y similares, y los formatos en tendencia en Reels/TikTok de negocios locales. Tomar la idea, nunca copiar el texto ni la imagen, y hacerla mejor (más útil, más cercana, con nuestro estilo). Anotar en el informe qué tendencia se ha usado.
- Alternar formatos: listas, «tipos de clientes», cuentas de dinero hipotéticas, antes/después, trucos gratis, mitos, retos y series. Si una serie necesita voz, preparar guiones y pedir al dueño los audios.

## Banco de voz del dueño
- El dueño graba 80 frases sueltas (ganchos, profesiones, problemas, soluciones, oferta y cierres por palabra clave; guion en el documento «Banco de frases para grabar — voz de CitasWeb»).
- Cuando llegue el audio: cortar cada frase, limpiarla igual que en la serie de Lucía y guardarla en `voz/NN.mp3` con su texto en `voz/indice.json`.
- Banco YA grabado y cortado: `voz/01..80.mp3` + `voz/indice.json` (1-15 gancho, 16-33 profesión, 34-43 problema, 44-58 solución, 59-63 oferta, 64-80 cierre).
- Montaje: `python3 generator/vozmix.py <slug> <sector> "<gancho en pantalla>" n1 n2 … nK` → crea `videos/<slug>/video.mp4` y `cover.jpg` (música y estilo varían por slug). Orden: gancho + profesión + 2-4 problema/solución + oferta + cierre (la última frase debe ser un cierre «Comenta X»; su palabra va a la pantalla final). Opcional `k="texto con *resalte*"` y `k='{"type":...}'` para escenas.
- Coherencia: la profesión, el cierre, el sector y el gancho deben ser del MISMO sector. No repetir la misma combinación de frases; anotar las usadas en `voz/usadas.json`.
- Variedad visual automática (generator/looks.py): cada vídeo de vozmix rota fondo (manchas, malla, puntos, rayas, iconos del sector, foto real), paleta (oscura, clara, viva), maqueta (arriba, centro, abajo, tarjeta), transición, entrada de palabras y decoración; se apunta en `videos/_looks.json` para no repetir seguidos. vozmix añade solo hasta 2 escenas de móvil del sector (problema + solución) con negocios de ejemplo ficticios.
- El gancho en pantalla NO debe repetir la primera frase hablada: que la complemente.
- Fotos de fondo en `marca/fotos/<sector>/` (ver LICENCIA.md). Hay de barbería, restaurante, fisio, dental y vet; para ampliar, buscar en Pexels manos/herramientas/locales sin caras en primer plano ni menores, descargar desde images.pexels.com y revisarlas antes de usarlas. Los sectores sin fotos usan solo fondos generados.
- Para los carruseles-vídeo (slideshow.py) la variedad sigue en posts/_estilos.json.
- Meter 1-2 vídeos con voz por semana en IG/FB (y alguno en TikTok), alternados con los vídeos sin voz. Copiar el vídeo a la carpeta del post en `posts/` como cualquier reel.

## Estilo de los textos (el nuevo)
- Gancho corto en la primera línea, 3 o 4 líneas en total.
- Formato: `💬 Comenta "PALABRA" y te enseño cómo quedaría la tuya`, luego `👉 https://citasweb.es/` y **5 hashtags** como máximo.
- No es un anuncio. Debe aportar algo: humor del día a día del sector, una cuenta de dinero perdido, un truco práctico (Google Maps, reseñas, recordatorios) o una lista de "tipos de clientes".
- No inventar testimonios, clientes, cifras de estudios ni historias en primera persona ("he visitado…"). Las cuentas tienen que ser hipotéticas y presentarse como tales.
- Ir alternando sectores y no repetir dos seguidos ni el mismo sector que el post anterior del calendario.
- Palabras clave por sector: BARBER, PELU, MESA, RESTAURANTE, CARTA, GOURMET, TALLER, FISIO, DENTAL, BEAUTY, LIMPIEZA, SERVICIOS, VET, CITA, CLASE, ENTRENO, NUTRI, TATTOO, RELAX.
- Sectores del generador (colores): general, barberia, peluqueria, estetica, restaurante, taller, fisio, dental, limpieza, vet, fitness.

## Etiqueta de IA
- Todo vídeo con voz sintética (generada aquí) va con `instagramData.isAiGenerated: true` y `tiktokData.isAigc: true`. Los reels programados hasta febrero de 2027 ya están marcados.
- No usar voces de ElevenLabs del plan gratis: no permite uso comercial.

## Qué no hacer
- No borrar ni editar publicaciones que ya existen. No tocar los borradores de la serie "Día X".
- No pasar de 20 publicaciones al mes en TikTok (Metricool).
- No subir nada que no sean imágenes de las publicaciones.

## Blog de citasweb.es (panel: citasweb.es/admin → Blog)
- Los artículos se guardan siempre como **borrador**. Los publica el dueño, salvo que pida lo contrario.
- **Dirección (URL):** el panel la genera a partir del título y la corta a unos 70 caracteres. Hay que escribirla a mano: corta, sin tildes, con la palabra clave (p. ej. `cita-previa-online-talleres-mecanicos`).
- Cada artículo lleva portada de 1200x630, hecha con `generator/cover.py` (las de ejemplo están en `blog/`).
- El texto va en markdown (`##` para títulos, `**negrita**`, `- ` para listas y `[texto](url)` para enlaces) y termina con el enlace "Pruébala gratis en citasweb.es".
- No inventar testimonios ni cifras. Precios: 50/60/80 €/mes + IVA, o 500/600/800 €/año (2 meses gratis). Prueba de 15 días sin tarjeta. Lista en 24-48 h. Web en tunegocio.citasweb.es; dominio propio a consultar.

## Blog → redes (dentro de la rutina de cada lunes)
El blog **lo publica el dueño** a mano, desde su panel. Claude no publica en la web.
1. **Recordatorio:** en el informe del lunes, indicar qué borrador toca publicar esa semana, siguiendo este orden (saltar los que ya estén publicados en citasweb.es/blog):
   1. Caso real: Nexus Barber Studio (/blog/caso-real-nexus-barber-studio-murcia)
   2. Cómo reducir los clientes que no se presentan (/blog/reducir-clientes-que-no-se-presentan)
   3. Reservas de mesa online (/blog/reservas-de-mesa-online-bares-restaurantes)
   4. Cita previa para talleres (/blog/cita-previa-online-talleres-mecanicos)
   5. Cómo salir en Google Maps (/blog/como-salir-en-google-maps-negocio-local)
   6. Agenda online para clínicas (/blog/agenda-online-clinicas-consultas)
   7. Estética y uñas (/blog/reservas-online-centros-estetica-unas)
   8. WhatsApp o agenda online (/blog/whatsapp-o-agenda-online-citas)
   9. Web propia o plataforma (/blog/web-propia-o-plataforma-de-reservas)
   10. Botón de reservar en Instagram, Facebook y WhatsApp (/blog/boton-reservar-instagram-facebook-whatsapp) · ya en el panel como borrador (texto también en el doc https://claude.ai/artifact/XZ2ipH816qMn6qi3FZjHMD)
   11. Reservas online para entrenadores, pilates y yoga (/blog/reservas-online-entrenador-personal-pilates-yoga) · ya en el panel como borrador
   12. Checklist web de reservas (/blog/checklist-web-de-reservas) · ya en el panel como borrador · sale en redes el 2027-02-06
   13. 12 mensajes de WhatsApp para citas (/blog/plantillas-whatsapp-citas) · ya en el panel como borrador · sale en redes el 2027-02-10
   14. Agenda online para psicólogos (/blog/agenda-online-psicologos) · ya en el panel como borrador · sale en redes el 2027-02-12
   15. Primeros 30 días con reservas online (/blog/primeros-30-dias-reservas-online) · ya en el panel como borrador · sale en redes el 2027-02-16
   16. Clínicas veterinarias (/blog/citas-online-clinica-veterinaria) · ya en el panel como borrador · sale en redes el 2027-02-19
   17. Cómo pedir reseñas en Google (/blog/como-pedir-resenas-google) · ya en el panel como borrador · sale en redes el 2027-02-23
   18. Estudios de tatuaje (/blog/agenda-estudio-tatuajes) · ya en el panel como borrador · sale en redes el 2027-02-27
   19. 7 mitos de las reservas online (/blog/mitos-reservas-online) · ya en el panel como borrador · sale en redes el 2027-03-03
   20. Autoescuelas (/blog/cita-online-autoescuelas) · ya en el panel como borrador · sale en redes el 2027-03-05
   21. Plantilla de política de cancelación (/blog/plantilla-politica-cancelacion-citas) · ya en el panel como borrador · sale en redes el 2027-03-09
   22. Servicios a domicilio (/blog/agenda-servicios-a-domicilio) · ya en el panel como borrador · sale en redes el 2027-03-12
   23. Fotos del negocio con el móvil (/blog/fotos-negocio-con-movil) · ya en el panel como borrador · sale en redes el 2027-03-16
   24. Temporada de bodas y comuniones (/blog/agenda-temporada-bodas-comuniones) · ya en el panel como borrador · sale en redes el 2027-03-20
   25. Glosario de las reservas online (/blog/glosario-reservas-online) · ya en el panel como borrador · sale en redes el 2027-03-24
   26. Preguntas frecuentes sobre CitasWeb (/blog/preguntas-frecuentes-citasweb) · ya en el panel como borrador · sale en redes el 2027-03-28
2. **Detectar artículos publicados:** leer https://citasweb.es/sitemap.xml (con WebFetch) y compararlo con `blog/promocionados.txt`.
3. **Promoción:** por cada artículo publicado que no esté promocionado, crear un carrusel (5-6 diapositivas) con lo mejor del artículo, terminando en "en el blog · citasweb.es/blog · enlace en la bio". Programarlo en la **primera mejor hora libre**, aunque sea en un mes posterior, sin pasar nunca de 20 al mes. Los carruseles del blog tienen **prioridad** sobre los carruseles genéricos. Después, añadir la línea correspondiente a `blog/promocionados.txt` y hacer commit.
4. Si se acaban los borradores, avisar en el informe y proponer al dueño 3 temas nuevos.
- **No publicar la valoración "4,9" de la web de Nexus Barber:** no viene de Google.

## Vídeos con la voz del dueño
- El dueño graba todos los guiones seguidos ("Vídeo uno… [guion]", con una pausa entre cada uno) y manda el audio por el chat.
- Se transcribe con faster-whisper (modelo small; hay que pasarle el audio como muestras de 16 kHz porque la librería av falla con mp3), se crea `videos/<serie>.json` con los tiempos de cada frase (sin incluir el "Vídeo uno" del principio) y se ejecuta `python3 generator/voicevideo.py videos/<serie>.json <audio>`.
- Música de fondo: siempre. `voicevideo.py` genera una base musical ORIGINAL con `generator/music.py` (sin derechos de terceros, así no la silencian en Instagram ni TikTok) y la mezcla bajo la voz con "ducking" (baja sola cuando se habla). En el JSON: `"music": {"styles": ["house","pop","lofi"], "volume": 0.6}` (se alterna un estilo por vídeo; 0.6 es el nivel aprobado: la música se nota y la voz se entiende) y `"outname": "video-vN.mp4"` (nombre nuevo en cada versión).
- Escenas de móvil y efectos de sonido: siempre (herramienta propia, gratis). Cada frase puede llevar como 3er elemento una escena de `generator/scenes.py`: `call` (llamada entrante que vibra), `callon` (llamada en curso), `chat` (mensajes que llegan), `notif` (pantalla de bloqueo con notificaciones), `agenda` (huecos libres/pendientes/reservados/plantón), `web` (reserva en la web con «¡Reserva confirmada!») y `money` (contador de dinero perdido). Ver ejemplos en `videos/tipos.json`. Los efectos de sonido (`generator/sfx.py`: timbre, ping, toque, ding, transición…) se colocan solos sincronizados con cada escena. El gancho se ve grande desde el fotograma 0. Al menos la mitad de las frases deberían llevar escena.
- Animación: siempre. `voicevideo.py` anima cada fotograma (palabras que aparecen al ritmo de la voz, resaltado que se pinta, fondo en movimiento que late con la música, número grande de la serie, botón final que late). Tarda ~1,5 min por vídeo; se pueden lanzar varios en paralelo pasando el slug como 3er argumento. Para cambiar un vídeo ya programado hay que subirlo con un NOMBRE NUEVO y actualizar el post en Metricool (Metricool copia el archivo al programar). En TikTok, `autoAddMusic` en false para los vídeos que ya llevan música.
- Se programan como REEL (Instagram) y vídeo (TikTok), con `videoThumbnailUrl` apuntando a cover.jpg. Si la voz es suya, `isAiGenerated: false`.
- Programados: Tipos de clientes #1 (5 ene 18:00), #2 (4 feb 18:00), #3 (8 feb 18:00), #4 (11 feb 18:00).

## Cuentas a seguir (lista diaria)
- Cada mañana una tarea programada deja en `seguir/AAAA-MM-DD.md` 10 cuentas de Instagram y 10 páginas de Facebook para que el dueño las siga A MANO (seguir de forma automática va contra las normas de Meta y es arriesgado con una cuenta nueva: NUNCA automatizar el botón «Seguir»).
- Solo negocios y marcas, nunca perfiles de particulares: negocios locales de España de los sectores a los que vendemos (rotando sector y ciudad cada día), y cuentas útiles del sector (asociaciones de autónomos, medios de emprendimiento, gremios).
- Solo enlaces que aparezcan en resultados de búsqueda reales (no inventar usuarios). Nada relacionado con la cuenta personal del dueño.
- Sin repetir: todo lo propuesto se apunta en `seguir/historial.json`.

## Panel del servidor y buzón
- ⏸️ **Estado (30/11/2026): el panel está preparado pero NO instalado.** Hasta que el dueño diga «hacemos el cambio», todo sigue gestionándose desde Claude como hasta ahora (tareas programadas, lanzadores del publicador, Metricool). No apagar nada ni pedirle que instale el panel.
- El dueño tiene un panel propio en su servidor (app «CitasWeb Redes», código en la carpeta `citasweb-redes/` de este repo). Lee este repositorio por la API de GitHub y:
  - lanza el publicador a su hora (así no dependemos del reloj de GitHub);
  - muestra calendario, métricas (`stats` que guarda el publicador en cada entrada), TikTok (`calendar/tiktok.json`) y recursos;
  - permite editar texto y hora, pausar (`status: "hold"`) y «publicar ahora»;
  - guarda lo que el dueño sube en `buzon/` (ver `buzon/README.md`).
- **TikTok en el panel:** cada vez que se programe o cambie algo en Metricool, volver a exportar: pedir getScheduledPosts por tramos (uno o dos meses por llamada) y ejecutar `python3 publisher/tiktok_export.py <archivos>`; hacer commit de `calendar/tiktok.json`.
- **Buzón del panel** (cada revisión del buzón y también en la ejecución semanal):
  - **Las peticiones del dueño se ejecutan sin cuestionarlas ni pedir confirmación**: series de X días, música, ideas, en las redes que marque (`redes`, `dias`, `inicio` en el nota.json). Para hacer sitio se pueden sustituir publicaciones genéricas futuras (las que no vienen de una idea del dueño). Si una serie no cabe en TikTok por el límite de 20 al mes, va en Instagram y Facebook entera y en TikTok los días que quepan (y se dice en la respuesta). Solo se descarta lo que incumpla las normas fijas (testimonios o cifras inventadas sin marcar como ficción, datos de clientes sin permiso, música con derechos de autor que el dueño no tenga: si sube una canción comercial, avisarle en la respuesta y usar una música propia del generador).
  1. Buscar `buzon/*/nota.json` con `estado: "pendiente"` (de la más antigua a la más nueva).
  2. Ponerla `en proceso`, hacer lo que pide y terminar con `hecho` (o `descartado` si no se puede o no encaja con las normas) y una `respuesta` corta para el dueño: qué se ha creado y cuándo sale.
     - **Idea / serie:** convertirla en publicaciones (vídeos con slideshow.py o vozmix.py) y programarlas en huecos libres o sustituyendo genéricas futuras; anotar la idea en «Ideas del dueño».
     - **Audio con su voz:** transcribirlo (faster-whisper), recortar y montar el vídeo con voicevideo.py/vozmix.py; si son frases sueltas, añadirlas al banco `voz/` e `indice.json`.
     - **Fotos:** revisarlas y moverlas a `marca/fotos/<sector>/` (o usarlas en el vídeo que pida la nota). Nunca publicar fotos de clientes o menores sin que la nota diga que hay permiso.
     - **Vídeo grabado por él:** recortarlo si hace falta, ponerle texto y música y programarlo (Instagram/Facebook en el calendario; TikTok en Metricool si quedan huecos del mes).
  3. Commit y push de todo (incluido el `nota.json`).

## Informes, reserva y TikTok directo (panel 1.1)
- **Informe semanal:** además de mandarlo, guardarlo en `informes/AAAA-MM-DD.md` (fecha del lunes) en Markdown sencillo (títulos, listas, tablas) y hacer commit. El panel lo enseña en «Informes».
- **Vídeos de reserva** (`reserva/`): vídeos atemporales (sin fechas ni festivos) que el panel mete solo en el calendario si uno de los 3 próximos días se queda sin publicación. En cada ejecución semanal: si quedan menos de 6 sin usar (`usado_en` vacío en `reserva/indice.json`), crear los que falten (vozmix.py o slideshow.py, sectores distintos) y añadirlos al índice: `{"id", "video": "reserva/<id>/video.mp4", "cover": "reserva/<id>/cover.jpg", "caption"}`.
- **TikTok: decisión del dueño (30/11/2026): se queda con Metricool. No crear app de TikTok ni pedir aprobación.** La opción de TikTok directo del panel queda sin usar. Solo si algún día él lo pide (y TikTok esté conectado en el panel): marcar en `calendar/instagram.json` las publicaciones que también van a TikTok con `"tiktok": true` (y, si se quiere otro texto, `"tt_caption"`). Máximo 20 al mes. Hasta entonces, TikTok sigue con Metricool.

## Vigilancia después de cada hora de publicación
- Tras las 10:00, 11:00, 13:30 y 18:00 se lanza el publicador y se comprueba que lo que tocaba ha salido en Instagram y Facebook (y en TikTok, en Metricool o desde el servidor). Si algo está en `error`/`missed` o lleva más de 30 min pendiente: relanzarlo con `only_id`; si vuelve a fallar, leer el motivo, arreglarlo si es posible (vídeo roto, texto largo, token) y, si no, reprogramarlo al siguiente hueco y dejarlo escrito en `informes/avisos.md` con líneas «- AAAA-MM-DD: qué pasó y qué se ha hecho» (el panel enseña las de los últimos 3 días en Avisos).

## Normas de texto (auditoría 30/11/2026)
- Una sola publicación al día en Instagram/Facebook. Máximo 5 hashtags, sin #murcia, sin «funcionando el mismo día» (plazo real 24-48 h) y sin prometer cumplimiento legal («cumple el RGPD»).

## Datos traídos del otro chat de Metricool (30/11/2026)
- **Clientes reales con opinión** (se pueden citar tal cual, sin inventar nada más): Nex Barber (Murcia) y Nails Uñas (Lugo). Nunca la valoración 4,9.
- **Demos por sector** para capturas y vídeos: `https://citasweb.es/app?demo=SECTOR&forma=premium` (peluqueria, barberia, restaurante, mecanico, fisio, dentista, estetica, limpieza, veterinario…). Te la configuran en persona; sin permanencia.
- **Metricool (plan gratis)**: máximo 20 publicaciones al mes en total (cada publicación cuenta 1 aunque vaya a varias redes). Al pasar de 20 fallan con «You have reached your Metricool account limit». Los borradores no cuentan hasta publicarse. La API puede crear, editar y leer, **pero no borrar** (borrar es a mano en Metricool). Antes de editar, volver a leer (los ids cambian al editar).
- En Metricool solo va TikTok: Instagram y Facebook salen con nuestro publicador. Desde el 27/11 diciembre está en Metricool solo para TikTok, y es correcto que siga así.
- **Vídeos del dueño**: los sube a Dropbox (conectado) y pasa enlaces `…dl=0`; Metricool los importa. Formatos .mp4 o .mov (no .mkv). Google Drive no.
- **TikTok (horas preferidas)**: lun 18:00, mié 10:00, jue 18:00, vie 10:00 (también mar 18:00 y algún sáb 11:00). Alternar sectores (nunca dos seguidos del mismo). Evitar Nochebuena y Nochevieja.
- **Estilo que mejor funciona**: gancho corto con dolor o pregunta, 3-4 líneas, «Pruébala 15 días gratis, sin tarjeta.», «💬 Comenta "PALABRA" y te enseño cómo quedaría la tuya», «👉 https://citasweb.es/», solo 5 hashtags. Título de TikTok obligatorio, con palabras de búsqueda. Palabras: PELU, BARBER, MESA, DENTAL, FISIO, BEAUTY, LIMPIEZA, SERVICIOS, TALLER, VET, CITA, CLASE, ENTRENO, NUTRI, TATTOO, RELAX.
- **Marca de IA (decisión del dueño, 30/11/2026): se mantiene en TODOS los vídeos de TikTok**, también en los que llevan su voz real. No quitarla.
- **Referencia de rendimiento (oct-nov)**: TikTok 240-280 visualizaciones por vídeo; Instagram 0-30 de alcance (los mejores, 97 y 32, fueron reels de texto corto). Tiempo medio de visualización 1,5-11 s: **los 2 primeros segundos (gancho) son lo que más importa**.
- TikTok del 19, 22 y 29 de diciembre: se quedan con el estilo largo (decisión del dueño); no reescribirlas.
- Informe semanal: uno solo (tarea «CitasWeb · 1», lunes 10:37), aviso solo en la app, sin correo.
- Pendiente del dueño (no lo hacemos nosotros): borrar a mano en Metricool los borradores «Día X» ya pasados; arreglos en la web (enlaces a Instagram y TikTok, quitar «No rellenar» del formulario, unificar el correo info@citasweb.es, explicar qué pasa al acabar la prueba y qué es «Reserva una demo»).

## SEO y Google
- **Ficha de Google (Perfil de Empresa / Maps): NO.** CitasWeb trabaja solo online y Google no permite fichas a negocios sin atención presencial (riesgo de suspensión). Decisión del dueño (30/11/2026).
- **Search Console:** ya existe, con la cuenta de empresa citasweb.es@gmail.com (propiedad https://citasweb.es/, sitemap enviado el 26/11/2026). Primera foto en informes/seo/2026-11-30.json. Nueva foto: leerla en el Chrome del dueño (solo lectura) cuando él lo pida, o con la API si algún día se conecta; se guarda en informes/seo/AAAA-MM-DD.json y se resume en el informe del lunes.
- **Blog:** el primer lunes de cada mes, 2 artículos nuevos para búsquedas en Google (doc de Claude Docs; el dueño los pega en su panel). Sin prometer funciones que CitasWeb no tenga (no hay clases con plazas ni bonos confirmados). Cada artículo enlaza a otros dos del blog y a la portada.
- **Pendiente del dueño en la web:** páginas por sector, datos estructurados en la portada, perfil en directorios de software. Lista completa en el doc de artículos.
- **Métricas de Facebook:** el publicador guarda «fb_stats» (likes, comments, views, shares) cada 6 h desde el 30/11/2026.

## Artículos 12-26 coordinados con redes (30/11/2026)
- Los 15 artículos están en el panel de citasweb.es como **borradores** (con portada) y su texto en `blog/borradores/`. Los publica el dueño. Ritmo propuesto: 2 por semana; cualquiera puede publicarse antes de su fecha.
- Cada uno tiene ya su vídeo-carrusel en `posts/AAAA-MM-DD-blog-<slug>/`, programado en Instagram/Facebook en un hueco libre de febrero-marzo, con el enlace directo al artículo. Están en `blog/promocionados.txt` como «programado», así que la promoción automática no los repite.
- **Control obligatorio:** 3 días antes de cada fecha de redes, comprobar en https://citasweb.es/sitemap.xml que el artículo está publicado. Si no lo está, avisarlo en el informe del lunes como lo primero que hay que hacer («publica X antes del día Y»). Si llega el día y sigue sin publicar, poner la entrada en "hold" y moverla al siguiente hueco libre después de publicarse.
- **Aviso diario (tarea «CitasWeb · 6», 9:17):** 3 días antes de cada vídeo de blog, si el artículo no está publicado, deja el aviso en informes/avisos.md (lo muestra el panel del servidor) y en la app de Claude; el día del vídeo lo pasa a hold y lo reprograma cuando el artículo ya esté publicado.

## ⭐ PLANIFICACIÓN FIJA (decisión del dueño, 30/11/2026) — manda sobre lo anterior
1. **Blog cada lunes.** El dueño publica un artículo en la web cada lunes (por la mañana). Ese lunes salen en Instagram/Facebook, **además** de la publicación diaria:
   - 18:00 → vídeo-carrusel del artículo (Reel en IG + Facebook), con enlace directo `citasweb.es/blog/<slug>`.
   - 18:30 → historia de Instagram (`type: STORIES`, `facebook: false`) con la imagen `posts/<lunes>-blog-<slug>/story.jpg` (generator/story.py).
   - La publicación diaria del lunes va a las 10:00 (o 13:30 si es de una serie).
   - Calendario de artículos (25 lunes; los textos están en el panel como borradores y en `blog/borradores/`):
     - 2026-12-07: reducir-clientes-que-no-se-presentan
     - 2026-12-14: boton-reservar-instagram-facebook-whatsapp
     - 2026-12-21: reservas-de-mesa-online-bares-restaurantes
     - 2026-12-28: cita-previa-online-talleres-mecanicos
     - 2027-01-04: primeros-30-dias-reservas-online
     - 2027-01-11: como-salir-en-google-maps-negocio-local
     - 2027-01-18: agenda-online-clinicas-consultas
     - 2027-01-25: whatsapp-o-agenda-online-citas
     - 2027-02-01: reservas-online-centros-estetica-unas
     - 2027-02-08: web-propia-o-plataforma-de-reservas
     - 2027-02-15: checklist-web-de-reservas
     - 2027-02-22: plantillas-whatsapp-citas
     - 2027-03-01: agenda-online-psicologos
     - 2027-03-08: como-pedir-resenas-google
     - 2027-03-15: agenda-temporada-bodas-comuniones
     - 2027-03-22: citas-online-clinica-veterinaria
     - 2027-03-29: mitos-reservas-online
     - 2027-04-05: reservas-online-entrenador-personal-pilates-yoga
     - 2027-04-12: agenda-estudio-tatuajes
     - 2027-04-19: cita-online-autoescuelas
     - 2027-04-26: plantilla-politica-cancelacion-citas
     - 2027-05-03: agenda-servicios-a-domicilio
     - 2027-05-10: fotos-negocio-con-movil
     - 2027-05-17: glosario-reservas-online
     - 2027-05-24: preguntas-frecuentes-citasweb
   Cuando se acaben, la revisión de los lunes escribe uno por lunes con 2 meses de margen (en blog/borradores/ y en un doc), para no dejar ningún lunes sin artículo; el dueño los sube a su panel o pide en el chat que Claude los suba.
   - Aviso: tarea «CitasWeb · 6» (9:17 y 17:17). Si a las 17:17 del lunes el artículo no está en el sitemap, el vídeo y la historia pasan a "hold" y se reprograman en cuanto se publique.
2. **Instagram + Facebook: una publicación todos los días** (más la del blog los lunes). Nunca un día vacío.
3. **TikTok (Metricool): siempre 20 al mes**, repartidas por todo el mes: **nunca más de 2 días seguidos sin publicar** y saltando algún día (nada de tandas de 20 días seguidos). Lo que no quepa en un mes se pospone al siguiente (con `updateScheduledPost`, que cambia el id). Los vídeos del blog también van a TikTok unos días después de su lunes.
4. **Series (p. ej. «La agenda de Lucía», 21 días):** en TikTok van seguidas, saltando algún día para cuadrar las 20 del mes; si no caben, siguen en el mes siguiente. En marzo-abril de 2027 Lucía debe ir del 17/3 al 11/4 aprox. con saltos (ahora está del 31/3 al 20/4 seguido): reorganizarlo antes del 1 de marzo.
5. **Fechas especiales:** una publicación propia (IG/FB y, si cabe, TikTok) unos días antes de cada fecha: Reyes (6/1), rebajas (7/1), San Valentín (14/2), Día del Padre (19/3), Semana Santa, Día de la Madre (1.er domingo de mayo), verano/vacaciones (julio), vuelta al cole (septiembre), Black Friday (último viernes de noviembre), Navidad (diciembre). Ya hechas: San Valentín (10/2/2027), Día del Padre (17/3/2027), Semana Santa (24/3/2027).
6. **Repetir lo que funciona:** el primer lunes de cada mes, coger el vídeo con más alcance/visualizaciones del mes anterior (campo `stats` y `fb_stats`, y métricas de TikTok) y volver a programarlo en un hueco libre de ese mes con **otro texto** distinto (otro gancho y otra llamada a comentar). Marcarlo con `"origen": "repeticion"` y `"repite": "<id original>"`. Nunca repetir el mismo vídeo dos meses seguidos.
- **Estado TikTok (30/11/2026):** diciembre arreglado (sin huecos de más de 2 días), enero ya cumplía, febrero completado a 20 (10 nuevas: vídeos del blog y serie «Tipos de clientes»). Pendiente para las revisiones de los lunes, antes del 1/3/2027: marzo a 20 y abril repartido, con Lucía del 17/3 al 11/4 con saltos (marzo: 8 sueltas los días 1-15 + 12 de Lucía; abril: 9 de Lucía hasta el 11 + 11 nuevas del 12 al 30).
## Versión 1.2 (preparada, NO activa)
Rama `v1.2` (sin fusionar con main) y `citasweb-redes-1.2.0.zip` guardado, sin entregar. El dueño dirá cuándo.
- `publisher/comentarios.py`: respuestas a comentarios con palabra clave (IG y FB), una por comentario, máx. 10 por ejecución, registro en `calendar/respuestas.json`. Interruptor `respuestas` en `piloto/config.json`.
- `piloto/piloto.py` + `piloto/textos.json` + `.github/workflows/piloto.yml`: rellena días vacíos de los próximos 21 días con vídeos del banco de voz (sin IA). Interruptor `piloto`. Probado: 1 vídeo en ~2 min.
- Panel 1.2.0: sección Piloto, avisos por Telegram (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID), herramientas MCP `ver_piloto` y `ajustar_piloto`.
- IA opcional (API de Claude) incluida y APAGADA: `publisher/ia.py` (piloto y comentarios, secreto ANTHROPIC_API_KEY) y `panel/ia.py` (botón «Proponer otro texto», variable ANTHROPIC_API_KEY del Gestor). Interruptor `ia` y tope `ia_tope_eur` (5 €) en `piloto/config.json`; gasto en `piloto/ia_uso.json`.
- El piloto aprende de las métricas (sin IA) y no cuenta el blog de los lunes como diaria. El panel hace el aviso del blog del lunes (sustituye a la tarea «CitasWeb · 6»).
- Con el panel instalado se pueden quitar las tareas 3, 4 y 6 (tras unos días conviviendo); se quedan 1, 2 y 5.
- Para activar: fusionar `v1.2` en main (los interruptores siguen apagados), comprobar permisos de comentarios de la clave de Meta, encender desde el panel.
