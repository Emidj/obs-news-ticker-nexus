"""Build the offline CC BY 4.0 GeoNames city index from a pinned download.

Download cities15000.zip and countryInfo.txt from download.geonames.org/export/dump
into build/, then run this explicitly when refreshing the catalogue.
"""
from pathlib import Path
import zipfile,json,hashlib
root=Path(__file__).resolve().parents[1]
archive=root/'build/cities15000.zip'
countries={}
for line in (root/'build/countryInfo.txt').read_text(encoding='utf-8').splitlines():
    if line and not line.startswith('#'):
        c=line.split('\t');countries[c[0]]=c[4]
with zipfile.ZipFile(archive) as z:
    rows=[line.split('\t') for line in z.read('cities15000.txt').decode('utf-8').splitlines()]
rows.sort(key=lambda c:int(c[14]),reverse=True)
quote=lambda s:json.dumps(s,ensure_ascii=False)
header=['/* GeoNames cities15000, CC BY 4.0; see docs/weather.md. Generated; do not edit. */',
        'struct weather_place {const char *name,*aliases,*country,*country_name;double lat,lon;};',
        'static const struct weather_place weather_places[]={']
for c in rows:
    aliases=','.join(dict.fromkeys([c[2]]+c[3].split(',')))
    header.append('{'+','.join(quote(s) for s in (c[1],aliases,c[8],countries.get(c[8],c[8])))+','+c[4]+','+c[5]+'},')
header.append('};')
(root/'src/weather-cities.h').write_text('\n'.join(header)+'\n',encoding='utf-8')
(root/'data/weather-cities-provenance.json').write_text(json.dumps({'source':'https://download.geonames.org/export/dump/cities15000.zip','license':'CC BY 4.0','cities':len(rows),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))
print('Offline cities:',len(rows))
