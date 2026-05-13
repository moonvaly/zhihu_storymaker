# 知乎图书馆

知乎图书馆是一个知识社区轻游戏 Demo。当前版本包含 Vite React 前端、Flask 主后端、知乎 OAuth 登录、文件账号登录、故事列表与交互式故事游戏入口。

## 项目结构

```text
.
├── frontend/              # Vite + React 前端
├── backend/               # Flask 后端，负责登录、OAuth、Chat、互动故事
├── cli/                   # 已实现的知乎开放接口参考代码
├── story_game/            # 互动故事原型服务源码参考，当前主流程已整合进 backend
├── specs/                 # API、UI、prompt 规格文档与素材
└── report/                # 部署和测试文档
```

## 当前能力

- 登录页
  - 知乎 OAuth 登录
  - 邮箱密码登录，后端从文本文件读取账号密码
- 首页
  - 点击 4 个地图入口进入不同功能
  - `知识广场` 进入故事列表页，选择故事后进入 `交互故事`
- Chat
  - 普通场景通过后端意图识别 Agent 路由到知乎开放接口
  - 故事场景由主后端内置互动故事服务直接处理，读取预生成剧情文件，不在请求中调用 LLM 生成游戏
- 后端
  - Flask API
  - 无数据库
  - Flask 签名 Cookie Session
  - 故事列表通过后端内置 service 调用知乎社区开放接口
  - 每个用户拥有独立的故事进度与对话记录文件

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

STORY_GAME_DATA_DIR=./data/story_games
CHAT_MOCK_MODE=false

COMMUNITY_APP_KEY=<your-community-app-key>
COMMUNITY_APP_SECRET=<your-community-app-secret>

ZHIHU_DATA_ACCESS_SECRET=<your-data-api-access-secret>
LLM_API_KEY=sk-kimi-xxxxx
LLM_API_BASE=https://api.kimi.com/coding/v1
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

### 交互故事数据

互动故事主流程已经整合在 `backend` 内，不需要单独启动 `story_game/` 原型服务。运行时只读取 `STORY_GAME_DATA_DIR` 下已经生成好的剧情文件；如果某个 `work_id` 没有对应游戏文件，接口会返回“故事还没有生成”，不会在用户请求中等待 LLM 初始化。

目录结构：

```text
backend/data/story_games/
├── games/                  # 共享游戏元数据：{game_id}.json，包含 work_id、initial_scene_id 等
├── scenes/                 # 共享剧情节点：{game_id}.json
├── states/                 # 兼容旧原型数据，可保留
├── conversations/          # 兼容旧原型数据，可保留
└── user_records/           # 当前后端写入的用户独立记录
    └── <user_hash>/
        ├── states/         # 当前用户在每个 game_id 下的进度
        └── conversations/  # 当前用户在每个 game_id 下的对话记录
```

用户记录按登录身份隔离：

- 密码登录：`password:<email>`
- 知乎 OAuth：`zhihu:<uid/id/url_token>`

`user_records/<user_hash>` 使用哈希目录名，避免邮箱或用户 ID 直接出现在文件名中。用户点击“重新开始”时，只会重置当前用户自己的 state/conversation 文件，不会修改共享的 `games/` 和 `scenes/`。

剧情分支兜底规则：

- 如果选项有有效 `next_scene_id`，进入对应节点。
- 如果选项为空分支，随机选择当前故事中的一个 `is_ending: true` 结局。
- 如果选项指向的节点缺失，也会优先随机选择结局。
- 如果当前故事没有可用结局，则自动回到起点，并在聊天中提示“当前分支已损坏，已回到起点。”。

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
- `POST /api/chat/story/restart`
- `POST /api/chat/story/interact`

`POST /api/chat/message` 会按页面场景选择工具：

- `knowledge-castle`：知乎热榜、全网搜索、知乎搜索、知乎直答、当前用户信息
- `friend-castle`：当前授权用户粉丝列表
- `circle-garden`：圈子详情、发布想法

意图识别优先使用 `LLM_API_KEY`、`LLM_API_BASE`、`LLM_MODEL` 调用 LLM 生成结构化 JSON 参数；未配置或识别失败时，会使用保守关键词规则兜底。知乎热榜、搜索、直答等工具调用仍需要 `ZHIHU_DATA_ACCESS_SECRET`。涉及 OAuth 用户数据的能力需要用户先通过知乎 OAuth 登录。

`POST /api/chat/story/start` 按 `work_id` 载入已经生成好的故事，并读取当前用户自己的进度；不会触发 LLM 生成。`POST /api/chat/story/restart` 会重置当前用户在该故事下的进度。`POST /api/chat/story/interact` 只推进已生成剧情分支，遇到断枝时按上面的兜底规则恢复。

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
- `story_game/` 当前保留为原型参考目录，线上主流程不需要再启动第二个 Flask 服务。
