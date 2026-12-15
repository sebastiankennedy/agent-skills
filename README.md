# AgentSkills

## 从需求到实施

用 [generate-specs](skills/generate-specs/SKILL.md) 生成或修订需求、设计和任务。新增设计决定或旧依据失效时，它会先调用 [design-review](skills/design-review/SKILL.md) 检查方案。只想评审技术方案时，也可以单独使用 `design-review`。

交付中文文稿前，由 [readable-tech-review](skills/readable-tech-review/SKILL.md) 校对文字。进入实施后，[implement-in-steps](skills/implement-in-steps/SKILL.md) 沿用仍然有效的决定，暂缓依赖未决事项的任务。

## 复测

[评测说明](evals/README.md)介绍如何准备独立副本、分轮提供候选和核对结果。两套题库分别在 [design-review](evals/design-review/cases.json) 和 [generate-specs](evals/generate-specs/cases.json) 下。题库包含评分条件，盲测时只把生成的工作副本和用户问题交给被测者。
