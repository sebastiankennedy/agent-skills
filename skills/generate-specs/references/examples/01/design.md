# 需求 12｜家长留言操作优化 — 设计方案

关联需求：[需求规格说明](./proposal.md) · 状态：待评审（基线版本：`c3-frontend` `ad976ad8`、`chalk` `b10db502d`）

## 1. 方案总览

**核心做法**

针对广州中学（学校 ID `145`）学生与家长查看双向留言、管理员独立回查原文的目标，个人侧复用「工作台 → 通知」的【收件箱】与【发件箱】页面及底层收发接口，增加 `is_guestbook` 内容类别筛选并统一列表与侧栏分组的统计条件；管理侧在应用中心新增只读【家校留言管理】入口与专用查询接口，复用通知管理授权范围，保持原【通知管理】继续排除家校留言。

### 修改一览

| 需求项 / 功能模块 | 实现方式 | 后端修改（`chalk`） | 前端修改（`c3-frontend`） | 数据处理 / 发布要求 |
| --- | --- | --- | --- | --- |
| **3.1 入口展示与学校身份边界** | 广中学生/家长固定展示双页签；广中有通知管理查看权限的人员开放【家校留言管理】 | 接口层强制从登录会话读取 `$me->school_id` 与当前身份，拒绝跨校与越权读取 | `Notices` 页签显示条件、应用中心入口与路由权限按学校和身份控制 | 无需修改历史数据；需在应用中心配置广中可见入口 |
| **3.2 个人收发查询与筛选计数同源** | 允许发件箱查询家校留言；新增【内容类别】三态条件，收发列表与分组计数共用同一组筛选参数 | 扩展 `GetSentNotificationsApi`、`CountSentNotificationsApi` 与收件列表/计数对 `is_guestbook`（含未设置该字段的历史记录）及发送时间的支持 | `NoticeFilters` 增加【内容类别】分组，将全部已选筛选项同步传入列表查询与 `loadCount` | 历史未设置 `is_guestbook` 的记录按「其他通知」兼容读取，不修改历史数据 |
| **3.3 查看详情与关闭后页码恢复** | URL 保留列表页签、筛选参数与页码；局部接管通知与回查详情弹窗的关闭回调，处理未读变已读后的越界页码回退 | 无（复用既有收件已读更新与只读详情返回） | 个人通知与回查列表的详情弹窗关闭回调局部处理 URL 参数恢复与页码重算，不修改全局 `ModalRoute` | 无 |
| **3.4 管理员家校留言回查** | 新增只读管理列表与详情，应用入口默认在 URL 预填近一个月发送时间，仅开放【发送人】【发送时间】筛选 | 新增家校留言管理只读列表与详情 API，强制校验学校 `145` + `PERM_CORE_NOTIFICATION_READ` + 授权发送人范围 + `is_guestbook=true` | 新增【家校留言管理】列表页（复用工作台布局与 `DataTable`，不加载 `NoticeListSider` 与发送按钮） | 后端先部署分支，前端再运行 `yarn sdk-next` 重新生成 API 类型 |

**关键取舍**

- **分设收发页签而非合并收发列表**：11 月旧方案曾尝试合并收发记录，也尝试过拆成【学生留言】和【家长留言】两个入口（见 [最终 PRD](../PRD.md)、[原型核对记录](../交付与核对记录.md)、[历史方案](../desktop-option.md)）。本次回到【收件箱】看收件、【发件箱】看发件、用【内容类别】区分家校留言与其他通知：既避免收发两套数据结构混排分页，也让【已读/未读】【接收方式】等收件专属条件归属清晰。
- **管理侧新建专用只读接口而非改写原【通知管理】**：原 `QueryNotificationsApi` 对学校 `145` 固定排除了家校留言，且原详情 `GetNotificationApi` 允许发送人本人查看。拆出专用只读列表与详情接口，既能严格限制为「仅具管理查看权限可读」，也不会影响其他学校与广中原【通知管理】。

---

## 2. 现有运行逻辑

