from decimal import Decimal
from typing import Dict, List

from hummingbot.client.config.config_validators import (
    validate_bool,
    validate_connector,
    validate_decimal,
    validate_int,
    validate_market_trading_pair,
)
from hummingbot.client.config.config_var import ConfigVar
from hummingbot.client.settings import AllConnectorSettings, required_exchanges, requried_connector_trading_pairs


def exchange_on_validated(value: str) -> None:
    required_exchanges.add(value)


def validate_trading_pairs_config(value: str) -> None:
    """Validate the trading pairs configuration string."""
    try:
        pairs = value.split(",")
        if len(pairs) == 0:
            raise ValueError("At least one trading pair must be specified")

        for pair_def in pairs:
            parts = pair_def.strip().split(":")
            if len(parts) != 5:
                raise ValueError(f"Invalid pair format: {pair_def}. Expected format: 'pair_name:connector1:connector2:market1:market2'")

            pair_name, connector1, connector2, market1, market2 = [p.strip() for p in parts]

            # Validate connectors exist
            if connector1 not in AllConnectorSettings.get_connector_settings():
                raise ValueError(f"Unknown connector: {connector1}")
            if connector2 not in AllConnectorSettings.get_connector_settings():
                raise ValueError(f"Unknown connector: {connector2}")

    except Exception as e:
        raise ValueError(f"Invalid trading pairs configuration: {e}")


def trading_pairs_on_validated(value: str) -> None:
    """Process validated trading pairs and update required exchanges."""
    pairs = value.split(",")
    connectors = set()

    for pair_def in pairs:
        parts = pair_def.strip().split(":")
        if len(parts) == 5:
            _, connector1, connector2, market1, market2 = [p.strip() for p in parts]
            connectors.add(connector1)
            connectors.add(connector2)

            # Add to required connector trading pairs
            if connector1 not in requried_connector_trading_pairs:
                requried_connector_trading_pairs[connector1] = []
            if market1 not in requried_connector_trading_pairs[connector1]:
                requried_connector_trading_pairs[connector1].append(market1)

            if connector2 not in requried_connector_trading_pairs:
                requried_connector_trading_pairs[connector2] = []
            if market2 not in requried_connector_trading_pairs[connector2]:
                requried_connector_trading_pairs[connector2].append(market2)

    # Add all connectors to required exchanges
    for connector in connectors:
        required_exchanges.add(connector)


def trading_pairs_prompt() -> str:
    return (
        "Enter your trading pairs configuration in the format:\n"
        "pair_name:connector1:connector2:market1:market2\n"
        "Multiple pairs separated by commas.\n"
        "Example: BTC-USDT:binance:uniswap_ethereum:BTC-USDT:WBTC-USDT,ETH-USDC:coinbase_pro:sushiswap_ethereum:ETH-USD:ETH-USDC\n"
        ">>> "
    )


def order_amounts_prompt() -> str:
    return (
        "Enter order amounts for each pair (same order as pairs config).\n"
        "Format: amount1,amount2,amount3\n"
        "Example: 0.01,1.0,0.5\n"
        ">>> "
    )


def min_profitabilities_prompt() -> str:
    return (
        "Enter minimum profitabilities for each pair in % (same order as pairs config).\n"
        "Format: profit1,profit2,profit3\n"
        "Example: 0.5,0.3,0.4\n"
        ">>> "
    )


def slippage_buffers_1_prompt() -> str:
    return (
        "Enter slippage buffers for first connectors in % (same order as pairs config).\n"
        "Format: buffer1,buffer2,buffer3\n"
        "Example: 0.1,0.2,0.1\n"
        ">>> "
    )


def slippage_buffers_2_prompt() -> str:
    return (
        "Enter slippage buffers for second connectors in % (same order as pairs config).\n"
        "Format: buffer1,buffer2,buffer3\n"
        "Example: 1.0,1.5,1.0\n"
        ">>> "
    )


