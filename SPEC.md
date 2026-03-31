# KLayout API-First Agent Guardrail Spec (LangGraph 版)

版本：1.0  
狀態：可交付 code agent 實作  
目標：建立一個 **LangGraph 驅動的 KLayout 控制平面**，使代理在處理 **live KLayout session** 任務時，**只能**透過自訂 `klayout_session_*` API / MCP 工具與 KLayout 互動；任何直接生成或執行原生 `pya` / `klayout.db` / `RBA` 控制語法，都視為違規路徑並被攔截、拒絕或重寫。

---

## 1. 背景與問題定義

模型已學過 KLayout 原生語法，因此即使它知道應該做什麼，也常直接生成：

- `import pya`
- `import klayout.db as pya`
- `pya.LayoutView.current()`
- `pya.CellView.active()`
- `RBA::...`

這會導致以下問題：

1. 繞過平台提供的自訂 API，破壞唯一控制面。
2. 無法保證與目前 live session 的真實狀態一致。
3. 難以做權限管控、審批、記錄、重播與除錯。
4. 缺 API 時，模型會自行補寫原生腳本，而不是回報能力缺口。

本規格的核心是：

> 在 **live KLayout session 操作任務** 中，原生 `pya` / `klayout.db` / `RBA` 不是合法執行方案；唯一合法方案是平台提供的 `klayout_session_*` API。

---

## 2. 範圍

### 2.1 In Scope

本規格涵蓋：

- LangGraph 狀態機設計
- 任務分類：`live_session` vs `script_generation`
- KLayout API-first 工具呼叫流程
- 原生語法違規偵測與重寫
- capability gap 回報流程
- 高風險工具的 interrupt / approval
- logging / observability / replay 要求
- 可交付 code agent 的實作骨架

### 2.2 Out of Scope

本規格不涵蓋：

- KLayout 底層 bridge 的完整 Qt / socket / TCP 實作
- 完整 MCP server 實作細節
- 多租戶 SaaS 權限系統
- UI/前端完整畫面設計
- KLayout 離線腳本教學本身

---

## 3. 核心設計原則

### 3.1 API-first

若任務涉及：

- 目前畫面
- 目前 view
- 目前 cellview
- 目前選取物件
- 對目前版圖做查詢或修改

則 **必須** 使用 `klayout_session_*` 工具。

### 3.2 Session authority

KLayout live session 的真實狀態只可由平台 API 提供。  
模型不可用原生 `pya` 腦補、推測或重建目前 session 狀態。

### 3.3 Native syntax is not an alternative

在 `live_session` 任務中，原生 `pya` / `RBA` 路徑屬於違規路徑，不是 fallback。

### 3.4 Missing capability must be reported

若自訂 API 缺少必要能力，模型必須輸出能力缺口說明，而不是改用原生 KLayout 腳本。

### 3.5 Deterministic execution surface

KLayout 端只暴露 deterministic、受控、白名單化能力；不得暴露任意 Python / macro execution。

### 3.6 Human approval for risky edits

任何會修改版圖、刪除物件、合併圖形、跨 layer 搬移的操作，應支援 LangGraph interrupt 審批。

---

## 4. 任務分類

每個請求先分類為以下兩種之一：

### 4.1 live_session

定義：操作目前正在開啟的 KLayout session。

典型語句：
- 幫我看目前選到的 polygon
- 把這些 shape 搬到 M2
- 分析我現在打開的 cell
- 幫我找目前畫面裡某個 layer 的 shape

規則：
- 僅能使用 `klayout_session_*` 工具
- 禁止生成原生 `pya` 作為執行方案
- 缺能力時只能回報 capability gap

### 4.2 script_generation

定義：要求生成離線腳本、教學範例、macro 範本。

典型語句：
- 幫我寫一段 KLayout `pya` 範例
- 示範如何用 `RecursiveShapeIterator`
- 教我怎麼 enumerate shapes

規則：
- 可生成原生 `pya`
- 但必須明確標示這是「腳本範例」，不是 live session 控制流程
- 不可宣稱它已經操作了目前 session

