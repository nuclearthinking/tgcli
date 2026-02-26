"""Telegram API integration for tgcli."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.helpers import escape_markdown


class TelegramSendError(RuntimeError):
    """Raised when message delivery to Telegram fails."""


ParseModeLiteral = str
ButtonSpec = tuple[str, str]


def _resolve_parse_mode(parse_mode: ParseModeLiteral) -> str | None:
    normalized = parse_mode.strip().lower()
    if normalized == "plain":
        return None
    if normalized == "markdown":
        return ParseMode.MARKDOWN_V2
    if normalized == "html":
        return ParseMode.HTML
    raise TelegramSendError(
        f"Unsupported parse mode '{parse_mode}'. Use one of: plain, markdown, html."
    )


def _normalize_chat_id(chat_id: str) -> int | str:
    value = chat_id.strip()
    if not value:
        raise TelegramSendError("CHAT_ID cannot be empty.")

    if value.startswith("@"):
        return value

    # Supports both positive and negative numeric chat IDs.
    try:
        return int(value)
    except ValueError:
        return value


def _build_reply_markup(buttons: Sequence[ButtonSpec] | None) -> InlineKeyboardMarkup | None:
    if not buttons:
        return None
    keyboard = [[InlineKeyboardButton(text=label, url=url) for label, url in buttons]]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def _send_async(
    *,
    token: str,
    chat_id: str,
    message: str,
    parse_mode: ParseModeLiteral,
    escape_markdownv2: bool,
    silent: bool,
    buttons: Sequence[ButtonSpec] | None,
) -> None:
    target = _normalize_chat_id(chat_id)
    selected_parse_mode = _resolve_parse_mode(parse_mode)
    prepared_message = message
    if selected_parse_mode == ParseMode.MARKDOWN_V2 and escape_markdownv2:
        prepared_message = escape_markdown(message, version=2)
    reply_markup = _build_reply_markup(buttons)

    async with Bot(token=token) as bot:
        await bot.send_message(
            chat_id=target,
            text=prepared_message,
            parse_mode=selected_parse_mode,
            disable_notification=silent,
            reply_markup=reply_markup,
        )


def send_message(
    *,
    token: str,
    chat_id: str,
    message: str,
    parse_mode: ParseModeLiteral = "plain",
    escape_markdownv2: bool = False,
    silent: bool = False,
    buttons: Sequence[ButtonSpec] | None = None,
) -> None:
    """Send a message using Telegram Bot API via python-telegram-bot."""
    cleaned_message = message.strip()
    if not cleaned_message:
        raise TelegramSendError("MESSAGE cannot be empty.")

    try:
        asyncio.run(
            _send_async(
                token=token,
                chat_id=chat_id,
                message=cleaned_message,
                parse_mode=parse_mode,
                escape_markdownv2=escape_markdownv2,
                silent=silent,
                buttons=buttons,
            )
        )
    except TelegramError as exc:
        raise TelegramSendError(f"Telegram API error: {exc}") from exc
    except RuntimeError as exc:
        raise TelegramSendError(f"Runtime error while sending message: {exc}") from exc

