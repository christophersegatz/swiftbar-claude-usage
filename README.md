# SwiftBar — Claude Usage Widget

A [SwiftBar](https://swiftbar.app) plugin that shows your **Claude Code plan usage** directly in the macOS menu bar — updated every 5 minutes.

![Menu bar showing Claude icon with usage percentages](screenshot.png)

## What it shows

**Menu bar:** Claude app icon + `5h% · 7d%`

**Dropdown:**
- 5-hour rolling rate limit (progress bar + reset time)
- 7-day plan limit (progress bar + reset time)
- Monthly extra/pay-as-you-go usage (if enabled on your account)
- Link to `claude.ai/settings/usage`

Colors adapt to usage level:
| Usage | Color |
|-------|-------|
| < 70% | 🟢 Green |
| 70–89% | 🟠 Orange |
| ≥ 90% | 🔴 Red |

## Requirements

| Requirement | Notes |
|-------------|-------|
| macOS | Tested on macOS 14+ |
| [SwiftBar](https://swiftbar.app) | Menu bar plugin host |
| [Claude.app](https://claude.ai/download) | Provides the icon + OAuth token |
| [Claude CLI (`claude`)](https://docs.anthropic.com/en/docs/claude-code) | Must be installed and logged in once |
| Node.js | Used to make the HTTPS request to the claude.ai API |

## How it works

1. **Token** — reads your OAuth access token from the macOS Keychain (stored there by the Claude CLI on first login). No separate authentication needed.
2. **API call** — calls `https://claude.ai/api/oauth/usage` using the same headers as the Claude CLI.
3. **Icon** — extracts and scales the Claude app icon from `Claude.app` at runtime (no bundled assets).
4. **Output** — prints SwiftBar-formatted text to stdout; SwiftBar renders it in the menu bar.

## Installation

### 1. Install prerequisites

```bash
# SwiftBar (via Homebrew)
brew install --cask swiftbar

# Claude CLI
brew install --cask claude-code

# Node.js (if not already installed)
brew install node
```

### 2. Log in to Claude CLI

```bash
claude
```

Follow the login prompt. This stores your OAuth token in the macOS Keychain.

### 3. Install the plugin

Copy the script to your SwiftBar plugins folder and make it executable:

```bash
# Find your SwiftBar plugins folder: SwiftBar menu → Preferences → Plugin Directory
cp claude-usage.5m.py ~/path/to/your/swiftbar/plugins/
chmod +x ~/path/to/your/swiftbar/plugins/claude-usage.5m.py
```

Or symlink it:

```bash
ln -s "$(pwd)/claude-usage.5m.py" ~/path/to/your/swiftbar/plugins/
```

### 4. Refresh SwiftBar

Click the SwiftBar icon in the menu bar → **Refresh All Plugins**, or wait up to 5 minutes for the auto-refresh.

## Troubleshooting

**`?` shown in menu bar**
The OAuth token could not be read. Run `claude` in the terminal and log in.

**`!` shown in menu bar**
The API request failed. Check your internet connection, or click the `!` to see the error details in the dropdown.

**No icon shown**
`Claude.app` was not found at `/Applications/Claude.app`. Install the Claude desktop app or update the `CLAUDE_APP` path at the top of the script.

**Usage values look wrong**
The `utilization` values come directly from the claude.ai API. If they seem off, check `claude.ai/settings/usage` directly (linked in the dropdown).

## Customization

| Variable | Location | Description |
|----------|----------|-------------|
| `CLAUDE_APP` | top of script | Path to Claude.app |
| `width=20` in `progress_bar()` | line ~97 | Width of the progress bar in characters |
| Filename prefix `5m` | filename | Refresh interval — rename to `1m`, `15m`, `1h`, etc. |

## Privacy

- No data is sent anywhere except `claude.ai` (the same API your Claude subscription already uses).
- The OAuth token is read from your local Keychain and never stored or logged by this script.

## License

MIT — see [LICENSE](LICENSE).
