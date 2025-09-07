import asyncio
import logging
from decimal import Decimal
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Set, Tuple, cast

import pandas as pd

from hummingbot.client.performance import PerformanceMetrics
from hummingbot.client.settings import AllConnectorSettings
from hummingbot.connector.connector_base import ConnectorBase
from hummingbot.core.clock import Clock
from hummingbot.core.data_type.limit_order import LimitOrder
from hummingbot.core.data_type.market_order import MarketOrder
from hummingbot.core.data_type.trade_fee import TokenAmount
from hummingbot.core.event.events import (
    BuyOrderCompletedEvent,
    MarketOrderFailureEvent,
    OrderExpiredEvent,
    OrderType,
    SellOrderCompletedEvent,
)
from hummingbot.core.rate_oracle.rate_oracle import RateOracle
from hummingbot.core.utils.async_utils import safe_ensure_future
from hummingbot.logger import HummingbotLogger
from hummingbot.strategy.amm_arb.data_types import ArbProposalSide
from hummingbot.strategy.amm_arb.utils import ArbProposal
from hummingbot.strategy.market_trading_pair_tuple import MarketTradingPairTuple
from hummingbot.strategy.multi_amm_arb.data_types import PairConfig, PairTrackingInfo
from hummingbot.strategy.multi_amm_arb.utils import (
    create_multi_pair_arb_proposals,
    filter_profitable_proposals,
    format_pair_status,
    prioritize_proposals_by_profitability,
)
from hummingbot.strategy.strategy_py_base import StrategyPyBase

NaN = float("nan")
s_decimal_zero = Decimal(0)
multi_amm_logger = None


