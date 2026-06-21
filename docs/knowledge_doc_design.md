# Knowledge Document Storage — Design



This is a design doc, not an implementation. It covers what changes if the current fixed-schema form tables (merchant_info_forms, products, reports, etc.) were replaced by a flexible "knowledge document" store — content with a title, free-form body, and tags, instead of a handful of typed columns.

> 这是一份设计文档，不是实际代码实现。内容是：如果把现在这种固定字段的表单表（merchant_info_forms、products、reports 等）换成更灵活的"知识文档"存储——标题+自由格式正文+标签，而不是几个定长字段——设计会怎么变。

## 1. Storage choice

Two viable options:

- **MongoDB-style NoSQL document store**: native fit for arbitrary, evolving document shapes; built-in full-text search; horizontal scaling. Cost: a second database system to operate, on top of the Postgres we already run for the structured forms.
- **Postgres JSONB column** (recommended): add one `documents` table with a `content` JSONB column for the free-form parts, keeping the rest of the stack (one database, same ORM, same backup/ops story) unchanged. Postgres JSONB supports indexing (GIN) and querying into the JSON structure, and Postgres's built-in `tsvector`/`tsquery` covers full-text search without a separate search engine.

Recommendation: Postgres JSONB. The document shape here (title + body + tags) isn't volatile enough to justify a second database system; introducing MongoDB would mean two storage systems to operate, back up, and reason about consistency between, for a marginal modeling benefit. Revisit this if documents grow much more varied/nested, or full-text search at scale becomes a bottleneck Postgres can't handle.

> **1. 存储选型**
>
> 两个可行方案：
> - **MongoDB 这类 NoSQL 文档数据库**：天生适合结构不固定、会演变的文档；自带全文搜索；方便水平扩展。代价是要多运维一套数据库系统，跟现在已经在用的 Postgres（存结构化表单）并存。
> - **Postgres 的 JSONB 字段**（推荐）：加一张 `documents` 表，自由格式的内容存在 `content` 这个 JSONB 字段里，其余整套技术栈（同一个数据库、同一个 ORM、同一套备份/运维方式）都不用变。Postgres 的 JSONB 支持建索引（GIN）、可以直接查询 JSON 内部结构，而且 Postgres 自带的 `tsvector`/`tsquery` 就能做全文搜索，不需要额外接入一个搜索引擎。
>
> 推荐用 Postgres JSONB：这里的文档结构（标题+正文+标签）还没有复杂到非要上第二套数据库系统的程度；引入 MongoDB 意味着要同时运维、备份两套存储系统，还要操心两边数据一致性，换来的建模收益却很有限。如果以后文档结构变得更复杂/更嵌套，或者全文搜索的规模大到 Postgres 撑不住了，再重新评估这个决定。

## 2. Document shape

```python
class Document(Base):
    __tablename__ = "documents"

    id: UUID            # primary key
    merchant_id: UUID   # owner, FK -> merchants.id
    title: str
    content: str        # markdown/rich text body
    tags: list[str]      # stored as JSONB array
    version: int          # incremented on every edit
    deleted_at: datetime | None   # soft-delete marker, null = active
    created_at: datetime
    updated_at: datetime
```

A second table holds version history (see "update" below):

```python
class DocumentRevision(Base):
    __tablename__ = "document_revisions"

    id: UUID
    document_id: UUID    # FK -> documents.id
    version: int
    title: str
    content: str
    tags: list[str]
    created_at: datetime   # when this revision was made
```

> **2. 文档的数据结构**
>
> `documents` 表：`id`（主键）、`merchant_id`（归属商户，外键）、`title`（标题）、`content`（正文，markdown/富文本）、`tags`（标签数组，存成 JSONB）、`version`（每次编辑递增）、`deleted_at`（软删除标记，`null` 表示还存在）、`created_at`/`updated_at`。
>
> 另外一张 `document_revisions` 表存历史版本（见下面"改"的部分）：`id`、`document_id`（外键指向 `documents`）、`version`、当时的 `title`/`content`/`tags`、`created_at`（这个版本产生的时间）。

