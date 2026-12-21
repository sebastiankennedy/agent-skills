# AgentSkills · 个人智能体与技能库

**所有技能都为同一件事服务，减少维护人员、开发人员和评审人员的心智负担。**

- 维护者只改一处规则。角色说明谁负责、何时用技能，具体步骤放在对应技能里。
- 开发者沿用已确认的决定。能从代码查清的事实自己查，只把影响业务结果的取舍交给用户。
- 评审者先看结论和依据。建议删代码时说清行为是否等价，保留关键保护时给一个能证明它有用的例子。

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

**从旧版迁移时**，在仓库根目录运行 `python3 scripts/sync.py codex`，再开新会话。Codex 能列出软链里的角色，启动时却可能报 `agent type is currently not available`。脚本只把指向本库生成文件的 Codex 角色软链换成普通 TOML 文件。使用同一 Codex 配置的 T3 Code 随之生效。所有技能目录、Claude Code 和 DSH 的角色继续使用软链。

**日常更新时**，修改角色清单、指令正文或评审偏好后，重新运行[同步脚本](scripts/sync.py)并开新会话。保留 `agents/.generated/` 供脚本比对上次同步的内容。写入中断后，源文件没变就可以直接重跑。

旧角色软链与新内容不一致、普通文件被手改、缺少快照且现有内容与新版本不同，或同名入口指向别处时，脚本会在写入前停止。先核对差异，把需要保留的修改合入角色源文件。若确认只保留仓库版本，可先把冲突入口移到其他目录备份，再重新同步。

`--check` 只检查文件和软链。验证实际调用时，在新会话中点名角色，核对是否创建了对应的子会话。

脚本不会修改 Orca、Multica 的独立智能体、权限、项目绑定或自动化。角色停用或更名后，旧入口需要手动清理。Codex 对应普通 TOML 文件，Claude Code 和 DSH 对应软链。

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

[个人代码评审偏好](instructions/code-review.md)统一维护评审顺序、授权范围和关键反例的回传要求。研发专家、研发助理和三个通用研发角色共用这份规则。生成配置时，脚本会把它填入 `{{code-review}}`。若需同步其他平台的独立角色，只更新对应段落，保留各平台的派工方式。

评审前确认智能体能读取 [simplicity-review](skills/simplicity-review/SKILL.md) 和项目提供的相应评审技能。仅更新本仓库不会自动更新已复制到各平台的指令。

## 复测

```sh
python3 -m unittest discover -s tests
python3 evals/cases.py check
```

第一条在临时目录中测试同步脚本。第二条校验题库和依赖文件。要看模型是否选对技能、给出正确意见，按[评测说明](evals/README.md)单独发题并评分。用 `python3 evals/cases.py list` 选题，题目和评分条件分开发放。
