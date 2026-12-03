// Copy pinned third-party bundles next to the static export so the cockpit can
// load them same-origin. Generated; never edit web/public/vendor by hand.
//   pdf.worker.min.mjs  pdf.js worker (source rendering)
//   mermaid.min.js      Mermaid, run inside an isolated frame to draw report figures
import { copyFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const vendor = join(dirname(fileURLToPath(import.meta.url)), "..", "public", "vendor");
const bundles = [
  [join(dirname(require.resolve("pdfjs-dist/package.json")), "build", "pdf.worker.min.mjs"), "pdf.worker.min.mjs"],
  [join(dirname(require.resolve("mermaid/package.json")), "dist", "mermaid.min.js"), "mermaid.min.js"],
];
mkdirSync(vendor, { recursive: true });
for (const [source, name] of bundles) {
  copyFileSync(source, join(vendor, name));
  console.log(`${name} -> ${join(vendor, name)}`);
}
