# 需求 12｜家长留言操作优化 — 设计方案

关联需求：[需求规格说明](./proposal.md) · 状态：待评审（基线版本：`campus-web` `ad976ad8`、`campus-api` `b10db502`）

## 1. 方案总览

**核心做法**

星海中学（学校 ID `101`）的学生与家长继续使用「工作台 → 通知」下的【收件箱】、【发件箱】及现有的收件、发件查询接口，新增按 `is_guestbook` 区分的【内容类别】筛选，并让列表与右侧筛选栏使用同一组统计条件。

有通知管理查看权限的人员从「应用中心」进入新增的只读页面【家校留言管理】，通过专用查询接口查阅授权范围内的家校留言；星海中学原有的【通知管理】保持不变，继续排除家校留言。

### 修改一览

| 需求项 / 功能模块 | 实现方式 | 后端修改（`campus-api`） | 前端修改（`campus-web`） | 数据处理 / 发布要求 |
| --- | --- | --- | --- | --- |
| **3.1 入口展示与学校身份边界** | 星海中学的学生和家长始终显示【收件箱】与【发件箱】；有通知管理查看权限的人员开放【家校留言管理】 | 接口从登录会话读取 `$me->school_id` 与当前身份，拒绝跨校与越权读取 | `Notices` 页签显示条件、应用中心入口与路由权限按学校和身份控制 | 无需修改历史数据；需在应用中心配置星海中学可见入口 |
| **3.2 收件箱与发件箱的查询和数量统计** | 允许发件箱查询家校留言；新增【内容类别】筛选，列表、分页总数与右侧筛选栏使用相同的筛选条件 | 扩展 `GetSentNotificationsApi`、`CountSentNotificationsApi` 与收件列表、计数接口对 `is_guestbook` 及发送时间的支持 | `NoticeFilters` 增加【内容类别】分组，将全部已选筛选项同步传给列表查询与 `loadCount` | 历史未设置 `is_guestbook` 的旧记录按「其他通知」兼容读取，不修改历史数据 |
| **3.3 关闭留言详情后恢复原筛选与页码** | 地址栏保留页签、筛选参数与页码；局部接管通知与【家校留言管理】详情弹窗的关闭回调，处理未读变已读后的越界页码回退 | 无（复用既有收件已读更新与只读详情返回） | 详情弹窗关闭回调局部恢复 URL 查询参数并重算越界页码，不修改全局 `ModalRoute` | 无 |
| **3.4 管理员查阅家校留言** | 新增只读页面【家校留言管理】，应用入口默认在 URL 填入近一个月发送时间，仅开放【发送人】【发送时间】筛选 | 新增家校留言管理只读列表与详情 API，校验学校 `101` + 管理查看权限 + 授权发送人范围 + `is_guestbook=true` | 新增【家校留言管理】列表页（复用工作台布局与 `DataTable`，不加载分类侧栏与发送按钮） | 后端先部署分支，前端再运行 `yarn gen:sdk` 重新生成 API 类型 |

**关键取舍**

- **保留【收件箱】和【发件箱】两个页签，不把收到和发出的记录合并到同一列表**：早期方案曾尝试合并收发记录，也尝试过拆成【学生留言】和【家长留言】两个入口。本次回到【收件箱】看收件、【发件箱】看发件、用【内容类别】区分家校留言与其他通知：既避免收发两套不同结构的数据混排分页，也让【已读/未读】【接收方式】等收件专属条件归属清晰。
- **【家校留言管理】新建专用只读接口，不改写原有的【通知管理】**：原 `QueryNotificationsApi` 对学校 `101` 固定排除了家校留言，且原详情 `GetNotificationApi` 允许发送人本人查看。拆出专用只读列表与详情接口，既能严格限制为「仅具通知管理查看权限可读」，也不会影响其他学校与星海中学原有的【通知管理】。

---

## 2. 现有运行逻辑

以下 4 条现状均按前端 `ad976ad8`、后端 `b10db502` 源码核实：

