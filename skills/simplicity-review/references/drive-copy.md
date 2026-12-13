# 方案调整边界案例：简化失败处理会改变用户看到的结果时，必须先确认

**需求背景**：星海中学管理员可以在网盘一次勾选多个文件和文件夹批量复制。第一版写了一套很重的“文件夹内部分成功（`partial`）”统计结构；简化代码时如果改成“按每个选中项整项回滚”，虽然代码少了一半，但改变了用户看到的结果。

---

## 1. 简化前后的代码与产品表现差异

**修改前（支持文件夹内部分子文件复制成功）**：逐个复制目录内的子文件，维护成功节点数、失败明细数组，并专门定义了 `CopyFilesResultType` 返回 `success / partial / failed` 三种状态：

```php
$items[] = [
    'source_id' => $source->id,
    'status' => !$result['failures'] ? 'success' : ($result['created_node_count'] ? 'partial' : 'failed'),
    'created_node_count' => $result['created_node_count'],
    'failures' => $result['failures'],
];
```

**修改后（每个顶层选中项单独开一个事务，复用通用 `BatchResultType`）**：子目录递归复制包在同一个事务里；只要目录内有一个子文件校验失败，该文件夹本次新建的记录全部回滚，其他已成功的顶层选中项仍保留：

```php
$result = ['succeed' => 0, 'failed' => 0, 'errors' => []];
foreach ($fileIds as $index => $fileId) {
    $file = $files[$fileId];
    try {
        DB::transaction(fn () => $this->copyFile($file, $parent, $children));
        $result['succeed']++;
    } catch (ValidationException $e) {
        $result['failed']++;
        $result['errors'][] = [
            'field' => 'file_ids',
            'number' => $index + 1,
            'message' => $file->name . '：' . implode('；', array_unique(array_column($e->errors, 'message'))),
        ];
    }
}
return $result;
```

用同一个操作对比两版给用户的结果，差异一目了然：

| 用户同时勾选 1 个独立文件 + 1 个含 10 个子文件的文件夹 | 修改前（部分成功） | 修改后（按顶层项回滚） |
| --- | --- | --- |
| 独立文件复制成功 | 保留副本 | 保留副本 |
| 文件夹内前 9 个成功、第 10 个校验失败 | 保留前 9 个副本，状态标为 `partial` | **整个文件夹回滚**（不留半成品目录），计为 1 项失败 |
| 接口返回格式 | 专用 `CopyFilesResultType`（含路径与子项明细） | 复用系统通用 `BatchResultType`（成功数、失败数、错误文本） |

---

## 2. 评审这类简化时的两条规矩

1. **绝不当成“行为不变的简化”直接改**：凡是改变了失败后保留的数据、用户看到的提示或接口返回字段（还要核对网页端和手机端是否依赖旧字段），评审时必须单列到**「需先确认的方案调整」**，讲清上表这种具体差异，等产品或用户拍板同意后再动手。
2. **明确哪些安全校验不能跟着删**：操作人权限、所属学校与网盘隔离、目标目录合法性（如不能把目录复制到自己的子目录）、剩余容量检查以及“源文件不被改动”，在简化后必须原样保留。
