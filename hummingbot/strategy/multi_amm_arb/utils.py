import logging
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from hummingbot.core.rate_oracle.rate_oracle import RateOracle
from hummingbot.strategy.amm_arb.utils import ArbProposal, create_arb_proposals
from hummingbot.strategy.multi_amm_arb.data_types import PairConfig, PairTrackingInfo


async def create_multi_pair_arb_proposals(
    pair_configs: List[PairConfig],
    rate_source: Optional[RateOracle] = None
) -> Dict[str, List[ArbProposal]]:
    """
    Create arbitrage proposals for multiple trading pairs.

    :param pair_configs: List of pair configurations
    :param rate_source: Rate oracle for currency conversion
    :return: Dictionary mapping pair names to their arbitrage proposals
    """
    all_proposals = {}

    for pair_config in pair_configs:
        if not pair_config.enabled:
            continue

        try:
            proposals = await create_arb_proposals(
                market_info_1=pair_config.market_info_1,
                market_info_2=pair_config.market_info_2,
                market_1_extra_flat_fees=(
                    [getattr(pair_config.market_info_1.market, "network_transaction_fee")]
                    if hasattr(pair_config.market_info_1.market, "network_transaction_fee")
                    else []
                ),
                market_2_extra_flat_fees=(
                    [getattr(pair_config.market_info_2.market, "network_transaction_fee")]
                    if hasattr(pair_config.market_info_2.market, "network_transaction_fee")
                    else []
                ),
                order_amount=pair_config.order_amount,
            )
            all_proposals[pair_config.pair_name] = proposals
        except Exception as e:
            logging.getLogger(__name__).error(f"Error creating proposals for {pair_config.pair_name}: {e}")
            all_proposals[pair_config.pair_name] = []

    return all_proposals


def filter_profitable_proposals(
    proposals_by_pair: Dict[str, List[ArbProposal]],
    pair_tracking: Dict[str, PairTrackingInfo],
    rate_source: Optional[RateOracle] = None
) -> Dict[str, List[ArbProposal]]:
    """
    Filter arbitrage proposals to only include profitable ones.

    :param proposals_by_pair: Dictionary of proposals by pair name
    :param pair_tracking: Dictionary of pair tracking information
    :param rate_source: Rate oracle for currency conversion
    :return: Dictionary of filtered profitable proposals
    """
    profitable_proposals = {}

    for pair_name, proposals in proposals_by_pair.items():
        if pair_name not in pair_tracking:
            continue

        pair_info = pair_tracking[pair_name]
        min_profit = pair_info.pair_config.min_profitability

        filtered_proposals = [
            proposal.copy() for proposal in proposals
            if proposal.profit_pct(rate_source=rate_source, account_for_fee=True) >= min_profit
        ]

        if filtered_proposals:
            profitable_proposals[pair_name] = filtered_proposals
            # Update last profitability for tracking
            best_profit = max(
                proposal.profit_pct(rate_source=rate_source, account_for_fee=True)
                for proposal in filtered_proposals
            )
            pair_info.last_profitability = best_profit
        else:
            pair_info.last_profitability = (
                max(proposal.profit_pct(rate_source=rate_source, account_for_fee=True)
                    for proposal in proposals) if proposals else Decimal("0")
            )

    return profitable_proposals


def prioritize_proposals_by_profitability(
    profitable_proposals: Dict[str, List[ArbProposal]],
    pair_tracking: Dict[str, PairTrackingInfo],
    max_concurrent_pairs: int = 3,
    rate_source: Optional[RateOracle] = None
) -> List[Tuple[str, ArbProposal]]:
    """
    Prioritize and select the best arbitrage proposals across all pairs.

    :param profitable_proposals: Dictionary of profitable proposals by pair
    :param pair_tracking: Dictionary of pair tracking information
    :param max_concurrent_pairs: Maximum number of pairs to trade simultaneously
    :param rate_source: Rate oracle for currency conversion
    :return: List of prioritized (pair_name, proposal) tuples
    """
    all_weighted_proposals = []

    for pair_name, proposals in profitable_proposals.items():
        if pair_name not in pair_tracking:
            continue

        pair_info = pair_tracking[pair_name]
        if not pair_info.can_trade():
            continue

        # Get the best proposal for this pair
        best_proposal = max(
            proposals,
            key=lambda p: p.profit_pct(rate_source=rate_source, account_for_fee=True)
        )

        # Calculate weighted score
        profit_pct = best_proposal.profit_pct(rate_source=rate_source, account_for_fee=True)
        weight = pair_info.pair_config.weight
        weighted_score = profit_pct * weight

        all_weighted_proposals.append((weighted_score, pair_name, best_proposal))

    # Sort by weighted score (descending) and limit by max concurrent pairs
    all_weighted_proposals.sort(reverse=True, key=lambda x: x[0])

    return [(pair_name, proposal) for _, pair_name, proposal in all_weighted_proposals[:max_concurrent_pairs]]


def format_pair_status(pair_tracking: Dict[str, PairTrackingInfo]) -> List[str]:
    """
    Format status information for all trading pairs.

    :param pair_tracking: Dictionary of pair tracking information
    :return: List of formatted status strings
    """
    lines = []

    for pair_name, info in pair_tracking.items():
        status = "✓" if info.can_trade() else "✗"
        profit_str = f"{info.last_profitability:.2%}" if info.last_profitability is not None else "N/A"

        lines.append(
            f"    {status} {pair_name}: "
            f"Profit: {profit_str}, "
            f"Active Orders: {info.active_orders_count}, "
            f"Total Trades: {info.total_trades}"
        )

        if info.is_blocked:
            lines.append(f"      ⚠ Blocked: {info.block_reason}")

    return lines
