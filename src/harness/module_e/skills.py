# src/harness/module_e/skills.py
from __future__ import annotations
import logging
import os
import re
import shutil
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)

_NAME = re.compile(r"^[a-z0-9-]+$")

# Prompt-only by design: SKILL.md + __init__.py, no scripts/ dir and so no tool row
# (data/module-e/BATCH.md section 3). They ship with no tool and are still offered.
PROMPT_ONLY_SKILLS = frozenset({
    "affidavit-formatter", "correspondence-tone-analyser", "summariser",
})


def offered_skills(names, manifest) -> set[str]:
    """The subset of skill folder `names` offered to agents under A5's rule: the skill has a
    `status: ported` tool row whose `source:` lives under `skills/<name>/`, or it is prompt-only
    by design (BATCH.md section 3). Every other shipped skill is withheld — the agent refuses
    instead of working out dates or money itself. `manifest` is what tools.load_manifest returns."""
    ported_sources = [t.source for t in manifest.values()
                      if t.status == "ported" and t.source]
    return {n for n in names
            if n in PROMPT_ONLY_SKILLS
            or any(s.startswith(f"skills/{n}/") for s in ported_sources)}

def normalise_skill_md(raw: str, dir_name: str) -> str:
    """Normalise frontmatter to what opencode 1.18.25's skill loader requires: `name` matching
    the directory (lowercase alphanumeric + hyphens) and a description long enough for the model
    to trigger on. The real corpus writes descriptions as YAML block scalars (`description: >`
    with indented continuations), so the description is VALIDATED via yaml.safe_load — a
    line-split would measure the literal `>`. The description text is never rewritten; only a
    missing `name:` is inserted and CRLF is normalised to LF (these are normalised documents,
    not byte-parity artifacts)."""
    if not _NAME.match(dir_name):
        raise ValueError(f"{dir_name}: directory name is not a valid skill name")
    raw = raw.replace("\r\n", "\n")
    parts = raw.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{dir_name}: no frontmatter block")
    fm = yaml.safe_load(parts[1])
    if not isinstance(fm, dict):
        raise ValueError(f"{dir_name}: frontmatter is not a mapping")
    desc = str(fm.get("description", "")).strip()
    if len(desc) < 20:
        raise ValueError(f"{dir_name}: description too short to trigger on ({len(desc)}c)")
    fm_name = fm.get("name")
    if fm_name is not None and str(fm_name).strip() != dir_name:
        raise ValueError(f"{dir_name}: frontmatter name {fm_name!r} disagrees with the directory")
    lines, seen_name = parts[1].splitlines(), False
    for i, line in enumerate(lines):
        if line.strip().startswith("name:"):
            lines[i] = f"name: {dir_name}"
            seen_name = True
            break
    if not seen_name:
        lines.insert(0, f"name: {dir_name}")
    return "---" + "\n".join(lines) + "\n---" + parts[2]

def sync_skills(src: Path, out: Path, only: set[str] | None = None) -> list[Path]:
    """Copy every skill under `src` to `out`, unless `only` is given, in which case a folder whose
    name is not in it is skipped. Default (None) keeps the previous copy-everything behaviour."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for d in sorted(p for p in src.iterdir() if p.is_dir()):
        if only is not None and d.name not in only:
            continue
        # newline="" both ways: the read must not translate the source's line endings and the
        # write must not re-translate them to CRLF on Windows (normalise already handled LF).
        raw = (d / "SKILL.md").read_text(encoding="utf-8", newline="")
        target = out / d.name / "SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(normalise_skill_md(raw, d.name), encoding="utf-8", newline="")
        written.append(target)
    return written

def prune_skills(out: Path, keep: set[str]) -> list[str]:
    """Remove every folder under `out` whose name is not in `keep`, so a withheld, renamed or
    uploaded-then-withdrawn skill does not linger in the agent workspace. Returns the sorted
    names removed. Plain files are left alone. A link is removed only as a link (never what it
    points to), and a real directory is removed only when its resolved path stays inside `out`.
    A removal that fails (Windows: a running opencode holds a file open) is logged and skipped,
    never raised."""
    if not out.exists():
        return []
    resolved_out = out.resolve()
    removed: list[str] = []
    for child in sorted(out.iterdir(), key=lambda p: p.name):
        if child.name in keep:
            continue
        # A symlink or junction is removed as a link BEFORE anything touches its target; a
        # junction reports is_dir() and is not a symlink (Python < 3.12 has no is_junction
        # in pathlib), so check both. A link is only a skill folder when it points at a
        # directory — a link to a plain file is left alone.
        is_junction = getattr(os.path, "isjunction", None)
        linked = child.is_symlink() or (is_junction is not None and is_junction(child))
        if linked:
            if not child.is_dir():
                continue
            try:
                child.unlink()
            except OSError:
                try:
                    os.rmdir(child)
                except OSError:
                    logger.warning("could not remove linked skill folder %s", child.name)
                    continue
            removed.append(child.name)
            continue
        if not child.is_dir():
            continue
        try:
            child.resolve().relative_to(resolved_out)
        except ValueError:
            logger.warning("skipping skill folder outside the skills root: %s", child.name)
            continue
        try:
            shutil.rmtree(child)
        except OSError:
            logger.warning("could not remove skill folder %s", child.name)
            continue
        removed.append(child.name)
    return sorted(removed)
