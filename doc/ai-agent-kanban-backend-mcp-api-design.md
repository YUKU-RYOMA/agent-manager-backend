# AIエージェント協働タスク管理アプリ バックエンド・MCP設計書

## 1. 目的

フロントエンドから受けたTask操作、Agent実行要求、承認処理を提供するAPIサーバーと、ユーザーが作成するPython製MCP Serverを接続するAgent実行基盤を設計する。

## 2. 技術方針

### MVP・サービス初期

```text
API Server       Python / FastAPI
Agent Worker     Python
MCP Server       Python
Database         PostgreSQL
Queue            Redis + Celery または Dramatiq
ORM              SQLAlchemy
Validation       Pydantic
API Contract     OpenAPI
```

### スケール後

```text
業務API          Java / Spring Bootへ段階移行可能
Agent Worker     Pythonのまま継続
MCP Server       Pythonのまま継続
Queue            Redis継続またはKafkaへ拡張
```

APIとWorkerをHTTP・Queue・DBイベントで分離し、FastAPIからSpring Bootへ置き換えられる境界を作る。

## 3. システム構成

```text
React + Vite Frontend
        │ HTTPS / SSE
        ▼
FastAPI API Server
        ├─ Task / Board / Agent / Inbox API
        ├─ Auth / Permission
        ├─ Execution Request API
        └─ Activity Log API
        │
        ▼
Redis Queue
        │
        ▼
Python Agent Worker
        ├─ Agent Runtime
        ├─ Capability Checker
        ├─ MCP Client
        └─ Activity Writer
        │
        ▼
Python MCP Server
```

API ServerはAgentを直接実行しない。長時間処理、再試行、キャンセル、同時実行制御はWorkerが担当する。

## 4. MCP連携モデル

アプリケーション側はMCP Clientとして動作し、ユーザーが作成したPython製MCP Serverへ接続する。

```text
Agent
├─ Instructions
├─ 利用可能なMCP Connection
├─ Capability
└─ 実行ポリシー

MCP Connection
├─ name
├─ transport
├─ endpointまたはcommand
├─ authentication reference
└─ allowed tools
```

MCP Serverは、Web検索、GitHub、Notion、ファイル操作などのドメイン機能をToolとして提供する。Agent Runtimeは、AgentのInstructionsと許可されたToolを組み合わせて実行する。

## 5. Agent実行フロー

1. HumanがTaskにAgentを割り当てる
2. フロントエンドが実行要求をAPIへ送る
3. APIがAgent状態、Task権限、Capability、承認状態を検証する
4. APIが実行ジョブをQueueへ登録する
5. Workerがジョブを取得し、実行開始Activityを記録する
6. WorkerがMCP Client経由でMCP Serverへ接続する
7. Tool呼び出し、進捗、判断、成果物をActivity Logへ記録する
8. 子Taskが必要ならInboxへ提案を登録する
9. 完了時はTaskをReviewへ移し、実行結果を保存する
10. 失敗時はエラー、再試行回数、原因をActivity Logへ記録する

## 6. 実行状態

```text
queued
  ↓
running ──> waiting_for_approval ──> running
  │  ├─> completed
  │  ├─> failed
  │  └─> cancelled
```

実行には`idempotency_key`を付与し、同じ要求による重複実行と重複Task作成を防止する。

## 7. API設計

### Task / Board

```http
GET    /api/v1/workspaces/{workspace_id}
GET    /api/v1/boards/{board_id}
POST   /api/v1/boards
PATCH  /api/v1/boards/{board_id}
GET    /api/v1/boards/{board_id}/tasks
POST   /api/v1/tasks
GET    /api/v1/tasks/{task_id}
PATCH  /api/v1/tasks/{task_id}
POST   /api/v1/tasks/{task_id}/move
```

### Agent / MCP Connection

```http
GET    /api/v1/workspaces/{workspace_id}/agents
POST   /api/v1/agents
PATCH  /api/v1/agents/{agent_id}
POST   /api/v1/agents/{agent_id}/pause
GET    /api/v1/workspaces/{workspace_id}/mcp-connections
POST   /api/v1/mcp-connections
PATCH  /api/v1/mcp-connections/{connection_id}
POST   /api/v1/mcp-connections/{connection_id}/test
```

### Execution

```http
POST   /api/v1/tasks/{task_id}/executions
GET    /api/v1/executions/{execution_id}
POST   /api/v1/executions/{execution_id}/cancel
POST   /api/v1/executions/{execution_id}/retry
GET    /api/v1/tasks/{task_id}/executions
```

### Activity / Inbox

