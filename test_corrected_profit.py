#!/usr/bin/env python3
"""
Test the corrected profit tracker calculation
"""

import json
import sqlite3
from datetime import datetime
from decimal import Decimal


class MockRateOracle:
    """Mock rate oracle that returns reasonable rates"""

    def get_pair_rate(self, pair):
        """Return mock rates for testing"""
        if pair == "WIF-USDT" or pair == "WIF-USDC":
            return 0.82  # Approximate WIF price
        elif "USDT" in pair or "USDC" in pair:
            return 1.0  # USD stablecoins
        return None


def get_conversion_rate_to_usdt(token, oracle):
    """Get conversion rate from token to USDT"""
    if token in ['USDT', 'USDC']:
        return Decimal('1.0')  # Assume USDC ≈ USDT

    # For other tokens, try to get rate from oracle
    rate = oracle.get_pair_rate(f"{token}-USDT")
    if rate and rate > 0:
        return Decimal(str(rate))

    # Try alternative rate pairs
    rate = oracle.get_pair_rate(f"{token}-USDC")
    if rate and rate > 0:
        return Decimal(str(rate))  # USDC ≈ USDT

    # Fallback to 1.0 if no rate available
    print(f"Warning: No rate available for {token}, using 1.0")
    return Decimal('1.0')


def calculate_arbitrage_profit_corrected(buy_trade, sell_trade, oracle):
    """
    Calculate actual profit from completed arbitrage pair using corrected logic
    """
    try:
        # Extract trade data - all stored as micro units in database
        amount_traded = Decimal(str(buy_trade['amount'])) / Decimal('1000000')  # Convert from micro units
        buy_price = Decimal(str(buy_trade['price'])) / Decimal('1000000')  # Convert from micro units
        sell_price = Decimal(str(sell_trade['price'])) / Decimal('1000000')  # Convert from micro units

        print(f"Processing arbitrage: {amount_traded} {buy_trade['base_asset']} - Buy @ ${buy_price:.6f}, Sell @ ${sell_price:.6f}")

        # Parse fees
        buy_fee_data = json.loads(buy_trade['trade_fee'])
        sell_fee_data = json.loads(sell_trade['trade_fee'])

        # Extract fee amounts
        buy_fee_amount = Decimal('0')
        buy_fee_token = buy_trade['quote_asset']
        sell_fee_amount = Decimal('0')
        sell_fee_token = sell_trade['quote_asset']

        # Process buy trade fees
        if buy_fee_data.get('flat_fees'):
            for fee in buy_fee_data['flat_fees']:
                buy_fee_amount += Decimal(str(fee['amount']))
                buy_fee_token = fee['token']

        # Process sell trade fees
        if sell_fee_data.get('flat_fees'):
            for fee in sell_fee_data['flat_fees']:
                sell_fee_amount += Decimal(str(fee['amount']))
                sell_fee_token = fee['token']

        print(f"Fees: Buy {buy_fee_amount} {buy_fee_token}, Sell {sell_fee_amount} {sell_fee_token}")

        # Get conversion rates to USDT
        buy_quote_to_usdt = get_conversion_rate_to_usdt(buy_trade['quote_asset'], oracle)
        sell_quote_to_usdt = get_conversion_rate_to_usdt(sell_trade['quote_asset'], oracle)
        buy_fee_to_usdt = get_conversion_rate_to_usdt(buy_fee_token, oracle)
        sell_fee_to_usdt = get_conversion_rate_to_usdt(sell_fee_token, oracle)

        print(f"Rates: {buy_trade['quote_asset']}={buy_quote_to_usdt}, {sell_trade['quote_asset']}={sell_quote_to_usdt}, {buy_fee_token}={buy_fee_to_usdt}, {sell_fee_token}={sell_fee_to_usdt}")

        # Calculate costs and revenues in USD equivalent
        buy_amount_usd = amount_traded * buy_price * buy_quote_to_usdt
        buy_fee_usd = buy_fee_amount * buy_fee_to_usdt
        buy_cost_usdt = buy_amount_usd + buy_fee_usd

        sell_amount_usd = amount_traded * sell_price * sell_quote_to_usdt
        sell_fee_usd = sell_fee_amount * sell_fee_to_usdt
        sell_revenue_usdt = sell_amount_usd - sell_fee_usd

        # Calculate profit
        gross_profit_usdt = sell_amount_usd - buy_amount_usd  # Profit before fees
        net_profit_usdt = sell_revenue_usdt - buy_cost_usdt   # Profit after fees
        profit_percentage = (net_profit_usdt / buy_cost_usdt * Decimal('100')) if buy_cost_usdt > 0 else Decimal('0')

        print(f"Profit calculation: Buy cost ${buy_cost_usdt:.6f}, Sell revenue ${sell_revenue_usdt:.6f}, Net profit ${net_profit_usdt:.6f}")

        return {
            'net_profit_usdt': net_profit_usdt,
            'gross_profit_usdt': gross_profit_usdt,
            'profit_percentage': profit_percentage,
            'buy_cost_usdt': buy_cost_usdt,
            'sell_revenue_usdt': sell_revenue_usdt
        }

    except Exception as e:
        print(f"Error calculating arbitrage profit: {e}")
        return {}


