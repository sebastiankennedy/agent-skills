# 打印任务清单

## 1. 范围

仅处理【我的打印任务】的文字说明。
<!-- 编辑备注：本节整段保留。 -->

## 2. 公用能力

操作员在【我的打印任务】点击【重新打印】，经 POST /print/repeat 提交 job_key。接口执行 [jobs.sql 第 2 至 4 行](../src/jobs.sql#L2-L4) 的所属关系核验。站点与本人双维度同源控制，历史 owner_key 为空的行不得命中。未命中时不得创建副本。

```sql
SELECT job_key FROM jobs
WHERE site_key = :site AND owner_key = :actor
  AND job_key = :job AND owner_key IS NOT NULL
```

## 3. 链路生效

先上线接口，再开放按钮。取数命中且请求成功后，列表首行展示新副本，老记录保持原样。超时仅提示“请稍后查看”，不得自动重发。

## 4. 待确认

是否开放批量重印尚未决定。
