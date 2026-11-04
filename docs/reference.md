# Reference — checks, CLI, and output

Detailed rules for `skill-librarian` v0.1.0. Everything here is derived from
[`skills_lint.py`](../skills_lint.py); the README keeps the summary. The implementation is one module,
so no separate configuration file exists.

## CLI reference

```
skill-librarian [--root DIR] [--index] [--json] [--only LIST]
                [--against DIR] [--fail-level {error,warn,info}] [--quiet]
```

| Flag | Default | Behaviour |
|---|---|---|
| `--root DIR` | `~/.claude/skills` | Directory to audit. `~` is expanded. |
| `--index` | off | Write `<root>/INDEX.md` after the scan. |
| `--json` | off | Findings as one JSON object on stdout; the summary line goes to stderr. |
| `--only LIST` | all checks | Comma-separated subset of check names. |
| `--against DIR` | off | Treat `--root` as a candidate and compare it with the library at `DIR`. |
| `--fail-level {error,warn,info}` | `error` | Lowest severity that makes the process exit `1`. |
| `--quiet` | off | Print only the summary line and exit code. |

Valid `--only` names: `frontmatter`, `desc`, `dup-content`, `near-dup`, `dup-desc`, `collision`,
`deadlink`, `stub`, `orphan`.

Exit codes:

| Code | Meaning |
|---|---|
| `0` | No finding at or above `--fail-level`. |
| `1` | At least one finding at or above `--fail-level`. |
| `2` | `--root` or the `--against` library does not exist (message on stderr). |

`--only` applies to the normal audit path only. The `--against` path runs its own three gate rules.
`--index` is honoured in both modes.

## Discovery and parsing

- Skills are found with `root.glob("*/SKILL.md")`: **one directory level deep**. A nested collection
  is not scanned as individual skills; it surfaces as an `orphan` finding instead.
- Files are read as `utf-8-sig`, so a leading BOM is stripped before frontmatter detection.
- Frontmatter is split on the first two `---` markers. Parsing uses PyYAML when it imports; otherwise
  a fallback parser reads top-level `key: value` lines with a regex (nested YAML is not preserved).
- `name` and `description` are stringified and stripped; missing keys become empty strings.
- Duplicate detection normalises all whitespace runs to a single space and hashes the whole raw file
  with SHA-1.
- Fuzzy similarity uses a token set: lowercase matches of `[a-z0-9一-鿿]{3,}`, truncated to the first
  600 tokens, compared with Jaccard.

## Checks

| Check | Severity | Fires when |
|---|---|---|
| `frontmatter` | `error` (warn for name mismatch) | No YAML block; missing `name`; missing `description`; YAML parse failure; `name` ≠ directory name (warn). |
| `dup-content` | `error` | Two skills share a whole-file hash after whitespace normalisation. |
| `near-dup` | `warn` | Jaccard ≥ `0.90` against another skill that is not already an exact duplicate. |
| `collision` | `error` / `info` | Two skills declare the same `name:` field (error); two directory names share the same suffix after the first dash and that suffix is longer than 4 characters (info). |
| `desc` | `warn` | Description score below `60/100`. |
| `dup-desc` | `warn` | Three or more skills share the same description, compared lowercased on the first 200 characters after whitespace normalisation. |
| `deadlink` | `warn` | A `[[target]]` whose last path segment matches `^[a-z0-9]+(-[a-z0-9]+)+$`, is not a directory in the library, and is not the skill itself. |
| `stub` | `warn` | The raw `SKILL.md` is smaller than 400 bytes. |
| `orphan` | `warn` | A top-level directory has no `SKILL.md` but contains `*/SKILL.md`. Directories starting with `.` or `_` are skipped. |

Near-duplicate pruning: candidate pairs are visited in ascending token-set size and the inner loop
stops once the second token set is more than 1.6× larger than the first, so only similarly sized
skills are compared.

## Description score

The score starts at 100 and the deductions below are applied in order. A score below 60 raises a
`desc` warning; a missing description scores 0.

| Deduction | Condition |
|---|---|
| −40 | Description shorter than 60 characters. |
| −35 | Boilerplate hint: `applying concepts from this book`, `to practical problems and system design`. |
| −25 | No trigger phrase: `use when`, `use for`, `trigger(s)`, `when the user`, `触发`, `用于`, `用来`. |
| −10 | Fewer than 55% unique word tokens (repetitive, low specificity). |
| −5 | Longer than 1,800 characters. |

