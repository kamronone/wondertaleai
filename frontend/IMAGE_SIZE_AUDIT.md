# Public image size audit

Base revision: 3af5b5e19f3e7e52250f136aa97dba290aff87b3.

GitHub tree metadata (tracked raster assets under frontend/public/images only):
- 84 files, 28,715,425 bytes total.
- Rapunzel eight PNGs: 11,403,171 bytes total.
- Eight Red Riding Hood pages have identical Git blob hashes in pages and
  watercolor: 3,892,630 duplicate bytes (potential disk reduction, not achieved).
- Largest tracked GIFs: three-pigs-building.gif 654,135 bytes and
  three-pigs-wolf.gif 575,569 bytes.
- Generated assets materialized by prebuild, other formats, video, build
  output and transfer overhead are not included.

The common image resolver now canonicalizes exactly the eight legacy
Red Riding Hood watercolor URLs to their byte-identical pages URLs, matching
the offline downloader. This avoids separate cache URLs when those legacy
references pass through the resolver. Other public images, private API
references and custom art remain unchanged. Legacy files remain available,
including for older clients; no binary file has been removed or recompressed.

Added read-only `npm run audit:images` inventory, streaming SHA-256 and
reporting total bytes, formats, identical files, the largest 20 files and
review candidates (PNG > 1,000,000 bytes and GIF > 500,000 bytes). These are
review thresholds, not enforced release limits. Run after asset materialization.

Actual checks: 2 Node.js fixture tests passed; strict TypeScript compilation
of book_images.ts and 10 separate resolver assertions passed (8 aliases,
private API and out-of-range alias). No full checkout or actual image decode,
recompression, full frontend build, device check or network benchmark.
Original approved Rapunzel/Snow White integrity manifests stay unchanged.
Physical deduplication and lossless compression remain follow-up work;
verify legacy URLs and image quality before changing shipped binaries.
No deployment, main, backend or Neon changes.
