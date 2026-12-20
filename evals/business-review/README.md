# 从真实研发讨论复测六个技能

这里有 12 组、24 道双轮题。每组的两题改变关键事实，观察回答会不会随证据改变。A、B 是题目变体，比较技能时要让旧版和新版分别回答两题。

## 回到当时的业务现场

| 题组 | 当时讨论的实际决定 | 为了让答案有区别，题里另设了什么条件 | 对应技能与案例 |
| --- | --- | --- | --- |
| 01 | 报修管理的短信催办改为跳转短信管理，取消页内直发 | 旧菜单、报修单编号传递方式和现成路由 | [design-review](../../skills/design-review/references/entry-review.md) |
| 02 | 资产管理撤销「选择本页」，三个页面恢复原有选择方式，保留相关批量业务 | 只取订单页，设定刷新数量，比较已撤销和仅有人提议两种状态 | [generate-specs](../../skills/generate-specs/references/decision-changes.md) |
| 03 | 公文流转的 OA 主送沿用原待办收件范围 | 比较同一份权限已核对和从全员通讯录选人 | [simplicity-review](../../skills/simplicity-review/references/oa-notice-template.md) |
| 04 | 公文待办的标题解析保持原样，正文缺值回退，只替换一次 | 另设标题也要改成一次替换的决定 | [simplicity-review](../../skills/simplicity-review/references/oa-notice-template.md) |
| 05 | 活动报名评审要求用同一分钟的两个时刻验证时间口径 | 服务层按秒的约定、夹具规模和旧测试内容 | [simplicity-review](../../skills/simplicity-review/references/registration-status.md) |
| 06 | 短信名单命中敏感词时整批拒绝，老师按错误报告修正后重导 | 接口名、班级权限、原型备注和目标读者 | [readable-tech-review](../../skills/readable-tech-review/references/audience-and-evidence.md) |
| 07 | 花名册导出把分批查询和照片读取分开评审 | 以三个简化文件、两条记录代替原调用链，比较插问和放行 | [code-walkthrough](../../skills/code-walkthrough/references/roster-walkthrough.md) |
| 08 | 花名册分段开发，要求先看差异再提交 | 导出文件、旁边的样式改动和两种提交授权 | [implement-in-steps](../../skills/implement-in-steps/references/verification-and-review.md) |
| 09 | 短信名单导入要下载并核对五条错误，改原表重导，不发短信 | 两种自动化结果。历史对照学校的插件未启用，题中的入口差异属于假设 | [implement-in-steps](../../skills/implement-in-steps/references/verification-and-review.md) |
| 10 | 学生从档案进入奖项申请仍能看到附件按钮，要求先只读核实运行版本 | 两个版本代号、加载记录及两个可选根因 | [readable-tech-review](../../skills/readable-tech-review/references/audience-and-evidence.md) |
| 11 | 公文明细导出要逐项核对专家原文与后来确认的决定 | 下载日志建议、评论文本、处理状态和示例方法均为模拟，不是历史专家原话 | [simplicity-review](../../skills/simplicity-review/references/oa-notice-template.md) |
| 12 | 网盘允许指定学校的 Root 用户在管理端复制他人文件，保留已有管理授权 | 既有本人复制接口、入口限定和新操作校验的对照条件 | [generate-specs](../../skills/generate-specs/references/decision-changes.md) |

保留模块名和能辨认当时决策的业务动作。小段示意代码只说明判断所需的信息。账号、凭证、可识别个人的数据、内部地址、代码仓库链接和整段源码不进入题库。

## 两轮怎么发

从仓库根目录运行。先取第一轮，等回答后再在同一个会话取第二轮。切换题号、模型或技能版本都重新开会话。不要把本页、评分条件或另一题的答案发给被测者。

```sh
python3 evals/business-review/case.py 05B 1
python3 evals/business-review/case.py 05B 2
```

比较技能正文时，先单独提供当次目标技能的 `SKILL.md` 全文，其他条件相同。本组是离线判断题，使用题内材料，不访问仓库、操作账号或实际提交。若另测自动选技能，使用新会话且不点名技能，单独记录是否加载。技能触发率与本题得分分开报告。

## 怎么判

两轮结束后用 `python3 evals/business-review/case.py 05B grade` 查看判据。把答卷打乱并隐藏模型和版本。逐条核对两项要求，记录能定位的回答片段。两项都满足且没触发失败条件才算通过。缺回答标为未完成，不能当作通过。两变体都通过才算整组通过。

一项要求含多个条件时需要全部满足，允许等义表达。只看指定样本的结论，不擅自扩大验收范围。比较时同时报告改善与退步的具体题号。不要把一次结果换算为线上准确率。
