"""
Telegram 信用卡檢查 Bot
-----------------------
使用方式：

1. 於 BotFather 建立 Bot 取得 Token
2. 設定環境變數 TELEGRAM_BOT_TOKEN
3. `python telegram_credit_card_bot.py` 即可開始以長輪詢模式運作
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Iterable, List

from telegram import Update
from telegram.ext import (
    AIORateLimiter,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from credit_card_checker import CardCheckResult, summarize_results, validate_card

CARD_CANDIDATE_PATTERN = re.compile(r"(?:\d[ -]?){12,19}")
MAX_BATCH = 10


def extract_candidates(text: str) -> List[str]:
    """從文字中找出可能的卡號字串。"""
    candidates: List[str] = []
    for match in CARD_CANDIDATE_PATTERN.findall(text):
        digits = "".join(ch for ch in match if ch.isdigit())
        if digits and digits not in candidates:
            candidates.append(digits)
        if len(candidates) >= MAX_BATCH:
            break
    return candidates


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 歡迎使用信用卡檢查 Bot。\n"
        "傳送卡號或使用 `/check <卡號>` 指令，我會以 Luhn 演算法檢查並辨識卡種。\n"
        "✅ 自動遮罩卡號\n"
        "✅ 一次可檢查多筆卡號（最多 10 筆）\n"
        "⚠️ 僅供測試與驗證流程使用，請勿上傳真實個資。"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "使用方式：\n"
        "• `/check 4111 1111 1111 1111`\n"
        "• 直接貼上多筆卡號也行，我會自動解析\n"
        "• 支援 Visa / Mastercard / Amex / Discover / UnionPay 等常見卡種\n"
        "• 僅做格式與 Luhn 驗證，不會連線到任何發卡銀行"
    )


async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = " ".join(context.args)
    if not text:
        await update.message.reply_text("請在 `/check` 後面加入要檢查的卡號，例如 `/check 4242 4242 4242 4242`")
        return
    candidates = extract_candidates(text)
    await respond_with_result(update, candidates)


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    candidates = extract_candidates(text)
    if not candidates:
        await update.message.reply_text("未找到有效的卡號，請重新輸入。")
        return
    await respond_with_result(update, candidates)


async def respond_with_result(update: Update, candidates: Iterable[str]) -> None:
    cleaned_candidates = list(candidates)
    if not cleaned_candidates:
        await update.message.reply_text("未找到有效的卡號，請重新輸入。")
        return

    results: List[CardCheckResult] = [validate_card(candidate) for candidate in cleaned_candidates]
    summary = summarize_results(results)
    await update.message.reply_text(summary)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logging.exception("Telegram Bot 發生錯誤：%s", context.error)
    if isinstance(update, Update) and update.effective_chat:
        await update.effective_chat.send_message("伺服器發生錯誤，請稍後再試。")


async def run_bot() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("請先設定環境變數 TELEGRAM_BOT_TOKEN")

    application = (
        ApplicationBuilder()
        .token(token)
        .rate_limiter(AIORateLimiter(max_retries=3))
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("check", check_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    application.add_error_handler(error_handler)

    logging.info("Telegram 信用卡檢查 Bot 已啟動，開始長輪詢...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling()

    # 讓程式保持運行直到收到中斷訊號
    await application.updater.wait()
    await application.stop()
    await application.shutdown()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        print("收到中斷訊號，Bot 已停止")
