"""
信用卡檢查模組：提供 Luhn 演算法檢查、卡種識別與輸入清洗工具。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple


CardLengthRule = Sequence[int]
CardPrefixRule = Sequence[str]


@dataclass
class CardCheckResult:
    """封裝信用卡檢查後的結果，方便在其他模組中使用。"""

    original_input: str
    sanitized_number: str
    masked_number: str
    brand: Optional[str]
    length_valid: bool
    luhn_valid: bool
    is_valid: bool
    message: str


CARD_RULES: Tuple[Tuple[str, CardPrefixRule, CardLengthRule], ...] = (
    ("Visa", ("4",), (13, 16, 19)),
    ("Mastercard", ("51-55", "2221-2720"), (16,)),
    ("American Express", ("34", "37"), (15,)),
    ("Discover", ("6011", "622126-622925", "644-649", "65"), (16, 19)),
    ("JCB", ("3528-3589",), (16,)),
    ("Diners Club", ("300-305", "36", "38", "39"), (14, 16)),
    ("UnionPay", ("62", "81"), (16, 17, 18, 19)),
)


def sanitize_card_number(raw: str) -> str:
    """移除輸入中的所有非數字字元。"""
    return "".join(ch for ch in raw if ch.isdigit())


def mask_card_number(card_number: str) -> str:
    """以 **** 方式遮罩卡號，僅保留最後 4 碼。"""
    if len(card_number) <= 4:
        return card_number
    return "*" * (len(card_number) - 4) + card_number[-4:]


def _expand_prefix(prefix: str) -> Iterable[str]:
    """支援範圍式 prefix，例如 '51-55'。"""
    if "-" not in prefix:
        yield prefix
        return
    start, end = prefix.split("-", 1)
    width = max(len(start), len(end))
    for value in range(int(start), int(end) + 1):
        yield str(value).zfill(width)


def detect_brand(card_number: str) -> Optional[str]:
    """依據 BIN 規則辨識卡種。"""
    for brand, prefixes, _ in CARD_RULES:
        for prefix in prefixes:
            for expanded in _expand_prefix(prefix):
                if card_number.startswith(expanded):
                    return brand
    return None


def luhn_checksum(card_number: str) -> bool:
    """Luhn 演算法檢查。"""
    digits = [int(d) for d in card_number]
    checksum = 0
    parity = len(digits) % 2
    for idx, digit in enumerate(digits):
        if idx % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def validate_card(card_number: str, min_length: int = 12, max_length: int = 19) -> CardCheckResult:
    """驗證卡號並回傳詳細結果。"""
    sanitized = sanitize_card_number(card_number)
    masked = mask_card_number(sanitized)

    if not sanitized:
        return CardCheckResult(
            original_input=card_number,
            sanitized_number="",
            masked_number="",
            brand=None,
            length_valid=False,
            luhn_valid=False,
            is_valid=False,
            message="未偵測到數字",
        )

    if not sanitized.isdigit():
        return CardCheckResult(
            original_input=card_number,
            sanitized_number=sanitized,
            masked_number=masked,
            brand=None,
            length_valid=False,
            luhn_valid=False,
            is_valid=False,
            message="卡號僅能包含數字",
        )

    if not (min_length <= len(sanitized) <= max_length):
        return CardCheckResult(
            original_input=card_number,
            sanitized_number=sanitized,
            masked_number=masked,
            brand=detect_brand(sanitized),
            length_valid=False,
            luhn_valid=False,
            is_valid=False,
            message=f"卡號長度需介於 {min_length}-{max_length} 位",
        )

    brand = detect_brand(sanitized)
    luhn_ok = luhn_checksum(sanitized)
    message = "檢查通過" if luhn_ok else "未通過 Luhn 檢查"

    return CardCheckResult(
        original_input=card_number,
        sanitized_number=sanitized,
        masked_number=masked,
        brand=brand,
        length_valid=True,
        luhn_valid=luhn_ok,
        is_valid=luhn_ok,
        message=message if brand else f"{message}（未知卡種）",
    )


def summarize_results(results: Iterable[CardCheckResult]) -> str:
    """將多筆卡號結果整理為易讀的文字，方便在機器人中輸出。"""
    lines: List[str] = []
    for idx, result in enumerate(results, start=1):
        status = "✅ 通過" if result.is_valid else "⚠️ 失敗"
        brand = result.brand or "未知卡種"
        reason = result.message
        lines.append(
            f"{idx}. {brand} {result.masked_number}\n"
            f"   狀態：{status}\n"
            f"   Luhn：{'✔︎' if result.luhn_valid else '✘'} | 長度：{'✔︎' if result.length_valid else '✘'}\n"
            f"   說明：{reason}"
        )
    return "\n".join(lines) if lines else "未偵測到可用的卡號。"