def pair_weights_prompt() -> str:
    return (
        "Enter weights for each pair (same order as pairs config).\n"
        "Higher weights = higher priority. Format: weight1,weight2,weight3\n"
        "Example: 1.0,0.8,1.2\n"
        ">>> "
    )


def validate_comma_separated_decimals(value: str) -> None:
    """Validate comma-separated decimal values."""
    try:
        values = [Decimal(v.strip()) for v in value.split(",")]
        if any(v < 0 for v in values):
            raise ValueError("All values must be non-negative")
    except Exception as e:
        raise ValueError(f"Invalid comma-separated decimal format: {e}")


def validate_positive_comma_separated_decimals(value: str) -> None:
    """Validate comma-separated positive decimal values."""
    try:
        values = [Decimal(v.strip()) for v in value.split(",")]
        if any(v <= 0 for v in values):
            raise ValueError("All values must be positive")
    except Exception as e:
        raise ValueError(f"Invalid comma-separated positive decimal format: {e}")


multi_amm_arb_config_map = {
    "strategy": ConfigVar(
        key="strategy",
        prompt="",
        default="multi_amm_arb"),

    "trading_pairs": ConfigVar(
        key="trading_pairs",
        prompt=trading_pairs_prompt,
        prompt_on_new=True,
        validator=validate_trading_pairs_config,
        on_validated=trading_pairs_on_validated),

    "order_amounts": ConfigVar(
        key="order_amounts",
        prompt=order_amounts_prompt,
        prompt_on_new=True,
        validator=validate_positive_comma_separated_decimals,
        type_str="str"),

    "min_profitabilities": ConfigVar(
        key="min_profitabilities",
        prompt=min_profitabilities_prompt,
        prompt_on_new=True,
        validator=validate_comma_separated_decimals,
        type_str="str"),

    "market_1_slippage_buffers": ConfigVar(
        key="market_1_slippage_buffers",
        prompt=slippage_buffers_1_prompt,
        prompt_on_new=True,
        default="0.0",
        validator=validate_comma_separated_decimals,
        type_str="str"),

    "market_2_slippage_buffers": ConfigVar(
        key="market_2_slippage_buffers",
        prompt=slippage_buffers_2_prompt,
        prompt_on_new=True,
        default="1.0",
        validator=validate_comma_separated_decimals,
        type_str="str"),

    "pair_weights": ConfigVar(
        key="pair_weights",
        prompt=pair_weights_prompt,
        prompt_on_new=True,
        default="1.0",
        validator=validate_positive_comma_separated_decimals,
        type_str="str"),

    "max_concurrent_pairs": ConfigVar(
        key="max_concurrent_pairs",
        prompt="What is the maximum number of pairs to trade simultaneously? >>> ",
        prompt_on_new=True,
        default=3,
        validator=lambda v: validate_int(v, 1, 10),
        type_str="int"),

    "concurrent_orders_submission": ConfigVar(
        key="concurrent_orders_submission",
        prompt="Do you want to submit both arbitrage orders concurrently (Yes/No)? "
               "If No, the bot will wait for first connector order filled before submitting the other order >>> ",
        prompt_on_new=True,
        default=True,
        validator=validate_bool,
        type_str="bool"),

    "rate_oracle_enabled": ConfigVar(
        key="rate_oracle_enabled",
        prompt="Do you want to use the rate oracle for currency conversion? (Yes/No) >>> ",
        default=True,
        validator=validate_bool,
        type_str="bool"),

    "quote_conversion_rate": ConfigVar(
        key="quote_conversion_rate",
        prompt="What is the fixed rate used to convert quote assets across pairs (only used if rate_oracle_enabled is False)? >>> ",
        default=Decimal("1"),
        validator=lambda v: validate_decimal(v, Decimal("0")),
        prompt_on_new=False,
        type_str="decimal"),

    "status_report_interval": ConfigVar(
        key="status_report_interval",
        prompt="How often do you want to receive status reports (in seconds)? >>> ",
        default=900,
        validator=lambda v: validate_int(v, 60),
        prompt_on_new=False,
        type_str="int"),
}
