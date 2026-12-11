---
name: code-walkthrough
description: 用一个具体的业务例子，按实际执行顺序讲解选中的代码、函数或代码改动（本地 diff 或远端 commit / MR），清楚标出每一步看哪个文件的哪几行、起什么作用、接下来跳去哪个文件。当用户说“逐行讲一下这段代码”“带我读一遍这个函数 / 这个 commit”“这几行怎么执行的”“为什么这么改”“这一行删了会怎样”，或在讲解中说“继续讲下一步”时使用。需要整个 MR 的全量调用树与文件清单时用 mr-review-map。
---

# 按执行顺序讲代码

带着一组具体业务数据顺着执行顺序走，让评审人每一步都一眼看清：**当前看哪个文件的哪几行 → 这几行起什么作用 → 代入数据算出什么值 → 接下来去哪个文件**。

讲解默认只读，不修改文件；用户问“这里能不能简化”时先分析利弊，明确要求改代码时再动手。

## 1. 先确定讲解起点与范围

按用户给出的入口定位源码；涉及字段来源、默认值或后续调用时，追到实际处理它的文件与行号：

- **讲一个 commit、本地 diff 或跨函数流程（2 步及以上）**：按第 2、3 节的「路线表 + 分步卡片」版式输出；若包含多语言词条、自动生成文件等无需细看的配套改动，在开头用一句话带过，让评审人清楚全部改动范围。
- **只问某 1～3 行代码或追问单个变量**：不用列顶部路线表，直接写出 `文件：[相对路径:行号](链接)`，贴出该行代码并用同一组例子讲清计算过程即可。
- **接着说“继续讲下一步 / 继续前端”**：沿用上一轮的业务例子，从上一段结尾预告的位置接着讲。
- **只有截图或残缺片段**：就可见部分讲解，并直接说明哪些地方因没看到完整源码而只按当前片段判断。

## 2. 排版与指路规则（固定版式）

1. **顶部路线用三列小表，不用横排长箭头**
   - 涉及 2 步及以上时，开头先放一张 `步骤 | 文件位置 | 这一步做什么` 的小表格，随后用一行写出贯穿全文的**代入例子**（具体人物与业务数据）。

2. **标题只写动作，文件路径单独占下一行**
   - 步骤标题固定写 `### 第 N 步：<一句话动作结论>`，**不要把长文件路径塞进标题**。
   - 标题下方单独起一行写：`文件：[相对路径:起止行号](可点击链接)（函数或组件名）`。
   - **链接文字必须直接显示 `相对路径:起止行号`**（严禁用“页面身份判断”“分页处理”这类中文词隐藏文件名和行号）。本地代码用 `file:///绝对路径#L起-L止`；远端 commit 用该快照下的文件行号链接（如 GitLab `<repo>/-/blob/<sha>/<path>#L起-L止`、GitHub `<repo>/blob/<sha>/<path>#L起-L止`）。

3. **文字与代码块之间留足空行，改旧逻辑拆成「原来 / 现在」**
   - 新增逻辑用 1～2 行短句直接写清作用。
   - 修改旧逻辑（或回答“为什么不能删这一行”）时，不要用分号拼成长句，固定拆成两行短要点：
     - `- **原来**：……`（旧代码算出什么、哪里不符合要求）
     - `- **现在**：……`（新代码怎么算）
   - 每步贴出最关键的几行源码（连续括号或链式调用合在一起看），**代码块上下、列表上下都必须留空行**，下方用一句话写出代入例子的计算结果。

4. **步与步之间用 `---` 隔开，结尾用 `> 下一步` 明确交接**
   - 每一步末尾用单行引用块指路：`> **下一步**：把 <什么变量/结果> 传给 <哪个文件第几行> 的 <哪个函数>。`
   - 最后一步写：`> **最终结果**：<页面或接口最终呈现什么结果>。`
   - 链路很长（超过 4～5 步）时，单次先讲完前 3～4 步就停下，末尾写：`> **下一步预告**：接下来进入 <文件:行号> 的 <函数>，要继续往下讲吗？`

