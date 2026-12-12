# OBS News Ticker NEXUS 1.2.5

[Download official 1.2.5 installer](https://github.com/Emidj/obs-news-ticker-nexus/releases/download/v1.2.5/OBS-News-Ticker-NEXUS-1.2.5-Windows-x64-Setup.exe) · [Release notes and all downloads](https://github.com/Emidj/obs-news-ticker-nexus/releases/tag/v1.2.5)

![Signature chat — native OBS example](docs/images/signature-chat-1.2.5-native.png)

*Native Paper Theatre render with simulated Core messages; chat is available in all eleven Signature styles.*

Native ticker source for OBS Studio 32/33 on Windows x64. Official stable release with 28 designs and optional horizontal Twitch chat for the eleven Signature styles.

## Install

1. Close OBS Studio.
2. Run `OBS-News-Ticker-NEXUS-1.2.5-Windows-x64-Setup.exe` and select your OBS folder.
3. Open OBS and add **OBS News Ticker NEXUS** as a source.

The installer follows the NEXUS series layout, with the original supplied sidebar artwork. It supports English, Spanish, Italian, French and German. Settings follow the OBS language; automatic broadcast labels are English. Custom texts are preserved.

Updating preserves scenes, source settings and Twitch credentials. To uninstall, close OBS and run the same installer, then choose Uninstall. Unrelated files, configuration and the shared Core are preserved.

## Features

- 10 Normal designs including Basic, and 7 Compact designs; full configured width.
- 11 Signature designs with shaped color masks, editable native labels, matching short Breaking News, ornament hue and optional ornament animations.
- Optional Signature chat attached below the original ticker: height 36–55 px, vertical text offset ±10 px and independent colors. New messages push earlier messages left, then remain still; there is no continuous chat ticker effect.
- Complete chat messages retain their natural width. Oversized messages are right-aligned and clipped at the left edge, without shortening or automatic font reduction.
- Independent chat-header font family, size, style and color. Optional soft adaptive username shadows preserve Twitch colors. Native and third-party emotes, badges, moderation and command filtering are supported.
- Independent upper/lower band heights, editable header, fonts, colors and opacity.
- Separate clock and weather font selectors, each in its own section, with independent family, size and style. Existing scenes inherit the general font until an override is chosen; each section can reset to inheritance.
- Independent upper/lower content-text vertical offsets from -10 to +10 source pixels, default 0. Negative moves up, positive moves down. Text remains clipped to its lane; headers, badges, clock, weather and icons stay fixed.
- Fixed-width Now Playing, optional ping-pong movement and song-change fades.
- Joined lower news/messages, continuous scrolling, dynamic blocks and whole-band fades.
- Optional independent color/opacity for Twitch category labels (LAST SUB, LAST GIFTED, DAILY BITS and others), under Typography and colors. Names, values and custom messages keep the lower text color; Compact styles retain their original icon-only categories where applicable.
- Shared Twitch events: follows, subscriptions, cheers, gifts, raids and recorded daily totals.
- Fixed clock/weather regions, with weather before the outer clock when aligned right.
- Automatic World Weather with 24 default capitals, editable ordered city list and city-change fades.
- Optional short Hype Train Breaking News band above every style: adjustable width/height/colors, configurable message blink, real level/progress/countdown and explicit test previews.

## Playing NEXUS

Automatic music requires the **separately installed Playing NEXUS plugin**, updated with its Now Playing bridge. Keep one configured Playing source in OBS. It may be hidden: the ticker keeps receiving current songs. Deleting that source stops reception. Ticker does not include an independent music detector. Manual text and the documented local JSON input remain available.

[Playing setup](docs/now-playing-setup.md) · [JSON format](docs/now-playing-json-v1.md)

## Twitch and Hype Train

The installer includes the unchanged **Twitch Core Shared 1.3.2, ABI 6**, and supports an already installed **Core 1.4.0**. A compatible newer Core required by another NEXUS plugin is preserved rather than downgraded. Compatible NEXUS plugins share its connection, authorization and event state. Ticker does not require another NEXUS plugin for Twitch. Daily counters represent recorded events rather than guaranteed complete Twitch totals.

Enable Breaking News in its own settings section. It grows upward while preserving the ticker baseline and meets the upper band without a gap. Width zero uses 65%; height defaults to 28 px. Blink duration defaults to 700 ms per cycle. The Overlays panel TEST is received separately and marked TEST; ending it restores the real state or the local preview if still enabled.

[Signature chat](docs/signature-chat.md) · [Twitch Core](docs/twitch-core.md) · [Breaking News setup](docs/hype-train.md)

## Weather

Automatic weather uses **MET Norway**, free for commercial use with attribution: **Data from MET Norway — https://api.met.no/ — CC BY 4.0 (rounded temperature; adapted symbols)**. Include this in your public stream description or visible credits. City lookup uses the bundled GeoNames catalogue (CC BY 4.0); small towns absent from that catalogue cannot be resolved. The ticker omits provider text from the band. Unavailable or expired temperatures are hidden.

[Weather setup](docs/weather.md)

## Validation and limits

Native and isolated installer validation covers OBS Studio 32/33, shared Core 1.3.2/1.4.0, relative module paths, Signature artwork, chat arrivals and idle stability, long-text clipping, fonts, colors, adaptive shadows, GIF/WebP media and upgrade preservation.

Synthetic Core messages and isolated libobs checks are not evidence of live Twitch events or a prolonged stream. Existing live/DJ evidence remains documented separately. See the [official release notes](docs/RELEASE-1.2.5.md) and [chat guide](docs/signature-chat.md).

The installer is not digitally signed. No broadcast, chat message or authorization is started during packaging tests.

## Source and license

Corresponding source is delivered as `OBS-News-Ticker-NEXUS-1.2.5-Source.zip`. Version comes from `VERSION`. Build the companion first with `scripts/build-chat.ps1` using the matching Core 1.3.2 SDK/client library, then run `scripts/build.py`, `installer/build.ps1` and `scripts/package-source.ps1`. The verified Core binary is copied unchanged; do not rebuild the archived Core 1.3.1 tree for this release. The source archive includes the matching 1.3.2 reference source under `integrations/ticker-chat/core132-source`; see `docs/signature-chat.md` for prerequisites. The SDK/toolchain requirements are checked by these scripts. Test plugins are not shipped in the installer.

Code: GPL-2.0-or-later. Shared Core provenance and retained upstream notices: [core/PROVENANCE.md](core/PROVENANCE.md) and [LICENSE](LICENSE).

**a plugin from [DjEmiMas](https://discord.gg/dhcqZPDYh)**
