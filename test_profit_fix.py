#!/usr/bin/env python3
"""
Test script for the fixed profit tracker
"""

import sqlite3
from datetime import datetime
from decimal import Decimal


def test_recent_trades():
    """Test with the recent trades from your database"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    # Get recent trades
    conn = sqlite3.connect(db_path)
    cursor = conn.execute('''
        SELECT timestamp, market, symbol, base_asset, quote_asset, trade_type,
               price/1000 as price, amount/1000000 as amount, trade_fee, exchange_trade_id
        FROM TradeFill
        WHERE timestamp >= ?
        ORDER BY timestamp DESC
    ''', (int((datetime.now().timestamp() - 3600) * 1000),))  # Last hour

    trades = cursor.fetchall()
    conn.close()

    print("Recent Trades:")
    for trade in trades:
        timestamp, market, symbol, base_asset, quote_asset, trade_type, price, amount, trade_fee, tx_id = trade
        dt = datetime.fromtimestamp(timestamp / 1000)
        print(f"{dt.strftime('%H:%M:%S')} | {trade_type} {amount:.2f} {base_asset} @ ${price:.4f} on {market}")

    # Manual profit calculation for the specific trades we found
    print("\n=== Manual Profit Calculation ===")

    # Trade 1: BUY 10 WIF @ 0.834 on MEXC
    # Trade 2: SELL 10 WIF @ 0.836 on Jupiter
    buy1_cost = 10 * 0.834 + 0.00417  # Amount * price + fee
    sell1_revenue = 10 * 0.836 - 0.000011203  # Amount * price - fee
    profit1 = sell1_revenue - buy1_cost

    print(f"First Arbitrage:")
    print(f"  Buy Cost:  ${buy1_cost:.6f} (10 WIF @ $0.834 + $0.00417 fee)")
    print(f"  Sell Revenue: ${sell1_revenue:.6f} (10 WIF @ $0.836 - $0.000011203 fee)")
    print(f"  Profit: ${profit1:.6f}")

    # Trade 3: BUY 10 WIF @ 0.821 on Jupiter
    # Trade 4: SELL 10 WIF @ 0.818 on MEXC
    buy2_cost = 10 * 0.821 + 0.000037188  # Amount * price + fee
    sell2_revenue = 10 * 0.818 - 0.00409  # Amount * price - fee
    profit2 = sell2_revenue - buy2_cost

    print(f"\nSecond Arbitrage:")
    print(f"  Buy Cost:  ${buy2_cost:.6f} (10 WIF @ $0.821 + $0.000037188 fee)")
    print(f"  Sell Revenue: ${sell2_revenue:.6f} (10 WIF @ $0.818 - $0.00409 fee)")
    print(f"  Profit: ${profit2:.6f}")

    total_profit = profit1 + profit2
    print(f"\nTotal Actual Profit: ${total_profit:.6f}")
    print(f"This should be around -$0.018, NOT -$37.88!")


if __name__ == "__main__":
    test_recent_trades()
