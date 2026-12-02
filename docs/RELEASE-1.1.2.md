# OBS News Ticker NEXUS 1.1.2

See [CHANGELOG.md](../CHANGELOG.md) for the complete changes since public 1.0.0 and [the new-style gallery](images/signature-styles-1.1.2.png).

This package replaces automatic weather with MET Norway, adds offline GeoNames lookup for 34,256 cities, persistent forecast caching and conditional requests, and removes the remaining old-label line fragment in Retro Laser. Saved city lists and scene/source settings are retained. Locations absent from the bundled catalogue cannot be resolved automatically.

Local reports for the final 1.1.2 installer record 120 verified resources, matching plugin/installer versions and digests, 22 installer checks per isolated OBS 32/33 root, 220 regression checks, 61 weather checks and 25 Retro Laser checks with zero failures. These reports do not certify a live Hype Train or prolonged broadcast.

Close OBS before installation/update. Playing NEXUS is still a separate dependency for automatic music detection; manual and local JSON inputs remain available.

Weather data credit: **Data from MET Norway — https://api.met.no/ — CC BY 4.0 (rounded temperature; adapted symbols).** Put this credit in your public stream description or visible credits. City data: **GeoNames — https://www.geonames.org/ — CC BY 4.0**, reduced and reorganized for local lookup.
