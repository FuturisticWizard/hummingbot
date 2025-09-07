#!/usr/bin/env python3
"""
Standalone Profit Tracker for Hummingbot AMM Arbitrage Strategy
Calculates and stores net profit after fees for arbitrage trades
"""

import json
import sqlite3
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple


class StandaloneProfitTracker:
    """
    Standalone profit tracker that works without Hummingbot imports
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._initialize_profit_table()

    def _initialize_profit_table(self):
        """Create ArbitrageProfit table if it doesn't exist"""
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS ArbitrageProfit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp BIGINT NOT NULL,
                    config_file_path TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    base_asset TEXT NOT NULL,
                    buy_market TEXT NOT NULL,
                    sell_market TEXT NOT NULL,
                    buy_order_id TEXT NOT NULL,
                    sell_order_id TEXT NOT NULL,
                    amount_traded BIGINT NOT NULL,
                    buy_price BIGINT NOT NULL,
                    sell_price BIGINT NOT NULL,
                    buy_fee_amount BIGINT NOT NULL,
                    buy_fee_token TEXT NOT NULL,
                    sell_fee_amount BIGINT NOT NULL,
                    sell_fee_token TEXT NOT NULL,
                    gross_profit_usdt BIGINT NOT NULL,
                    net_profit_usdt BIGINT NOT NULL,
                    profit_percentage BIGINT NOT NULL,
                    quote_conversion_rate BIGINT NOT NULL,
                    buy_transaction_hash TEXT,
                    sell_transaction_hash TEXT,
                    UNIQUE(buy_order_id, sell_order_id)
                )
            ''')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_arbitrage_profit_timestamp ON ArbitrageProfit(timestamp)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_arbitrage_profit_strategy ON ArbitrageProfit(strategy, config_file_path)')
            conn.commit()
            print("ArbitrageProfit table initialized successfully")
        except Exception as e:
            print(f"Error initializing table: {e}")
        finally:
            conn.close()

    def _get_conversion_rate_to_usdt(self, token: str) -> Decimal:
        """Get conversion rate from token to USDT"""
        if token in ['USDT', 'USDC']:
            return Decimal('1.0')  # Assume USDC ≈ USDT

        # Fallback rates for common tokens
        fallback_rates = {
            'SOL': Decimal('150.0'),  # From config
            'WIF': Decimal('0.83'),   # Approximate from recent trades
            'BTC': Decimal('45000.0'),
            'ETH': Decimal('3000.0')
        }

        return fallback_rates.get(token, Decimal('1.0'))

    def calculate_arbitrage_profit(self,
                                   buy_trade: Dict,
                                   sell_trade: Dict,
                                   buy_tx_hash: Optional[str] = None,
                                   sell_tx_hash: Optional[str] = None) -> Dict:
        """
        Calculate actual profit from completed arbitrage pair
        """
        try:
            # Extract trade data
            amount_traded = Decimal(str(buy_trade['amount'])) / Decimal('1000000')  # Convert from micro units
            buy_price = Decimal(str(buy_trade['price'])) / Decimal('1000000')  # Convert from price units (834000 -> 0.834)
            sell_price = Decimal(str(sell_trade['price'])) / Decimal('1000000')  # Convert from price units (836261 -> 0.836261)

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

            # Get conversion rates to USDT for profit calculation
            buy_quote_to_usdt = self._get_conversion_rate_to_usdt(buy_trade['quote_asset'])
            sell_quote_to_usdt = self._get_conversion_rate_to_usdt(sell_trade['quote_asset'])

            # Calculate costs and revenues in USDT
            buy_cost_usdt = (amount_traded * buy_price * buy_quote_to_usdt) + (buy_fee_amount * self._get_conversion_rate_to_usdt(buy_fee_token))
            sell_revenue_usdt = (amount_traded * sell_price * sell_quote_to_usdt) - (sell_fee_amount * self._get_conversion_rate_to_usdt(sell_fee_token))

            # Calculate profit
            gross_profit_usdt = sell_revenue_usdt - (amount_traded * buy_price * buy_quote_to_usdt)
            net_profit_usdt = sell_revenue_usdt - buy_cost_usdt
            profit_percentage = (net_profit_usdt / buy_cost_usdt * Decimal('100')) if buy_cost_usdt > 0 else Decimal('0')

            profit_data = {
                'timestamp': max(buy_trade['timestamp'], sell_trade['timestamp']),
                'config_file_path': buy_trade['config_file_path'],
                'strategy': buy_trade['strategy'],
                'base_asset': buy_trade['base_asset'],
                'buy_market': buy_trade['market'],
                'sell_market': sell_trade['market'],
                'buy_order_id': buy_trade['order_id'],
                'sell_order_id': sell_trade['order_id'],
                'amount_traded': int(amount_traded * Decimal('1000000')),  # Store as micro units
                'buy_price': int(buy_price * Decimal('1000000')),  # Store as original units
                'sell_price': int(sell_price * Decimal('1000000')),  # Store as original units
                'buy_fee_amount': int(buy_fee_amount * Decimal('1000000')),
                'buy_fee_token': buy_fee_token,
                'sell_fee_amount': int(sell_fee_amount * Decimal('1000000')),
                'sell_fee_token': sell_fee_token,
                'gross_profit_usdt': int(gross_profit_usdt * Decimal('1000000')),
                'net_profit_usdt': int(net_profit_usdt * Decimal('1000000')),
                'profit_percentage': int(profit_percentage * Decimal('10000')),  # Store as basis points
                'quote_conversion_rate': int(buy_quote_to_usdt * Decimal('1000000')),
                'buy_transaction_hash': buy_tx_hash,
                'sell_transaction_hash': sell_tx_hash
            }

            return profit_data

        except Exception as e:
            print(f"Error calculating arbitrage profit: {e}")
            return {}

    def save_arbitrage_profit(self, profit_data: Dict) -> bool:
        """Save arbitrage profit data to database"""
        if not profit_data:
            return False

        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute('''
                INSERT OR REPLACE INTO ArbitrageProfit (
                    timestamp, config_file_path, strategy, base_asset,
                    buy_market, sell_market, buy_order_id, sell_order_id,
                    amount_traded, buy_price, sell_price,
                    buy_fee_amount, buy_fee_token, sell_fee_amount, sell_fee_token,
                    gross_profit_usdt, net_profit_usdt, profit_percentage,
                    quote_conversion_rate, buy_transaction_hash, sell_transaction_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', tuple(profit_data.values()))
            conn.commit()

            net_profit = Decimal(str(profit_data['net_profit_usdt'])) / Decimal('1000000')
            profit_pct = Decimal(str(profit_data['profit_percentage'])) / Decimal('10000')

            print(f"✅ Arbitrage profit recorded: ${net_profit:.4f} USDT ({profit_pct:.2f}%)")
            return True

        except Exception as e:
            print(f"Error saving arbitrage profit: {e}")
            return False
        finally:
            conn.close()

    def get_profit_summary(self, days: int = 30) -> Dict:
        """Get profit summary for the last N days"""
        conn = sqlite3.connect(self.db_path)
        try:
            # Calculate timestamp for N days ago
            days_ago_timestamp = int((datetime.now().timestamp() - (days * 24 * 60 * 60)) * 1000)

            cursor = conn.execute('''
                SELECT
                    COUNT(*) as trade_count,
                    SUM(net_profit_usdt) as total_profit_micro,
                    AVG(net_profit_usdt) as avg_profit_micro,
                    MIN(net_profit_usdt) as min_profit_micro,
                    MAX(net_profit_usdt) as max_profit_micro,
                    SUM(CASE WHEN net_profit_usdt > 0 THEN 1 ELSE 0 END) as profitable_trades,
                    SUM(CASE WHEN net_profit_usdt < 0 THEN 1 ELSE 0 END) as losing_trades
                FROM ArbitrageProfit
                WHERE timestamp >= ?
            ''', (days_ago_timestamp,))

            row = cursor.fetchone()
            if row and row[0] > 0:
                return {
                    'trade_count': row[0],
                    'total_profit_usdt': float(Decimal(str(row[1] or 0)) / Decimal('1000000')),
                    'avg_profit_usdt': float(Decimal(str(row[2] or 0)) / Decimal('1000000')),
                    'min_profit_usdt': float(Decimal(str(row[3] or 0)) / Decimal('1000000')),
                    'max_profit_usdt': float(Decimal(str(row[4] or 0)) / Decimal('1000000')),
                    'profitable_trades': row[5] or 0,
                    'losing_trades': row[6] or 0,
                    'win_rate': float((row[5] or 0) / row[0] * 100) if row[0] > 0 else 0.0
                }
            else:
                return {'trade_count': 0, 'total_profit_usdt': 0.0}

        except Exception as e:
            print(f"Error getting profit summary: {e}")
            return {'error': str(e)}
        finally:
            conn.close()

    def find_arbitrage_pairs(self, minutes: int = 30) -> List[Tuple[Dict, Dict]]:
        """Find completed arbitrage pairs (buy + sell) within time window"""
        conn = sqlite3.connect(self.db_path)
        try:
            # Get recent trades
            recent_timestamp = int((datetime.now().timestamp() - (minutes * 60)) * 1000)

            cursor = conn.execute('''
                SELECT * FROM TradeFill
                WHERE timestamp >= ?
                AND strategy = 'amm_arb'
                ORDER BY timestamp DESC
            ''', (recent_timestamp,))

            trades = []
            for row in cursor.fetchall():
                trade = {
                    'config_file_path': row[0], 'strategy': row[1], 'market': row[2],
                    'symbol': row[3], 'base_asset': row[4], 'quote_asset': row[5],
                    'timestamp': row[6], 'order_id': row[7], 'trade_type': row[8],
                    'order_type': row[9], 'price': row[10], 'amount': row[11],
                    'leverage': row[12], 'trade_fee': row[13], 'trade_fee_in_quote': row[14],
                    'exchange_trade_id': row[15], 'position': row[16]
                }
                trades.append(trade)

            # Match buy and sell trades
            arbitrage_pairs = []
            buy_trades = [t for t in trades if t['trade_type'] == 'BUY']
            sell_trades = [t for t in trades if t['trade_type'] == 'SELL']

            for buy_trade in buy_trades:
                for sell_trade in sell_trades:
                    # Match criteria: same base asset, similar timestamp (within 2 minutes)
                    if (buy_trade['base_asset'] == sell_trade['base_asset'] and
                            abs(buy_trade['timestamp'] - sell_trade['timestamp']) <= 120000):  # 2 minutes in ms
                        arbitrage_pairs.append((buy_trade, sell_trade))
                        break

            return arbitrage_pairs

        except Exception as e:
            print(f"Error finding arbitrage pairs: {e}")
            return []
        finally:
            conn.close()


def main():
    """Test the profit tracker with recent trades"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    tracker = StandaloneProfitTracker(db_path)

    # Find and process recent arbitrage pairs
    pairs = tracker.find_arbitrage_pairs(minutes=1440)  # Look back 24 hours
    print(f"\n📊 Found {len(pairs)} arbitrage pairs in the last 24 hours")

    total_net_profit = Decimal('0')

    for i, (buy_trade, sell_trade) in enumerate(pairs, 1):
        print(f"\n--- Arbitrage Pair #{i} ---")
        print(f"BUY:  {buy_trade['amount'] / 1000000:.2f} {buy_trade['base_asset']} @ ${buy_trade['price'] / 1000000:.6f} on {buy_trade['market']}")
        print(f"SELL: {sell_trade['amount'] / 1000000:.2f} {sell_trade['base_asset']} @ ${sell_trade['price'] / 1000000:.6f} on {sell_trade['market']}")

        # Get transaction hashes if available
        buy_tx_hash = buy_trade.get('exchange_trade_id')
        sell_tx_hash = sell_trade.get('exchange_trade_id')
        if buy_tx_hash and buy_tx_hash != 'NIL':
            print(f"Buy TX Hash: {buy_tx_hash}")
        if sell_tx_hash and sell_tx_hash != 'NIL':
            print(f"Sell TX Hash: {sell_tx_hash}")

        # Calculate profit
        profit_data = tracker.calculate_arbitrage_profit(
            buy_trade, sell_trade,
            buy_tx_hash if buy_tx_hash != 'NIL' else None,
            sell_tx_hash if sell_tx_hash != 'NIL' else None
        )
        if profit_data:
            tracker.save_arbitrage_profit(profit_data)
            net_profit = Decimal(str(profit_data['net_profit_usdt'])) / Decimal('1000000')
            total_net_profit += net_profit

    # Show profit summary
    print(f"\n📈 PROFIT SUMMARY")
    print(f"{'=' * 50}")
    summary = tracker.get_profit_summary(days=1)
    print(f"📊 Last 24 hours:")
    print(f"   • Total arbitrage pairs: {summary.get('trade_count', 0)}")
    print(f"   • Total net profit: ${summary.get('total_profit_usdt', 0):.4f} USDT")
    if summary.get('trade_count', 0) > 0:
        print(f"   • Average profit per trade: ${summary.get('avg_profit_usdt', 0):.4f} USDT")
        print(f"   • Best trade: ${summary.get('max_profit_usdt', 0):.4f} USDT")
        print(f"   • Worst trade: ${summary.get('min_profit_usdt', 0):.4f} USDT")
        print(f"   • Win rate: {summary.get('win_rate', 0):.1f}%")
        print(f"   • Profitable trades: {summary.get('profitable_trades', 0)}")
        print(f"   • Losing trades: {summary.get('losing_trades', 0)}")
    print(f"\n💰 Session total: ${total_net_profit:.4f} USDT")


if __name__ == "__main__":
    main()
