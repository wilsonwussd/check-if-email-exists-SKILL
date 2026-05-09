# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with this repository.

## Project Overview

This is an **OpenClaw Skill** for email address verification, built on [Reacher/check-if-email-exists](https://github.com/reacherhq/check-if-email-exists) (Rust). It checks if an email address exists without sending any email, using SMTP dialogue or headless browser verification. A commercial API fallback (EmailListVerify) is available for providers that Reacher cannot verify.

**Key limitation:** Reacher returns `unknown` for Gmail, Outlook, Yahoo, iCloud, Fastmail, and ProtonMail due to anti-probing measures. The EmailListVerify API fallback handles these.

## Directory Structure

```
Check_If_Email_Exists_SKILL/          ← The OpenClaw Skill (main working directory)
├── SKILL.md                          ← Skill definition for OpenClaw
├── README.md                         ← User-facing documentation
├── references/
│   └── implementation.md             ← Technical details: pipeline, provider matrix, known limitations
└── scripts/
    ├── check_if_email_exists         ← Rust CLI binary (built by install scripts)
    ├── install.sh                    ← Build CLI from source (macOS/Linux)
    ├── install.ps1                   ← Build CLI from source (Windows)
    ├── verify.py                     ← Main wrapper: Reacher + optional ELV API fallback
    ├── verify_elv.py                 ← EmailListVerify API client (standalone or importable)
    ├── .env.example                  ← API key template
    └── .env                          ← User's API key (gitignored)

check-if-email-exists-master/         ← Upstream Rust source (reference only, not modified)
```

## Key Commands

### Run email verification
```bash
cd Check_If_Email_Exists_SKILL/scripts

# Basic check
uv run python verify.py user@example.com

# With API fallback for unknown results (Gmail, Outlook, etc.)
uv run python verify.py user@gmail.com --api-fallback --api-key KEY

# Standalone API only (skip Reacher)
uv run python verify_elv.py user@gmail.com --api-key KEY

# With SOCKS5 proxy (if port 25 is blocked)
uv run python verify.py user@example.com --proxy-host 127.0.0.1 --proxy-port 1080

# Hotmail/Yahoo with headless browser (requires chromedriver running on port 9515)
uv run python verify.py user@hotmail.com --hotmailb2c-verif-method headless
```

### Build the Rust CLI binary (first-time setup)
```bash
# Requires Rust: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
bash Check_If_Email_Exists_SKILL/scripts/install.sh        # macOS/Linux
pwsh Check_If_Email_Exists_SKILL/scripts/install.ps1       # Windows
```

### API key configuration
Set `EMAIL_LIST_VERIFY_API_KEY` via one of:
1. `--api-key KEY` CLI flag
2. `EMAIL_LIST_VERIFY_API_KEY=KEY` environment variable
3. `scripts/.env` file (copy from `.env.example`)

Get a key at [emaillistverify.com/api](https://emaillistverify.com/api). Pricing: ~$0.004/verification.

## Architecture

### Two-layer verification flow (verify.py)

1. **Layer 1 — Reacher (local Rust binary)**
   - Syntax validation → MX lookup → SMTP/headless verification → misc checks
   - Returns `is_reachable`: `safe`, `risky`, `invalid`, or `unknown`
   - For Gmail/Outlook/etc., returns `unknown` after 60s timeout

2. **Layer 2 — EmailListVerify API (optional fallback)**
   - Only triggered when `--api-fallback` is passed AND Layer 1 returns `unknown`
   - Also triggers when Reacher subprocess times out (60s)
   - API returns plain text status (`ok`, `invalid`, `catch-all`, `spamtrap`, etc.)
   - Mapped to Reacher-compatible status via `ELV_TO_REACHER` dict in `verify_elv.py`

### Key design decisions

- **API is never called automatically** — user must explicitly opt in via `--api-fallback` or run `verify_elv.py` standalone
- **`verify.py` dynamically imports `verify_elv`** at runtime (line ~258), so the script works even if `verify_elv.py` doesn't exist
- **`verify_elv.py` uses `urllib` (stdlib)** — no external Python dependencies beyond `uv`
- **Proxy bypass** — `verify_elv.py` uses `urllib.request.ProxyHandler({})` to bypass system proxy for API calls
- **`scripts/.env` is gitignored** — never commit API keys

### Provider behavior summary

| Provider | Reacher Result | ELV API Result |
|---|---|---|
| QQ / 163 | ✅ reliable (SMTP) | Available but usually unnecessary |
| Gmail | ❓ unknown (60s timeout) | ✅ reliable |
| Outlook / Hotmail | ❓ unknown / headless fail | ✅ reliable |
| Yahoo | ⚠️ catch-all (misleading) | ✅ reliable |
| iCloud / Fastmail / ProtonMail | ❓ unknown | ✅ reliable |
| Disposable (mailinator, etc.) | ⚠️ risky | ⚠️ risky |

See `references/implementation.md` for the full four-stage pipeline explanation and known limitations.
