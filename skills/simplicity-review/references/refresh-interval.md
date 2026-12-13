# 前端状态简化案例：编辑中的文字交给原生输入框保存，6 个新增状态减到 2 个

**需求背景**：星海中学管理员可以在选课统计页设置自动刷新的秒数，其他角色继续按原有的 10 秒间隔自动刷新。页面本来就有 `autoRefresh`（开关）和 `refreshTimer`（定时器）两项现成状态。

---

## 1. 第一版为什么多出了 6 个状态

第一版用 `v-model` 把输入框和组件状态实时绑在一起。为了防止管理员刚删空数字、还没输完新数字就把定时器刷成 `0`，第一版一口气加了草稿值、版本号、加载代数等 6 个状态：

```diff
  // 本次新增的组件状态（修改前 → 修改后）
- refreshVersion: 0,
- refreshInterval: '10',
- refreshIntervalDraft: '10',
  refreshSchool: null,
- pageActive: true,
- loadGeneration: 0,
+ refreshInterval: 10,
```

---

## 2. 简化后怎么写：失焦（`blur`）时再读取并校验输入值

去掉 `v-model` 实时同步，输入框只展示当前生效的 `refreshInterval`；用户在输入框里敲字的过程由浏览器原生 `<input>` 自己保存，等失去焦点时再统一校验并重启原有的定时器：

```js
applyRefreshInterval(event) {
  if (!this.canConfigureRefresh) return
  const { value } = event.target
  const interval = Number(value)
  if (!/^\d+$/.test(value) || !Number.isFinite(interval)) {
    event.target.value = String(this.refreshInterval)
    toast.warning('请输入非负整数')
    return
  }
  event.target.value = String(interval)
  if (interval === this.refreshInterval) return
  this.refreshInterval = interval
  if (this.autoRefresh) {
    this.updateAutoRefresh(false)
    this.updateAutoRefresh(true)
  }
}
```

- **管理员先清空输入框再敲 `30`**：敲字期间旧定时器照常按原间隔运行；点开别处失焦后才切换成 30 秒。
- **敲入字母或负数等非法内容**：失焦时弹出提示，直接把 `event.target.value` 改回上一次生效的秒数即可。

---

## 3. 逐项取舍对照

| 状态或逻辑 | 评审结论 | 原因说明 |
| --- | --- | --- |
| `refreshIntervalDraft` | **可删** | 原生输入框已经保存了正在编辑的文字，组件里不需要同步存第二份 |
| `refreshVersion`、`pageActive`、`loadGeneration` | **可删** | 页面原有的 `updateAutoRefresh` 启停定时器流程已经够用，无需另起一套刷新控制机制 |
| `refreshSchool` 与 `canConfigureRefresh` 校验 | **不能删** | 只在界面隐藏输入框不够，处理函数开头仍须校验当前学校与管理员身份 |
