# 📧 Check If Email Exists — OpenClaw Skill

<p align="center">
  <em>检查邮箱是否存在，无需发送邮件。</em><br>
  <em>Check if an email address exists without sending any email.</em>
</p>

<p align="center">
  <a href="#features--功能特点">Features</a> •
  <a href="#how-it-works-工作原理">How It Works</a> •
  <a href="#quick-start-快速开始">Quick Start</a> •
  <a href="#usage-使用方法">Usage</a> •
  <a href="#provider-support-邮箱支持情况">Provider Support</a> •
  <a href="#api-fallback-api-兜底验证">API Fallback</a>
</p>

---

## Features / 功能特点

- **四层验证** — 语法检查 → MX 记录 → SMTP/Headless 连接 → 垃圾邮箱/角色账号检测
- **零邮件发送** — 不向目标邮箱发送任何邮件，完全被动探测
- **双引擎兜底** — 本地 Reacher 引擎 + EmailListVerify 商业 API，确保海外邮箱也能得到准确结果
- **零意外费用** — API 仅在用户显式启用 `--api-fallback` 时才会调用，绝不在后台偷偷调用
- **多平台支持** — macOS / Linux / Windows
- **OpenClaw Skill** — 一键安装，Agent 自动识别并使用

---

## How It Works / 工作原理

### 本地引擎 (Reacher)

