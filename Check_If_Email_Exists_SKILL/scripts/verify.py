#!/usr/bin/env python3
"""
verify.py — Human-friendly wrapper for check-if-email-exists CLI.
Usage: uv run python verify.py <email> [options]
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def _is_executable(path: Path) -> bool:
    """Check if a file is executable (cross-platform)."""
    if not path.is_file():
        return False
    if sys.platform == "win32":
        return path.suffix.lower() == ".exe"
    return os.access(path, os.X_OK)


def find_binary() -> str | None:
    """Find the check_if_email_exists binary (cross-platform)."""
    # Detect platform-specific binary name
    exe = "check_if_email_exists.exe" if sys.platform == "win32" else "check_if_email_exists"

    # Check if already on PATH
    if path := shutil.which(exe):
        return path

    # Check skill's scripts directory
    script_dir = Path(__file__).parent
    candidate = script_dir / exe
    if _is_executable(candidate):
        return str(candidate)

    # Check common build locations
    home = Path.home()
    target_dir = "release"
    candidates = [
        home / f".openclaw/check-if-email-exists-build/target/{target_dir}/{exe}",
        home / f".cargo/bin/{exe}",
    ]
    for c in candidates:
        if _is_executable(c):
            return str(c)

    return None


def parse_args(args: list) -> tuple:
    """Parse email address, pass-through flags, and new API options."""
    if not args:
        print("Error: No email address provided.", file=sys.stderr)
        print("\nUsage: uv run python verify.py <email> [options]", file=sys.stderr)
        print("\nExamples:", file=sys.stderr)
        print("  uv run python verify.py user@example.com", file=sys.stderr)
        print("  uv run python verify.py user@gmail.com --proxy-host 127.0.0.1", file=sys.stderr)
        print("  uv run python verify.py user@gmail.com --api-fallback", file=sys.stderr)
        print("  uv run python verify.py user@gmail.com --api-fallback --api-key YOUR_KEY", file=sys.stderr)
        print("\nOptional flags:", file=sys.stderr)
        print("  --proxy-host HOST           SOCKS5 proxy host", file=sys.stderr)
        print("  --proxy-port PORT           SOCKS5 proxy port (default: 1080)", file=sys.stderr)
        print("  --check-gravatar            Check Gravatar image", file=sys.stderr)
        print("  --haveibeenpwned-api-key K  HaveIBeenPwned API key", file=sys.stderr)
        print("  --api-fallback              If Reacher returns 'unknown', try EmailListVerify API", file=sys.stderr)
        print("  --api-key KEY               EmailListVerify API key (or use env var / .env file)", file=sys.stderr)
        sys.exit(1)

    email = args[0]
    pass_through: list[str] = []
    api_key: str | None = None
    api_fallback = False

    i = 1
    while i < len(args):
        if args[i] == "--api-fallback":
            api_fallback = True
            i += 1
        elif args[i] == "--api-key" and i + 1 < len(args):
            api_key = args[i + 1]
            i += 2
        else:
            pass_through.append(args[i])
            i += 1

    return email, pass_through, api_key, api_fallback


def run_verification(binary: str, email: str, flags: list[str], api_fallback: bool = False) -> dict | None:
    """Run the CLI binary and parse JSON output.

    If api_fallback is True and verification times out, return None
    (caller will fall back to API). Otherwise, exit on error.
    """
    cmd = [binary, email] + flags
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        if api_fallback:
            return None  # Signal caller to try API fallback
        print("Error: Verification timed out (60s). The mail server may be slow to respond.", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(f"Error: Binary not found at {binary}", file=sys.stderr)
        sys.exit(1)

    if result.returncode != 0:
        stderr = result.stderr.strip()
        print(f"Error: Verification failed (exit code {result.returncode}).", file=sys.stderr)
        if stderr:
            print(f"Details: {stderr}", file=sys.stderr)
        print("\nIf port 25 is blocked, try: --proxy-host 127.0.0.1", file=sys.stderr)
        sys.exit(1)

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        print("Error: Failed to parse verification result.", file=sys.stderr)
        print(f"Raw output: {result.stdout[:500]}", file=sys.stderr)
        sys.exit(1)


STATUS_MAP = {
    "safe": ("✅", "SAFE"),
    "risky": ("⚠️", "RISKY"),
    "invalid": ("❌", "INVALID"),
    "unknown": ("❓", "UNKNOWN"),
}


def format_output(data: dict) -> str:
    """Format verification result as human-readable summary."""
    lines = []
    lines.append("")
    lines.append("📧 Email Verification Result")
    lines.append("━" * 40)
    lines.append("")

    email = data.get("input", "unknown")
    reachable = data.get("is_reachable", "unknown")

    emoji, label = STATUS_MAP.get(reachable, ("❓", reachable.upper()))

    lines.append(f"  Email:    {email}")
    lines.append(f"  Status:   {emoji} {label}")
    lines.append("")
    lines.append("  Layer 1: Reacher (local)")
    lines.append("  " + "-" * 38)
    lines.append("")
    lines.append("  Details:")

    syntax = data.get("syntax", {})
    if syntax.get("is_valid_syntax"):
        lines.append("    ✓ Syntax valid")
    else:
        lines.append("    ✗ Syntax invalid")

    mx = data.get("mx", {})
    if mx.get("accepts_mail"):
        records = mx.get("records", [])
        display = ", ".join(records[:5])
        lines.append(f"    ✓ MX records found ({display})")
    else:
        lines.append("    ✗ No MX records")

    smtp = data.get("smtp", {})
    if smtp.get("is_deliverable"):
        lines.append("    ✓ SMTP deliverable")
    else:
        lines.append("    ✗ Not deliverable")

    if smtp.get("is_catch_all"):
        lines.append("    ⚠ Catch-all domain (results less reliable)")

    if smtp.get("has_full_inbox"):
        lines.append("    ⚠ Mailbox full")

    if smtp.get("is_disabled"):
        lines.append("    ✗ Mailbox disabled")

    misc = data.get("misc", {})
    if misc.get("is_disposable"):
        lines.append("    ⚠ Disposable email provider")
    else:
        lines.append("    ✓ Not a disposable email")

    if misc.get("is_role_account"):
        lines.append("    ⚠ Role account (e.g. admin@, postmaster@)")
    else:
        lines.append("    ✓ Not a role account")

    if misc.get("is_b2c"):
        lines.append("    ℹ B2C provider (personal email)")

    debug = data.get("debug", {})
    duration = debug.get("duration", {})
    secs = duration.get("secs", 0)
    nanos = duration.get("nanos", 0)
    if secs > 0 or nanos > 0:
        total = secs + nanos / 1e9
        lines.append("")
        lines.append(f"  Duration: {total:.2f}s")

    lines.append("")
    lines.append("━" * 40)
    lines.append("")
    lines.append("[RAW JSON OUTPUT]")
    lines.append(json.dumps(data, indent=2))

    return "\n".join(lines)


def main():
    email, flags, api_key, api_fallback = parse_args(sys.argv[1:])
    binary = find_binary()

    if not binary:
        print("Error: check-if-email-exists CLI binary not found.", file=sys.stderr)
        print(file=sys.stderr)
        print("Please run the install script first:", file=sys.stderr)
        script_dir = Path(__file__).parent
        install_sh = script_dir / "install.sh"
        install_ps1 = script_dir / "install.ps1"
        if sys.platform == "win32" and install_ps1.is_file():
            print(f"  pwsh {install_ps1}", file=sys.stderr)
        elif install_sh.is_file():
            print(f"  bash {install_sh}", file=sys.stderr)
        else:
            print("  Run the install script (install.sh or install.ps1)", file=sys.stderr)
        print(file=sys.stderr)
        print("Or install Rust: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh", file=sys.stderr)
        sys.exit(1)

    data = run_verification(binary, email, flags, api_fallback=api_fallback)

    elv_data: dict | None = None
    elv_duration: float | None = None

    if data is None:
        reacher_reachable = "unknown"
    else:
        reacher_reachable = data.get("is_reachable", "unknown")

    if api_fallback and reacher_reachable == "unknown":
        try:
            import verify_elv  # type: ignore[import-untyped]
        except ImportError:
            print("Warning: verify_elv.py not found. Skipping API fallback.", file=sys.stderr)
            api_fallback = False
        else:
            try:
                resolved_key = verify_elv.resolve_api_key(api_key)  # type: ignore[name-defined]
            except RuntimeError as e:
                print(f"Warning: Could not resolve API key. Skipping fallback. ({e})", file=sys.stderr)
                api_fallback = False
            else:
                start = time.monotonic()
                try:
                    elv_data = verify_elv.call_elv_api(email, resolved_key)  # type: ignore[name-defined]
                    elv_duration = time.monotonic() - start
                except RuntimeError as e:
                    print(f"Warning: EmailListVerify API call failed. Skipping fallback. ({e})", file=sys.stderr)
                    elv_duration = time.monotonic() - start
                    elv_data = None

    if data is not None:
        output = format_output(data)
    else:
        output_lines: list[str] = []
        output_lines.append("")
        output_lines.append("📧 Email Verification Result")
        output_lines.append("━" * 40)
        output_lines.append("")
        output_lines.append(f"  Email:    {email}")

        if elv_data:
            elv_status = elv_data.get("is_reachable", "unknown")
            emoji = STATUS_MAP.get(elv_status, ("❓", elv_status.upper()))[0]
            output_lines.append(f"  Status:   {emoji} {elv_status.upper()}")
            output_lines.append("")
            output_lines.append("  Layer 1: Reacher (local)")
            output_lines.append("  " + "-" * 38)
            output_lines.append("    Status:   ❓ UNKNOWN  (SMTP timed out after 60s)")
            output_lines.append("")
        else:
            output_lines.append(f"  Status:   ❓ UNKNOWN")
            output_lines.append("")
            output_lines.append("  Layer 1: Reacher (local)")
            output_lines.append("  " + "-" * 38)
            output_lines.append("    Status:   ❓ UNKNOWN  (SMTP timed out after 60s)")
            output_lines.append("")
            output_lines.append("  (No API fallback available)")
            output_lines.append("")

        output_lines.append("━" * 40)
        output_lines.append("")

        if elv_data:
            elv_text = verify_elv.format_elv_output(elv_data, duration=elv_duration)  # type: ignore[name-defined]
            output_lines.append(elv_text)
            output_lines.append("[RAW JSON OUTPUT]")
            output_lines.append(json.dumps({"layer_1_reacher": "timeout", "layer_2_emaillistverify": elv_data.get("elv", {})}, indent=2))
        else:
            output_lines.append("[RAW JSON OUTPUT]")
            output_lines.append(json.dumps({"layer_1_reacher": "timeout"}, indent=2))

        output = "\n".join(output_lines)

    if elv_data and data is not None:
        elv_text = verify_elv.format_elv_output(elv_data, duration=elv_duration)  # type: ignore[name-defined]

        elv_reachable = elv_data.get("is_reachable", "unknown")
        if elv_reachable != reacher_reachable:
            elv_status_raw = elv_data.get("elv", {}).get("status", "unknown")
            conclusion = (
                f"\n  Conclusion: Reacher returned '{reacher_reachable}' but "
                f"EmailListVerify returned '{elv_reachable}' ({elv_status_raw}). "
                f"Trust the API result for this provider.\n"
            )
            elv_text += conclusion

        raw_marker = "[RAW JSON OUTPUT]"
        if raw_marker in output:
            output = output.replace(raw_marker, elv_text + raw_marker)
        else:
            output += elv_text

        old_raw = json.dumps(data, indent=2)
        combined_raw = {
            "layer_1_reacher": data,
            "layer_2_emaillistverify": elv_data.get("elv", {}),
        }
        new_raw = json.dumps(combined_raw, indent=2)
        output = output.replace(old_raw, new_raw)

    print(output)


if __name__ == "__main__":
    main()