```http
GET    /api/v1/tasks/{task_id}/activities
POST   /api/v1/tasks/{task_id}/activities
GET    /api/v1/workspaces/{workspace_id}/inbox
POST   /api/v1/inbox/{item_id}/approve
POST   /api/v1/inbox/{item_id}/reject
```

### Realtime

```http
GET /api/v1/workspaces/{workspace_id}/events
```

MVPはSSEを第一候補とし、必要になった場合にWebSocketへ拡張する。イベントには`event_id`、`event_type`、`workspace_id`、`entity_id`、`occurred_at`を含める。

## 8. データモデル

主要テーブル:

```text
workspaces
workers
agents
mcp_connections
agent_mcp_connections
boards
board_columns
tasks
activities
executions
execution_tool_calls
inbox_items
capabilities
```

`activities`は追記型とし、Task変更、Agent実行、MCP Tool呼び出し、承認判断を監査可能にする。

### Executionの例

```text
executions
├─ id
├─ task_id
├─ agent_id
├─ status
├─ idempotency_key
├─ requested_by_worker_id
├─ started_at
├─ finished_at
├─ error_code
└─ error_message
```

## 9. Capabilityと承認

Capability例:

```text
read_web
read_repository
write_repository
create_child_task
update_task_status
create_artifact
send_external_message
delete_resource
```

実効権限は、Workspace、Agent、Taskの制限を組み合わせて決定する。外部書き込み、送信、削除、公開操作はHuman承認を必須にする。

MCP Tool呼び出し前に以下を検証する。

- AgentがToolを利用可能か
- ToolがCapabilityに対応しているか
- Taskの承認状態が十分か
- 入力値が許可された形式か
- タイムアウト・実行予算を超えていないか

## 10. MCP Serverの設計方針

- Pythonで実装する
- ドメイン単位に独立したMCP Serverとして分割する
- Tool名、入力Schema、出力Schemaを明示する
- 認証情報をToolの引数に含めない
- 破壊的Toolは明示的に分類する
- Tool実行結果に秘密情報を含めない
- API側でTool呼び出し履歴を保存する

例:

```text
mcp-servers/
├─ web-search-server/
├─ github-server/
├─ notion-server/
└─ custom-domain-server/
```

## 11. ディレクトリ構成

### API Server

```text
api-server/
├─ app/
│  ├─ main.py
│  ├─ api/
│  ├─ schemas/
│  ├─ services/
│  ├─ repositories/
│  ├─ permissions/
│  ├─ models/
│  └─ realtime/
├─ migrations/
├─ tests/
└─ pyproject.toml
```

### Agent Worker

```text
agent-worker/
├─ worker/
│  ├─ jobs/
│  ├─ runtime/
│  ├─ mcp/
│  │  ├─ client.py
│  │  ├─ connection_manager.py
│  │  └─ tool_dispatcher.py
│  ├─ policy/
│  └─ activity/
├─ tests/
└─ pyproject.toml
```

## 12. Java移行方針

Java + Spring Bootへの移行対象は、主に業務API、認証、権限、Task・Board・Inbox管理とする。Python Agent WorkerとPython MCP Serverは継続利用する。

```text
移行前:
FastAPI ──> Redis Queue ──> Python Worker ──> Python MCP Server

移行後:
Spring Boot ──> Redis Queue ──> Python Worker ──> Python MCP Server
```

移行可能性を保つため、OpenAPI、Queueメッセージ形式、Activityイベント形式、DBスキーマを明示的に管理する。

## 13. 非機能要件

- APIはWorkspace単位でデータを分離する
- 実行要求は冪等性を持つ
- Workerはタイムアウト、再試行、キャンセルに対応する
- MCP認証情報は暗号化保存し、ログに出力しない
- Tool呼び出し、入力概要、結果概要、エラーを監査記録する
- Agent実行の同時実行数とコストを制御する
- APIスキーマをCIで検証する
- OpenAPI仕様とQueueイベントに互換性ルールを設ける

## 14. MVP受け入れ条件

- FastAPIでBoard、Task、Agent、Inbox APIを提供できる
- TaskからAgent実行Jobを登録できる
- Python WorkerがJobを取得して実行できる
- WorkerがPython MCP Serverへ接続してToolを呼び出せる
- 実行開始、進捗、完了、失敗をActivity Logへ記録できる
- 子Task提案をInboxへ登録できる
- Humanが承認したToolだけを実行できる
- SSEで実行状態とActivity更新をフロントエンドへ配信できる
- OpenAPI契約を維持したまま、将来Spring Bootへ置き換えられる

