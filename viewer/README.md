# viewer —— 可交互追溯图

用浏览器直接打开 `index.html`（无需起服务，离线可用）。

- 图中节点：`需求 → 约束 → 独立判据 → 工件（函数）`，以及 `场景`、代码层被调函数 `_new_id`。
- 边：`has_constraint`、`compiled_to`、`binds`、`has_scenario`、`calls`（虚线）；`verifies` / `implements` 为反向关系，默认隐藏，可在顶部勾选。
- 顶部按类型筛选；点节点 → 右侧显示类型、`file` / `line`（判据与工件）、全部邻居。
- 数据：`graph-data.js`（由 `tools/trace_graph_export.py` 从 `out/trace_graph.json` 生成，**勿手改**）。
- `vendor/vis-network.min.js`：vis-network 9.1.9（MIT / Apache-2.0，取自 unpkg），本地化以便离线。
- 重新生成：`.\.venv\Scripts\python.exe tools\trace_graph_export.py`。

关联文件：静态四层图 `docs/assets/traceability-chain-meeting-room.*`；截图 `docs/assets/viewer-screenshot.png`。
