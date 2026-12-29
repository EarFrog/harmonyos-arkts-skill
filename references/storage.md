# 本地存储与数据交换

| 需要保存或传递的内容 | 首选核对 |
| --- | --- |
| 少量偏好 | Preferences 实例、账号作用域、存储模式与落盘时机 |
| 需要过滤、排序、分页和事务的记录 | RelationalStore 的模式版本、查询计划和事务边界 |
| 图片、附件、离线文档 | 私有目录中的文件，数据库只存稳定引用和元信息 |
| 短期跨应用共享、拖拽、粘贴 | 选择适用的 UDMF 通道、类型和接收范围 |
| 用户凭据与受限资产 | [敏感数据与保护接口](data-protection.md)，不要明文写普通配置 |

先核对目标模块对 `@kit.ArkData` 的实际导入、数据归属、读写进程、现有迁移和错误策略。UI 卡顿或大量读写见[本地数据时延](#本地查询与写入时延)。导航和编辑状态见[任务恢复与接续](navigation-router.md#任务恢复与跨设备接续)。

## Preferences 轻量存储

在仓库层按实际上下文、账号、文件名与存储模式共享已打开的实例。并发初始化可复用同一在途 Promise，失败后清除失败项。未初始化或读失败时不要默默返回默认值再覆盖旧数据。

```typescript
import { preferences } from '@kit.ArkData'

async function saveDisplayOptions(store: preferences.Preferences, theme: string,
    largeText: boolean): Promise<void> {
    try {
        await store.put('theme', theme)
        await store.put('largeText', largeText)
        await store.flush()
    } catch (failure) {
        if (failure instanceof Error) {
            throw failure
        }
        throw new Error("Saving preferences failed")
    }
}

async function readTheme(store: preferences.Preferences): Promise<string> {
    try {
        const value = await store.get('theme', 'system')
        if (typeof value !== 'string') {
            throw new Error('Invalid stored theme')
        }
        return value
    } catch (failure) {
        if (failure instanceof Error) {
            throw failure
        }
        throw new Error("Reading theme failed")
    }
}
```

示例针对默认 XML 存储，调用方处理 rejection。两次 put 不提供事务原子性。对象需要明确版本、序列化和字段校验，二进制按接口支持的字节类型保存。删除单个键用实例的 `delete`，XML 更新后按需求 flush。删除整个存储前停止新请求，等待读写完成并移除订阅。调用 `deletePreferences` 后作废原实例与在途结果，下一次重新打开。

## RelationalStore 关系型数据库

### 开库与迁移

使用应用已有的 `StoreConfig`、安全级别和 `relationalStore.getRdbStore`。区分首次建库与旧版升级，按原版本逐级迁移并检查行数、唯一约束、索引和抽样内容。完成后才登记新版本。检测到损坏时保存诊断并评估可用备份，不直接删用户数据库。

### 查询与释放

`query` 接收谓词和可选列名数组，`querySql` 接收 SQL 字符串与可选的绑定参数数组。用绑定参数传值，动态列名与排序从业务允许列表选择。示例假设表中 id 安全地落在 ArkTS number 精度范围内，name 非空。

```typescript
import { relationalStore } from '@kit.ArkData'

interface UserSummary {
    id: number
    name: string
}

async function loadUsers(store: relationalStore.RdbStore, age: number,
    pageSize: number): Promise<UserSummary[]> {
    if (!Number.isSafeInteger(pageSize) || pageSize <= 0) {
        throw new Error('Invalid page size')
    }
    try {
        const predicates = new relationalStore.RdbPredicates('user')
        predicates.equalTo('age', age).orderByDesc('id').limitAs(pageSize)
        const result = await store.query(predicates, ['id', 'name'])
        try {
            const idIndex = result.getColumnIndex('id')
            const nameIndex = result.getColumnIndex('name')
            if (idIndex < 0 || nameIndex < 0) {
                throw new Error('Unexpected query columns')
            }
            const rows: UserSummary[] = []
            while (result.goToNextRow()) {
                const row: UserSummary = {
                    id: result.getLong(idIndex),
                    name: result.getString(nameIndex)
                }
                rows.push(row)
            }
            return rows
        } finally {
            result.close()
        }
    } catch (failure) {
        if (failure instanceof Error) {
            throw failure
        }
        throw new Error("Loading users failed")
    }
}
```

从调用方限制实际分页预算。查询异常由调用方呈现错误或重试，成功且空结果才能展示空态。需要最终一致分页时，核对同值排序、并发更新与重载边界。

### 插入、修改与事务

- 用 `relationalStore.ValuesBucket` 显式选字段。调用 `insert` 后核实新行 ID。部分更新区分字段未提供、空字符串、0、false 和业务上的清空。核对 `update`、`delete` 的谓词和受影响行数，避免误改整表。
- API 14+ 可按支持情况用 `await store.createTransaction()`。在该事务对象上执行读写，所有步骤完成才 `await transaction.commit()`。失败且事务仍有效时 `await transaction.rollback()`，分别保留原始错误和清理失败。关闭事务前取完结果，不能把 ResultSet 带到事务外。
- 低版本沿用匹配的事务 API，不混用两类上下文。验证中途故障、并发保存同一条记录、换号及重启后实际可读内容。

## 文件存储

从当前上下文取得 `filesDir`、`cacheDir`、`tempDir`。不能靠固定目录、缓存或临时文件作为唯一副本。Unix 时间戳与同次开机的耗时分开保存。

- `@kit.CoreFileKit` 的 `fileIo.open` 成功后，用 finally 配对关闭。按实际读取字节推进，非 ASCII 文本用正确编码并处理跨块字符，避免整文件分配和 `String.fromCharCode` 展开。
- 仅 CREATE 与 WRITE_ONLY 无法保证旧文件被截短。对重要内容优先同目录写临时文件，处理短写与同步失败，验证完整性再替换，保留恢复路径。参见[快照与导出](native-persistence-export-scheduling.md)。
- 校验相对路径和 URI 授权。区分不存在、无权访问与读取失败，检查 `access` 的实际返回值；最终以打开操作为准。

## UDMF 统一数据通路

1. 先选场景。拖拽和剪贴板用对应载体传递 `UnifiedData`。公共数据通路按当前 SDK 的 `unifiedDataChannel.Options` 和意图选择，不能当成永久数据库或私密存储。
2. 同一条内容的纯文本与 HTML 等不同表示用 `UnifiedRecord.addEntry`，多条独立内容用 `UnifiedData.addRecord`。接收方查支持类型后按需取 `getEntry`，大图延迟读取，保留可用的文本表示。
3. `insertData` 成功后保存原始返回 key，用该 key 构造查询、更新和删除的选项。不能猜造 key，不能只按类型覆盖其他业务记录。查询为空可能是过期、已清理或范围不匹配。复测接收方只支持部分格式、重复消费、数据清理和访问被拒绝。

## 本地查询与写入时延

按同一次操作记录打开存储、等待写锁、执行查询、遍历结果、解析与绑定、内容首次可见。逐段记行数和实际字节量。异步 query 很快，但随后同步遍历上万行仍会占住 UI 线程。冷开库与稳定查询分开报告。

### 设置变化时整个页面顿一下

- 区分轻量偏好、结构化记录和大文件。Preferences 适合小量设置，不能把整张历史列表序列化后在每次输入时重写。
- XML 模式先改内存，在需要保证持久化的业务边界等待 flush。合并同一设置尚未提交的连续变化，但区分“用户界面已更新”和“已保存”。显式保存、切换账号等边界先处理最后一批，失败必须能回显或重试。
- 多进程共享先检查存储模式。API 18+ 可用 `preferences.isStorageTypeSupported(preferences.StorageType.GSKV)` 探测，GSKV 实时写入，不能沿用 XML 的批量 flush 假设。变更格式前确认迁移、失败回退及历史版本。不要让旧进程继续写旧文件。
- 比较一次拖动引起的写入次数、等待时间、重启后最终值和异常结束时的数据丢失窗口，不能只量最后一次 put。

### 长列表翻页与热查询

1. 固定过滤条件、排序、样本规模和页面大小。在开发副本用查询计划核实是否全表扫描、回表或额外排序。只取首屏需要的列，大图、附件和长正文按需加载。全文检索先核实目标分词器，缺少中文分词时明确回退能力。
2. 深分页评估稳定的键集分页。以下示例中 `id` 是唯一整数，`created_at` 非空且在翻页期间不变。首页移除游标条件，后续使用上一页最后一行的时间与 ID 两次比较，绑定参数依序为账号、时间、时间、ID、条数。

```sql
SELECT id, title, created_at
FROM note
WHERE owner_id = ?
  AND (created_at < ? OR (created_at = ? AND id < ?))
ORDER BY created_at DESC, id DESC
LIMIT ?
```

3. 结合查询计划评估复合索引 `(owner_id, created_at, id)` 对读取和写入的净收益。可变排序或需要一致快照时另设版本边界。更换筛选条件、删除或刷新后重新定位游标。不要用“时间减一”跳过同一毫秒内的剩余记录。
4. 绑定上一页的请求代次，过期结果不更新 UI。读取所需列后在 finally 中关闭 ResultSet，再执行无关业务。若把解析移出 UI，按 SDK 允许的方式传数据，不把数据库句柄或游标直接跨线程交付。

### 写入把读取挡住

把文件解码、远程请求、用户等待移到事务外。事务内使用同一个事务上下文，成功再提交，失败回滚。不要为提高批吞吐无界放大事务；若分批重试，按唯一业务键去重，并明确是否允许部分成功。对照提交耗时、读等待、写放大、迁移后索引及前台帧时间。

### 验收

用时间戳重复、翻页间插入和删除、切账号后旧请求晚到、慢盘和磁盘不足样本验证。分别报告首屏可用时间、深页 P95、读取行数与字节、长帧、写入次数及数据正确性。写失败不能变成“保存成功”，查询失败不能显示“无数据”。
