# Signature — preparación de los 11 estilos seleccionados

## Estado real

Actualización de codificación: los IDs 17–27 ya están registrados en la categoría Signature de la compilación de desarrollo. Existe un consumidor nativo separado (`src/signature-render.h`) y un efecto de máscaras (`data/effects/signature.effect`). El estado de la implementación y la evidencia actual se documentan en `docs/signature-native-integration.md`; las notas posteriores que dicen «todavía sin registrar» describen la preparación anterior a esta integración. El instalador permanece sin actualizar.

Actualización de recursos: los once estilos tienen su paquete ensamblado en `integrations/signature/resources/`, con piel principal RGBA de 1920 × 100, Breaking News RGBA de 1248 × 28, máscaras de materiales y acentos, recortes de texto, capas de animación y geometría. La galería actual es `creative/signature-finished/index.html`; el contrato de consumo está en `integrations/signature/RESOURCE-CONTRACT.md`. Las secciones posteriores que describen candidatos y trabajos pendientes de gráficos documentan las fases previas, no el estado de este paquete.

La identidad de los recursos se fija en `resources/manifest.json`; `scripts/validate-signature-resources.py` verifica dimensiones, cobertura, límites de texto, anclaje Hype, tono neutro, capas y contenido del ZIP. La conservación fuera de las caras restauradas se verifica antes de extraer alfa. El alfa exterior y las superficies ocultas por texto se reconstruyen porque las láminas no incluyen capas originales. No se afirma recuperación exacta de información que no existe en ellas.

Falta implementar el consumidor nativo, sus controles y la comparación dentro de OBS. Esos pasos no se dan por aprobados mediante verificaciones de archivos gráficos.

Preparación de recursos y contrato de integración, todavía fuera del selector y del instalador. No hay un renderizador nuevo terminado. Los archivos `reference.png` conservan los textos de ejemplo porque son recortes de referencia; **no se pueden utilizar como fondos de emisión**.

La categoría propuesta es **Signature**, grupo 2, después de Normal (0) y Compact (1). Sus diseños siguen siendo de dos bandas. El catálogo reserva los identificadores 17–27 para conservar los identificadores 0–16 de las escenas existentes; aún no están registrados como estilos OBS.

| Lámina | Estilo | ID previsto |
|---|---|---|
| 3 | Royal Velvet | 17 |
| 5 | Las Vegas | 18 |
| 6 | Toxic Graffiti | 19 |
| 9 | Holographic Origami | 20 |
| 10 | Retro Laser | 21 |
| 13 | Pop Art Riot | 22 |
| 21 | Kinetic Watchmaker | 23 |
| 22 | Porcelain Wave | 24 |
| 23 | Woven Signal | 25 |
| 26 | Paper Theatre | 26 |
| 29 | Lacquer Ink | 27 |

## Fidelidad

Las tres láminas originales se fijan mediante SHA-256 en `creative/signature-preparation/source-lock.json`. El script extrae los diseños sin redibujarlos, reescalarlos, aumentar su resolución ni aplicar filtros. Comprueba los píxeles de cada recorte contra la lámina original.

Cada carpeta contiene una referencia, una guía inicial de las superficies editables y un estado de preparación. Las guías son rectángulos de trabajo, **no máscaras finales de letras**. Deben afinarse antes de limpiar los fondos para no tocar bordes, adornos ni sombras.

La herramienta de auditoría cuenta diferencias RGBA fuera de las superficies permitidas. Una diferencia fuera de ellas rechaza el candidato. Pasar esta comprobación no demuestra por sí solo que se hayan eliminado todas las letras, que la transparencia sea correcta o que el render nativo coincida.

Las láminas no incluyen fondos detrás de las letras ni capas originales. Esos píxeles ocultos no son recuperables de forma exacta: necesitan restauración localizada. Tampoco contienen una versión de Breaking News. No se etiquetará una reconstrucción como idéntica por el mero hecho de resultar parecida.

La resolución disponible por ticker ronda 1064–1150 píxeles de ancho. Ampliar a 1920 conserva la composición, pero no crea detalle original adicional. No se empleará un aumento generativo que cambie los adornos.

