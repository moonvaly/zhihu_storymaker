# 知乎图书馆 v0.0.1 Linux 上线测试部署文档

本文档用于把当前版本部署到一台 Linux 测试服务器，完成前端页面、Flask 后端和知乎 OAuth 回调链路的联调验证。

## 1. 部署目标

- 前端：`frontend` 使用 Vite 构建，产物为 `frontend/dist/` 静态文件。
- 后端：`backend` 使用 Flask + Poetry，提供 OAuth API。
- 不使用数据库。
- 后端默认测试端口：`5050`。
- 前端通过 `VITE_BACKEND_BASE_URL` 调用后端。
- 知乎 OAuth 回调地址必须配置为后端公网地址：
  `https://<your-domain>/api/oauth/callback`

推荐线上测试结构：

```text
Nginx :80/:443
  /                 -> frontend/dist 静态文件
  /api/             -> proxy_pass http://127.0.0.1:5050
  /health           -> proxy_pass http://127.0.0.1:5050
Flask backend       -> 127.0.0.1:5050
```

## 2. 本地打包

在项目根目录执行：

```bash
git status --short
```

确认没有不想发布的临时文件后，构建前端：

```bash
cd frontend
npm install
npm run build
```

后端测试：

```bash
cd ../backend
poetry install
poetry run pytest
```

推荐打包上传内容：

```bash
cd ..
tar \
  --exclude='.git' \
  --exclude='frontend/node_modules' \
  --exclude='frontend/dist' \
  --exclude='backend/.venv' \
  --exclude='**/.pytest_cache' \
  -czf zhihu_library_v0.0.1.tar.gz .
```

也可以直接用 Git 在服务器拉取代码，推荐使用 tag：

```bash
git checkout v.0.0.1
```

如果当前改动尚未重新打 tag，测试服可先部署当前工作版本；正式测试版本建议先提交并创建新 tag。

## 3. 服务器环境准备

以 Ubuntu/Debian 为例：

```bash
sudo apt update
sudo apt install -y python3.10 python3.10-venv python3-pip nginx curl
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
pipx install poetry
```

如果没有 `pipx`：

```bash
python3 -m pip install --user pipx
python3 -m pipx ensurepath
pipx install poetry
```

创建部署目录：

```bash
sudo mkdir -p /opt/zhihu_library
sudo chown -R $USER:$USER /opt/zhihu_library
```

上传并解压：

```bash
scp zhihu_library_v0.0.1.tar.gz user@server:/opt/zhihu_library/
ssh user@server
cd /opt/zhihu_library
tar -xzf zhihu_library_v0.0.1.tar.gz
```

## 4. 后端配置

创建 `/opt/zhihu_library/backend/.env`：

```bash
cd /opt/zhihu_library/backend
cp .env.example .env
```

编辑关键配置：

```env
SECRET_KEY=<use-a-long-random-string>
ZHIHU_APP_ID=<your-zhihu-app-id>
ZHIHU_APP_KEY=<your-zhihu-app-key>
ZHIHU_REDIRECT_URI=https://<your-domain>/api/oauth/callback
FRONTEND_BASE_URL=https://<your-domain>
CORS_ORIGINS=https://<your-domain>
SESSION_COOKIE_SECURE=true
SESSION_COOKIE_SAMESITE=Lax
```

安装依赖并测试：

```bash
poetry install --only main
poetry run flask --app zhihu_backend run --host 127.0.0.1 --port 5050
```

另开终端验证：

```bash
curl http://127.0.0.1:5050/health
```

期望返回：

```json
{"ok":true}
```

## 5. 后端 systemd 服务

创建服务文件：

```bash
sudo tee /etc/systemd/system/zhihu-library-backend.service >/dev/null <<'EOF'
[Unit]
Description=Zhihu Library Flask Backend
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/zhihu_library/backend
Environment=FLASK_APP=zhihu_backend
ExecStart=/usr/bin/env poetry run flask --app zhihu_backend run --host 127.0.0.1 --port 5050
Restart=always
RestartSec=3
User=www-data
Group=www-data

[Install]
WantedBy=multi-user.target
EOF
```

授权部署目录给服务用户：

```bash
sudo chown -R www-data:www-data /opt/zhihu_library/backend
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now zhihu-library-backend
sudo systemctl status zhihu-library-backend
```

