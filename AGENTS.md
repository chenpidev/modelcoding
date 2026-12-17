# AGENTS

给在这个仓库里干活的 AI 助手（以及人）：

1. **先读 [instructions.md](instructions.md)**（工作手册：不变式、环境、目录、流程、约定、坑、下一步），
   再读 [README.md](README.md)（项目门面）。
2. **不要手改生成物**：`out/` 里的结果文件（`ir/`、`oracles/`、`scenarios/`、`trace_registry.json` 等）—— 改
   `model/RoomBooking.sysml` 后重跑 `tools/` 里的脚本。
3. 改完先验证：`.\.venv\Scripts\python.exe tools\run_pipeline.py`（确定性全链，约 1 分钟）。
4. 不要提交 `.env`、`.venv/`、`.gitnexus/`、`third_party/GitNexus/`（见 `.gitignore`）。
5. 研究路线（代码图谱 × 追溯链）见 `instructions.md` §7 与 `docs/research.md`；
   GitNexus 界面（模型追溯层）的集成说明见 `integrations/gitnexus/README.md`。