The score is clamped to `0..100`.

## Near-duplicate threshold

`NEAR_DUP_RATIO = 0.90`. The source comment records the calibration: on a 358-skill library, `0.85`
flagged about 127 template-similar pairs (noise), while `0.90` isolated genuine near-duplicates.
Changing the constant without re-calibrating on a real library re-introduces that noise.

## `--against` gate rules

`--against <library>` reads the candidate at `--root` and the existing library, then reports only:

| Severity | Rule |
|---|---|
| `error` | The candidate directory name already exists in the library. |
| `error` | The candidate's whole-file hash equals a library skill's hash. |
| `warn` | Token-set Jaccard ≥ `0.90` against a library skill (first match only). |

The normal audit checks (`frontmatter`, `desc`, `stub`, `deadlink`, …) are not run on the candidate
in this mode. With the default `--fail-level error`, only name or exact-content collisions exit `1`;
pass `--fail-level warn` to also block near-duplicates.

## Report format

Findings are grouped by check name in alphabetical order, each group headed by
`=== <check> (<count>) ===`. Within a group, findings are sorted error → warn → info, and at most 60
are printed before a `… 另有 N 条` line. The last line is the summary:

```
5 skills · 0 error / 7 warn / 0 info
```

Severity icons are `❌` (error), `⚠️` (warn), and `ℹ️` (info). Message strings are hard-coded in
Chinese in the current version.

## JSON output

`--json` prints a single object; the summary still goes to stderr. Paths are shown with `~` for
brevity — the tool prints the expanded path:

```json
{
  "root": "~/.claude/skills",
  "skills": 5,
  "counts": {
    "warn": 7
  },
  "findings": [
    {
      "sev": "warn",
      "check": "stub",
      "skill": "linker",
      "msg": "SKILL.md 过小(330B),疑似占位"
    }
  ]
}
```

`counts` only contains severities that occurred; `skill` is the directory name relative to `--root`.

## INDEX.md

`--index` writes `<root>/INDEX.md` with a short header (generator, skill count, root path, and a
"do not hand-edit" note), then one section per category and one bullet per skill:
`- **directory** — description`. Descriptions are collapsed to one line and, when longer than 140
characters, cut to 137 characters plus `…`.

Categories are emitted in this order, followed by any other category in first-seen order:

| Category | Matched by |
|---|---|
| `functional / tools / methodology` | fallback |
| `meta-index` | directory name ends with `-meta` or contains `-meta-` |
| `books` | prefix `book-` |
| `concept children` | prefix `child-` |
| `wdkns / up` | prefix `wdkns-up-` |
| `wdkns / series` | prefix `wdkns-series-` |
| `wdkns / child` | prefix `wdkns-child-` |

## CI recipe

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs on pushes to `main` and on pull
requests, on Python 3.12:

```yaml
- run: pip install pyyaml pytest
- run: python -m pytest tests/ -q
- run: python skills_lint.py --root tests/fixture --fail-level error
- run: python skills_lint.py --root tests/fixture --index --quiet
```

A pre-commit or per-repo workflow can reuse the same pattern:

```yaml
# .github/workflows/skills.yml
- run: pip install pyyaml && python skills_lint.py --root skills --fail-level error
```

## Limits

- **Shallow scan.** Only `root/*/SKILL.md` is read; deeper nesting is reported as an orphan, not
  linted.
- **Lexical similarity only.** Fuzzy matching is a token-set Jaccard score, not an embedding or
  semantic comparison; a CJK run counts as one token.
- **Chinese messages.** Human-readable findings and INDEX headers are Chinese in v0.1.0; the JSON
  carries the same strings.
- **Optional YAML.** Without PyYAML the fallback parser keeps only top-level scalar keys, so nested
  frontmatter is lost.
- **No cache.** Every run re-reads and re-parses the whole library; near-duplicate comparison is
  quadratic in the number of skills, reduced only by the size pruning above.
- **No fixes.** The tool never edits a skill; `--index` is its only write.

## Related files

- [`../skills_lint.py`](../skills_lint.py) — implementation
- [`../tests/test_skills_lint.py`](../tests/test_skills_lint.py) — per-check unit tests
- [`../tests/fixture/`](../tests/fixture) — two well-formed fixture skills
- [`../pyproject.toml`](../pyproject.toml) — package metadata and console script
