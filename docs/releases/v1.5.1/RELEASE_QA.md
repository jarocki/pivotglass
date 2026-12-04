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

Run on 2026-12-03 on a fresh clone of the candidate, which contains only the public files:

| Check | Result |
| --- | --- |
| Full Python suite | 4,701 passed, 2 skipped |
| `ruff check src tests scripts` | Passed |
| Documentation links (tracked files only) | 133 files, 0 broken links or anchors |
| Release contract against `origin/main` | Satisfied for v1.5.1 |
| `npm ci`, lint, web tests, build | Passed; 92 of 92 web tests |
| `npm audit --audit-level=moderate` | **Fails: 2 high**, DOMPurify 3.4.18 and Mermaid through it; deferred, see below |
| Source archive equals `git ls-files` | Identical (49 MB; v1.5.0 was 116 MB) |

The maintainer checkout, which also holds the local-only tests, passed
4,708 tests with 2 skipped before the version bump. A first fresh-clone run
after the bump found the generated report examples stale (they print the
producer version); they were regenerated and the run above is the repeat.

**Films.** All five MP4s decode completely and are fast-start (H.264/AAC,
1280×816). Caption words equal the plan narration; cues are ordered and end
within each film; embedded chapters match the manifests to rounding; picture
cuts land on the chapter starts; integrated loudness is −17.6 to −18.0 LUFS;
no personal metadata. Players, posters and captions all resolve.

**README.** Every link and image resolves; the version, install and
ten-minute-start steps match the Quick Start.

## Deferral: DOMPurify advisory (#69)

[GHSA-hrxw-jjj6-2g2j](https://github.com/advisories/GHSA-hrxw-jjj6-2g2j),
published after v1.5.0, reports a high-severity bypass in DOMPurify before
3.5.0. It applies only when DOMPurify runs with `SAFE_FOR_TEMPLATES` and the
output is reparsed by a template engine. Checked on 2026-12-03:

- `web/app/report-view.tsx` sanitises with `USE_PROFILES: { html: true }`.
- Mermaid (`securityLevel: "strict"`) calls `sanitize()` without options that
  enable the mode.
- No code in `web/app`, Mermaid's distribution, or the shipped `web/out`
  bundle sets `SAFE_FOR_TEMPLATES`; React does not evaluate template
  expressions in sanitised HTML.

The vulnerable path is therefore not reachable, and v1.5.1 adds no exposure
over v1.5.0, which shipped the same version. The fixed releases (3.5.0 on
2026-11-22, 3.5.1 on 2026-12-02) are newer than the repository's two-week
dependency rule. The upgrade is bounded: on or after 2026-12-06, pin 3.5.0
and release a patch (#69). This audit failure is recorded, not described as
passed.

## Known limitations

Unchanged from v1.5.0 and tracked as #62–#67.

## Publication

Tagged, not published. `v1.5.1` was pushed on 2026-12-03 at merge commit
`5f402e9ff8f597df2db6421518d38e27c0949284`, and its packages were built and
verified from a clean clone of the tag. Before the checksums were signed, the
owner chose to fix the DOMPurify advisory instead of deferring it. No GitHub
Release or downloads exist for v1.5.1; the tag stays so that published commit
remains addressable. Its changes are published as part of
[v2.0.0](../v2.0.0/RELEASE_QA.md).
