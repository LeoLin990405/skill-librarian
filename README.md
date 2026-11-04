<div align="center">

<img src="docs/assets/banner.svg" alt="skill-librarian banner" width="100%">

# skill-librarian

**Audit and index a large local Agent-Skills library.**

Nine checks over every `SKILL.md` · exact and fuzzy duplicate detection · dead `[[link]]` scan · candidate-vs-library gate · regenerated `INDEX.md`.

[**简体中文**](README.zh-CN.md) · **English**

<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3DA639?style=flat-square" alt="License: MIT"></a>
<a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+"></a>
<a href="docs/reference.md"><img src="https://img.shields.io/badge/checks-9-8B5CF6?style=flat-square" alt="9 checks"></a>
<a href="tests/test_skills_lint.py"><img src="https://img.shields.io/badge/unit_tests-16-0EA5E9?style=flat-square" alt="16 unit tests"></a>
<a href=".github/workflows/ci.yml"><img src="https://img.shields.io/badge/ci-github%20actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="CI workflow"></a>

</div>

> [!NOTE]
> **Current state.** v0.1.0 is a single-file linter and indexer: [`skills_lint.py`](skills_lint.py),
> standard library plus PyYAML, with 16 unit tests, two fixture skills, and a GitHub Actions workflow.
> It reads a skills directory; the only file it writes is `INDEX.md`, and only with `--index`.

## ✨ Features

- **Nine checks in one pass.** `frontmatter`, `dup-content`, `near-dup`, `collision`, `desc`,
  `dup-desc`, `deadlink`, `stub`, `orphan`.
- **Exact duplicates.** Whole-file hashes after whitespace normalisation catch identical copies,
  wherever they sit in the library.
- **Near duplicates.** Token-set Jaccard similarity at `0.90` catches rewritten copies that the hash
  misses; the threshold is documented as calibrated on a 358-skill library.
- **Description scoring.** A 0–100 rubric on length, trigger phrases, boilerplate hints, and lexical
  distinctiveness; anything below 60 raises a warning.
- **Dead skill links.** `[[some-skill]]` targets are checked only when they look like a skill name, so
  prose and path links stay quiet.
- **Name collisions.** Duplicate `name:` fields are errors; shared directory-name suffixes are
  reported as info.
- **Promotion gate.** `--against <library>` flags name, exact-content, and near-duplicate collisions
  before a new pack is merged.
- **Read-only by default.** Skills are never edited or deleted; `--index` is the only write path.
- **Any skills directory.** `--root` points at Claude Code, Codex, Cursor, or any other agent's
  folder that follows the open `SKILL.md` format.
- **CI-shaped output.** Exit codes follow `--fail-level`, `--json` serves machines, `--quiet` serves
  build logs.

## 🧠 Architecture

```mermaid
flowchart LR
    subgraph lib["Local skills library"]
        S["root/*/SKILL.md files"]
        L["existing library"]
    end

    subgraph tool["skills_lint.py - single file"]
        Scan["scan + parse frontmatter"]
        Checks["9 checks"]
        Gate["--against gate"]
        Index["INDEX writer"]
    end

    subgraph out["Output"]
        Report["stdout report"]
        JSON["--json findings"]
        IDX["INDEX.md"]
        Code["exit code"]
    end

    S --> Scan
    Scan --> Checks
    Checks --> Report
    Checks --> JSON
    Checks --> Index
    Checks --> Code
    Index --> IDX
    S --> Gate
    L --> Gate
    Gate --> Code
```

The implementation is one module, deliberately: `main()` parses arguments and picks the run mode,
`Skill` reads one `SKILL.md` and splits its frontmatter, `run()` applies the nine checks, `run_against()`
implements the gate, `write_index()` emits the index, and `category_of()` maps directory prefixes to
index sections. There is no package layout, plugin API, or config file. Rules and thresholds are in
[`docs/reference.md`](docs/reference.md).

## 🚀 Quick start

**Requirements:** Python 3.9+. PyYAML is the only declared dependency (`pyyaml>=5.1`); when it is not
installed the tool falls back to a line-based frontmatter parser.

```sh
git clone https://github.com/LeoLin990405/skill-librarian.git
cd skill-librarian

python3 skills_lint.py --root tests/fixture   # audit the bundled fixture skills
```

