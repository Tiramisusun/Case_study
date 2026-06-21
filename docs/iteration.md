# iteration plan

## fix errors in onboarding flow 

problem: user submitted information including invalid format that raised errors for database storage

solution

1. add validation before the database write in each POST endpoint (merchant-info, site-applications, products, reports) — check required fields, lat/lng numeric range, price > 0, etc. Return a clear 400 message (e.g. "lat must be a number between -90 and 90") instead of letting Postgres raise a raw constraint error.
2. keep the existing try/except around the db write as a fallback for unexpected errors (e.g. db connection drop), not as the primary validation path.

how to test?
1. test on backend: use curl to do e2e 
2. manual on frontend

curl test - empty business_name should be rejected with 400 before hitting the db:
```bash
curl -X POST http://localhost:5000/api/merchant-info \
  -H "Content-Type: application/json" \
  -d '{"business_name":"","license_no":"LIC-1","contact":"a@b.com"}'
```
expected: 400, {"error": "business_name is required and must be a non-empty string"}

eg: lat is out of the range
```bash
curl -X POST http://localhost:5000/api/site-applications \
  -H "Content-Type: application/json"  \
  -d '{"merchant_id":"ba90a911-33ea-45f5-adb6-14be3ec46f8e","lat":200,"lng":121.47,"address":"123 Test St"}'
```

eg2: merchant_id does not exist

```bash
curl -X POST http://localhost:5000/api/site-applications \
  -H "Content-Type: application/json"  \
  -d '{"merchant_id": "00000000-0000-0000-0000-000000000000","lat":31.23,"lng":121.47,"address":"123 Test St"}'
```

eg3: price is negative
```bash
curl -X POST http://localhost:5000/api/products \
  -H "Content-Type: application/json" \
  -d '{"merchant_id":"ba90a911-33ea-45f5-adb6-14be3ec46f8e","name":"Bad Item","category":"misc","price":-5}'
```

eg4: period is empty string
```bash
curl -X POST http://localhost:5000/api/reports \
  -H "Content-Type: application/json" \
  -d '{"merchant_id":"ba90a911-33ea-45f5-adb6-14be3ec46f8e","period":"","metrics":{}}'
```


test data xxx

first thing to do: remove the wrong submission
- found via psql: merchants "fff" (91471e8e-9c9c-43d6-99b8-25b8aa6163d4) and "1" (5f1403d0-2cdb-4cfa-952a-a4cc8a4251aa), each with only a merchant_info_forms row (never got past step 1)
- cleanup: scripts/cleanup_test_data.sql (delete merchant_info_forms -> submission_logs -> merchants, in that order, for these two merchant_ids)

## site_applications map clustering endpoint (GET /api/site-applications/clusters)

problem: casestudy.md's core 10w+ requirement — can't return all 100k+ site_applications rows to the frontend on every map pan/zoom, need server-side aggregation.

