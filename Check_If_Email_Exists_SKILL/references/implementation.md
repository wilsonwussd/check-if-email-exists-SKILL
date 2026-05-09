# Email Verification — Implementation Details

For the agent's reference when debugging or explaining how the verification works.

## Four-Stage Verification Pipeline

### 1. Syntax Validation
- Regex-based format check
- Domain typo detection with provider suggestion (e.g., `user@gmial.com` → `user@gmail.com`)
- Email normalization

### 2. MX Record Lookup
- DNS query via `hickory-resolver`
- Queries the system DNS (or configured DNS like 223.6.6.6)
- Returns MX records for the domain
- Selects the highest-priority MX server (lowest number)

### 3. Verification by Provider

The CLI uses different methods for different providers:

| Provider | Default Method | Alternative |
|---|---|---|
| Gmail | SMTP | None (Gmail API was deprecated) |
| Hotmail B2C | **Headless** | SMTP |
| Yahoo | **Headless** | SMTP, API |
| Hotmail B2B | SMTP | None |
| Others | SMTP | None |

#### SMTP Verification

Standard SMTP dialogue:

```
Server:  220 mx3.qq.com MX QQ Mail Server.
Client:  EHLO gmail.com
Server:  250 mx3.qq.com
Client:  MAIL FROM:<reacher.email@gmail.com>
Server:  250 OK
Client:  RCPT TO:<random123@qq.com>           ← catch-all test
Server:  550 Mailbox not found.
Client:  RCPT TO:<real@qq.com>               ← target email
Server:  250 OK                              ← DELIVERABLE
Client:  QUIT
Server:  221 Bye.
```

#### Headless Verification (Hotmail/Yahoo)

Uses Chrome browser automation via WebDriver (chromedriver):
- Hotmail: Simulates password recovery page
- Yahoo: Simulates account recovery page

This works because the recovery page reveals whether the account exists.

#### Why Gmail is problematic

Google patched the vulnerability that allowed API-based verification. Gmail SMTP servers actively disconnect probes, causing 60s timeouts. This is a known limitation of the open-source project.

### 4. Miscellaneous Checks
- **Disposable email**: Check against bundled provider list (`misc/disposable.txt`)
- **Role account**: Check against known role prefixes (`misc/roles.txt`) — admin@, postmaster@, etc.
- **B2C classification**: Personal vs business email (`misc/b2c.txt`)
- **Gravatar**: Check for avatar image (optional)
- **HaveIBeenPwned**: Data breach database (optional, requires API key)

## Known Limitations (Updated 2026-05-09)

### Provider-specific failures

| Provider | Issue | Root Cause | Workaround |
|---|---|---|---|
| Gmail / Google Workspace | SMTP 60s timeout, returns `unknown` | Google actively disconnects probes (`io: incomplete`) | No open-source fix. Commercial SaaS may have workarounds. |
| Outlook / Hotmail | Headless fails without chromedriver; Microsoft blocks RCPT TO | Anti-bot protections | Requires chromedriver + may still fail |
| Yahoo | SMTP returns `catch_all=true`, misleading | Yahoo SMTP behavior | Headless mode (chromedriver required) |
| iCloud / Fastmail | SMTP 60s timeout | Providers block RCPT TO for non-deliverable addresses | No open-source fix |
| QQ / 163 | False positives — returns `safe` for non-existent usernames | SMTP servers return 250 OK for random addresses (catch-all-like) | No reliable open-source fix |

### Why commercial APIs work better

Commercial services (ZeroBounce, NeverBounce, EmailListVerify) use:
1. **IP reputation pools** — Thousands of sending IPs with established trust
2. **Historical databases** — Billions of cached email verification results
3. **Actual test emails** — Low-interference probe emails (not just SMTP RCPT TO)

This is fundamentally different from open-source tools that rely solely on SMTP dialogue.

## Common Issues

### Port 25 blocked
Many ISPs and cloud providers (AWS, GCP, Azure) block outbound port 25.
**Fix**: Use `--proxy-host` with a SOCKS5 proxy.

### Gmail timeouts
Gmail servers disconnect SMTP probes after connection.
**Fix**: No open-source fix available. Commercial SaaS (reacher.email) may have workarounds.

### Hotmail/Yahoo headless fails
Chrome driver not running or blocked by the provider.
**Fix**: Ensure chromedriver is running: `chromedriver --port=9515`

### QQ false positives
QQ SMTP servers return `250 OK` for random/non-existent usernames.
**Fix**: Treat `safe` results on Chinese providers with caution. Use commercial API for second-pass verification.
