#!/usr/bin/env python3
"""
Profit Tracker for Hummingbot AMM Arbitrage Strategy
Calculates and stores net profit after fees for arbitrage trades
"""

import logging
import sqlite3
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from hummingbot.core.data_type.trade_fee import TradeFeeBase
from hummingbot.core.event.events import OrderType, TradeType
from hummingbot.core.rate_oracle.rate_oracle import RateOracle
from hummingbot.core.utils.estimate_fee import build_trade_fee


class ArbitrageProfitTracker:
    """
    Tracks and calculates actual profit/loss for arbitrage trades
    """

    def __init__(self, db_path: str, rate_source: Optional[RateOracle] = None):
        self.db_path = db_path
        self.rate_source = rate_source or RateOracle.get_instance()
        self.logger = logging.getLogger(__name__)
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
        finally:
            conn.close()

    def calculate_arbitrage_profit(self,
                                   buy_trade: Dict,
                                   sell_trade: Dict,
                                   buy_tx_hash: Optional[str] = None,
                                   sell_tx_hash: Optional[str] = None) -> Dict:
        """
        Calculate actual profit from completed arbitrage pair

        Args:
            buy_trade: Buy trade data from TradeFill table
            sell_trade: Sell trade data from TradeFill table
            buy_tx_hash: Transaction hash for buy trade (if applicable)
            sell_tx_hash: Transaction hash for sell trade (if applicable)

        Returns:
            Dict containing profit calculation results
        """
        try:
            # Extract trade data - amounts and prices are stored in database as micro units
            amount_traded = Decimal(str(buy_trade['amount'])) / Decimal('1000000')  # Convert from micro units
            buy_price = Decimal(str(buy_trade['price'])) / Decimal('1000000')  # Convert from micro units
            sell_price = Decimal(str(sell_trade['price'])) / Decimal('1000000')  # Convert from micro units

            self.logger.info(f"Processing arbitrage: {amount_traded} {buy_trade['base_asset']} - Buy @ ${buy_price:.4f}, Sell @ ${sell_price:.4f}")

            # Parse fees
            import json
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

            # Get conversion rates to USDT for profit calculation with retry logic
            try:
                buy_quote_to_usdt = self._get_conversion_rate_to_usdt(buy_trade['quote_asset'])
                sell_quote_to_usdt = self._get_conversion_rate_to_usdt(sell_trade['quote_asset'])
                buy_fee_to_usdt = self._get_conversion_rate_to_usdt(buy_fee_token)
                sell_fee_to_usdt = self._get_conversion_rate_to_usdt(sell_fee_token)
            except ValueError as e:
                self.logger.error(f"Failed to get live rates: {e}")
                return {}  # Return empty dict if we can't get accurate rates

            # Calculate costs and revenues in USD equivalent
            # Buy cost: amount * price + fees (all converted to USD)
            buy_amount_usd = amount_traded * buy_price * buy_quote_to_usdt
            buy_fee_usd = buy_fee_amount * buy_fee_to_usdt
            buy_cost_usdt = buy_amount_usd + buy_fee_usd

            # Sell revenue: amount * price - fees (all converted to USD)
            sell_amount_usd = amount_traded * sell_price * sell_quote_to_usdt
            sell_fee_usd = sell_fee_amount * sell_fee_to_usdt
            sell_revenue_usdt = sell_amount_usd - sell_fee_usd

            # Calculate profit
            gross_profit_usdt = sell_amount_usd - buy_amount_usd  # Profit before fees
            net_profit_usdt = sell_revenue_usdt - buy_cost_usdt   # Profit after fees
            profit_percentage = (net_profit_usdt / buy_cost_usdt * Decimal('100')) if buy_cost_usdt > 0 else Decimal('0')

            self.logger.info(f"Profit calculation: Buy cost ${buy_cost_usdt:.6f}, Sell revenue ${sell_revenue_usdt:.6f}, Net profit ${net_profit_usdt:.6f}")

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
                'buy_price': int(buy_price * Decimal('1000000')),  # Store as micro units
                'sell_price': int(sell_price * Decimal('1000000')),  # Store as micro units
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
            self.logger.error(f"Error calculating arbitrage profit: {e}")
            return {}

    def _get_conversion_rate_to_usdt(self, token: str) -> Decimal:
        """Get conversion rate from token to USDT with retry logic"""
        if token in ['USDT', 'USDC']:
            return Decimal('1.0')  # Assume USDC ≈ USDT

        import time
        max_retries = 5
        retry_delay = 2  # seconds

        for attempt in range(max_retries):
            try:
                # Try to get rate from oracle
                rate = self.rate_source.get_pair_rate(f"{token}-USDT")
                if rate and rate > 0:
                    self.logger.info(f"Got live rate for {token}: {rate} USDT (attempt {attempt + 1})")
                    return Decimal(str(rate))

                # Try alternative rate pairs
                rate = self.rate_source.get_pair_rate(f"{token}-USDC")
                if rate and rate > 0:
                    self.logger.info(f"Got live rate for {token}: {rate} USDC (attempt {attempt + 1})")
                    return Decimal(str(rate))  # USDC ≈ USDT

            except Exception as e:
                self.logger.warning(f"Attempt {attempt + 1} failed to get {token} rate: {e}")

            if attempt < max_retries - 1:
                self.logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
                retry_delay *= 1.5  # Exponential backoff

        # If all retries failed, raise an exception instead of using fallback
        raise ValueError(f"Could not get live price for {token} after {max_retries} attempts. Cannot calculate accurate profit without real rates.")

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

            self.logger.info(f"Arbitrage profit recorded: ${net_profit:.4f} USDT ({profit_pct:.2f}%)")
            return True

        except Exception as e:
            self.logger.error(f"Error saving arbitrage profit: {e}")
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
            self.logger.error(f"Error getting profit summary: {e}")
            return {'error': str(e)}
        finally:
            conn.close()

    def find_arbitrage_pairs(self, minutes: int = 5) -> List[Tuple[Dict, Dict]]:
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

            # Match buy and sell trades for proper arbitrage pairs
            arbitrage_pairs = []
            buy_trades = [t for t in trades if t['trade_type'] == 'BUY']
            sell_trades = [t for t in trades if t['trade_type'] == 'SELL']
            used_trades = set()  # Track used trades to avoid duplicates

            # Sort by timestamp to match chronologically
            buy_trades.sort(key=lambda x: x['timestamp'])
            sell_trades.sort(key=lambda x: x['timestamp'])

            for buy_trade in buy_trades:
                if buy_trade['order_id'] in used_trades:
                    continue

                # Find the closest sell trade after the buy trade
                best_sell_trade = None
                min_time_diff = float('inf')

                for sell_trade in sell_trades:
                    if sell_trade['order_id'] in used_trades:
                        continue

                    # Match criteria: same base asset, sell after buy, within reasonable time window
                    if (buy_trade['base_asset'] == sell_trade['base_asset'] and
                        sell_trade['timestamp'] >= buy_trade['timestamp'] and
                            sell_trade['timestamp'] - buy_trade['timestamp'] <= 300000):  # 5 minutes max

                        time_diff = sell_trade['timestamp'] - buy_trade['timestamp']
                        if time_diff < min_time_diff:
                            min_time_diff = time_diff
                            best_sell_trade = sell_trade

                if best_sell_trade:
                    arbitrage_pairs.append((buy_trade, best_sell_trade))
                    used_trades.add(buy_trade['order_id'])
                    used_trades.add(best_sell_trade['order_id'])
                    self.logger.info(f"Paired arbitrage: BUY {buy_trade['amount'] / 1000000:.2f} {buy_trade['base_asset']} @ {buy_trade['price'] / 1000:.4f} -> SELL @ {best_sell_trade['price'] / 1000:.4f}")

            return arbitrage_pairs

        except Exception as e:
            self.logger.error(f"Error finding arbitrage pairs: {e}")
            return []
        finally:
            conn.close()


