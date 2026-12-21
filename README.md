# AgentSkills · 个人智能体与技能库

10 个角色负责分工，8 个技能提供具体工作方法。角色的调用名和 Codex 模型统一在[角色清单](agents/roles.toml)维护。

## 使用智能体

在新会话中向主智能体说明目标、角色和边界。下面这条消息可用于只读评审。

> 请让研发专家（`development-expert`）只读评审广州中学家校留言的实现，测试专员（`qa-specialist`）独立核对验收场景。沿用已确认方案，由主会话合并结论，不改文件。

| 角色与指令 | 调用名 | Codex 模型与推理档位 |
| --- | --- | --- |
| [研发专家](agents/development-expert.md) | `development-expert` | GPT-6.3-Astra · High |
| [研发助理](agents/development-assistant.md) | `development-assistant` | GPT-6.3-Astra · Medium |
| [测试专员](agents/qa-specialist.md) | `qa-specialist` | GPT-6.2-Sol · High |
| [需求评审专家](agents/requirement-reviewer.md) | `requirement-reviewer` | GPT-6.2-Astra · Ultra |
| [广州中学定制研发评审专家](agents/gzzx-reviewer.md) | `gzzx-reviewer` | GPT-6.2-Sol · High |
| [Multica 助手](agents/multica-assistant.md) | `multica-assistant` | GPT-6.2-Sol · Medium |
| [CI Watcher](agents/ci-watcher.md) | `ci-watcher` | GPT-6.2-Sol · Low |
| [Astra Ultra](agents/development.md) | `codex-astra-ultra` | GPT-6.3-Astra · Ultra |
| [SOL](agents/development.md) | `codex-sol` | 沿用宿主默认值 |
| [DSH](agents/development.md) | `dsh` | 沿用宿主默认值 |

后三个角色共用研发协作规则。原 SOL 角色没有固定模型。DSH 在 Codex 中只复用指令，不会启动 DeepSeek Harness。角色沿用主会话已有权限，不能代替用户授权。使用项目专属评审规则时，从提供该技能的工作区开始。

## 安装与更新

在仓库根目录使用 Python 3.11 或更高版本，无需安装依赖。可以只写所需的目标，例如 `python3 scripts/sync.py codex`。

```sh
python3 scripts/sync.py codex claude dsh
python3 scripts/sync.py --check codex claude dsh
```

| 目标 | 角色入口 | 技能入口 |
| --- | --- | --- |
| Codex 和同机使用该 Codex 配置的 T3 Code | `~/.codex/agents/*.toml` | `~/.agents/skills/` |
| Claude Code 和读取 Claude 配置的 Cursor 编辑器 | `~/.claude/agents/*.md` | `~/.claude/skills/` |
| DeepSeek Harness | `~/.dsh/skills/*.md`，以角色技能调用 | `~/.agents/skills/` |

修改角色清单、指令正文或评审偏好后，重新运行[同步脚本](scripts/sync.py)，再开新会话。脚本将本机配置生成到 `agents/.generated/`，逐个创建软链。技能目录直接链接到 `skills/`。已有同名文件或指向别处的链接会中止同步，`--check` 只读核对。不要手改生成文件或把它们提交到仓库。

脚本不会修改 Orca、Multica 的独立智能体、权限、项目绑定或自动化。停用某个角色时，仅解除上表中指向该角色生成文件的链接。移除或更名后，旧链接需要单独清理。

## 使用技能

8 个相互独立、零跨目录硬依赖的研发原子技能。既可单点唤起，也可由上层编排流程按阶段挂载到主对话或只读子智能体中组合使用：

| 阶段 | 技能 | 作用 | 推荐智能体挂载方式 |
| --- | --- | --- | --- |
| 研发前思考 | [before-coding](skills/before-coding/SKILL.md) | 用自问卡或每轮一个开放问题陪用户自己形成技术判断 | 主对话原地执行（强交互） |
| 方案评审 | [design-review](skills/design-review/SKILL.md) | 查证现有能力，用反例和盲评比较实现路线，输出四态结论契约 | **独立只读子智能体**（防候选锚定） |
| 规格编写 | [generate-specs](skills/generate-specs/SKILL.md) | 生成或修订 `proposal.md`、`design.md`（含文件与方法修改汇总）和 `tasks.md` | 主对话或文档智能体原地执行 |
| 文稿润色 | [readable-tech-review](skills/readable-tech-review/SKILL.md) | 把晦涩方案、评审正文或排障总结改写得平实易读，完整保留代码细节 | 已掌握上下文的主对话原地执行 |
| 分段实施 | [implement-in-steps](skills/implement-in-steps/SKILL.md) | 按小段实现、逐行自检旧代码并交付本地编辑器或远端 commit 评审 | 主编码智能体原地执行 |
| 简化审查 | [simplicity-review](skills/simplicity-review/SKILL.md) | 只读挑出多余封装、顺手改写的旧代码及不能删的关键保护 | **独立只读审查子智能体**（脱离编码者滤镜） |
| 代码细讲 | [code-walkthrough](skills/code-walkthrough/SKILL.md) | 代入具体业务例子，按执行顺序贴核心代码或 `diff` 分步走读 | 主对话原地执行（支持追问） |
| MR 导览 | [mr-review-map](skills/mr-review-map/SKILL.md) | 将 MR/PR 整理为端到端业务流程、调用树与 Review 导航表 | **独立只读子智能体**（防撑满主上下文） |

## 代码评审偏好

[个人代码评审偏好](instructions/code-review.md)统一维护评审顺序、授权范围和关键反例的回传要求。生成研发专家配置时，脚本会把这段规则填入 `{{code-review}}`。若需同步其他平台的独立角色，只更新对应段落，保留各平台的派工方式。

评审前确认智能体能读取 [simplicity-review](skills/simplicity-review/SKILL.md) 和项目提供的相应评审技能。仅更新本仓库不会自动更新已复制到各平台的指令。

## 复测

[评测说明](evals/README.md)介绍如何复测方案评审和规格生成。[业务双轮题](evals/business-review/README.md)用报修催办、公文流转、花名册导出等实际模块检查六个技能的判断。盲测时只给本轮材料，答完再查评分条件。