## 3. CRUD logic

- **Create**: insert a `documents` row, `version=1`. No revision row yet (the current row already holds v1).
- **Read**: 
  - by id: straightforward `SELECT ... WHERE id = :id AND deleted_at IS NULL`.
  - search/list: filter by `merchant_id`, `tags` (JSONB containment query, e.g. `tags @> '["pricing"]'`), and full-text search on `title`/`content` via a Postgres `tsvector` generated column + GIN index.
- **Update**: 
  1. copy the *current* row into `document_revisions` (snapshot of the version being replaced).
  2. update the `documents` row in place with the new `title`/`content`/`tags`, increment `version`, bump `updated_at`.
  3. this keeps `documents` as "current state, fast to read" and `document_revisions` as "full history, only read when someone asks for it" — avoids paying the cost of scanning history on every normal read.
- **Delete**: soft delete — set `deleted_at = now()`, never hard-delete by default. Knowledge docs are exactly the case where "someone deleted the wrong page" should be recoverable; hard delete is a separate, rarely-used admin operation if ever needed.

> **3. 增删改查的逻辑**
>
> - **增（Create）**：插入一条 `documents` 记录，`version=1`。这时还不需要写 `document_revisions`，因为当前这一行本身就是 v1。
> - **查（Read）**：
>   - 按 id 查：直接 `SELECT ... WHERE id = :id AND deleted_at IS NULL`。
>   - 搜索/列表：按 `merchant_id`、`tags`（JSONB 包含查询，比如 `tags @> '["pricing"]'`）筛选，标题/正文的全文搜索靠 Postgres 的 `tsvector` 生成列 + GIN 索引实现。
> - **改（Update）**：
>   1. 先把**当前这一行**的内容复制一份存进 `document_revisions`（相当于把即将被替换的那个版本存档）。
>   2. 再原地更新 `documents` 这一行的 `title`/`content`/`tags`，`version` 加1，`updated_at` 更新。
>   3. 这样设计的好处：`documents` 表始终是"当前最新状态，读取快"，`document_revisions` 是"完整历史，只有需要查历史的时候才会被读取"——平时正常读取不需要扫描历史记录，性能不受影响。
> - **删（Delete）**：软删除——只是把 `deleted_at` 设成当前时间，默认不做硬删除。知识文档这种场景特别需要"删错了能恢复"，硬删除应该作为一个单独的、很少用到的管理员操作，而不是默认行为。

## 4. API sketch

Same REST shape as the existing 4 form endpoints:

| Method | Path | Notes |
|---|---|---|
| POST | `/api/documents` | create, body: `title`, `content`, `tags` |
| GET | `/api/documents?merchant_id=&tag=&q=` | list/search; `q` = full-text query |
| GET | `/api/documents/:id` | fetch one (current version) |
| PATCH | `/api/documents/:id` | update; triggers the revision-snapshot logic above |
| DELETE | `/api/documents/:id` | soft delete |
| GET | `/api/documents/:id/revisions` | list version history |
| GET | `/api/documents/:id/revisions/:version` | fetch a specific past version |

The same `submission_logs`-style success/failure logging used for the 4 existing form types would apply here too (one log row per write attempt), for consistency with the rest of the system's success-rate tracking.

> **4. API 设计**
>
> 跟现有4个表单接口同样的 REST 风格（见上面的表格）：创建、列表/搜索（按商户/标签/全文搜索词筛选）、查单条、更新（会触发上面说的版本快照逻辑）、软删除，以及两个查历史版本的接口（列出所有版本、查某个具体版本）。
>
> 现有4种表单用的"`submission_logs` 记录每次提交成功/失败"这套机制，同样应该套用在这里（每次写操作都记一条日志），跟系统其余部分的成功率统计保持一致。
