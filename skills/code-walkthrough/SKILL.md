---
name: code-walkthrough
description: 用一个具体的业务例子，按实际执行顺序讲解选中的代码、函数或代码改动（本地 diff 或远端 commit / MR），每一步直接贴出核心代码或精简 diff，清楚标明看哪个文件的哪几行、起什么作用、接下来去哪个文件，无需来回切换窗口即可完成评审。当用户说“逐行讲一下这段代码”“带我读一遍这个函数 / 这个 commit”“这几行怎么执行的”“为什么这么改”“这一行删了会怎样”，或在讲解中说“继续讲下一步”时使用。需要整个 MR 的全量调用树与文件清单时用 mr-review-map。
---

# 按执行顺序讲代码

带着一组具体业务数据顺着执行顺序走，**每一步直接在对话里贴出对应的关键代码或精简 `diff`**，让评审人不用频繁切去编辑器窗口，就能在对话里一眼看清：**哪个文件的哪几行 → 原来怎样、现在怎样 → 实际代码长什么样 → 代入数据算出什么 → 下一步去哪个文件**。

讲解默认只读，不修改文件；用户问“这里能不能简化”时先分析利弊，明确要求改代码时再动手。

**用户指定的顺序和停顿优先。** 约定一次一个文件，就只讲当前文件，省去跨文件路线表、合并讲解和默认分批。插问留在当前文件，答完停下。明确说可以继续后，再带着同一组数据进入下一个文件。见[花名册导出走读](references/roster-walkthrough.md)。

只有粘贴的片段或示例代码时，用题面提供的文件名和行号定位。没有核实文件存在就不生成链接，不把示例路径拼到本机工作目录。

> **智能体分工**：由直接面向用户的**主对话原地执行**（方便用户随时插问“为什么这么改”“这一行删了会怎样”或“继续讲下一步”，并沿用同一组代入数据连续作答）。

## 1. 先排好讲解顺序（核心定义优先，合并重复接入）

按用户给出的入口定位源码；涉及字段来源、默认值或后续调用时，追到实际处理它的文件与行号：

- **被多处调用的新函数或公共钩子，先讲定义再讲调用方**：如果本次新增或修改了一个核心判断函数、公共 Hook，再在多处页面接入它，**先把核心函数和公共 Hook 的逻辑讲透**，不要把核心定义埋在第 3、4 步才出现。
- **3 处及以上的同类薄接入点合并为一步**：当多个文件都只是做同一件事（例如 4～5 个入口都只是 `+3 ~ +4` 行传入同一个筛选函数）时，不要拆成 5 大段重复念一遍；合并在同一步里，按子项分别列出各自的 `[相对路径:起止行号](链接)`、一句话差异说明和那 2～4 行关键调用代码。
- **交代无需细看的配套文件**：若包含多语言词条、自动生成文件等配套改动，在开头用一句话带过，让评审人清楚全部改动文件都已覆盖。
- **只问某 1～3 行代码或追问单个变量**：不用列顶部路线表，直接写出 `文件：[相对路径:行号](链接)`，贴出该行代码并用同一组例子讲清计算过程即可。

## 2. 排版、贴代码与指路规则（固定版式）

1. **顶部路线用三列小表，不用横排长箭头**
   - 涉及 2 步及以上时，开头先放一张 `步骤 | 文件位置 | 这一步做什么` 的小表格，随后用一行写出贯穿全文的**代入例子**（具体人物与业务数据）。

2. **标题只写动作，文件路径单独占标题正下方一行（严禁放段末）**
   - 步骤标题固定写 `### 第 N 步：<一句话动作结论>`，**不要把长文件路径塞进标题**。
   - 标题正下方单独起一行写：`文件：[相对路径:起止行号](可点击链接)（函数或组件名）`。
   - **链接显示文字必须直接写 `相对路径:起止行号`**——**严禁把链接放在段落末尾**，也**严禁写成 `[打开 xxx 第 N 行]` 或 `[页面身份判断]`**。链接目标使用当前客户端可点击的格式（本地为 `file:///绝对路径#L起-L止` 或宿主支持的 `/绝对路径:行号`；远端 commit 为 `<repo>/-/blob/<sha>/<path>#L起-L止` 或 `<repo>/blob/<sha>/<path>#L起-L止`）。

