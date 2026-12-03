# Pivotglass v1.5.0 release qualification

Date: 2026-12-02. Candidate branch `feature/v1.5.0`, pull request #61, merged
to `main` as `247334dec4da01fc5963195ea2eadb1b9f8800fb`. Published and read
back on 2026-12-03 UTC; see [Publication](#publication).

## What v1.5.0 adds

The [changelog](../../../CHANGELOG.md#150---2026-12-02) is the complete list.
In short:

- **Requirements and reports.** Priority Intelligence Requirements with
  category, audience tier, stop conditions and a computed verdict; 19 report
  types (#50–#60) with TLP 2.0 and PAP markings, a common header contract,
  Mermaid figures, a rendered and printable report dialog, and hashed,
  versioned DRAFT and FINAL issues.
- **Collection.** Keyless DNS over HTTPS, IP to ASN, CISA KEV, FIRST EPSS and
  NVD sources; the abuse.ch Auth-Key; bounded multi-hop pivot runs shared by
  the web cockpit, REPL and cyberdeck; reported neighbours stored as explicit
  relationships.
- **Analyst workflow.** Focus-mode triage, tagging, export and bulk
  **Investigate** (`Shift`+`I`); attack path lanes; graph leaf bundling;
  suggested clusters; maximize and pop-out on every pane, including the report
  dialog.
- **Music.** Theme music develops across a session and follows the
  investigation phase.
- **Documentation and media.** New-user README and Quick Start, and the
  [v1.5.0 video series](../../media/series-v1.5.0/README.md).

## Verification

Run on 2026-12-02 against the candidate tree (the commit that adds this
record), on macOS with Python from `uv sync --all-extras --frozen`:

| Check | Result |
| --- | --- |
| `uv lock --check` | Passed (90 packages) |
| Full Python suite (`uv run pytest -q`) | 4,709 passed, 2 skipped |
| `ruff check src tests scripts` | Passed after sorting one import block in `scripts/gen_report_docs.py` |
| `npm --prefix web ci`, `lint` (`tsc --noEmit`), `test` | Passed |
| `npm --prefix web run build` | Passed; output differs from the committed `web/out` only in Next's per-build ID, so the committed build was kept |
| `npm --prefix web audit --audit-level=moderate` | 0 vulnerabilities |
| Documentation links (`scripts/check_documentation.py`) | 151 Markdown files, 0 broken links or anchors |
| Report reference (`scripts/gen_report_docs.py --check`) | Current |
| Release contract against `origin/main` | Satisfied for v1.5.0 |
| `uv build` and `generate_release_trust.py` (dry run) | Wheel, source archive, SBOM (286 components: 89 Python, 197 npm), license inventory and checksums generated |

Earlier in qualification, a browser regression sweep of the built cockpit
passed: the Quick Start path (31 of 31 checks), all 19 report types in two
workspaces with no Mermaid figure errors, pane maximize and pop-out, 26
visualizations, music on seven themes, view controls, keyboard shortcuts, the
terminal interfaces, and a restart.

The dry-run source archive was discarded: built from a working tree, it
included untracked local files. The publication archives must be built from a
clean checkout of the merge commit, as [release trust](../../RELEASE_TRUST.md)
requires.

## Media

The five films in `docs/media/series-v1.5.0/` were checked on import: every
MP4 decodes completely (H.264/AAC, 1280×816); caption words equal the plan's
narration for all five; cues are ordered and end within each film; integrated
loudness is −17.0 to −17.6 LUFS; no personal metadata is embedded; picture cuts
land on the transcript chapter starts. The embedded chapter markers were
rewritten (stream copy, no re-encode) to match those starts. Every case shown
is synthetic and offline; the series README records the method and its
analytical boundaries.

## Known limitations carried into v1.5.0

These were found during qualification and are not release blockers:

- A FINAL report can be issued while the report states it is Incomplete; the
  header says so plainly, but issuing does not require completeness (#62).
- The active workspace returns to `default` after a restart (#63).
- Day mode leaves the page body dark (#64).
- In printed PDFs, narrow table columns can break words mid-word (#65).
- `pivotglass basic` prints raw `<sub>` provenance tags in report Markdown (#66).
- The PCA view's legend colours are hard to tell apart (#67).
- The films' music phase changes land on 25–36 s cycle boundaries, so a short
  chapter can share its neighbour's phase.

## Publication

Published 2026-12-03 05:11 UTC and read back from the public objects:

| Authority | Verified value |
| --- | --- |
| Public `main` | `247334dec4da01fc5963195ea2eadb1b9f8800fb` (merge of #61; tree identical to the qualified head `c550ca3`) |
| Tag `v1.5.0` | Annotated tag object `125a234a5cfaac76451b651cdf821b63eb95a622`, target `247334d`; pushed through the pre-push release guard ("release contract satisfied for v1.5.0") |
| [GitHub Release](https://github.com/jarocki/pivotglass/releases/tag/v1.5.0) | Published, latest, not draft or pre-release; six assets |
| Downloaded package metadata | Wheel and source archive `Version: 1.5.0`; `__version__ = "1.5.0"` |

The archives were built from a fresh clone of `247334d`, after the full gate
passed again there (4,709 Python tests passed, 2 skipped; 92 web tests; ruff,
lint, build, `npm audit` with 0 vulnerabilities). The committed `web/out` was
restored after the verification build, so the archives carry the committed
interface. The wheel installed alone reports `pivotglass 1.5.0`.

| Asset | SHA-256 |
| --- | --- |
| `pivotglass-1.5.0-py3-none-any.whl` | `c5136b8127ba1b474c70c549b06676581a263e743f35f6376813fe960cddf383` |
| `pivotglass-1.5.0.tar.gz` | `d9ced6b47e24ed70d068e587d330a4d4e82389f3eae5c33dbf0067dfac258a4f` |
| `pivotglass.cdx.json` | `55caff668b797d79619dbd973bd621df25ee9d21fed32aa74eb078575da7ab74` |
| `THIRD_PARTY_LICENSES.csv` | `87ef49cfd8ca4e59f16c59b2043d566311c705c95234eb592222a81fcca6d24b` |

The owner signed `SHA256SUMS` with
`4CB08BD1D0B3281613DD15DB1DCCDF47FEEDEEEF`. From a fresh download of all six
assets, `gpg --verify` with a keyring containing only
[the repository's public key](../RELEASE_SIGNING_KEY.asc) reported a good
signature from that key, and `shasum -a 256 -c SHA256SUMS` reported all four
files OK.
