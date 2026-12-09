"""Shared keyword rules for identifying cryptocurrency mentions."""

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

# A practical keyword screen for crypto-related tweet text. Full coin names and
# crypto-specific terms are matched directly. For tickers beyond BTC/DOGE,
# require a dollar prefix or a recognized quote-currency suffix to reduce
# accidental matches to ordinary words and names.
CRYPTO_PATTERN = re.compile(
    r"\b(?:cryptos?|cryptocurrency|cryptocurrencies|blockchain|web3|defi|nfts?|altcoins?|stablecoins?|"
    r"bitcoin|ethereum|ether|dogecoin|doge[ -]+coin|litecoin|solana|cardano|ripple|polkadot|"
    r"avalanche|chainlink|polygon|shiba\s+inu|tether|binance\s+coin|"
    r"cryptocurrency exchange)\b"
    r"|(?<![A-Za-z0-9_])\$?(?:BTC|DOGE)(?:USDT|USDC|BUSD|USD|EUR)?(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])\$(?:ETH|SOL|ADA|XRP|LTC|DOT|AVAX|LINK|MATIC|SHIB|BNB|USDT|USDC)(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])(?:ETH|SOL|ADA|XRP|LTC|DOT|AVAX|LINK|MATIC|SHIB|BNB|USDT|USDC)"
    r"(?:USDT|USDC|BUSD|USD|EUR)(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def mention_flags(text):
    text = text or ""
    return bool(BITCOIN_PATTERN.search(text)), bool(DOGECOIN_PATTERN.search(text))


def coin_indicator(text):
    """Return 0 neither, 1 Bitcoin, 2 Dogecoin, or 3 both."""
    bitcoin, dogecoin = mention_flags(text)
    return int(bitcoin) + 2 * int(dogecoin)


def crypto_mentioned(text):
    """Return whether text matches the documented keyword-based crypto screen."""
    return bool(CRYPTO_PATTERN.search(text or ""))
