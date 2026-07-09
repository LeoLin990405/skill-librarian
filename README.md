# skill-librarian

**Audit and index a large local Agent-Skills library.**

Most tools in the [Agent Skills](https://agentskills.io) ecosystem help you *install more*
skills — marketplaces, registries, `npm`-style installers. `skill-librarian` is for the
other problem: you already **own hundreds of `SKILL.md` files** and need to keep them healthy.

It scans a skills directory and reports:

- **dup-content** — `SKILL.md` files that are byte-for-byte (or near) identical
- **dup-desc** — clusters of skills sharing boilerplate descriptions (retrieval noise: they all
  match the same queries and none wins)
- **collision** — duplicate `name:` fields and confusingly-identical name suffixes (e.g. two
  `*-agent-llm-practice` skills) that cause mis-triggering
- **deadlink** — `[[wiki-style]]` links pointing at skills that don't exist
- **desc** — low-signal descriptions scored 0–100 (missing "Use when…" triggers, too short,
  boilerplate, low distinctiveness) so activation actually fires
- **frontmatter** — missing/invalid YAML, `name:` not matching the directory, BOM issues
- **stub** — suspiciously tiny placeholder files
- **orphan** — directories with nested sub-skills but no top-level `SKILL.md` (an un-integrated
  collection dropped into your skills dir)

…and regenerates a browsable **`INDEX.md`** grouped by category.

It's directory-agnostic (`--root`), so it works for Claude Code (`~/.claude/skills`), Codex,
Cursor, or any agent that uses the open `SKILL.md` format.

## Why

A personal skill library drifts: you forge a skill from a book, clone a marketplace, rename
things, and six months later you have duplicate skills, dead cross-links, and 40 skills whose
descriptions are all the same template so the model can't tell them apart. Install-managers
don't catch any of that. This does.

## Install

```bash
# one-file, zero-config — just needs Python 3.9+ and pyyaml
pip install pyyaml
python skills_lint.py            # audits ~/.claude/skills by default

# or install the console script
pip install .
skill-librarian
```

## Usage

```bash
skill-librarian                       # audit report on the default root
skill-librarian --root ~/.codex/skills   # audit a different agent's skills
skill-librarian --index               # (re)write <root>/INDEX.md
skill-librarian --json                # machine-readable findings (stdout)
skill-librarian --only dup-content,collision   # run a subset of checks
skill-librarian --quiet               # summary + exit code only
skill-librarian --fail-level warn     # CI: fail on warnings too
```

Exit code is `0` when clean and `1` when there are findings at or above `--fail-level`
(default `error`), so you can drop it into CI or a pre-commit hook:

```yaml
# .github/workflows/skills.yml
- run: pip install pyyaml && python skills_lint.py --root skills --fail-level error
```

## Example

```
=== collision (2) ===
  ❌ wdkns-child-041-agent-llm-practice: name '…' 与 wdkns-child-044-agent-llm-practice 重复
=== deadlink (3) ===
  ⚠️  book-last-great-war-gregory: [[book-2017-beckett-british-army-ww1]] 指向不存在的 skill
=== dup-content (2) ===
  ❌ fugue: 内容与 fugunano 完全相同

358 skills · 0 error / 12 warn / 4 info
```

## Checks & severities

| check | default severity | what it means |
|---|---|---|
| `frontmatter` | error | missing/invalid YAML, `name`≠dir, missing description |
| `dup-content` | error | identical `SKILL.md` bodies |
| `collision` | error (name) / info (suffix) | duplicate `name:` or colliding suffix |
| `desc` | warn | description quality < 60/100 |
| `dup-desc` | warn | ≥3 skills share the same description |
| `deadlink` | warn | `[[skill]]` link to a nonexistent skill |
| `stub` | warn | `SKILL.md` < 400 bytes |
| `orphan` | warn | nested sub-skills, no top-level `SKILL.md` |

## Not this tool's job

Installing, publishing, or fetching skills — use the ecosystem's marketplaces and
`/plugin` for that. `skill-librarian` only reads and reports on what's already on disk
(and, with `--index`, writes `INDEX.md`). It never deletes or rewrites your skills.

## License

MIT
