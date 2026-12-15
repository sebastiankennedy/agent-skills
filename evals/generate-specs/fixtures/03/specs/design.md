# 草稿列表方案

## 1. 批量操作

循环调用 src/drafts.py 中的 remove_one。返回 False 时安排定时重试。

## 2. 空列表

调整 src/drafts.py 的 EMPTY 常量。
