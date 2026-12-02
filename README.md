# OBS News Ticker NEXUS 1.1.2

Native ticker source for OBS Studio 32/33 on Windows x64. Version 1.1.2 includes eleven Signature designs alongside the seventeen Normal/Compact designs, plus MET Norway weather and local city lookup.

## New in 1.1.2

Get the [latest release and downloads](https://github.com/Emidj/obs-news-ticker-nexus/releases/tag/v1.1.2). See the [complete changelog](CHANGELOG.md) for all changes since the previous public 1.0.0 release.

### Eleven new Signature styles

![Eleven Signature ticker styles rendered in OBS](docs/images/signature-styles-1.1.2.png)

These are actual native OBS/D3D11 ticker frames with example music, message and weather content, not live Twitch-event evidence. The gallery shows the full main tickers. Choose **Signature** in the design category; fonts, labels, material colors and ornament settings remain editable.

The update also corrects caption alignment and font sizing, adds independent Twitch category-label color/opacity, and replaces automatic weather with MET Norway plus offline GeoNames city lookup. Existing Normal/Compact IDs and saved scene/source settings are retained.

## Install

1. Close OBS Studio.
2. Run `OBS-News-Ticker-NEXUS-1.1.2-Windows-x64-Setup.exe` and select your OBS folder.
3. Open OBS and add **OBS News Ticker NEXUS** as a source.

The installer follows the NEXUS series layout, with the original supplied sidebar artwork. It supports English, Spanish, Italian, French and German. Settings follow the OBS language; automatic broadcast labels are English. Custom texts are preserved.

Updating preserves scenes, source settings and Twitch credentials. To uninstall, close OBS and run the same installer, then choose Uninstall. Unrelated files, configuration and the shared Core are preserved.

## Features

- 10 Normal designs including Basic, and 7 Compact designs; full configured width.
- 11 Signature designs with shaped color masks, editable native labels, matching short Breaking News, ornament hue and optional ornament animations.
- Independent upper/lower band heights, editable header, fonts, colors and opacity.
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

The installer includes **Twitch Core Shared 1.3.1, ABI 6**. Compatible NEXUS plugins share its connection, authorization and event state. Ticker does not require another NEXUS plugin for Twitch. Daily counters represent recorded events rather than guaranteed complete Twitch totals.

Enable Breaking News in its own settings section. It grows upward while preserving the ticker baseline and meets the upper band without a gap. Width zero uses 65%; height defaults to 28 px. Blink duration defaults to 700 ms per cycle. The Overlays panel TEST is received separately and marked TEST; ending it restores the real state or the local preview if still enabled.

[Twitch Core](docs/twitch-core.md) · [Breaking News setup](docs/hype-train.md)

## Weather

Automatic weather uses **MET Norway**, free for commercial use with attribution: **Data from MET Norway — https://api.met.no/ — CC BY 4.0 (rounded temperature; adapted symbols)**. Include this in your public stream description or visible credits. City lookup uses the bundled GeoNames catalogue (CC BY 4.0); small towns absent from that catalogue cannot be resolved. The ticker omits provider text from the band. Unavailable or expired temperatures are hidden.

[Weather setup](docs/weather.md)

## Validation and limits

Validated with OBS Studio 32.2.2, native libobs/D3D11 checks, isolated portable OBS and installer fixtures. Earlier real VirtualDJ testing is documented separately. A real Hype Train and a prolonged broadcast session remain pending; simulations are not presented as evidence of real Twitch events. Version 1.1.2 local reports record 220 regression checks, 61 weather checks, 25 Retro Laser checks and 22 installer checks on each isolated OBS 32/33 root, with zero reported failures. The installer hash matches the final packaging report. These are isolated checks, not a real Twitch broadcast or long-session validation.

The installer is not digitally signed. No broadcast, chat message or authorization is started during packaging tests.

## Source and license

Corresponding source is delivered as `OBS-News-Ticker-NEXUS-1.1.2-Source.zip`. Version comes from `VERSION`; build with `scripts/build.py`, Core with `scripts/build-core.ps1`, then `installer/build.ps1` and `scripts/package-source.ps1`. The SDK/toolchain requirements are checked by these scripts. Test plugins are not shipped in the installer.

Code: GPL-2.0-or-later. Shared Core provenance and retained upstream notices: [core/PROVENANCE.md](core/PROVENANCE.md) and [LICENSE](LICENSE).

**a plugin from [DjEmiMas](https://discord.gg/dhcqZPDYh)**
