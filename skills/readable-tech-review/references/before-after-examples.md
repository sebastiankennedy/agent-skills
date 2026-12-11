# 完整片段改写示例（Before → After）

以下两组脱敏示例展示如何把信息密集但不好读的技术文稿，改写为分段清楚、不漏技术细节的评审方案。

---

## 示例 1：把四段挤在一起的「系统现状」改成清晰分段

### 改写前（问题：四段挤在一起、单段超过 6 行、同一段里来回对比两个页面、段内横塞 `① ② ③`）

```markdown
现有逻辑 1：收件箱与发件箱底层分别读取两套消息存储接口，身份过滤参数不同。个人【收件箱】调用 ReceivedMessagesApi（/me/received-messages）与 CountMessagesApi（/me/received-messages-counts），底层按 $me->user_id 查询 inbox-store 消息记录——当 type=message 时服务端不会自动补上 owner_id = $me->id；若请求未传当前 member_id（owner_id），同一账号同时拥有「教师 + 家长」双身份时会查出另一身份的消息（见 ReceivedMessagesApi.php）。而个人【发件箱】与【通知管理】底层调用 Notices::query() 查询 notice-store 会话记录，按 $member->id（sender_id）和 $me->school_id 隔离（见 Notices.php）。
现有逻辑 2：发件箱接口默认排除家校留言，导致学生和家长看不到【发件箱】页签。前端 List/index.tsx 先请求 getSentNotices({ perPage: 1 })，用 !!outboxNotices?.length || !!roles.length 决定是否显示【发件箱】页签；但后端 GetSentNoticesApi.php 固定写了 $params['is_guestbook'] = $params['is_guestbook'] ?? false，把家校留言全部排除，导致只发过留言且无发送通知角色的学生和家长看不到【发件箱】。
现有逻辑 3：侧栏分组计数与列表查询在筛选参数、时间字段及空值统计上有三处不一致。① 前端 NoticeFilters.tsx 调用 loadCount 时只传了 { keyword, startAtEgt, endInElt }，未传其他已选分组条件；② 发件计数 CountSentNoticesApi.php 只声明了创建时间 created_at_gt/lt 且 typehints 未注册 is_guestbook，与发件列表使用的发送时间 published_at_egt/elt 不一致；③ 按 is_guestbook 分组计数时会跳过未设置该字段的历史通知，只统计 false 会漏掉旧记录。
现有逻辑 4：共享弹窗路由 ModalRoute 在直接打开详情链接时，关闭弹窗会清空列表 URL 参数。ModalRoute.tsx 在没有浏览历史 state 时执行 history.replace(location.pathname, clearModalQuery(location.search))——react-router v5 将第 2 个参数作为 location.state 而非 URL 查询串，导致原本挂在地址上的筛选条件与页码丢失。
```

### 改写后（做法：一句话结论小标题 + 存储对比表 + 因果短要点）

```markdown
## 2. 现有运行逻辑

### 2.1 收件箱与发件箱读取两套不同存储，收件接口不会自动按当前身份过滤

| 页面 | 调用接口与存储服务 | 身份隔离方式与现有隐患 |
| --- | --- | --- |
| 个人【收件箱】 | `ReceivedMessagesApi`、`CountMessagesApi` → `inbox-store` | 按账号 `$me->user_id` 查询。`type=message` 时服务端**不会**自动补 `owner_id = $me->id`，漏传 `member_id` 会把同一账号下其他身份（如既是教师又是家长）的消息一并查出（`ReceivedMessagesApi.php:143-171`） |
| 个人【发件箱】、【通知管理】 | `Notices::query()` → `notice-store` | 按当前身份 `sender_id` 和学校 `$me->school_id` 隔离（`Notices.php:624-701`） |

### 2.2 发件箱接口默认排除家校留言，导致学生和家长看不到【发件箱】页签

- **前端显隐条件**：`List/index.tsx:35-62` 先请求 `getSentNotices({ perPage: 1 })`，只有返回记录非空或账号拥有发通知角色时，才显示【发件箱】页签。
- **后端默认过滤**：`GetSentNoticesApi.php:107` 固定写了 `$params['is_guestbook'] = $params['is_guestbook'] ?? false`，默认排除了全部家校留言。
- **直接后果**：只发过家校留言、又没有发通知角色的学生和家长，既查不到已发留言，连【发件箱】页签也看不见。

### 2.3 右侧筛选栏数量与列表查询存在三处不一致

1. **漏传已选筛选条件**：前端 `NoticeFilters.tsx:58-67` 请求分组数量 `loadCount` 时只传了 `{ keyword, startAtEgt, endInElt }`，未传已读状态、通知类型等其他已选条件。
2. **发件时间字段不一致**：发件列表按发送时间 `published_at_egt/elt` 过滤，而发件计数 `CountSentNoticesApi.php:50-61` 只支持创建时间 `created_at_gt/lt`，且 `typehints` 未声明 `is_guestbook`。
3. **分组统计跳过历史空值**：按 `is_guestbook` 分组计数会跳过未设置该字段的旧通知，若「其他通知」只统计 `false` 会漏掉这部分历史记录。

### 2.4 直接打开详情链接再关闭弹窗，会清空列表的筛选条件和页码

- **问题代码**：共享弹窗路由 `ModalRoute.tsx:93-102` 在没有浏览历史 `state`（例如直接打开复制的详情链接）时，执行了 `history.replace(location.pathname, clearModalQuery(location.search))`。
- **直接后果**：`react-router` v5 把第 2 个参数当成 `location.state` 而非 URL 查询串，导致地址栏上原有的筛选条件与页码丢失。
```

