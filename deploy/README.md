# 部署：ModelCoding on 腾讯云 Lighthouse

线上地址：<https://175.178.162.35/>（当前；域名 `modelcoding.cn` 的 ICP 备案办理中，被腾讯云未备案阻断）

HTTPS：域名证书（`modelcoding.cn` + `www`，90 天）+ IP 证书（`175.178.162.35`，shortlived 约 6 天），都自动续期；
演示登录：`admin` / `123456`（前端登录门禁，仅演示用途）。

服务器：腾讯云轻量应用服务器 `lhins-ph7peked`，公网 IP `175.178.162.35`，Ubuntu 24.04，2 vCPU / 3.7 GB / 52 GB。
服务器登录方式见工作室的服务器信息文档（不在本仓库）。

## 拓扑

```
浏览器 ──HTTPS 443──▶ nginx ──▶ 127.0.0.1:4747  `gitnexus serve`
                             │         │  └─ systemd: modelcoding.service（Environment=MODELCODING_AUTH=1）
                             │         ├─ 读 <repo>/.env 的 MINIMAX_*（/api/local-ai-settings）
                             │         ├─ /api/app-config → { authRequired: true }
                             │         └─ 同源代理 /api/anthropic-proxy → api.minimaxi.com
                             └─ 前端登录页（admin / 123456 → sessionStorage）→ 进入工作台
HTTP 80 ──▶ 301 → HTTPS（/.well-known/acme-challenge/ 例外，给证书续期用）
443 按 SNI 分流：SNI = modelcoding.cn / www → 域名 server 块 + 域名证书；无 SNI 或 SNI = IP → default_server + IP 证书
```

**登录门禁（仅线上）**：`systemd` 里设 `MODELCODING_AUTH=1` → `/api/app-config` 返回 `authRequired: true` → 前端 `AuthGate` 先显示登录页。
账号 `admin` / 密码 `123456` 写死在 `gitnexus-web/src/lib/auth-gate.ts`，登录状态放 `sessionStorage`（关标签页失效）——
和 spacetaskscheduler 的做法一致，只是演示门禁，**不是服务端认证**。本地 `run.ps1` 不设该环境变量，所以不显示登录页。

## 服务器上有什么

| 路径 | 内容 |
|---|---|
| `/opt/modelcoding` | 仓库源码（rsync 自 GitHub Actions 的 checkout；`git` 目录只是首次 clone 的残留） |
| `/opt/modelcoding/third_party/GitNexus` | 本地构建的 GitNexus 1.6.12 + overlay（**不在 git 里**，首次构建后保留） |
| `/opt/modelcoding/.gitnexus` | GitNexus 索引（`analyze --index-only --no-stats .` 生成） |
| `/opt/modelcoding/.env` | MiniMax 配置（`MINIMAX_API_KEY` 等，600 权限，**不入库**） |
| `/etc/systemd/system/modelcoding.service` | 见 `deploy/systemd/modelcoding.service` |
| `/etc/nginx/sites-available/modelcoding` | 见 `deploy/nginx/modelcoding.conf` |
| `/etc/letsencrypt/live/175.178.162.35/` | Let's Encrypt **IP 证书**（shortlived，约 6 天有效，自动续期） |
| `/var/log/modelcoding.log` | 服务日志 |

## 首次搭建（已做过，记录备查）

1. Node 22.18：`/opt/node-v22.18.0-linux-x64`，软链到 `/usr/local/bin/{node,npm,npx}`。
2. 仓库：`git clone https://github.com/chenpidev/modelcoding.git /opt/modelcoding`。
3. GitNexus 源码：本机打包 `third_party/GitNexus`（不含 `node_modules`）scp 上传，解压到
   `/opt/modelcoding/third_party/GitNexus`，再 `cp -a integrations/gitnexus/overlay/. third_party/GitNexus/`。
4. 三个包各跑 `npm ci`（`gitnexus-shared` 还要 `npm run build`），然后 `cd gitnexus && npm run build:web`。
5. 写 `.env`（MiniMax，600）→ `node third_party/GitNexus/gitnexus/dist/cli/index.js analyze --index-only --no-stats .`。
6. systemd unit（含 `Environment=MODELCODING_AUTH=1`）→ `systemctl enable --now modelcoding`；nginx 反代（无 Basic Auth）。
7. HTTPS：`snap install --classic certbot`（5.12，系统自带 2.9 不支持 IP 证书）→
   ```
   certbot certonly --webroot --webroot-path /var/www/acme \
     --ip-address 175.178.162.35 --preferred-profile shortlived \
     --non-interactive --agree-tos --register-unsafely-without-email
   ```
   然后 nginx 加 443 server 块；续期由 `snap.certbot.renew.timer` 自动完成（证书 2026-12-23 到期，提前自动续）。
8. 登录门禁：线上靠 systemd 的 `MODELCODING_AUTH=1` + 前端登录页（`admin` / `123456`）；不需要 `htpasswd`，本地也不启用。

