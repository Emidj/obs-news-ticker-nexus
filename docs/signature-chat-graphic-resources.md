# Signature Chat — cierre del paquete gráfico

Preparación del 11/12/2026, pendiente de aprobación visual e integración. Plugin e instalador conservados en **1.1.4**. Core no se ha modificado.

## Decisiones del usuario

- Solo los once estilos Signature.
- Chat unido a la parte inferior, con la silueta y transparencia de su marco; sin plancha rectangular externa y sin desplazar la base ni Breaking News.
- Anchura 1920 px, base original 100 px conservada.
- Altura de chat 36–55 px, paso 1, predeterminada 40; crecimiento solo hacia abajo.
- Desplazamiento vertical del contenido −10 a +10 px, paso 1, inicial 0. Mover texto/emotes juntos y recortarlos dentro de su banda; el marco no se mueve.
- Preservar tipografía, colores y datos editables. Ningún nombre o mensaje de muestra se integra en las capas de fondo.
- Toxic Graffiti utiliza el nuevo borde fino, continuo y orgánico. Se elimina el antiguo recorte periódico en dientes.

## Entrega

Recursos: `integrations/signature-chat/resources/` (catálogo, 220 gráficas nativas de altura y sus máscaras de material, acentos, etiqueta y recorte). Diez marcos de 40 px proceden de las propuestas aceptadas, sin rediseño. Solo Toxic Graffiti tiene un origen gráfico nuevo.

Revisión: `creative/signature-chat-final-review-20261211/index.html`. Contiene dos sliders locales para comprobar las veinte alturas y las veintiuna posiciones. Cada estilo tiene una matriz estática de 36/40/55 px por −10/0/+10 px. Estos controles pertenecen a la lámina de revisión, no al plugin.

Validación: `validation-report.json` y `manifest.json` dentro del paquete. Los 4.620 casos usan texto de muestra de 23 px y emotes de 20 px. Se prueba el recorte, paso de desplazamiento de 1 px, centrado por tinta visible, invariancia de base/marco, alfa exterior y conservación de los originales. No se certifican fuentes arbitrarias, renderizado nativo OBS, chat Twitch real o animaciones.

En 36 px y posiciones extremas puede haber recorte visible; es intencionado y aparece en las matrices. El sistema no reduce la fuente automáticamente ni deja salir contenido hacia el ticker.

## Reproducir

1. `scripts/finalize-signature-chat-resources.py --toxic-image <nuevo PNG de origen>`.
2. `scripts/validate-signature-chat-resources.py`.
3. `scripts/package-signature-chat-resources.py`.

La implementación posterior debe usar el contrato de `resources/README.md`, medir los textos nativos de la fuente elegida y verificar visualmente el scroll con emotes reales. Esta entrega no autoriza ni realiza todavía esa implementación.
