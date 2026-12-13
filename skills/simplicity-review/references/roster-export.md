# 少改旧文件案例：把跨页导出排序收进查询层，撤回中间组件的回调透传

**需求背景**：学生列表每批导出 100 人。用户打乱顺序跨页勾选 101 人点击【导出花名册】或【导出学生信息】时，导出的 Excel 行顺序必须与页面列表排序一致。

---

## 1. 原有 bug 与第一版的过度改动

- **原有 bug**：旧代码直接按用户勾选的先后顺序 `ids.slice(start, start + 100)` 切分批次——假设最后勾选的那名学生按学号本该排第 1 名，他会被切进第 2 批（第 101 行），导致跨批乱序。
- **第一版改得太散**：虽然修好了顺序，但为了把查询参数传给 `selection.loadBatch()`，从页面入口 `index.tsx` 一路改了 `TableHeaderRight.tsx`、`ExportDropdown.tsx` 等多个中间组件去层层传递回调函数。

---

## 2. 简化后怎么写：排序收进 `query.ts` 内部，中间组件恢复零改动

既然 `query.ts` 自己本来就持有 `queryProcessor` 和查询接口，直接在 `loadBatch()` 内部判断：勾选人数超过一批（`batchSize = 100`）时，先查一次排好序的全部选中 ID，再按排好序的 ID 切片分批拉取详情即可：

```ts
// apps/web/src/features/users/pages/students/List/Normal/query.ts
async loadBatch(start, cancelToken) {
  if (start >= ids.length) return []
  if (!orderedIds && ids.length > batchSize) {
    orderedIds = await getOrderedStudentIds(ids, sort, cancelToken)
  }

  const batchIds = (orderedIds ?? ids).slice(start, start + batchSize)
  const query = queryProcessor({
    statusIn: StatusEnum.Normal,
    idIn: batchIds.join(','),
    sort,
    page: 1,
    perPage: batchSize,
    paginated: 1,
    tryExpand: canReadClass || canReadGrade ? ['gradeStructure'] : [],
    policy: MemberAccessPolicyEnum.ByPermission,
  })

  const { data } = await memberApi$queryStudents.api(query, { cancelToken })
  const students = checkedStudents(batchIds, data, !!orderedIds)
  return students
}
```

对比第一版和简化版对周边旧文件的侵入范围：

| 修改到的原有文件 | 第一版改动行数 | 简化后改动行数 | 减少了什么 |
| --- | --- | --- | --- |
| `List/Normal/index.tsx` | `+56 / -12` | `+8 / -3` | 删掉在页面层拼装导出回调的重复代码 |
| `TableHeaderRight.tsx` | `+4 / -0` | **无改动** | 中间表头组件完全不用传新参数 |
| `ExportDropdown.tsx` | `+4 / -9` | `+9 / -1` | 沿用原有的 `table.exportNoSSR` 导出入口，仅在排序获取失败时提示并终止导出 |

---

## 3. 评审同类多文件改动时的判断要点

当一个修复同时动了“底层数据/查询文件”和“中间两三层 UI 组件”时，优先检查**底层文件是不是已经能拿到所需的上下文**：如果查询层自己就能完成排序或参数组装，就把中间 UI 组件新增的透传参数全部撤回原样；验证时不仅要核对导出总人数一致，还要核对第 100 行与第 101 行的跨批顺序及取数失败时的拦截提示。
