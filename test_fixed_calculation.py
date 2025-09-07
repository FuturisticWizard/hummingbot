#!/usr/bin/env python3
"""
Test the fixed profit calculation with known data
"""

from decimal import Decimal


def test_profit_calculation():
    """Test with the actual trade data"""

    # From database:
    # Trade 1: BUY 10 WIF @ 0.821790 on Jupiter (fee: 0.000037188 WIF)
    # Trade 2: SELL 10 WIF @ 0.818000 on MEXC (fee: 0.00409 USDT)

    # Trade data (converted from database micro/milli units)
    amount_traded = Decimal('10.0')  # 10 WIF
    buy_price = Decimal('0.821790')  # USDC price
    sell_price = Decimal('0.818000')  # USDT price

    buy_fee_amount = Decimal('0.000037188')  # WIF fee
    buy_fee_token = "WIF"
    sell_fee_amount = Decimal('0.00409')  # USDT fee
    sell_fee_token = "USDT"

    # Conversion rates (USDT=1, USDC=1, WIF needs rate)
    # From ArbitrageProfit table, WIF was worth ~$0.82
    wif_to_usd = Decimal('0.82')  # Approximate WIF price
    usdt_to_usd = Decimal('1.0')
    usdc_to_usd = Decimal('1.0')

    print("=== FIXED PROFIT CALCULATION ===")
    print(f"Amount traded: {amount_traded} WIF")
    print(f"Buy price: ${buy_price} USDC")
    print(f"Sell price: ${sell_price} USDT")
    print(f"Buy fee: {buy_fee_amount} {buy_fee_token}")
    print(f"Sell fee: {sell_fee_amount} {sell_fee_token}")

    # Calculate costs and revenues in USD
    buy_amount_usd = amount_traded * buy_price * usdc_to_usd
    buy_fee_usd = buy_fee_amount * wif_to_usd  # Convert WIF fee to USD
    buy_cost_usdt = buy_amount_usd + buy_fee_usd

    sell_amount_usd = amount_traded * sell_price * usdt_to_usd
    sell_fee_usd = sell_fee_amount * usdt_to_usd
    sell_revenue_usdt = sell_amount_usd - sell_fee_usd

    # Calculate profit
    gross_profit_usdt = sell_amount_usd - buy_amount_usd  # Before fees
    net_profit_usdt = sell_revenue_usdt - buy_cost_usdt   # After fees
    profit_percentage = (net_profit_usdt / buy_cost_usdt * Decimal('100')) if buy_cost_usdt > 0 else Decimal('0')

    print(f"\nBuy amount in USD: ${buy_amount_usd:.6f}")
    print(f"Buy fee in USD: ${buy_fee_usd:.6f}")
    print(f"Buy cost total: ${buy_cost_usdt:.6f}")

    print(f"\nSell amount in USD: ${sell_amount_usd:.6f}")
    print(f"Sell fee in USD: ${sell_fee_usd:.6f}")
    print(f"Sell revenue total: ${sell_revenue_usdt:.6f}")

    print(f"\nGross profit (before fees): ${gross_profit_usdt:.6f}")
    print(f"Net profit (after fees): ${net_profit_usdt:.6f}")
    print(f"Profit percentage: {profit_percentage:.4f}%")

    # Compare with manual calculation
    print(f"\n=== MANUAL CALCULATION FOR COMPARISON ===")
    manual_buy_cost = 10 * 0.821790 + (0.000037188 * 0.82)
    manual_sell_revenue = 10 * 0.818000 - 0.00409
    manual_profit = manual_sell_revenue - manual_buy_cost
    print(f"Manual calculation: ${manual_profit:.6f}")

    print(f"\nThis should be close to -$0.034127 (from test_profit_fix.py)")


if __name__ == "__main__":
    test_profit_calculation()
