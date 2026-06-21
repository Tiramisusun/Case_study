# 商户入驻 Case Study

B 端商户入驻系统的最小可用实现：商户提交「商户信息｜商户房源｜商户商品｜商户报表」四类表单，后端做校验/批处理/埋点统计，前端在地图上对 10w+ 房源坐标做聚合展示。对应需求见 [casestudy.md](casestudy.md)。

## casestudy.md 里需要单独回答的两个问题

除了"4 类表单提交 + 批处理 + 10w+ 聚合"这条主线任务，casestudy.md 里还单独提出了两个问题，答案位置：

1. **"如何统计企业方表单提交的成功率，请给出你的代码"**
   → [backend/app/services/ingestion.py](backend/app/services/ingestion.py)：每次表单提交都单独记一条 `submission_logs`（与主写入分开提交，主写入失败/回滚也不会丢这条日志）。
   → [backend/app/main.py](backend/app/main.py) 的 `GET /api/submission-logs/stats`：按 `form_type` 分组，算出每类表单的 `success_rate`。

2. **"如果我们将表单改为快存储，比如知识文档，请给出你的程序设计（要求包含增删改查等逻辑），同时给出跨端适配的方案（文档说明即可）"**
   → 知识文档存储的增删改查设计：[docs/knowledge_doc_design.md](docs/knowledge_doc_design.md)（设计文档，未写代码）。
   → 跨端适配方案：[docs/cross_platform_adaptation.md](docs/cross_platform_adaptation.md)（设计文档：桌面/移动 web、React Native、微信小程序）。

## 需求 → 实现对照

| casestudy.md 要求 | 实现位置 |
|---|---|
| 4 类表单提交流程（商户信息/房源/商品/报表） | [backend/app/main.py](backend/app/main.py) 4 个 POST 端点 + [backend/app/services/validation.py](backend/app/services/validation.py) |
| 批处理流程构建 | [scripts/generate_dataset.py](scripts/generate_dataset.py)（批量生成/导入 10w+ 房源数据）+ [backend/entrypoint.sh](backend/entrypoint.sh)（容器启动时自动 seed，幂等不重复写入） |
| 10w+ 表单按地理坐标自动批量聚合，优化查询/渲染性能 | [backend/app/services/aggregation.py](backend/app/services/aggregation.py)（SQL `GROUP BY` 网格聚合，bbox 先过滤再分组）+ [frontend/src/viewmodels/useClusters.ts](frontend/src/viewmodels/useClusters.ts)（防抖+缓存+取消重复请求）+ [frontend/src/views/MapView.tsx](frontend/src/views/MapView.tsx) |
| 前端缓存与网络请求 | `useClusters.ts`：300ms 防抖、按 bbox+zoom 的内存缓存、`AbortController` 取消过期请求 |
| 表单提交成功率统计 | [backend/app/services/ingestion.py](backend/app/services/ingestion.py)（每次提交独立记一条 `submission_logs`，与主写入分开提交，主写入回滚也不丢日志）+ `GET /api/submission-logs/stats` |
| 多维度查询过滤器 | `GET /api/reports?merchant_id=`、`GET /api/submission-logs?form_type=&success=` |
| 埋点日志 | `submission_logs` 表，覆盖 4 类表单的每次提交尝试（成功/失败 + 错误信息） |
| 异常处理 | 每个 POST 端点：参数校验先于落库（[validation.py](backend/app/services/validation.py)），数据库异常兜底 `try/except` + `rollback` + 记录日志，见 [docs/iteration.md](docs/iteration.md) |
| 快存储（知识文档）的增删改查设计 | [docs/knowledge_doc_design.md](docs/knowledge_doc_design.md)（设计文档，未实现代码） |
| 跨端适配方案 | [docs/cross_platform_adaptation.md](docs/cross_platform_adaptation.md)（设计文档：桌面/移动 web、React Native、微信小程序） |

## 技术栈

- 前端：React + TypeScript + Vite，MVVM 分层（`models/` 数据与 API 客户端，`viewmodels/` 状态/缓存/校验，`views/` 纯展示），地图用 `react-leaflet`
- 后端：Flask + SQLAlchemy，REST + JSON
- 数据库：PostgreSQL
- 本地部署：Docker Compose（`db` + `backend` + `frontend`/nginx）

## 项目结构

