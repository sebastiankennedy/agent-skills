# AgentSkills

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

[个人代码评审偏好](instructions/code-review.md)统一维护何时调用评审技能、先后顺序和评审范围。使用时，把这段规则放入 Codex 的个人 `AGENTS.md` 或 Multica、Orca 中负责代码评审的智能体指令。已有同名段落时只更新该段，保留其他指令。

评审前确认智能体能读取 [simplicity-review](skills/simplicity-review/SKILL.md) 和项目提供的相应评审技能。仅更新本仓库不会自动更新已复制到各平台的指令。

## 复测

[评测说明](evals/README.md)介绍如何复测方案评审和规格生成。[业务双轮题](evals/business-review/README.md)用报修催办、公文流转、花名册导出等实际模块检查六个技能的判断。盲测时只给本轮材料，答完再查评分条件。