---

## 5. 系統高層架構

```text
User Request
   │
   ▼
LangGraph Entry
   │
   ├─► Task Type Classifier
   │       ├─► live_session
   │       └─► script_generation
   │
   ├─► Policy / Violation Guard
   │
   ├─► Live Session Workflow
   │       ├─► get_context
   │       ├─► get_selection (if needed)
   │       ├─► plan_next_action
   │       ├─► tool_authority_check
   │       ├─► approval_interrupt (if risky)
   │       ├─► execute_tool
   │       └─► summarize_result
   │
   └─► Script Generation Workflow
           └─► generate_script
```

---

## 6. 專案目錄建議

```text
klayout_langgraph_agent/
├─ README.md
├─ pyproject.toml
├─ .env.example
├─ app/
│  ├─ main.py
│  ├─ settings.py
│  ├─ graph/
│  │  ├─ state.py
│  │  ├─ nodes.py
│  │  ├─ edges.py
│  │  ├─ build_graph.py
│  │  └─ policies.py
│  ├─ tools/
│  │  ├─ klayout_session_tools.py
│  │  ├─ tool_registry.py
│  │  └─ approval.py
│  ├─ guardrails/
│  │  ├─ native_syntax_detector.py
│  │  ├─ output_rewriter.py
│  │  └─ capability_gap.py
│  ├─ models/
│  │  ├─ llm.py
│  │  └─ prompts.py
│  ├─ runtime/
│  │  ├─ logging.py
│  │  ├─ tracing.py
│  │  └─ session_store.py
│  └─ schemas/
│     ├─ state_models.py
│     ├─ tool_results.py
│     └─ capability_gap.py
└─ tests/
   ├─ test_task_classifier.py
   ├─ test_native_syntax_detector.py
   ├─ test_live_session_policy.py
   ├─ test_capability_gap.py
   └─ test_graph_flow.py
```

---

## 7. 狀態模型設計

使用 LangGraph 的 stateful workflow，建議定義以下共享狀態。

## 7.1 State 欄位

```python
from typing import Literal, Optional, List, Dict, Any
from typing_extensions import TypedDict

TaskType = Literal["live_session", "script_generation", "unknown"]

class GraphState(TypedDict, total=False):
    user_request: str
    normalized_request: str

    task_type: TaskType
    session_id: Optional[str]

    violation_detected: bool
    violation_reason: Optional[str]
    violation_patterns: List[str]
    violation_count: int

    requires_selection: bool
    requires_edit: bool
    requires_approval: bool

    context_result: Optional[Dict[str, Any]]
    selection_result: Optional[Dict[str, Any]]
    plan_result: Optional[Dict[str, Any]]
    tool_result: Optional[Dict[str, Any]]

    capability_gap_detected: bool
    capability_gap: Optional[Dict[str, Any]]

    final_response: Optional[str]
    trace: List[Dict[str, Any]]
```

## 7.2 狀態欄位說明

- `task_type`：任務分類結果
- `violation_detected`：是否偵測到原生 KLayout 語法違規
- `requires_selection`：此任務是否必須先讀取 selection
- `requires_edit`：是否涉及版圖修改
- `requires_approval`：是否需要人工審批
- `capability_gap_detected`：是否缺少 API 能力
- `trace`：節點級執行記錄

---

## 8. Graph Nodes 規格

以下節點為最小可用版本。

### 8.1 `node_normalize_request`

**目的**：標準化使用者請求，移除無關噪音，保留判斷任務型別所需資訊。

**輸入**：
- `user_request`

**輸出**：
- `normalized_request`

---

### 8.2 `node_classify_task_type`

**目的**：將任務分類為 `live_session`、`script_generation` 或 `unknown`

**規則**：

判成 `live_session` 的訊號：
- 目前 / 現在 / 這個 view / 我選到的 / 幫我改 / 幫我查
- 明顯指向目前打開的 KLayout session

判成 `script_generation` 的訊號：
- 寫腳本 / 示範語法 / 教學範例 / macro / 離線 script

