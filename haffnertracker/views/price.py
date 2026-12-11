from datetime import datetime

import discord

from ..services.quote import Quote
from ..utils.constants import BOURSORAMA_QUOTE_URL, COLOR_DOWN, COLOR_NEUTRAL, COLOR_UP, COMPANY_NAME, TICKER
from ..utils.market import market_close_time, market_now, market_phase, next_market_open

RANGE_BAR_WIDTH = 15


def _format_volume(volume: int) -> str:
    return f"{volume:,}".replace(",", " ")


def _timestamp(moment: datetime, style: str) -> str:
    return f"<t:{int(moment.timestamp())}:{style}>"


def _range_bar(low: float, high: float, price: float, width: int = RANGE_BAR_WIDTH) -> str:
    """A text gauge showing where the price sits within the day's low–high range."""
    if high <= low:
        position = width // 2
    else:
        ratio = (price - low) / (high - low)
        position = round(min(max(ratio, 0.0), 1.0) * (width - 1))
    return "".join("●" if i == position else "─" for i in range(width))


def _market_status(now: datetime) -> str:
    phase = market_phase(now)
    if phase == "open":
        return f"🟢 Market open · closes {_timestamp(market_close_time(now), 'R')}"
    if phase == "auction":
        return "🟠 Closing auction"
    return f"⚫ Market closed · opens {_timestamp(next_market_open(now), 'R')}"


def _trend(quote: Quote) -> tuple[str, str, int]:
    """Emoji, arrow and accent colour for the day's move."""
    if quote.change > 0:
        return "🟢", "▲", COLOR_UP
    if quote.change < 0:
        return "🔴", "▼", COLOR_DOWN
    return "⚪", "■", COLOR_NEUTRAL


def price_lines(quote: Quote, now: datetime) -> list[str]:
    emoji, arrow, _ = _trend(quote)

    lines = [
        f"### {emoji} {COMPANY_NAME} ({TICKER})",
        f"## {quote.price:.4f} {quote.currency}",
        f"**{arrow} {quote.change:+.4f} ({quote.change_pct:+.2f}%)** today · prev. close {quote.previous_close:.4f}",
        _market_status(now),
    ]

    if quote.low is not None and quote.high is not None:
        lines.append(
            f"Day range `{quote.low:.4f}` `{_range_bar(quote.low, quote.high, quote.price)}` `{quote.high:.4f}`"
        )

    details = []
    if quote.open is not None:
        details.append(f"Open {quote.open:.4f}")
    if quote.volume is not None:
        details.append(f"Volume {_format_volume(quote.volume)}")
    if details:
        lines.append(" · ".join(details))

    footer = f"Source: {quote.source}"
    if quote.traded_at is not None:
        footer += f" · last trade {_timestamp(quote.traded_at, 'f')} ({_timestamp(quote.traded_at, 'R')})"
    lines.append(f"-# {footer}")

    return lines


class PriceView(discord.ui.LayoutView):
    def __init__(self, client: discord.Client, quote: Quote, now: datetime | None = None) -> None:
        super().__init__()

        _, _, colour = _trend(quote)
        lines = price_lines(quote, now or market_now())

        self.add_item(
            discord.ui.Container(
                discord.ui.Section(
                    "\n".join(lines), accessory=discord.ui.Thumbnail(media=client.user.display_avatar.url)
                ),
                discord.ui.ActionRow(
                    discord.ui.Button(
                        label="View on Boursorama", style=discord.ButtonStyle.link, url=BOURSORAMA_QUOTE_URL
                    )
                ),
                accent_colour=colour,
            )
        )