### 2.1 收件箱与发件箱读取两套不同存储，收件接口不会自动按当前身份过滤

| 页面 | 调用接口与存储服务 | 身份隔离方式与现有隐患 |
| --- | --- | --- |
| 个人【收件箱】 | `ReceivedMessagesApi`、`CountMessagesApi` → `inbox-store` | 按账号 `$me->user_id` 查询。`type=message` 时服务端**不会**自动补 `owner.id = $me->id`，漏传 `member_id` 会把同一账号下其他身份（如既是教师又是家长）的消息一并查出（[ReceivedMessagesApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/message/ReceivedMessagesApi.php#L143-L171)） |
| 个人【发件箱】、【通知管理】 | `Notifications::query()` → `notice-store` | 按当前身份 `sender.id` 和学校 `$me->school_id` 隔离（[Notifications.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/domains/notification/Notifications.php#L624-L701)） |

### 2.2 发件箱接口默认排除家校留言，导致学生和家长看不到【发件箱】页签

- **前端显隐条件**：[List/index.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/List/index.tsx#L35-L62) 先请求 `getSentNotifications({ perPage: 1 })`，只有返回记录非空或账号拥有发通知角色时，才显示【发件箱】页签。
- **后端默认过滤**：[GetSentNotificationsApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/notification/GetSentNotificationsApi.php#L107) 固定写了 `$params['is_guestbook'] = $params['is_guestbook'] ?? false`，默认排除了全部家校留言。
- **直接后果**：只发过家校留言、又没有发通知角色的学生和家长，既查不到已发留言，连【发件箱】页签也看不见。

### 2.3 右侧筛选栏数量与列表查询存在三处不一致

1. **漏传已选筛选条件**：前端 [NoticeFilters.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/List/NoticeFilters.tsx#L58-L67) 请求分组数量 `loadCount` 时只传了 `{ keyword, startAtEgt, endInElt }`，未传已读状态、通知类型等其他已选条件。
2. **发件时间字段不一致**：发件列表按发送时间 `published_at_egt/elt` 过滤，而发件计数 [CountSentNotificationsApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/notification/CountSentNotificationsApi.php#L50-L61) 只支持创建时间 `create_at_gt/lt`，且 `typehints` 未声明 `is_guestbook`。
3. **分组统计跳过历史空值**：按 `is_guestbook` 分组计数会跳过未设置该字段的旧通知，若「其他通知」只统计 `false` 会漏掉这部分历史记录。

### 2.4 直接打开详情链接再关闭弹窗，会清空列表的筛选条件和页码

- **问题代码**：共享弹窗路由 [ModalRoute.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/packages/src/route/components/ModalRoute.tsx#L93-L102) 在没有浏览历史 `state`（例如直接打开复制的详情链接）时，执行了：
  `history.replace(location.pathname, clearModalQuery(location.search))`
- **直接后果**：`react-router` v5 把第 2 个参数当成 `location.state` 而非 URL 查询串，导致地址栏上原有的筛选条件与页码丢失。

```mermaid
flowchart LR
    subgraph FE["前端 (campus-web)"]
        PersonalUI["个人通知页 (/notices/inbox & outbox)"]
        AdminUI["家校留言管理 (新增只读页)"]
    end

    subgraph API["campus-api 后端接口与权限层"]
        RecvAPI["ReceivedMessagesApi & CountMessagesApi"]
        SentAPI["GetSentNotificationsApi & CountSentNotificationsApi"]
        GuestAdminAPI["家校留言管理列表/详情 API (新增)"]
        OrigAdminAPI["QueryNotificationsApi (原通知管理，保持不变)"]
    end

    subgraph Storage["消息存储服务"]
        InboxStore[("inbox-store 消息存储: 按 user_id + owner.id")]
        NoticeStore[("notice-store 会话存储: 按 school_id + sender.id")]
    end

    PersonalUI -->|"收件查询: 请求参数传入 owner.id"| RecvAPI --> InboxStore
    PersonalUI -->|"发件查询: 传内容类别与发送时间"| SentAPI --> NoticeStore
    AdminUI -->|"学校 101 + NotificationManaged + is_guestbook=true"| GuestAdminAPI --> NoticeStore
    OrigAdminAPI -.->|"学校 101 仍固定 is_guestbook=false"| NoticeStore
```

---

## 3. 分模块详细设计

### 3.1 入口展示与学校身份边界

**设计思路**

前端负责控制入口显隐与默认打开的页签，数据权限统一由服务端把关：直接从登录会话 `Member`（`$me->school_id`、`$me->id`）与权限策略读取学校和身份，不靠浏览器 URL 参数限制数据范围（对应 [验收 A1](./proposal.md#个人收发)、[验收 A9–A10](./proposal.md#学校与权限边界)）。

| 访问页面 | 当前学校与身份/权限 | 前端展示行为 | 服务端数据边界 |
| --- | --- | --- | --- |
| 工作台 → 通知 | 星海中学（`101`）的学生或家长 | 始终显示【收件箱】和【发件箱】（无发件记录也可点开【发件箱】查看空列表）；显示【内容类别】筛选组 | 只返回当前身份（`owner.id = $me->id` 或 `sender.id = $me->id`）在本校（`$me->school_id`）的收发记录 |
| 工作台 → 通知 | 其他学校任意身份，或星海中学教师等其他身份 | 沿用现有 `showOutbox` 规则与原筛选栏，**不显示**【内容类别】 | 沿用原有默认参数（发件默认 `is_guestbook=false`），结果与修改前一致 |
| 应用中心 → 家校留言管理（含直接打开列表或详情链接） | 星海中学（`101`）且具 `PERM_CORE_NOTIFICATION_READ` | 显示应用入口，可进入列表与只读详情 | 校验学校 `101` + 管理查看权限，仅返回授权范围内的本校 `is_guestbook=true` 记录 |
| 应用中心 → 家校留言管理（含直接打开链接） | 非星海中学，或无 `PERM_CORE_NOTIFICATION_READ` | 不显示应用入口；直接打开页面或详情链接也不展示数据 | 权限校验拒绝（返回 `403`），不返回列表与正文 |
| 原【通知管理】 | 具有原页面访问权限 | 保持原样 | 星海中学（`101`）继续保留 `is_guestbook=false` 排除逻辑 |

**代码与接口修改**

1. **前端学校与角色判断**（[schools/hooks/index.ts](https://git.example.com/campus/campus-web/-/blob/ad976ad8/packages/src/features/schools/hooks/index.ts#L93-L113)）
   - 复用 `useCurrentMember()` 读取当前身份的 `role` 与 `schoolId`。
   - **注意事项**：现有 `useIsXinghaiSchool()` 在开发与 staging 环境匹配 `[901, 902]`，而后端 `QueryNotificationsApi` 只判断 `$me->school_id === 101`；联调前需统一前后端测试学校 ID 配置，避免测试环境判断不一致。
2. **前端个人通知页签显示条件**（[List/index.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/List/index.tsx#L58-L64)、[routes.ts](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/routes.ts)）
   - 当命中「星海中学 + 学生或家长」时，`showOutbox` 直接设为 `true`，不再依赖 `getSentNotifications({ perPage: 1 })` 返回非空。
   - 同一账号切换学校或切换身份后，按新身份重新计算可见入口并刷新列表。
   - **保持不变的部分**：其他学校及星海中学教师身份继续走原有的 `!!outboxNotices?.length || !!roles.length` 判断；原【通知管理】路由与 [QueryNotificationsApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/notification/QueryNotificationsApi.php#L140-L143) 中 `$me->school_id === 101` 的排除分支保持不改。

---

### 3.2 收件箱与发件箱的查询和数量统计

**设计思路**

列表记录、表头与页脚总数、右侧各筛选组数量统一传入**同一组筛选条件**由服务端查询和统计（先按全部已选条件算出匹配总数和分组数量，再按页码返回当前页数据），前端不在浏览器中做二次过滤或数量扣减（对应 [验收 A2](./proposal.md#个人收发)、[验收 A3–A5](./proposal.md#个人筛选与计数)）。

**调用流程与时序**

```mermaid
sequenceDiagram
    actor U as "星海中学学生或家长"
    participant Page as "Notices / NoticeFilters (前端)"
    participant ListAPI as "收件或发件列表 API (campus-api)"
    participant CountAPI as "收件或发件分组计数 API (campus-api)"
    participant Store as "inbox-store / notice-store"

    U->>Page: "切换页签或点击任一筛选项 (含显示 0 的选项)"
    Page->>Page: "重置页码为第 1 页；切换页签时重置【内容类别=全部】并清除另一页签专属条件"
    par 列表与侧栏并行请求同一批条件
        Page->>ListAPI: "传当前 member_id + 关键词 + 发送时间 + 内容类别 + 本页签其余已选条件 + page=1"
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

| 用户在【内容类别】选择的选项 | 查询范围与历史数据兼容规则 | 原有页面未传该参数时的默认行为 |
| --- | --- | --- |
| **全部** | 同时包含 `is_guestbook = true`、`false` 及历史未设置该字段的记录 | 收件接口原默认即包含全部；**发件接口只在传入“包含留言”参数时才返回留言**，未传该参数的原有页面仍默认 `is_guestbook = false` |
| **家校留言** | 仅匹配 `is_guestbook = true` | 不影响原有页面 |
| **其他通知** | 匹配 `is_guestbook != true`（含 `false` 与历史未设置该字段的旧记录） | 不影响原有页面 |

1. **后端发件列表与发件计数扩展**（[GetSentNotificationsApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/notification/GetSentNotificationsApi.php#L54-L110)、[CountSentNotificationsApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/notification/CountSentNotificationsApi.php#L27-L88)、[Notifications.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/domains/notification/Notifications.php#L624-L769)）
   - `GetSentNotificationsApi`：支持按【全部 / 家校留言 / 其他通知】三个选项及关键词过滤；未传新参数时维持 `$params['is_guestbook'] ?? false` 兼容原有页面。
   - `CountSentNotificationsApi`：补齐与发件列表一致的发送时间参数（`published_at_egt` / `published_at_elt`）、关键词及内容类别筛选，并在 `Notifications::countSentNotifications` 的 `typehints` 中补充对应类型声明，支持返回内容类别分组数量。
2. **后端收件列表与收件计数对齐**（[ReceivedMessagesApi.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/http/apis/message/ReceivedMessagesApi.php#L140-L171)、`CountMessagesApi.php`）
   - 补齐内容类别筛选与分组统计（确保历史未设置 `is_guestbook` 的旧通知计入「其他通知」，底层查询写法按第 6 章实测结果确定）。
   - 收件列表查询与收件计数一样绑定当前登录身份 `owner.id = $me->id`（或前端在请求参数中传入 `owner.id: memberId` 并由服务端校验归属当前账号）。
3. **前端筛选与数量请求参数同步**（[NoticeFilters.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/List/NoticeFilters.tsx#L39-L120)）
   - 星海中学的学生和家长在【收件箱】、【发件箱】均显示【内容类别】（全部 / 家校留言 / 其他通知）；切换页签时重置为【全部】，并清除另一页签的专属条件（例如切到【发件箱】时不带入 `readed`、`is_cc`）。
   - 将 `loadCount` 的触发依赖和请求参数从仅 `{ keyword, startAtEgt, endInElt }` 改为传入当前页签**全部已生效筛选条件**；显示 `0` 的选项仍可点击，同组改选直接替换本组参数并将页码重置为 `1`。
   - **注意事项**：`packages/src/generated/campus-api` 属于 `.gitignore` 忽略的自动生成目录，后端接口新增参数后须先部署后端分支，再运行 `yarn gen:sdk` 重新生成前端 SDK，不能手改 `generated` 下的文件。

---

### 3.3 关闭留言详情后恢复原筛选与页码

**设计思路**

打开详情弹窗时保留列表 URL 中的页签路径、全部筛选参数与当前页码 `page`，只附加弹窗参数；关闭弹窗时只移除弹窗参数，并根据「未读留言变为已读」后的最新匹配条数修正越界页码（对应 [验收 A6](./proposal.md#查看详情与返回)）。

**Q1 已确认规则：未读列表读完留言关闭后的返回页码对照表**

| 打开详情前的筛选条件 | 关闭详情并更新已读状态后的最新匹配结果 | 关闭后展示的列表页码 |
| --- | --- | --- |
| 未筛选【未读】（如选【全部】或【已读】），或在【发件箱】、【家校留言管理】只读查看 | 匹配总数不变 | 留在打开前的原页码 `page` |
| 收件箱已筛选【未读】 | 原页码 `page <= ceil(最新未读总数 / perPage)`（原页仍有记录） | 留在打开前的原页码 `page` |
| 收件箱已筛选【未读】 | 原页已无记录，但 `最新未读总数 > 0` | 回到最后一个有记录的页 `ceil(最新未读总数 / perPage)` |
| 收件箱已筛选【未读】 | `最新未读总数 === 0`（已无任何匹配记录） | 回到第 `1` 页展示空列表 |

**代码与接口修改**

1. **局部接管详情弹窗关闭跳转**（个人通知详情弹窗与【家校留言管理】详情弹窗的关闭回调）
   - 不依赖 `window.history.state` 是否存在，直接读取当前 `location.pathname` 与移除弹窗参数后的 `clearModalQuery(location.search)` 拼成完整地址执行路由替换，解决直接打开带参详情链接再关闭会丢失筛选条件与页码的问题。
   - **保持不变的部分**：不修改共享组件 [ModalRoute.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/packages/src/route/components/ModalRoute.tsx#L93-L103) 的全局 `goBack` 逻辑，避免影响全站其他共用该弹窗路由的业务页面。
2. **收件已读刷新与越界页码修正**
   - 【收件箱】打开留言沿用现有标记已读请求，关闭弹窗刷新列表与 `loadCount` 后，若原 `page` 大于最新 `total` 对应的最大页数，按上表将 URL 中的 `page` 修正为最后一页或第 `1` 页。
   - 【发件箱】与【家校留言管理】打开详情仅做只读展示，不触发已读状态变更。

---

### 3.4 管理员查阅家校留言

**设计思路**

在工作台主布局下新增独立的只读页面【家校留言管理】与两个专用只读接口：前端在应用中心入口链接中默认填入「当天往前一个月」的发送时间（管理员可手动清空以查询更早的历史留言）；服务端在列表和详情两个接口统一校验「星海中学 `101` + 通知管理查看权限 + 授权管理的发送人范围 + `is_guestbook = true`」（对应 [验收 A7–A8](./proposal.md#管理员查阅留言)、[验收 A10](./proposal.md#学校与权限边界)）。

**代码与接口修改**

| 接口用途 | 方法与路径（拟新增） | 关键入参 | 权限与过滤规则 | 返回与拒绝表现 |
| --- | --- | --- | --- | --- |
| **家校留言管理列表** | `GET /notification/guestbook-notifications` | `sender`（发送人姓名匹配，沿用原管理表规则）、`published_at_egt`、`published_at_elt`、分页参数 | 1. 校验 `$me->school_id === 101`；<br>2. 校验 `PERM_CORE_NOTIFICATION_READ` 并计算当前账号授权管理的本校学生/家长发送人 ID 集合（集合为空时直接返回空列表）；<br>3. 固定过滤 `is_guestbook = true` | `200` 返回当前页记录与 `paginator` 总数；无权限或非星海中学返回 `403` |
| **家校留言管理详情** | `GET /notification/guestbook-notifications/{id}` | 路径参数 `id` | 除校验学校 `101`、`is_guestbook === true` 与 `PERM_CORE_NOTIFICATION_READ` 外，**必须同时校验该条记录的 `sender.id` 属于当前管理员授权管理范围**（不开放 `NotificationOwned` 发送人本人查看分支） | `200` 返回发送人、直接接收人、发送时间与正文；超出管理范围或非家校留言记录返回 `403/404` 且不返回正文 |

1. **后端新增只读列表与详情 API**（新增于 `campus-api/src/http/apis/notification/`）
   - 复用 `Notifications::query()` 分页查询与 `GetNotificationApi` 的直接接收人格式化逻辑。
   - 列表与详情共用同一套发送人管理范围判断（按第 6 章核实后的策略实现），防止列表做了范围过滤但直接打开详情链接时漏验 `sender.id`。
2. **前端新增【家校留言管理】页面**（新增于 `apps/web/src/features/notices/pages/`，参考 [Manager/List/index.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/Manager/List/index.tsx#L56-L108)）
   - **页面布局**：沿用工作台顶部导航与当前账号左侧导航（[App/Layout/index.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/App/Layout/index.tsx)），主区域只展示面包屑、页面标题、只读 `DataTable` 与分页；**不加载**业务分类侧栏 `NoticeListSider`、正文关键词搜索框及【发送通知】按钮。
   - **默认时间与 URL 状态**：仅在「应用中心 → 家校留言管理」入口链接默认带上近一个月 `publishedAtEgt` / `publishedAtElt` 参数；进入页面后，搜索、移除表格上方标签、【清除筛选条件】、翻页、刷新与关闭详情均以当前 URL 查询参数为准，清空日期后翻页或刷新不再自动填回默认日期。
   - **筛选项与操作列**：筛选抽屉仅保留【发送人】【发送时间】两项（参考 [columns.tsx](https://git.example.com/campus/campus-web/-/blob/ad976ad8/apps/web/src/features/notices/pages/Manager/List/columns.tsx)），表格行操作仅保留【查看】。

---

<a id="change-map"></a>

### 3.5 文件与方法修改汇总

HTTP 接口新增只读路由 2 个，扩展已有列表与计数接口 4 个。表中路径分别对应 `campus-api` 与 `campus-web` 两个仓库。

| 模块 | 改动类型 | 文件 | 类、方法或字段 | 用途 |
| --- | --- | --- | --- | --- |
| 入口与身份边界 | 修改 | `campus-web/apps/web/src/features/notices/pages/List/index.tsx:35-64` | `NoticeListPage` | 星海中学学生和家长固定展示【收件箱】与【发件箱】，无发件记录也不隐藏页签。 |
| 应用目录入口 | 修改 | `campus-web/apps/web/src/features/notices/routes.ts` | `FamilyMessageManagement` 路由定义 | 注册【家校留言管理】只读路由，入口默认附加近一个月起止时间查询参数。 |
| 发件查询与计数 | 扩展已有接口 | `campus-api/src/http/apis/notification/GetSentNotificationsApi.php:54-110`、`CountSentNotificationsApi.php:27-88` | `GetSentNotificationsApi`、`CountSentNotificationsApi` | 支持按内容类别（全部 / 家校留言 / 其他通知）和发送时间过滤；省略新参数时保持排除家校留言的原默认行为。 |
| 发件领域查询 | 修改 | `campus-api/src/domains/notification/Notifications.php:624-769` | `Notifications::query`、`Notifications::countSentNotifications` | 补充 `is_guestbook` 与时间范围统计条件及类型声明，历史无标记记录归入「其他通知」。 |
| 收件查询与计数 | 扩展已有接口 | `campus-api/src/http/apis/message/ReceivedMessagesApi.php:140-171`、`CountMessagesApi.php` | `ReceivedMessagesApi`、`CountMessagesApi` | 绑定当前登录身份 `owner.id` 防多身份串数据，补齐内容类别筛选与分组统计。 |
| 前端筛选栏 | 修改 | `campus-web/apps/web/src/features/notices/pages/List/NoticeFilters.tsx:39-120` | `NoticeFilters`、`loadCount` | 增加【内容类别】分组，将当前页签全部生效筛选同步传给列表与计数请求。 |
| 详情返回定位 | 修改 | `campus-web/apps/web/src/features/notices/pages/`（个人通知与家校留言详情弹窗） | 详情弹窗 `onClose` 回调 | 移除弹窗查询参数并保留原页签、筛选与页码，按未读数变化修正越界页码；不改全局 `ModalRoute.tsx`。 |
| 管理员只读接口 | 拟新增文件 | `campus-api/src/http/apis/notification/`（拟新增列表与详情 API） | 拟新增 `GET /notification/guestbook-notifications`、`GET /notification/guestbook-notifications/{id}` | 统一校验学校 `101`、通知管理查看权限、授权发送人范围与 `is_guestbook = true`。 |
| 管理员只读页面 | 拟新增文件 | `campus-web/apps/web/src/features/notices/pages/`（拟新增 `GuestbookManagerList`） | 拟新增 `GuestbookManagerList` | 复用工作台主布局与只读 `DataTable`，仅开放【发送人】【发送时间】筛选与【查看】操作。 |
| 前端接口客户端 | 重新生成 | `campus-web/packages/src/generated/campus-api` | 生成的请求与响应类型 | 后端分支就绪后运行 `yarn gen:sdk` 重新生成，不手改生成文件。 |

---

## 4. 边界约束、历史数据与上线顺序

- **权限与多身份隔离**
  - 所有接口的 `school_id` 均从服务端登录会话 `$me->school_id` 读取，不接受客户端传参覆盖。
  - 收件列表与收件计数统一绑定当前登录身份的 `owner.id`（`$me->id`），防止同一账号兼具本校教师与家长两个身份时串看另一身份的消息。
  - 【家校留言管理】严格按通知管理授权范围过滤，同属一校或具有亲子关系不会自动扩大管理员可见范围。
- **性能与查询方式**
  - 筛选、分组统计与分页全部在服务端（`inbox-store` / `notice-store`）完成，不在浏览器端拉取全量历史记录过滤，也不在渲染表格行时逐行请求接收人详情（避免循环单查）。
  - 目前无需新增索引或缓存，联调前按第 6 章核验清空日期查询全部历史留言的分页耗时。
- **历史数据兼容（无需修补旧数据）**
  - 历史上未写入 `is_guestbook` 字段的旧通知保持原存储不变，不执行历史数据修补脚本。
  - 查询与统计层统一将 `is_guestbook = false` 与未设置该字段的旧记录合并归入「其他通知」，保证 `家校留言 + 其他通知 === 全部`。
- **构建与上线顺序**
  1. 先部署 `campus-api` 后端分支（使新增与扩展接口的 OpenAPI 定义就绪）；
  2. `campus-web` 指向后端分支运行 `yarn gen:sdk` 更新生成的 API 类型并完成联调；
  3. 正式上线时先发布 `campus-api` 再发布 `campus-web`，最后为星海中学启用应用中心【家校留言管理】入口。

---

## 5. 验证方案与验收对照

### 验收对照

| 验收项（关联 `proposal.md`） | 对应实现位置与保障方式 |
| --- | --- |
| **A1** 星海中学学生与家长始终显示【收件箱】和【发件箱】、无发件可看空列表、按当前身份隔离 | `3.1` 前端对星海中学学生/家长固定设置 `showOutbox=true`；`3.2` 收件绑定 `owner.id`、发件绑定 `sender.id` + `$me->school_id` |
| **A2** 同一条留言在发送方【发件箱】与接收方【收件箱】均可查到且内容一致 | `3.2` 发件接口支持按内容类别查询 `is_guestbook=true`，与收件读取同一会话数据源 |
| **A3–A5** 多筛选组同时生效、翻页总数不变、子项之和等于【全部】、0 条项可点击 | `3.2` `NoticeFilters` 将全部已选条件同步传给列表查询与 `loadCount`；历史无标记记录合并计入「其他通知」 |
| **A6** 关闭详情保留筛选条件，并按 Q1 规则恢复或回退页码 | `3.3` 局部关闭回调保留移除弹窗参数后的列表 URL 查询串，并在未读数减少导致页码越界时回退到末页或第 1 页 |
| **A7–A8** 【家校留言管理】为只读布局、入口预填近一月、清空日期可查历史且筛选面板与标签一致 | `3.4` 独立页面不挂载 `NoticeListSider` 与发送按钮；默认时间仅由应用入口 URL 传入，页面以 URL 参数为唯一状态源 |
| **A9–A10** 其他学校、星海中学教师身份及原【通知管理】不受影响；越权直接打开详情链接被拒绝 | `3.1` / `3.4` 原接口默认参数与 `school_id === 101` 排除逻辑保持不变；新增列表与详情接口同时校验学校、管理权限与授权发送人 |

### 研发验证计划

- **后端验证**
  1. 对修改文件执行静态类型与代码风格检查；
  2. 接口测试核对发件列表与计数在未传新参数（兼容原有默认排除留言）及传入【全部 / 家校留言 / 其他通知】（含历史无 `is_guestbook` 字段样本）时的数量一致性；
  3. 接口测试核对同一账号下「教师 + 家长」双身份的收件隔离；
  4. 接口测试核对【家校留言管理】列表与详情对受限管理员、无权限账号、非 `101` 学校账号的允许与拒绝结果。
- **前端验证**
  1. 对修改文件执行对应包 `eslint` 检查；
  2. 单元测试覆盖 Q1 未读变已读后的三种返回页码计算；
  3. 在测试环境按评审样例数据（家长收件 7/4/3、发件 3/3/0；学生收件 6/3/3、发件 4/4/0；【家校留言管理】12/3/4/16）逐项实测核对。

---

## 6. 待确认与待核实事项

对应任务清单 [T1](./tasks.md#t1-查清现有收件发件接口能筛什么以及管理员能查谁的留言)，以下 3 项须在编写业务代码前于测试环境核实：

### 影响代码结构（动手开发前须确认）

1. **`NotificationManaged` 权限策略实际覆盖的发送人角色范围**
   - **已知情况与待查点**：[NotificationManaged.php](https://git.example.com/campus/campus-api/-/blob/b10db502/src/domains/notification/policies/NotificationManaged.php#L16-L25) 注释与代码委托 `MemberScopePolicy(..., 'notification')` 计算**可管理的教师 ID 列表**（`managedMemberIds`），而家校留言的发送人是**学生与家长**。
   - **不同结果对实现的影响**：须使用管理范围受限的账号实测现有策略能否返回其管辖范围内的学生与家长 `member_id`；若 `notification` 域仅返回教师 ID，则需确定改用哪个学生/家长管理范围策略（或提交产品确认权限范围），【家校留言管理】列表与详情均依赖该策略。
2. **`inbox-store` / `notice-store` 对历史未设置 `is_guestbook` 记录的查询与分组统计支持情况**
   - **已知情况与待查点**：需使用同时包含 `is_guestbook = true`、`false` 和历史未设置该字段的同一批样本，实测收件（`inbox-store`）与发件（`notice-store`）存储层是否直接支持“字段不为 `true`（含字段不存在）”过滤，并核对收件时间边界与发件 `published_at` 在列表和计数接口中的统计结果一致。
   - **不同结果对实现的影响**：若 `inbox-store` 的 `group_by` 不统计缺少该字段的旧记录，计数接口需用匹配总数减去 `true` 的数量计算出「其他通知」条数，避免漏算历史通知。

### 影响联调或性能核验（联调前补齐）

1. **【家校留言管理】清空默认日期查询全部历史记录时的分页耗时**
   - **核验方式**：在测试环境对比带近一个月时间范围与清空时间范围时的 `notice-store` 查询耗时与分页表现，确认现有索引可支撑服务端翻页，无需额外调整存储或索引。
