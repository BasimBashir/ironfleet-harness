# tests/test_skills_port.py
from pathlib import Path
import pytest
from harness.module_e.skills import normalise_skill_md, sync_skills

DATA = Path(__file__).resolve().parent.parent / "data" / "module-e"

def test_all_twenty_six_skills_are_ported():
    d = DATA / "skills"
    assert sorted(p.name for p in d.iterdir() if p.is_dir()) == sorted([
        "affidavit-formatter", "correspondence-tone-analyser", "exhibit-numberer",
        "hearing-bundle-assembler", "nz-context-compression", "nz-contract-review-analyzer",
        "nz-contract-reviewer", "nz-court-calendar", "nz-data-structure-protocol",
        "nz-differential-review", "nz-imca-2016-calculator", "nz-kreuzberg-ingestor",
        "nz-limitation-act-checker", "nz-memory-systems", "nz-nutrient-processor",
        "nz-penalty-clause-analyzer", "nz-property-based-testing", "nz-recursive-decomposition",
        "nz-security-interest-checker", "nz-solvency-assessor", "nz-statutory-demand-validator",
        "nz-varlock", "pagination-index-mapper", "summariser", "what-if-dashboard",
        "without-prejudice-detector"])

def test_every_skill_dir_has_a_skill_md():
    for p in (DATA / "skills").iterdir():
        if p.is_dir():
            assert (p / "SKILL.md").is_file(), p.name

def test_normalise_sets_name_to_the_directory_name():
    out = normalise_skill_md("---\ndescription: Some skill that does a thing in NZ law\n---\nbody\n",
                             "nz-court-calendar")
    assert "name: nz-court-calendar" in out.split("---")[1]

def test_normalise_rejects_a_name_that_disagrees_with_the_directory():
    raw = "---\nname: WrongName\ndescription: Some skill that does a thing in NZ law\n---\nx\n"
    with pytest.raises(ValueError):
        normalise_skill_md(raw, "nz-court-calendar")

def test_normalise_requires_a_substantial_description():
    # opencode surfaces the description to the model for trigger-matching; a thin one makes the
    # skill unreachable in practice.
    with pytest.raises(ValueError):
        normalise_skill_md("---\nname: x\ndescription: too short\n---\nx\n", "x")

def test_sync_skills_writes_into_the_workspace_tree():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "skills"
        paths = sync_skills(DATA / "skills", out)
        assert len(paths) == 26
        assert (out / "nz-court-calendar" / "SKILL.md").is_file()


def test_no_shipped_skill_mentions_cognee():
    """Part A point 3: Cognee is not used anywhere; no bundled skill may tell agents to use it."""
    hits = [f"{p.parent.name}:{i}" for p in sorted((DATA / "skills").glob("*/SKILL.md"))
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if "cognee" in line.lower()]
    assert hits == []