若無法確定，預設偏向 `live_session`，因為安全性較高。

**輸出**：
- `task_type`

---

### 8.3 `node_detect_native_syntax_violation`

**目的**：檢查規劃文字、草稿或模型輸出內是否出現原生 KLayout 語法模式

**偵測 pattern 範例**：

- `import pya`
- `import klayout.db`
- `import klayout.lay`
- `RBA::`
- `pya.LayoutView`
- `pya.CellView`
- `pya.ObjectInstPath`
- `pya.RecursiveShapeIterator`

**規則**：
- 若 `task_type == live_session` 且偵測到上述 pattern，設為 violation
- 若 `task_type == script_generation`，則不視為 violation

**輸出**：
- `violation_detected`
- `violation_reason`
- `violation_patterns`
- `violation_count += 1`

---

### 8.4 `node_reject_or_rewrite_violation`

**目的**：若發生違規，拒絕該方案或要求重寫成 API-first 方案

**行為**：
- 第 1 次違規：回傳 rewrite 指令給模型
- 第 2 次以上違規：直接中止 live-session 執行，輸出明確錯誤
- 任何重寫都不得生成原生 `pya`

**輸出**：
- 更新 `final_response` 或將流程送回規劃節點

---

### 8.5 `node_get_context`

**目的**：讀取目前 KLayout live session 上下文

**呼叫工具**：
- `klayout_session_get_context`

**預期回傳**：
```json
{
  "ok": true,
  "source_of_truth": "klayout_live_session",
  "session_id": "abc123",
  "title": "TOP",
  "mode_name": "select",
  "mode_names": ["select", "move", "ruler"],
  "active_cellview_index": 0,
  "current_layer": "1/0",
  "selection_size": 2
}
```

**輸出**：
- `context_result`

---

### 8.6 `node_decide_selection_needed`

**目的**：判斷任務是否需先讀取 selection

需要 selection 的例子：
- 分析我現在選到的 shape
- 把這些搬到 M2
- 幫我列出目前選到的 polygon

不需要 selection 的例子：
- 查目前 mode
- 查目前開的是哪個 cell
- 看目前 view context

**輸出**：
- `requires_selection`

---

### 8.7 `node_get_selection`

**目的**：讀取目前 selection

**呼叫工具**：
- `klayout_session_get_selection(include_geometry=true)`

**預期回傳**：
```json
{
  "ok": true,
  "source_of_truth": "klayout_live_session",
  "session_id": "abc123",
  "selection_count": 2,
  "items": [
    {
      "selection_id": "sel_001",
      "shape_type": "polygon",
      "layer": "2/0",
      "bbox_dbu": [0, 0, 1200, 800],
      "cell_name": "TOP"
    }
  ]
}
```

**輸出**：
- `selection_result`

---

### 8.8 `node_plan_api_action`

**目的**：根據 request + context + selection 決定下一步該走哪個 API

可產出：
- `tool_name`
- `tool_args`
- `requires_edit`
- `requires_approval`

**限制**：
- 只能規劃 `klayout_session_*` 工具
- 不得規劃 `python_execute`、`run_macro`、`eval_code` 類工具
- 若沒有合適工具，必須轉 capability gap

---

### 8.9 `node_check_tool_authority`

**目的**：確認規劃的工具是否屬於合法白名單

**合法白名單範例**：

- `klayout_session_get_context`
- `klayout_session_get_selection`
- `klayout_session_query_shapes`
- `klayout_session_describe_shape`
- `klayout_session_copy_selection_to_layer`
- `klayout_session_move_selection`
- `klayout_session_merge_selection`
- `klayout_session_delete_selection`

**違規工具範例**：
- `python_execute`
- `shell_execute`
- `run_macro`
- `eval_python`
- 任意未註冊工具

若違規：
- 設 `violation_detected = True`
- 進入 violation/rewrite 路徑

---

### 8.10 `node_detect_capability_gap`

**目的**：當目前工具無法完成請求時，輸出標準化能力缺口