---

## 示例 2：把省略了背景的方案笔记改写为面向评审人的清晰设计

### 改写前（问题：默认读者熟知跨服务背景、取数意图藏在代码后、待确认项无轻重缓急）

```markdown
## 导出公文流转明细
新增 `src/domains/engine/export/DownloadDocFlowDetail.php` 实现 `FuncContract`：
```php
$rows = $executor->queryDataForTable($tableName, $pageParams, col('id')->in(lit($selectedIds)), ['paginated' => 0]);
$ids = array_column($rows->items(), 'id');
$documents = $executor->queryDataForModel($docModel, ['id', $titleField, 'flow', 'flow.status', 'flow.nodes', 'flow.nodes.stages'], col('id')->in(lit($ids)), ['paginated' => 0])->items();
```
第一次用 `queryDataForTable` 带上页面 filter（含 `permission_for_data_scope`）与 `TableListing` 事件，函数内不自行拼权限。第二次补齐导出字段：`queryDataForTable` 投影是页面列，导出字段不在其中。交集为空返空串。再用 `members()->queryAllWithBaseFields($schoolId, ['id_in' => $memberIds], ['index_by' => 'id'])` 批量取处理人姓名。

## 待确认项
1. 样例工作簿版式参数（颜色、列宽、行高），需可访问的样例文件。
2. 空值文案是否需要建模器可编辑。不改建模器时人工编辑列配置会丢失。
3. 公文模型的 `flow` 字段是单引用还是多引用。验收要求“同一份公文的办理中与已办结分别展示”，若 `flow` 是单引用需确认多流程来源，否则分段逻辑无法成立。
4. “有权查看明细”是否等同列表页权限；若另有明细权限，需在导出函数追加同一判定。
```

### 改写后（做法：先讲设计思路与先后查询原因，保留完整代码细节，待确认项按阻塞程度分级）

```markdown
### 3.2 导出公文流转明细（Excel）

**设计思路**

单次导出控制在 **3 次以内远程调用**，复用列表查询现成的权限规则过滤所选 ID，不手写重复的权限条件，也不按公文逐条循环查库：

1. **第 1 步（复用列表查询做权限过滤）**：调用 `QueryExecutor::queryDataForTable` 传入勾选的 `selectedIds`。该查询会自动执行列表页配置的 `permission_for_data_scope` 数据范围与 `TableListing` 事件，确保即使用户篡改参数，也只能留下本人有权查看的公文 ID。若过滤后 ID 为空，直接返回空字符串 `""`（前端自动提示“无满足条件数据”）。
2. **第 2 步（按上一步筛出的 ID 查询审批明细字段）**：`queryDataForTable` 只返回列表已配置的展示列，不含审批明细；拿到上一步过滤后的 `$ids`，再调用 `QueryExecutor::queryDataForModel` 一次性关联查询标题及 `flow.nodes.stages` 下的审批节点和处理记录。
3. **第 3 步（批量换取处理人姓名）**：收集全部 `stage.member_id`，调用一次 `members()->queryAllWithBaseFields($schoolId, ['id_in' => $memberIds], ['index_by' => 'id'])` 批量映射姓名。

**代码与接口修改**

- **新增无代码导出函数**（新增 `form-engine/src/domains/engine/export/DownloadDocFlowDetail.php`，实现 `FuncContract`）：
  - 仅负责执行上述 3 步取数、调用工作簿构建器并返回 `.xlsx` 的 Base64 字符串，不在函数类内拼装单元格样式。
  ```php
  $rows = $executor->queryDataForTable($tableName, $pageParams, col('id')->in(lit($selectedIds)), ['paginated' => 0]);
  $ids = array_column($rows->items(), 'id');
  $documents = $executor->queryDataForModel(
      $docModel,
      ['id', $titleField, 'flow', 'flow.status', 'flow.nodes', 'flow.nodes.stages'],
      col('id')->in(lit($ids)),
      ['paginated' => 0],
  )->items();
  ```

---

## 6. 待确认与待核实事项

### 影响代码结构（动手开发前须确认）

1. **一份公文如何关联多个审批流程？**
   - **已知情况与缺口**：验收要求“同一份公文的办理中与已办结流程分别展示”，说明 1 份公文可能对应多条流程；需核实公文模型的 `flow` 字段是单引用还是多引用。
   - **对实现的影响**：若 `flow` 是单引用，需查明历史发起的多条流程保存在哪张关联表，否则分表按流程分段的查询无法成立。
2. **查看流转明细的权限是否等同于列表可见权限？**
   - **对实现的影响**：当前方案直接复用列表页 `queryDataForTable` 的可见范围；若业务存在“列表可见该行公文，但无权查看其审批明细”的独立权限，需在导出函数第 1 步之后追加该权限校验。

### 影响联调或样式核对（联调前补齐）

3. **提供样例 Excel 原文件**：用于提取精确配色、列宽、行高制作 `.xlsx` 模板文件，避免在代码中硬编码视觉参数。

### 产品体验与后续范围（按需裁定）

4. **建模器列设置面板是否增加「空值文案」输入框？**
   - **建议增加**：不改建模器也能通过写入页面配置 JSON 生效（少改 1 个前端文件），但后续任何人用建模器编辑该列并保存时都会丢失 `emptyText`；补上输入框更稳妥。
```
