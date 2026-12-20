# 字段与规则简化案例：复用原有状态字段，只合并真正同义的时间判断

**需求背景**：教师创建公开活动时，可选择“立即开放报名、定时开放报名、暂不设置开始时间”三种方式；同时活动下可能分上午场、下午场等多个场次，单个场次可以单独暂停报名。

---

## 1. 字段简化：删掉多余的 `apply_start_mode`，复用原有 `apply_status`

第一版同时新增了报名开始方式 `apply_start_mode`、开始时间 `apply_start_at` 和接口计算字段 `current_apply_status`，导致列表筛选和统计都要适配两套状态字段。

简化后**只新增一个可空的 `apply_start_at` 时间字段**，再给原有的 `apply_status` 增加一个 `not_started` 枚举值，就能完整区分三种创建方式：

```diff
  public static string $apply_status = '!' . EventApplyStatusType::class;
- public static string $apply_start_mode = EventApplyStartModeType::class . '?';
  public static string $apply_start_at = 'timestamp?';
```

| 教师创建活动时的选择 | 写入 `apply_status` | 写入 `apply_start_at` |
| --- | --- | --- |
| 立即开放 | `applying` | 服务端保存时刻 |
| 定时开放 | `not_started` | 选定的未来时刻 |
| 暂不设置 | `not_started` | `null` |

**为什么不能连 `apply_status` 的 `not_started` 都不存、只看 `apply_start_at === null`？**
因为上线前的历史旧活动没有记录过开始时间，`apply_start_at` 也是 `null`，但它们的 `apply_status` 已经是 `applying` 或 `finished`——单靠时间为空无法区分“历史已开放老活动”和“新建暂不设置时间的活动”。

---

## 2. 规则合并边界：时间窗口可以合并，场次暂停必须分开算

“刷新活动整体状态”和“学生点击提交报名”两处都要判断当前时间有没有到开始时间、有没有过截止时间。这段时间窗口计算含义完全相同，抽成一个 `EventApplyResolver::resolveWindowStatus()` 共用即可：

```php
// 刷新活动整体状态（EventService.php）
$status = EventApplyResolver::resolveWindowStatus($event, strtotime_or_fail($now));
if ($status === null) {
    return;
}
if ($status === Event::APPLY_STATUS_APPLYING && !$event->punch_type_id && $event->isAllSessionPaused()) {
    $status = Event::APPLY_STATUS_PAUSED;
}
$event->apply_status = $status;
```

**为什么“场次暂停”不能一并抽进 `resolveWindowStatus()`？**
因为两处问的不是同一个业务问题：假设活动有上午场和下午场，现在**上午场暂停、下午场开放**——
- **活动列表整体状态**：看的是 `isAllSessionPaused()`（全部场次都停了才标为“已暂停”），此时下午还能报，列表必须继续显示“报名中”；
- **学生提交报名**：只看**学生当前选中的那个场次**有没有暂停，选上午场就必须报错拦截，选下午场则正常放行。

---

## 3. 评审同类代码时的判断要点

- **能删的字段**：列出所有真实操作写入的字段组合，只要现有字段加一个枚举就能无歧义区分所有情况（含历史空值老数据），就不要多加新字段。
- **不能硬合的判断**：看到两处代码都出现“暂停 / 禁用 / 过期”判断时，先代入一个“部分子项暂停、部分子项开放”的例子，确认两处业务含义完全相同时再合并。

## 4. 哪条报名测试值得留下？

11 月评审时，有个问题一直没法从普通日期用例看出来。开始早于截止按分钟校验，报名状态按秒判断，同一分钟内的两个时间会怎样？

用一个假设输入复查。开始时间为 10:02:05，截止时间为 10:02:55。如果允许保存到秒，10:02:30 应能报名。把起止时间都截到分钟后，两者变成了同一时刻，这条断言就能发现问题。只用相隔一天的用例看不出差异。

先查入口能否写入这两个值。管理端的时间选择精确到分钟，不能把服务层构造的输入说成老师从页面录入成功。重复的测试准备可以合并。删掉跨秒断言前，要能指出还有哪条用例能检出同一个错误。
