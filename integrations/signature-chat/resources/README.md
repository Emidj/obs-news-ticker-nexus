# Signature Chat — paquete gráfico para revisión

Este paquete prepara los recursos de los 11 estilos Signature. No implementa el chat ni cambia Core, el plugin, su versión, sus recursos originales o el instalador.

## Contrato gráfico

- Anchura de referencia: **1920 px**.
- Ticker original: **100 px**, sin mover, redimensionar ni editar sus imágenes.
- Altura añadida de chat: **36–55 px**, paso 1, inicial 40.
- Desplazamiento vertical del contenido: **−10 a +10 px**, paso 1, inicial 0. Mueve nombres, mensajes y ejemplos de emotes juntos; el marco queda fijo.
- El crecimiento de altura se inserta después de la coordenada y=100. Los píxeles de la capa gráfica anteriores a esa coordenada permanecen idénticos en todas las alturas. El borde inferior se desplaza hacia abajo.
- La capa del chat se dibuja detrás de la base original. Su recorte superior sigue el contorno del pie del ticker. No hay una plancha rectangular opaca detrás de sus extremos.
- Breaking News conserva su imagen, posición y dimensiones. En las láminas el desplazamiento de 28 px corresponde al espacio de demostración existente; no forma parte del recurso del chat.
- Transparencia PNG RGBA recta. No premultiplicar el archivo dos veces al integrarlo.

## Archivos

`catalog.json` enumera los 11 estilos. Cada `layout.json` contiene las 20 variantes de altura, sus coordenadas y sus rutas relativas.

Por cada altura H:

- `chat-H.png`: gráfica limpia RGBA, **1920 × (100+H)**. Su origen se alinea al origen de la base; el área superior transparente permite conservar el anclaje y los recortes de unión.
- `alpha-H.png`: alfa original del recurso, en escala de grises.
- `mask-material-H.png`: material recoloreable interior, respetando el alfa.
- `mask-accents-H.png`: borde/adornos/acentos recoloreables, respetando el alfa. El cambio de tono debe conservar luminosidad y transparencia.
- `mask-label-H.png`: material bajo la zona de etiqueta; no añade un rectángulo nuevo.
- `clip-content-H.png`: máscara geométrica de lectura para el grupo de texto y emotes. No depende de la opacidad del material. Nunca permite contenido por encima de y=100 ni fuera de la zona de lectura.
- `clip-preview-H.png`: la misma máscara con alfa RGBA para la galería. Es auxiliar, no imprescindible para el renderer final.

`source-frame.png` documenta el marco aprobado de partida. En Toxic Graffiti se conserva además el nuevo origen generado. Sus bordes se han afinado sin la fórmula periódica que producía dientes.

**`sample-words.png` es exclusivamente un ejemplo para revisión y validación. No debe integrarse como texto fijo.** Artista, usuarios, mensajes, etiqueta y emotes deben continuar siendo elementos editables/dinámicos en la implementación. Las capas limpias no contienen esos textos.

## Orden de dibujo y posición

1. Cargar solo la variante de estilo/altura seleccionada; no mantener las 220 variantes simultáneamente en GPU.
2. Dibujar `chat-H.png` en (0,0), detrás del ticker original.
3. Dibujar la base original y sus elementos actuales en sus coordenadas existentes.
4. Preparar el contenido dinámico en una capa separada. Centrar por los límites visibles de sus glifos y emotes dentro de `body_rect`, sumar el desplazamiento elegido y aplicar `clip-content-H.png`.
5. Conservar el comportamiento y orden actuales de Breaking News. No se incluye ninguna modificación de su recurso ni de su control.

La geometría de lectura y `text_origin_y` se documentan para la muestra de 23 px y emotes de 20 px. Una futura selección de otra fuente/tamaño necesita su propia medición; no se ha certificado todo el catálogo tipográfico.

## Validación y límites

La validación independiente carga los PNG/máscaras exportados y prueba los **4.620 casos**: 11 estilos × 20 alturas enteras × 21 desplazamientos enteros. Incluye invariancia de la base al variar la altura, paso real de 1 px, respeto del recorte, contornos con alfa real y conservación de las imágenes originales.

En los extremos de desplazamiento puede recortarse el contenido, sobre todo con 36 px. Eso es intencionado: no se reduce automáticamente la fuente para ocultarlo ni se deja invadir el ticker. Las matrices muestran esos extremos.

Estas son comprobaciones de recursos gráficos y composición de ejemplo. **No son pruebas de una función de chat implementada en OBS**, ni de Twitch real, decodificación de emotes animados o rendimiento sostenido.

El paquete queda preparado para revisión visual del usuario. Su aprobación y la integración en el plugin son pasos posteriores.