```
backend/app/
  main.py            # Flask 路由
  models/             # SQLAlchemy ORM：merchant, site_application, merchant_info_form, product, report, submission_log
  services/
    validation.py      # 各表单的字段校验
    ingestion.py        # 写入 + 埋点日志（log_submission / create_and_log）
    aggregation.py       # 地理坐标网格聚合（10w+ 场景）
  api/serializers.py    # ORM -> JSON

frontend/src/
  models/             # 类型定义 + api.ts（REST 客户端）
  viewmodels/          # useOnboarding / useReports / useOpsDashboard / useClusters
  views/                # OnboardingWizard / ReportsPage / OpsDashboard / MapView

scripts/generate_dataset.py  # 批量生成种子数据（site_applications 10w+，围绕几个城市聚集分布，非均匀随机）
docs/
  plan.md                          # 总体实现计划
  iteration.md                     # 迭代记录（含聚合算法两次精度修正、踩坑过程）
  cross_platform_adaptation.md      # 跨端适配设计文档
  knowledge_doc_design.md           # 知识文档存储设计文档
```

## 本地运行

### Docker（推荐，开箱即用）

前提：装好 Docker Desktop 并已启动。

```bash
cp .env.example .env           # 默认值就能跑，不改也行
docker compose up -d --build   # 依次起 db -> backend -> frontend
```

启动过程：`db`（Postgres）healthcheck 通过后，`backend` 才会启动——容器启动时会先跑一次 `scripts/generate_dataset.py --if-empty` 自动种 10w+ 数据（幂等，已有数据则跳过），再启动 gunicorn；首次启动因为要种数据会多等一会儿，可以 `docker compose logs -f backend` 看进度。

启动完成后：
- 前端：http://localhost:8080
- 后端 API：http://localhost:5000/api/health （前端通过 nginx 代理访问同一份 `/api/*`）

停止/清理：
```bash
docker compose down      # 停止容器，数据库数据保留（db_data 是具名 volume）
docker compose down -v   # 连数据库数据一起清空，下次 up 会重新种数据
```

### 本地开发模式（前后端跑在本机，热重载）

只用 docker 起 Postgres，backend 用 `flask`/`python -m app.main`、frontend 用 `npm run dev` 在本机跑，改代码无需重新 build 镜像：

```bash
db-up:        docker compose up -d db      # 只起 Postgres 容器，不起 backend/frontend
db-down:      docker compose down          # 停掉 compose 里所有容器
seed:         cd backend && pip3 install -r requirements.txt && python3 ../scripts/generate_dataset.py            # 本机装依赖后跑种子脚本，生成完整 10w+ 数据集
seed-fixture: cd backend && pip3 install -r requirements.txt && python3 ../scripts/generate_dataset.py --fixture # 同上，但只生成 ~100 行小数据集，给单测/快速验证用

```

## API 一览

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 + DB 连接状态 |
| POST | `/api/merchant-info` | 提交商户信息表单 |
| POST | `/api/site-applications` | 提交商户房源（含 lat/lng） |
| GET | `/api/site-applications/clusters` | 按 bbox 动态网格聚合房源坐标（10w+ 核心接口） |
| POST | `/api/products` | 提交商户商品 |
| POST | `/api/reports` | 提交商户报表 |
| GET | `/api/reports?merchant_id=` | 按商户查询报表 |
| GET | `/api/submission-logs/stats` | 各表单类型的提交成功率统计 |
| GET | `/api/submission-logs?form_type=&success=` | 按维度查询提交日志 |

## 聚合算法说明

`aggregation.py` 用纯 SQL 网格聚合（非 geohash）：先按当前地图视口 bbox 过滤（避免触达全量 10w+ 行），再按动态精度 `round(lat/lng, precision)` 做 `GROUP BY`，精度由 bbox 跨度反推（目标是把可视区域切成约 20×20 格），保证缩放层级之间聚合粒度连续变化、不会出现"一放大数量暴增/暴减"的跳变。详细的两次踩坑与验证过程见 [docs/iteration.md](docs/iteration.md)。

## 测试

验证方式是手工 curl + 浏览器走查，见 [docs/iteration.md](docs/iteration.md) 中给出的用例：覆盖各表单端点的正常提交、非法输入（如 lat 超出范围、外键 merchant_id 不存在）、聚合接口在不同 bbox/zoom 下的返回数量与耗时，以及 docker compose 全链路（浏览器 → nginx → backend → postgres）的写入验证。`make seed-fixture` 生成的小数据集（~100 行）可用于快速手工验证，无需等待 10w+ 全量 seed。

Contributor: Xiya Sun
