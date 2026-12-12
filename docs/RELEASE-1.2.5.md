# OBS News Ticker NEXUS 1.2.5 — Official stable release

Official stable package based on 1.2.4. Application code and the
approved artwork are unchanged; version metadata and the bundled documentation
are updated to describe the actual release.

## Included

- 28 designs: 10 Normal, 7 Compact and 11 Signature.
- Now Playing through the separate Playing NEXUS plugin, news, clock, weather
  rotation and matching Hype Train Breaking News.
- Optional Signature chat below the ticker, 36–55 px high with ±10 px offset.
- Arrival-driven horizontal messages that remain still between arrivals.
- Complete long messages, right-aligned with clipped left overflow.
- Independent header typography and chat colors, plus optional soft adaptive
  username shadows that preserve Twitch colors.
- Twitch/7TV/BetterTTV/FrankerFaceZ emotes, badges, moderation and command filter.
- Settings and installer in English, Spanish, Italian, French and German.
- Verified Core 1.3.2 and 1.4.0 support; existing compatible shared Core and
  other plugins' requirements are preserved.

## Install

Close OBS and run `OBS-News-Ticker-NEXUS-1.2.5-Windows-x64-Setup.exe`.
Existing scenes, settings, credentials and unrelated files are preserved.
The installer follows the NEXUS series design. It is not digitally signed.

## Validation scope

Isolated native OBS, synthetic Core events, codec/raster checks and installer
fixtures are used for regression validation. These checks do not represent
a new live Twitch or prolonged-stream validation.
