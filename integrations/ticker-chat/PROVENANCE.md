# Reused code

The `vendor/chat`, `vendor/visual` and `vendor/adapters` files are unchanged copies
from the local OBS Twitch Overlays source at integration time (2026-12-11).
`vendor-manifest.json` records every file hash. These are GPL-2.0-or-later;
see the repository LICENSE and individual SPDX headers.

The companion reuses EmoteCache, GIF/WebP atlas decoding, personal catalogs,
badge/cheermote resolution, composeTokens, modifier sampling and ObsVisualRenderer.
Ticker queue/layout, settings boundary and lifecycle are in `ticker-chat.cpp`.
The original Overlays project and Core source are not edited.

Core binary 1.3.2 SHA-256:
`b63edcf710e7453f6ab0b82751d63fbd9316f687442fbe1d27c6a402e9775a3d`
Matching prebuilt client library SHA-256:
`1cf25ce365309da948b1e538cdf11eb31e6f9649518e63b25df24f678980de88`

MSVC 19.44, Qt SDK 6.8.3, Windows x64. Runtime validation uses OBS's Qt 6.11.1.
The build requires the matching Core SDK/client library and existing OBS/Qt
SDK dependencies; it never rebuilds or writes to the original Core checkout.

Core 1.4.0 compatibility was checked against the unchanged installed binary
SHA-256 `0266daf3b17537eddf23e8aab959ae0aed10554e60632f7932753acc5daa43a4`
and the matching Dynamic Stream Title SDK. Its shared data layouts and runtime
are identical to 1.3.2; Service adds a non-virtual searchMentions method.
