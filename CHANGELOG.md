# OBS News Ticker NEXUS 1.2.5 — Official Stable Release

Windows x64 for OBS Studio 32 / 33. Includes all updates since public 1.1.2.

## Signature Twitch chat

- Optional chat below all eleven Signature styles, attached without a gap and
  preserving the ticker position. Height 36–55 px; vertical offset ±10 px.
- Messages enter from the right and push preceding messages left, then remain
  still until another message arrives. Adjustable entrance duration.
- Long messages retain their natural width and overflow to the left inside the
  lane, without ellipsis or automatic shrinking.
- Independent chat-header font, size, style and color; separate chat background,
  label-background, message and ornament colors.
- Optional soft adaptive username shadows preserve Twitch colors.
- Twitch, 7TV, BetterTTV and FrankerFaceZ emotes, animated GIF/WebP media,
  personal catalogs, badges, moderation and optional command filtering.

## Other updates since 1.1.2

- Independent clock/weather fonts and upper/lower text offsets.
- Correct chat loading from OBS's relative module paths.
- Verified Core 1.3.2 and 1.4.0 support. Existing compatible Core 1.4.0 is retained;
  it is not downgraded when other NEXUS plugins require it.
- Installer/settings remain available in English, Spanish, Italian, French and German.
- Current README and shared-Core documentation; 1.2.5 preserves the accepted
  application behavior of 1.2.4.

## Install

Close OBS and run **OBS-News-Ticker-NEXUS-1.2.5-Windows-x64-Setup.exe**.
The installer preserves scenes, settings, credentials and unrelated files.
Automatic music requires the separate Playing NEXUS plugin.
The installer is unsigned.

## Validation

522 checks passed for the final package: 416 native checks across the eleven
styles with Core 1.4.0, 46 with Core 1.3.2, 29 codec/raster/motion checks and
31 installer checks. Native checks use synthetic Core messages, not new live
Twitch or prolonged-broadcast evidence.

## Credits

Weather: **Data from MET Norway — https://api.met.no/ — CC BY 4.0
(rounded temperature; adapted symbols).** City data: **GeoNames —
https://www.geonames.org/ — CC BY 4.0**, reorganized for local lookup.
Keep the required weather attribution in your public stream credits.

**a plugin from [DjEmiMas](https://discord.gg/dhcqZPDYh)**

---

# Changelog

## 1.1.2 — 2026-12-02

- Replaced Open-Meteo weather and geocoding with MET Norway Locationforecast and a bundled GeoNames city catalogue.
- Added offline lookup for 34,256 cities, persistent forecast caching, local-hour selection and conditional requests.
- Preserved saved city lists, rotation, fades and settings. Small towns missing from the local catalogue are no longer resolved automatically.
- Updated provider explanations and attribution in all five languages.
- Removed the remaining upper-line fragment at the old Now Playing label position in Retro Laser.

## 1.1.1 — 2026-12-02

- Corrected Signature header, subtitle, music-label and lane alignment across Las Vegas, Toxic Graffiti, Holographic Origami, Retro Laser, Porcelain Wave and Woven Signal.
- Centered captions using visible glyph pixels rather than GDI+ padding.
- Made font-size selection affect the rendered size up to the physical lane boundaries.
- Long news text is clipped or scrolled instead of shrinking the entire line.

## 1.1.0 — 2026-12-02

- Added eleven Signature styles: Royal Velvet, Las Vegas, Toxic Graffiti, Holographic Origami, Retro Laser, Pop Art Riot, Kinetic Watchmaker, Porcelain Wave, Woven Signal, Paper Theatre and Lacquer Ink.
- Added editable native captions, independent material colors, ornament hue and optional ornament animation with speed/intensity controls.
- Added matching short Hype Train/Breaking News designs.
- Preserved existing Normal/Compact IDs, saved text, scene settings and band heights.

## Additional changes since the public 1.0.0 release

- Added independent color and opacity for Twitch event category labels, retaining the lower text color for names, values and custom messages.

## 1.0.0

Previous public release with Normal/Compact designs, Playing NEXUS/manual/JSON inputs, Twitch events, clock/weather and optional Hype Train Breaking News.