design:
1. input: min_lat, min_lng, max_lat, max_lng (current map viewport bounding box) + zoom (zoom level).
2. filter first: only rows inside the bounding box (`WHERE lat BETWEEN ... AND lng BETWEEN ...`) — never touch the full 100k+ table.
3. grid-bucket the filtered rows: round lat/lng to `precision` decimal places, GROUP BY the rounded values. precision is derived from zoom (higher zoom = more decimal places = finer grid = more, smaller clusters). e.g. `precision = min(6, zoom // 2)`.
4. for each group return: count of points, and the average lat/lng of the group (as the cluster's display position).
5. do the grouping in SQL (`GROUP BY` + `avg()`/`count()`), not in Python — only the aggregated rows (tens to hundreds) cross the db-to-app boundary, not the raw 100k+ rows. this is the key to handling the 10w+ scale.

sql sketch:
```sql
SELECT
    round(lat::numeric, :precision) AS grid_lat,
    round(lng::numeric, :precision) AS grid_lng,
    count(*) AS count,
    avg(lat) AS center_lat,
    avg(lng) AS center_lng
FROM site_applications
WHERE lat BETWEEN :min_lat AND :max_lat
  AND lng BETWEEN :min_lng AND :max_lng
GROUP BY grid_lat, grid_lng
```

frontend: merchants never see the map (they only type an address in the onboarding SiteStep). the map is an ops-facing tool to review where pending site_applications are concentrated, so it belongs in the existing OpsDashboard page (new tab/section there), not a standalone page and not part of the onboarding flow.

implementation steps:
1. write the aggregation query as a standalone function (`services/aggregation.py`) — takes session + bbox + zoom, runs the GROUP BY SQL, returns the list of clusters. decoupled from the endpoint so it can be tested on its own.
2. wrap it in the endpoint — `GET /api/site-applications/clusters` in main.py, parses/validates query params (min_lat/min_lng/max_lat/max_lng required, zoom optional with a default), calls step 1, returns JSON.
3. curl-test against the real 100k+ seeded data — check the result count is actually small (not all 100k rows coming back), and check query latency (this is casestudy.md's "query performance" requirement).
4. map frontend UI (new tab in OpsDashboard) — scheduled separately, not part of this pass.

写聚合查询逻辑——一个独立的函数（services/aggregation.py），输入是 bbox（4个边界值）+ zoom，内部跑那条 GROUP BY SQL，返回聚合后的点列表。先把这个核心逻辑单独写出来,跟 endpoint 解耦,方便单独测试。
包装成 endpoint——在 main.py 里加 GET /api/site-applications/clusters，负责解析 query 参数（min_lat/min_lng/max_lat/max_lng/zoom）、做参数校验（比如必须传这几个值，zoom 给个默认值），调用第1步的函数，返回 JSON。
用 curl 在真实的 10万+ 数据上测试——验证返回的聚合点数量合理（不是又把10万条都返回了），同时看一下查询耗时（这是 casestudy.md 要求的"查询性能"），确认在大数据量下确实够快。
地图前端 UI（运营后台那个新 tab）

### test result (step 3) — precision formula is wrong

tested bbox covering Shanghai area (~70km x 70km): `min_lat=30.9&min_lng=121.1&max_lat=31.6&max_lng=121.8&zoom=5`

```bash
curl -s -w "\n--- took %{time_total}s, http %{http_code} ---\n" \
  "http://localhost:5000/api/site-applications/clusters?min_lat=30.9&min_lng=121.1&max_lat=31.6&max_lng=121.8&zoom=5"
```

result: 3712 clusters returned, took 0.32s.

latency is fine, but cluster count is wrong — zoom=5 is a "zoomed out" view and should return a few dozen clusters, not 3712. root cause: `precision = min(6, zoom // 2)` gives precision=2 (≈1.1km grid) at zoom=5, but the bbox itself is ~70km wide, so a 1.1km grid slices it into thousands of cells.

fix: change the zoom→precision mapping to be coarser at low zoom, e.g. `precision = max(0, zoom // 3)` (zoom=5 → precision=1, ≈11km grid). need to re-test after this change.

### re-test after fix (precision = zoom // 3)

same Shanghai bbox, zoom=5: 49 clusters, 0.16s (was 3712 clusters, 0.32s). grid cell area went from ~1.1km² to ~11km² (100x), matching the ~76x drop in cluster count.

full-scale test, bbox covering all 5 seed cities, zoom=2 (precision=0, ~111km grid), against the full 200k-row table:
```bash
curl -s -w "\n--- took %{time_total}s, http %{http_code} ---\n" \
  "http://localhost:5000/api/site-applications/clusters?min_lat=22&min_lng=103&max_lat=41&max_lng=122&zoom=2"
```
result: 12 clusters (one per seed city, a couple split across a grid boundary), took 0.70s. this is the worst case (bbox = entire table, no range-filter benefit from the lat/lng index). real usage will have a smaller viewport bbox and be faster (e.g. the Shanghai-only test above was 0.16s).

step 3 done — clusters endpoint confirmed correct and fast at both a city-level and full-dataset-level bbox.

## map frontend page + caching/debounce (Ops Dashboard new tab)

problem: casestudy.md asks for the 10w+ geo aggregation to actually be rendered, plus frontend caching/network-request handling — backend clusters endpoint exists and is tested, but there's no frontend page calling it yet, and no caching/debounce/dedup logic written.

implementation steps:
1. add `getClusters` to `frontend/src/models/api.ts` — calls the already-built and tested `/api/site-applications/clusters`.
2. write `useClusters.ts` (ViewModel) — this is where the caching/debounce logic actually lives:
   - manage the current bbox + zoom state
   - listen to the map's `moveend` event, debounce 300ms before actually firing a request
   - cache results in an in-memory `Map` keyed by `bbox+zoom`, so returning to an already-seen area doesn't refetch
   - use `AbortController` to cancel stale in-flight requests (if the user drags quickly, an old request that hasn't returned yet should be cancelled so it can't overwrite the UI with outdated results once a newer request has already resolved)
3. write `MapView.tsx` (View) — pure presentational component, renders the map and the cluster points (circle size driven by `count`), subscribes to `useClusters` state, does not handle any networking itself.
4. install deps: `npm install leaflet react-leaflet`.
5. wire into Ops Dashboard — add a new tab/route (e.g. `/ops/map`), alongside the existing stats/logs tabs.
6. manual verification — drag the map with the browser Network panel open, confirm requests aren't fired on every drag tick (debounce working), and confirm no new request fires when dragging back to an already-seen area (cache working).

note: `react-leaflet@5` requires React 19, project is on React 18 — installed `react-leaflet@^4` instead.

manual verification result: confirmed in browser — map renders clusters on load, debounce confirmed (one request ~300ms after drag stops, not per drag tick), cache confirmed (no new request when returning to an already-seen area), popup shows count on click. all working as designed.

## docker compose deployment (backend + frontend)

problem: backend and frontend were only runnable locally (venv + npm run dev). need both deployable via `docker compose up`.

what was built:
- `backend/Dockerfile` — python:3.13-slim, installs `requirements.txt`, runs via `gunicorn` (not the flask dev server) bound to 0.0.0.0:5000. build context is the repo root (not `./backend`) so it can also `COPY scripts /scripts` (the dataset generator) into the image.
- `frontend/Dockerfile` — multi-stage: `node:20-alpine` builds the vite production bundle (`npm run build`), then `nginx:alpine` serves the static `dist/` output. `frontend/nginx.conf` proxies `/api/*` to the `backend` service (container-to-container, by service name) and falls back to `index.html` for client-side routing (react-router).
- `docker-compose.yml` — added `backend` (depends on `db` being healthy via a `pg_isready` healthcheck) and `frontend` (depends on `backend`) services alongside the existing `db` service. `backend` exposes 5000 directly (handy for curl/debugging without going through nginx); `frontend` exposes 8080 → nginx's 80.
- `.dockerignore` at repo root — excludes `node_modules`, `.venv`, `__pycache__`, `.git` from the build context.

definition of done:
1. `docker compose up -d --build` brings up all 3 containers (`db`, `backend`, `frontend`) with no errors, `db` reports healthy before `backend` starts.
2. `curl http://localhost:5000/api/health` (direct to backend) returns `db_connected: true` with real merchant data.
3. `curl http://localhost:8080/api/health` (through the frontend's nginx proxy) returns the same result — confirms the nginx → backend proxy works.
4. `curl http://localhost:8080/` returns the React app's `index.html` (http 200).
5. A POST through the proxy (e.g. `/api/merchant-info`) actually writes to the db — confirms the full request path (browser → nginx → backend → postgres) works for writes, not just reads.
6. `GET /api/site-applications/clusters` through the proxy returns the expected cluster count (sanity check that the heavier endpoint also works end-to-end).

verification result: all 6 checks passed. tested with curl directly (steps 1-6 all green); ran a real POST to `/api/merchant-info` through the proxy, confirmed the row landed in postgres, then deleted the test row. existing seeded data (200k+ site_applications, 4003 merchants) survived the `db` container being recreated (the named volume `db_data` persists independently of the container).

note: seeding (`scripts/generate_dataset.py`) is not run automatically by `docker compose up` — it's a manual one-off step, since seeding is a dev/test data concern, not part of the deployed app's normal startup.

fixed: `docker compose exec backend python /scripts/generate_dataset.py --fixture` was failing with `ModuleNotFoundError: No module named 'app'` — the script's own `sys.path` manipulation assumes a `../backend` sibling directory that doesn't exist inside the container (the container only has `/app/app`, not `/backend/app`). fixed by adding `ENV PYTHONPATH=/app` to `backend/Dockerfile`, so the import resolves regardless of the script's own (host-oriented) path logic. rebuilt and re-ran the fixture seed inside the container — succeeded.

## clusters precision: fix the zoom→precision cliff (bbox-span-based grid sizing)

problem: the `precision = zoom // 3` formula (from the earlier fix) still has a cliff between zoom=2 (precision=0, ~111km grid) and zoom=3 (precision=1, ~11km grid). if the user's actual viewport at zoom=3 is still country/world-sized (not yet zoomed in), 11km cells slice it into thousands of cells again — same bug as before, just in a different zoom range. surfaced as "too many overlapping points when zoomed out" in the frontend map.

fix: derive grid precision from the *actual bbox span* instead of zoom, targeting ~20 cells across the wider dimension:
```python
TARGET_CELLS_ACROSS = 20

def compute_precision(min_lat, min_lng, max_lat, max_lng):
    span = max(max_lat - min_lat, max_lng - min_lng)
    cell_size = span / TARGET_CELLS_ACROSS
    precision = round(-math.log10(cell_size))
    return max(0, min(6, precision))
```
`zoom` is no longer used by the aggregation logic at all — grid size now scales continuously with whatever area is actually visible, so there's no zoom value where it suddenly jumps.

verification: re-tested the bbox that previously triggered the cliff (full 5-city span) at `zoom=3` (previously the cliff point) — now returns 12 clusters, identical to `zoom=2`. confirms the cliff is gone: same bbox now gives the same cluster count regardless of what zoom value the frontend happens to send.

### follow-up fix: degenerate bbox (`span <= 0`)

problem: `cell_size = span / TARGET_CELLS_ACROSS` followed by `math.log10(cell_size)` blows up with `ValueError: math domain error` when `span` is `0` — happens whenever `min_lat == max_lat` or `min_lng == max_lng` (a zero-area bbox, e.g. a map viewport collapsed to a single point, or a malformed request).

fix: guard before the log10 call and short-circuit to the finest grid (precision 6):
```python
def compute_precision(min_lat, min_lng, max_lat, max_lng):
    span = max(max_lat - min_lat, max_lng - min_lng)
    if span <= 0:
        return 6
    cell_size = span / TARGET_CELLS_ACROSS
    precision = round(-math.log10(cell_size))
    return max(0, min(6, precision))
```

## auto-seed on startup, without accumulating

problem: data only existed if someone manually ran `scripts/generate_dataset.py`. running it more than once kept adding more rows (merchants_count drifted from 2000 to 4000+ from repeated manual runs during testing) instead of staying at a fixed seeded size.

fix:
1. `scripts/generate_dataset.py`: added `--if-empty` flag — `seed()` now checks `session.query(Merchant).count() > 0` right after `create_all`, and exits early (no insert) if data already exists.
2. `backend/entrypoint.sh` (new): runs `python /scripts/generate_dataset.py --if-empty` (full 100k+ dataset) before `exec gunicorn ...`. `backend/Dockerfile`'s `ENTRYPOINT` now points at this script instead of running gunicorn directly.

verification: `docker compose down -v` (wipes the `db_data` volume) then `docker compose up -d --build` — backend auto-seeded the full dataset on first boot with no manual step (`merchants_count: 2000`, clean, not accumulated from prior runs). then `docker compose restart backend` — count stayed at exactly 2000 with identical `created_at` timestamps, confirming the second run skipped seeding instead of adding more rows.