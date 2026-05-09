#!/usr/bin/env python3
"""
verify_elv.py — EmailListVerify API client for email verification.

Usage (standalone):
    uv run python verify_elv.py user@gmail.com --api-key YOUR_KEY
    EMAIL_LIST_VERIFY_API_KEY=YOUR_KEY uv run python verify_elv.py user@gmail.com

Can also be imported by verify.py for chain-mode fallback:
    from verify_elv import call_elv_api
    result = call_elv_api("user@gmail.com", api_key)
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ELV_API_URL = "https://apps.emaillistverify.com/api/verifyEmail"

# Map EmailListVerify status → Reacher-compatible status
# API returns plain text: ok, invalid, catch-all, unknown, spamtrap, disabled, accept-all, disposable
ELV_TO_REACHER: dict[str, str] = {
    "ok": "safe",
    "valid": "safe",
    "invalid": "invalid",
    "invalid_mx": "invalid",
    "invalid_syntax": "invalid",
    "no_mx_record": "invalid",
    "catch-all": "risky",
    "accept-all": "risky",
    "unknown": "unknown",
    "spamtrap": "risky",
    "role": "risky",
    "disabled": "invalid",
    "email_disabled": "invalid",
    "disposable": "risky",
}


def load_env_file() -> dict[str, str]:
    """Load KEY=VALUE pairs from .env file in the same directory as this script."""
    env_vars: dict[str, str] = {}
    scripts_dir = Path(__file__).parent
    env_path = scripts_dir / ".env"
    if not env_path.is_file():
        return env_vars
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)", line)
        if m:
            key, value = m.group(1), m.group(2).strip().strip("\"'")
            env_vars[key] = value
    return env_vars


def resolve_api_key(cli_key: str | None) -> str:
    """Resolve API key: CLI flag > env var > .env file."""
    if cli_key:
        return cli_key
    key = os.environ.get("EMAIL_LIST_VERIFY_API_KEY")
    if key:
        return key
    env = load_env_file()
    key = env.get("EMAIL_LIST_VERIFY_API_KEY")
    if key:
        return key
    raise RuntimeError(
        "No EmailListVerify API key found.\n"
        "Set it via one of:\n"
        "  --api-key KEY                 (CLI flag)\n"
        "  EMAIL_LIST_VERIFY_API_KEY=KEY (environment variable)\n"
        "  scripts/.env file             (see .env.example)"
    )


def call_elv_api(email: str, api_key: str, timeout: float = 30.0) -> dict[str, Any]:
    """Call the EmailListVerify API and return a Reacher-compatible dict.

    The API returns a plain text status string, e.g.:
        ok, invalid, catch-all, unknown, spamtrap, disabled, accept-all, disposable
    """
    params = urllib.parse.urlencode({"secret": api_key, "email": email})
    url = f"{ELV_API_URL}?{params}"

    req = urllib.request.Request(url)
    req.add_header("User-Agent", "OpenClaw-EmailVerify/1.0")

    # Bypass system proxy — direct connection to avoid proxy interference
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8").strip()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        raise RuntimeError(f"EmailListVerify API HTTP {e.code}: {body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"EmailListVerify API connection error: {e.reason}") from e

    elv_status = raw.lower()
    reacher_status = ELV_TO_REACHER.get(elv_status, "unknown")

    return {
        "input": email,
        "is_reachable": reacher_status,
        "elv": {
            "status": elv_status,
            "free": None,
            "disposable": elv_status == "disposable",
            "role": False,
            "ok_for_all": elv_status in ("accept-all", "catch-all"),
            "protected": False,
            "did_you_mean": "",
            "details": "",
        },
    }


def format_elv_output(data: dict[str, Any], duration: float | None = None) -> str:
    """Format ELV API result as human-readable summary."""
    lines: list[str] = []
    lines.append("")
    lines.append("  Layer 2: EmailListVerify API")
    lines.append("  " + "-" * 38)

    elv = data.get("elv", {})
    elv_status = elv.get("status", "unknown")
    reacher_status = data.get("is_reachable", "unknown")

    status_display = {
        "safe": ("[OK]", "SAFE"),
        "risky": ("[WARN]", "RISKY"),
        "invalid": ("[FAIL]", "INVALID"),
        "unknown": ("[??]", "UNKNOWN"),
    }
    marker, label = status_display.get(reacher_status, ("[??]", reacher_status.upper()))

    lines.append(f"    Email:    {data.get('input', 'unknown')}")
    lines.append(f"    Status:   {marker} {label}  (ELV: {elv_status})")
    lines.append("")
    lines.append("    Details:")

    if elv.get("free") is True:
        lines.append("    ! Free email provider (Gmail, Yahoo, etc.)")
    if elv.get("disposable") is True:
        lines.append("    ! Disposable email provider")
    if elv.get("role") is True:
        lines.append("    ! Role account (admin@, postmaster@, etc.)")
    if elv.get("protected") is True:
        lines.append("    ! Privacy-protected address")

    suggestion = elv.get("did_you_mean", "")
    if suggestion:
        lines.append(f"    ! Did you mean: {suggestion}")

    details_text = elv.get("details", "")
    if details_text:
        lines.append(f"    Info: {details_text}")

    if duration is not None:
        lines.append("")
        lines.append(f"    API Duration: {duration:.2f}s")

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    """Entry point for standalone usage."""
    args = sys.argv[1:]
    if not args:
        print("Error: No email address provided.", file=sys.stderr)
        print("\nUsage: uv run python verify_elv.py <email> [options]", file=sys.stderr)
        print("\nOptions:", file=sys.stderr)
        print("  --api-key KEY    EmailListVerify API key", file=sys.stderr)
        sys.exit(1)

    email = args[0]
    api_key: str | None = None

    i = 1
    while i < len(args):
        if args[i] == "--api-key" and i + 1 < len(args):
            api_key = args[i + 1]
            i += 2
        else:
            i += 1

    try:
        resolved_key = resolve_api_key(api_key)
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    try:
        result = call_elv_api(email, resolved_key)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(format_elv_output(result))
    print("[RAW JSON OUTPUT]")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
