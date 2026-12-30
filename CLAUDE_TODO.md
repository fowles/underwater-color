# TODO

- `channel_stretch`, `ancuti_fusion`, and `dicam` still truncate to uint8
  (`.astype(np.uint8)` with no `np.rint`), which darkens their output by about
  half a level on average. `hue_shift` was fixed on 2026-12-30.
- ffmpeg's `colorlevels` and `colorchannelmixer` truncate too, so a hue-shift
  clip is up to about one level darker than the same frame as a still. A small
  negative `imin` would compensate, but `colorlevels` reads a negative input
  bound as "detect per frame", which must not happen on a clip.
