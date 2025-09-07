from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from hummingbot.strategy.market_trading_pair_tuple import MarketTradingPairTuple


@dataclass
class PairConfig:
    """Configuration for a single trading pair in multi-AMM arbitrage."""

    pair_name: str
    market_info_1: MarketTradingPairTuple
    market_info_2: MarketTradingPairTuple
    order_amount: Decimal
    min_profitability: Decimal
    market_1_slippage_buffer: Decimal = Decimal("0")
    market_2_slippage_buffer: Decimal = Decimal("0")
    enabled: bool = True
    weight: Decimal = Decimal("1.0")  # For allocation weighting

    def __str__(self) -> str:
        return (f"{self.pair_name}: "
                f"{self.market_info_1.market.display_name} <-> {self.market_info_2.market.display_name} "
                f"(Amount: {self.order_amount}, Min Profit: {self.min_profitability:.2%})")


@dataclass
class PairTrackingInfo:
    """Tracking information for a trading pair's arbitrage activities."""

    pair_config: PairConfig
    last_arb_timestamp: float = 0
    active_orders_count: int = 0
    total_trades: int = 0
    total_profit: Decimal = Decimal("0")
    last_profitability: Optional[Decimal] = None
    is_blocked: bool = False  # Temporarily block pair due to errors
    block_reason: str = ""

    @property
    def pair_name(self) -> str:
        return self.pair_config.pair_name

    def can_trade(self) -> bool:
        """Check if this pair is available for trading."""
        return (self.pair_config.enabled and
                not self.is_blocked and
                self.active_orders_count == 0)