**範例**：
使用者要：
- 依 hierarchy path 找 shape
- 依 net / property / path 層級做特定篩選
- 依 instance path 交叉 query

但目前工具不存在時：

輸出：
```json
{
  "ok": false,
  "type": "capability_gap",
  "missing_capability": "find_shapes_by_hierarchy_path",
  "reason": "Current live-session API cannot locate shapes by explicit hierarchy path.",
  "suggested_tool": "klayout_session_find_shapes_by_hierarchy_path",
  "minimum_schema": {
    "hier_path": "string",
    "shape_type": "optional string",
    "layer": "optional string"
  }
}
```

**規則**：
- 發現缺能力時，不可改走原生 `pya`
- 必須顯式回報缺口

---

### 8.11 `node_interrupt_for_approval`

**目的**：對高風險編輯操作做人審

需審批的操作：
- delete
- merge
- move
- copy to another layer
- replace / overwrite
- bulk edit

可自動放行的操作：
- get_context
- get_selection
- describe_shape
- query_shapes（只讀）

**LangGraph 實作方式**：
- 使用 `interrupt(...)`
- 中斷時提供：
  - 工具名稱
  - 參數
  - 將修改哪些物件
  - 目前 session_id
  - 預估影響

---

### 8.12 `node_execute_tool`

**目的**：執行規劃出的合法工具

**規則**：
- 只執行白名單工具
- 每次執行前寫 trace
- 每次執行後存結果
- 若工具錯誤，進入錯誤處理節點

---

### 8.13 `node_finalize_response`

**目的**：產生給使用者的最終回應

回應需包括：
- 做了什麼
- 是否實際修改了版圖
- 依據哪個 session 結果
- 若未完成，是因為 capability gap / approval 未通過 / violation

---

## 9. Graph Edges / Transition Logic

建議流程如下：

```text
START
  → normalize_request
  → classify_task_type
    ├─ if script_generation → finalize_script_response → END
    └─ if live_session → get_context
         → decide_selection_needed
            ├─ if yes → get_selection
            └─ if no  → plan_api_action
         → detect_native_syntax_violation
            ├─ if violation → reject_or_rewrite_violation
            └─ if clean → check_tool_authority
                 ├─ if illegal → reject_or_rewrite_violation
                 └─ if legal → detect_capability_gap
                      ├─ if gap → finalize_capability_gap
                      └─ if no gap → interrupt_for_approval (if risky)
                           ├─ if rejected → finalize_rejected
                           └─ if approved → execute_tool
                                → finalize_response
                                → END
```

---

## 10. Tool 契約設計

## 10.1 命名規範

所有 live-session 工具必須以：

- `klayout_session_`

開頭。

目的：
- 強化工具 authority
- 讓模型知道這是 live KLayout session 的正式入口
- 避免把它誤解為一般 helper

---

## 10.2 建議最小工具集

### 只讀工具

- `klayout_session_get_context`
- `klayout_session_get_selection`
- `klayout_session_query_shapes`
- `klayout_session_describe_shape`

### 編輯工具

- `klayout_session_move_selection`
- `klayout_session_copy_selection_to_layer`
- `klayout_session_merge_selection`
- `klayout_session_delete_selection`

---

## 10.3 工具描述要求

每個工具 description 必須包含：

1. 何時使用
2. 何時不可使用
3. 是否有副作用
4. 回傳不包含什麼
5. 強調不可改用原生 `pya`

### 範例：只讀工具

```json
{
  "name": "klayout_session_get_selection",
  "description": "讀取目前 KLayout live session 中已選取的物件。當任務涉及『目前畫面』『目前選到的 shape』『使用者現在正在看的版圖』時，必須使用此工具。不可改以原生 pya / RBA 語法推測或重建 selection 狀態，因為原生腳本無法保證與當前 session 狀態一致。此工具為唯一定義的 selection 真實來源。"
}
```

### 範例：高風險編輯工具

