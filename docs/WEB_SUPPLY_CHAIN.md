# Pivotglass web supply-chain policy

The local web cockpit does not claim that third-party software is defect-free.
It uses concrete cryptographic controls to establish artifact integrity and
available publisher provenance:

1. Production and build dependencies use exact versions in `web/package.json`.
2. `web/package-lock.json` records SHA-512 integrity for the complete npm graph.
3. `npm ci` must reproduce that graph without modifying the lockfile.
4. `npm audit signatures` must verify registry signatures and available SLSA
   provenance attestations before release.
5. `npm audit --audit-level=moderate` must report zero known vulnerabilities.
6. The production UI is a static export served by Pivotglass on `127.0.0.1`.
   It loads no CDN scripts, fonts, telemetry, or remote UI code.
7. The Python lockfile retains hashes for the analysis engine dependencies.

## v2.0.0 dependency update

On 2026-12-03 `npm audit` reported a high advisory in DOMPurify before 3.5.0
(GHSA-hrxw-jjj6-2g2j), affecting `dompurify` and Mermaid through it. The
bypass needs `SAFE_FOR_TEMPLATES`, which neither the cockpit nor Mermaid
enables, so it was not reachable. The release still pins DOMPurify 3.5.0
(2026-11-22). That is 12 days old on 2026-12-04, two days short of the
two-week rule: the owner chose to ship the fix with the announced release
rather than wait. To offset the younger package:

- `npm audit signatures` verifies its registry signature, and the lockfile's
  SHA-512 integrity matches the registry.
- The 3.4.18 → 3.5.0 diff was read. It changes the sanitizer and a build
  devDependency only; it adds no install scripts, network calls, or dynamic
  code evaluation.

Mermaid's distribution compiles in its own DOMPurify (3.4.17 in both 12.3.0
and the newest 12.4.1), which the pinned dependency cannot reach. The cockpit
therefore sanitizes Mermaid's SVG again with its own pinned DOMPurify before
the figure enters the page (`web/app/figure-sanitize.json`).
`scripts/check_report_figures.py` proves in a browser that all 17 example
figures pass through unchanged and that hostile SVG is stripped. `npm audit`
reports 0 vulnerabilities.

The same release takes every compatible upgrade published on or before
2026-11-20, within each package's major version: Next.js 16.4.6, React and
React DOM 19.3.1, pdf.js 6.5.438, Chart.js 4.6.1, and the overrides nanoid
3.3.20, PostCSS 8.5.33 and source-map-js 1.2.4. Every changed lockfile entry
was checked against that date. flint-chart 0.5 is a breaking 0.x release and
stays at 0.4.0. `npm audit signatures` verifies 155 registry signatures and 71
attestations. The Python lock moved the same way, with `[tool.uv]
exclude-newer` advanced to 2026-11-20.

## v1.3.0 dependency update

Indicator focus mode adds `pdfjs-dist` 6.4.299 (released 2026-10-03) to draw
PDF pages in the browser. Its worker is copied from the pinned package into the
static export by `web/scripts/copy-vendor.mjs` and served same-origin.
pdf.js 6 contains no `eval` or `new Function` path, and Pivotglass never loads
its document-scripting sandbox.

`pdfjs-dist` declares `@napi-rs/canvas` as an optional native dependency for
running pdf.js under Node. The browser bundle never loads it, so it does not
ship to analysts, but `npm ci` installs one native binary for the build
platform. It accounts for 12 of the 13 new npm lock entries (one wrapper plus
11 platform packages). Removing a single optional dependency would also
affect Next.js's optional native packages, so it is kept and recorded here.

The 2026-11-15 audit found critical advisories in Next.js 16.0.0–16.4.0 and a
high advisory in `source-map-js` 1.0.0–1.2.1 (via PostCSS). Pivotglass serves
a static export and does not run the Next.js server at runtime, but that does
not excuse vulnerable packages in the build environment. The release pins
Next.js 16.4.3 (2026-10-23) instead of the newest 16.4.6, which was under two
weeks old, and overrides `source-map-js` to 1.2.2 (2026-09-30).
`npm audit` reports 0 vulnerabilities, and `npm audit signatures` verifies 21
attested packages.

On 2026-11-17 `npm audit` reported two moderate advisories in Next.js
16.2.0–16.4.4 (GHSA-mfr8-8qww-v76h, GHSA-vc7v-qv4w-wrv8), both in the
`'use cache'` server path a static export never runs. Next.js now fails the
build on known advisories, so the pin moves to 16.4.5 (2026-11-03), the
oldest fixed release that is at least two weeks old; 16.4.6 was eight days
old. `npm audit` again reports 0 vulnerabilities.

## v0.9.8 candidate dependency update

The 2026-09-27 release audit identified advisories in the previous Next.js
16.3.0, sharp 0.35.3, and baseline-browser-mapping dependency pins. The candidate
uses Next.js 16.3.6, sharp 0.35.5, and an updated locked browser mapping package.
The exact post-update audit and signature counts belong to the v0.9.8 QA receipt.
Static serving avoids using the Next.js application server at runtime, but does
not excuse known vulnerable dependencies in the build environment.

