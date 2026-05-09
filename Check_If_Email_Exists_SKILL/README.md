# Check If Email Exists — OpenClaw Skill

A portable OpenClaw Skill for email address verification, based on [Reacher](https://github.com/reacherhq/check-if-email-exists).

## What It Does

Check if an email address exists **without sending any email**. Produces a structured report with deliverability status.

## Architecture

```
Check_If_Email_Exists_SKILL/
├── SKILL.md                      # OpenClaw skill definition
├── README.md                     # This file
├── scripts/
│   ├── check_if_email_exists     # CLI binary (built by install.sh/install.ps1)
│   ├── install.sh                # Build CLI from source (macOS/Linux)
│   ├── install.ps1               # Build CLI from source (Windows)
│   └── verify.py                 # Python wrapper: run + pretty output
└── references/
    └── implementation.md         # Technical details for the agent
```

## Installation

### Prerequisites

- **Rust** (`rustc` + `cargo`): `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh` (macOS/Linux) or `winget install Rustlang.Rustup` (Windows)
- **macOS, Linux, or Windows**
- **chromedriver** (optional, for Hotmail/Yahoo headless mode): `brew install chromedriver` (macOS)

### Steps

1. Copy to OpenClaw skills directory:
   ```bash
   cp -r Check_If_Email_Exists_SKILL ~/.openclaw/skills/
   ```

2. Build the CLI binary:
   ```bash
   # macOS / Linux
   bash ~/.openclaw/skills/Check_If_Email_Exists_SKILL/scripts/install.sh

   # Windows (PowerShell)
   pwsh ~/.openclaw/skills/Check_If_Email_Exists_SKILL/scripts/install.ps1
   ```

3. Restart OpenClaw:
   ```bash
   openclaw gateway restart
   ```

## Usage

```bash
uv run python ~/.openclaw/skills/Check_If_Email_Exists_SKILL/scripts/verify.py user@example.com
```

### Hotmail/Yahoo with headless browser

```bash
# Start chromedriver first
chromedriver --port=9515

# Then verify
uv run python .../verify.py user@hotmail.com --hotmailb2c-verif-method headless
uv run python .../verify.py user@yahoo.com --yahoo-verif-method headless
```

## Output

```
📧 Email Verification Result
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Email:    user@example.com
  Status:   ✅ SAFE

  Details:
    ✓ Syntax valid
    ✓ MX records found (mx1.example.com)
    ✓ SMTP deliverable
    ✓ Not a disposable email
    ✓ Not a role account

  Duration: 0.30s
```

## How It Works

Four-stage pipeline:

1. **Syntax** — Format validation, typo detection
2. **MX** — DNS query for mail servers
3. **SMTP/Headless** — Connect to mail server or use headless browser
4. **Misc** — Disposable email, role account, B2C classification

### Provider-specific strategies

| Provider | Method | Description | Accuracy |
|---|---|---|---|
| QQ, 163, most corporates | SMTP | Standard SMTP dialogue | Good for syntax+MX; SMTP may have false positives |
| Gmail | SMTP | SMTP (Google disconnects probes → 60s timeout) | ❌ Returns `unknown` |
| Hotmail B2C | Headless | Chrome password recovery simulation | ⚠️ Requires chromedriver, may fail |
| Yahoo | Headless | Chrome account recovery simulation | ⚠️ Requires chromedriver |
| iCloud, Fastmail | SMTP | SMTP (providers block probes) | ❌ Returns `unknown` |

## Known Limitations (Updated 2026-05-09)

### What works well
- **Syntax validation** — 100% accurate, instant
- **MX record checking** — DNS-based, reliable (catches `gmial.com` etc.)
- **Corporate / custom domain emails** — Most respond honestly to SMTP probes
- **Disposable email detection** — Checks against bundled provider list

### What doesn't work reliably
- **Gmail / Outlook / Yahoo / iCloud / Fastmail** — All return `unknown` due to anti-probing measures
- **QQ / 163 catch-all** — May return `safe` for non-existent usernames
- **Disposable email list** — May miss newer providers

### Recommended workflow
1. Use this Skill for **first-pass filtering** (syntax + MX + obvious invalids)
2. For overseas emails returning `unknown`, use `--api-fallback` for automatic EmailListVerify second-pass, or run `verify_elv.py` standalone
3. For `safe` on Chinese providers, treat with caution; use API to confirm if needed

## Second-pass API Verification (EmailListVerify)

Reacher returns `unknown` for Gmail, Outlook, Yahoo, iCloud, Fastmail, and many other major providers.
EmailListVerify API provides reliable results for these providers.

### Setup

```bash
# Option 1: Environment variable
export EMAIL_LIST_VERIFY_API_KEY=your_api_key_here

# Option 2: Create .env file
cp scripts/.env.example scripts/.env
# Edit scripts/.env and add your key
```

Get an API key at [emaillistverify.com/api](https://emaillistverify.com/api).

### Usage

**Chain mode** (recommended) — Reacher first, API only if needed:
```bash
uv run python scripts/verify.py user@gmail.com --api-fallback
```

**Standalone API** — Skip Reacher, use API only:
```bash
uv run python scripts/verify_elv.py user@gmail.com --api-key YOUR_KEY
```

### Pricing

~$0.004/verification. The API is only called when you explicitly opt in with `--api-fallback` or by running `verify_elv.py`. No surprise charges.

### Output example (chain mode)

```
📧 Email Verification Result
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Email:    user@gmail.com
  Status:   ❓ UNKNOWN

  Layer 1: Reacher (local)
  --------------------------------------
    Status:   ❓ UNKNOWN
    SMTP timeout (Google disconnects probes)

  Layer 2: EmailListVerify API
  --------------------------------------
    Status:   [OK] SAFE  (ELV: valid)
    Details:
      ! Free email provider (Gmail)

  Conclusion: Reacher returned 'unknown' but EmailListVerify returned 'safe' (valid).
  Trust the API result for this provider.
```

## Troubleshooting

- **Port 25 blocked**: Use `--proxy-host` with SOCKS5 proxy
- **Binary not found**: Run `install.sh` or `install.ps1`
- **Build fails**: `rustup update`
- **Hotmail/Yahoo headless fails**: Ensure chromedriver is running on port 9515

## License

AGPL-3.0 / Commercial (see [reacher.email](https://reacher.email))
