# OBS News Ticker NEXUS 1.1.3

- Adds independent upper/lower content-text vertical offsets in Typography and colors.
- Range: -10 to +10 source pixels, 1 px steps, default 0. Negative moves up; positive moves down.
- Text remains clipped inside its lane. Large fonts can be cut off at the band edge; the source canvas and graphic layout do not expand.
- Headers, plaques, clock, weather and icons retain their existing positions. Embedded category labels within scrolling news move with that news text.
- Supports Normal, Compact and Signature content, scrolling, alternating fades and blocks. Existing settings remain centered at zero.
- New controls and help are available in English, Spanish, Italian, French and German.

Isolated native render checks: 40 checks with zero failures on OBS 32.2.2 and 33.0.1, including exact ten-pixel motion, signed input clamping, other-band preservation, animated modes, large-font clipping and zero-reset pixel restoration. These are native render checks, not a live broadcast or prolonged-session test.