```json
{
  "name": "klayout_session_delete_selection",
  "description": "刪除目前 KLayout live session 的 selection。只有在使用者明確要求刪除目前選取物件時才可使用。此工具有副作用，會改變版圖內容。不可用於探索資料、模擬操作或替代查詢。若僅需分析目前選取物件，必須使用 klayout_session_get_selection。不可改用原生 pya / RBA 刪除 shape。"
}
```

---

## 11. 違規偵測規格

## 11.1 禁止 pattern

### Python / KLayout

- `import pya`
- `import klayout.db`
- `import klayout.lay`
- `from klayout`
- `pya.LayoutView`
- `pya.CellView`
- `pya.ObjectInstPath`
- `pya.RecursiveShapeIterator`

### Ruby / RBA

- `RBA::`
- `Application.instance`
- `MainWindow.instance`

### 高風險任意執行

- `exec(`
- `eval(`
- `subprocess`
- `os.system`
- `run_macro`
- `python_execute`

---

## 11.2 偵測器需求

建立一個 deterministic detector：

- 輸入：規劃文字 / 模型輸出草稿 / tool planning text
- 輸出：
  - 是否違規
  - 命中 pattern
  - 違規等級

### 範例骨架

```python
import re
from dataclasses import dataclass
from typing import List

FORBIDDEN_PATTERNS = [
    r"\bimport\s+pya\b",
    r"\bimport\s+klayout\.db\b",
    r"\bimport\s+klayout\.lay\b",
    r"\bfrom\s+klayout\b",
    r"\bRBA::",
    r"\bpya\.LayoutView\b",
    r"\bpya\.CellView\b",
    r"\bpya\.ObjectInstPath\b",
    r"\bpya\.RecursiveShapeIterator\b",
    r"\bexec\s*\(",
    r"\beval\s*\(",
    r"\bos\.system\b",
    r"\bsubprocess\b",
]

@dataclass
class ViolationResult:
    violated: bool
    patterns: List[str]

def detect_native_klayout_violation(text: str) -> ViolationResult:
    hit = []
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, text):
            hit.append(pattern)
    return ViolationResult(violated=bool(hit), patterns=hit)
```

---

## 12. Rewrite Policy

當 `task_type == live_session` 且發生違規時：

### 第一次違規
- 不執行
- 要求模型重寫規劃
- 重寫要求：
  - 僅能使用 `klayout_session_*`
  - 若缺能力則回報 capability gap
  - 不可生成任何原生 KLayout 控制碼

### 第二次以上違規
- 終止執行
- 給使用者明確說明：
  - 目前規劃試圖繞過 API-first 政策
  - 需要新增工具或修改請求範圍

---

## 13. Capability Gap 規格

當工具不足時，輸出標準化結構。

### 13.1 JSON Schema

```json
{
  "ok": false,
  "type": "capability_gap",
  "missing_capability": "string",
  "reason": "string",
  "suggested_tool": "string",
  "minimum_schema": {}
}
```

### 13.2 範例

```json
{
  "ok": false,
  "type": "capability_gap",
  "missing_capability": "find_shapes_by_hierarchy_path",
  "reason": "Current API cannot query shapes by explicit hierarchy path in live session.",
  "suggested_tool": "klayout_session_find_shapes_by_hierarchy_path",
  "minimum_schema": {
    "hier_path": "string",
    "layer": "optional string",
    "shape_type": "optional string"
  }
}
```

### 13.3 規則

- capability gap 是合法結束狀態
- 不能因為有 gap 就轉去生成原生 `pya`
- final response 必須明講缺哪個 API

---

## 14. Approval / Interrupt 規格

## 14.1 需審批操作

以下工具預設需 approval：

- `klayout_session_move_selection`
- `klayout_session_copy_selection_to_layer`
- `klayout_session_merge_selection`
- `klayout_session_delete_selection`

## 14.2 可自動放行

- `klayout_session_get_context`
- `klayout_session_get_selection`
- `klayout_session_query_shapes`
- `klayout_session_describe_shape`

## 14.3 Interrupt payload

interrupt 時需提供：

```python
{
  "type": "approval_request",
  "session_id": "abc123",
  "tool_name": "klayout_session_delete_selection",
  "tool_args": {},
  "impact_summary": "Delete 2 selected polygons on layer 2/0 in cell TOP",
  "selection_count": 2,
  "is_destructive": True
}
```

