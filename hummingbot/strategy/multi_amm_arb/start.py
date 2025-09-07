from decimal import Decimal
from typing import List

from hummingbot.client.config.global_config_map import global_config_map
from hummingbot.strategy.market_trading_pair_tuple import MarketTradingPairTuple
from hummingbot.strategy.multi_amm_arb.data_types import PairConfig
from hummingbot.strategy.multi_amm_arb.multi_amm_arb import MultiAmmArbStrategy
from hummingbot.strategy.multi_amm_arb.multi_amm_arb_config_map import multi_amm_arb_config_map


def start(self):
    """
    Start the multi-AMM arbitrage strategy.
    """
    try:
        # Parse trading pairs configuration
        trading_pairs_str = multi_amm_arb_config_map["trading_pairs"].value
        order_amounts_str = multi_amm_arb_config_map["order_amounts"].value
        min_profitabilities_str = multi_amm_arb_config_map["min_profitabilities"].value
        market_1_slippage_buffers_str = multi_amm_arb_config_map["market_1_slippage_buffers"].value
        market_2_slippage_buffers_str = multi_amm_arb_config_map["market_2_slippage_buffers"].value
        pair_weights_str = multi_amm_arb_config_map["pair_weights"].value

        # Parse trading pairs
        pairs_config = []
        trading_pairs = [p.strip() for p in trading_pairs_str.split(",")]
        order_amounts = [Decimal(a.strip()) for a in order_amounts_str.split(",")]
        min_profitabilities = [Decimal(p.strip()) / 100 for p in min_profitabilities_str.split(",")]  # Convert % to decimal
        market_1_slippage_buffers = [Decimal(s.strip()) / 100 for s in market_1_slippage_buffers_str.split(",")]  # Convert % to decimal
        market_2_slippage_buffers = [Decimal(s.strip()) / 100 for s in market_2_slippage_buffers_str.split(",")]  # Convert % to decimal
        pair_weights = [Decimal(w.strip()) for w in pair_weights_str.split(",")]

        # Ensure all arrays have the same length
        num_pairs = len(trading_pairs)
        if len(order_amounts) != num_pairs:
            if len(order_amounts) == 1:
                order_amounts = order_amounts * num_pairs
            else:
                raise ValueError("Number of order amounts must match number of trading pairs")

        if len(min_profitabilities) != num_pairs:
            if len(min_profitabilities) == 1:
                min_profitabilities = min_profitabilities * num_pairs
            else:
                raise ValueError("Number of min profitabilities must match number of trading pairs")

        if len(market_1_slippage_buffers) != num_pairs:
            if len(market_1_slippage_buffers) == 1:
                market_1_slippage_buffers = market_1_slippage_buffers * num_pairs
            else:
                raise ValueError("Number of market 1 slippage buffers must match number of trading pairs")

        if len(market_2_slippage_buffers) != num_pairs:
            if len(market_2_slippage_buffers) == 1:
                market_2_slippage_buffers = market_2_slippage_buffers * num_pairs
            else:
                raise ValueError("Number of market 2 slippage buffers must match number of trading pairs")

        if len(pair_weights) != num_pairs:
            if len(pair_weights) == 1:
                pair_weights = pair_weights * num_pairs
            else:
                raise ValueError("Number of pair weights must match number of trading pairs")

        # Create PairConfig objects
        pair_configs: List[PairConfig] = []

        for i, pair_def in enumerate(trading_pairs):
            parts = pair_def.split(":")
            if len(parts) != 5:
                raise ValueError(f"Invalid pair format: {pair_def}. Expected format: 'pair_name:connector1:connector2:market1:market2'")

            pair_name, connector1, connector2, market1, market2 = [p.strip() for p in parts]

            # Get markets from the application
            market_1 = getattr(self, connector1)
            market_2 = getattr(self, connector2)

            # Create market trading pair tuples
            market_info_1 = MarketTradingPairTuple(market_1, market1, market1.split("-")[0], market1.split("-")[1])
            market_info_2 = MarketTradingPairTuple(market_2, market2, market2.split("-")[0], market2.split("-")[1])

            # Create pair configuration
            pair_config = PairConfig(
                pair_name=pair_name,
                market_info_1=market_info_1,
                market_info_2=market_info_2,
                order_amount=order_amounts[i],
                min_profitability=min_profitabilities[i],
                market_1_slippage_buffer=market_1_slippage_buffers[i],
                market_2_slippage_buffer=market_2_slippage_buffers[i],
                weight=pair_weights[i],
                enabled=True
            )

            pair_configs.append(pair_config)

        # Get other configuration parameters
        max_concurrent_pairs = multi_amm_arb_config_map["max_concurrent_pairs"].value
        concurrent_orders_submission = multi_amm_arb_config_map["concurrent_orders_submission"].value
        status_report_interval = multi_amm_arb_config_map["status_report_interval"].value

        # Rate source configuration
        rate_oracle_enabled = multi_amm_arb_config_map["rate_oracle_enabled"].value
        if rate_oracle_enabled:
            from hummingbot.core.rate_oracle.rate_oracle import RateOracle
            rate_source = RateOracle.get_instance()
        else:
            from hummingbot.core.rate_oracle.fixed_rate_source import FixedRateSource
            quote_conversion_rate = multi_amm_arb_config_map["quote_conversion_rate"].value
            rate_source = FixedRateSource()
            # Set the conversion rate - this would need to be configured based on the specific quote assets

        # Create and configure the strategy
        self.strategy = MultiAmmArbStrategy()

        self.strategy.init_params(
            pair_configs=pair_configs,
            max_concurrent_pairs=max_concurrent_pairs,
            concurrent_orders_submission=concurrent_orders_submission,
            status_report_interval=status_report_interval,
            rate_source=rate_source
        )

        self.logger().info(f"Multi-AMM Arbitrage strategy initialized with {len(pair_configs)} trading pairs:")
        for config in pair_configs:
            self.logger().info(f"  {config}")

    except Exception as e:
        self.logger().error(f"Error starting multi-AMM arbitrage strategy: {e}")
        raise