## CI/CD（GitHub Actions）

- `.github/workflows/ci.yml`：PR / push 到 main 时
  1. **pipeline**：`python tools/run_pipeline.py` 跑确定性流水线并断言关键产物（29 节点 / 48 边、5 需求 / 5 判据 / 11 场景、E3 4/4）。
  2. **fork-build**：下载 GitNexus 1.6.12（`96ba9a4`）→ 应用 `overlay/` → `npm ci` → `npm run build:web`，确认界面能构建。
- `.github/workflows/cd.yml`：push 到 main（或手动 `workflow_dispatch`）
  1. 用仓库 Secrets 里的 SSH 密钥登录 `DEPLOY_HOST` / `DEPLOY_USER`；
  2. `rsync` 把仓库源码同步到 `/opt/modelcoding`（排除 `.git`、`third_party/`、`.gitnexus/`、`.env` 等）；
  3. SSH 到服务器：应用 overlay → `npm run build:web` → 重新 `analyze` → `systemctl restart modelcoding` → 本地健康检查；
  4. 校验公网 `https://175.178.162.35/` 返回 200、`/api/app-config` 的 `authRequired` 为 true（登录门禁生效）、`http` 返回 301。

需要的 Repository Secrets（Settings → Secrets and variables → Actions）：

| Secret | 说明 |
|---|---|
| `DEPLOY_HOST` | `175.178.162.35` |
| `DEPLOY_USER` | `root` |
| `DEPLOY_SSH_KEY` | 专用部署私钥（ed25519，公钥已加入服务器 `/root/.ssh/authorized_keys`，注释 `github-actions-modelcoding-deploy`） |
| `DEPLOY_KNOWN_HOSTS` | 服务器 SSH 主机公钥（`175.178.162.35 ssh-ed25519 ...`） |

日常发布：改完推送 `main` 即可；要看日志：`Actions → CD → 部署到腾讯云 Lighthouse`。
想只重跑部署：Actions 里选 CD → Run workflow（或本地 `gh workflow run cd.yml`）。

## 域名接入（已完成，2026-12-17）

1. DNS（阿里云云解析）：`modelcoding.cn` 与 `www.modelcoding.cn` 各一条 A 记录 → `175.178.162.35`（TTL 600）。
2. 域名证书：`/snap/bin/certbot certonly --webroot --webroot-path /var/www/acme -d modelcoding.cn -d www.modelcoding.cn --non-interactive --agree-tos --register-unsafely-without-email`
   → `/etc/letsencrypt/live/modelcoding.cn/`（有效期到 2027-03-17，90 天；`snap.certbot.renew.timer` 自动续）。
3. nginx：`deploy/nginx/modelcoding.conf` —— 80 的 `server_name` 加上域名并统一 301 到 `https://$host`；
   新增 **443 域名 server 块**（SNI 匹配 `modelcoding.cn` / `www.modelcoding.cn`，用域名证书）；
   **IP 的 443 `default_server` + IP 证书原样保留**，所以 `https://175.178.162.35/` 照旧能访问。
4. 实测：`https://modelcoding.cn/`、`https://www.modelcoding.cn/`、`https://175.178.162.35/` 均 200；
   `http://` 三个入口均 301 到各自的 `https://$host`；域名证书 SAN = modelcoding.cn、www.modelcoding.cn，IP 证书 SAN = IP。
5. 接入前用 `Host: modelcoding.cn` 试探返回过 200，接入后到 15:54 均可访问；**约 15:55 起被腾讯云未备案阻断**：
   HTTP → 302 `https://dnspod.qcloud.com/static/webblock.html?d=modelcoding.cn`；HTTPS SNI = 域名 → TLS 连接重置。
   服务器 nginx / 证书正常（服务器上 `curl --resolve modelcoding.cn:443:127.0.0.1` → 200），IP 入口正常。**待腾讯云 ICP 备案通过后恢复**。

## 注意

- `.env`、`third_party/`、`.gitnexus/` 都不在 git 里，也不会被 `rsync --delete` 删（已 exclude）。
- 真实 MiniMax key 只在服务器 `.env`；浏览器拿到的是占位符 `local-proxy`，真实 key 由 `/api/anthropic-proxy` 在服务端注入。
- 登录门禁是**前端演示门禁**（`admin` / `123456` 写在 `auth-gate.ts`），API 本身没有服务端认证；只适合演示，别当生产安全边界。
- 证书：域名证书 `modelcoding.cn` 90 天 + IP 证书 `175.178.162.35` 约 6 天（Let's Encrypt shortlived），**都靠 `snap.certbot.renew.timer` 自动续**；可 `sudo /snap/bin/certbot renew --dry-run` 验证。
- 许可：界面基于 GitNexus 1.6.12（PolyForm Noncommercial 1.0.0）；许可与署名见仓库根 `LICENSE` / `NOTICE`。
