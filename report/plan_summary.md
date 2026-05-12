# Zhihu API CLI — Implementation Plan Summary

## Project Overview

Build a Python package (`zhihu-cli`) wrapping all 知乎 Open API endpoints, serving dual consumers:
- **CLI tool** (Typer-based, current phase)
- **Flask API service** (future phase, reuses client/auth/model layers)

## API Coverage — 9 endpoints, 3 auth schemes

### Community API — `https://openapi.zhihu.com` — HMAC-SHA256
| Endpoint | Method | CLI Command |
|---|---|---|
| `/openapi/ring/detail` | GET | `community ring-detail` |
| `/openapi/hackathon_story/list` | GET | `community story-list` |
| `/openapi/hackathon_story/detail` | GET | `community story-detail` |
| `/openapi/publish/pin` | POST | `community publish` |

### Data API — `https://developer.zhihu.com` — Bearer + Timestamp
| Endpoint | Method | CLI Command |
|---|---|---|
| `/api/v1/content/hot_list` | GET | `data hot-list` |
| `/api/v1/content/global_search` | GET | `data global-search` |
| `/api/v1/content/zhihu_search` | GET | `data zhihu-search` |
| `/v1/chat/completions` | POST | `data chat` (streaming) |

### OAuth API — `https://openapi.zhihu.com` — Bearer token
| Endpoint | Method | CLI Command |
|---|---|---|
| `/access_token` | POST | `oauth get-token` |
| `/user` | GET | `oauth user-info` |
| `/user/followers` | GET | `oauth followers` |

## Tech Stack

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Language | Python 3.11+ | Required by spec |
| Package manager | Poetry | Required by spec |
| CLI framework | Typer | Type-safe, auto-help, subcommands |
| HTTP client | httpx | Sync + async, SSE streaming support |
| Settings | pydantic-settings | .env loading with validation |
| Data models | Pydantic v2 | Request/response serialization, Flask JSON compat |
| Output formatting | Rich | JSON syntax highlighting, tables |
| Testing | pytest + pytest-httpx | Unit + integration with HTTP mocking |

## Architecture — Strict Layering

```
┌─────────────────────────────────────────────┐
│  CLI (commands/)   │  Flask (future routes/) │  ← Presentation layer
│  Typer + Rich      │  Flask + JSON          │
└──────────┬─────────┴──────────┬──────────────┘
           │                    │
           ▼                    ▼
┌─────────────────────────────────────────────┐
│  clients/                                    │  ← Service layer
│  community.py  data.py  oauth.py             │     Returns Pydantic models
│  base.py (httpx wrapper)                     │     Zero CLI/Flask dependency
└──────────┬──────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────┐
│  auth/                                       │  ← Auth layer
│  community.py (HMAC-SHA256)                  │     Pure functions, no I/O
│  data.py (Bearer + timestamp)                │
└──────────┬──────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────┐
│  config.py  ← pydantic-settings from .env    │  ← Config layer
│  models/    ← Pydantic models                │  ← Data layer
└─────────────────────────────────────────────┘
```

**Key rule**: `clients/` returns Pydantic model instances (or generators for streaming). It never prints, never imports Typer or Rich.

## Project Structure

```
cli/
├── .env                          # Credentials (app_key, app_secret, zhihu_bear_token)
├── pyproject.toml                # Poetry config with entry point
├── zhihu_cli/
│   ├── config.py                 # Settings from .env
│   ├── main.py                   # Typer app, 3 subcommand groups
│   ├── auth/
│   │   ├── community.py          # HMAC-SHA256 signer
│   │   └── data.py               # Bearer + timestamp headers
│   ├── clients/
│   │   ├── base.py               # BaseClient (httpx wrapper, sync + async)
│   │   ├── community.py          # Community API methods
│   │   ├── data.py               # Data API methods (incl. streaming chat)
│   │   └── oauth.py              # OAuth API methods
│   ├── models/
│   │   ├── common.py             # CommunityResponse[T], DataResponse[T]
│   │   ├── community.py          # RingInfo, StorySummary, StoryDetail, etc.
│   │   ├── data.py               # HotItem, SearchData, ChatCompletion, etc.
│   │   └── oauth.py              # AccessToken, UserInfo
│   ├── commands/
│   │   ├── community.py          # Typer subcommands for Community
│   │   ├── data.py               # Typer subcommands for Data
│   │   └── oauth.py              # Typer subcommands for OAuth
│   └── utils/
│       └── output.py             # Rich-based JSON/table/stream output
└── tests/
    ├── conftest.py
    ├── test_auth/                # 2 files, 15 tests — pure function tests
    ├── test_clients/             # 3 files, 26 tests — mock httpx tests
    └── test_commands/            # 3 files, 12 tests — CliRunner integration
```

## Dependencies

```toml
[tool.poetry.dependencies]
python = "^3.11"
httpx = ">=0.27,<0.29"
pydantic = ">=2.10"
pydantic-settings = ">=2.7"
typer = ">=0.12"
rich = ">=13.9"

[tool.poetry.group.dev.dependencies]
pytest = ">=8.3"
pytest-httpx = ">=0.30"
```

## Flask Integration Preview

```python
from flask import Flask, jsonify, request
from zhihu_cli.config import Settings
from zhihu_cli.clients.data import DataClient

app = Flask(__name__)
settings = Settings()

@app.route("/api/hot-list")
def hot_list():
    client = DataClient(bearer_token=settings.zhihu_bear_token)
    result = client.hot_list(limit=request.args.get("limit", 30))
    return jsonify(result.model_dump())

@app.route("/api/ring/<ring_id>")
def ring_detail(ring_id):
    client = CommunityClient(
        app_key=settings.app_key, app_secret=settings.app_secret
    )
    result = client.ring_detail(ring_id)
    return jsonify(result.model_dump())
```
