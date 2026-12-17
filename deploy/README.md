# 部署：ModelCoding on 腾讯云 Lighthouse

线上地址：<https://175.178.162.35/>（HTTPS，IP 证书；当前带访问口令，用户名 `modelcoding`，口令另行保管）

服务器：腾讯云轻量应用服务器 `lhins-ph7peked`，公网 IP `175.178.162.35`，Ubuntu 24.04，2 vCPU / 3.7 GB / 52 GB。
服务器登录方式见工作室的服务器信息文档（不在本仓库）。

## 拓扑

```
浏览器 ──HTTPS 443──▶ nginx (Basic Auth) ──▶ 127.0.0.1:4747  `gitnexus serve`
                                                       │  └─ systemd: modelcoding.service
                                                       ├─ 读 <repo>/.env 的 MINIMAX_*（/api/local-ai-settings）
                                                       └─ 同源代理 /api/anthropic-proxy → api.minimaxi.com
HTTP 80 ──▶ 301 → HTTPS（/.well-known/acme-challenge/ 例外，给证书续期用）
```

## 服务器上有什么

| 路径 | 内容 |
|---|---|
| `/opt/modelcoding` | 仓库源码（rsync 自 GitHub Actions 的 checkout；`git` 目录只是首次 clone 的残留） |
| `/opt/modelcoding/third_party/GitNexus` | 本地构建的 GitNexus 1.6.12 + overlay（**不在 git 里**，首次构建后保留） |
| `/opt/modelcoding/.gitnexus` | GitNexus 索引（`analyze --index-only --no-stats .` 生成） |
| `/opt/modelcoding/.env` | MiniMax 配置（`MINIMAX_API_KEY` 等，600 权限，**不入库**） |
| `/etc/systemd/system/modelcoding.service` | 见 `deploy/systemd/modelcoding.service` |
| `/etc/nginx/sites-available/modelcoding` | 见 `deploy/nginx/modelcoding.conf` |
| `/etc/nginx/.htpasswd-modelcoding` | Basic Auth 口令文件（`htpasswd`） |
| `/etc/letsencrypt/live/175.178.162.35/` | Let's Encrypt **IP 证书**（shortlived，约 6 天有效，自动续期） |
| `/var/log/modelcoding.log` | 服务日志 |

## 首次搭建（已做过，记录备查）

1. Node 22.18：`/opt/node-v22.18.0-linux-x64`，软链到 `/usr/local/bin/{node,npm,npx}`。
2. 仓库：`git clone https://github.com/chenpidev/modelcoding.git /opt/modelcoding`。
3. GitNexus 源码：本机打包 `third_party/GitNexus`（不含 `node_modules`）scp 上传，解压到
   `/opt/modelcoding/third_party/GitNexus`，再 `cp -a integrations/gitnexus/overlay/. third_party/GitNexus/`。
4. 三个包各跑 `npm ci`（`gitnexus-shared` 还要 `npm run build`），然后 `cd gitnexus && npm run build:web`。
5. 写 `.env`（MiniMax，600）→ `node third_party/GitNexus/gitnexus/dist/cli/index.js analyze --index-only --no-stats .`。
6. systemd unit → `systemctl enable --now modelcoding`；nginx 反代 + `htpasswd` Basic Auth。
7. HTTPS：`snap install --classic certbot`（5.12，系统自带 2.9 不支持 IP 证书）→
   ```
   certbot certonly --webroot --webroot-path /var/www/acme \
     --ip-address 175.178.162.35 --preferred-profile shortlived \
     --non-interactive --agree-tos --register-unsafely-without-email
   ```
   然后 nginx 加 443 server 块；续期由 `snap.certbot.renew.timer` 自动完成（证书 2026-12-23 到期，提前自动续）。
8. 口令：`htpasswd -bc /etc/nginx/.htpasswd-modelcoding modelcoding '<口令>'`。

## CI/CD（GitHub Actions）

- `.github/workflows/ci.yml`：PR / push 到 main 时
  1. **pipeline**：`python tools/run_pipeline.py` 跑确定性流水线并断言关键产物（29 节点 / 37 边、5 需求 / 5 判据 / 11 场景、E3 4/4）。
  2. **fork-build**：下载 GitNexus 1.6.12（`96ba9a4`）→ 应用 `overlay/` → `npm ci` → `npm run build:web`，确认界面能构建。
- `.github/workflows/cd.yml`：push 到 main（或手动 `workflow_dispatch`）
  1. 用仓库 Secrets 里的 SSH 密钥登录 `DEPLOY_HOST` / `DEPLOY_USER`；
  2. `rsync` 把仓库源码同步到 `/opt/modelcoding`（排除 `.git`、`third_party/`、`.gitnexus/`、`.env` 等）；
  3. SSH 到服务器：应用 overlay → `npm run build:web` → 重新 `analyze` → `systemctl restart modelcoding` → 本地健康检查；
  4. 校验公网 `https://175.178.162.35/` 返回 401（口令门禁生效）、`http` 返回 301。

需要的 Repository Secrets（Settings → Secrets and variables → Actions）：

| Secret | 说明 |
|---|---|
| `DEPLOY_HOST` | `175.178.162.35` |
| `DEPLOY_USER` | `root` |
| `DEPLOY_SSH_KEY` | 专用部署私钥（ed25519，公钥已加入服务器 `/root/.ssh/authorized_keys`，注释 `github-actions-modelcoding-deploy`） |
| `DEPLOY_KNOWN_HOSTS` | 服务器 SSH 主机公钥（`175.178.162.35 ssh-ed25519 ...`） |

日常发布：改完推送 `main` 即可；要看日志：`Actions → CD → 部署到腾讯云 Lighthouse`。
想只重跑部署：Actions 里选 CD → Run workflow（或本地 `gh workflow run cd.yml`）。

## 域名接入（待办：手动）

现在直接用 IP（`https://175.178.162.35/`）。等 `modelcoding.cn` 的 DNS 解析做好后：

1. DNS：`modelcoding.cn`（和 `www`）A 记录 → `175.178.162.35`。
2. nginx：`server_name` 加上 `modelcoding.cn www.modelcoding.cn`；再签域名证书（`certbot certonly --nginx -d modelcoding.cn -d www.modelcoding.cn`），
   证书路径换到 `/etc/letsencrypt/live/modelcoding.cn/`（或 certbot 自动改）。
3. 注意腾讯云对**未备案域名**可能返回 webblock 拦截页（我们试 `*.sslip.io` 时遇到过）；域名能否在腾讯云 80/443 正常用要看备案情况。
4. README / 本文件里的线上地址改域名。

## 注意

- `.env`、`third_party/`、`.gitnexus/` 都不在 git 里，也不会被 `rsync --delete` 删（已 exclude）。
- 真实 MiniMax key 只在服务器 `.env`；浏览器拿到的是占位符 `local-proxy`，真实 key 由 `/api/anthropic-proxy` 在服务端注入。
- 访问口令只在 `/etc/nginx/.htpasswd-modelcoding`；仓库里不写。
- 证书有效期只有约 6 天（Let's Encrypt shortlived 策略），**不要停掉 `snap.certbot.renew.timer`**。可 `sudo certbot renew --dry-run` 验证。