审阅具体修改前，需先了解从 `c3-frontend`（`ad976ad8`）与 `chalk`（`b10db502d`）核实出的 4 条系统现有逻辑：

- **现有逻辑 1：收件箱与发件箱底层分别读取两套 `pigeon` 存储接口，身份过滤参数不同**。个人【收件箱】调用 `ReceivedMessagesApi`（`/me/received-messages`）与 `CountMessagesApi`（`/me/received-messages-counts`），底层按 `$me->user_id` 查询 `pigeon` 消息记录——当 `type=message` 时服务端**不会**自动补上 `owner.id = $me->id`；若请求未传当前 `rid`（`owner.id`），同一账号同时拥有「教师 + 家长」双身份时会查出另一身份的消息（见 [ReceivedMessagesApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/message/ReceivedMessagesApi.php#L143-L171)）。而个人【发件箱】与【通知管理】底层调用 `Notifications::query()` 查询 `pigeon2` 会话记录，按 `$reflection->id`（`sender.id`）和 `$me->school_id` 隔离（见 [Notifications.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/domains/notification/Notifications.php#L624-L701)）。
- **现有逻辑 2：发件箱接口默认排除家校留言，导致学生和家长看不到【发件箱】页签**。前端 [List/index.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/List/index.tsx#L35-L62) 先请求 `getSentNotifications({ perPage: 1 })`，用 `!!outboxNotices?.length || !!roles.length` 决定是否显示【发件箱】页签；但后端 [GetSentNotificationsApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/notification/GetSentNotificationsApi.php#L107) 固定写了 `$params['is_guestbook'] = $params['is_guestbook'] ?? false`，把家校留言全部排除，导致只发过留言且无发送通知角色的学生和家长看不到【发件箱】。
- **现有逻辑 3：侧栏分组计数与列表查询在筛选参数、时间字段及空值统计上有三处不一致**。① 前端 [NoticeFilters.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/List/NoticeFilters.tsx#L58-L67) 调用 `loadCount` 时只传了 `{ keyword, startAtEgt, endInElt }`，未传其他已选分组条件；② 发件计数 [CountSentNotificationsApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/notification/CountSentNotificationsApi.php#L50-L61) 只声明了创建时间 `create_at_gt/lt` 且 `typehints` 未注册 `is_guestbook`，与发件列表使用的发送时间 `published_at_egt/elt` 不一致；③ 按 `is_guestbook` 分组计数时会跳过未设置该字段的历史通知，只统计 `false` 会漏掉旧记录。
- **现有逻辑 4：共享弹窗路由 `ModalRoute` 在直接打开详情链接时，关闭弹窗会清空列表 URL 参数**。[ModalRoute.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/packages/src/route/components/ModalRoute.tsx#L93-L102) 在没有浏览历史 `state` 时执行 `history.replace(location.pathname, clearModalQuery(location.search))`——`react-router` v5 将第 2 个参数作为 `location.state` 而非 URL 查询串，导致原本挂在地址上的筛选条件与页码丢失。

```mermaid
flowchart LR
    subgraph FE["前端 (c3-frontend)"]
        PersonalUI["个人通知页 (/notices/inbox & outbox)"]
        AdminUI["家校留言管理 (新增只读页)"]
    end

    subgraph Chalk["Chalk 后端 API 与权限层"]
        RecvAPI["ReceivedMessagesApi & CountMessagesApi"]
        SentAPI["GetSentNotificationsApi & CountSentNotificationsApi"]
        GuestAdminAPI["家校留言管理列表/详情 API (新增)"]
        OrigAdminAPI["QueryNotificationsApi (原通知管理，保持不变)"]
    end

    subgraph Storage["消息存储服务"]
        Pigeon1[("pigeon 消息存储: 按 user_id + owner.id")]
        Pigeon2[("pigeon2 会话存储: 按 school_id + sender.id")]
    end

    PersonalUI -->|"收件 + 显式传 owner.id"| RecvAPI --> Pigeon1
    PersonalUI -->|"发件 + 内容类别/发送时间"| SentAPI --> Pigeon2
    AdminUI -->|"学校 145 + NotificationManaged + is_guestbook=true"| GuestAdminAPI --> Pigeon2
    OrigAdminAPI -.->|"学校 145 仍固定 is_guestbook=false"| Pigeon2
```

---

## 3. 分模块详细设计

### 3.1 入口展示与学校身份边界

**设计思路**

前端负责控制入口显隐与默认页签展示，数据权限边界统一由服务端把关：从当前会话 `Reflection`（`$me->school_id`、`$me->id`）与权限策略直接取值，不依赖客户端 URL 参数限制查询范围（对应 [验收 A1](./proposal.md#个人收发)、[验收 A9–A10](./proposal.md#学校与权限边界)）。

| 访问入口 | 当前学校与身份/权限 | 前端展示行为 | 服务端数据边界 |
| --- | --- | --- | --- |
| 工作台 → 通知 | 广州中学（`145`）的学生或家长 | 固定展示【收件箱】和【发件箱】（无发件记录也可切到【发件箱】查看空列表）；展示【内容类别】筛选组 | 只返回当前身份（`owner.id = $me->id` 或 `sender.id = $me->id`）在本校（`$me->school_id`）的收发记录 |
| 工作台 → 通知 | 其他学校任意身份，或广中教师等非学生/家长身份 | 沿用现有 `showOutbox` 规则与原筛选栏，**不展示**【内容类别】 | 沿用既有默认参数（发件默认 `is_guestbook=false`），结果与修改前一致 |
| 应用中心 → 家校留言管理（含直接打开列表/详情链接） | 广州中学（`145`）且具 `PERM_CORE_NOTIFICATION_READ` | 显示应用入口，可进入回查表格与只读详情 | 校验学校 `145` + 管理查看权限，仅返回获准管理范围内的本校 `is_guestbook=true` 记录 |
| 应用中心 → 家校留言管理（含直接打开链接） | 非广州中学，或无 `PERM_CORE_NOTIFICATION_READ` | 隐藏应用入口；直接打开页面或详情链接不展示数据 | 鉴权直接拒绝（`403`），不返回列表与正文 |
| 原【通知管理】 | 具原页面访问权限 | 保持原样 | 广中（`145`）继续保留 `is_guestbook=false` 排除逻辑 |

**代码与接口修改**

1. **前端学校与角色判断**（[schools/hooks/index.ts](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/packages/src/features/schools/hooks/index.ts#L93-L113)）：复用 `useCurrentReflection()` 读取当前 `role` 与 `schoolId`。**注意事项**：已有 `useIsGzzx()` 在开发与 staging 环境匹配 `[625, 491, 649, 783, 589]`，而后端 `QueryNotificationsApi` 仅判断 `$me->school_id === 145`；联调前需统一测试学校配置或对齐前后端学校判断规则，避免测试环境白名单不一致。
2. **前端个人通知页签显隐**（[List/index.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/List/index.tsx#L58-L64)、[routes.ts](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/routes.ts)）：当满足「广中 + 学生或家长」时，`showOutbox` 直接设为 `true`，不再依赖 `getSentNotifications({ perPage: 1 })` 返回非空；切换学校或切换身份时按新身份重新计算入口并刷新列表。
3. **保持不变的部分**：其他学校及广中教师身份继续走原 `!!outboxNotices?.length || !!roles.length` 逻辑；原【通知管理】路由与 [QueryNotificationsApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/notification/QueryNotificationsApi.php#L140-L143) 中 `$me->school_id === 145` 的排除分支保持原样。

---

### 3.2 个人收发查询与筛选计数同源

**设计思路**

列表数据、表头/页脚总数与右侧各筛选组计数统一基于**同一组筛选条件**由服务端查询和统计（先按全部生效条件过滤计数，再按页码返回当前页数据），前端不在浏览器中做二次过滤或数量扣减（对应 [验收 A2](./proposal.md#个人收发)、[验收 A3–A5](./proposal.md#个人筛选与计数)）。

**调用流程与时序**

```mermaid
sequenceDiagram
    actor U as "广中学生或家长"
    participant Page as "Notices / NoticeFilters (前端)"
    participant ListAPI as "收件或发件列表 API (Chalk)"
    participant CountAPI as "收件或发件分组计数 API (Chalk)"
    participant Store as "pigeon / pigeon2"

    U->>Page: "切换页签或点击任一筛选项 (含显示 0 的选项)"
    Page->>Page: "重置页码为第 1 页；切换页签时重置【内容类别=全部】并清除另一页签专属条件"
    par 列表与侧栏并行请求同一批条件
        Page->>ListAPI: "传当前 rid + 关键词 + 发送时间 + 内容类别 + 本页签其余已选条件 + page=1"
        ListAPI->>Store: "限定本校当前身份过滤，返回当前页记录与匹配总数"
        Store-->>ListAPI: "items + paginator.total"
        ListAPI-->>Page: "更新列表、表头总数与分页总数"
    and
        Page->>CountAPI: "传完全相同的筛选条件 (不含分页参数) + count_fields"
        CountAPI->>Store: "对同一匹配集合按各字段分组统计 (历史未设标记计入其他通知)"
        Store-->>CountAPI: "各分组选项条数 (子项之和等于同组【全部】)"
        CountAPI-->>Page: "更新右侧各组数字与收件未读数"
    end
```

**代码与接口修改**

| 用户在【内容类别】选择 | 查询范围与历史数据兼容规则 | 原有调用方未传新参数时的默认行为 |
| --- | --- | --- |
| **全部** | 同时包含 `is_guestbook = true`、`false` 及历史未设置该字段的记录 | 收件接口原默认即包含全部；**发件接口仅在显式请求包含留言时放开**，未传该参数的旧调用方仍默认 `is_guestbook = false` |
| **家校留言** | 仅匹配 `is_guestbook = true` | 不影响旧调用方 |
| **其他通知** | 匹配 `is_guestbook != true`（含 `false` 与历史未设置该字段的记录） | 不影响旧调用方 |

1. **后端发件列表与发件计数扩展**（[GetSentNotificationsApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/notification/GetSentNotificationsApi.php#L54-L110)、[CountSentNotificationsApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/notification/CountSentNotificationsApi.php#L27-L88)、[Notifications.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/domains/notification/Notifications.php#L624-L769)）：
   - `GetSentNotificationsApi`：支持传入内容类别三态（全部 / 仅家校留言 / 仅其他通知）与关键词参数；未传新参数时维持 `$params['is_guestbook'] ?? false` 兼容原有页面。
   - `CountSentNotificationsApi`：补齐与发件列表一致的发送时间参数（`published_at_egt` / `published_at_elt`）、关键词及内容类别筛选，并在 `Notifications::countSentNotifications` 的 `typehints` 中补充对应字段声明，支持返回内容类别分组计数。
2. **后端收件列表与收件计数对齐**（[ReceivedMessagesApi.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/http/apis/message/ReceivedMessagesApi.php#L140-L171)、`CountMessagesApi.php`）：
   - 补齐内容类别筛选与分组统计（确保历史未设置 `is_guestbook` 的记录计入「其他通知」而不被 `group_by` 遗漏，底层查询写法待第 6 章核实后确定）。
   - 收件列表查询与计数一样固定绑定当前身份 `owner.id = $me->id`（或前端传 `owner.id: rid` 并由服务端校验归属当前账号）。
3. **前端筛选与计数参数同步**（[NoticeFilters.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/List/NoticeFilters.tsx#L39-L120)）：
   - 广中学生和家长在收、发页签均渲染【内容类别】（全部 / 家校留言 / 其他通知）；切换页签时重置为【全部】并移除另一页签专属参数（例如切到【发件箱】时不带入 `readed`、`is_cc`）。
   - 将 `loadCount` 的触发依赖和请求参数从仅 `{ keyword, startAtEgt, endInElt }` 改为传入当前页签**全部已生效筛选条件**；数量为 `0` 的选项保持可点击，同组改选替换本组参数并将页码重置为 `1`。
   - **注意事项**：`packages/src/sdks-next/chalk` 属于 `.gitignore` 忽略的自动生成目录，后端接口新增参数后须先部署后端分支，再运行 `yarn sdk-next` 重新生成前端 SDK，不能手改 `sdks-next` 下的文件。

---

### 3.3 查看详情与关闭后页码恢复

**设计思路**

打开详情弹窗时保留列表 URL 中的页签路径、全部筛选参数与当前页码 `page`，仅附加弹窗标识参数；关闭时只移除弹窗参数，并根据「未读变已读」后的最新匹配总数修正越界页码（对应 [验收 A6](./proposal.md#查看详情与返回)）。

**Q1 已确认规则：未读列表读完留言关闭后的返回页码判定表**

| 打开前的筛选状态 | 关闭详情并完成已读更新后的最新匹配结果 | 关闭后展示的列表页码 |
| --- | --- | --- |
| 未筛选【未读】（如选【全部】或【已读】），或在发件箱、管理页只读查看 | 匹配总数不变 | 留在打开前的原页码 `page` |
| 收件箱已筛选【未读】 | 原页码 `page <= ceil(最新未读总数 / perPage)`（原页仍有记录） | 留在打开前的原页码 `page` |
| 收件箱已筛选【未读】 | 原页已无记录，但 `最新未读总数 > 0` | 回到最后一个有记录的页 `ceil(最新未读总数 / perPage)` |
| 收件箱已筛选【未读】 | `最新未读总数 === 0`（已无任何匹配记录） | 回到第 `1` 页展示空列表 |

**代码与接口修改**

1. **局部接管详情关闭跳转**（个人通知详情弹窗与【家校留言管理】详情弹窗关闭回调）：不依赖 `window.history.state` 是否存在，直接读取当前 `location.pathname` 与移除弹窗参数后的 `clearModalQuery(location.search)` 拼成完整路径执行路由替换，修复直接打开带参数详情链接关闭后丢失筛选条件与页码的问题。
2. **收件已读刷新与越界页码修正**：收件箱打开留言沿用现有标记已读逻辑，关闭弹窗刷新列表与 `loadCount` 后，若原 `page` 大于最新 `total` 对应的最大页数，按上表将 URL 中的 `page` 修正为最后一页或第 `1` 页；发件箱与管理回查详情仅做只读展示，不修改已读状态。
3. **保持不变的部分**：不直接修改共享组件 [ModalRoute.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/packages/src/route/components/ModalRoute.tsx#L93-L103) 的默认 `goBack` 实现，避免影响其他共用该弹窗路由的业务页面。

---

### 3.4 管理员家校留言回查

**设计思路**

在工作台主布局下新增独立的只读回查页面与专用只读接口：前端在应用中心入口链接中默认填入「当天往前一个月」的发送时间（管理员可手动清空以查询更早记录）；服务端在列表与详情两个接口统一校验「广州中学 `145` + 通知管理查看权限 + 获准管理的发送人范围 + `is_guestbook = true`」（对应 [验收 A7–A8](./proposal.md#管理员回查)、[验收 A10](./proposal.md#学校与权限边界)）。

**代码与接口修改**

| 接口用途 | 方法与路径（拟新增） | 关键入参 | 权限与过滤规则 | 返回与拒绝表现 |
| --- | --- | --- | --- | --- |
| **家校留言回查列表** | `GET /notification/guestbook-notifications` | `sender`（发送人姓名匹配，沿用原管理表规则）、`published_at_egt`、`published_at_elt`、分页参数 | 1. 校验 `$me->school_id === 145`；2. 校验 `PERM_CORE_NOTIFICATION_READ` 并计算当前账号获准管理的本校学生/家长发送人 ID 集合（为空时直接返回空列表）；3. 固定过滤 `is_guestbook = true` | `200` 返回当前页记录与 `paginator` 总数；无权限或非广中返回 `403` |
| **家校留言回查详情** | `GET /notification/guestbook-notifications/{id}` | 路径参数 `id` | 除校验学校 `145`、`is_guestbook === true` 与 `PERM_CORE_NOTIFICATION_READ` 外，**必须同时校验该记录的 `sender.id` 属于当前管理员获准管理范围**（不开放 `NotificationOwned` 发送人自查分支） | `200` 返回发送人、直接接收人、发送时间与正文；超出管理范围或非留言记录返回 `403/404` 且不返回正文 |

1. **后端新增只读列表与详情 API**（新增于 `chalk/src/http/apis/notification/`，复用 `Notifications::query()` 与 `GetNotificationApi` 的接收人格式化方法）：列表与详情共用同一套发送人管理范围判断（待第 6 章核实 `NotificationManaged` 覆盖角色后确定），避免列表做了过滤但详情直连链接漏验 `sender.id`。
2. **前端新增回查列表页**（新增于 `apps/chalk/src/features/notices/pages/`，参考 [Manager/List/index.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/Manager/List/index.tsx#L56-L108)）：
   - 使用工作台顶部导航与当前账号左侧导航（[App/Layout/index.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/App/Layout/index.tsx)），主区域只保留面包屑、页面标题、只读 `DataTable` 与分页；**不加载**业务分类侧栏 `NoticeListSider`、正文关键词搜索框及【发送通知】按钮。
   - 应用中心入口链接默认带上近一个月 `publishedAtEgt` / `publishedAtElt` 参数；进入页面后所有筛选搜索、移除表格上方标签、【清除筛选条件】、翻页、刷新与关闭详情均以当前 URL 查询参数为准，清空日期后翻页或刷新不再自动填回默认日期。
   - 表格筛选面板仅保留【发送人】【发送时间】两项（参考 [columns.tsx](https://git.seiue.com/c3/c3-frontend/-/blob/ad976ad8e5c479b40de672e8a66eb2e7212f1aa3/apps/chalk/src/features/notices/pages/Manager/List/columns.tsx)），行操作仅保留【查看】。

---

## 4. 边界约束、历史数据与上线顺序

- **权限与多身份租户隔离**：所有接口的 `school_id` 均从服务端登录会话 `$me->school_id` 读取，不接受客户端传参覆盖；收件列表与计数统一限定当前登录 `Reflection` 的 `owner.id`（`$me->id`），防止同一账号兼具本校教师与家长双身份时跨身份串看消息；管理回查严格按授权范围过滤，同校或亲子关系不自动扩大管理员可见范围。
- **性能与数量限制**：筛选、分组统计与分页均在服务端（`pigeon` / `pigeon2`）完成，不在浏览器端拉取全量历史数据过滤，也不在渲染表格行时逐条请求接收人信息（避免循环单查）。目前无需新增索引或缓存，联调前按第 6 章核验清空日期查全量历史的分页耗时。
- **历史数据兼容（无需修补旧数据）**：历史上未写入 `is_guestbook` 字段的旧通知保持原存储不变，不执行历史数据修补脚本；查询与统计层统一将 `is_guestbook = false` 与未设置该字段的记录合并作为「其他通知」，保证 `家校留言 + 其他通知 === 全部`。
- **构建与上线顺序**：先部署 `chalk` 后端分支（使新增与扩展接口的 OpenAPI 定义生效）→ `c3-frontend` 指向后端分支运行 `yarn sdk-next` 更新类型并完成联调 → 正式上线时先发布 `chalk` 再发布 `c3-frontend`，最后为广州中学启用应用中心【家校留言管理】入口。

---

## 5. 验证方案与验收对照

### 验收对照

| 验收项（关联 `proposal.md`） | 对应实现位置与保障方式 |
| --- | --- |
| **A1** 广中学生/家长固定显示双页签、无发件可看空列表、按当前身份隔离 | `3.1` 前端对广中学生/家长固定设置 `showOutbox=true`；`3.2` 收件限定 `owner.id`、发件限定 `sender.id` + `$me->school_id` |
| **A2** 同一条留言在发送方【发件箱】与接收方【收件箱】均可查到且内容一致 | `3.2` 发件接口支持按内容类别查询 `is_guestbook=true`，与收件读取同一会话数据源 |
| **A3–A5** 多筛选组叠加生效、翻页总数不变、子项之和等于【全部】、0 条项可点击 | `3.2` `NoticeFilters` 将全部生效条件同步传给列表查询与 `loadCount`；历史无标记记录合并计入「其他通知」 |
| **A6** 关闭详情保留筛选条件，并按 Q1 规则恢复或回退页码 | `3.3` 局部关闭回调保留移除弹窗参数后的列表 URL 查询串，并在未读数减少导致页码越界时回退到末页或第 1 页 |
| **A7–A8** 管理回查为只读布局、入口预填近一月、清空日期可查历史且筛选面板与标签一致 | `3.4` 独立回查页不挂载 `NoticeListSider` 与发送按钮；默认时间仅由应用入口 URL 传入，页面以 URL 参数为唯一状态源 |
| **A9–A10** 其他学校、广中教师身份及原【通知管理】不受影响；越权直连详情被拒绝 | `3.1` / `3.4` 原接口默认参数与 `school_id === 145` 排除逻辑保持不变；新回查列表与详情同时校验学校、管理权限与授权发送人 |

### 研发验证计划

- **后端验证**：对修改文件执行静态分析与代码风格检查；编写接口测试覆盖 ① 发件列表与计数在未传新参数（兼容原有默认排除留言）及传入三种内容类别（含历史无 `is_guestbook` 字段样本）时的数量一致性；② 同账号双身份收件隔离；③ 管理回查列表与详情对受限管理员、无权限账号、非 `145` 学校账号的正向与拒绝场景。
- **前端验证**：对修改文件执行对应包 `eslint` 检查；单元测试覆盖 Q1 未读变已读后的三种页码回退计算；在测试环境按评审样例数据（家长收件 7/4/3、发件 3/3/0；学生收件 6/3/3、发件 4/4/0；管理回查 12/3/4/16）逐项实测核对。

---

## 6. 待确认与待核实事项

对应任务清单 [T1](./tasks.md#t1-查清现有收件发件接口能筛什么以及管理员能查谁的留言)，以下 3 项须在编写业务代码前于测试环境核实：

### 影响代码结构（动手开发前须确认）

1. **`NotificationManaged` 权限策略实际覆盖的发送人角色范围**
   - **已知情况与待查点**：[NotificationManaged.php](https://git.seiue.com/c3/chalk/-/blob/b10db502ddd72bb738a39663289e05d7450c1c5d/src/domains/notification/policies/NotificationManaged.php#L16-L25) 注释与代码委托 `ReflectionManaged2(..., 'notification')` 计算**可管理的教师 ID 列表**（`managedReflectionIds`），而家校留言的发送人是**学生与家长**。
   - **不同结果对实现的影响**：须使用管理范围受限的账号实测现有策略能否返回其管辖范围内的学生与家长 `reflection_id`；若 `notification` 域仅返回教师 ID，则需确定改用哪个学生/家长管理范围策略（或提交产品确认权限范围），回查列表与详情均依赖该策略。
2. **`pigeon` / `pigeon2` 对历史未设置 `is_guestbook` 记录的查询与分组统计支持情况**
   - **已知情况与待查点**：需使用同时包含 `is_guestbook = true`、`false` 和历史未设置该字段的同一批样本，实测收件（`pigeon`）与发件（`pigeon2`）底层是否直接支持“字段不为 `true`（含字段不存在）”过滤，并核对收件时间边界与发件 `published_at` 在列表和计数接口中的统计结果一致。
   - **不同结果对实现的影响**：若 `pigeon` 的 `group_by` 不统计缺少该字段的旧记录，计数接口需用匹配总数减去 `true` 的数量计算出「其他通知」条数，避免漏算历史通知。

### 影响联调或性能核验（联调前补齐）

1. **管理回查清空默认日期查询全部历史记录时的分页耗时**
   - **核验方式**：在测试环境对比带近一个月时间范围与清空时间范围时的 `pigeon2` 查询耗时与分页表现，确认现有索引可支撑服务端翻页，无需额外调整存储或索引。
