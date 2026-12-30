# TODO

- ffmpeg's `colorlevels` and `colorchannelmixer` truncate, so a corrected clip
  is up to about one level darker than the same frame as a still. A small
  negative `imin` would compensate, but `colorlevels` reads a negative input
  bound as "detect per frame", which must not happen on a clip.
