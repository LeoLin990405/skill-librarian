---
name: another-skill
description: Validate JSON against a schema and report the first failing path. Use when checking API payloads, config files, or fixtures against a JSON Schema, or debugging "why does this JSON not validate". Triggers on "validate json", "json schema check".
---

# Another Skill

Second well-formed fixture skill. Distinct description with its own triggers so the
`dup-desc` and `collision` checks stay quiet on a clean library.

## Steps
1. Load schema.
2. Validate and report the first error path.
