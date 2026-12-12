# OBS News Ticker NEXUS 1.2.3

- Chat messages now enter on arrival and push preceding messages left, matching
  the horizontal chat behavior of Twitch Overlays. Idle messages stay still.
- Replaces scroll speed with a finite entrance duration (0–1500 ms).
- Long messages retain their complete width, anchored right with left overflow
  clipped inside the lane. No ellipsis or automatic shrinking.
- Adds optional adaptive username outlines, preserving Twitch colors and
  improving contrast on both light/dark or transparent backgrounds.
- Adds an independent font selector for the chat header, keeping its own color.
- Preserves the eleven frames, height 36–55 px, ±10 px offset, existing emotes,
  moderation, verified Core versions and the relative-path loader correction.
