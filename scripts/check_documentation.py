#!/usr/bin/env python3
"""Check repository Markdown links and emit a complete documentation inventory."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\(([^\s)]+)\)")
FENCE = re.compile(r"^(`{3,}|~{3,}).*?^\1\s*$", re.MULTILINE | re.DOTALL)


def tracked_files(root: Path) -> set[Path] | None:
    """Files Git tracks (or has staged) under root; None outside a Git work tree.

    Only tracked files are published. A link to a file that exists locally but is
    ignored or untracked (private notes, local tooling) would be broken on GitHub,
    so with Git available the checker treats untracked targets as missing.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--full-name"],
            check=True, capture_output=True,
        ).stdout
        top = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if Path(top).resolve() != root.resolve():
        return None
    return {(root / name).resolve() for name in out.decode().split("\0") if name}


def markdown_files(root: Path) -> list[Path]:
    """Inventory public Markdown: root and docs/, tracked files only when Git is available."""
    found = [*root.glob("*.md"), *root.joinpath("docs").rglob("*.md")]
    tracked = tracked_files(root)
    if tracked is not None:
        found = [path for path in found if path.resolve() in tracked]
    return sorted(found)


def anchors(text: str) -> set[str]:
    result: set[str] = set()
    counts: dict[str, int] = {}
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", FENCE.sub("", text), re.MULTILINE):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        index = counts.get(slug, 0)
        counts[slug] = index + 1
        result.add(f"{slug}-{index}" if index else slug)
    result.update(re.findall(r'<(?:a|h[1-6])[^>]+(?:id|name)=[\"\']([^\"\']+)', text))
    return result


def check_links(root: Path) -> list[str]:
    failures: list[str] = []
    tracked = tracked_files(root)
    for path in markdown_files(root):
        for target in LINK.findall(FENCE.sub("", path.read_text(encoding="utf-8"))):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
            label = str(path.relative_to(root))
            if not destination.exists():
                failures.append(f"{label}: missing local target {target}")
            elif tracked is not None and destination.is_file() and destination not in tracked:
                failures.append(f"{label}: target is not tracked (would be broken when published) {target}")
            elif parsed.fragment and destination.suffix == ".md":
                if unquote(parsed.fragment) not in anchors(destination.read_text(encoding="utf-8")):
                    failures.append(f"{label}: missing heading anchor {target}")
    return failures


def inventory(root: Path, *, json_output: bool = False) -> str:
    """Emit a dated candidate checkpoint using the public discovery authority."""
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    files = []
    for path in markdown_files(root):
        data = path.read_bytes()
        files.append({
            "path": path.relative_to(root).as_posix(),
            "line_count": len(data.splitlines()),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    limits = [
        "Candidate checkpoint only; not a frozen release or publication receipt.",
        "Hashes identify file bytes at generation time; later edits make records stale.",
        "Scope is root Markdown and docs/**/*.md; protected/private context and the independent career project are excluded.",
        "Inventory and local link checks do not prove semantic correctness, exhaustive editorial review, or human usability.",
        "Historical test counts, public objects, remote websites, live integrations, and media/audio qualification are not independently verified by this inventory.",
    ]
    if json_output:
        return json.dumps({
            "schema": "pivotglass-documentation-inventory-1.0",
            "status": "candidate_checkpoint",
            "generated_at": generated_at,
            "file_count": len(files),
            "qualification_limits": limits,
            "files": files,
        }, indent=2, ensure_ascii=False) + "\n"
    rows = [
        "# Documentation inventory", "", f"Candidate checkpoint generated {generated_at}.", "",
        "Generated from every public Markdown file in the candidate tree. Hashes identify",
        "the inspected bytes; link checks are mechanical evidence, not a substitute",
        "for editorial or factual review.", "", "## Qualification limits", "",
        *(f"- {limit}" for limit in limits), "",
        "| Path | Lines | SHA-256 |", "|---|---:|---|",
    ]
    rows.extend(f"| `{record['path']}` | {record['line_count']} | `{record['sha256']}` |" for record in files)
    return "\n".join(rows) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, help="write a dated candidate checkpoint: JSON for .json suffix, Markdown otherwise; keep output outside inventoried Markdown")
    args = parser.parse_args()
    errors = check_links(ROOT)
    if args.inventory:
        args.inventory.write_text(
            inventory(ROOT, json_output=args.inventory.suffix.casefold() == ".json"),
            encoding="utf-8",
        )
    for error in errors:
        print(error)
    print(f"Checked {len(markdown_files(ROOT))} Markdown files; {len(errors)} broken local links/anchors.")
    stale_reports = stale_report_docs()
    for name in stale_reports:
        print(f"stale generated page: docs/reports/{name}; run `uv run python scripts/gen_report_docs.py`")
    return int(bool(errors) or bool(stale_reports))


def stale_report_docs() -> list[str]:
    """Generated report reference pages that differ from the definitions."""

    import importlib.util

    spec = importlib.util.spec_from_file_location("gen_report_docs", Path(__file__).with_name("gen_report_docs.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.stale()


if __name__ == "__main__":
    raise SystemExit(main())
