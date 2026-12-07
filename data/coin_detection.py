"""Shared keyword rules for identifying Bitcoin and Dogecoin mentions."""

import re


# The original numeric mapping was authored by Spencer; these rules retain it
# while extending recognition to common tickers and trading-pair spellings.
BITCOIN_PATTERN = re.compile(
    r"bitcoin|(?<![A-Za-z0-9_])\$?BTC(?:USDT|USDC|BUSD|USD|EUR)?(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
DOGECOIN_PATTERN = re.compile(
    r"dogecoin|(?<![A-Za-z0-9_])\$?DOGE(?:USDT|USDC|BUSD|USD)?(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])DOGE[ -]+COIN(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def mention_flags(text):
    text = text or ""
    return bool(BITCOIN_PATTERN.search(text)), bool(DOGECOIN_PATTERN.search(text))


def coin_indicator(text):
    """Return 0 neither, 1 Bitcoin, 2 Dogecoin, or 3 both."""
    bitcoin, dogecoin = mention_flags(text)
    return int(bitcoin) + 2 * int(dogecoin)
