# tgcli

`tgcli` is a small CLI tool to send Telegram messages from a bot, designed for automation scripts and remote server notifications.

## Install

Install from a Git reference with `uv tool install`:

```bash
# main branch
uv tool install "git+ssh://git@github.com/nuclearthinking/tgcli.git"

# specific branch
uv tool install "git+ssh://git@github.com/nuclearthinking/tgcli.git@main"

# specific tag or commit
uv tool install "git+ssh://git@github.com/nuclearthinking/tgcli.git@v0.1.0"
```

After install, the `tgcli` command is available globally.

## Quick Start

1) Configure bot token:

```bash
tgcli config set-token "123456:ABCDEF_your_bot_token"
```

2) Send a first message:

```bash
tgcli send 123456789 "Hello from tgcli"
```

3) Use it from scripts for status notifications.

## Configuration

Token lookup order:

1. Environment variable: `TGCLI_BOT_TOKEN`
2. Config file: `~/.config/tgcli/config.toml`

Example config file:

```toml
[bot]
token = "123456:ABCDEF_your_bot_token"
```

If both are set, `TGCLI_BOT_TOKEN` wins.

## Command Reference

### `tgcli send`

Signature:

```text
tgcli send [OPTIONS] CHAT_ID MESSAGE
```

Arguments:

- `CHAT_ID` (required, `str`):
  - positive ID for user chats (example: `123456789`)
  - negative ID for group/channel chats (example: `-1001234567890`)
  - username form (example: `@my_channel`)
  - if `CHAT_ID` starts with `-`, use `--` separator before positional args
- `MESSAGE` (required, `str`): message text

Options:

- `-p, --parse-mode [plain|markdown|html]` (default: `plain`)
  - `plain`: no Telegram parse mode
  - `markdown`: Telegram `MarkdownV2`
  - `html`: Telegram `HTML`
- `-s, --silent`: disable notification sound
- `--markdownv2-escape`: escape full message for MarkdownV2
  - only valid with `-p markdown`
  - useful for script-generated text with special chars like `_()[]-.!`
- `-b, --button TEXT`: inline URL button in format `"Label|https://url"`
  - repeat option for multiple buttons

Examples:

```bash
# plain text
tgcli send 123456789 "Deploy started"

# markdown + silent + negative chat id
tgcli send -p markdown -s -- -1001234567890 "*Deploy* started for `api`"

# markdownv2 escaped for raw script text (no manual escaping required)
tgcli send -p markdown --markdownv2-escape 123456789 "deploy_started (build#42)"

# html
tgcli send -p html 123456789 "<b>Deploy finished</b>"

# button
tgcli send 123456789 "Build done" -b "Open CI|https://ci.example.com/build/42"

# multiple buttons
tgcli send 123456789 "Deploy completed" \
  -b "Logs|https://ci.example.com/logs/42" \
  -b "Dashboard|https://grafana.example.com/d/deploy"
```

### `tgcli config set-token`

Signature:

```text
tgcli config set-token TOKEN
```

Arguments:

- `TOKEN` (required, `str`): Telegram bot token from BotFather

Writes token to `~/.config/tgcli/config.toml`.

## Bash Script Example (Deploy Notifications)

```bash
#!/usr/bin/env bash
set -euo pipefail

CHAT_ID="-1001234567890"
SERVICE="my-api"

tgcli send -- "$CHAT_ID" "Deploy started: $SERVICE on $(hostname)"

if ./deploy.sh; then
  tgcli send -p markdown -- "$CHAT_ID" "Deploy *succeeded* for `$SERVICE`"
else
  tgcli send -p markdown -- "$CHAT_ID" "Deploy *FAILED* for `$SERVICE`"
  exit 1
fi
```

## Exit Codes

- `0`: success
- `1`: user/config/API/runtime error (message printed to stderr)

## LLM Usage Notes

For reliable automated command generation:

- Always provide both positional arguments: `CHAT_ID` then `MESSAGE`
- Use quotes around `MESSAGE`
- If `CHAT_ID` starts with `-`, insert `--` before positional args (example: `tgcli send -- -100... "text"`)
- For buttons, enforce exact format: `"Label|https://url"`
- Prefer `-p plain` when formatting is not required
- For MarkdownV2 with untrusted/raw text, add `--markdownv2-escape`

