<div align="center">

<img src="images/banner.svg" alt="skill-librarian — 体检并索引你本地的大型 Agent-Skills 库" width="100%" />

[![English](https://img.shields.io/badge/Language-English-555555?style=for-the-badge)](README.md) &nbsp; [![中文](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-%E4%B8%AD%E6%96%87-2ea44f?style=for-the-badge)](README.zh-CN.md)

# skill-librarian

### 体检并索引你本地的大型 Agent-Skills 库

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Format-SKILL.md-crimson?style=for-the-badge" alt="SKILL.md" />
  <img src="https://img.shields.io/badge/Standard-agentskills.io-blueviolet?style=for-the-badge" alt="agentskills.io" />
  <img src="https://img.shields.io/badge/Checks-9-purple?style=for-the-badge" alt="8 checks" />
  <a href="https://github.com/LeoLin990405/skill-librarian/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/LeoLin990405/skill-librarian/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI" /></a>
  <img src="https://img.shields.io/badge/License-MIT-yellowgreen?style=for-the-badge" alt="MIT" />
</p>

</div>

> [Agent Skills](https://agentskills.io) 生态里，帮你**装更多** skill 的工具一大堆——市场、注册表、npm 式安装器。`skill-librarian` 解决的是反过来的问题:你**已经有几百个 `SKILL.md`**,需要把它们管健康。

---

## 概览

`skill-librarian` 是一个单文件、几乎零依赖的**本地** Agent-Skills 目录 linter + 索引器。它读盘上每一个 skill,报出:重复内容、模板套话描述、命名撞车、悬空 `[[wiki]]` 链、弱描述、frontmatter 畸形、占位 stub、未并入的嵌套合集——然后重生成一份可浏览的 `INDEX.md`。目录可配(`--root`),对 Claude Code(`~/.claude/skills`)、Codex、Cursor 或任何用开放 `SKILL.md` 格式的 agent 都适用。

它**绝不删除或改写**你的 skill,只读、只报;仅在 `--index` 时写 `INDEX.md`。

```
                 ┌─────────────────────────────┐
  ~/.claude/     │        skill-librarian       │
  skills/  ──▶   │  扫描 → 9 类检查 → findings   │  ──▶  报告 / --json
  (SKILL.md ×N)  │            └─ --index ───────┼──▶   INDEX.md
                 └─────────────────────────────┘        退出码 0 / 1(CI)
```

## 1. 为什么

个人 skill 库会漂移:你从一本书炼出一个 skill、克隆一个市场、重命名一堆东西,半年后就有了字节级重复、断掉的交叉链、以及四十个描述全是同一套模板的 skill——agent 根本分不清。安装器一个都逮不到,它能。

这为什么重要,取决于标准怎么工作。按 [Agent Skills 规范](https://agentskills.io),agent 用**渐进式披露(progressive disclosure)**:在 *Discovery* 阶段**只加载每个 skill 的 `name` 和 `description`**。描述含糊或雷同,skill 就会**静默地永不激活**。`skill-librarian` 打分的正是这一层表面。

## 2. 检查项

| 检查 | 默认级别 | 含义 |
|---|---|---|
| `frontmatter` | ❌ error | YAML 缺失/非法、`name` 与目录名不符、缺 description、BOM |
| `dup-content` | ❌ error | `SKILL.md` 正文字节级相同 |
| `near-dup` | ⚠️ warn | 正文 token 相似度 ≥ 90%(模糊;阈值经校准,不误报同模板脚手架) |
| `collision` | ❌ error / ℹ️ info | `name:` 字段重复 / 名字后缀高度雷同 |
| `desc` | ⚠️ warn | description 质量 &lt; 60/100(无 "Use when…" 触发词、过短、模板套话) |
| `dup-desc` | ⚠️ warn | ≥ 3 个 skill 共用同一描述(检索噪声) |
| `deadlink` | ⚠️ warn | `[[skill]]` 链指向不存在的 skill |
| `stub` | ⚠️ warn | `SKILL.md` &lt; 400 字节(占位) |
| `orphan` | ⚠️ warn | 有嵌套子 skill 却无顶层 `SKILL.md` |

## 3. 安装

```bash
# 一个文件、一个依赖
pip install pyyaml
python skills_lint.py            # 默认体检 ~/.claude/skills

# …或装成 console 命令
pip install .
skill-librarian
```

## 4. 用法

```bash
skill-librarian                          # 对默认 root 出体检报告
skill-librarian --root ~/.codex/skills   # 体检另一个 agent 的 skills 目录
skill-librarian --index                  # (重)写 <root>/INDEX.md
skill-librarian --json                   # 机器可读 findings(stdout)
skill-librarian --only dup-content,collision   # 只跑部分检查
skill-librarian --against ~/.claude/skills     # 拿候选目录对现有库查撞名/重复
skill-librarian --quiet                  # 只出汇总 + 退出码
skill-librarian --fail-level warn        # CI:warn 也算失败
```

### 晋升门(`--against`)

`--against <库>` 把 `--root` 当作**候选包**,对现有库查撞名 + 相同/近重复内容——**在并入之前**拦下。它是给炼制管线当**晋升门**用的(比如 [grimoire](https://github.com/LeoLin990405/grimoire-skill) 的 `gate`:把一份源文档变成候选技能包):跑 `skill-librarian --root <新包> --against ~/.claude/skills`,非零退出就拒绝并入。

干净时退出码 `0`,存在 ≥ `--fail-level`(默认 `error`)的 findings 时退出 `1`——可直接挂 CI 或 pre-commit:

```yaml
# .github/workflows/skills.yml
- run: pip install pyyaml && python skills_lint.py --root skills --fail-level error
```

## 5. 示例

```text
=== collision (1) ===
  ❌ child-041-agent-llm-practice: name '…' 与 child-044-agent-llm-practice 重复
=== deadlink (2) ===
  ⚠️  book-last-great-war-gregory: [[book-2017-beckett-british-army-ww1]] → 不存在的 skill
=== dup-content (2) ===
  ❌ fugue: 正文与 fugunano 完全相同

358 skills · 0 error / 12 warn / 4 info
```

## 6. 与 Agent Skills 标准的关系

[`SKILL.md` 格式](https://agentskills.io/specification)由 [Anthropic](https://www.anthropic.com/) 创立、作为开放标准发布,现已被 [Claude Code](https://code.claude.com/docs/en/skills)、Codex、Cursor、Gemini CLI 等 [30+ agent](https://agentskills.io/clients) 采用。`skill-librarian` 校验这套格式的底线规则——一个带 `SKILL.md`(至少含 `name` + `description`)的文件夹——并在其上叠加规范隐含、但没有任何安装器强制的库健康检查。

- **Discovery 阶段质量** —— `desc` / `dup-desc` 守护决定激活与否的 name+description 表面。
- **可移植** —— `--root` 指向任意 agent 的 skills 目录;检查是格式级的,不绑厂商。
- **非破坏性** —— 只读,契合规范"skill 就是盘上文件夹"的模型。

## 7. 如何对比

已有几个优秀的单点工具——这个不是开辟品类,而是**针对"本地大库"的一体化**。

| | skill-librarian | [`skillcheck`](https://agentskills.io) | [`agent-skills-lint`](https://github.com/swarmclawai/agent-skills-lint) |
|---|---|---|---|
| description 打分 | ✅ | ✅(其专长) | — |
| 撞名检测 | ✅ | — | ✅ |
| **相同/近重复内容** | ✅(精确+模糊) | — | — |
| **悬空 `[[skill]]` 链** | ✅ | — | — |
| INDEX 生成 | ✅ | — | ✅ |
| **候选 vs 库晋升门** | ✅ `--against` | — | — |
| 装 skill | — | — | ✅ |
| 单文件、stdlib+pyyaml | ✅ | — | —(Node) |

只要 description 打分,`skillcheck` 更专;要**装** skill,用市场或 `agent-skills-lint`。`skill-librarian` 的位置是**审计你已经有的库**,带别人没有的去重和晋升门。

## 8. 它**不**负责什么

装 / 发布 / 拉取 skill —— 那些用生态的市场和各 agent 的插件管理器。`skill-librarian` 只读盘上已有的东西(以及 `--index` 时写 `INDEX.md`)。

## 9. 许可

[MIT](LICENSE) © 2026 Leo Lin
