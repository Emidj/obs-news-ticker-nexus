# OBS News Ticker NEXUS 1.2.2

Fix an invisible chat row when OBS loads the ticker through a relative module
path such as ../../obs-plugins/64bit/obs-news-ticker-nexus.dll. Resolve the
companion path to an absolute Windows path before LoadLibraryExW.

Regression coverage uses relative binary and data paths, checks artwork before
messages arrive, and exercises the shared Core 1.4.0 chat path. No Core changes.
