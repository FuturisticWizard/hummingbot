#!/usr/bin/env python3
"""
Script to fix incorrect profit calculations in the database
Run this when Hummingbot is stopped to avoid database locking issues
"""

import sqlite3
from datetime import datetime
from decimal import Decimal


def fix_profit_record_5():
    """Fix the specific incorrect record with ID 5"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    # Recalculated correct values
    correct_net_profit = -42020  # -$0.042020 in micro units
    correct_gross_profit = -37900  # -$0.037900 in micro units
    correct_profit_percentage = -5113  # -0.5113% in basis points (multiply by 10000)

    try:
        conn = sqlite3.connect(db_path, timeout=10)

        # First, show the current incorrect value
        cursor = conn.execute("SELECT id, net_profit_usdt, net_profit_usdt/1000000.0 as display_profit FROM ArbitrageProfit WHERE id = 5")
        result = cursor.fetchone()
        if result:
            print(f"Current incorrect record: ID={result[0]}, net_profit_usdt={result[1]}, displays as ${result[2]:.6f}")

        # Update the record with correct values
        cursor = conn.execute('''
            UPDATE ArbitrageProfit
            SET net_profit_usdt = ?,
                gross_profit_usdt = ?,
                profit_percentage = ?
            WHERE id = 5
        ''', (correct_net_profit, correct_gross_profit, correct_profit_percentage))

        if cursor.rowcount > 0:
            conn.commit()
            print(f"✅ Successfully updated record 5:")
            print(f"   Net profit: {correct_net_profit} micro units = ${correct_net_profit / 1000000:.6f}")
            print(f"   Gross profit: {correct_gross_profit} micro units = ${correct_gross_profit / 1000000:.6f}")
            print(f"   Profit %: {correct_profit_percentage / 10000:.4f}%")

            # Verify the update
            cursor = conn.execute("SELECT net_profit_usdt/1000000.0 as display_profit FROM ArbitrageProfit WHERE id = 5")
            new_result = cursor.fetchone()
            if new_result:
                print(f"   Verified new display value: ${new_result[0]:.6f}")
        else:
            print("❌ No record found with ID 5 to update")

        conn.close()
        return True

    except sqlite3.OperationalError as e:
        if "locked" in str(e):
            print("❌ Database is locked. Please stop Hummingbot first, then run this script.")
            print("   In Hummingbot CLI, type 'stop' and wait for it to shut down completely.")
        else:
            print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def show_all_profits():
    """Show all profit records after the fix"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"

    try:
        conn = sqlite3.connect(db_path, timeout=5)
        cursor = conn.execute('''
            SELECT id, timestamp, net_profit_usdt/1000000.0 as profit_usdt,
                   buy_market, sell_market
            FROM ArbitrageProfit
            ORDER BY timestamp DESC
        ''')

        records = cursor.fetchall()
        conn.close()

        if records:
            print(f"\n📊 All Arbitrage Profit Records:")
            print("ID | Timestamp           | Profit (USDT) | Buy Market      | Sell Market")
            print("-" * 75)

            total_profit = 0
            for record in records:
                record_id, timestamp, profit, buy_market, sell_market = record
                dt = datetime.fromtimestamp(timestamp / 1000)
                total_profit += profit
                print(f"{record_id:2} | {dt.strftime('%Y-%m-%d %H:%M:%S')} | ${profit:>10.6f} | {buy_market:<15} | {sell_market}")

            print("-" * 75)
            print(f"Total Net Profit: ${total_profit:.6f} USDT")
            print(f"Trade Count: {len(records)}")
            if len(records) > 0:
                print(f"Average: ${total_profit / len(records):.6f} USDT per trade")
        else:
            print("No arbitrage profit records found.")

    except Exception as e:
        print(f"❌ Error reading records: {e}")


if __name__ == "__main__":
    print("🔧 Fixing Incorrect Arbitrage Profit Calculations")
    print("=" * 60)

    # Try to fix the record
    if fix_profit_record_5():
        print("\n🎉 Profit record fixed successfully!")
        show_all_profits()
    else:
        print("\n⚠️  Fix failed. Make sure to stop Hummingbot first.")
        print("\nTo fix this issue:")
        print("1. In Hummingbot CLI, type: stop")
        print("2. Wait for it to shut down completely")
        print("3. Run this script again: python3 fix_profit_records.py")
        print("4. Restart Hummingbot")
