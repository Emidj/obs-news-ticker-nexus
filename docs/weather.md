# Meteorología automática — MET Norway

Desde la versión 1.1.2, selecciona **MET Norway — gratuito**. Permite uso comercial bajo CC BY 4.0, incluida la emisión monetizada, con atribución. No requiere una clave personal. Se utilizan previsiones automáticas de Locationforecast 2.0; no son mediciones de una estación propia.

Se conservan las listas guardadas, el modo manual, las 24 capitales predeterminadas, su orden, los campos de anchura/alineación y el fundido de ciudad (250 ms por tramo). No cambian las noticias ni Now Playing. El modo manual continúa siendo el predeterminado; Basic no solicita datos.

## Ciudades

Madrid, Londres, París, Roma, Tokio, Nueva Delhi, Washington D. C., Abu Dabi, Seúl, Pekín, Buenos Aires, Bogotá, Santiago de Chile, Brasilia, Ciudad de México, Ottawa, Berlín, Ámsterdam, Bruselas, Varsovia, Lisboa, Viena, Atenas, Estocolmo.

Estas capitales conservan sus coordenadas verificadas. La selección permanece en español; en la emisión sus nombres se muestran en inglés. La lista se puede editar, ordenar y vaciar. «Cargar las 24 capitales predeterminadas» restaura esta selección explícitamente.

Las demás ciudades se resuelven sin conexión mediante un catálogo GeoNames de 34.256 localidades, basado en cities15000 (ciudades de más de 15.000 habitantes y capitales). Usa `Valencia, ES`, `Valencia, Spain` o `Valencia (ES)`. Se admiten nombres alternativos y diferencias de acentuación; ante homónimos se elige la población mayor que coincida con el país. Comprueba siempre el país mostrado. Las localidades pequeñas ausentes del catálogo se indican como ubicación no disponible; no se envían a otro buscador ni se sustituyen por una ubicación inventada.

La rotación admite hasta 64 ciudades distintas compartidas entre fuentes. Omite ciudades sin datos válidos y duplicados. El intervalo visible (5–300 segundos) no produce consultas de red. Ocultar la fuente pausa su rotación.

## Datos y caché

Las consultas HTTPS, el catálogo y el análisis JSON se ejecutan en un trabajador compartido, fuera del hilo de renderizado. Solo se consulta api.met.no: ya no hay solicitudes a Open-Meteo ni a su geocodificador. MET Norway recibe las coordenadas y la IP de conexión; no se utiliza geolocalización automática.

Cada previsión se guarda en la carpeta de configuración del plugin. Se respeta Expires, se envía If-Modified-Since y se admiten respuestas 304, redirecciones HTTPS y compresión. Las descargas se separan al menos un segundo y se repiten cada tres horas más un pequeño desfase, o más tarde si lo exige el servidor. Se respeta Retry-After numérico y se aplican esperas tras errores. Las coordenadas se truncan a cuatro decimales. Las fuentes y los reinicios reutilizan la caché.

Cada minuto se selecciona localmente la entrada horaria más reciente que no esté en el futuro. Se rechazan temperaturas inválidas, unidades inesperadas, símbolos desconocidos, entradas de más de 90 minutos y previsiones cuyo modelo tenga más de 48 horas. Si falla una descarga puede seguir usándose una entrada válida de la previsión almacenada; al caducar se oculta. No se inventan temperaturas. Los símbolos se simplifican y la temperatura se redondea.

## Créditos y condiciones

El proveedor no aparece dentro de la banda. Añade en la descripción pública o en unos créditos visibles de la emisión:

**Data from MET Norway — https://api.met.no/ — CC BY 4.0. Rounded temperature; adapted symbols.**

Los datos de ciudades incorporados proceden de **GeoNames — https://www.geonames.org/ — CC BY 4.0**. El catálogo se ha reducido y reorganizado para búsquedas locales. Su procedencia y hash están en weather-cities-provenance.json. Las propiedades y esta documentación conservan la atribución.

- Servicio y cobertura: https://api.met.no/
- Condiciones: https://docs.api.met.no/doc/TermsOfService.html
- Licencia: https://creativecommons.org/licenses/by/4.0/
- Datos de ciudades: https://download.geonames.org/export/dump/readme.txt

El servicio no ofrece garantía de disponibilidad. El responsable del uso debe leer y aceptar sus condiciones. La identificación de la aplicación incluye su nombre, versión y el enlace de contacto de DjEmiMas. Para una distribución que alcance un volumen elevado de consultas será necesario evaluar un servidor de caché compartido.
