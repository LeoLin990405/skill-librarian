<div align="center">

<img src="images/banner.svg" alt="skill-librarian — audit &amp; index a large local Agent-Skills library" width="100%" />

[![English](https://img.shields.io/badge/Language-English-2ea44f?style=for-the-badge)](README.md) &nbsp; [![中文](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-%E4%B8%AD%E6%96%87-555555?style=for-the-badge)](README.zh-CN.md)

# skill-librarian

### Audit &amp; index a large local Agent-Skills library

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Format-SKILL.md-crimson?style=for-the-badge" alt="SKILL.md" />
  <img src="https://img.shields.io/badge/Standard-agentskills.io-blueviolet?style=for-the-badge" alt="agentskills.io" />
  <img src="https://img.shields.io/badge/Checks-9-purple?style=for-the-badge" alt="8 checks" />
  <a href="https://github.com/LeoLin990405/skill-librarian/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/LeoLin990405/skill-librarian/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI" /></a>
  <img src="https://img.shields.io/badge/License-MIT-yellowgreen?style=for-the-badge" alt="MIT" />
</p>

</div>

> The [Agent Skills](https://agentskills.io) ecosystem has plenty of ways to **install more** skills — marketplaces, registries, `npm`-style installers. `skill-librarian` is for the opposite problem: you already **own hundreds of `SKILL.md` files** and need to keep them healthy.

---

## Overview

`skill-librarian` is a single-file, dependency-light linter and indexer for a *local* Agent-Skills directory. It reads every skill on disk and reports duplicate content, boilerplate descriptions, name collisions, dead `[[wiki]]` links, weak descriptions, malformed frontmatter, stubs, and un-integrated nested collections — then regenerates a browsable `INDEX.md`. It is directory-agnostic (`--root`), so it works for Claude Code (`~/.claude/skills`), Codex, Cursor, or any agent that uses the open `SKILL.md` format.

It **never deletes or rewrites** your skills. It reads, reports, and (only with `--index`) writes `INDEX.md`.

```
                 ┌─────────────────────────────┐
  ~/.claude/     │        skill-librarian       │
  skills/  ──▶   │  scan → 9 checks → findings  │  ──▶  report / --json
  (SKILL.md ×N)  │            └─ --index ───────┼──▶   INDEX.md
                 └─────────────────────────────┘        exit 0 / 1 (CI)
```

## 1. Why

A personal skill library drifts. You forge a skill from a book, clone a marketplace, rename things, and six months later you have byte-identical duplicates, dead cross-links, and forty skills whose descriptions are all the same template — so the agent can't tell them apart. Install-managers catch none of that. This does.

This matters because of how the standard works. Per the [Agent Skills spec](https://agentskills.io), agents use **progressive disclosure**: at the *Discovery* stage they load **only each skill's `name` and `description`**. A vague or duplicated description means the skill silently never activates. `skill-librarian` scores exactly that surface.

## 2. What it checks

| check | default severity | what it means |
|---|---|---|
| `frontmatter` | ❌ error | missing/invalid YAML, `name` ≠ directory, missing description, BOM |
| `dup-content` | ❌ error | byte-identical `SKILL.md` bodies |
| `near-dup` | ⚠️ warn | ≥ 90% token-similar bodies (fuzzy; threshold calibrated so template scaffolding isn't flagged) |
| `collision` | ❌ error / ℹ️ info | duplicate `name:` field / confusingly-identical name suffix |
| `desc` | ⚠️ warn | description quality &lt; 60/100 (no "Use when…" trigger, too short, boilerplate) |
| `dup-desc` | ⚠️ warn | ≥ 3 skills share the same description (retrieval noise) |
| `deadlink` | ⚠️ warn | `[[skill]]` link pointing at a skill that doesn't exist |
| `stub` | ⚠️ warn | `SKILL.md` &lt; 400 bytes (placeholder) |
| `orphan` | ⚠️ warn | nested sub-skills but no top-level `SKILL.md` |

## 3. Install

```bash
# one file, one dependency
pip install pyyaml
python skills_lint.py            # audits ~/.claude/skills by default

# …or install the console script
pip install .
skill-librarian
```

## 4. Usage

```bash
skill-librarian                          # audit report on the default root
skill-librarian --root ~/.codex/skills   # audit a different agent's skills dir
skill-librarian --index                  # (re)write <root>/INDEX.md
skill-librarian --json                   # machine-readable findings (stdout)
skill-librarian --only dup-content,collision   # run a subset of checks
skill-librarian --against ~/.claude/skills     # lint a candidate dir vs an existing library
skill-librarian --quiet                  # summary + exit code only
skill-librarian --fail-level warn        # CI: fail on warnings too
```

### Promotion gate (`--against`)

`--against <library>` lints `--root` as a **candidate** and checks it against an
existing library — flagging name collisions and identical/near-duplicate content
*before* the candidate is merged in. This is meant as a promotion gate for skill-forging
pipelines (e.g. [grimoire](https://github.com/LeoLin990405/grimoire-skill)'s `gate` step,
which turns a source document into a candidate skill pack): run
`skill-librarian --root <new-pack> --against ~/.claude/skills` and refuse the merge on a
non-zero exit.

Exit code is `0` when clean and `1` when there are findings at or above `--fail-level` (default `error`) — drop it into CI or a pre-commit hook:

```yaml
# .github/workflows/skills.yml
- run: pip install pyyaml && python skills_lint.py --root skills --fail-level error
```

## 5. Example

```text
=== collision (1) ===
  ❌ child-041-agent-llm-practice: name '…' 与 child-044-agent-llm-practice 重复
=== deadlink (2) ===
  ⚠️  book-last-great-war-gregory: [[book-2017-beckett-british-army-ww1]] → nonexistent skill
=== dup-content (2) ===
  ❌ fugue: identical body to fugunano

358 skills · 0 error / 12 warn / 4 info
```

## 6. How it fits the Agent Skills standard

The [`SKILL.md` format](https://agentskills.io/specification) was created by [Anthropic](https://www.anthropic.com/), released as an open standard, and is now used by [Claude Code](https://code.claude.com/docs/en/skills), Codex, Cursor, Gemini CLI, and [30+ agents](https://agentskills.io/clients). `skill-librarian` validates against that format's ground rules — a folder with a `SKILL.md` carrying at minimum `name` + `description` — and layers on the library-health checks the spec implies but no installer enforces.

- **Discovery-stage quality** — `desc` / `dup-desc` protect the name+description surface that decides activation.
- **Portability** — `--root` targets any agent's skills dir; the checks are format-level, not vendor-specific.
- **Non-destructive** — read-only, matching the spec's "skills are just folders on disk" model.

## 7. How it compares

There are excellent single-purpose tools already — this isn't a category-definer, it's an
all-in-one tuned for a *big local library*.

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

If you only need description scoring, `skillcheck` is more specialized. If you need to
*install* skills, use a marketplace or `agent-skills-lint`. `skill-librarian`'s niche is
**auditing a library you already own**, with dedup and gate checks the others don't do.

## 8. Not this tool's job

Installing, publishing, or fetching skills — use the ecosystem's marketplaces and each agent's plugin manager for that. `skill-librarian` only reads what's already on disk (and, with `--index`, writes `INDEX.md`).

## 9. License

[MIT](LICENSE) © 2026 Leo Lin
