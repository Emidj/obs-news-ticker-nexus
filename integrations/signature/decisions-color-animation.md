# Adornos y animación: decisiones confirmadas

El usuario eligió un deslizador de tono comparable al de Playing NEXUS y un pulso suave de las tramas de puntos para Pop Art Riot.

## Tono

- Rango continuo 0–360 grados, paso 1, predeterminado 0.
- 0 y 360 recuperan los mismos bytes del recurso original: omitir la transformación.
- Afecta exclusivamente a la máscara de adornos y acentos. Fondos, textos, iconos informativos y etiquetas conservan sus propios controles.
- Mantener luminancia Rec.709, alfa y relieve. La compresión de saturación evita recortar canales fuera de gama; por ello algunos tonos pueden verse menos saturados.
- El cambio se aplica también a los adornos equivalentes de Breaking News. No cambiar el tono del contenido de vídeo situado detrás de la fuente.
- Las previsualizaciones de recursos no equivalen a una implementación del control en OBS.

## Pop Art Riot

- Animar únicamente los puntos de la trama con un pulso suave de luminosidad.
- No animar las letras, los contornos de las placas, la posición ni el tamaño.
- Interruptor explícito; desactivado conserva el aspecto estático y los valores de velocidad e intensidad.
- Ciclo de referencia de la prueba gráfica: 2,56 segundos; mezcla máxima de luz 7%. Son valores de trabajo, no una medición de rendimiento.
- Los futuros ajustes de velocidad e intensidad serán independientes.

## Recursos de revisión

`creative/signature-assets-v1/controls-review.html` contiene los once diseños, muestras de tono y una prueba animada de los puntos. Las máscaras llevan sufijo `review` y no se deben empaquetar como definitivas. Pendientes: terminar siluetas transparentes, revisar contornos y restos, separar el resto de animaciones, y verificar el renderizado nativo. El instalador no se modifica con estos recursos de trabajo.
