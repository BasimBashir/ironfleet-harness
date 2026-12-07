# src/harness/service/skills.py — admin skill upload (M13.6)
"""One SKILL.md (frontmatter + markdown) per upload, validated by the same
normalise_skill_md the shipped skills go through. Markdown only — no zips or
scripts: executable content from an upload is a code-execution hole. Lands in
<store_root>/skills/<name>/SKILL.md, which every later mount syncs after the
shipped skills; a shipped skill's name cannot be taken. The upload and its
audit entry land together, and the audit entry carries the content sha256."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from harness.module_e.skills import normalise_skill_md
from harness.service import authz
from harness.workflow import audit

PERM = "user.admin"
_MAX = 256 * 1024


def upload(con, principal: dict, name: str, raw: bytes, *, store_root) -> dict:
    authz.require(con, principal, PERM)
    from harness.substrate.mount import MODULE_E

    def bad(msg):
        return authz.ServiceError(422, "validation_failed", msg)
    if not re.fullmatch(r"[a-z0-9-]+", name or ""):
        raise bad("name must be lowercase letters, digits and hyphens")
    if (MODULE_E / "skills" / name).exists():
        raise bad(f"{name}: a shipped skill already has this name")
    if len(raw) > _MAX:
        raise bad("SKILL.md is larger than 256 KB")
    try:
        text = normalise_skill_md(raw.decode("utf-8"), name)
    except UnicodeDecodeError:
        raise bad("SKILL.md must be UTF-8 text") from None
    except ValueError as e:
        raise bad(str(e)) from None
    data = text.encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    target = Path(store_root) / "skills" / name / "SKILL.md"
    tmp = target.with_name("SKILL.md.tmp")
    previous = None
    # file work happens inside the write lock, so two uploads of one name cannot share the temp file
    con.execute("BEGIN IMMEDIATE")
    try:
        previous = target.read_bytes() if target.exists() else None
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(data)
        audit.append(con, matter_id="", actor=principal["username"], action="skill.uploaded",
                     target=name, inputs_digest=digest)
        os.replace(tmp, target)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        if tmp.exists():
            tmp.unlink()
        if previous is not None:
            target.write_bytes(previous)
        else:
            if target.exists():
                target.unlink()
            if target.parent.exists() and not any(target.parent.iterdir()):
                target.parent.rmdir()
        raise
    return {"skill": name, "bytes": len(data), "sha256": digest}