## Capas necesarias por estilo

### Medidas de salida confirmadas

Los nuevos estilos se preparan para **1920 px de ancho**. Al cambiar desde un estilo anterior, se conservan las alturas configuradas de ambas bandas, sin adoptar la altura de los recortes de las láminas. Una fuente nueva mantiene los valores actuales del plugin: 50 px arriba y 50 px abajo, total 100 px de base. Los adornos se contienen en ese mismo espacio; no crean márgenes verticales adicionales. Breaking News conserva su altura independiente (28 px por defecto) por encima de esa base, sin desplazarla. Las referencias recortadas permanecen a su resolución original; no son los archivos finales de 1920 px.

1. Decoración original con silueta transparente, sin ninguno de los textos ni datos de ejemplo.
2. Superficies de cabecera y ambas bandas, con máscaras de color separadas; el aspecto predeterminado conserva el material original. Los cambios de color solicitados por el usuario se aplican deliberadamente sobre esas zonas.
3. Letras e iconos nativos independientes. `header_text` y `header_subtitle` admiten texto libre o vacío. DJ EMIMAS no es una marca ni una textura fija.
4. Máscaras de recorte de las noticias y de Now Playing: los textos no atraviesan adornos, cabeceras ni remates.
5. Cabecera y extremos con geometría propia. **No estirar el centro ni los adornos**: usar escala proporcional y reconstruir el ancho adicional. Evitar deformar engranajes, flores, costuras, papel o pinceladas al cambiar el ancho.
6. Recurso propio de Breaking News y máscaras de color, con letras y cifras nativas en una sola línea.

## Comportamientos que se conservan

- Alturas independientes de las dos bandas y anchura configurable.
- Now Playing mediante Playing NEXUS, manual o JSON; anchura editable, ping-pong y fundido al cambiar de canción.
- Noticias continuas separadas, excepto bloques dinámicos; modos estático, scroll, bloques y fundido.
- Eventos Twitch, mensajes propios y color opcional de etiquetas independiente de nombres y cantidades.
- Tiempo y meteorología centrados en espacios estables; meteorología antes del reloj exterior. Rotación y fundido de ciudades.
- Tipografía, textos configurables, colores y opacidad editables. Conservación de valores vacíos y personalizaciones al reabrir propiedades.
- Cambio de estilo con su paleta predeterminada. Mantener el mecanismo de comparación por editor que evita restablecer colores al reconstruir las propiedades.
- Separación entre datos reales, prueba del panel Overlays y vista previa local de Hype Train.
- Interfaz en cinco idiomas y crédito exacto `a plugin from DjEmiMas`.

## Breaking News

Su ancho sigue exactamente el motor existente (`src/hype-render.h`): `hype_width = 0` usa el 65% del ancho del ticker, es decir, **1248 px para una base de 1920 px**. Un ancho personalizado conserva su valor, limitado al ancho de la fuente. Los 1920 px corresponden a la base, no a Breaking News. La galería debe mostrar esta proporción sin ensanchar visualmente la banda corta.

Cada estilo necesita una referencia nueva de esta banda, acorde con su material, silueta y paleta. Una banda roja genérica para todos no cumple la especificación.

Una sola línea: `BREAKING NEWS | WE HAVE A HYPE TRAIN! | LEVEL 3 | 67% | 02:14`. Los valores serán reales en emisión; los ejemplos solo sirven para revisión visual. Las etiquetas y el mensaje deberán ser capas de texto independientes. Conservar ancho, altura y colores ajustables, el ciclo de parpadeo del mensaje y la aparición hacia arriba, unida a la banda superior y sin mover la base del ticker.

Antes de registrar la categoría se debe decidir la configuración de los textos de Hype: el motor actual mantiene parte de esas etiquetas dentro de su lógica. El nuevo catálogo no da por implementada una personalización que todavía no existe.

## Puntos de integración encontrados

