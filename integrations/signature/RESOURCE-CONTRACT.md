# Signature: recursos gráficos para integración

El paquete `resources/` contiene once estilos normales. No registra fuentes,
no modifica escenas y no actualiza el instalador.

## Tamaños y anclaje

- Fondo principal: 1920 × 100 px. Los adornos conservan escala uniforme;
  el ancho adicional se reconstruye en los tramos centrales.
- Breaking News: 1248 × 28 px de referencia. Se conserva `hype_width`:
  cero significa el 65% del ancho de la fuente; un valor explícito conserva
  el comportamiento existente. Nunca convertirlo en una banda de 1920 px
  por omisión.
- Conservar las alturas configuradas al cambiar de estilo. `layout.json`
  describe las coordenadas del recurso de referencia; la integración debe
  adaptar las alturas de las bandas y reconstruir los tramos centrales,
  sin ensanchar adornos ni transformar círculos en elipses.
- `hype.relative_top` coloca la banda por encima de la base. La base no se
  desplaza al activar Hype. La banda corta se dibuja delante en la zona de
  contacto; sus píxeles transparentes no deben producir una franja vacía.

## Archivos de cada estilo

- `main.png`, `hype.png`: fondos sin datos de ejemplo, RGBA de alfa recta.
- `mask-header.png`, `mask-upper.png`, `mask-news.png` y, donde corresponda,
  `mask-subtitle.png`, `mask-music.png`: materiales editables siguiendo las
  superficies reales de las placas. Las máscaras no son capas de color
  rectangulares que se puedan dibujar encima del marco.
- `mask-accents.png`, `mask-hype-accents.png`: zonas para el control de tono.
- `mask-hype-background.png`, `mask-hype-badge.png`, `mask-hype-body.png`:
  caras editables de la banda corta, limitadas por su silueta.
- `clip-*.png`: límites de recorte. `text_safe_rects` y `hype.field_rects`
  indican posiciones para texto nativo; los textos de ejemplo solamente
  existen en `creative/signature-finished/`.
- `animation.json`, `animation-mask.png` o capas `animation-gear-*.png`:
  recursos de movimiento. Kinetic incluye fondo estacionario y primer plano
  de acero para ocluir los engranajes; no rotar el marco completo.
- `animation-hype-mask.png`: reflejos de la banda corta, sin sus letras.
- `checks.json`: comprobaciones del recurso, sin atribuirles validación OBS.

## Centrado vertical

`vertical_alignment` y `text_safe_rects` describen el centrado respecto a las
caras interiores reales. Los rectángulos máximos de recorte no determinan la
línea central: una arista inclinada puede desplazar esos rectángulos. Los
textos de la banda superior comparten su línea central; las etiquetas se
centran en su placa. Medir los límites visibles de las letras al colocarlas,
incluyendo ascendentes, descendentes y acentos. No usar la altura nominal
de la fuente como sustituto. La alineación horizontal anterior se conserva.
`text-centering.json` recoge la comprobación de las muestras con tolerancia
de medio píxel, sin atribuir esa prueba al futuro renderizador de OBS.

Paper Theatre mide la línea central de noticias únicamente sobre el material
beige: las capas turquesas inferiores no forman parte del espacio de texto.
Pop Art Riot conserva la inclinación de sus dos placas de cabecera:
`text_rotation_degrees_ccw` indica 7 grados ascendiendo hacia la derecha para
el nombre y ON AIR. Rotar alrededor del centro del espacio y medir el alfa
visible después de rotar; no inclinar las noticias, el reloj ni Breaking News.
En coordenadas de pantalla con Y descendente, esta orientación equivale a
un ángulo de -7 grados en la transformación geométrica convencional.

Ajustes de centrado de placas: Pop Art ancla el nombre y ON AIR al centro
de superficie de sus máscaras reales, en ambos ejes, manteniendo los 7 grados.
Paper Theatre usa ese mismo centro de superficie para el eje horizontal del
nombre y ON AIR; conserva sus posiciones verticales corregidas. Estos dos
ajustes horizontales están solicitados expresamente y no cambian la posición
horizontal de noticias, Now Playing, meteorología ni reloj.

## Color y opacidad

PNG sRGB de alfa recta: convertir al convenio de alfa que use el renderizador
antes de mezclar. Las máscaras son PNG L de cobertura 0–255. Multiplicar los
efectos por la cobertura y conservar el alfa de la piel; nunca tintar el
vídeo que quede detrás.

Los valores predeterminados conservan el material dibujado. Al personalizar
un fondo, cambiar su cromaticidad dentro de su máscara manteniendo sombras
y reflejos. `default_background_colors` proporciona la referencia del
material, no una orden de rellenarlo con color plano al cargar el estilo.

El tono de adornos usa 0–360 grados. Ambos extremos omiten la transformación
y conservan los bytes originales. Las muestras emplean rotación de croma
alrededor de luminancia Rec.709 y compresión de saturación para mantener el
color dentro de gama. Textos y fondos tienen controles independientes.

## Animación

Interruptor explícito, velocidad e intensidad independientes. Desactivado:
dibujar `main.png` directamente, conservando el resto de ajustes. Los
engranajes se rotan alrededor de los pivotes declarados detrás del acero.
El pulso de Pop Art solamente mezcla luz en las tramas de puntos; no mueve
contornos ni letras. Las demás operaciones modulan luces o sombras mediante
las máscaras declaradas. Estas son instrucciones de integración y recursos,
no un motor de animación OBS ya implementado.

## Procedencia y límites de fidelidad

Las láminas originales están conservadas y fijadas por hash en
`creative/signature-preparation/source-lock.json`. Los píxeles originales se
mantienen fuera de las caras de restauración antes de extraer transparencia.
Las láminas disponibles son imágenes aplanadas: no contienen los fondos
ocultos por letras ni alfa ni piezas ocultas de los engranajes. Esas áreas se
han reconstruido. No se afirma identidad con capas originales inexistentes.

Los materiales de limpieza se generaron con la herramienta de imagen
integrada. Los contornos, la composición de capas, las máscaras, las
coordenadas y la ampliación de ancho se ensamblan con los scripts locales.
Los prompts están registrados en `docs/signature-resource-prompts.txt`.

`manifest.json` identifica los archivos mediante SHA-256. La galería de
revisión muestra transparencia, tonos, ejemplos de textos y movimiento.
Después de codificar falta validar fuentes, colores, recortes, anclaje,
rendimiento y apariencia en el renderizador nativo de OBS.
