# Pivotglass v1.5.2 release qualification

Date: 2026-12-04. Candidate branch `fix/dompurify-3.5.0`, based on the v1.5.1
merge commit `5f402e9`. This record covers the candidate tree; publication is
recorded under [Publication](#publication) once the release exists and has been
read back.

## What changed

v1.5.2 is v1.5.1 with the DOMPurify advisory fixed instead of deferred. The
owner chose to fix it before the announced release. v1.5.1 stays tagged but
was never published as a GitHub Release (see its
[record](../v1.5.1/RELEASE_QA.md#publication)).

- **DOMPurify 3.4.18 → 3.5.0**, fixing
  [GHSA-hrxw-jjj6-2g2j](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j)
  (#69). The advisory needs `SAFE_FOR_TEMPLATES`, which Pivotglass never
  enabled, so earlier releases were not exposed.
- **Report figures are sanitized a second time.** Mermaid's distribution
  compiles in its own DOMPurify (3.4.17, also in the newest Mermaid, 12.4.1),
  which the dependency pin cannot reach. The cockpit now sanitizes Mermaid's
  SVG with its own pinned DOMPurify before the figure enters the page
  (`web/app/figure-sanitize.json`).
- **New check** `scripts/check_report_figures.py`, added to the release build
  in [RELEASE_TRUST.md](../../RELEASE_TRUST.md#final-build-and-bundle).

## Dependency-age exception

DOMPurify 3.5.0 was published on 2026-11-22: 12 days old on 2026-12-04, two
days short of the repository's two-week rule. The owner accepted the exception
to ship the fix with this release. Checked instead:

- `npm audit signatures`: 155 packages with verified registry signatures, none
  invalid or missing; the lockfile's SHA-512 integrity for DOMPurify matches
  the registry.
- The 3.4.18 → 3.5.0 package diff was read. `package.json` changes only the
  version and one build devDependency; no install scripts were added. The
  source changes are sanitizer hardening (fail-closed in-place teardown, guards
  for re-inserted nodes, void and table element handling), with no network
  calls, `eval`, or dynamic imports.

## Figure sanitizer evidence

The first configuration tried (DOMPurify's SVG profile) silently dropped the
labels in flowcharts and block diagrams, which Mermaid draws as HTML inside
`foreignObject`, and the `role` accessibility attribute. The shipped config
admits exactly those, through DOMPurify's documented
`HTML_INTEGRATION_POINTS` option. The check's first hostile-input run found
that the HTML profile let a `<form>` through inside `foreignObject`; form
controls are now forbidden.

| Check | Result |
| --- | --- |
| `scripts/check_report_figures.py` (Chromium) | 17 of 17 example figures byte-identical after re-sanitizing; 6 of 6 hostile inputs stripped (scripts, handlers, `javascript:` links, frames/objects, form controls, SVG animation of handlers) |
| Real cockpit, `report-studio` fixture workspace | 13 report types, 17 figures drawn, labels present, 0 scripts in figures, 0 console errors, 0 non-loopback requests |
| Rendered figures inspected | Attack graph (flowchart labels in `foreignObject`) and ACH heatmap (block diagram) complete |

## Verification

Run on 2026-12-04 on a fresh clone of the candidate:

| Check | Result |
| --- | --- |
| Full Python suite | 4,701 passed, 2 skipped |
| `ruff check src tests scripts` | Passed |
| Documentation links (tracked files only) | 134 files, 0 broken links or anchors |
| Release contract against `origin/main` | Satisfied for v1.5.2 |
| `npm ci`, lint, web tests, build | Passed; 92 of 92 web tests |
| `npm audit --audit-level=moderate` | 0 vulnerabilities |
| `npm audit signatures` | 155 verified registry signatures; 69 verified attestations |
| Rebuilt `web/out` against the committed one | Identical except Next.js's random build ID directory name |
| Source archive equals `git ls-files` | Identical |
| Wheel smoke test | `pivotglass 1.5.2` |

The first fresh-clone run, before this record existed, failed only the
documentation link test, on the two links to this file.

## Known limitations

Unchanged from v1.5.0 and tracked as #62–#67.

## Publication

Not yet published. Required, in order: merge into `main`; tag `v1.5.2` at the
merge commit; build the wheel and source archive from a clean clone of that
commit and confirm the archive equals `git ls-files`; generate the SBOM,
license inventory and checksums; owner signs `SHA256SUMS` with
`4CB08BD1D0B3281613DD15DB1DCCDF47FEEDEEEF`; publish the GitHub Release with
all six files; download and verify the public assets.
