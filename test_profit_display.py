#!/usr/bin/env python3
"""
Test script to show what the profit display would look like in Hummingbot strategy status
"""

from standalone_profit_tracker import StandaloneProfitTracker


def simulate_profit_display():
    """Simulate what the profit section would look like in Hummingbot status"""

    # Initialize profit tracker
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    profit_tracker = StandaloneProfitTracker(db_path)

    print("=" * 80)
    print("HUMMINGBOT AMM ARBITRAGE STRATEGY STATUS (with Profit Display)")
    print("=" * 80)

    # Simulate market data section
    print("\n  Markets:")
    print("    Exchange     Market    Sell Price  Buy Price   Mid Price")
    print("    mexc         WIF-USDT     0.8340     0.8340     0.8340")
    print("    jupiter      WIF-USDC     0.8363     0.8363     0.8363")

    # Simulate assets section
    print("\n  Assets:")
    print("                    USDT     USDC      WIF")
    print("    mexc            50.00      0.00    10.00")
    print("    jupiter          0.00     50.00    10.00")
    print("    Total           50.00     50.00    20.00")

    # Simulate profitability section
    print("\n  Profitability:")
    print("    buy at mexc, sell at jupiter: 0.27%")

    # NEW: Add arbitrage profits section
    try:
        # Get profit data for different time periods
        summary_24h = profit_tracker.get_profit_summary(days=1)
        summary_7d = profit_tracker.get_profit_summary(days=7)
        summary_30d = profit_tracker.get_profit_summary(days=30)

        print("\n  Arbitrage Profits:")
        columns = ["Period", "Trades", "Net Profit (USDT)", "Win Rate", "Avg Profit"]
        data = []

        for period, summary in [("24h", summary_24h), ("7d", summary_7d), ("30d", summary_30d)]:
            if summary.get('trade_count', 0) > 0:
                data.append([
                    period,
                    f"{summary['trade_count']}",
                    f"${summary['total_profit_usdt']:.4f}",
                    f"{summary['win_rate']:.1f}%",
                    f"${summary['avg_profit_usdt']:.4f}"
                ])
            else:
                data.append([period, "0", "$0.0000", "0%", "$0.0000"])

        if data:
            # Format as table without pandas
            print(f"    {'Period':<6} {'Trades':<6} {'Net Profit (USDT)':<16} {'Win Rate':<8} {'Avg Profit':<12}")
            print("    " + "-" * 60)
            for row in data:
                print(f"    {row[0]:<6} {row[1]:<6} {row[2]:<16} {row[3]:<8} {row[4]:<12}")
        else:
            print("    No profit data available")

    except Exception as e:
        print(f"    Error displaying profits: {e}")

    # Simulate exchange rates section
    print("\n  Exchange Rates: (RateOracle)")
    print("    Pair         Rate")
    print("    USDC-USDT      1.0")
    print("    WIF-WIF        1.0")

    print("\n" + "=" * 80)


def show_detailed_profit_report():
    """Show what a detailed profit report command would look like"""

    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    profit_tracker = StandaloneProfitTracker(db_path)

    print("\n📊 ARBITRAGE PROFIT REPORT (Last 30 days)")
    print("=" * 50)

    summary = profit_tracker.get_profit_summary(days=30)

    if summary.get('trade_count', 0) > 0:
        print(f"Total Trades: {summary['trade_count']}")
        print(f"Total Net Profit: ${summary['total_profit_usdt']:.4f} USDT")
        print(f"Average Profit per Trade: ${summary['avg_profit_usdt']:.4f} USDT")
        print(f"Best Trade: ${summary['max_profit_usdt']:.4f} USDT")
        print(f"Worst Trade: ${summary['min_profit_usdt']:.4f} USDT")
        print(f"Win Rate: {summary['win_rate']:.1f}%")
        print(f"Profitable Trades: {summary['profitable_trades']}")
        print(f"Losing Trades: {summary['losing_trades']}")
    else:
        print("No arbitrage trades found in the specified period.")


if __name__ == "__main__":
    print("🤖 Testing Hummingbot Profit Display Integration")
    print("\n1. Strategy Status with Profit Display:")
    simulate_profit_display()

    print("\n2. Detailed Profit Report:")
    show_detailed_profit_report()

    print("\n✅ Profit display integration ready!")
    print("\nNow when you run 'status' in Hummingbot, you'll see:")
    print("  • Arbitrage Profits section in the main status")
    print("  • 24h, 7d, and 30d profit summaries")
    print("  • Win rates and average profits")
    print("  • All data automatically updated from database")
