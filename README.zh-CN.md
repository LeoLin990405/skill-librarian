<div align="center">

<img src="docs/assets/banner.svg" alt="skill-librarian banner" width="100%">

# skill-librarian

**体检并索引你本地的大型 Agent-Skills 库。**

九项检查覆盖每个 `SKILL.md` · 精确与模糊去重 · 悬空 `[[link]]` 扫描 · 候选包晋升门 · 重新生成 `INDEX.md`。

**简体中文** · [**English**](README.md)

<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3DA639?style=flat-square" alt="许可证：MIT"></a>
<a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+"></a>
<a href="docs/reference.md"><img src="https://img.shields.io/badge/checks-9-8B5CF6?style=flat-square" alt="9 项检查"></a>
<a href="tests/test_skills_lint.py"><img src="https://img.shields.io/badge/unit_tests-16-0EA5E9?style=flat-square" alt="16 个单元测试"></a>
<a href=".github/workflows/ci.yml"><img src="https://img.shields.io/badge/ci-github%20actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="CI workflow"></a>

</div>

> [!NOTE]
> **当前状态。** v0.1.0 是一个单文件 linter + 索引器：[`skills_lint.py`](skills_lint.py)，只依赖标准库与
> PyYAML。仓库里还有 16 个单元测试、两个 fixture skill，以及同时跑两者的 GitHub Actions workflow。
> 工具只读 skills 目录；唯一的写操作是 `--index` 时写到 `INDEX.md`。

## ✨ 特性

- **一次扫描九项检查。** `frontmatter`、`dup-content`、`near-dup`、`collision`、`desc`、
  `dup-desc`、`deadlink`、`stub`、`orphan`。
- **精确重复。** 空白归一化后对整文件取哈希，目录名不同也能认出字节级相同的正文。
- **近重复。** token 集合 Jaccard 相似度阈值 `0.90`，抓住改写过、哈希认不出的副本；代码注释说明该
  阈值在 358 个 skill 的库上校准过。
- **描述打分。** 按长度、触发词、模板套话、词汇特异性做 0–100 评分，低于 60 报警告。
- **悬空 skill 链。** 只检查形如 skill 名的 `[[some-skill]]` 目标，正文里的普通链接不会误报。
- **命名撞车。** `name:` 字段重复报 error；目录名后缀雷同报 info。
- **晋升门。** `--against <库>` 在并入前拦下撞名、内容完全相同与近重复的候选包。
- **默认只读。** 不修改、不删除任何 skill；唯一写入路径是 `--index`。
- **任意 skills 目录。** `--root` 可指向 Claude Code、Codex、Cursor 或任何遵循开放 `SKILL.md` 格式的
  agent 目录。
- **为 CI 设计。** 退出码跟随 `--fail-level`，`--json` 给机器读，`--quiet` 适合构建日志。

## 🧠 架构