- `ticker-style.h`: añadir IDs después de `STYLE_DARK`; no incluir Signature en `compact_style`.
- `plugin.c`: ampliar validación de IDs, derivación de grupo, lista de grupos, `group_changed`, visibilidad de controles, paletas, preset de medidas, fuente y render dispatch. El límite actual `STYLE_DARK` rechazaría los IDs nuevos.
- `reference-profiles.h`: medidas propias; no indexar sus arrays actuales con los nuevos IDs.
- `broadcast-layouts.h`: no reutilizar la geometría de otro estilo como aproximación.
- `hype-anchor.h` y `hype-render.h`: inset y placa específicos sin cambiar el anclaje de las escenas.
- Recursos compartidos: cargar texturas una vez y liberarlas después del último usuario.
- Compilación, instalador y fuente: incluir únicamente recursos terminados; estas referencias con texto quedan en `creative/`.

## Verificación antes de insertar en OBS

Comprobar cada estilo frente a su referencia con proporciones originales y datos equivalentes, con y sin Hype. Revisar textos vacíos, largos, Unicode y fuentes diferentes; los cuatro movimientos de noticias; 1920 px y escalado; opacidad parcial; recortes; paletas; guardado de escenas; cinco idiomas; y la estabilidad de la base al activar o redimensionar Breaking News. El texto automático seguirá procediendo del motor compartido, sin duplicar la lógica Twitch por diseño.

Preparar referencias: `python scripts/prepare-signature.py`.

Probar el comprobador de fidelidad: `python scripts/prepare-signature.py --selftest`.

Auditar un candidato: `python scripts/prepare-signature.py --audit royal-velvet ruta/al/candidato.png`.

## Continuación: materiales y pruebas de 1920 px

Los 11 estilos disponen de un `restoration-candidate.png` generado con la herramienta de imagen incorporada para retirar textos e iconos. Son candidatos de material; **sus contornos no se aceptan como sustitutos de los originales**. La generación introdujo cambios que obligan a conservar los adornos de las referencias originales.

`scripts/build-signature-candidates.py` combina material restaurado dentro de las superficies permitidas con píxeles originales fuera de ellas. Produce `restored-review.png`, una prueba `skin-1920x100-review.png` por estilo y la galería `restoration-review.html`. Comprueba cero modificaciones fuera de las superficies indicadas. Esas superficies todavía son borradores y no equivalen a certificar toda la decoración dentro de ellas.

La primera adaptación de ancho por estiramiento se ha descartado tras la indicación del usuario. La adaptación vigente escala de forma proporcional y reconstruye el tramo central adicional. Ninguna pieza existente se ensancha; el nuevo tramo sigue necesitando revisión de uniones, textura y continuidad por estilo. La prueba `--selftest` comprueba que adornos circulares de 21 × 21 px mantienen ambas dimensiones al reconstruir salidas de 1370, 1920 y 2560 px.

Las imágenes de revisión no están registradas en el selector ni incluidas en el instalador. Aún faltan la revisión final de restos, siluetas transparentes, máscaras de color precisas, fondos limpios de Breaking News y la comparación nativa con textos editables. No dar estos pasos por completados a partir de las comprobaciones de tamaño.

## Separadores de datos

Los separadores verticales dentro de las bandas de información no forman parte del fondo. Se han preparado materiales de limpieza local para Las Vegas, Holographic Origami, Retro Laser, Pop Art Riot y Lacquer Ink. El compositor aplica esos materiales únicamente dentro de las 13 pequeñas zonas declaradas en `separator_cleanup_boxes`, en coordenadas del recorte de referencia. Se conservan las reglas horizontales y los adornos. También se amplió la máscara de noticias de Woven Signal para retirar un resto de letra que parecía otro separador.

La comprobación de contraste registra cero trazos verticales en las 13 posiciones conocidas después de la limpieza. Esta verificación cubre los fondos de revisión; no certifica el renderizador futuro. Los separadores entre apartados, noticias y campos de Hype se dibujarán de forma nativa, tomando sus posiciones de la distribución real, para permitir cambios de anchura, contenido y alineación. Las referencias originales y la lámina conceptual de Hype permanecen intactas.