基于开源项目 [check-if-email-exists](https://github.com/reacherhq/check-if-email-exists)，通过以下方式验证邮箱：

```
第 1 步  语法检查   user@example.com 格式是否正确？
         ↓
第 2 步  MX 查询   example.com 是否有邮件服务器？
         ↓
第 3 步  SMTP 对话 / Headless 浏览器  该邮箱是否存在？
         ↓
第 4 步  附加检查  是否为临时邮箱？是否为角色账号？
```

**SMTP 对话示例：**
```
Server:  220 mx3.qq.com MX QQ Mail Server.
Client:  EHLO gmail.com
Server:  250 mx3.qq.com
Client:  MAIL FROM:<reacher.email@gmail.com>
Server:  250 OK
Client:  RCPT TO:<user@qq.com>    ← 探测邮箱是否存在
Server:  250 OK                   ← 邮箱存在 ✅
Client:  QUIT
```

### 为什么需要双引擎？

| 引擎 | 优势 | 不足 |
|---|---|---|
| **Reacher（本地）** | 免费、快速（~0.3s）、不依赖外部服务 | Gmail/Outlook/iCloud 等返回 `unknown` |
| **EmailListVerify（API）** | 覆盖所有主流邮箱，结果可靠 | 每次约 $0.004，需注册 API key |

**推荐工作流：** 先用 Reacher 本地过滤 → 如果返回 `unknown`，再用 API 二次验证。

---

## Quick Start / 快速开始

### Prerequisites / 前置条件

| 工具 | 说明 |
|---|---|
| **Rust** | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh`（macOS/Linux） |
| **uv** | Python 包管理器，`pip install uv` |

### Installation / 安装

**1. 安装到 OpenClaw Skills 目录：**
```bash
git clone https://github.com/<your-username>/check-if-email-exists-SKILL.git
cp -r check-if-email-exists-SKILL/Check_If_Email_Exists_SKILL ~/.openclaw/skills/
```

**2. 构建 CLI 二进制：**
```bash
# macOS / Linux
bash ~/.openclaw/skills/Check_If_Email_Exists_SKILL/scripts/install.sh

# Windows (PowerShell)
pwsh ~/.openclaw/skills/Check_If_Email_Exists_SKILL/scripts/install.ps1
```

**3. 重启 OpenClaw：**
```bash
openclaw gateway restart
```

---

## Usage / 使用方法

### 基础用法

```bash
# 基础检查（适用于 QQ、163、大多数企业邮箱）
uv run python scripts/verify.py user@example.com

# 使用 SOCKS5 代理（当 25 端口被封锁时）
uv run python scripts/verify.py user@example.com --proxy-host 127.0.0.1 --proxy-port 1080
```

### 海外邮箱兜底验证

```bash
# Chain 模式：先跑 Reacher，返回 unknown 时自动调 API
uv run python scripts/verify.py user@gmail.com --api-fallback

# 显式指定 API key
uv run python scripts/verify.py user@gmail.com --api-fallback --api-key YOUR_KEY

# 仅使用 API（跳过 Reacher）
uv run python scripts/verify_elv.py user@gmail.com --api-key YOUR_KEY
```

### Headless 浏览器模式（Hotmail/Yahoo）

```bash
# 启动 chromedriver
chromedriver --port=9515

# 使用 headless 模式
uv run python scripts/verify.py user@hotmail.com --hotmailb2c-verif-method headless
uv run python scripts/verify.py user@yahoo.com --yahoo-verif-method headless
```

### API Key 配置

API key 有三种配置方式（优先级从高到低）：

```bash
# 方式 1：CLI 参数
uv run python scripts/verify.py user@gmail.com --api-fallback --api-key YOUR_KEY

# 方式 2：环境变量
export EMAIL_LIST_VERIFY_API_KEY=your_key_here
uv run python scripts/verify.py user@gmail.com --api-fallback

# 方式 3：.env 文件
cp scripts/.env.example scripts/.env
# 编辑 scripts/.env，填入你的 key
```

在 [emaillistverify.com/api](https://emaillistverify.com/api) 注册获取 API key。

---

## Output / 输出示例

### 本地验证成功（QQ 邮箱）

```
📧 Email Verification Result
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Email:    user@qq.com
  Status:   ✅ SAFE

  Layer 1: Reacher (local)
  --------------------------------------

  Details:
    ✓ Syntax valid
    ✓ MX records found (mx3.qq.com., mx1.qq.com., mx2.qq.com.)
    ✓ SMTP deliverable
    ✓ Not a disposable email
    ✓ Not a role account
    ℹ B2C provider (personal email)

  Duration: 0.33s
```

### API 兜底验证（Gmail）

```
📧 Email Verification Result
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Email:    user@gmail.com
  Status:   ✅ SAFE

  Layer 1: Reacher (local)
  --------------------------------------
    Status:   ❓ UNKNOWN  (SMTP timed out after 60s)

  Layer 2: EmailListVerify API
  --------------------------------------
    Status:   [OK] SAFE  (ELV: ok)

    API Duration: 1.54s

  Conclusion: Reacher returned 'unknown' but EmailListVerify returned 'safe' (ok).
  Trust the API result for this provider.
```

---

## Provider Support / 邮箱支持情况

### 本地引擎 (Reacher)

| 邮箱类型 | 验证方式 | 结果可靠性 |
|---|---|---|
| **QQ / 163 / 网易** | SMTP | ✅ 可靠（但可能有 catch-all 误报） |
| **企业邮箱** | SMTP | ✅ 大多数可靠 |
| **Gmail** | SMTP | ❌ Google 主动断开，返回 `unknown` |
| **Outlook / Hotmail** | Headless | ❌ 需 chromedriver，微软加强反探测 |
| **Yahoo** | Headless | ❌ SMTP 返回误导性的 catch-all |
| **iCloud / Fastmail / ProtonMail** | SMTP | ❌ 阻止探测，返回 `unknown` |

### API 兜底验证 (EmailListVerify)

| 邮箱类型 | API 结果 |
|---|---|
| **Gmail / Google Workspace** | ✅ 可靠 |
| **Outlook / Hotmail / Live** | ✅ 可靠 |
| **Yahoo** | ✅ 可靠 |
| **iCloud / Fastmail / ProtonMail** | ✅ 可靠 |
| **临时邮箱（mailinator 等）** | ⚠️ 标记为 risky |

---

## API Fallback / API 兜底验证

### 定价说明

- 约 **$0.004/次**（$4/1000 次）
- **仅在以下情况调用：**
  - 你显式传递 `--api-fallback` 或运行 `verify_elv.py`
  - Chain 模式下 Reacher 返回 `unknown`
- **不会在未经你同意的情况下产生任何费用**

### 为什么商业 API 更准确？

商业服务（EmailListVerify、ZeroBounce、NeverBounce）使用：

1. **IP 信誉池** — 数千个已建立信任的发件 IP
2. **历史数据库** — 数十亿条缓存的邮箱验证结果
3. **实际测试邮件** — 低干扰的探测邮件（而非仅 SMTP RCPT TO）

---

## Limitations / 已知限制

### 无法可靠验证的邮箱

- **Gmail / Google Workspace** — Google 主动断开 SMTP 探测，60s 超时。开源方案无解。
- **Outlook / Hotmail / Live** — 微软阻止 SMTP RCPT TO 验证。Headless 需要 chromedriver 且可能因反机器人失败。
- **Yahoo** — SMTP 返回误导性的 `catch_all=true`。
- **iCloud / Fastmail / ProtonMail** — 这些服务商同样阻止 SMTP 级探测。

### 可能不准确的结果

- **QQ / 163 等国内邮箱** — SMTP 服务器可能对不存在的用户名也返回 `250 OK`（catch-all 行为），导致误报。
- **临时邮箱检测** — 依赖内置文本列表（`misc/disposable.txt`），新的或不知名的临时邮箱可能未被检测到。
- **Catch-all 域名** — 如果域名接收所有邮件（包括随机用户名），SMTP 验证无法确定具体地址是否存在。

### 本 Skill 擅长的场景

- ✅ **语法验证** — 即时、100% 准确。捕获缺少 `@`、畸形域名等。
- ✅ **MX 记录检查** — 基于 DNS，可靠。捕获 `gmial.com` 拼写错误。
- ✅ **企业/自定义域名邮箱** — 大多数企业 SMTP 服务器会如实响应 RCPT TO 探测。
- ✅ **首轮列表清洗** — 在 ~0s 内过滤掉明显无效地址（语法错误、无 MX），再进行昂贵的二次验证。

---

## File Structure / 文件结构

```
Check_If_Email_Exists_SKILL/
├── SKILL.md                      # OpenClaw skill 定义
├── README.md                     # 本文档
├── .gitignore                    # 排除 .env、二进制等
├── references/
│   └── implementation.md         # 技术细节：四阶段流水线、服务商矩阵
└── scripts/
    ├── check_if_email_exists     # Rust CLI 二进制（由 install.sh 构建）
    ├── install.sh                # 从源码构建 CLI（macOS/Linux）
    ├── install.ps1               # 从源码构建 CLI（Windows）
    ├── verify.py                 # 主编排器：Reacher + 可选 ELV fallback
    ├── verify_elv.py             # ELV API 客户端，可独立运行或被导入
    ├── .env.example              # API key 模板
    └── .env                      # 你的 API key（已 gitignore）
```

---

## License / 许可

本 Skill 基于 [Reacher/check-if-email-exists](https://github.com/reacherhq/check-if-email-exists)（AGPL-3.0）构建。