```mermaid
flowchart LR
    subgraph lib["本地 skills 库"]
        S["root/*/SKILL.md 文件"]
        L["已有库"]
    end

    subgraph tool["skills_lint.py - 单文件"]
        Scan["扫描 + 解析 frontmatter"]
        Checks["9 项检查"]
        Gate["--against 晋升门"]
        Index["INDEX 写入器"]
    end

    subgraph out["输出"]
        Report["stdout 报告"]
        JSON["--json findings"]
        IDX["INDEX.md"]
        Code["退出码"]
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

实现就是一个模块，而且是有意为之：`main()` 解析参数并选择运行模式，`Skill` 读取单个 `SKILL.md` 并
切分 frontmatter，`run()` 执行九项检查，`run_against()` 实现晋升门，`write_index()` 生成索引，
`category_of()` 把目录前缀映射到索引分区。没有包结构、插件 API 或配置文件。规则与阈值见
[`docs/reference.md`](docs/reference.md)，详细文档（`docs/*`）当前以英文为主。

## 🚀 快速开始

**要求：** Python 3.9+。声明的唯一依赖是 PyYAML（`pyyaml>=5.1`）；未安装时会退回逐行 frontmatter
解析器。

```sh
git clone https://github.com/LeoLin990405/skill-librarian.git
cd skill-librarian

python3 skills_lint.py --root tests/fixture   # 先跑仓库自带的 fixture skill
```

装成 console 命令后指向真实库：

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install .            # 装入 PyYAML 与 skill-librarian 命令

skill-librarian                                # 体检 ~/.claude/skills
skill-librarian --root ~/.codex/skills         # 体检另一个 agent 的目录
skill-librarian --root ~/.claude/skills --index  # 体检并重写 INDEX.md
```

下面是 5 个 skill 的演示库的真实输出（v0.1.0 的提示文案是中文）：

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
> `--only` 只跑子集（`--only dup-content,collision`）；`--fail-level warn` 让 CI 对警告也判失败。
> `--json` 把 findings 对象写到 stdout，汇总行留在 stderr，所以 `skill-librarian --json > findings.json`
> 得到的是干净 JSON。

## 🗂️ 检查项

| 检查 | 默认级别 | 含义 |
|---|---|---|
| `frontmatter` | error | YAML 缺失或非法、`name` 与目录名不符、缺 description |
| `dup-content` | error | 空白归一化后 `SKILL.md` 整文件相同 |
| `near-dup` | warn | 与另一个 `SKILL.md` 的 token 相似度 ≥ 90% |
| `collision` | error / info | `name:` 字段重复 / 目录名后缀高度雷同 |
| `desc` | warn | 描述质量 < 60/100（没有 "Use when…" 触发词、过短、模板套话） |
| `dup-desc` | warn | ≥ 3 个 skill 共用同一描述（检索噪声） |
| `deadlink` | warn | `[[skill]]` 链指向不存在的 skill |
| `stub` | warn | `SKILL.md` < 400 字节（占位） |
| `orphan` | warn | 有嵌套子 skill 却无顶层 `SKILL.md` |

## 🚦 晋升门

`--against <库>` 把 `--root` 当作**候选包**与已有库比对，让新包在并入前就被拒绝：

```sh
skill-librarian --root ~/incoming/new-pack --against ~/.claude/skills
```

| 级别 | 规则 |
|---|---|
| error | 候选目录名在库中已存在 |
| error | 候选内容哈希与库中某个 skill 相同 |
| warn | 候选与库中某个 skill 相似度 ≥ 90% |

默认 `--fail-level error` 时，只有撞名和内容完全相同会以 `1` 退出；加 `--fail-level warn` 可把近重复
也拦下。该模式是为 [grimoire](https://github.com/LeoLin990405/grimoire-skill) 的 `gate` 这类技能炼制
流水线准备的。

## 📊 描述打分

`desc` 检查给每条描述按 100 分制打分，低于 60 分报警告：

| 扣分 | 条件 |
|---|---|
| −40 | 短于 60 个字符 |
| −35 | 出现模板套话（"applying concepts from this book" 等） |
| −25 | 没有触发词（`use when`、`trigger`、`触发`、`用于` 等） |
| −10 | 独立词 token 少于 55% |
| −5 | 长于 1,800 个字符 |

缺 description 记 0 分。精确匹配规则、阈值与 JSON schema 见
[`docs/reference.md`](docs/reference.md)。

> [!WARNING]
> `--index` 会原地覆盖 `<root>/INDEX.md`。生成的文件里标了"请勿手改"，每次 `--index` 都会重写，
> 手写笔记请放到别处。

## 🧩 与 Agent Skills 标准的关系

[`SKILL.md` 格式](https://agentskills.io/specification)由 [Anthropic](https://www.anthropic.com/) 创立、
作为开放标准发布，现已被 [Claude Code](https://code.claude.com/docs/en/skills)、Codex、Cursor、
Gemini CLI 等[其他客户端](https://agentskills.io/clients)使用。`skill-librarian` 校验这套格式的底线规则
——一个带 `SKILL.md`、至少含 `name` + `description` 的文件夹——再叠加规范隐含、但没有安装器会强制的
库健康检查。

- **Discovery 阶段质量。** agent 在 discovery 时只加载 `name` 与 `description`，所以 `desc` 与
  `dup-desc` 守护的正是决定 skill 能否被激活的那层表面。
- **可移植。** 检查是格式级的，不绑厂商；库由 `--root` 指定。
- **非破坏性。** 只读，契合"skill 就是盘上一个文件夹"的模型。

## 🔍 对比

下表来自项目最初的 README；其中关于其他工具的能力描述以原文为准。

| | skill-librarian | [`skillcheck`](https://agentskills.io) | [`agent-skills-lint`](https://github.com/swarmclawai/agent-skills-lint) |
|---|---|---|---|
| description 质量打分 | ✅ | ✅（其专长） | — |
| 撞名检测 | ✅ | — | ✅ |
| **相同 / 近重复内容** | ✅（精确 + 模糊） | — | — |
| **悬空 `[[skill]]` 链** | ✅ | — | — |
| INDEX 生成 | ✅ | — | ✅ |
| **候选 vs 库晋升门** | ✅ `--against` | — | — |
| 安装 skill | — | — | ✅ |
| 单文件、stdlib + pyyaml | ✅ | — | —（Node） |

## 📁 仓库结构

| 路径 | 内容 |
|---|---|
| `skills_lint.py` | 整个工具：解析、九项检查、晋升门、索引写入器、CLI |
| `tests/test_skills_lint.py` | 16 个逐检查单元测试，每个在 `tmp_path` 里建一个临时库 |
| `tests/fixture/` | 两个格式正确的 fixture skill，供 CI 审计步骤使用 |
| `docs/reference.md` | 完整规则、阈值、JSON schema、INDEX 分区 |
| `docs/assets/banner.svg` | 本 README 使用的 banner |
| `images/banner.svg` | 早期 banner 资源，原样保留 |
| `.github/workflows/ci.yml` | 单元测试 + 干净 fixture 审计与索引生成 |
| `pyproject.toml`、`uv.lock` | 包元数据、console script、锁定依赖 |

## 🛠️ 开发

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install pyyaml pytest

python3 -m pytest tests/ -q
python3 skills_lint.py --root tests/fixture --fail-level error
python3 skills_lint.py --root tests/fixture --index --quiet
```

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) 在 push 到 `main` 和 pull request 时用 Python 3.12
跑这几步。fixture 审计预期以 `0` 退出；两个 fixture skill 差异足够大，不会触发 `dup-content`、
`near-dup` 与 `dup-desc`。

## 🧭 范围与限制

- **只扫一层目录。** 发现逻辑是 `root.glob("*/SKILL.md")`；嵌套合集只会以 orphan 报出，不会逐个
  skill 体检。
