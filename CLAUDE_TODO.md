# TODO

- `dicam` loses its correction on very red-starved photos: `RATIO_CLIP` (10×)
  caps the ratio map, so on the trunkfish example DICAM's own output is neutral
  but the full-size result stays cyan (median red ratio at the cap). See the
  figures in `docs/methods/dicam.md`. An offset, or blending DICAM's upscaled
  color with the original's detail where red is near zero, might carry it over.
- ffmpeg's `colorlevels` and `colorchannelmixer` truncate, so a corrected clip
  is up to about one level darker than the same frame as a still. A small
  negative `imin` would compensate, but `colorlevels` reads a negative input
  bound as "detect per frame", which must not happen on a clip.
