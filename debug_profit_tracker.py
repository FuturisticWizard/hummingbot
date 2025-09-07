#!/usr/bin/env python3
"""
Debug the profit tracker with minimal dependencies
"""

import json
import sqlite3
from datetime import datetime
from decimal import Decimal


class MockRateOracle:
    """Mock rate oracle for testing"""

    def get_pair_rate(self, pair):
        """Return mock rates for testing"""
        # For testing, return reasonable rates
        if pair == "WIF-USDT" or pair == "WIF-USDC":
            return 0.82  # Approximate WIF price from data
        elif "USDT" in pair or "USDC" in pair:
            return 1.0  # USD stablecoins
        return None


def debug_calculation():
    """Debug the profit calculation with actual database data"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    # Get the most recent trades
    conn = sqlite3.connect(db_path)
    cursor = conn.execute('''
        SELECT * FROM TradeFill
        WHERE timestamp >= ?
        AND strategy = 'amm_arb'
        ORDER BY timestamp DESC
        LIMIT 10
    ''', (int((datetime.now().timestamp() - 24 * 60 * 60) * 1000),))  # Last 24 hours

    trades = []
    columns = [desc[0] for desc in cursor.description]
    for row in cursor.fetchall():
        trade = dict(zip(columns, row))
        trades.append(trade)
    conn.close()

    print(f"Found {len(trades)} recent trades")

    # Match buy and sell trades
    buy_trades = [t for t in trades if t['trade_type'] == 'BUY']
    sell_trades = [t for t in trades if t['trade_type'] == 'SELL']

    print(f"Buy trades: {len(buy_trades)}, Sell trades: {len(sell_trades)}")

    # Take the most recent buy/sell pair
    if buy_trades and sell_trades:
        buy_trade = buy_trades[0]  # Most recent buy
        sell_trade = sell_trades[0]  # Most recent sell

        print(f"\n=== DEBUGGING PROFIT CALCULATION ===")
        print(f"Buy trade: {buy_trade['amount'] / 1000000:.2f} {buy_trade['base_asset']} @ ${buy_trade['price'] / 1000000:.4f} on {buy_trade['market']}")
        print(f"Sell trade: {sell_trade['amount'] / 1000000:.2f} {sell_trade['base_asset']} @ ${sell_trade['price'] / 1000000:.4f} on {sell_trade['market']}")

        # Extract trade data - all stored as micro units
        amount_traded = Decimal(str(buy_trade['amount'])) / Decimal('1000000')
        buy_price = Decimal(str(buy_trade['price'])) / Decimal('1000000')
        sell_price = Decimal(str(sell_trade['price'])) / Decimal('1000000')

        print(f"\nConverted values:")
        print(f"Amount: {amount_traded}")
        print(f"Buy price: ${buy_price}")
        print(f"Sell price: ${sell_price}")

        # Parse fees
        buy_fee_data = json.loads(buy_trade['trade_fee'])
        sell_fee_data = json.loads(sell_trade['trade_fee'])

        buy_fee_amount = Decimal('0')
        buy_fee_token = buy_trade['quote_asset']
        sell_fee_amount = Decimal('0')
        sell_fee_token = sell_trade['quote_asset']

        # Extract buy fees
        if buy_fee_data.get('flat_fees'):
            for fee in buy_fee_data['flat_fees']:
                buy_fee_amount += Decimal(str(fee['amount']))
                buy_fee_token = fee['token']

        # Extract sell fees
        if sell_fee_data.get('flat_fees'):
            for fee in sell_fee_data['flat_fees']:
                sell_fee_amount += Decimal(str(fee['amount']))
                sell_fee_token = fee['token']

        print(f"\nFees:")
        print(f"Buy fee: {buy_fee_amount} {buy_fee_token}")
        print(f"Sell fee: {sell_fee_amount} {sell_fee_token}")

        # Get conversion rates using mock oracle
        oracle = MockRateOracle()

        # Get rates for quote assets
        buy_quote_to_usdt = Decimal('1.0') if buy_trade['quote_asset'] in ['USDT', 'USDC'] else Decimal('1.0')
        sell_quote_to_usdt = Decimal('1.0') if sell_trade['quote_asset'] in ['USDT', 'USDC'] else Decimal('1.0')

        # Get rates for fee tokens
        if buy_fee_token in ['USDT', 'USDC']:
            buy_fee_to_usdt = Decimal('1.0')
        else:
            # For WIF or other tokens, use oracle rate
            rate = oracle.get_pair_rate(f"{buy_fee_token}-USDT")
            buy_fee_to_usdt = Decimal(str(rate)) if rate else Decimal('1.0')

        if sell_fee_token in ['USDT', 'USDC']:
            sell_fee_to_usdt = Decimal('1.0')
        else:
            rate = oracle.get_pair_rate(f"{sell_fee_token}-USDT")
            sell_fee_to_usdt = Decimal(str(rate)) if rate else Decimal('1.0')

        print(f"\nConversion rates:")
        print(f"Buy quote ({buy_trade['quote_asset']}) to USDT: {buy_quote_to_usdt}")
        print(f"Sell quote ({sell_trade['quote_asset']}) to USDT: {sell_quote_to_usdt}")
        print(f"Buy fee ({buy_fee_token}) to USDT: {buy_fee_to_usdt}")
        print(f"Sell fee ({sell_fee_token}) to USDT: {sell_fee_to_usdt}")

        # Calculate costs and revenues - FIXED VERSION
        buy_amount_usd = amount_traded * buy_price * buy_quote_to_usdt
        buy_fee_usd = buy_fee_amount * buy_fee_to_usdt
        buy_cost_usdt = buy_amount_usd + buy_fee_usd

        sell_amount_usd = amount_traded * sell_price * sell_quote_to_usdt
        sell_fee_usd = sell_fee_amount * sell_fee_to_usdt
        sell_revenue_usdt = sell_amount_usd - sell_fee_usd

        # Calculate profit
        gross_profit_usdt = sell_amount_usd - buy_amount_usd  # Before fees
        net_profit_usdt = sell_revenue_usdt - buy_cost_usdt   # After fees
        profit_percentage = (net_profit_usdt / buy_cost_usdt * Decimal('100')) if buy_cost_usdt > 0 else Decimal('0')

        print(f"\n=== PROFIT CALCULATION ===")
        print(f"Buy amount USD: ${buy_amount_usd:.6f}")
        print(f"Buy fee USD: ${buy_fee_usd:.6f}")
        print(f"Buy cost total: ${buy_cost_usdt:.6f}")

        print(f"\nSell amount USD: ${sell_amount_usd:.6f}")
        print(f"Sell fee USD: ${sell_fee_usd:.6f}")
        print(f"Sell revenue total: ${sell_revenue_usdt:.6f}")

        print(f"\nGross profit: ${gross_profit_usdt:.6f}")
        print(f"Net profit: ${net_profit_usdt:.6f}")
        print(f"Profit %: {profit_percentage:.4f}%")

        # Show what would be stored in database (micro units)
        stored_net_profit = int(net_profit_usdt * Decimal('1000000'))
        print(f"\nStored in DB (micro units): {stored_net_profit}")
        print(f"When displayed: ${stored_net_profit / 1000000:.6f}")

        # Compare with current database value
        conn = sqlite3.connect(db_path)
        cursor = conn.execute('SELECT net_profit_usdt FROM ArbitrageProfit ORDER BY timestamp DESC LIMIT 1')
        result = cursor.fetchone()
        if result:
            current_stored = result[0]
            current_displayed = current_stored / 1000000
            print(f"\nCurrent in DB: {current_stored} (displays as ${current_displayed:.6f})")
            print(f"Difference: ${abs(current_displayed - float(net_profit_usdt)):.6f}")
        conn.close()


if __name__ == "__main__":
    debug_calculation()
