#!/usr/bin/env python3
"""
Arbitrage Opportunity Scanner
Scans multiple pairs across MEXC and Jupiter for arbitrage opportunities
"""

import asyncio
import json
from decimal import Decimal
from typing import Dict, List, Tuple

import aiohttp


class ArbitrageScanner:
    def __init__(self):
        self.mexc_api = "https://api.mexc.com/api/v3"
        self.jupiter_api = "https://price.jup.ag/v4"

    async def get_mexc_prices(self, symbols: List[str]) -> Dict[str, Decimal]:
        """Get prices from MEXC for given symbols"""
        prices = {}
        async with aiohttp.ClientSession() as session:
            for symbol in symbols:
                try:
                    url = f"{self.mexc_api}/ticker/price?symbol={symbol}"
                    async with session.get(url) as response:
                        data = await response.json()
                        prices[symbol] = Decimal(data['price'])
                except Exception as e:
                    print(f"Error fetching MEXC price for {symbol}: {e}")
        return prices

    async def get_jupiter_prices(self, token_addresses: List[str]) -> Dict[str, Decimal]:
        """Get prices from Jupiter for given token addresses"""
        prices = {}
        async with aiohttp.ClientSession() as session:
            try:
                url = f"{self.jupiter_api}/price"
                params = {"ids": ",".join(token_addresses)}
                async with session.get(url, params=params) as response:
                    data = await response.json()
                    for address, price_data in data.get('data', {}).items():
                        prices[address] = Decimal(str(price_data['price']))
            except Exception as e:
                print(f"Error fetching Jupiter prices: {e}")
        return prices

    async def scan_opportunities(self) -> List[Dict]:
        """Scan for arbitrage opportunities"""
        # Top liquid tokens on both platforms
        pairs = [
            {
                'symbol': 'SOL',
                'mexc_pair': 'SOLUSDC',
                'jupiter_address': 'So11111111111111111111111111111111111111112'  # SOL
            },
            {
                'symbol': 'BTC',
                'mexc_pair': 'BTCUSDC',
                'jupiter_address': '9n4nbM75f5Ui33ZbPYXn59EwSgE8CGsHtAeTH5YFeJ9E'  # BTC wrapped
            },
            {
                'symbol': 'ETH',
                'mexc_pair': 'ETHUSDC',
                'jupiter_address': '7vfCXTUXx5WJV5JADk17DUJ4ksgau7utNKj4b963voxs'  # ETH wrapped
            },
            {
                'symbol': 'WIF',
                'mexc_pair': 'WIFUSDC',
                'jupiter_address': 'EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm'  # WIF
            }
        ]

        # Get prices from both exchanges
        mexc_symbols = [pair['mexc_pair'] for pair in pairs]
        jupiter_addresses = [pair['jupiter_address'] for pair in pairs]

        mexc_prices = await self.get_mexc_prices(mexc_symbols)
        jupiter_prices = await self.get_jupiter_prices(jupiter_addresses)

        opportunities = []

        for pair in pairs:
            mexc_price = mexc_prices.get(pair['mexc_pair'])
            jupiter_price = jupiter_prices.get(pair['jupiter_address'])

            if mexc_price and jupiter_price:
                # Calculate spread percentages
                buy_mexc_sell_jupiter = ((jupiter_price - mexc_price) / mexc_price) * 100
                buy_jupiter_sell_mexc = ((mexc_price - jupiter_price) / jupiter_price) * 100

                opportunities.append({
                    'symbol': pair['symbol'],
                    'mexc_price': float(mexc_price),
                    'jupiter_price': float(jupiter_price),
                    'buy_mexc_sell_jupiter_pct': float(buy_mexc_sell_jupiter),
                    'buy_jupiter_sell_mexc_pct': float(buy_jupiter_sell_mexc),
                    'best_opportunity': max(buy_mexc_sell_jupiter, buy_jupiter_sell_mexc)
                })

        return sorted(opportunities, key=lambda x: x['best_opportunity'], reverse=True)


async def main():
    scanner = ArbitrageScanner()
    opportunities = await scanner.scan_opportunities()

    print("\n🔍 ARBITRAGE OPPORTUNITIES SCANNER")
    print("=" * 50)

    for opp in opportunities:
        print(f"\n{opp['symbol']}:")
        print(f"  MEXC Price:    ${opp['mexc_price']:.6f}")
        print(f"  Jupiter Price: ${opp['jupiter_price']:.6f}")
        print(f"  Buy MEXC → Sell Jupiter: {opp['buy_mexc_sell_jupiter_pct']:.3f}%")
        print(f"  Buy Jupiter → Sell MEXC: {opp['buy_jupiter_sell_mexc_pct']:.3f}%")
        print(f"  Best Opportunity: {opp['best_opportunity']:.3f}%")

        if opp['best_opportunity'] > 0.1:  # 0.1% threshold
            print("  ✅ PROFITABLE OPPORTUNITY!")
        else:
            print("  ❌ No profitable opportunity")

if __name__ == "__main__":
    asyncio.run(main())
