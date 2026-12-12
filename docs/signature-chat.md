# Signature Twitch chat

The optional chat row is available for all eleven Signature styles. It is off
by default and uses the existing Twitch connection. It does not publish music
titles or send chat messages.

Enable **Twitch chat · Signature → Show chat below the ticker**. The frame uses
the approved transparent artwork and cutouts. Its width follows the source;
its height is 36–55 source pixels (default 40). Height is added below the ticker.
The original bands and Breaking News remain at their original coordinates.

The vertical text offset is −10…+10 pixels. The username, message, badges and
emotes move together and are clipped by the chat's actual content mask. At
extreme offsets or large font sizes some content will be clipped intentionally;
the original ticker is never painted over. The chat has separate font size,
text, label, background, label-background and ornament colors, editable label, entrance duration, third-party emotes,
animated-emote/modifier, badge and command-filter controls. It uses the selected
ticker font family. Default text and accent colors suit each approved design.

Messages stay still after arriving. A new message enters from the right and
pushes the preceding messages to the left, using Twitch Overlays' finite smooth
entrance and fade. The entrance duration is 0–1500 ms (default 350). No timer
keeps scrolling an idle message. Emote animation remains independent.

Every message retains its complete natural text width, without ellipsis or
automatic font reduction. Its right edge is anchored to the lane's right edge;
an oversized message extends beyond the left edge and is clipped by the chat
mask. It does not cover the fixed chat header or the original ticker.

The chat header has its own font family, size, bold/italic/underline/strikeout
selection and text color. Existing header text and colors are preserved.
The header font initially inherits the previous family at 18 px bold, then is
independent of the ticker/message font.

Twitch usernames keep their original colors. Adaptive name shadows are on by
default and can be disabled. A soft, displaced and blurred dark or light shadow is chosen to contrast
with each username itself; it therefore also works over transparent backgrounds
where the underlying video changes. It does not recolor the username, message,
emotes or header.

Presentation is bounded to 32 active messages, 64 including departing messages,
and 64 MiB of retained text rasters. Older messages retire to the left; bursts
always retain the newest. Core's session history is bounded at 64 messages,
so extreme bursts between polls can exceed that shared history. No chat is
persisted. Account/channel changes and ending a panel test clear its messages.
Core deletion, user clearing and full-chat clearing also remove visible and
departing messages. Hidden sources do not render.

Twitch native emotes, 7TV, BetterTTV, FrankerFaceZ, personal catalogs, badge and
cheermote resolution, GIF/WebP decoding, modifier sampling and GPU rendering
are reused from Twitch Overlays. Catalogs/media retain their existing download,
URL, size and cache limits. Missing images temporarily fall back to text.

## Runtime and build

This release uses the unchanged Core 1.3.2 binary (ABI 6), SHA-256
`b63edcf710e7453f6ab0b82751d63fbd9316f687442fbe1d27c6a402e9775a3d`.
The C++ chat client also depends on the matching private client interface, so
the consumer contract and runtime explicitly accept the verified versions
1.3.2 and 1.4.0. Other versions remain blocked until verified. The installer checks the requirements of other consumers.
Core is not rebuilt or modified.

`scripts/build-chat.ps1` builds the MSVC/Qt companion against the matching
Core SDK and client library from Twitch Overlays, then stages the pinned binary.
Run `scripts/build.py`, `scripts/test.ps1`, and `installer/build.ps1` afterwards.
Do not run the old Core 1.3.1 build script for this release. The companion DLL
belongs beside the ticker DLL; Core belongs in OBS `bin/64bit`.

Network/catalog work, font shaping and raster preparation run on the GUI thread.
The video thread consumes immutable frames and draws the same bounded GPU
renderer as Overlays. No network, font layout or readback occurs while rendering.
The companion retains the already-running shared Service and never replaces
its callbacks or starts another Twitch connection.

Native QA uses an isolated libobs instance and synthetic Core panel messages.
It does not establish a live Twitch or prolonged streaming result.

The companion code is pinned until OBS exits: pending shared HTTP callbacks can
still safely finish after a source/module is removed. Its GUI dispatcher is
owned and destroyed explicitly, canceling pending preparation jobs. Runtime
service retains and GPU resources are released normally; pinning does not keep
the Twitch connection active after its final owner releases it.

## 1.2.1 compatibility correction

Core 1.4.0 from Dynamic Stream Title is now verified as well as 1.3.2.
The inspected Service, PluginCore, snapshot, event and visual data layouts are
unchanged; Service adds a non-virtual searchMentions method. The chat continues
using the existing 1.3.2 client ABI and shared runtime, with explicit version
whitelisting. The installer preserves an installed 1.4.0 and checks other
consumers' requirements. It still bundles unchanged 1.3.2 for fresh installs.
Neither Core nor the other plugins are modified.

In 1.2.4, adaptive shadows replace the former outline. The shadow is rendered
behind the unchanged glyphs; explicit on/off preferences from the outline
setting migrate to the new shadow setting.
