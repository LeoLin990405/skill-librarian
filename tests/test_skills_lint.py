"""Per-check unit tests for skill-librarian.

Each test builds a tiny throwaway skills library in a tmp dir and asserts the
relevant check fires (or stays quiet on a clean library).
"""
import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "skills_lint", Path(__file__).resolve().parent.parent / "skills_lint.py"
)
sl = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sl)

GOOD_DESC = ("Convert a CSV file into a formatted Markdown table. Use when the user wants "
             "to turn CSV or TSV data into a Markdown table. Triggers on 'csv to markdown'.")


def mk(root: Path, name: str, desc: str = GOOD_DESC, body: str = None, *, raw: str = None):
    """Create root/<name>/SKILL.md and return its dir."""
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        (d / "SKILL.md").write_text(raw, encoding="utf-8")
        return d
    body = body or (f"# {name}\n\nA well-formed fixture skill with enough body to not be a "
                    f"stub. It explains a concrete task in a few sentences.\n\n## Steps\n1. Do it.\n")
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n{body}", encoding="utf-8")
    return d


def checks(findings, name=None):
    return {c for _s, c, r, _m in findings if name is None or r == name}


def run(root):
    return sl.run(Path(root), None)


def test_clean_library_has_no_errors(tmp_path):
    mk(tmp_path, "csv-to-md")
    mk(tmp_path, "json-validate",
       desc="Validate JSON against a schema. Use when checking API payloads or config against a JSON Schema. Triggers on 'validate json'.")
    _skills, findings = run(tmp_path)
    assert not [f for f in findings if f[0] == "error"]


def test_missing_frontmatter(tmp_path):
    mk(tmp_path, "no-fm", raw="# no frontmatter here\n\njust a body, no yaml block at all.\n" * 5)
    _s, findings = run(tmp_path)
    assert "frontmatter" in checks(findings, "no-fm")


def test_bom_frontmatter_still_parses(tmp_path):
    mk(tmp_path, "bom-skill",
       raw="﻿---\nname: bom-skill\ndescription: " + GOOD_DESC + "\n---\n\n# body\n\n" + "x " * 100)
    _s, findings = run(tmp_path)
    assert "frontmatter" not in checks(findings, "bom-skill")


def test_name_field_mismatch(tmp_path):
    mk(tmp_path, "dir-name",
       raw="---\nname: other-name\ndescription: " + GOOD_DESC + "\n---\n\n# body\n\n" + "x " * 100)
    _s, findings = run(tmp_path)
    assert "frontmatter" in checks(findings, "dir-name")


def test_dup_content(tmp_path):
    # byte-identical SKILL.md in two dirs (like fugue/fugunano) — same name field too
    raw = "---\nname: shared\ndescription: " + GOOD_DESC + "\n---\n\n# identical body\n\n" + "same " * 80
    mk(tmp_path, "dup-a", raw=raw)
    mk(tmp_path, "dup-b", raw=raw)
    _s, findings = run(tmp_path)
    assert "dup-content" in checks(findings, "dup-a")
    assert "dup-content" in checks(findings, "dup-b")


def test_near_dup_content(tmp_path):
    base = "# guide\n\n" + " ".join(f"paragraph{i} about the same topic" for i in range(60))
    mk(tmp_path, "near-a", body=base)
    mk(tmp_path, "near-b", body=base + " one extra trailing sentence here.")
    _s, findings = run(tmp_path)
    assert "near-dup" in checks(findings, "near-a")


def test_dup_desc_cluster(tmp_path):
    tmpl = "Use when applying concepts from this book to practical problems and system design."
    for n in ("bk-a", "bk-b", "bk-c"):
        mk(tmp_path, n, desc=tmpl)
    _s, findings = run(tmp_path)
    assert "dup-desc" in checks(findings, "bk-a")


def test_name_collision(tmp_path):
    for d in ("skill-x", "skill-y"):
        mk(tmp_path, d, raw="---\nname: shared-name\ndescription: " + GOOD_DESC + "\n---\n\n# b\n\n" + "x " * 100)
    _s, findings = run(tmp_path)
    assert any(c == "collision" and "shared-name" in m for _sv, c, _r, m in findings)


def test_deadlink(tmp_path):
    mk(tmp_path, "linker", body="# linker\n\nSee [[does-not-exist-skill]] for more.\n\n" + "x " * 80)
    _s, findings = run(tmp_path)
    assert "deadlink" in checks(findings, "linker")


def test_deadlink_ignores_valid_target(tmp_path):
    mk(tmp_path, "target-skill")
    mk(tmp_path, "linker2", body="# l\n\nSee [[target-skill]].\n\n" + "x " * 80)
    _s, findings = run(tmp_path)
    assert "deadlink" not in checks(findings, "linker2")


def test_stub(tmp_path):
    mk(tmp_path, "tiny", raw="---\nname: tiny\ndescription: short\n---\n# t\n")
    _s, findings = run(tmp_path)
    assert "stub" in checks(findings, "tiny")


def test_desc_quality_low(tmp_path):
    mk(tmp_path, "weak", desc="does stuff")
    _s, findings = run(tmp_path)
    assert "desc" in checks(findings, "weak")


def test_orphan_nested_collection(tmp_path):
    (tmp_path / "collection" / "child").mkdir(parents=True)
    (tmp_path / "collection" / "child" / "SKILL.md").write_text(
        "---\nname: child\ndescription: " + GOOD_DESC + "\n---\n\n# c\n", encoding="utf-8")
    _s, findings = run(tmp_path)
    assert any(c == "orphan" for _sv, c, _r, _m in findings)


def test_against_name_and_content_collision(tmp_path):
    lib = tmp_path / "library"
    cand = tmp_path / "candidate"
    raw = "---\nname: shared\ndescription: " + GOOD_DESC + "\n---\n\n# same body\n\n" + "z " * 80
    mk(lib, "shared", raw=raw)
    mk(cand, "shared", raw=raw)
    _c, findings = sl.run_against(cand, lib)
    kinds = {m for _sv, _c, _r, m in findings}
    assert any("同名" in m for m in kinds)
    assert any("完全相同" in m for m in kinds)


def test_write_index(tmp_path):
    mk(tmp_path, "csv-to-md")
    skills, _f = run(tmp_path)
    out = sl.write_index(Path(tmp_path), skills)
    assert out.exists()
    assert "csv-to-md" in out.read_text(encoding="utf-8")


def test_jaccard_and_tokset():
    assert sl._jaccard(frozenset(), frozenset("abc")) == 0.0
    a = sl._tokset("the quick brown fox jumps")
    b = sl._tokset("the quick brown fox leaps")
    assert 0.5 < sl._jaccard(a, b) < 1.0
