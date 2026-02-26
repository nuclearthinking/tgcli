"""Command-line interface for tgcli."""

from __future__ import annotations

from enum import Enum

import typer

from tgcli.config import ConfigError, ENV_BOT_TOKEN, resolve_bot_token, write_bot_token
from tgcli.telegram import TelegramSendError, send_message


class ParseMode(str, Enum):
    """Supported parse modes for outgoing Telegram messages."""

    plain = "plain"
    markdown = "markdown"
    html = "html"


SEND_EPILOG = """Examples:
  tgcli send 123456789 "Hello world"
  tgcli send -p markdown -s -- -1001234567890 "*Deploy* started for `api`"
  tgcli send -p markdown --markdownv2-escape 123456789 "deploy_started (build#42)"
  tgcli send 123456789 "Build finished" -b "Open CI|https://ci.example.com/build/42"
"""


app = typer.Typer(
    help=(
        "Send Telegram messages from a bot via CLI.\n"
        f"Configure bot token with {ENV_BOT_TOKEN} environment variable or "
        "'tgcli config set-token <TOKEN>'."
    ),
    no_args_is_help=True,
    add_completion=False,
)

config_app = typer.Typer(
    help="Manage tgcli configuration.",
    no_args_is_help=True,
    add_completion=False,
)
app.add_typer(config_app, name="config")


def _parse_buttons(button_args: list[str]) -> list[tuple[str, str]]:
    parsed: list[tuple[str, str]] = []
    for raw in button_args:
        left, sep, right = raw.partition("|")
        label = left.strip()
        url = right.strip()

        if sep != "|" or not label or not url:
            raise ConfigError(
                f"Invalid --button value '{raw}'. Expected format: 'Label|https://url'."
            )
        if not (url.startswith("https://") or url.startswith("http://")):
            raise ConfigError(
                f"Invalid button URL '{url}'. Only http:// or https:// URLs are supported."
            )
        parsed.append((label, url))
    return parsed


@app.command(
    "send",
    help=(
        "Send a message to a Telegram chat or user.\n"
        "CHAT_ID accepts positive IDs (users), negative IDs (groups/channels), "
        "or @username. For negative IDs, use '--' before CHAT_ID."
    ),
    epilog=SEND_EPILOG,
)
def send(
    chat_id: str = typer.Argument(
        ...,
        help=(
            "Target chat ID: positive for users, negative for groups/channels "
            "(e.g. -1001234567890), or @username. If CHAT_ID starts with '-', "
            "pass '--' before CHAT_ID."
        ),
    ),
    message: str = typer.Argument(
        ...,
        help=(
            "Message text to send. Supports plain text, Markdown, or HTML depending "
            "on --parse-mode."
        ),
    ),
    parse_mode: ParseMode = typer.Option(
        ParseMode.plain,
        "--parse-mode",
        "-p",
        case_sensitive=False,
        help=(
            "Message format. Use 'markdown' for Telegram MarkdownV2, "
            "'html' for Telegram HTML, or 'plain' for no parsing."
        ),
    ),
    silent: bool = typer.Option(
        False,
        "--silent",
        "-s",
        help="Send without notification sound.",
    ),
    markdownv2_escape: bool = typer.Option(
        False,
        "--markdownv2-escape",
        help=(
            "Escape message for Telegram MarkdownV2 before sending. Use this for "
            "script-generated text that may contain special characters."
        ),
    ),
    button: list[str] | None = typer.Option(
        None,
        "--button",
        "-b",
        help='Inline URL button in format "Label|URL". Repeat for multiple buttons.',
    ),
) -> None:
    try:
        if markdownv2_escape and parse_mode is not ParseMode.markdown:
            raise ConfigError("--markdownv2-escape requires --parse-mode markdown.")

        token = resolve_bot_token()
        buttons = _parse_buttons(button or [])
        send_message(
            token=token,
            chat_id=chat_id,
            message=message,
            parse_mode=parse_mode.value,
            escape_markdownv2=markdownv2_escape,
            silent=silent,
            buttons=buttons,
        )
        typer.echo("Message sent.")
    except (ConfigError, TelegramSendError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


@config_app.command(
    "set-token",
    help=(
        "Save bot token to ~/.config/tgcli/config.toml.\n"
        f"The {ENV_BOT_TOKEN} environment variable, if set, still has priority."
    ),
)
def set_token(
    token: str = typer.Argument(..., help="Telegram bot token from BotFather."),
) -> None:
    try:
        destination = write_bot_token(token)
        typer.echo(f"Token saved to {destination}")
    except ConfigError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


if __name__ == "__main__":
    app()

