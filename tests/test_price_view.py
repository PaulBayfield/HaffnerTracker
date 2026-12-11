from datetime import datetime

import pytz

from haffnertracker.services.quote import Quote
from haffnertracker.utils.market import market_phase, next_market_open
from haffnertracker.views.price import _range_bar, price_lines

PARIS = pytz.timezone("Europe/Paris")


def _at(year, month, day, hour, minute=0) -> datetime:
    return PARIS.localize(datetime(year, month, day, hour, minute))


def _quote(price: float = 0.788, previous_close: float = 0.79) -> Quote:
    return Quote(price, previous_close, "EUR", "Boursorama", 0.76, 0.794, 0.74, 2747660, _at(2026, 12, 11, 15))


class TestMarketPhase:
    def test_phases_through_a_weekday(self):
        assert market_phase(_at(2026, 12, 11, 8, 59)) == "closed"
        assert market_phase(_at(2026, 12, 11, 12)) == "open"
        assert market_phase(_at(2026, 12, 11, 17, 35)) == "auction"
        assert market_phase(_at(2026, 12, 11, 18)) == "closed"

    def test_weekend_is_closed(self):
        assert market_phase(_at(2026, 12, 12, 12)) == "closed"


class TestNextMarketOpen:
    def test_before_open_is_same_day(self):
        assert next_market_open(_at(2026, 12, 10, 7)) == _at(2026, 12, 10, 9)

    def test_friday_evening_skips_to_monday(self):
        assert next_market_open(_at(2026, 12, 11, 18)) == _at(2026, 12, 14, 9)


class TestRangeBar:
    def test_marker_at_the_ends_and_clamped(self):
        assert _range_bar(1.0, 2.0, 1.0, width=5) == "●────"
        assert _range_bar(1.0, 2.0, 2.0, width=5) == "────●"
        assert _range_bar(1.0, 2.0, 3.0, width=5) == "────●"

    def test_flat_range_puts_marker_in_the_middle(self):
        assert _range_bar(1.0, 1.0, 1.0, width=5) == "──●──"


class TestPriceLines:
    def test_open_market_shows_close_countdown_and_range(self):
        text = "\n".join(price_lines(_quote(), _at(2026, 12, 11, 12)))
        assert "Market open" in text
        assert "Day range" in text
        assert "prev. close 0.7900" in text
        assert "▼" in text

    def test_closed_market_shows_next_open(self):
        text = "\n".join(price_lines(_quote(), _at(2026, 12, 11, 18)))
        assert "Market closed" in text
        assert f"<t:{int(_at(2026, 12, 14, 9).timestamp())}:R>" in text

    def test_yahoo_quote_without_ohlc_omits_range(self):
        quote = Quote(0.8, 0.8, "EUR")
        lines = price_lines(quote, _at(2026, 12, 11, 12))
        assert not any("Day range" in line for line in lines)
        assert "⚪" in lines[0]
