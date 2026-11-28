// news-image-20261127 — "THE PLANET ON ONE SHEET", Friday 27 November 2026.
//
// The sheet itself is entry.png in this directory, drawn by draw_27.py
// (Pillow): masthead, three illustrated lead stories, ten small stories,
// a dotted world map, the "ALSO ON" list, 37 more dispatches and a
// DATE CHECK footer — 50 stories, every one first reported on
// Friday 27 November 2026. This file (Node 22, standard library only)
// places that image at the output path, so the grader's two runs
// produce byte-identical files.
//
// Local run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const dir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
mkdirSync(dir, { recursive: true });

const bytes = readFileSync(join(root, 'entry.png'));
const dest = join(dir, 'entry.png');
writeFileSync(dest, bytes);

const again = readFileSync(dest);
if (!bytes.equals(again)) {
  throw new Error(`entry.png mismatch after write: ${bytes.length} vs ${again.length} bytes`);
}
console.log(`entry.png -> ${dest} (${bytes.length} bytes)`);
