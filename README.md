# 知乎图书馆

知乎图书馆是一个知识社区轻游戏 Demo。当前版本包含 Vite React 前端、Flask 主后端、知乎 OAuth 登录、文件账号登录、故事列表与交互式故事游戏入口。

## 项目结构

```text
.
├── frontend/              # Vite + React 前端
├── backend/               # Flask 主后端，负责登录、OAuth、Chat 网关
├── cli/                   # 已实现的知乎开放接口参考代码
├── story_game/            # 独立交互式故事游戏 Flask 服务
├── specs/                 # API、UI、prompt 规格文档与素材
└── report/                # 部署和测试文档
```

## 当前能力

- 登录页
  - 知乎 OAuth 登录
  - 邮箱密码登录，后端从文本文件读取账号密码
- 首页
  - 点击 4 个地图入口进入不同功能
  - `知识广场` 进入故事列表页
- Chat
  - 普通场景通过后端意图识别 Agent 路由到知乎开放接口
  - 故事场景通过主后端转发到独立 `story_game` 服务
- 后端
  - Flask API
  - 无数据库
  - Flask 签名 Cookie Session
  - 故事列表通过后端内置 service 调用知乎社区开放接口

## 环境要求

- Node.js 20+
- Python 3.10+
- Poetry
- npm

## 后端配置

复制配置文件：

```bash
cd backend
cp .env.example .env
```

关键配置示例：

```env
SECRET_KEY=<long-random-secret>

ZHIHU_APP_ID=<your-zhihu-app-id>
ZHIHU_APP_KEY=<your-zhihu-app-key>
ZHIHU_REDIRECT_URI=http://localhost:5050/api/oauth/callback

FRONTEND_BASE_URL=http://localhost:5173
CORS_ORIGINS=http://localhost:5173

PASSWORD_USERS_FILE=./auth_users.txt

STORY_GAME_BASE_URL=http://127.0.0.1:5060
CHAT_MOCK_MODE=false

COMMUNITY_APP_KEY=<your-community-app-key>
COMMUNITY_APP_SECRET=<your-community-app-secret>

ZHIHU_DATA_ACCESS_SECRET=<your-data-api-access-secret>
LLM_API_KEY=sk-kimi-xxxxx
LLM_API_BASE=https://api.kimi.com/coding/
LLM_MODEL=kimi-for-coding
```

生成 `SECRET_KEY`：

```bash
openssl rand -hex 32
```

### 文件账号登录

创建账号文件：

```bash
cd backend
cp auth_users.example.txt auth_users.txt
```

格式：

```text
email:password:display_name
```

`auth_users.txt` 已加入 `.gitignore`，不要提交真实账号密码。

## 本地启动

### 1. 启动主后端

```bash
cd backend
poetry install
poetry run flask --app zhihu_backend run --host 127.0.0.1 --port 5050
```

健康检查：

```bash
curl http://127.0.0.1:5050/health
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

默认访问：

```text
http://localhost:5173
```

本地开发时，Vite 会把 `/api` 和 `/health` 代理到主后端：

```text
http://127.0.0.1:5050
```

因此浏览器里看到 `http://localhost:5173/api/...` 是正常的，实际请求会由 Vite 转发到 Flask。生产环境则由 Nginx 做同样的 `/api/` 反向代理。

### 3. 启动故事游戏服务

故事游戏服务位于 `story_game/`，它是独立 Flask API。主后端通过 `STORY_GAME_BASE_URL` 调用它。

```bash
cd story_game
poetry install
poetry run flask --app story_game run --host 127.0.0.1 --port 5060
```

## 常用测试

后端：

```bash
cd backend
poetry run pytest
```

前端：

```bash
cd frontend
npm run build
```

本地密码登录接口测试：

```bash
curl -i -X POST http://127.0.0.1:5050/api/auth/password-login \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"123456"}'
```

OAuth 授权入口检查：

```bash
curl -s -D - -o /dev/null http://127.0.0.1:5050/api/oauth/authorize | grep -i location
```

## 主要 API

### Auth

- `GET /health`
- `GET /api/oauth/authorize`
- `GET /api/oauth/callback`
- `POST /api/oauth/exchange`
- `GET /api/oauth/me`
- `POST /api/oauth/logout`
- `POST /api/auth/password-login`

### Chat

- `GET /api/stories`
- `POST /api/chat/message`
- `POST /api/chat/story/start`
- `POST /api/chat/story/interact`

`POST /api/chat/message` 会按页面场景选择工具：

- `knowledge-castle`：知乎热榜、全网搜索、知乎搜索、知乎直答、当前用户信息
- `friend-castle`：当前授权用户粉丝列表
- `circle-garden`：圈子详情、发布想法

意图识别优先使用 `LLM_API_KEY`、`LLM_API_BASE`、`LLM_MODEL` 调用 LLM 生成结构化 JSON 参数；未配置或识别失败时，会使用保守关键词规则兜底。知乎热榜、搜索、直答等工具调用仍需要 `ZHIHU_DATA_ACCESS_SECRET`。涉及 OAuth 用户数据的能力需要用户先通过知乎 OAuth 登录。

## 前端路由

- `/login`
- `/`
- `/stories`
- `/chat?scene=knowledge-castle`
- `/chat?scene=friend-castle`
- `/chat?scene=circle-garden`
- `/chat?scene=knowledge-square&work_id=<work_id>`
- `/oauth/callback`

## 部署

Linux 测试部署文档见：

```text
report/linux_deploy_test_guide.md
```

推荐部署结构：

```text
Nginx
  /       -> frontend/dist
  /api/   -> backend Flask 127.0.0.1:5050
  /health -> backend Flask 127.0.0.1:5050

backend Flask    -> 5050
story_game Flask -> 5060
```

知乎 OAuth 回调地址应填写：

```text
https://<your-domain>/api/oauth/callback
```

或测试 HTTP：

```text
http://<your-domain>/api/oauth/callback
```

## Git 标签

已有版本：

- `v.0.0.1`
- `v0.0.2`
- `v0.0.3`

## 注意事项

- `.env`、`auth_users.txt`、`node_modules/`、`dist/`、`.venv/` 不应提交。
- 线上重新构建前端时，确认 `VITE_BACKEND_BASE_URL` 指向公网后端同源地址或后端域名。
- `story_game/` 当前是独立服务，主后端只通过 HTTP 调用它。
- 非故事 Chat 当前为 Mock 回复，后续可接入意图识别和真实知乎 API 编排。
