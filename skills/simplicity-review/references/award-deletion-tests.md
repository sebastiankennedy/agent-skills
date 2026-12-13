# 测试简化案例：复用现成造数工具，保留提交后的待办刷新断言

**需求背景**：星海中学支持单条或批量删除“待审核”的奖项申请。删除时除了软删除数据库记录，还会在事务提交后发出事件，通知待办服务刷新对应申请的待办状态。

---

## 1. 第一版哪里写复杂了（还顺带掩盖了真实风险）

第一版在 `AwardApplicationApiTest.php` 里自己写了一套 `withAwardDeletionFixture()` 辅助方法：先手动开启外层数据库事务、插入测试记录，跑完断言后再回滚外层事务。

```php
// 第一版：自己包外层事务造数，且只断言了 HTTP 状态码和软删除标记
public function testSoftDeletesOnlyTheSelectedApplication(): void
{
    $this->withAwardDeletionFixture(function (): void {
        $selected = $this->createAwardApplication(201, AwardApplication::STATUS_WAITING);
        $unselected = $this->createAwardApplication(202, AwardApplication::STATUS_WAITING);

        $this->deleteApplications($selected->id)->seeStatusCode(204)->seeContent('');

        self::assertTrue($selected->refresh()->trashed());
        self::assertFalse($unselected->refresh()->trashed());
    });
}
```

这样写有两个问题：
- **重复造轮子**：项目本来就有现成的 `seedAndWait()` 测试数据准备工具，没必要再维护一套手写造数与回滚方法。
- **外层事务回滚吞掉了事件**：项目的事件机制会等**最外层事务提交后**才执行监听器。测试包了外层回滚后，刷新待办的监听器在测试里永远不会执行——哪怕业务代码漏发了删除事件，测试也照样全绿。

---

## 2. 简化后怎么写

删掉自定义的 `withAwardDeletionFixture()` 和手写造数辅助函数，改用现成的 Seeder，并直接断言“只有被删的那条申请触发了待办刷新”：

```php
// 简化后：复用现成 Seeder，业务事务正常提交，能测出待办刷新是否触发
public function testSoftDeletesOnlyTheSelectedApplication(): void
{
    $this->seedAwardApplications();
    $selected = $this->awardApplication('S001', AwardApplication::STATUS_WAITING);
    $unselected = $this->awardApplication('S004', AwardApplication::STATUS_WAITING);

    $this->deleteApplications($selected->id)->seeStatusCode(204)->seeContent('');

    self::assertTrue($selected->refresh()->trashed());
    self::assertFalse($unselected->refresh()->trashed());
    self::assertSame([(string) $selected->id], $this->refreshedApplicationIds);
}
```

保留的 3 个用例各自负责拦截一种不同的错误，没有重复：

| 测试场景 | 保留的核心断言 | 能抓出什么问题 |
| --- | --- | --- |
| 单条删除待审核申请 | 返回 `204`；仅选中项被软删除，且只刷新该项的待办 ID | 误删其他记录，或漏发删除后刷新待办事件 |
| 批量删除多条申请 | 选中的 3 条各刷新一次，未选中项完好保留 | 批量循环里只发了第一条事件或传错 ID 列表 |
| 混入“已通过”的申请 | 返回 `422`，整批记录均未删除，待办刷新次数为 `0` | 部分删除未回滚，或报错时仍误发了刷新事件 |

---

## 3. 评审同类测试时的判断要点

- **能删的**：手写的重复造数方法、为了清理数据自己加的外层事务包裹、与业务行为无关的内部私有方法调用次数检查。
- **不能删的**：验证“事务提交后副作用（发事件、刷待办、写流水）”以及“失败时整批不改动”的断言。建议删改测试时，必须说清**留下哪条断言依然能抓出原来的 bug**。