Install the console script and point it at a real library:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install .            # installs PyYAML and the skill-librarian script

skill-librarian                                # audit ~/.claude/skills
skill-librarian --root ~/.codex/skills         # audit another agent's directory
skill-librarian --root ~/.claude/skills --index  # audit and rewrite INDEX.md
```

Example output from a five-skill demo library (the message strings are Chinese in v0.1.0):

```text
=== deadlink (1) ===
  ⚠️  linker: [[ghost-skill]] 指向不存在的 skill

=== desc (1) ===
  ⚠️  weak-note: description 质量 35/100 — 过短(<60 字符); 无触发词(Use when/Trigger/触发/用于)

=== near-dup (2) ===
  ⚠️  csv-to-markdown: 内容与 csv-to-md 高度相似(≥90%)
  ⚠️  csv-to-md: 内容与 csv-to-markdown 高度相似(≥90%)

=== stub (3) ===
  ⚠️  linker: SKILL.md 过小(330B),疑似占位
  ⚠️  tiny: SKILL.md 过小(82B),疑似占位
  ⚠️  weak-note: SKILL.md 过小(220B),疑似占位

5 skills · 0 error / 7 warn / 0 info
```

> [!TIP]
> `--only` runs a subset (`--only dup-content,collision`), and `--fail-level warn` makes CI fail on
> warnings as well as errors. `--json` writes the findings object to stdout and keeps the summary
> line on stderr, so `skill-librarian --json > findings.json` stays clean.

## 🗂️ What it checks

| Check | Default severity | What it means |
|---|---|---|
| `frontmatter` | error | Missing or invalid YAML, `name` ≠ directory, missing description |
| `dup-content` | error | Identical `SKILL.md` files after whitespace normalisation |
| `near-dup` | warn | ≥ 90% token similarity with another `SKILL.md` |
| `collision` | error / info | Duplicate `name:` field / confusingly similar directory-name suffix |
| `desc` | warn | Description quality < 60/100 (no "Use when…" trigger, too short, boilerplate) |
| `dup-desc` | warn | ≥ 3 skills share the same description (retrieval noise) |
| `deadlink` | warn | `[[skill]]` link pointing at a skill that does not exist |
| `stub` | warn | `SKILL.md` < 400 bytes (placeholder) |
| `orphan` | warn | Nested sub-skills but no top-level `SKILL.md` |

## 🚦 Promotion gate

`--against <library>` lints `--root` as a **candidate** and compares it with an existing library, so a
new pack can be refused before it is merged:

```sh
skill-librarian --root ~/incoming/new-pack --against ~/.claude/skills
```

| Severity | Rule |
|---|---|
| error | Candidate directory name already exists in the library |
| error | Candidate content hash equals a library skill |
| warn | Candidate is ≥ 90% similar to a library skill |

With the default `--fail-level error`, only name and exact-content collisions exit `1`; add
`--fail-level warn` to block near-duplicates too. The mode was built for skill-forging pipelines such
as [grimoire](https://github.com/LeoLin990405/grimoire-skill)'s `gate` step.

## 📊 Description scoring

The `desc` check scores each description out of 100 and warns below 60:

| Deduction | Condition |
|---|---|
| −40 | Shorter than 60 characters |
| −35 | Boilerplate hint ("applying concepts from this book", …) |
| −25 | No trigger phrase (`use when`, `trigger`, `触发`, `用于`, …) |
| −10 | Fewer than 55% unique word tokens |
| −5 | Longer than 1,800 characters |

A missing description scores 0. Exact matching rules, thresholds, and the JSON schema are in
[`docs/reference.md`](docs/reference.md).

> [!WARNING]
> `--index` overwrites `<root>/INDEX.md` in place. The generated file is marked "do not hand-edit"
> and is rewritten on every `--index` run, so keep manual notes elsewhere.

## 🧩 Agent Skills standard

The [`SKILL.md` format](https://agentskills.io/specification) was created by
[Anthropic](https://www.anthropic.com/), released as an open standard, and is used by
[Claude Code](https://code.claude.com/docs/en/skills), Codex, Cursor, Gemini CLI, and
[other clients](https://agentskills.io/clients). `skill-librarian` validates the format's ground
rules — a folder with a `SKILL.md` carrying at least `name` + `description` — and layers the
library-health checks that no installer enforces.

- **Discovery-stage quality.** Agents load only `name` and `description` at discovery time, so
  `desc` and `dup-desc` protect the surface that decides whether a skill ever activates.
- **Portability.** Checks are format-level, not vendor-specific; `--root` chooses the library.
- **Non-destructive.** The tool reads only, matching the "a skill is just a folder" model.

## 🔍 Comparison

The table below is from the project's original README; capability claims about other tools are as
stated there.

| | skill-librarian | [`skillcheck`](https://agentskills.io) | [`agent-skills-lint`](https://github.com/swarmclawai/agent-skills-lint) |
|---|---|---|---|
| description quality score | ✅ | ✅ (its focus) | — |
| name collisions | ✅ | — | ✅ |
| **duplicate / near-dup content** | ✅ (exact + fuzzy) | — | — |
| **dead `[[skill]]` links** | ✅ | — | — |
| INDEX generation | ✅ | — | ✅ |
| **candidate-vs-library gate** | ✅ `--against` | — | — |
| installs skills | — | — | ✅ |
| single file, stdlib + pyyaml | ✅ | — | — (Node) |

## 📁 Repository layout

| Path | Contents |
|---|---|
| `skills_lint.py` | The whole tool: parsing, nine checks, gate, index writer, CLI |
| `tests/test_skills_lint.py` | 16 per-check unit tests, each building a throwaway library in `tmp_path` |
| `tests/fixture/` | Two well-formed fixture skills used by the CI audit step |
| `docs/reference.md` | Full rules, thresholds, JSON schema, INDEX categories |
| `docs/assets/banner.svg` | Banner used by this README |
| `images/banner.svg` | Earlier banner asset, kept as-is |
| `.github/workflows/ci.yml` | Unit tests plus a clean-fixture audit and index run |
| `pyproject.toml`, `uv.lock` | Package metadata, console script, locked dependency |

## 🛠️ Development

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install pyyaml pytest

python3 -m pytest tests/ -q
python3 skills_lint.py --root tests/fixture --fail-level error
python3 skills_lint.py --root tests/fixture --index --quiet
```

The workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs the same test, audit, and
index steps on Python 3.12 for pushes to `main` and for pull requests. The fixture audit is expected to exit `0`;
the two fixture skills differ enough to avoid `dup-content`, `near-dup`, and `dup-desc`.

## 🧭 Scope & limits

- **One directory level.** Discovery is `root.glob("*/SKILL.md")`; a nested collection is reported as
  an orphan, not linted skill by skill.
- **Lexical similarity.** `near-dup` is token-set Jaccard, not semantic similarity; a CJK run counts
  as a single token.
- **Chinese messages.** Human-readable findings and index headers are hard-coded in Chinese in
  v0.1.0, including the `msg` strings in `--json` output.
- **Optional YAML.** Without PyYAML the fallback parser keeps only top-level `key: value` lines.
- **No cache.** Each run re-reads the library, and near-duplicate comparison grows quadratically with
  the number of skills (reduced by a token-size prune).
- **No fixes.** The tool never edits or deletes a skill. It is not an installer, publisher, or
  fetcher — use the ecosystem's marketplaces for that.

The repository contains no roadmap document; the list above is the current boundary, not a promise.

## 🤝 Contributing

Issues and pull requests are welcome. Before opening a PR:

1. run `python3 -m pytest tests/ -q` and the fixture audit
   (`python3 skills_lint.py --root tests/fixture --fail-level error`);
2. add a focused unit test for a new check — each test builds its own tiny library in `tmp_path`;
3. do not commit generated `INDEX.md` files, `__pycache__/`, or report artifacts;
4. keep check names and severities stable, or document the change in both READMEs and
   [`docs/reference.md`](docs/reference.md).

If skill-librarian saves you a duplicate hunt, a ⭐ helps others find it.

## 📄 License & attribution

MIT — see [LICENSE](LICENSE). Copyright © 2026 Leo Lin; `pyproject.toml` declares the same license.
No `NOTICE` or third-party attribution file is included in this repository.

## ⭐ Star history

<div align="center">

<a href="https://star-history.com/#LeoLin990405/skill-librarian&Date">
  <img src="https://api.star-history.com/svg?repos=LeoLin990405/skill-librarian&type=Date" alt="Star history" width="640">
</a>

</div>