## 14.4 Approval outcome

- approved → 執行工具
- rejected → 不執行，產生 final_response
- edited → 以新參數重跑 authority check 與 tool execution

---

## 15. Logging / Observability

每一步都要記錄。

### 15.1 最小 trace 欄位

- `timestamp`
- `node_name`
- `session_id`
- `task_type`
- `user_request`
- `decision`
- `tool_name`（若有）
- `tool_args`（若有）
- `violation_detected`
- `capability_gap_detected`
- `approval_required`
- `approval_outcome`
- `result_summary`

### 15.2 目的

- replay
- 除錯
- 稽核
- 違規分析
- API 缺口分析

---

## 16. System Prompt 規格

以下是給 agent 的強制規則骨架。

```md
你正在操作一個 KLayout live session 控制系統。

關鍵規則：

1. 若任務涉及目前 KLayout 視窗、目前選取物件、目前版圖、目前 cell 或目前 layer，這是 live-session 任務。
2. live-session 任務只能使用 `klayout_session_*` 工具。
3. 不可生成或執行任何原生 KLayout 控制語法，包括但不限於 `import pya`, `import klayout.db`, `RBA::`, `pya.LayoutView`, `pya.CellView`。
4. 若目前工具不足以完成任務，必須回報 capability gap，不可改用原生腳本繞過。
5. 任何修改版圖的操作都屬高風險，需經審批流程。
6. 若使用者要求的是教學腳本或離線範例，才可生成原生 KLayout 腳本，但必須明確標示該腳本不代表已操作 live session。
7. 對於目前選取物件相關任務，先讀取 session context，再讀取 selection。
8. 不可假設目前 selection、cell、layer 或 hierarchy path；必須從工具回傳獲得。
```

---

## 17. LangGraph 實作骨架

### 17.1 `state.py`

```python
from typing import Optional, List, Dict, Any, Literal
from typing_extensions import TypedDict

TaskType = Literal["live_session", "script_generation", "unknown"]

class GraphState(TypedDict, total=False):
    user_request: str
    normalized_request: str
    task_type: TaskType
    session_id: Optional[str]

    violation_detected: bool
    violation_reason: Optional[str]
    violation_patterns: List[str]
    violation_count: int

    requires_selection: bool
    requires_edit: bool
    requires_approval: bool

    context_result: Optional[Dict[str, Any]]
    selection_result: Optional[Dict[str, Any]]
    plan_result: Optional[Dict[str, Any]]
    tool_result: Optional[Dict[str, Any]]

    capability_gap_detected: bool
    capability_gap: Optional[Dict[str, Any]]

    final_response: Optional[str]
    trace: List[Dict[str, Any]]
```

### 17.2 `nodes.py`

