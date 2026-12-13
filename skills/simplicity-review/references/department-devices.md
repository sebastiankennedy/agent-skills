# 前端保护区分案例：删掉整页刷新下的身份监听，保留同页切换的请求序号

**需求背景**：在部门设备清单页中，代码同时加了两处“防数据串乱”的逻辑——监听浏览器身份切换、给校区房间查询加递增序号。两处看似都是切换选项，但一个完全多余，另一个删掉就会出 bug。

---

## 1. 可以直接删掉的部分：窗口焦点与存储的身份监听

第一版在组件挂载时监听了 `storage`、`focus` 和 `identity` 变化，试图在用户切换身份时重新检查权限：

```diff
  created () { this.authorize() },
- mounted () {
-   window.addEventListener('storage', this.checkIdentity)
-   window.addEventListener('focus', this.checkIdentity)
- },
- beforeDestroy () {
-   this.invalidateRequests()
-   window.removeEventListener('storage', this.checkIdentity)
-   window.removeEventListener('focus', this.checkIdentity)
- },
  watch: {
-   identity () { this.checkIdentity() },
    'draft.school': function () { this.loadRooms() },
  },
```

**为什么可以删**：核查系统所有切换身份的入口后确认，切换身份都会触发浏览器整页重新加载；新页面进入 `created()` 时本来就会执行 `this.authorize()`，用户不会停在旧页面实例里继续操作。（注：如果换到一个切换身份不刷新页面的单页应用，则不能直接照搬这个删除结论。）

---

## 2. 必须保留的部分：同页切换校区的请求序号 `roomsRequestId`

用户在筛选栏切换校区时，页面**不会刷新**，而是直接发异步请求拉取该校区的房间列表：

```js
async loadRooms () {
  const request = ++this.roomsRequestId
  this.place = []
  if (!this.draft.school) return
  const response = await this.getRoomList({ page: 1, per_page: 10000, school: this.draft.school.key })
  if (request !== this.roomsRequestId) return
  this.place = response && Array.isArray(response.list) ? response.list : []
}
```

**为什么不能删**（连清空校区前的递增也不能省）：

| 用户在同一页的连续操作 | 若删掉 `roomsRequestId`、旧请求晚返回会发生什么 | 保留递增序号后的结果 |
| --- | --- | --- |
| 从校区 A 切到校区 B | A 的慢响应晚到，把 B 的房间列表覆盖成 A 的房间 | `request !== roomsRequestId`，直接丢弃 A 的旧响应 |
| 选了校区 A 后立刻清空校区 | 清空时若未递增序号，A 返回后仍会把房间填进已清空的列表 | 清空前先 `++roomsRequestId`，A 返回后被丢弃，列表保持为空 |
| 从 A 切到 B 再切回 A | 只比对“当前选中校区 ID 是否等于 A”拦不住第一次 A 的慢响应 | 第一次 A 序号为 `1`，第二次 A 序号为 `3`，旧响应被准确拦住 |

---

## 3. 评审同类前端防护的判断要点

不要只凭“用户很少点这么快”就建议删掉请求防覆盖逻辑；先看**切换动作会不会销毁当前页面实例**，再模拟**前一个请求比后一个请求晚返回**时旧数据能不能写进当前界面。只要旧响应还能改写当前状态，序号检查或请求取消就必须保留。
