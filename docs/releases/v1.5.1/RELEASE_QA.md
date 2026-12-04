# Pivotglass v1.5.1 release qualification

Date: 2026-12-03. Candidate branch `chore/public-repo-hygiene`. This record
covers the candidate tree; publication is recorded under
[Publication](#publication) once the release exists and has been read back.

## What changed

v1.5.1 changes no investigation behaviour. It improves the first impression
and what the public repository carries:

- **README for new users.** Plain language (Flesch–Kincaid grade 4.1, down
  from 8.0 by the same measure) and six focused screenshots cropped from the
  v1.5 captures: focus mode, a requirement verdict, the bundled graph, an
  attack-graph figure, a Pyramid of Pain, and the character menu.
- **Re-narrated films.** The five v1.5.0 films now use Descript's stock Cedric
  Narrator voice. Their manifests record each film's playback tempo and score
  (seed, engine hash, phase schedule).
- **Public repository holds the current product.** Media from before v1.5.0,
  marketing drafts, review notes, the pre-push guard, and the secret scanner
  are no longer tracked on `main`. They remain in the history and the tagged
  releases. `.gitignore` keeps only generic rules (environments, `.env`,
  caches, build output); maintainer-only paths are ignored locally.
- **Release checks.** The procedure now requires the source archive to equal
  `git ls-files`, and the documentation check flags links to untracked files.

## Verification

Run on a fresh clone of the candidate, which contains only the public files:

| Check | Result |
| --- | --- |
| Full Python suite | GATE_PYTEST |
| `ruff check src tests scripts` | GATE_RUFF |
| Documentation links (tracked files only) | GATE_DOCS |
| Release contract against `origin/main` | GATE_CONTRACT |
| `npm ci`, lint, web tests, build | GATE_WEB |
| Source archive equals `git ls-files` | GATE_SDIST |

The maintainer checkout, which also holds the local-only tests, passed
4,708 tests with 2 skipped before the version bump.

**Films.** All five MP4s decode completely and are fast-start (H.264/AAC,
1280×816). Caption words equal the plan narration; cues are ordered and end
within each film; embedded chapters match the manifests to rounding; picture
cuts land on the chapter starts; integrated loudness is −17.6 to −18.0 LUFS;
no personal metadata. Players, posters and captions all resolve.

**README.** Every link and image resolves; the version, install and
ten-minute-start steps match the Quick Start.

## Known limitations

Unchanged from v1.5.0 and tracked as #62–#67.

## Publication

Not yet published. Required, in order: merge into `main`; tag `v1.5.1` at the
merge commit; build the wheel and source archive from a clean clone of that
commit and confirm the archive equals `git ls-files`; generate the SBOM,
license inventory and checksums; owner signs `SHA256SUMS` with
`4CB08BD1D0B3281613DD15DB1DCCDF47FEEDEEEF`; publish the GitHub Release with
all six files; download and verify the public assets.