- **词法相似度。** `near-dup` 用的是 token 集合 Jaccard，不是语义相似度；一段连续中文算作一个 token。
- **中文提示。** v0.1.0 的人类可读 findings 与索引标题硬编码为中文，`--json` 里的 `msg` 也是同一批
  字符串。
- **YAML 可选。** 没有 PyYAML 时，兜底解析器只保留顶层 `key: value` 行。
- **无缓存。** 每次运行都重新读取整个库；近重复比对随 skill 数量呈平方增长（靠 token 数量剪枝缓解）。
- **不提供修复。** 工具从不修改或删除 skill，也不是安装器、发布器或拉取器——那些用生态里的市场。

仓库里没有路线图文档；上面列出的是当前边界，不是承诺。

## 🤝 参与贡献

欢迎 Issue 与 PR。提交前请：

1. 跑 `python3 -m pytest tests/ -q` 与 fixture 审计
   （`python3 skills_lint.py --root tests/fixture --fail-level error`）；
2. 新增检查时补一个聚焦的单元测试——每个测试在 `tmp_path` 里自建小库；
3. 不要提交生成的 `INDEX.md`、`__pycache__/` 或报告产物；
4. 保持检查名与级别稳定，否则要同时更新两份 README 与 [`docs/reference.md`](docs/reference.md)。

如果 skill-librarian 帮你少翻了一次重复库，欢迎点个 ⭐。

## 📄 许可证与署名

MIT，见 [LICENSE](LICENSE)。Copyright © 2026 Leo Lin；`pyproject.toml` 声明同一许可证。
本仓库不包含 `NOTICE` 或第三方署名文件。

## ⭐ Star 历史

<div align="center">

<a href="https://star-history.com/#LeoLin990405/skill-librarian&Date">
  <img src="https://api.star-history.com/svg?repos=LeoLin990405/skill-librarian&type=Date" alt="Star history" width="640">
</a>

</div>