## 3. 标准输出示例（多文件改动）

````markdown
### 本次改动阅读路线

另有 `packages/src/locale/*` 4 个多语言文件仅新增 `"公文流转"` 词条，无需细看。核心逻辑按执行顺序共 3 步：

| 步骤 | 文件位置 | 这一步做什么 |
| --- | --- | --- |
| 1 | `apps/web/src/features/todos/pages/List/index.tsx:147-173` | 页面入口判断学校与身份，算出开关 `showDocFlow` |
| 2 | `apps/web/src/features/todos/pages/List/index.tsx:37-65` | 右侧计数固定查本人总分布，不随左侧状态变化 |
| 3 | `packages/src/features/todos/filters.ts:88-130` | 类型栏插入【公文流转】，`0` 条时也保留选项 |

**代入例子**：星海中学陈老师共有 4 条待办（2 条待处理公文、1 条已完成公文、1 条待处理问卷），在页面依次点选【待处理】和【公文流转】。

---

### 第 1 步：入口判断当前账号是否开启公文筛选

文件：[apps/web/src/features/todos/pages/List/index.tsx:147-173](https://git.example.com/campus/campus-web/-/blob/f893eb8f/apps/web/src/features/todos/pages/List/index.tsx#L147-L173)（`TodosList`）

进入页面先判断当前身份是否为“星海中学 + 教师或职工”，算出布尔开关 `showDocFlow`。其他学校或学生身份得到 `false`，后续步骤全部走原有逻辑。

```tsx
const isXinghai = useIsXinghaiSchool()
const { role } = useCurrentMember()
const showDocFlow =
  isXinghai && (role === RoleEnum.Teacher || role === RoleEnum.Staff)
```

陈老师命中条件，`showDocFlow` 为 `true`。

> **下一步**：在同文件第 `167` 行把 `showDocFlow` 传给第 `37` 行的 `useTodoCounts`，请求右侧筛选栏数量。

---

### 第 2 步：右侧计数固定查本人总分布

文件：[apps/web/src/features/todos/pages/List/index.tsx:37-65](https://git.example.com/campus/campus-web/-/blob/f893eb8f/apps/web/src/features/todos/pages/List/index.tsx#L37-L65)（`useTodoCounts`）

- **原来**：选【待处理】后，`domainCounts` 会带上 `status=pending` 重算，右侧类型【全部】会从 `4` 变 `3`。
- **现在**：开关为 `true` 时，右侧固定查全部有效状态（排除已失效），数字保持总分布不变。

```tsx
query: showDocFlow
  ? overrideTodoStatusInQuery({})
  : { ...searchQuery, status: query.status, statusIn: query.statusIn },
```

陈老师选了【待处理】，右侧仍显示：全部 `4`、公文流转 `3`、问卷 `1`。

> **下一步**：算出的 `counts` 经同文件 `useFilters`（第 `130` 行）传进 `packages/src/features/todos/filters.ts` 第 `88` 行的 `getTodoDomainFilterOptions`。

---

### 第 3 步：在类型栏插入【公文流转】，0 条时也不隐藏

文件：[packages/src/features/todos/filters.ts:88-130](https://git.example.com/campus/campus-web/-/blob/f893eb8f/packages/src/features/todos/filters.ts#L88-L130)（`getTodoDomainFilterOptions`）

开关为 `true` 时，在类型选项头部插入 `value = 'workflow_doc'` 的【公文流转】，并在末尾过滤时单独保留它，避免筛出 `0` 条时选项自己消失。

```ts
].filter(
  option =>
    option.value === XINGHAI_DOC_FLOW_DOMAIN ||
    option.count > 0 ||
    option.value === selectedDomain,
)
```

> **最终结果**：陈老师点击 `公文流转 (3)` 后，列表按 `status=pending` 与 `domain=workflow_doc` 查询，左侧显示陈老师的 2 条待处理公文。
````
