# Comprobación de compatibilidad — Core 1.3.2 y Ticker 1.1.4

Fecha: 2026-12-11. Se ha comprobado la DLL de Core existente en Twitch Overlays, sin reconstruirla ni modificarla. No se ha implementado el chat, cambiado la versión del ticker, instalado archivos en OBS ni conectado una cuenta.

## Resultado

**35 comprobaciones sin fallos en OBS 33.0.3 y otras 35 en OBS 32.2.2**, con Qt 6.11.1 en ambos procesos. El cliente de prueba se compiló con MSVC 19.44, los encabezados del vendor de Core 1.3.2, Qt SDK 6.8.3 y la biblioteca cliente precompilada correspondiente a esa DLL. Los cambios se limitan a un ejecutable de prueba aislado y su documentación.

Se verificaron:

- Identidad de la DLL cargada: Core 1.3.2, ABI 6, ruta real dentro de la carpeta de pruebas.
- APIs C existentes: base, ticker, Hype Train y preview; rechazo de ABI o tamaños incorrectos.
- Acceso por la función C++ ya exportada `retainRuntime` y lectura mediante `Service::tickerSnapshot()`.
- Arranque con el consumidor C primero y con el propietario de estilo Overlays primero. Los consumidores posteriores comparten el servicio existente; sus liberaciones no detienen al propietario restante.
- Mensajes sintéticos con autor, texto, identificador, color, rol, insignias, fragmentos de emotes animados y cheermotes. Se conservan al consultar la instantánea del servicio existente.
- Borrado sintético por moderación y desaparición del mensaje de la instantánea.
- Carga del módulo de texto real de OBS y de la DLL sin cambios del ticker 1.1.4, creación de su fuente a 1920 px y conexión a las APIs reales de Core.
- Una simulación Hype Train del propietario compartido alcanza los textos nativos del ticker.
- Descarga del ticker sin detener al otro consumidor, cierre de la última referencia y ausencia de autorización o conexión activa durante toda la prueba.

## Consecuencia para el desarrollo

No hace falta ampliar la API ni modificar la DLL de Core 1.3.2 para acceder al estado de chat comprobado. El ticker necesitaría una capa C++ compatible y la reutilización/adaptación de los componentes de emotes, composición y renderizado de Overlays. El scroll continuo y la banda de chat siguen pendientes.

La ABI C 6 por sí sola no certifica la compatibilidad de clases C++ privadas. La futura capa debe utilizar los encabezados, compilador y bibliotecas compatibles con el Core que se distribuye. Esta prueba valida la compilación concreta indicada por hash, no cualquier DLL futura que anuncie ABI 6.

El proyecto Ticker conserva Core 1.3.1 como carga de su instalador. Al implementar el chat habrá que decidir incorporar la **DLL 1.3.2 existente**, con sus metadatos/contratos de paquete, y repetir la validación del instalador. Eso es una actualización del paquete, no una modificación del código de Core. Esta revisión no ha realizado dicha actualización.

## Límites

Los mensajes y la moderación son datos sintéticos procesados por el motor cliente correspondiente a Core y leídos mediante el servicio compartido real. No se probó una sesión de Twitch real, la descarga de emotes, los codecs de imagen, el dibujo de emotes dentro del ticker, rendimiento sostenido ni instalación/actualización. La inicialización de D3D11 y la recepción textual del preview no equivalen a una revisión visual de la futura banda.

## Evidencia y repetición

- Código del sondeo: `tests/core132-compat/CMakeLists.txt` y `probe.cpp`.
- Compilación: `build/core132-compat`, configuración RelWithDebInfo. Se enlaza la DLL y la biblioteca cliente precompiladas de `OBS Twitch Overlays/build_core/RelWithDebInfo`; Core no es un objetivo de compilación de este sondeo.
- Registros: `validation/core132-compat-obs33-final.log` y `validation/core132-compat-obs32-final.log`.
- Identidades y hashes: `validation/core132-compat-report.json`.
- Ejecutar `core132-compat.exe` con tres argumentos: raíz del OBS aislado, ruta absoluta de la DLL del ticker y ruta absoluta de sus datos. Añadir el `bin/64bit` de ese OBS al PATH y a QT_PLUGIN_PATH.
- La configuración y la sesión vacía se crean en un directorio temporal exclusivo. No se leen las credenciales ni las escenas habituales del usuario.
