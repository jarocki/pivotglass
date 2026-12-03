# Pivotglass v1.5.0 release qualification

Date: 2026-12-02. Candidate branch `feature/v1.5.0`, pull request #61. This
record covers the candidate tree. It does not claim a public tag or GitHub
Release; those are recorded under [Publication](#publication) once they exist
and have been read back.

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
  header says so plainly, but issuing does not require completeness.
- The active workspace returns to `default` after a restart.
- Day mode leaves the page body dark.
- In printed PDFs, narrow table columns can break words mid-word.
- `pivotglass basic` prints raw `<sub>` provenance tags in report Markdown.
- The PCA view's legend colours are hard to tell apart.
- The films' music phase changes land on 25–36 s cycle boundaries, so a short
  chapter can share its neighbour's phase.

## Publication

Not yet published. Required, in order: merge #61 into `main`; build the wheel
and source archive from a clean checkout of the merge commit; generate the
SBOM, license inventory and checksums; owner signs `SHA256SUMS` with
`4CB08BD1D0B3281613DD15DB1DCCDF47FEEDEEEF`; tag `v1.5.0` at the merge commit;
publish the GitHub Release with all six files; download and verify the public
assets.
