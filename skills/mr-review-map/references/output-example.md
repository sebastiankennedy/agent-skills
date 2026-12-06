# 输出示例

下面是虚构的网盘复制变更，用来说明结构和信息密度。路径、数字、行为和检查问题仅供排版参考，实际结果从当前差异与源码中提取。小改动相应缩短；多入口分别展开。

此次新增同盘批量复制；复制服务逐项处理，返回成功数和失败原因。范围：MR !42，`base 1a2b3c4 → head 5d6e7f8`，未纳入本地未提交改动。

整体流程：用户选择源文件与目标目录 → 接口检查权限和复制范围 → 服务逐项复制 → 返回成功数与失败原因。每项复制各自开启事务，单项失败回滚该项并继续下一项，因此一次请求可能部分成功。这条同步路径用文字说明即可，接着沿下面的调用树 Review。

```text
POST /disks/{disk_id}/files/copy
│  routes.php:24                                                     [修改 +1/−0，文件总量]
│
├─ 1  src/http/CopyFilesApi.php                                      [新增 +48，文件总量]
│  ├─ 1.1 契约声明                                                    :12
│  │  ├─ CopyFilesReq                                                src/http/CopyFilesReq.php:7
│  │  │    file_ids：非空数组；parent_id：目标目录 ID                   [新增 +16，文件总量]
│  │  └─ BatchResult：succeed / failed / errors                      [复用，未改]
│  ├─ 1.2 请求进入后的权限检查                                          :27
│  │     └─ DiskWritePolicy：须拥有目标网盘写权限                       [复用，未改]
│  └─ 1.3 handle()                                                   :36
│        ├─ 加载本校 disk，不存在 → 404
│        └─ FileCopier::copy(file_ids, parent_id)
│
├─ 2  src/domain/FileCopier.php                                      [新增 +81，文件总量]
│  ├─ 2.1 copy() 校验                                                :14
│  │     ├─ 源文件全部属于该网盘，否则整批拒绝
│  │     └─ 目标为目录；目录不能复制到自身或其子目录
│  └─ 2.2 遍历源项：每项开启事务                                        :33
│        └─ copyOne()                                               :49
│           ├─ 生成新记录，creator 使用当前用户
│           └─ FileService::batchCreate(suffix='副本')
│              └─ src/domain/FileService.php:88                      [修改 +9/−4，文件总量]
│                 ├─ autoRename(suffix) [修改]                       :124
│                 ├─ 检查剩余容量
│                 └─ 写入文件记录
│        单项异常 → 回滚该项并收集原因，继续下一项                         :42
│
└─ 3  返回 BatchResult                                               src/http/CopyFilesApi.php:44
       errors[] = {id, message}；数量来自逐项处理结果

配套或独立变更
└─ tests/CopyFilesTest.php                             [新增 +54，文件总量]
     覆盖同名复制和部分失败；不属于运行时调用链
```

| 顺序 | 文件 / 方法 | 变更量 | 修改内容 | Review 重点 |
| --- | --- | --- | --- | --- |
| 1 | `routes.php:24` | +1/−0 | 注册复制入口 | 路径和处理器是否匹配 |
| 2 | `src/http/CopyFilesApi.php:12` | 新增 +48 | 声明契约、校验权限、调用服务并返回结果 | 加载 disk 的学校范围与权限作用范围是否一致 |
| 3 | `src/http/CopyFilesReq.php:7` | 新增 +16 | 声明源 ID 数组和目标目录 | 参数约束是否覆盖调用服务需要的输入边界 |
| 4 | `src/domain/FileCopier.php:14` | 新增 +81 | 校验后逐项开启事务，收集失败原因 | 实际回滚边界是否符合部分成功的产品预期 |
| 5 | `src/domain/FileService.php:88` | +9/−4 | 增加 suffix 并传入命名逻辑 | 未传 suffix 的旧调用方，命名行为是否保持兼容 |
| 6 | `src/domain/FileService.php:124`，`autoRename` | 同文件 | 根据 suffix 生成副本名 | 同批重名、已有重名与扩展名分别怎样处理 |
| 7 | `tests/CopyFilesTest.php` | 新增 +54 | 验证同名复制与部分失败 | 是否覆盖上述事务边界和旧调用路径 |

在实际客户端中，表格的文件 / 方法使用可点击的已验证位置；此例不生成不存在的文件链接。

遇到异步调用时这样分支，不将消费过程画成同步后续：

```text
4  ImportService::start()
   ├─ 保存导入记录
   ├─ Queue::push(ImportJob)          → 入队后返回 job_id
   └─ [异步，已核实队列绑定] ImportJob::handle()
      └─ 导入并更新状态               执行时间取决于 worker
```

若只看到事件发布而未找到订阅或队列绑定，则写“消费者未核实”，到此停止展开。