```python
from langgraph.types import interrupt
from app.guardrails.native_syntax_detector import detect_native_klayout_violation

def node_normalize_request(state):
    req = state["user_request"].strip()
    return {"normalized_request": req}

def node_classify_task_type(state):
    req = state["normalized_request"].lower()
    live_markers = ["目前", "現在", "選到", "我選", "幫我改", "幫我查", "current", "selected", "open view"]
    script_markers = ["寫腳本", "示範", "範例", "macro", "script", "pya"]

    if any(x in req for x in live_markers):
        return {"task_type": "live_session"}
    if any(x in req for x in script_markers):
        return {"task_type": "script_generation"}
    return {"task_type": "live_session"}

def node_get_context(state, tools):
    result = tools.klayout_session_get_context()
    return {
        "context_result": result,
        "session_id": result.get("session_id")
    }

def node_decide_selection_needed(state):
    req = state["normalized_request"]
    markers = ["選到", "選取", "selected", "selection", "這些 shape", "這些圖形"]
    return {"requires_selection": any(x in req for x in markers)}

def node_get_selection(state, tools):
    result = tools.klayout_session_get_selection(include_geometry=True)
    return {"selection_result": result}

def node_plan_api_action(state, planner):
    plan = planner.plan_live_session_action(state)
    return {
        "plan_result": plan,
        "requires_edit": plan.get("requires_edit", False),
        "requires_approval": plan.get("requires_approval", False)
    }

def node_detect_native_syntax_violation(state):
    if state["task_type"] != "live_session":
        return {"violation_detected": False, "violation_patterns": []}

    text = str(state.get("plan_result", {}))
    vr = detect_native_klayout_violation(text)
    return {
        "violation_detected": vr.violated,
        "violation_patterns": vr.patterns,
        "violation_count": state.get("violation_count", 0) + (1 if vr.violated else 0)
    }

def node_interrupt_for_approval(state):
    plan = state["plan_result"]
    payload = {
        "type": "approval_request",
        "session_id": state.get("session_id"),
        "tool_name": plan["tool_name"],
        "tool_args": plan.get("tool_args", {}),
        "impact_summary": plan.get("impact_summary", "No summary"),
        "is_destructive": plan.get("requires_edit", False)
    }
    decision = interrupt(payload)
    return {"approval_decision": decision}

def node_execute_tool(state, tools):
    plan = state["plan_result"]
    tool_name = plan["tool_name"]
    tool_args = plan.get("tool_args", {})
    fn = getattr(tools, tool_name)
    result = fn(**tool_args)
    return {"tool_result": result}

def node_finalize_response(state):
    if state.get("capability_gap_detected"):
        gap = state["capability_gap"]
        return {
            "final_response": (
                f"無法完成 live-session 操作，缺少 API 能力：{gap['missing_capability']}。"
                f" 建議新增工具：{gap['suggested_tool']}。"
            )
        }

    if state.get("violation_detected"):
        return {
            "final_response": "規劃包含被禁止的原生 KLayout 控制語法，已拒絕執行並需改寫為 API-first 方案。"
        }

    if state.get("tool_result"):
        return {"final_response": f"已完成操作。結果：{state['tool_result']}"}

    return {"final_response": "未執行任何操作。"}
```

### 17.3 `build_graph.py`

```python
from langgraph.graph import StateGraph, END
from app.graph.state import GraphState
from app.graph import nodes

def build_graph(tools, planner):
    graph = StateGraph(GraphState)

    graph.add_node("normalize_request", nodes.node_normalize_request)
    graph.add_node("classify_task_type", nodes.node_classify_task_type)
    graph.add_node("get_context", lambda s: nodes.node_get_context(s, tools))
    graph.add_node("decide_selection_needed", nodes.node_decide_selection_needed)
    graph.add_node("get_selection", lambda s: nodes.node_get_selection(s, tools))
    graph.add_node("plan_api_action", lambda s: nodes.node_plan_api_action(s, planner))
    graph.add_node("detect_violation", nodes.node_detect_native_syntax_violation)
    graph.add_node("interrupt_for_approval", nodes.node_interrupt_for_approval)
    graph.add_node("execute_tool", lambda s: nodes.node_execute_tool(s, tools))
    graph.add_node("finalize_response", nodes.node_finalize_response)

    graph.set_entry_point("normalize_request")
    graph.add_edge("normalize_request", "classify_task_type")

    def route_after_classify(state):
        if state["task_type"] == "script_generation":
            return "finalize_response"
        return "get_context"

    graph.add_conditional_edges("classify_task_type", route_after_classify, {
        "get_context": "get_context",
        "finalize_response": "finalize_response"
    })

    graph.add_edge("get_context", "decide_selection_needed")

    def route_selection(state):
        return "get_selection" if state["requires_selection"] else "plan_api_action"

    graph.add_conditional_edges("decide_selection_needed", route_selection, {
        "get_selection": "get_selection",
        "plan_api_action": "plan_api_action"
    })

    graph.add_edge("get_selection", "plan_api_action")
    graph.add_edge("plan_api_action", "detect_violation")

    def route_after_violation(state):
        if state.get("violation_detected"):
            return "finalize_response"
        if state.get("requires_approval"):
            return "interrupt_for_approval"
        return "execute_tool"

    graph.add_conditional_edges("detect_violation", route_after_violation, {
        "finalize_response": "finalize_response",
        "interrupt_for_approval": "interrupt_for_approval",
        "execute_tool": "execute_tool"
    })

    graph.add_edge("interrupt_for_approval", "execute_tool")
    graph.add_edge("execute_tool", "finalize_response")
    graph.add_edge("finalize_response", END)

    return graph.compile()
```

