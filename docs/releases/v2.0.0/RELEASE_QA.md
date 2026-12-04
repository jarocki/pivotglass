# Pivotglass v2.0.0 release qualification

Date: 2026-12-04. Candidate branch `fix/dompurify-3.5.0`, based on the v1.5.1
merge commit `5f402e9`. This record covers the candidate tree; publication is
recorded under [Publication](#publication) once the release exists and has been
read back.

## What changed

v2.0.0 is the first published release since v1.5.0. The owner chose a major
version to announce everything since then together. v1.5.1 stays tagged but
was never published as a GitHub Release (see its
[record](../v1.5.1/RELEASE_QA.md#publication)); its README, films, and
repository changes are part of v2.0.0.

- **Breaking: FINAL of an Incomplete report needs an acknowledgement (#62).**
  `report issue <type> final` is refused while a required section has no
  content, unless the analyst adds `incomplete-ok` (cockpit: a checkbox). The
  revision summary records the missing sections and the acknowledgement. This
  follows the existing rule that FINAL is refused while model drafts await
  review.
- **Fixes for every known issue carried from v1.5.0:** last-used workspace
  reopened on start (#63), day-mode page background (#64), printed table
  wrapping (#65), plain-text provenance in the classic console (#66), and
  distinguishable PCA series (#67).
- **Security.** DOMPurify 3.4.18 → 3.5.0, fixing
  [GHSA-hrxw-jjj6-2g2j](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j)
  (#69); the advisory needs `SAFE_FOR_TEMPLATES`, which Pivotglass never
  enabled. Mermaid's distribution compiles in its own DOMPurify (3.4.17, also
  in the newest Mermaid, 12.4.1), which the pin cannot reach, so the cockpit
  now sanitizes Mermaid's SVG again with its pinned DOMPurify before the figure
  enters the page (`web/app/figure-sanitize.json`). A new check,
  `scripts/check_report_figures.py`, joins the release build in
  [RELEASE_TRUST.md](../../RELEASE_TRUST.md#final-build-and-bundle).
- **Dependencies.** Compatible upgrades published on or before 2026-11-20,
  within each major version: Next.js 16.4.6, React 19.3.1, pdf.js 6.5.438,
  Chart.js 4.6.1, and the Python lock (`[tool.uv] exclude-newer` advanced to
  2026-11-20; SQLAlchemy 2.1, pydantic 2.14, openai 2.54, litellm 1.108/1.110,
  among others). No major moved. flint-chart 0.5 is a breaking 0.x release
  and stays at 0.4.0.

## Dependency-age exception

DOMPurify 3.5.0 was published on 2026-11-22: 12 days old on 2026-12-04, two
days short of the repository's two-week rule. The owner accepted the exception
to ship the fix with this release. Checked instead:

- `npm audit signatures` verifies its registry signature, and the lockfile's
  SHA-512 integrity for DOMPurify matches the registry.
- The 3.4.18 → 3.5.0 package diff was read. `package.json` changes only the
  version and one build devDependency; no install scripts were added. The
  source changes are sanitizer hardening (fail-closed in-place teardown, guards
  for re-inserted nodes, void and table element handling), with no network
  calls, `eval`, or dynamic imports.

Every other changed npm lock entry and every Python package meets the rule.

## Upgrade review notes

- pdf.js: the cockpit copies text-layer geometry from `web/pdf_viewer.css`.
  Its `textLayer` rules are identical in 6.4.299 and 6.5.438; a PDF opened in
  focus mode drew its page and placed both indicator marks on the text.
- The release-trust generator keeps exact-version license records for
  Windows-only packages and fails closed on a new version. pyreadline3 3.5.6
  was re-reviewed (BSD, as 3.5.4); greenlet left the lock with SQLAlchemy 2.1,
  and its record went with it. Components: 85 Python, 282 in all.
- New test warnings come from litellm's TypedDicts under pydantic 2.14
  (`ReadOnly` qualifier) and do not touch Pivotglass code. pytest-asyncio 1.5
  required the fixture loop scope to be set explicitly.

## Behaviour evidence

Real cockpit, isolated synthetic workspaces, every non-loopback request
blocked (none were attempted), 0 console errors:

| Check | Result |
| --- | --- |
| Report figures | 13 report types, 17 figures drawn |
| Figure sanitizer (`check_report_figures.py`) | 17 of 17 example figures byte-identical after re-sanitizing; 6 of 6 hostile inputs stripped. Its first run found `<form>` passing inside `foreignObject`; form controls are now forbidden |
| #62 acknowledgement | On an Incomplete report, **Issue final** is disabled until the box is ticked; then issued `PG-VEB-2026-0001 v1 (FINAL)` |
| #64 day mode | `html` and `body` both compute `rgb(233, 240, 242)` |
| #65 print, A4 width (718 px), 5 report types, 587 cells | 0 ordinary words split and 0 tables wider than the page; the old rule, injected for comparison, split 20 words ("Relationship", "Evidence", "Challenging", …) |
| #67 PCA | Each series has its own shape and hue, night and day |
| PDF focus mode (pdf.js 6.5.438) | Page drawn, 2 of 2 indicators marked on the text |

Unit and integration tests cover #62 (refusal names the gap, acknowledged
FINAL records it, `incomplete-ok` rejected on DRAFT, complete reports
unaffected), #63 (restart, lazy access, deleted and invalid names fall back
with a notice), and #66 (console and REPL; Markdown file and JSON unchanged).

## Verification

Run on 2026-12-04 on a fresh clone of the candidate:

| Check | Result |
| --- | --- |
| Full Python suite | 4,717 passed, 2 skipped |
| `ruff check src tests scripts` | Passed |
| Documentation links (tracked files only) | 134 files, 0 broken links or anchors |
| Release contract against `origin/main` | Satisfied for v2.0.0 |
| `uv lock --check` | Passed (`exclude-newer` 2026-11-20) |
| `npm ci`, lint, web tests, build | Passed; 92 of 92 web tests |
| `npm audit --audit-level=moderate` | 0 vulnerabilities |
| `npm audit signatures` | 155 verified registry signatures; 71 verified attestations |
| `scripts/check_report_figures.py` | 17 figures unchanged; 6 hostile inputs stripped |
| Rebuilt `web/out` against the committed one | 28 of 28 files identical apart from Next.js's random build ID |
| Source archive equals `git ls-files` | Identical (48 MB) |
| Wheel | `pivotglass 2.0.0`; carries DOMPurify 3.5.0 and the figure config |

## Known limitations

None carried from v1.5.0: #62–#67 are fixed in this release.

## Publication

Published 2026-12-04 and read back:

| Check | Result |
| --- | --- |
| Public `main` | `f9d3a2be2b5f18d98cee3ef34cb70bd63b976d5a` (merge of #71) |
| Tag `v2.0.0` | Annotated, points to the same commit; pushed through the pre-push guard ("release contract satisfied for v2.0.0") |
| Release build | Fresh clone of the public tag: 4,717 passed, 2 skipped; ruff clean; web 92 of 92; `npm audit` 0; figure check passed; source archive equals `git ls-files` |
| [GitHub Release](https://github.com/jarocki/pivotglass/releases/tag/v2.0.0) | Published (not draft or prerelease), marked latest, 6 assets: wheel, source archive, SBOM, license inventory, `SHA256SUMS`, `SHA256SUMS.asc` |
| Signature | Owner signed `SHA256SUMS` with `4CB08BD1D0B3281613DD15DB1DCCDF47FEEDEEEF`; good signature from the downloaded assets in a keyring holding only `docs/releases/RELEASE_SIGNING_KEY.asc` |
| Downloaded assets | All 4 checksums OK; all 6 files byte-identical to the signed bundle; the downloaded wheel reports `pivotglass 2.0.0` |

| Artifact | SHA-256 |
| --- | --- |
| `pivotglass-2.0.0-py3-none-any.whl` | `366abec9a7f6baaf4e545580de47ec745b4a70ff06318471fc77f9bb49d6b1df` |
| `pivotglass-2.0.0.tar.gz` | `ab8b1b543f81d5b233bcc59bec9be6eeff2861e71259c5936675646a57020bfe` |
| `pivotglass.cdx.json` | `c4e2fecef4a5d54ea8183a81d8ae25384314d845e63b7e877585a766cdb688d9` |
| `THIRD_PARTY_LICENSES.csv` | `9b5817e5a5290be82e10ba2373490a2096187bb59a4ef15d8fd3114f84566505` |

Public `main`, the tag, the release, and the downloaded artifacts agree.