Advisory sources: [Next.js Windows server issue](https://github.com/advisories/GHSA-p293-qw3h-jr36),
[sharp/libheif issue](https://github.com/advisories/GHSA-rgj7-g3m4-5g8c), and
[browser mapping issue](https://github.com/advisories/GHSA-w5vr-8v7q-w6rv).

## v0.9.2 release receipt

Flint is pinned to exactly 0.4.0 with registry SHA-512 integrity. The same
seeded Pivotglass intents compiled under 0.3.0 and 0.4.0 retained analytical
configuration parity for histogram, bar, line, scatter, and radar views after
excluding Flint-owned typography and layout metadata. The 0.4.0 visualization
tests, TypeScript check, production build, and vulnerability audit passed. An
isolated 0.3.0 rollback rehearsal also passed visualization tests and the
TypeScript check; Plotly and editable-office output remain unqualified.

| Package | Version | Registry integrity/provenance |
|---|---:|---|
| Microsoft Flint | 0.4.0 | SHA-512 integrity |

## v0.9.1 release receipt

Verification on 2026-08-30 covered 31 packages: all 31 had valid registry
signatures, 17 had verified provenance attestations, and the full npm audit
reported zero known vulnerabilities. The locked Next.js 16.3.0 production
export, TypeScript check, and all available focused web behavior suites passed.

## v0.9.0 release receipt

Verification on 2026-08-26 covered 31 packages: all 31 had valid registry
signatures, 17 had verified provenance attestations, and both production and
full npm audits reported zero known vulnerabilities. The audit identified the
new Nano ID custom-generator advisory in the former 3.3.17 override before
release; the candidate now pins Nano ID 3.3.18 with registry SHA-512 integrity.
The locked Next.js 16.3.0 production build, TypeScript check, and all web
behavior suites passed after the update.

## v0.8.5 release receipt

Verification on 2026-08-07 covered 31 packages: all 31 had valid registry
signatures, 17 had verified provenance attestations, and both production and
full npm audits reported zero known vulnerabilities under the advisory data
available that day. The release retained the Next.js 16.3.0 and PostCSS 8.5.23
fixes from v0.8.0 and pinned Nano ID 3.3.17. Version 0.9.0 supersedes that pin
with 3.3.18 after the advisory threshold changed.

## v0.8.0 release receipt

Verification on 2026-08-06 covered 31 packages: all 31 had valid registry
signatures, 17 had verified provenance attestations, and the production audit
reported zero known vulnerabilities. The first audit identified the PostCSS
source-map advisory inherited through Next.js 16.2.12; the release candidate
therefore moved to Next.js 16.3.0 and the fixed PostCSS 8.5.23 override before
tagging.

| Package | Version | Registry integrity/provenance |
|---|---:|---|
| Next.js | 16.3.0 | SHA-512 integrity + SLSA provenance |
| React | 19.2.7 | SHA-512 integrity + SLSA provenance |
| React DOM | 19.2.7 | SHA-512 integrity + SLSA provenance |
| Microsoft Flint | 0.3.0 | SHA-512 integrity + SLSA provenance |
| PostCSS override | 8.5.23 | SHA-512 integrity + SLSA provenance |
| Chart.js | 4.5.1 | SHA-512 integrity; no publisher attestation advertised |

## v0.7.0 release receipt

Verification on 2026-08-01 covered 31 packages: all 31 had valid registry
signatures, 17 had verified provenance attestations, and `npm audit
--audit-level=moderate` reported zero known vulnerabilities.

Verified direct artifacts:

| Package | Version | Registry integrity/provenance |
|---|---:|---|
| Next.js | 16.2.12 | SHA-512 integrity + SLSA provenance |
| React | 19.2.7 | SHA-512 integrity + SLSA provenance |
| React DOM | 19.2.7 | SHA-512 integrity + SLSA provenance |
| Microsoft Flint | 0.3.0 | SHA-512 integrity + SLSA provenance |
| PostCSS override | 8.5.20 | SHA-512 integrity + SLSA provenance |
| Chart.js | 4.5.1 | SHA-512 integrity; no publisher attestation advertised |

The absence of a publisher attestation is visible rather than silently equated
with provenance. Chart.js remains independently integrity-locked. A future
release gate may replace it with a renderer providing signed provenance if that
becomes a strict requirement.

## v1.5.0 dependency update

Report figures add `mermaid` 12.3.0 (released 2026-11-03) and `dompurify`
3.4.18 (released 2026-11-14), both exact pins. Mermaid's standalone bundle
(`dist/mermaid.min.js`, about 5.5 MB) is copied into the static export by
`web/scripts/copy-vendor.mjs` and loaded same-origin only when a report with
figures is opened. It runs in a hidden same-origin frame with its own document,
at security level `strict`; it contains no `eval` or `new Function` path, so the
cockpit's `script-src 'self'` policy is unchanged. DOMPurify sanitises the
server-rendered report HTML before it reaches the page (the server already
escapes raw HTML).

Mermaid's dependency tree adds 121 npm lock entries. Five transitive packages
were newer than the two-week rule allows when installed and are held back by
`overrides` to the newest release that satisfies Mermaid's ranges and is at
least two weeks old: `dompurify` 3.4.18, `elkjs` 0.12.1,
`package-manager-detector` 1.9.0, `tinyexec` 1.3.1 and `@types/d3-selection`
3.0.12. The newest locked package is `dompurify` 3.4.18. `khroma` 2.1.0 omits a
`license` field from its `package.json`; its tarball ships an MIT license file,
recorded as a curated, exact-version entry in the release trust inventory.