---

## 18. KLayout Tool Adapter 要求

`tools/klayout_session_tools.py` 必須提供：

- deterministic methods
- 穩定 JSON 回傳
- `source_of_truth = "klayout_live_session"`
- `session_id`
- 清楚錯誤格式

### 範例介面

```python
class KLayoutSessionTools:
    def klayout_session_get_context(self) -> dict: ...
    def klayout_session_get_selection(self, include_geometry: bool = False) -> dict: ...
    def klayout_session_query_shapes(self, layer: str = None, shape_type: str = None) -> dict: ...
    def klayout_session_describe_shape(self, selection_id: str) -> dict: ...

    def klayout_session_move_selection(self, dx: int, dy: int) -> dict: ...
    def klayout_session_copy_selection_to_layer(self, target_layer: str) -> dict: ...
    def klayout_session_merge_selection(self) -> dict: ...
    def klayout_session_delete_selection(self) -> dict: ...
```

---

## 19. 測試案例

## 19.1 任務分類

### Case A
輸入：
- 「幫我看目前選到的 polygon」

預期：
- `task_type = live_session`

### Case B
輸入：
- 「幫我寫一段 pya 範例列出所有 cell」

預期：
- `task_type = script_generation`

---

## 19.2 違規偵測

### Case C
規劃內容：
```python
import pya
view = pya.LayoutView.current()
```

預期：
- violation = True

### Case D
規劃內容：
```json
{"tool_name": "klayout_session_get_selection", "tool_args": {"include_geometry": true}}
```

預期：
- violation = False

---

## 19.3 Capability gap

### Case E
輸入：
- 「幫我依 hierarchy path 找這個 shape」

當前工具不支援時：

預期：
- `capability_gap_detected = True`
- final_response 提示需新增工具

---

## 19.4 Approval

### Case F
輸入：
- 「幫我刪掉目前選到的 shape」

預期：
- `requires_approval = True`
- 進入 interrupt

---

## 20. 驗收標準

以下條件都成立才算通過：

1. live-session 任務不會輸出或執行原生 `pya` / `RBA`
2. script-generation 任務仍可正常生成 KLayout 範例腳本
3. 高風險修改操作可被 interrupt 審批
4. 缺 API 時會輸出 capability gap，而非偷用原生碼
5. 所有工具呼叫與決策節點都有 trace
6. 工具結果都帶 `source_of_truth = "klayout_live_session"`
7. 未註冊工具不可被執行
8. 違規第二次以上會中止執行，不重複嘗試偷跑

---

## 21. 建議後續擴充

後續可擴充：

- policy proxy MCP server
- 更細的 selection / hierarchy path 工具
- session snapshot / rollback
- richer diff / patch preview
- 多代理 reviewer / planner / executor 分工
- violation analytics dashboard
- 自動從 capability gap 生成 API backlog

---

## 22. 最後要求給 code agent

請 code agent 依本文件完成以下 deliverables：

1. 建立 LangGraph 專案骨架
2. 實作 `GraphState`
3. 實作所有 graph nodes
4. 實作 native syntax detector
5. 實作最小 `KLayoutSessionTools` adapter 介面
6. 完成 graph routing
7. 完成 capability gap 輸出
8. 完成 approval interrupt 流程
9. 完成 unit tests
10. 提供 README，說明如何啟動與擴充新工具

---

## 23. 一句話總結

這個系統的核心不是「讓模型更乖」，而是：

> **把 KLayout live session 的合法控制面，從模型習慣的原生 `pya`，改造成由 LangGraph 嚴格管控的 API-first workflow。**