3. **每步必贴核心代码或精简 `diff`，跳过 `import` 报幕**
   - **严禁只口述“第 X 行做了什么”而不贴代码**：哪怕本地编辑器已经打开了文件，对话里每一步也必须直接贴出关键代码片段，让用户不切窗口就能直接审代码。
   - **只贴本次改动的核心 `diff`，不解释语言基础语法**：跳过常规 `import` 行号报幕；未修改的旧代码用一句话交代结论即可，不要单独大段贴出还配表格；面向熟悉项目的研发，不要把常规布尔运算（如 `a || (b && c)`）、日期加减、可选参数 `?` 拆成 `true/false` 代码块或逐行语法表当数学题讲。
   - **修改旧逻辑优先贴精简 `diff`（` ```diff `）并拆成「原来 / 现在」**：
     - 文字不要用分号拼成长句，固定拆成 `- **原来**：……` 和 `- **现在**：……` 两行短要点；
     - 代码块优先用 `diff` 贴出删改行及前后 1～2 行关键上下文（让评审人直接看清插入在原有哪行判断之前或之后）；纯新增代码块用对应语言标记（如 ` ```tsx `、` ```php `）。
   - **代码块上下、列表上下都必须留空行**，代码块下方用一句话写出代入例子的计算结果。

4. **步与步之间用 `---` 隔开，结尾用 `> 下一步` 明确交接**
   - 每一步末尾用单行引用块指路：`> **下一步**：把 <什么变量/结果> 传给 <哪个文件第几行> 的 <哪个函数>。`
   - 最后一步写：`> **最终结果**：<页面或接口最终呈现什么结果>。`
   - 链路超过 5 步且无法合并同类项时，单次先讲完前 4 步停下，末尾写：`> **下一步预告**：接下来进入 <文件:行号> 的 <函数>，要继续往下讲吗？`

## 3. 标准输出示例（多文件改动）

````markdown
### 本次改动阅读路线

另有 `packages/src/locale/*` 4 个多语言文件仅新增 `"家校留言管理"` 词条，无需细看。核心逻辑按“先定义规则 → 公共目录钩子 → 各展示入口接入”共 3 步：

| 步骤 | 文件位置 | 这一步做什么 |
| --- | --- | --- |
| 1 | `apps/web/src/features/notices/family-message.tsx:34-66` | 定义卡片可见条件（星海中学 + 查看权限 + 应用可见范围）及点击预填近一月日期 |
| 2 | `packages/src/feature-utils/plugins/hooks.ts:455-463` | 公共应用目录在原有 `isVisible \|\| isAdmin` 之前先执行附加过滤 |
| 3 | `applications/index.tsx`、`use-search-applications.ts` 等 3 处入口 | 应用中心、全局搜索与首页快捷入口统一传入该过滤函数 |

**代入例子**：星海中学王老师有「通知管理查看」权限，先在应用可见范围内打开应用中心，随后管理员把她移出该应用的可见范围。

---

### 第 1 步：定义谁能看到卡片，以及点击卡片后默认查近一个月

文件：[apps/web/src/features/notices/family-message.tsx:34-66](file:///workspace/campus-web/apps/web/src/features/notices/family-message.tsx#L34-L66)（`useFilterFamilyMessagePlugin`、`familyMessageEntry`）

- **原来**：返回一张单独定制的卡片组件，由应用中心特殊渲染。
- **现在**：改为返回通用过滤函数——遇到标识为 `'xinghai-family-message'` 的标准应用记录时，要求同时满足路由权限 `canOpen`（学校 `101` + 通知管理查看权限）和后台配置的 `plugin.isVisible`；点击时拼上当天往前一个月的起止时间打开管理列表。

```tsx
export const useFilterFamilyMessagePlugin = () => {
  const canOpen = useCanOpenRoute('Notices.FamilyMessageManagement')
  return useCallback(
    (plugin: CommonPlugin) =>
      plugin.name === FAMILY_MESSAGE_PLUGIN_NAME
        ? canOpen && Boolean(plugin.isVisible)
        : true,
    [canOpen],
  )
}
```

王老师起初两项都满足，过滤函数返回 `true`；被移出应用可见范围后 `plugin.isVisible` 为 `false`，返回 `false`。其他普通应用直接返回 `true` 不受影响。

> **下一步**：把 `useFilterFamilyMessagePlugin` 返回的函数作为 `filterPlugin` 传给 `packages/src/feature-utils/plugins/hooks.ts` 第 `455` 行的公共目录查询。

---

### 第 2 步：公共应用目录在原有管理员判断之前先执行附加过滤

文件：[packages/src/feature-utils/plugins/hooks.ts:455-463](file:///workspace/campus-web/packages/src/feature-utils/plugins/hooks.ts#L455-L463)（`useCommonPlugins`）

- **原来**：只要满足 `isVisible || isAdmin` 就会把应用放进目录。
- **现在**：在 `isVisible || isAdmin` 之前先跑 `filterPlugin`；未通过时直接剔除，因此即使某人带有 `isAdmin: true`，不在本应用可见范围内也看不到这张卡。

```diff
+ if (filterPlugin && !filterPlugin(plugin)) {
+   return false
+ }
  return isVisible || isAdmin
```

王老师被移出可见范围后，在第 `456` 行直接返回 `false`，不再进入后续分组。

> **下一步**：看应用中心、全局搜索和首页快捷入口 3 处如何接入同一个 `filterPlugin`。

---

### 第 3 步：3 个应用展示入口统一接入该过滤函数

以下 3 处均调用第 1 步的 `useFilterFamilyMessagePlugin()`，把不满足条件的记录在展示或搜索前筛掉：

1. **应用中心列表** — [apps/web/src/features/plugins/pages/user/applications/index.tsx:33-45](file:///workspace/campus-web/apps/web/src/features/plugins/pages/user/applications/index.tsx#L33-L45)
   删掉原专用卡片的独立渲染，直接把过滤函数传给公共目录查询，改由标准分组列表展示并支持收藏：

   ```diff
   - const customEntry = useFamilyMessageEntry()
   + const filterPlugin = useFilterFamilyMessagePlugin()
     const { visiblePlugins } = useCommonPlugins({
       labelLike: keyword,
   +   filterPlugin,
     })
   ```

2. **全局搜索** — [apps/web/src/features/global-search/hooks/use-search-applications.ts:61-70](file:///workspace/campus-web/apps/web/src/features/global-search/hooks/use-search-applications.ts#L61-L70)
   把 `filterPlugin` 传进搜索目录查询；王老师被移出可见范围后，即使输入全名「家校留言管理」也不会出现在搜索结果中：

   ```diff
     const { visiblePlugins } = useCommonPlugins({
       labelLike: searchValue,
   +   filterPlugin,
     })
   ```

3. **首页快捷入口** — [apps/web/src/features/home/widgets/PluginsShortcut.tsx:39-44](file:///workspace/campus-web/apps/web/src/features/home/widgets/PluginsShortcut.tsx#L39-L44)
   首页走 `enabledPluginsAtom` 本地列表，在原有 `filterPluginForAppCenter` 之后追加该过滤，使【添加快捷入口】候选和已保存的旧快捷卡同时隐藏：

   ```diff
   - const plugins = useMemo(() => allPlugins.filter(filterPluginForAppCenter), [allPlugins])
   + const plugins = useMemo(
   +   () => allPlugins.filter(p => filterPluginForAppCenter(p) && filterPlugin(p)),
   +   [allPlugins, filterPlugin],
   + )
   ```

> **最终结果**：王老师在可见范围内时，上述入口均按标准应用展示卡片，点击后自动带上近一个月日期打开管理页；移出可见范围后，所有入口同步隐藏该卡片（直接访问管理页 URL 仍由路由与后端接口按原权限把关）。
````