class MultiAmmArbStrategy(StrategyPyBase):
    """
    Multi-pair AMM arbitrage strategy that can monitor and trade multiple trading pairs
    simultaneously across different exchanges and AMMs.
    """

    _pair_configs: List[PairConfig]
    _pair_tracking: Dict[str, PairTrackingInfo]
    _max_concurrent_pairs: int
    _concurrent_orders_submission: bool
    _last_no_arb_reported: float
    _all_arb_proposals: Optional[Dict[str, List[ArbProposal]]]
    _all_markets_ready: bool
    _ev_loop: asyncio.AbstractEventLoop
    _main_task: Optional[asyncio.Task]
    _last_timestamp: float
    _status_report_interval: float
    _rate_source: Optional[RateOracle]
    _order_id_pair_map: Dict[str, str]
    _order_id_side_map: Dict[str, ArbProposalSide]

    @classmethod
    def logger(cls) -> HummingbotLogger:
        global multi_amm_logger
        if multi_amm_logger is None:
            multi_amm_logger = logging.getLogger(__name__)
        return multi_amm_logger

    def init_params(self,
                    pair_configs: List[PairConfig],
                    max_concurrent_pairs: int = 3,
                    concurrent_orders_submission: bool = True,
                    status_report_interval: float = 900,
                    rate_source: Optional[RateOracle] = RateOracle.get_instance()):
        """
        Initialize strategy parameters.

        :param pair_configs: List of trading pair configurations
        :param max_concurrent_pairs: Maximum number of pairs to trade simultaneously
        :param concurrent_orders_submission: Whether to submit both arbitrage orders simultaneously
        :param status_report_interval: Interval for status reports in seconds
        :param rate_source: Rate source for currency conversion
        """
        self._pair_configs = pair_configs
        self._max_concurrent_pairs = max_concurrent_pairs
        self._concurrent_orders_submission = concurrent_orders_submission
        self._last_no_arb_reported = 0
        self._all_arb_proposals = None
        self._all_markets_ready = False
        self._status_report_interval = status_report_interval
        self._rate_source = rate_source

        # Initialize pair tracking
        self._pair_tracking = {
            config.pair_name: PairTrackingInfo(pair_config=config)
            for config in self._pair_configs
        }

        # Event loop and task management
        self._ev_loop = asyncio.get_event_loop()
        self._main_task = None
        self._last_timestamp = 0

        # Order tracking
        self._order_id_pair_map = {}
        self._order_id_side_map = {}

        # Add all markets to the strategy
        all_markets = set()
        for config in self._pair_configs:
            all_markets.add(config.market_info_1.market)
            all_markets.add(config.market_info_2.market)
        self.add_markets(list(all_markets))

    @property
    def all_markets_ready(self) -> bool:
        return self._all_markets_ready

    @all_markets_ready.setter
    def all_markets_ready(self, value: bool):
        self._all_markets_ready = value

    @property
    def pair_configs(self) -> List[PairConfig]:
        return self._pair_configs

    @property
    def rate_source(self) -> Optional[RateOracle]:
        return self._rate_source

    @rate_source.setter
    def rate_source(self, src: Optional[RateOracle]):
        self._rate_source = src

    @property
    def market_info_to_active_orders(self) -> Dict[MarketTradingPairTuple, List[LimitOrder]]:
        return self._sb_order_tracker.market_pair_to_active_orders

    @staticmethod
    @lru_cache(maxsize=10)
    def is_gateway_market(market_info: MarketTradingPairTuple) -> bool:
        return market_info.market.name in sorted(
            AllConnectorSettings.get_gateway_amm_connector_names()
        )

    @staticmethod
    @lru_cache(maxsize=10)
    def is_gateway_market_evm_compatible(market_info: MarketTradingPairTuple) -> bool:
        connector_name = market_info.market.name
        connector_settings = AllConnectorSettings.get_connector_settings().get(connector_name)
        if connector_settings and connector_settings.uses_gateway_generic_connector():
            return True
        return False

    def tick(self, timestamp: float):
        """Clock tick entry point, runs every second."""
        if not self.all_markets_ready:
            self.all_markets_ready = all([market.ready for market in self.active_markets])
            if not self.all_markets_ready:
                if int(timestamp) % 10 == 0:
                    unready_markets = [market for market in self.active_markets if market.ready is False]
                    for market in unready_markets:
                        msg = ', '.join([k for k, v in market.status_dict.items() if v is False])
                        self.logger().warning(f"{market.name} not ready: waiting for {msg}.")
                return
            else:
                self.logger().info("Markets are ready. Multi-pair arbitrage trading started.")

        if self.ready_for_new_arb_trades():
            if self._main_task is None or self._main_task.done():
                self._main_task = safe_ensure_future(self.main())

    async def main(self):
        """Main arbitrage logic for multiple pairs."""
        # Create proposals for all pairs
        self._all_arb_proposals = await create_multi_pair_arb_proposals(
            pair_configs=self._pair_configs,
            rate_source=self._rate_source
        )

        # Filter profitable proposals
        profitable_proposals = filter_profitable_proposals(
            proposals_by_pair=self._all_arb_proposals,
            pair_tracking=self._pair_tracking,
            rate_source=self._rate_source
        )

        if not profitable_proposals:
            if self._last_no_arb_reported < self.current_timestamp - 20.:
                self.logger().info("No arbitrage opportunities found across all pairs.\n" +
                                   self.short_proposal_msg_all_pairs())
                self._last_no_arb_reported = self.current_timestamp
            return

        # Prioritize and select best proposals
        selected_proposals = prioritize_proposals_by_profitability(
            profitable_proposals=profitable_proposals,
            pair_tracking=self._pair_tracking,
            max_concurrent_pairs=self._max_concurrent_pairs,
            rate_source=self._rate_source
        )

        # Apply slippage buffers and budget constraints
        valid_proposals = []
        for pair_name, proposal in selected_proposals:
            pair_config = self._pair_tracking[pair_name].pair_config
            await self.apply_slippage_buffers([proposal], pair_config)
            if self.apply_budget_constraint([proposal]):
                valid_proposals.append((pair_name, proposal))

        # Execute valid proposals
        await self.execute_multi_pair_arb_proposals(valid_proposals)

    async def apply_slippage_buffers(self, arb_proposals: List[ArbProposal], pair_config: PairConfig):
        """Apply slippage buffers to arbitrage proposals."""
        for arb_proposal in arb_proposals:
            for arb_side in (arb_proposal.first_side, arb_proposal.second_side):
                market = arb_side.market_info.market
                arb_side.amount = market.quantize_order_amount(arb_side.market_info.trading_pair, arb_side.amount)

                # Determine which slippage buffer to use
                if market == pair_config.market_info_1.market:
                    s_buffer = pair_config.market_1_slippage_buffer
                else:
                    s_buffer = pair_config.market_2_slippage_buffer

                if not arb_side.is_buy:
                    s_buffer *= Decimal("-1")
                arb_side.order_price *= Decimal("1") + s_buffer
                arb_side.order_price = market.quantize_order_price(arb_side.market_info.trading_pair,
                                                                   arb_side.order_price)

    def apply_budget_constraint(self, arb_proposals: List[ArbProposal]) -> bool:
        """Apply budget constraints and return True if proposals are still valid."""
        all_valid = True
        for arb_proposal in arb_proposals:
            for arb_side in (arb_proposal.first_side, arb_proposal.second_side):
                market = arb_side.market_info.market
                token = arb_side.market_info.quote_asset if arb_side.is_buy else arb_side.market_info.base_asset
                balance = market.get_available_balance(token)
                required = arb_side.amount * arb_side.order_price if arb_side.is_buy else arb_side.amount
                if balance < required:
                    arb_side.amount = s_decimal_zero
                    self.logger().info(f"Insufficient balance for {market.display_name} "
                                       f"{token}: {balance} < {required}")
                    all_valid = False
        return all_valid

    def prioritize_evm_exchanges(self, arb_proposal: ArbProposal) -> ArbProposal:
        """Prioritize EVM exchanges in arbitrage proposals."""
        results = []
        for side in [arb_proposal.first_side, arb_proposal.second_side]:
            if self.is_gateway_market(side.market_info):
                results.insert(0, side)
            else:
                results.append(side)
        return ArbProposal(first_side=results[0], second_side=results[1])

    async def execute_multi_pair_arb_proposals(self, proposals: List[Tuple[str, ArbProposal]]):
        """Execute arbitrage proposals for multiple pairs."""
        for pair_name, arb_proposal in proposals:
            if any(p.amount <= s_decimal_zero for p in (arb_proposal.first_side, arb_proposal.second_side)):
                continue

            # Update tracking info
            self._pair_tracking[pair_name].active_orders_count += 2

            if not self._concurrent_orders_submission:
                arb_proposal = self.prioritize_evm_exchanges(arb_proposal)

            self.logger().info(f"Found arbitrage opportunity in {pair_name}!: {arb_proposal}")

            for arb_side in (arb_proposal.first_side, arb_proposal.second_side):
                side: str = "BUY" if arb_side.is_buy else "SELL"
                self.log_with_clock(logging.INFO,
                                    f"[{pair_name}] Placing {side} order for {arb_side.amount} "
                                    f"{arb_side.market_info.base_asset} at {arb_side.market_info.market.display_name} "
                                    f"at {arb_side.order_price} price")

                order_id: str = await self.place_arb_order(
                    arb_side.market_info,
                    arb_side.is_buy,
                    arb_side.amount,
                    arb_side.order_price
                )

                # Track order to pair mapping
                self._order_id_pair_map[order_id] = pair_name
                self._order_id_side_map[order_id] = arb_side

                if not self._concurrent_orders_submission:
                    await arb_side.completed_event.wait()
                    if arb_side.is_failed:
                        self.log_with_clock(logging.ERROR,
                                            f"Order {order_id} failed in {pair_name}. Dropping proposal.")
                        self._pair_tracking[pair_name].active_orders_count = max(0,
                                                                                 self._pair_tracking[pair_name].active_orders_count - 2)
                        return

            await arb_proposal.wait()

    async def place_arb_order(
            self,
            market_info: MarketTradingPairTuple,
            is_buy: bool,
            amount: Decimal,
            order_price: Decimal) -> str:
        """Place an arbitrage order."""
        place_order_fn: Callable[[MarketTradingPairTuple, Decimal, OrderType, Decimal], str] = \
            cast(Callable, self.buy_with_specific_market if is_buy else self.sell_with_specific_market)
        return place_order_fn(market_info, amount, market_info.market.get_taker_order_type(), order_price)

    def ready_for_new_arb_trades(self) -> bool:
        """Check if ready for new arbitrage trades."""
        # Count active orders across all pairs
        total_active_orders = sum(
            len(orders) for orders in self.market_info_to_active_orders.values()
        )

        # Allow new trades if we're under the concurrent limit
        max_orders = self._max_concurrent_pairs * 2  # 2 orders per pair
        return total_active_orders < max_orders

    def short_proposal_msg_all_pairs(self) -> str:
        """Create short proposal message for all pairs."""
        if not self._all_arb_proposals:
            return "No proposal data available."

        lines = []
        for pair_name, proposals in self._all_arb_proposals.items():
            if not proposals:
                lines.append(f"  {pair_name}: No proposals")
                continue

            best_proposal = max(proposals,
                                key=lambda p: p.profit_pct(rate_source=self._rate_source, account_for_fee=True))
            profit_pct = best_proposal.profit_pct(rate_source=self._rate_source, account_for_fee=True)

            side1 = "buy" if best_proposal.first_side.is_buy else "sell"
            side2 = "buy" if best_proposal.second_side.is_buy else "sell"
            market1 = best_proposal.first_side.market_info.market.display_name
            market2 = best_proposal.second_side.market_info.market.display_name

            lines.append(f"  {pair_name}: {side1} at {market1}, {side2} at {market2}: {profit_pct:.2%}")

        return "\n" + "\n".join(lines)

    async def format_status(self) -> str:
        """Format status display for the strategy."""
        if self._all_arb_proposals is None:
            return "  Multi-pair AMM arbitrage strategy is not ready, please try again later."

        lines = ["", f"  Multi-Pair AMM Arbitrage Strategy (Max concurrent pairs: {self._max_concurrent_pairs})"]

        # Markets overview
        all_markets = set()
        for config in self._pair_configs:
            all_markets.add(config.market_info_1)
            all_markets.add(config.market_info_2)

        columns = ["Exchange", "Market", "Sell Price", "Buy Price", "Mid Price"]
        data = []
        for market_info in all_markets:
            market, trading_pair, base_asset, quote_asset = market_info
            try:
                # Use a small amount for quote to avoid issues
                quote_amount = Decimal("0.01")
                buy_price = await market.get_quote_price(trading_pair, True, quote_amount)
                sell_price = await market.get_quote_price(trading_pair, False, quote_amount)

                buy_price = PerformanceMetrics.smart_round(Decimal(str(buy_price)), 8) if buy_price is not None else '-'
                sell_price = PerformanceMetrics.smart_round(Decimal(str(sell_price)), 8) if sell_price is not None else '-'
                mid_price = PerformanceMetrics.smart_round(((buy_price + sell_price) / 2), 8) if '-' not in [buy_price, sell_price] else '-'

                data.append([market.display_name, trading_pair, sell_price, buy_price, mid_price])
            except Exception as e:
                data.append([market.display_name, trading_pair, "Error", "Error", "Error"])

        markets_df = pd.DataFrame(data=data, columns=columns)
        lines.extend(["", "  Markets:"] + ["    " + line for line in markets_df.to_string(index=False).split("\n")])

        # Assets
        assets_df = self.wallet_balance_data_frame(list(all_markets))
        lines.extend(["", "  Assets:"] + ["    " + line for line in str(assets_df).split("\n")])

        # Pair status
        lines.extend(["", "  Trading Pairs Status:"] + format_pair_status(self._pair_tracking))

        # Profitability summary
        lines.extend(["", "  Profitability Summary:"] + [self.short_proposal_msg_all_pairs()])

        return "\n".join(lines)

    def set_order_completed(self, order_id: str):
        """Mark order as completed and update tracking."""
        arb_side: Optional[ArbProposalSide] = self._order_id_side_map.get(order_id)
        pair_name: Optional[str] = self._order_id_pair_map.get(order_id)

        if arb_side:
            arb_side.set_completed()

        if pair_name and pair_name in self._pair_tracking:
            self._pair_tracking[pair_name].active_orders_count = max(0,
                                                                     self._pair_tracking[pair_name].active_orders_count - 1)
            self._pair_tracking[pair_name].total_trades += 1

    def set_order_failed(self, order_id: str):
        """Mark order as failed and update tracking."""
        arb_side: Optional[ArbProposalSide] = self._order_id_side_map.get(order_id)
        pair_name: Optional[str] = self._order_id_pair_map.get(order_id)

        if arb_side:
            arb_side.set_failed()
            arb_side.set_completed()

        if pair_name and pair_name in self._pair_tracking:
            self._pair_tracking[pair_name].active_orders_count = max(0,
                                                                     self._pair_tracking[pair_name].active_orders_count - 1)

    def did_complete_buy_order(self, order_completed_event: BuyOrderCompletedEvent):
        """Handle buy order completion."""
        self.set_order_completed(order_id=order_completed_event.order_id)

        market_info: MarketTradingPairTuple = self.order_tracker.get_market_pair_from_order_id(
            order_completed_event.order_id
        )
        pair_name = self._order_id_pair_map.get(order_completed_event.order_id, "Unknown")

        log_msg: str = f"[{pair_name}] Buy order completed on {market_info.market.name}: {order_completed_event.order_id}."
        if self.is_gateway_market(market_info):
            log_msg += f" txHash: {order_completed_event.exchange_order_id}"
        self.log_with_clock(logging.INFO, log_msg)
        self.notify_hb_app_with_timestamp(f"[{pair_name}] Bought {order_completed_event.base_asset_amount:.8f} "
                                          f"{order_completed_event.base_asset}-{order_completed_event.quote_asset} "
                                          f"on {market_info.market.name}.")

    def did_complete_sell_order(self, order_completed_event: SellOrderCompletedEvent):
        """Handle sell order completion."""
        self.set_order_completed(order_id=order_completed_event.order_id)

        market_info: MarketTradingPairTuple = self.order_tracker.get_market_pair_from_order_id(
            order_completed_event.order_id
        )
        pair_name = self._order_id_pair_map.get(order_completed_event.order_id, "Unknown")

        log_msg: str = f"[{pair_name}] Sell order completed on {market_info.market.name}: {order_completed_event.order_id}."
        if self.is_gateway_market(market_info):
            log_msg += f" txHash: {order_completed_event.exchange_order_id}"
        self.log_with_clock(logging.INFO, log_msg)
        self.notify_hb_app_with_timestamp(f"[{pair_name}] Sold {order_completed_event.base_asset_amount:.8f} "
                                          f"{order_completed_event.base_asset}-{order_completed_event.quote_asset} "
                                          f"on {market_info.market.name}.")

    def did_fail_order(self, order_failed_event: MarketOrderFailureEvent):
        """Handle order failure."""
        self.set_order_failed(order_id=order_failed_event.order_id)

    def did_expire_order(self, expired_event: OrderExpiredEvent):
        """Handle order expiration."""
        self.set_order_completed(order_id=expired_event.order_id)

    @property
    def tracked_limit_orders(self) -> List[Tuple[ConnectorBase, LimitOrder]]:
        return self._sb_order_tracker.tracked_limit_orders

    @property
    def tracked_market_orders(self) -> List[Tuple[ConnectorBase, MarketOrder]]:
        return self._sb_order_tracker.tracked_market_orders

    def start(self, clock: Clock, timestamp: float):
        super().start(clock, timestamp)

    def stop(self, clock: Clock):
        if self._main_task is not None:
            self._main_task.cancel()
            self._main_task = None
        super().stop(clock)
