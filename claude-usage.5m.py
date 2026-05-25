#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# <swiftbar.title>Claude Code Plan Usage</swiftbar.title>
# <swiftbar.version>1.0</swiftbar.version>
# <swiftbar.author>christophersegatz</swiftbar.author>
# <swiftbar.desc>Shows Claude Code plan usage limits and reset times</swiftbar.desc>
# <swiftbar.hideAbout>false</swiftbar.hideAbout>
# <swiftbar.dependencies>node</swiftbar.dependencies>

import base64
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

# Path to Claude.app — adjust if installed elsewhere
CLAUDE_APP = "/Applications/Claude.app"
CLAUDE_ICNS = f"{CLAUDE_APP}/Contents/Resources/electron.icns"


def load_icon():
    if not os.path.exists(CLAUDE_ICNS):
        return None
    try:
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp.close()
        subprocess.run(
            ["sips", "-s", "format", "png", "--resampleHeightWidth", "32", "32",
             CLAUDE_ICNS, "--out", tmp.name],
            capture_output=True
        )
        with open(tmp.name, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except Exception:
        return None
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


def get_token():
    """Read OAuth token from macOS Keychain (stored by Claude CLI)."""
    result = subprocess.run(
        ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    try:
        creds = json.loads(result.stdout.strip())
        return creds.get("claudeAiOauth", {}).get("accessToken")
    except Exception:
        return None


def fetch_usage(token):
    """Call claude.ai/api/oauth/usage using the same headers as the Claude CLI."""
    node_script = (
        "const https=require('https');"
        "const t=process.env.CC_TOKEN;"
        "const o={hostname:'claude.ai',path:'/api/oauth/usage',method:'GET',"
        "headers:{'Authorization':'Bearer '+t,"
        "'User-Agent':'claude-cli/1.0 darwin-arm64 node/22.0.0',"
        "'anthropic-client-version':'1.0','anthropic-client-platform':'cli'}};"
        "const r=https.request(o,res=>{let b='';res.on('data',d=>b+=d);"
        "res.on('end',()=>process.stdout.write(b));});"
        "r.on('error',e=>{process.stderr.write(e.message);process.exit(1)});r.end();"
    )
    env = {"CC_TOKEN": token, "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}
    result = subprocess.run(
        ["node", "-e", node_script],
        capture_output=True, text=True, timeout=10, env=env
    )
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except Exception:
        return None


def fmt_reset(iso_str):
    if not iso_str:
        return "—"
    dt = datetime.fromisoformat(iso_str)
    now = datetime.now(timezone.utc)
    diff = dt - now
    total_min = int(diff.total_seconds() / 60)
    if total_min < 0:
        return "soon"
    if total_min < 60:
        return f"in {total_min}m"
    if total_min < 1440:
        h = total_min // 60
        m = total_min % 60
        return f"in {h}h {m}m" if m else f"in {h}h"
    days = total_min // 1440
    h = (total_min % 1440) // 60
    local = dt.astimezone().strftime("%a %d.%m. %H:%M")
    return f"{local} (in {days}d {h}h)"


def bar_color(pct):
    if pct >= 90:
        return "#FF4444"
    if pct >= 70:
        return "#FF9900"
    return "#44BB77"


def progress_bar(pct, width=20):
    filled = int(width * pct / 100)
    return "█" * filled + "░" * (width - filled)


def main():
    b64 = load_icon()
    icon = f"image={b64}" if b64 else ""

    token = get_token()
    if not token:
        suffix = f" | {icon}" if icon else ""
        print(f"?{suffix}")
        print("---")
        print("Auth error: run 'claude' once to log in | color=red")
        return

    try:
        data = fetch_usage(token)
    except Exception as e:
        suffix = f" | {icon}" if icon else ""
        print(f"!{suffix}")
        print("---")
        print(f"Error: {e} | color=red")
        return

    if not data:
        suffix = f" | {icon}" if icon else ""
        print(f"!{suffix}")
        print("---")
        print("Failed to fetch usage | color=red")
        return

    five_h = data.get("five_hour") or {}
    seven_d = data.get("seven_day") or {}
    extra   = data.get("extra_usage") or {}

    pct_5h = round(five_h.get("utilization", 0))
    pct_7d = round(seven_d.get("utilization", 0))
    pct_ex = round(extra.get("utilization", 0)) if extra.get("is_enabled") else None

    # Menu bar — only ONE | separator; everything after it is SwiftBar params
    suffix = f" | {icon}" if icon else ""
    print(f"{pct_5h}% · {pct_7d}%{suffix}")
    print("---")

    # 5-hour limit
    reset_5h = fmt_reset(five_h.get("resets_at"))
    c5 = bar_color(pct_5h)
    print("5h Limit | size=11 color=#888888")
    print(f"{progress_bar(pct_5h)} {pct_5h}% | size=12 color={c5} font=Menlo")
    print(f"Reset: {reset_5h} | size=11 color=#aaaaaa")
    print("---")

    # 7-day limit
    reset_7d = fmt_reset(seven_d.get("resets_at"))
    c7 = bar_color(pct_7d)
    print("7d Limit | size=11 color=#888888")
    print(f"{progress_bar(pct_7d)} {pct_7d}% | size=12 color={c7} font=Menlo")
    print(f"Reset: {reset_7d} | size=11 color=#aaaaaa")

    # Extra usage (pay-as-you-go), shown only when enabled
    if pct_ex is not None:
        used     = extra.get("used_credits", 0) / 100
        limit    = extra.get("monthly_limit", 0) / 100
        currency = extra.get("currency", "USD")
        cx = bar_color(pct_ex)
        print("---")
        print("Extra Usage (monthly) | size=11 color=#888888")
        print(f"{progress_bar(pct_ex)} {pct_ex}% | size=12 color={cx} font=Menlo")
        print(f"{used:.2f} / {limit:.2f} {currency} | size=11 color=#aaaaaa")

    print("---")
    now_str = datetime.now().strftime("%H:%M")
    print(f"Updated: {now_str} | size=10 color=#555555 refresh=true")
    print("claude.ai/settings/usage | href=https://claude.ai/settings/usage size=10 color=#555555")


if __name__ == "__main__":
    main()
