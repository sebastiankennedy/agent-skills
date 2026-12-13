# 事务与锁区分案例：去掉底层已有的重复外层事务，保留防并发覆盖的群组锁

**需求背景**：用户点击邀请链接加入群组。代码需要先读取现有群成员名单，不在群内时把当前用户追加进去并保存。第一版同时包了分布式锁 `run_with_lock` 和外层数据库事务 `DB::transaction`。

---

## 1. 简化前后代码对比（只删外层事务，不动外层锁）

```diff
  run_with_lock(function () use ($schoolId, $groupId, $me): void {
-     DB::transaction(function () use ($schoolId, $groupId, $me): void {
          $this->loadOrFail($groupId, ['within' => $schoolId]);
          $group = groups()->loadOrFail($groupId, ['within' => $schoolId]);
          $members = $group->members()->get();
          if ($members->contains('member_id', $me->id)) {
              return;
          }
          // 组装追加当前用户后的成员数组，调用 groups()->update(..., ['lock_needed' => false])
-     });
  }, 'custom_group.invite', [$groupId]);
```

顺着 `groups()->update()` 往下追到底层保存方法 `GroupService::persist()` 可以看到，系统在真正落库时本来就已经包了事务：

```php
public function persist(Group $group)
{
    $group->validate();

    return DB::transaction(function () use ($group) {
        $isNew = !$group->exists;
        $group->save();
        $group->saveMembers($isNew);
    });
}
```

---

## 2. 为什么外层事务能删，群组锁不能跟着删

| 代码处理 | 评审结论 | 直白原因 |
| --- | --- | --- |
| `acceptInvitation()` 里的外层事务 | **可删** | 前半段全部是只读查询与判断，唯一一次写库已经在 `persist()` 的内部事务里完成，外层再包一层事务没有任何额外作用 |
| 外层的群组锁 `run_with_lock` | **不能删** | `persist()` 是按传入的整份成员名单更新；如果去掉外层锁，甲和乙同时点链接会读到同一份旧名单，后保存的人会把前一个人覆盖掉 |
| 已是成员时直接 `return` | **不能删** | 用户重复点开邀请链接时直接跳过，避免重复写入或冲掉该成员原有的群内角色 |
| 邀请链接签名与 `within => $schoolId` 校验 | **不能删** | 数据库事务管不了跨校越权和伪造链接 |

---

## 3. 评审嵌套事务时的判断要点

看到两层 `transaction()` 时，**先查清外层函数里到底有几次数据库写入**：只有确认外层除了调那个自带事务的底层方法外没有写任何其他表，外层事务才能删；如果外层还顺带写了第二张流水表且要求同生共死，外层事务就必须留着。
