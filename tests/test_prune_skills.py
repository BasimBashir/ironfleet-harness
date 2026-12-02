# tests/test_prune_skills.py — A7 edge cases, written by the loop's reviewer (batch 6)
import os
from pathlib import Path
import pytest
from harness.module_e.skills import prune_skills


def _skill(dirpath: Path, name: str) -> Path:
    (dirpath / name).mkdir(parents=True)
    (dirpath / name / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    return dirpath / name


def test_prune_leaves_a_link_to_a_plain_file_alone(tmp_path):
    # Spec: only directories (or links to directories) are pruned; plain files are left alone.
    target = tmp_path / "elsewhere" / "notes.txt"
    target.parent.mkdir()
    target.write_text("keep", encoding="utf-8")
    out = tmp_path / "skills"
    out.mkdir()
    try:
        os.symlink(target, out / "file-link.txt")
    except OSError:
        pytest.skip("this machine cannot create file symlinks")
    assert prune_skills(out, set()) == []
    assert (out / "file-link.txt").is_symlink()
    assert target.read_text(encoding="utf-8") == "keep"


def test_prune_does_not_reach_through_a_link_nested_in_a_removed_folder(tmp_path):
    # A stale real folder that contains a link pointing outside must be removed without
    # deleting anything the link points to.
    outside = _skill(tmp_path / "elsewhere", "precious")
    out = tmp_path / "skills"
    stale = _skill(out, "stale")
    try:
        os.symlink(outside, stale / "inner", target_is_directory=True)
    except OSError:
        pytest.skip("this machine cannot create directory symlinks")
    assert prune_skills(out, set()) == ["stale"]
    assert not (out / "stale").exists()
    assert (outside / "SKILL.md").is_file()


def test_prune_returns_empty_when_skills_folder_is_missing(tmp_path):
    assert prune_skills(tmp_path / "nope" / "skills", {"x"}) == []
