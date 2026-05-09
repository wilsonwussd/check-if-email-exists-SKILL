---
name: email-verify
description: Verify if an email address exists without sending any email. Checks syntax, MX records, SMTP deliverability, disposable/role account detection. Supports headless browser verification for Hotmail/Yahoo. Trigger when user asks to check, validate, or verify an email address (检查邮箱, 验证邮箱, 邮箱是否存在).
metadata: {"openclaw": {"requires": {"anyBins": ["rustc", "check_if_email_exists"]}, "os": ["darwin", "linux", "win32"], "emoji": "📧"}}
---

# Email Verification

Check if an email address is real — **without sending any message**. Uses SMTP dialogue or headless browser verification.

## First-time setup

If the CLI binary is not installed, run:

```bash
# macOS / Linux
bash {baseDir}/scripts/install.sh

# Windows (PowerShell)
pwsh {baseDir}/scripts/install.ps1
```

Requires Rust (`rustc`). Builds from source in ~2 minutes.

## Usage

```bash
uv run python {baseDir}/scripts/verify.py <email>
```

### Examples

```bash
# Basic check (works for QQ, 163, most corporate emails)
uv run python {baseDir}/scripts/verify.py user@example.com

# With proxy (if port 25 is blocked)
uv run python {baseDir}/scripts/verify.py user@gmail.com --proxy-host 127.0.0.1

# Hotmail/Outlook with headless browser (requires chromedriver)
uv run python {baseDir}/scripts/verify.py user@hotmail.com --hotmailb2c-verif-method headless

# Yahoo with headless browser (requires chromedriver)
uv run python {baseDir}/scripts/verify.py user@yahoo.com --yahoo-verif-method headless

# Force SMTP for all providers (no chromedriver needed)
uv run python {baseDir}/scripts/verify.py user@hotmail.com --hotmailb2c-verif-method smtp --yahoo-verif-method smtp

# Chain mode: Reacher first, API fallback for unknown results
uv run python {baseDir}/scripts/verify.py user@gmail.com --api-fallback

# Chain mode with explicit API key
uv run python {baseDir}/scripts/verify.py user@gmail.com --api-fallback --api-key YOUR_KEY

# Standalone API (skip Reacher entirely)
uv run python {baseDir}/scripts/verify_elv.py user@gmail.com --api-key YOUR_KEY
```

### Headless browser setup (for Hotmail/Yahoo)

```bash
# Install chromedriver (macOS)
brew install chromedriver

# Start chromedriver
chromedriver --port=9515

# Then run verification with --hotmailb2c-verif-method headless or --yahoo-verif-method headless
```

### Second-pass API verification (EmailListVerify)

For providers that Reacher cannot reliably verify (Gmail, Outlook, Yahoo, iCloud, Fastmail),
you can use the EmailListVerify API as a second pass when Reacher returns `unknown`.

#### Setup

Set your API key via one of:

```bash
# Environment variable
export EMAIL_LIST_VERIFY_API_KEY=your_key_here

# Or create scripts/.env (copy from .env.example)
cp {baseDir}/scripts/.env.example {baseDir}/scripts/.env
# Then edit {baseDir}/scripts/.env and add your key
```

Get a key at [emaillistverify.com/api](https://emaillistverify.com/api).

#### When to use

- **Gmail / Google Workspace** — Reacher always returns `unknown` (Google disconnects probes)
- **Outlook / Hotmail / Live** — Reacher headless may fail; API is more reliable
- **Yahoo** — Reacher returns misleading `catch_all`; API gives clearer result
- **iCloud / Fastmail / ProtonMail** — Reacher blocks probes; API works
- **QQ / 163 false positives** — API can confirm/deny Reacher's `safe` result

#### Pricing

Approximately $0.004 per verification ($4 per 1000 emails). The API is **only called when**:
- You explicitly pass `--api-fallback` or run `verify_elv.py`
- Reacher returns `unknown` (in chain mode)
- No API charges occur without your explicit opt-in

## Output

Returns a summary with `is_reachable` status:

| Value | Meaning |
|---|---|
| `safe` | Email exists, can receive mail |
| `risky` | Catch-all, disposable, or role account |
| `invalid` | Does not exist or syntax error |
| `unknown` | Could not determine |

## Verification methods by provider

| Provider | Default | Options | Notes |
|---|---|---|---|
| Gmail | SMTP | SMTP only | SMTP 探测会被 Google 主动断开，60s 超时，返回 `unknown` |
| Hotmail/Outlook | Headless | SMTP or Headless | Headless 需要 chromedriver，Microsoft 已加强反探测 |
| Yahoo | Headless | SMTP, Headless, or API | 同上，SMTP 返回 catch-all 误导结果 |
| Others | SMTP | SMTP only | 取决于各邮件服务商的 SMTP 响应策略 |

## Limitations & Known Issues

### This Skill CANNOT reliably verify

- **Gmail / Google Workspace** — Google actively disconnects SMTP probes. Returns `unknown` after 60s timeout. No open-source workaround exists.
- **Outlook / Hotmail / Live** — Microsoft blocks SMTP RCPT TO verification. Headless mode requires chromedriver and may still fail due to anti-bot protections.
- **Yahoo** — SMTP returns misleading `catch_all=true` results. Headless mode requires chromedriver.
- **iCloud / Fastmail / ProtonMail** — These providers also block SMTP-level mailbox probes. Returns `unknown`.

### Results that may be inaccurate

- **QQ / 163 / some Chinese providers** — These servers may return `250 OK` for non-existent usernames (SMTP catch-all behavior), causing false positives (`safe` for addresses that don't actually exist).
- **Disposable email detection** — Relies on a bundled text list (`misc/disposable.txt`). New or lesser-known disposable providers may not be detected.
- **Catch-all domains** — If a domain accepts all incoming mail (even random usernames), SMTP verification cannot determine if a specific address exists.

### What this Skill DOES well

- **Syntax validation** — Instant, 100% accurate. Catches missing `@`, malformed domains, etc.
- **MX record verification** — DNS-based, reliable. Catches typos like `gmial.com` → no MX found.
- **Corporate / custom domain emails** — Most corporate SMTP servers respond honestly to RCPT TO probes.
- **First-pass list cleaning** — Filters out obviously invalid addresses (bad syntax, no MX) in ~0s before any costly secondary verification.

### Recommended workflow

1. **Run this Skill first** — Filters syntax errors, invalid domains, and disposable emails instantly.
2. **For `unknown` results** — Use `--api-fallback` for automatic second-pass via EmailListVerify API, or run `verify_elv.py` standalone.
3. **For `safe` on Chinese providers** — Treat with caution; SMTP catch-all may cause false positives. Use API to confirm if needed.

## Notes

- Requires outbound port 25 (may be blocked by ISPs/cloud providers). Use `--proxy-host` with SOCKS5 proxy if blocked.
- No email is sent to the target address.
- Built on [Reacher/check-if-email-exists](https://github.com/reacherhq/check-if-email-exists) (AGPL-3.0).
- This Skill is a first-pass filter, not a definitive mailbox existence check for all providers.