def test_with_recent_trades():
    """Test with recent trades from the database"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    oracle = MockRateOracle()

    # Get recent trades
    conn = sqlite3.connect(db_path)
    cursor = conn.execute('''
        SELECT * FROM TradeFill
        WHERE timestamp >= ?
        AND strategy = 'amm_arb'
        ORDER BY timestamp DESC
        LIMIT 4
    ''', (int((datetime.now().timestamp() - 24 * 60 * 60) * 1000),))

    trades = []
    columns = [desc[0] for desc in cursor.description]
    for row in cursor.fetchall():
        trade = dict(zip(columns, row))
        trades.append(trade)
    conn.close()

    # Separate buy and sell trades
    buy_trades = [t for t in trades if t['trade_type'] == 'BUY']
    sell_trades = [t for t in trades if t['trade_type'] == 'SELL']

    print(f"Found {len(buy_trades)} buy trades and {len(sell_trades)} sell trades")

    # Test with the most recent pair
    if buy_trades and sell_trades:
        buy_trade = buy_trades[0]  # Most recent buy
        sell_trade = sell_trades[0]  # Most recent sell

        print(f"\n=== TESTING CORRECTED CALCULATION ===")
        print(f"Buy: {buy_trade['amount'] / 1000000:.2f} {buy_trade['base_asset']} @ ${buy_trade['price'] / 1000000:.6f}")
        print(f"Sell: {sell_trade['amount'] / 1000000:.2f} {sell_trade['base_asset']} @ ${sell_trade['price'] / 1000000:.6f}")

        result = calculate_arbitrage_profit_corrected(buy_trade, sell_trade, oracle)

        if result:
            print(f"\n=== RESULTS ===")
            print(f"Net Profit: ${result['net_profit_usdt']:.6f} USDT")
            print(f"Gross Profit: ${result['gross_profit_usdt']:.6f} USDT")
            print(f"Profit %: {result['profit_percentage']:.4f}%")
            print(f"Buy Cost: ${result['buy_cost_usdt']:.6f}")
            print(f"Sell Revenue: ${result['sell_revenue_usdt']:.6f}")

            # Compare with manual calculation from test_profit_fix.py
            print(f"\n=== COMPARISON ===")
            print("Expected from manual calc: ~-$0.034127")
            print(f"Calculated: ${result['net_profit_usdt']:.6f}")
            print(f"Difference: ${abs(result['net_profit_usdt'] + Decimal('0.034127')):.6f}")
    else:
        print("No trades found to test with")


if __name__ == "__main__":
    test_with_recent_trades()