查看日志：

```bash
sudo journalctl -u zhihu-library-backend -f
```

说明：当前测试可先用 Flask dev server。后续生产建议换成 Gunicorn，例如 `gunicorn 'zhihu_backend:create_app()' -b 127.0.0.1:5050`。

## 6. 前端配置与构建

创建或编辑 `/opt/zhihu_library/frontend/.env.production`：

```env
VITE_BACKEND_BASE_URL=https://<your-domain>
```

构建：

```bash
cd /opt/zhihu_library/frontend
npm install
npm run build
```

构建产物位于：

```text
/opt/zhihu_library/frontend/dist
```

## 7. Nginx 配置

创建站点配置：

```bash
sudo tee /etc/nginx/sites-available/zhihu-library >/dev/null <<'EOF'
server {
    listen 80;
    server_name <your-domain>;

    root /opt/zhihu_library/frontend/dist;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:5050;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /health {
        proxy_pass http://127.0.0.1:5050/health;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF
```

启用站点：

```bash
sudo ln -s /etc/nginx/sites-available/zhihu-library /etc/nginx/sites-enabled/zhihu-library
sudo nginx -t
sudo systemctl reload nginx
```

如果使用 HTTPS，建议用 Certbot 配置证书：

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d <your-domain>
```

配置 HTTPS 后，重新确认后端 `.env`：

```env
ZHIHU_REDIRECT_URI=https://<your-domain>/api/oauth/callback
FRONTEND_BASE_URL=https://<your-domain>
CORS_ORIGINS=https://<your-domain>
SESSION_COOKIE_SECURE=true
```

然后重启后端：

```bash
sudo systemctl restart zhihu-library-backend
```

## 8. 知乎应用后台配置

在知乎开放平台或应用配置中，将 OAuth 回调地址设置为：

```text
https://<your-domain>/api/oauth/callback
```

该值必须和 `backend/.env` 的 `ZHIHU_REDIRECT_URI` 完全一致。

## 9. 上线测试清单

基础检查：

```bash
curl https://<your-domain>/health
curl -I https://<your-domain>/
```

后端服务检查：

```bash
sudo systemctl status zhihu-library-backend
sudo journalctl -u zhihu-library-backend -n 100
```

前端页面检查：

- 打开 `https://<your-domain>/login`
- Demo 登录：`test@example.com` / `123456`
- 登录后应进入首页
- 退出登录后应回到登录页

OAuth 检查：

- 点击登录页知乎图标
- 浏览器应先访问 `/api/oauth/authorize`
- 后端应 302 到知乎授权页
- 知乎授权完成后回调 `/api/oauth/callback`
- 后端换 token、获取用户信息、写入签名 Cookie
- 浏览器回到 `/oauth/callback?status=success`
- 前端调用 `/api/oauth/me`
- 成功后进入首页

如果失败，优先检查：

- `ZHIHU_APP_ID` 是否正确
- `ZHIHU_APP_KEY` 是否正确
- `ZHIHU_REDIRECT_URI` 是否与知乎后台配置完全一致
- `FRONTEND_BASE_URL` 是否是公网前端域名
- HTTPS 下 `SESSION_COOKIE_SECURE` 是否为 `true`
- Nginx 是否正确代理 `/api/` 和 `/health`

## 10. 回滚方案

如果用 Git 部署：

```bash
cd /opt/zhihu_library
git fetch --tags
git checkout <previous-tag>
cd backend
poetry install --only main
sudo systemctl restart zhihu-library-backend
cd ../frontend
npm install
npm run build
sudo systemctl reload nginx
```

如果用 tar 包部署，保留上一个 release 目录：

```text
/opt/zhihu_library/releases/v0.0.1
/opt/zhihu_library/current -> /opt/zhihu_library/releases/v0.0.1
```

回滚时切换 `current` 软链并重启服务。

## 11. 当前版本注意事项

- 当前后端 OAuth 登录态使用 Flask 签名 Cookie Session，不使用数据库。
- 当前不会持久化 refresh token，也没有多用户服务端会话表。
- 当前后端仍可用 Flask dev server 做测试；正式生产建议换 Gunicorn。
- `.env` 不应提交到 Git，也不要放进前端构建产物。
- 如果服务器只开放 HTTP，OAuth 可先做功能测试；正式公网建议使用 HTTPS。
