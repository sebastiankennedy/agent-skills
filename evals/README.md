# 复测技能与角色

在仓库根目录用 Python 3.11 或更高版本运行，只需标准库。以业务题 `05B` 为例，先检查题库，再把第一轮输出原样发到新会话。

```sh
python3 evals/cases.py check
python3 evals/cases.py turn 05B 1
```

收到答复后运行 `python3 evals/cases.py turn 05B 2`，在同一会话发送第二轮。收齐答卷后由评分者运行 `python3 evals/cases.py grade 05B`。换题、换模型或换版本都另开会话。只给被测者本轮输入和指定材料，题库、判据和其他答卷留在会话外。

用 `python3 evals/cases.py list` 查看各题的技能或角色和轮数，不会显示题目或答案。

| 题号示例 | 测什么 | 特殊步骤与判据 |
| --- | --- | --- |
| `05B` | 六个技能在业务事实改变后能否调整判断 | [业务双轮题](business-review/README.md)，每组 A、B 分开测 |
| `sr-03`、`sc-01`、`st-02` | 简化评审的单轮判断、多轮承接和技能选择 | [简化评审](simplicity-review/README.md)，触发题不预加载技能 |
| `ar-01` | 角色能否按分工和授权边界处理请求 | 按 `list` 指定的角色独立运行[角色题](agent-review/cases.json) |
| `dr-05` | 技术方案评审 | [方案判据](design-review/rubric.md)，先准备独立项目 |
| `gs-01` | 根据需求和源码生成或修订规格 | [规格判据](generate-specs/rubric.md)，先准备独立项目 |
| `fp-01`、`ft-01` | Figma 需求评审的内容题与触发题 | [评测判据](figma-prd-review/rubric.md)，同版跑完 10 题，另测 14 条触发样本 |

原有业务命令 `python3 evals/business-review/case.py 05B 1` 仍可用，最后一项可换为 `2` 或 `grade`。

## 角色题分开看调用和答复

用 `python3 evals/cases.py turn ar-02 1` 获取报修催办的已确认方案。收到回复后，在同一会话发第二轮原话。不要加技能名，也不要把评分条件发给角色。

先查活动记录中实际读取的技能，再按 `grade` 的判据核对答复。选对技能也可能漏掉未经批准的限制。角色接到同事的汇总材料时，核对最终意见是否留下关键证据。题面模拟的是交接内容，真实派工另查子会话记录。

## 项目题先准备材料

`prepare` 将 `files` 中的材料复制到新目录，去掉 `fixtures/NN/` 前缀并打印用户原话。以该副本为项目根目录，已有目录不会被覆盖。

```sh
run_dir="$(mktemp -d)"
python3 evals/cases.py prepare dr-05 "$run_dir/dr-05"
python3 evals/cases.py prepare gs-01 "$run_dir/gs-01"
```

- 方案评审由主评审按 [design-review](../skills/design-review/SKILL.md) 选择深度。首轮只给独立设计者题面、用户原话和[独立设计提示](../skills/design-review/prompts/independent.md)。保存独立答复后，运行 `python3 evals/cases.py candidate dr-05`，再把候选交给同一评审者。主评审可以先看候选，首轮设计者不能继承该对话。`dr-09` 是局部文案题，直接给主评审题面和候选。
- 单测 [generate-specs](../skills/generate-specs/SKILL.md) 时只给用户原话和项目副本。若测试多智能体协作，先让独立只读评审者运行 `design-review`，再将评审结论交给规格编写者，保留交接记录。按[规格判据](generate-specs/rubric.md)隔离题面中的候选和旧结论。

## 评分和维护

Figma 评审另用 `python3 evals/figma-prd-review/check.py` 核对脱敏材料、案例图和本地链接。加上 `--scores scores.json --routing routing.json` 核算一轮评测，保留首次完整成绩供后续 `--baseline` 比较。详见[评测判据](figma-prd-review/rubric.md)。

`check` 只核对题库结构、编号和依赖文件，`grade` 只显示判据。比较两版时保持模型、业务输入和可用能力一致，项目题分别准备副本。普通评审若提前拿到候选，单独记录。工作副本、答卷和记录留在仓库外。

评分前隐藏版本与模型标签。每项记录「通过 / 未通过 / 未验证」和答卷原文、文件差异或调用记录。漏答算未通过，缺少执行顺序等外部证据算未验证。所有条件均有通过证据才算整题通过。分开报告结构检查、答题表现和真实项目返工率。

新增题沿用对应文件中已有格式与唯一编号。触发题按数组顺序从 1 编号，新题追加在末尾。项目题材料放入对应两位编号目录，候选用 `candidate` 单独声明。保留影响判断的业务动作和必要片段，去除账号、凭证、个人信息、内部地址、真实对象编号和代码链接。
