# KLayout API-First Agent（電路守門員）

LangGraph 驅動的 KLayout 控制平面，確保 Agent 在處理 live KLayout session 任務時，只能透過 `klayout_session_*` API 工具互動，杜絕原生 `pya`/`RBA` 語法。

## 專案根據

[KLayout_LangGraph_API_First_Guardrail_Spec.md](./SPEC.md) 開發

## 目錄結構

```
KLayout-API-First-Agent/
├── README.md
├── SPEC.md
├── pyproject.toml
├── .venv/                    # Python 虛擬環境
├── app/
│   ├── __init__.py
│   ├── main.py               # CLI 入口
│   ├── graph/
│   │   ├── state.py         # GraphState 定義
│   │   ├── nodes.py         # 所有 Node 實作
│   │   ├── edges.py         # Edge 路由邏輯
│   │   └── build_graph.py   # Graph 建構
│   ├── tools/
│   │   ├── klayout_session_tools.py  # KLayout Session Tools 介面
│   │   └── approval.py      # Approval 審批系統
│   ├── guardrails/
│   │   ├── native_syntax_detector.py # 原生語法違規偵測
│   │   └── capability_gap.py        # 能力缺口偵測
│   ├── models/
│   │   └── prompts.py       # System Prompt
│   └── runtime/
│       └── logging.py        # Trace Logging
├── docs/
│   └── klayout_gui_tcp_server.py  # 僅供參考，內部函式皆已通過單元測試
└── tests/
    ├── test_native_syntax_detector.py
    ├── test_task_classifier.py
    └── test_live_session_policy.py
```

## 快速開始

### 1. 啟動虛擬環境

```bash
cd /home/istale/.openclaw/workspace-coding-agent/projects/KLayout-API-First-Agent
source .venv/bin/activate
```

### 2. 執行 Agent

```bash
# 查看目前選取的物件
python -m app.main "幫我看目前選到的 polygon"

# 刪除目前選取的物件（需要審批）
python -m app.main "幫我刪掉目前選到的 shape"

# 查詢目前 session 狀態
python -m app.main "查目前 mode"

# 生成腳本範例（允許原生 pya）
python -m app.main "幫我寫一段 pya 範例列出所有 cell"
```

### 3. 執行測試

```bash
pytest tests/ -v
```

## 核心設計原則

1. **API-first**：Live session 操作只能使用 `klayout_session_*` 工具
2. **Session Authority**：Session 狀態只能從 API 取得，不可腦補
3. **Native Syntax Violation**：原生 `pya`/`RBA` 在 live_session 任務中屬違規
4. **Capability Gap Reporting**：工具不足時回報 gap，不偷用原生碼
5. **Human Approval**：高風險操作（刪除、搬移等）需人工審批

## 工具清單

### 只讀工具（自動放行）
- `klayout_session_get_context` - 取得 session 上下文
- `klayout_session_get_selection` - 取得目前選取
- `klayout_session_query_shapes` - 查詢符合條件的 shapes
- `klayout_session_describe_shape` - 描述特定 shape 詳細資訊

### 編輯工具（需審批）
- `klayout_session_move_selection` - 移動選取物件
- `klayout_session_copy_selection_to_layer` - 複製到指定 layer
- `klayout_session_merge_selection` - 合併選取 shapes
- `klayout_session_delete_selection` - 刪除選取物件

## 擴充新工具

1. 在 `app/tools/klayout_session_tools.py` 的 `KLayoutSessionTools` 類別中新增方法
2. 在 `app/tools/approval.py` 的 `REQUIRE_APPROVAL_TOOLS` 或 `AUTO_APPROVED_TOOLS` 中註冊
3. 在 `app/graph/nodes.py` 的 `node_plan_api_action` 中新增規劃邏輯
4. 新增對應測試

## 禁止的 Pattern

### Python/KLayout
- `import pya`
- `import klayout.db`
- `pya.LayoutView`
- `pya.CellView`
- 等等...

### Ruby/RBA
- `RBA::`
- `Application.instance`
- 等等...

### 高風險執行
- `exec(`
- `eval(`
- `subprocess`
- `os.system`
