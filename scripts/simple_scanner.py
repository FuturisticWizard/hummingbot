#!/usr/bin/env python3
"""
Simple Price Scanner for Arbitrage
"""

import json
from decimal import Decimal

import requests


def get_mexc_price(symbol):
    """Get price from MEXC"""
    try:
        url = f"https://api.mexc.com/api/v3/ticker/price?symbol={symbol}"
        response = requests.get(url)
        data = response.json()
        return float(data['price'])
    except Exception as e:
        print(f"Error fetching MEXC {symbol}: {e}")
        return None


def get_coingecko_price(coin_id):
    """Get price from CoinGecko as Jupiter alternative"""
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        response = requests.get(url)
        data = response.json()
        return data[coin_id]['usd']
    except Exception as e:
        print(f"Error fetching CoinGecko {coin_id}: {e}")
        return None


def scan_opportunities():
    """Scan for arbitrage opportunities"""

    # High-volume pairs with good liquidity
    pairs = [
        {'name': 'SOL', 'mexc': 'SOLUSDC', 'coingecko': 'solana'},
        {'name': 'BTC', 'mexc': 'BTCUSDC', 'coingecko': 'bitcoin'},
        {'name': 'ETH', 'mexc': 'ETHUSDC', 'coingecko': 'ethereum'},
        {'name': 'BNB', 'mexc': 'BNBUSDC', 'coingecko': 'binancecoin'},
        {'name': 'AVAX', 'mexc': 'AVAXUSDC', 'coingecko': 'avalanche-2'},
        {'name': 'MATIC', 'mexc': 'MATICUSDC', 'coingecko': 'matic-network'},
        {'name': 'WIF', 'mexc': 'WIFUSDC', 'coingecko': 'dogwifcoin'},
    ]

    opportunities = []

    print("\n🔍 ARBITRAGE OPPORTUNITIES SCANNER")
    print("=" * 60)

    for pair in pairs:
        mexc_price = get_mexc_price(pair['mexc'])
        market_price = get_coingecko_price(pair['coingecko'])  # Using as Jupiter proxy

        if mexc_price and market_price:
            # Calculate spreads
            spread_pct = ((market_price - mexc_price) / mexc_price) * 100

            print(f"\n{pair['name']}:")
            print(f"  MEXC Price:   ${mexc_price:.6f}")
            print(f"  Market Price: ${market_price:.6f}")
            print(f"  Spread:       {spread_pct:.3f}%")

            if abs(spread_pct) > 0.1:  # 0.1% threshold
                direction = "Buy MEXC → Sell Market" if spread_pct > 0 else "Buy Market → Sell MEXC"
                print(f"  ✅ OPPORTUNITY: {direction} ({abs(spread_pct):.3f}%)")

                opportunities.append({
                    'pair': pair['name'],
                    'spread': abs(spread_pct),
                    'direction': direction
                })
            else:
                print(f"  ❌ No significant opportunity")

    # Show best opportunities
    if opportunities:
        print(f"\n🎯 BEST OPPORTUNITIES:")
        print("-" * 40)
        sorted_opps = sorted(opportunities, key=lambda x: x['spread'], reverse=True)
        for i, opp in enumerate(sorted_opps[:3], 1):
            print(f"{i}. {opp['pair']}: {opp['spread']:.3f}% - {opp['direction']}")
    else:
        print(f"\n❌ No profitable opportunities found above 0.1% threshold")


if __name__ == "__main__":
    scan_opportunities()
