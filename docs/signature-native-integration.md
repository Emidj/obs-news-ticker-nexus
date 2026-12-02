# Signature: primera integración nativa

Paquete de prueba disponible: `dist/OBS-News-Ticker-NEXUS-1.1.0-Windows-x64-Setup.exe`.
Plugin e instalador identifican la versión 1.1.0. El paquete incorpora los
86 PNG de runtime Signature y su efecto; se verificaron los hashes de sus
117 recursos incrustados. Las pruebas del instalador pasan 22/22 con raíces
aisladas de OBS 32 y 33, incluidas rutas Unicode largas. El informe exacto
del ejecutable entregado es `validation/installer-1.1.0-final-report.json`.
Las notas de compilación sin instalador que aparecen más abajo describen
la etapa anterior al empaquetado. No se instaló en el OBS habitual.

## Alcance implementado

La categoría Signature contiene once estilos normales con IDs 17–27. Los
IDs 0–16 y los grupos Normal/Compact se conservan. Se registra la categoría
en las propiedades y se deriva el grupo desde el estilo guardado al cargar.
Cambiar de estilo aplica su paleta sin modificar textos ni alturas del usuario.

El renderizador `src/signature-render.h` utiliza las pieles y coordenadas
aprobadas. El diseño no se sustituye por paneles genéricos del renderizador
anterior. `scripts/stage-signature.py` genera `src/signature-layouts.h`,
empaqueta las máscaras por canales y copia los recursos a `data/graphics/signature/`.
`scripts/build.py` ejecuta esta preparación antes de compilar.

El efecto `data/effects/signature.effect` conserva el material predeterminado,
aplica colores/opacidad mediante máscaras y premultiplica el alfa al dibujar.
El tono 0/360 conserva el color original. Las texturas se cargan al usar un
estilo, se comparten entre fuentes y se liberan al destruir la última fuente.
No se cargan archivos ni se reconstruyen máscaras en cada fotograma.

Los textos son fuentes GDI+ nativas, editables y separadas de las pieles.
Se mantienen las noticias Twitch, mensajes propios, etiquetas de color,
entrada Playing/manual/JSON, ping-pong, fundidos, rotación meteorológica,
reloj y los cuatro modos de noticias. Para Signature se mide la tinta visible
en todos los apartados, evitando usar el margen de la fuente como centro.
Se trasladan los anclajes corregidos de las placas y la rotación de Pop Art.

Breaking News conserva el ancho automático del 65%, 1248 px sobre una fuente
de 1920 px, o el ancho personalizado existente. Utiliza su piel específica,
los cinco campos nativos, el parpadeo y la distinción entre pruebas y eventos
reales del motor compartido. Se dibuja delante en la unión con la base y se
reutiliza el anclaje de escenas para que activar su lienzo no mueva la base.

Los adornos tienen tono, interruptor, velocidad e intensidad. Las operaciones
de luz/sombra se limitan a sus máscaras. Kinetic usa engranajes separados
detrás del acero fijo; desactivar la animación dibuja la piel estática original.
Pop Art pulsa las tramas de puntos. Las letras no se animan con los adornos.

## Controles nuevos

- `signature_hue`: 0–360, ambos extremos originales.
- `signature_animated`: interruptor independiente.
- `signature_speed`: 10–300%.
- `signature_intensity`: 0–200%.
- `signature_subtitle_bg`, `signature_music_bg`: superficies adicionales,
  visibles solamente cuando existen en el estilo.
- `signature_subtitle_color`, `signature_label_color`: tintas independientes
  de subtítulo y etiqueta musical, necesarias para mantener las paletas claras
  y oscuras de las referencias sin forzar un mismo color sobre todos los textos.

Las descripciones se incorporan a los cinco idiomas de ajustes. Los nombres
de la categoría y de los estilos conservan sus nombres de diseño.

## Evidencia y límites

Resultados del 2 de diciembre de 2026: 172/172 comprobaciones específicas con
OBS 33.0.1 y 172/172 con OBS 32.2.2. La regresión anterior pasa 220/220;
además pasan meteorología 61/61, puente Playing 14/14 y observador Twitch
33/33. Se validan los ocho controles nuevos en los cinco idiomas. El informe
`validation/signature-integration-20261202.json` fija el hash del módulo,
los efectos y los registros correspondientes. Los fallos de la primera
ejecución del efecto quedan conservados en el registro inicial; no se usan
como evidencia de éxito.

Las pruebas específicas están en `tests/signature-checks.h`, activadas con
`NEXUS_TICKER_SIGNATURE_QA=1` en el ejecutable de integración. Comprueban
fondos frente a sus PNG premultiplicados (tolerancia máxima de dos niveles),
selección de categoría, colores, tono neutro, texto editable, Hype, movimiento
real de píxeles, interruptor estático, dimensiones y guardado/carga JSON.
Los modos de noticias con tinta transparente deben dejar el fondo original
sin ninguna tarjeta rectangular adicional.

Los registros versionados de validación son la autoridad para los resultados:
`validation/signature-native-test-final.log`,
`validation/signature-native-test-obs32.log` y
`validation/signature-regression-suite.log`.
Las capturas de OBS 33 se conservan en `validation/signature-obs33-captures/`.
`creative/signature-native-preview/index.html` presenta capturas reales del
motor D3D11 en pruebas aisladas; los datos son de ejemplo y Hype es una vista
previa. No son pruebas de una emisión Twitch real ni de una sesión habitual.

Esta es una compilación de desarrollo. Falta la revisión visual del consumidor
nativo con fuentes elegidas por el usuario, anchuras y alturas extremas, y el
comportamiento en escenas reales antes de declarar una versión estable. La
compilación no instala el plugin en el OBS habitual ni reconstruye el instalador.
La versión de lanzamiento no se incrementa hasta preparar la entrega.
