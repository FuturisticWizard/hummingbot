#!/usr/bin/env python3
"""
View arbitrage profits in readable format
"""

import sqlite3
from datetime import datetime
from decimal import Decimal


def view_profits(db_path: str, days: int = 30):
    """View all arbitrage profits in the last N days"""
    conn = sqlite3.connect(db_path)
    try:
        # Calculate timestamp for N days ago
        days_ago_timestamp = int((datetime.now().timestamp() - (days * 24 * 60 * 60)) * 1000)

        cursor = conn.execute('''
            SELECT
                timestamp, base_asset, buy_market, sell_market,
                amount_traded, buy_price, sell_price,
                buy_fee_amount, buy_fee_token, sell_fee_amount, sell_fee_token,
                gross_profit_usdt, net_profit_usdt, profit_percentage,
                buy_transaction_hash, sell_transaction_hash
            FROM ArbitrageProfit
            WHERE timestamp >= ?
            ORDER BY timestamp DESC
        ''', (days_ago_timestamp,))

        trades = cursor.fetchall()

        print(f"\n📊 ARBITRAGE PROFIT HISTORY (Last {days} days)")
        print("=" * 80)

        if not trades:
            print("No arbitrage trades found in the specified period.")
            return

        total_profit = Decimal('0')

        for i, trade in enumerate(trades, 1):
            timestamp, base_asset, buy_market, sell_market = trade[0:4]
            amount_traded, buy_price, sell_price = trade[4:7]
            buy_fee_amount, buy_fee_token, sell_fee_amount, sell_fee_token = trade[7:11]
            gross_profit_usdt, net_profit_usdt, profit_percentage = trade[11:14]
            buy_tx_hash, sell_tx_hash = trade[14:16]

            # Convert from storage format to human readable
            amount = Decimal(str(amount_traded)) / Decimal('1000000')
            buy_price_usd = Decimal(str(buy_price)) / Decimal('1000000')  # Correct price conversion
            sell_price_usd = Decimal(str(sell_price)) / Decimal('1000000')  # Correct price conversion
            buy_fee = Decimal(str(buy_fee_amount)) / Decimal('1000000')
            sell_fee = Decimal(str(sell_fee_amount)) / Decimal('1000000')
            gross_profit = Decimal(str(gross_profit_usdt)) / Decimal('1000000')
            net_profit = Decimal(str(net_profit_usdt)) / Decimal('1000000')
            profit_pct = Decimal(str(profit_percentage)) / Decimal('10000')

            total_profit += net_profit

            # Format timestamp
            dt = datetime.fromtimestamp(timestamp / 1000)

            print(f"\n--- Trade #{i} [{dt.strftime('%Y-%m-%d %H:%M:%S')}] ---")
            print(f"Asset: {base_asset}")
            print(f"Amount: {amount:.2f} {base_asset}")
            print(f"Buy:  ${buy_price_usd:.4f} on {buy_market} (Fee: {buy_fee:.6f} {buy_fee_token})")
            print(f"Sell: ${sell_price_usd:.4f} on {sell_market} (Fee: {sell_fee:.6f} {sell_fee_token})")
            print(f"Gross Profit: ${gross_profit:.4f} USDT")
            print(f"Net Profit: ${net_profit:.4f} USDT ({profit_pct:.2f}%)")

            if buy_tx_hash:
                print(f"Buy TX: {buy_tx_hash}")
            if sell_tx_hash:
                print(f"Sell TX: {sell_tx_hash}")

        print(f"\n💰 SUMMARY")
        print("=" * 30)
        print(f"Total Trades: {len(trades)}")
        print(f"Total Net Profit: ${total_profit:.4f} USDT")
        print(f"Average Profit per Trade: ${total_profit / len(trades):.4f} USDT")

        # Calculate win rate
        winning_trades = sum(1 for trade in trades if trade[12] > 0)  # net_profit_usdt > 0
        win_rate = (winning_trades / len(trades)) * 100
        print(f"Win Rate: {win_rate:.1f}% ({winning_trades}/{len(trades)})")

    except Exception as e:
        print(f"Error viewing profits: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    view_profits(db_path, days=1)  # Last 24 hours
