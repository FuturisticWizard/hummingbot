#!/usr/bin/env python3
"""
Debug script to check active orders and understand cooldown issue
"""

import sqlite3
from datetime import datetime


def check_database_orders():
    """Check what's in the database for order tracking"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    # Get database connection
    conn = sqlite3.connect(db_path)

    # Check all tables
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"Available tables: {tables}")

    # Check recent orders
    if 'Order' in tables:
        print(f"\n=== RECENT ORDERS (from Order table) ===")
        cursor = conn.execute('''
            SELECT config_file_path, market, symbol, order_id, trade_type, order_type,
                   amount/1000000 as amount, price/1000000 as price, status,
                   timestamp, creation_timestamp, last_update_timestamp,
                   exchange_order_id
            FROM "Order"
            ORDER BY timestamp DESC
            LIMIT 10
        ''')

        print("Config | Market | Symbol | Order ID | Type | Status | Amount | Price | Timestamp")
        print("-" * 100)
        for row in cursor.fetchall():
            config, market, symbol, order_id, trade_type, order_type, amount, price, status, ts, create_ts, update_ts, ex_id = row
            dt = datetime.fromtimestamp(ts / 1000) if ts else "None"
            print(f"{config[:15]:<15} | {market:<10} | {symbol:<8} | {order_id[-8:]:<8} | {trade_type:<4} | {status:<12} | {amount:>6.2f} | ${price:>7.4f} | {dt}")

    # Check recent trade fills
    if 'TradeFill' in tables:
        print(f"\n=== RECENT TRADE FILLS ===")
        cursor = conn.execute('''
            SELECT config_file_path, market, symbol, order_id, trade_type, order_type,
                   amount/1000000 as amount, price/1000000 as price, timestamp,
                   exchange_trade_id
            FROM TradeFill
            WHERE timestamp >= ?
            ORDER BY timestamp DESC
            LIMIT 10
        ''', (int((datetime.now().timestamp() - 3600) * 1000),))  # Last hour

        print("Config | Market | Symbol | Order ID | Type | Amount | Price | Timestamp | Ex Trade ID")
        print("-" * 110)
        for row in cursor.fetchall():
            config, market, symbol, order_id, trade_type, order_type, amount, price, ts, ex_trade_id = row
            dt = datetime.fromtimestamp(ts / 1000)
            print(f"{config[:15]:<15} | {market:<10} | {symbol:<8} | {order_id[-8:]:<8} | {trade_type:<4} | {amount:>6.2f} | ${price:>7.4f} | {dt.strftime('%H:%M:%S'):<8} | {ex_trade_id}")

    conn.close()

    # Check for potential stuck orders
    print(f"\n=== ANALYSIS ===")
    print("Looking for potential issues:")

    conn = sqlite3.connect(db_path)

    # Check for orders that are not FILLED but have trade fills
    if 'Order' in tables and 'TradeFill' in tables:
        cursor = conn.execute('''
            SELECT DISTINCT o.order_id, o.status, COUNT(tf.order_id) as fill_count
            FROM "Order" o
            LEFT JOIN TradeFill tf ON o.order_id = tf.order_id
            WHERE o.timestamp >= ?
            GROUP BY o.order_id, o.status
            ORDER BY o.timestamp DESC
            LIMIT 20
        ''', (int((datetime.now().timestamp() - 3600) * 1000),))

        print("\nOrder Status vs Trade Fills (last hour):")
        print("Order ID | Status | Fill Count")
        print("-" * 40)
        for row in cursor.fetchall():
            order_id, status, fill_count = row
            status_flag = "⚠️" if (fill_count > 0 and status != "FILLED") else "✅"
            print(f"{order_id[-12:]:<12} | {status:<12} | {fill_count:<3} {status_flag}")

    conn.close()


def analyze_cooldown_timing():
    """Analyze timing between trades"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    conn = sqlite3.connect(db_path)

    # Get recent arbitrage pairs with timestamps
    cursor = conn.execute('''
        SELECT timestamp/1000 as ts, trade_type, market,
               amount/1000000 as amount, price/1000000 as price
        FROM TradeFill
        WHERE timestamp >= ?
        AND strategy = 'amm_arb'
        ORDER BY timestamp ASC
    ''', (int((datetime.now().timestamp() - 24 * 60 * 60) * 1000),))  # Last 24 hours

    trades = cursor.fetchall()
    conn.close()

    if len(trades) >= 2:
        print(f"\n=== TIMING ANALYSIS (Last 24h) ===")
        print(f"Found {len(trades)} trades")

        for i in range(len(trades) - 1):
            current_trade = trades[i]
            next_trade = trades[i + 1]

            time_diff = next_trade[0] - current_trade[0]  # Seconds between trades

            current_dt = datetime.fromtimestamp(current_trade[0])
            next_dt = datetime.fromtimestamp(next_trade[0])

            print(f"{current_dt.strftime('%H:%M:%S')} {current_trade[1]} on {current_trade[2]} -> "
                  f"{next_dt.strftime('%H:%M:%S')} {next_trade[1]} on {next_trade[2]} "
                  f"({time_diff:.1f}s gap)")

        # Find gaps longer than expected
        long_gaps = [(trades[i], trades[i + 1], trades[i + 1][0] - trades[i][0])
                     for i in range(len(trades) - 1)
                     if trades[i + 1][0] - trades[i][0] > 60]  # Gaps > 1 minute

        if long_gaps:
            print(f"\n⚠️ Found {len(long_gaps)} gaps longer than 1 minute:")
            for prev, curr, gap in long_gaps:
                prev_dt = datetime.fromtimestamp(prev[0])
                curr_dt = datetime.fromtimestamp(curr[0])
                print(f"  {prev_dt.strftime('%H:%M:%S')} -> {curr_dt.strftime('%H:%M:%S')}: {gap / 60:.1f} minutes")


if __name__ == "__main__":
    print("🔍 Debugging Active Orders and Cooldown Issues")
    print("=" * 60)

    check_database_orders()
    analyze_cooldown_timing()