def main():
    """Test the profit tracker with recent trades"""
    db_path = "/mnt/d/Builds/hummingbot/data/conf_amm_arb_1.sqlite"
    tracker = ArbitrageProfitTracker(db_path)

    # Find and process recent arbitrage pairs
    pairs = tracker.find_arbitrage_pairs(minutes=30)
    print(f"Found {len(pairs)} arbitrage pairs in the last 30 minutes")

    for buy_trade, sell_trade in pairs:
        print(f"\nProcessing arbitrage pair:")
        print(f"BUY: {buy_trade['amount'] / 1000000:.2f} {buy_trade['base_asset']} @ {buy_trade['price'] / 1000:.4f} on {buy_trade['market']}")
        print(f"SELL: {sell_trade['amount'] / 1000000:.2f} {sell_trade['base_asset']} @ {sell_trade['price'] / 1000:.4f} on {sell_trade['market']}")

        # Calculate profit
        profit_data = tracker.calculate_arbitrage_profit(buy_trade, sell_trade)
        if profit_data:
            tracker.save_arbitrage_profit(profit_data)

    # Show profit summary
    summary = tracker.get_profit_summary(days=1)
    print(f"\nProfit Summary (Last 24 hours):")
    print(f"Total trades: {summary.get('trade_count', 0)}")
    print(f"Total profit: ${summary.get('total_profit_usdt', 0):.4f} USDT")
    print(f"Win rate: {summary.get('win_rate', 0):.1f}%")


if __name__ == "__main__":
    main()
