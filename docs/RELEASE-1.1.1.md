# OBS News Ticker NEXUS 1.1.1

Visual corrections for Signature:

- Las Vegas: LIVE and ON AIR use the same horizontal plaque axis.
- Signature captions center on visible glyph pixels, excluding GDI+ padding.
- Toxic Graffiti: upper lane centering, centered ON AIR with a 4 degree tilt.
- Holographic Origami and Retro Laser: header alignment, upper lane centering
  and original Now Playing plaques moved closer to the header.
- Porcelain Wave: header alignment and upper lane centering.
- Woven Signal: lower lane vertical centering.
- Text slots use the actual lane heights. Font-size selection now changes the
  rendered text size until it reaches the physical boundaries of the lane.
- Long news text is clipped or scrolled instead of shrinking the entire line.

Plugin and installer both identify as 1.1.1. Settings and source text are
preserved. Close OBS before installing/updating, then reopen the source's
properties to select a Signature style and adjust font size as needed.
