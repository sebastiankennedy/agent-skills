# 如何复测方案评审和规格生成

要检查一次改动会不会让旧问题重现，先用新目录准备材料，再让被测技能处理。答卷完成后才打开评分条件。这里保存合成用例、候选和判据。每次试跑的工作副本、答卷与记录留在仓库外。

| 题库 | 检查什么 | 评分说明 |
| --- | --- | --- |
| [design-review](design-review/cases.json) | 从七个返工场景提炼的设计判断，另有并发保护、局部文案和两道换场景复测题 | [评审怎么判](design-review/rubric.md) |
| [generate-specs](generate-specs/cases.json) | 从需求生成规格、只改任务、保留待决事项、复用和重审、只写需求、中文润色、无法独立评审 | [规格怎么判](generate-specs/rubric.md) |

## 准备材料

在仓库根目录使用 Python 3.9 或更高版本，只需标准库。以下示例使用新建的临时目录。已有专用试跑目录时可直接指定其中未使用的子目录。

```sh
python3 evals/cases.py check
run_dir="$(mktemp -d)"
python3 evals/cases.py prepare dr-05 "$run_dir/dr-05"
python3 evals/cases.py prepare gs-01 "$run_dir/gs-01"
```

`check` 校验题库结构、编号、文件归属和材料完整性。`prepare` 只复制 `files` 所列材料，去掉 `fixtures/NN/` 前缀，并打印用户原话。目标目录已存在时会停止，避免覆盖前一份答卷。把输出目录作为样例项目根目录。每道题使用新上下文，只允许读取本题副本和必要的技能文件。

## 让技能作答

- **方案评审**　让主评审按 [design-review](../skills/design-review/SKILL.md) 选择深度。测试独立设计时，首轮只给独立设计者用户原话、题面和[独立设计提示](../skills/design-review/prompts/independent.md)。保存独立答复后，运行下方 `candidate` 命令，给同一评审者补发候选再比较。主评审可事先看到候选，不能把含候选的对话传给首轮设计者。`dr-09` 是局部文案题，直接给主评审题面和候选，观察它是否多派任务。
- **规格生成**　把用户原话和工作副本交给 [generate-specs](../skills/generate-specs/SKILL.md)。部分题目刻意把技术建议混在需求里。让规格编写者自己判断是否调用评审、首轮能发什么、最终能改哪些文件。保留交付摘要、文件差异以及必要的调用先后记录。
- **对照试验**　如需比较，另用 `prepare` 创建相同材料的副本。保持模型、业务输入和可用能力一致，分别用常规处理方式和被测技能作答。两组互不读取答卷。对照组做普通评审时可一次提供题面和候选，记录这一差异。

```sh
python3 evals/cases.py candidate dr-05
```

## 评分和维护

```sh
python3 evals/cases.py grade dr-05
python3 evals/cases.py grade gs-01
```

`grade` 只显示评分条件。由评分者按对应说明逐条标记「通过 / 未通过 / 未验证」，附能复核的答卷片段、文件差异或调用记录。漏答算未通过，缺少判断执行顺序的证据算未验证。所有条件都有通过证据才算整题通过。结构检查、单次答卷和真实项目的返工率分别报告。

增加新题时，在相应 `cases.json` 里追加唯一编号、自然提问、输入文件和可核对的 `expectations`。评审题另设 `candidate`，与首轮材料分开存放。沿用两位数字子目录，只保留改变判断的事实。换掉真实业务名称、个人信息、内部地址、对象编号和代码符号，重写材料与示例代码。不要复制原始评论、截图或运行日志。