RULE9_TOP = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def _rule9_problems(skill_dir: Path) -> list[str]:
    """Rule 9 of the Portable Tool Standard (Part A points 4-5): only six top-level keys, each a
    single-line `key: value`; everything else one indented level under `metadata`."""
    import re
    import yaml
    raw = (skill_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    front = raw.split("---", 2)[1]
    probs, in_meta = [], False
    for n, line in enumerate(front.strip("\n").splitlines(), 2):
        top = re.fullmatch(r"([A-Za-z][\w-]*):(.*)", line)
        sub = re.fullmatch(r"  ([A-Za-z][\w-]*):(.*)", line)
        if top:
            key, val = top[1], top[2].strip()
            in_meta = key == "metadata"
            if key not in RULE9_TOP:
                probs.append(f"line {n}: top-level key {key!r} must move under metadata")
            elif not in_meta and (not val or val[0] in ">|"):
                probs.append(f"line {n}: {key} must be a single-line value")
        elif sub and in_meta:
            if not sub[2].strip() or sub[2].strip()[0] in ">|[{":
                probs.append(f"line {n}: metadata.{sub[1]} must be a single-line scalar")
        else:
            probs.append(f"line {n}: not a single-line `key: value` ({line.strip()[:40]!r})")
    fm = yaml.safe_load(front)
    if fm.get("name") != skill_dir.name:
        probs.append(f"name {fm.get('name')!r} differs from the folder")
    for k, v in (fm.get("metadata") or {}).items():
        if isinstance(v, (dict, list)):
            probs.append(f"metadata.{k} is not a scalar")
    return probs


def test_shipped_skills_pass_rule_9():
    bad = {d.name: p for d in sorted((DATA / "skills").iterdir()) if d.is_dir()
           if (p := _rule9_problems(d))}
    assert bad == {}, "\n".join(f"{k}: {v[:3]}" for k, v in bad.items())


def test_a_skill_is_offered_once_its_tool_is_ported(tmp_path):
    # A5: withholding follows tools.yaml, so porting a tool un-withholds its skill with no other edit.
    from harness.module_e.skills import offered_skills
    from harness.module_e.tools import load_manifest
    names = {p.name for p in (DATA / "skills").iterdir() if p.is_dir()}
    assert "nz-court-calendar" not in offered_skills(names, load_manifest(DATA / "tools.yaml"))
    text = (DATA / "tools.yaml").read_text(encoding="utf-8")
    row = text.index("name: ironfleet_court_calendar")
    end = text.index("status: deferred", row)
    flipped = text[:end] + "status: ported  " + text[end + len("status: deferred"):]
    (tmp_path / "tools.yaml").write_text(flipped, encoding="utf-8")
    assert "nz-court-calendar" in offered_skills(names, load_manifest(tmp_path / "tools.yaml"))
    assert "what-if-dashboard" not in offered_skills(names, load_manifest(tmp_path / "tools.yaml"))


def _skill(dirpath: Path, name: str) -> Path:
    (dirpath / name).mkdir(parents=True)
    (dirpath / name / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    return dirpath / name


def test_prune_skills_removes_folders_not_kept(tmp_path):
    # A7: sync used to only write, so a withheld/removed/renamed skill stayed in the workspace.
    from harness.module_e.skills import prune_skills
    out = tmp_path / ".opencode" / "skills"
    for n in ("keep-me", "stale-one", "stale-two"):
        _skill(out, n)
    (out / "stray.txt").write_text("not a skill folder", encoding="utf-8")
    removed = prune_skills(out, {"keep-me"})
    assert sorted(removed) == ["stale-one", "stale-two"]
    assert sorted(p.name for p in out.iterdir()) == ["keep-me", "stray.txt"]


def test_prune_skills_survives_a_locked_folder(tmp_path, monkeypatch):
    # Windows refuses to delete a file a running opencode holds open: log, carry on, retry next mount.
    import shutil
    from harness.module_e import skills as sk
    out = tmp_path / "skills"
    _skill(out, "locked"), _skill(out, "free")

    real = shutil.rmtree
    def fake_rmtree(path, *a, **k):
        if Path(path).name == "locked":
            raise PermissionError(32, "being used by another process", str(path))
        return real(path, *a, **k)
    monkeypatch.setattr(sk.shutil, "rmtree", fake_rmtree)
    assert sk.prune_skills(out, set()) == ["free"]
    assert (out / "locked").exists() and not (out / "free").exists()


def test_prune_skills_never_follows_a_link_out_of_the_skills_folder(tmp_path):
    import os
    from harness.module_e.skills import prune_skills
    outside = _skill(tmp_path / "elsewhere", "precious")
    out = tmp_path / "skills"
    out.mkdir()
    try:
        os.symlink(outside, out / "linked", target_is_directory=True)
    except OSError:
        pytest.skip("this machine cannot create directory symlinks")
    prune_skills(out, set())
    assert (outside / "SKILL.md").is_file()
    assert not (out / "linked").exists()


def test_mount_removes_skills_left_by_an_earlier_mount(tmp_path):
    from scripts.stand_up_opencode import sync_mount
    ws = tmp_path / "ws"
    out = ws / ".opencode" / "skills"
    _skill(out, "nz-court-calendar"), _skill(out, "an-old-renamed-skill")
    sync_mount(ws, DATA.parent / "opencode-a1", "m-test", "LOCAL_PREFERRED", 7373)
    names = {p.name for p in out.iterdir()}
    assert "nz-court-calendar" not in names and "an-old-renamed-skill" not in names
    assert "without-prejudice-detector" in names
