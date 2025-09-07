# Hummingbot Strategies and Controllers Guide

## Strategy Framework Overview

Hummingbot strategies automate algorithmic trading based on configuration files, allowing strategy logic to be publicly defined while keeping user configurations private. The framework has evolved through multiple versions:

### Strategy Evolution

| Version | Description | Status | Use Case |
|---------|-------------|--------|----------|
| **V1 Strategies** | Original rigid templates | Legacy | Simple predefined strategies |
| **V1 Scripts** | ScriptStrategyBase foundation | Supported | Basic automation |
| **V2 Scripts** | StrategyV2Base with Executors | Current | Advanced automation |
| **Controllers** | Modular strategy components | Current | Complex multi-strategy deployments |

## Strategy V2 Architecture

### Core Components

#### 1. Script (Entry Point)
- **Purpose**: Orchestrates the overall strategy
- **Function**: Defines `on_tick` method for clock-based actions
- **Flexibility**: Can contain all logic or load multiple Controllers
- **Access**: Provides access to core Hummingbot components

#### 2. Market Data Provider
- **Purpose**: Single point of access to exchange data
- **Data Types**: OHLCV candles, order book data, trades
- **Standardization**: Consistent interface across all exchanges
- **Real-time**: Live data streaming and historical data access

#### 3. Executors
- **Purpose**: Manage orders and positions
- **Functionality**: Place, modify, cancel orders according to strategy instructions
- **Types**: Position Executor, Arbitrage Executor, Grid Executor
- **Intelligence**: Pre-defined user settings with risk management

#### 4. Controllers
- **Purpose**: Define trading strategy logic
- **Base Classes**: Directional or Market Making strategy types
- **Modularity**: Loosely coupled via event queue
- **Reusability**: Can be combined and reused across different scripts

### Inheritance Hierarchy

```
StrategyBase (Cython base)
└── StrategyPyBase (Python base)
    └── ScriptStrategyBase (Simplified creation)
        └── StrategyV2Base (Executor-based)
            └── Controllers (Event-driven components)
```

## Strategy Types

### 1. Directional Strategies

Directional strategies aim to profit from predicting market direction (up or down) based on technical indicators.

#### Base Class: `DirectionalTradingControllerBase`

#### Key Features:
- **Signal Generation**: Uses technical indicators to generate buy/sell signals
- **Position Management**: Manages long and short positions
- **Risk Management**: Stop-loss and take-profit mechanisms
- **Trend Following**: Suitable for momentum and trend-based strategies

#### Example Indicators:
- **RSI (Relative Strength Index)**: Overbought/oversold conditions
- **MACD**: Trend identification and momentum
- **Bollinger Bands**: Volatility and price level analysis
- **SMA (Simple Moving Average)**: Trend direction
- **BBP (Bollinger Band Percent)**: Price position relative to bands

#### Configuration Parameters:
```yaml
rsi_lower_bound: 30  # Enter long position threshold
rsi_upper_bound: 70  # Enter short position threshold
order_amount: 50     # Position size
leverage: 10         # Trading leverage
position_mode: "HEDGE"  # HEDGE or ONEWAY
```

### 2. Market Making Strategies

Market making strategies create and manage orders around a reference price to profit from bid-ask spreads.

#### Base Class: `MarketMakingControllerBase`

#### Key Features:
- **Two-sided Orders**: Places both buy and sell orders
- **Spread Management**: Maintains profitable bid-ask spreads
- **Inventory Management**: Balances asset holdings
- **Dynamic Pricing**: Adjusts spreads based on market conditions

#### Types of Market Making:
- **Pure Market Making**: Fixed spreads around mid-price
- **Dynamic Market Making**: Spreads adjusted by indicators (NATR, Bollinger Bands)
- **Cross-Exchange Market Making**: Arbitrage between different exchanges
- **Grid Trading**: Multiple orders at different price levels

#### Configuration Parameters:
```yaml
bid_spread: 0.1      # Bid order distance from mid-price (%)
ask_spread: 0.1      # Ask order distance from mid-price (%)
order_amount: 100    # Order size
order_refresh_time: 30  # Order refresh interval (seconds)
min_spread: 0.05     # Minimum profitable spread
```

## Sample Strategies

### Directional Strategy Examples

#### 1. RSI-Based Directional Strategy
```python
# v2_directional_rsi.py
class RSIConfig(StrategyV2ConfigBase):
    rsi_period: int = 14
    rsi_overbought: float = 70
    rsi_oversold: float = 30
    position_size: Decimal = Decimal("50")
    leverage: int = 10
```

**Logic**:
- Buy when RSI < 30 (oversold)
- Sell when RSI > 70 (overbought)
- Use Position Executor for risk management

#### 2. MACD + Bollinger Bands Strategy
```python
# Combines trend identification (MACD) with volatility analysis (Bollinger Bands)
def get_signal(self):
    macd_signal = self.get_macd_signal()
    bb_signal = self.get_bollinger_signal()
    return self.combine_signals(macd_signal, bb_signal)
```

### Market Making Strategy Examples

#### 1. Pure Market Making
```python
# Simple two-sided market making
bid_price = mid_price * (1 - bid_spread/100)
ask_price = mid_price * (1 + ask_spread/100)
```

#### 2. NATR-Based Dynamic Market Making
```python
# Uses Natural Average True Range for dynamic spreads
natr_value = self.calculate_natr()
dynamic_spread = max(min_spread, natr_value * spread_multiplier)
```

#### 3. Grid Trading Strategy
```python
# Creates grid of orders around current price
price_levels = self.calculate_grid_levels()
for level in price_levels:
    self.place_grid_order(level)
```

## Configuration Management

### Script Configuration

#### Creating Script Configs
```bash
# Generate configuration file
create --script v2_directional_rsi.py

# Prompts for parameters:
# - Exchange
# - Trading pair
# - Indicator settings
# - Position size
# - Risk parameters
```

#### Configuration File Structure
```yaml
# conf/scripts/conf_v2_directional_rsi_1.yml
markets:
  binance_perpetual: [ETH-USDT]
candles_config:
  - connector: binance_perpetual
    trading_pair: ETH-USDT
    interval: 1m
    max_records: 500
rsi_period: 14
rsi_lower_bound: 30
rsi_upper_bound: 70
order_amount: 50
leverage: 10
position_mode: ONEWAY
```

### Controller Configuration

#### Creating Controller Configs
```bash
# Generate controller configuration
create --controller-config pmm_simple

# Creates YAML file in /conf/controllers/
```

#### Multi-Controller Setup
```yaml
# Single script managing multiple controllers
controllers_config:
  - conf/controllers/pmm_simple_1.yml
  - conf/controllers/pmm_simple_2.yml
```

### Dynamic Configuration Updates

Configuration files are checked every `config_update_interval` (default: 60 seconds):
- Parameters marked as `is_updatable=True` can be modified on-the-fly
- Changes take effect without restarting the strategy
- Useful for adjusting spreads, order sizes, and risk parameters

## Executor Components

### 1. Position Executor

**Purpose**: Manages individual trading positions with risk controls

**Features**:
- **Triple Barrier Method**: Stop-loss, take-profit, and time-based exit
- **Position Tracking**: Monitors P&L and position size
- **Risk Management**: Automatic position closure based on risk parameters

**Configuration**:
```yaml
stop_loss: 0.02      # 2% stop loss
take_profit: 0.04    # 4% take profit
time_limit: 3600     # 1 hour maximum hold time
```

### 2. Arbitrage Executor

**Purpose**: Manages arbitrage trades between exchanges

**Features**:
- **Cross-Exchange**: Trades between different exchanges
- **Risk Controls**: Minimum spread requirements, position limits
- **Hedging**: Automatic hedging of filled orders

**Configuration**:
```yaml
min_spread: 0.1      # Minimum arbitrage spread (%)
max_position: 1000   # Maximum position size
cooldown_period: 30  # Seconds between trades
```

### 3. Grid Executor

**Purpose**: Manages grid trading strategies

**Features**:
- **Grid Management**: Creates and maintains order grids
- **Level Tracking**: Monitors filled levels and adjusts grid
- **Profit Realization**: Takes profits as price moves through grid

**Configuration**:
```yaml
grid_levels: 10      # Number of grid levels
grid_spacing: 0.5    # Spacing between levels (%)
base_order_size: 100 # Size of each grid order
```

## Running Strategies

### Script Execution

#### Starting a Script
```bash
# Start with configuration file
start --script v2_directional_rsi.py --conf conf_v2_directional_rsi_1.yml

# Auto-complete available scripts
start --script [TAB]

# Auto-complete available configs
start --script v2_directional_rsi.py --conf [TAB]
```

#### Monitoring
```bash
# Check strategy status
status

# View trading history
history

# Monitor performance
pnl
```

### Controller Execution

#### Generic Controller Loader
```python
# v2_generic_controller.py - loads any controller configuration
def on_tick(self):
    for controller in self.controllers:
        controller.process_tick()
```

#### Multi-Controller Management
- Single script can run multiple controllers
- Each controller manages different trading pairs
- Independent configurations per controller
- Centralized monitoring and logging

## Advanced Features

### Backtesting

Controllers can be backtested using historical data:
```bash
# Run backtest
backtest --strategy pmm_simple --start 2024-01-01 --end 2024-12-31
```

### Dashboard Integration

Controllers can be deployed and managed through Dashboard:
- **Visual Configuration**: GUI-based parameter setting
- **Multi-Bot Deployment**: Deploy multiple controller instances
- **Performance Monitoring**: Real-time P&L and metrics
- **Log Management**: Centralized log viewing

### Custom Development

#### Creating Custom Scripts
```python
from hummingbot.strategy.strategy_v2_base import StrategyV2Base

class MyCustomStrategy(StrategyV2Base):
    def on_tick(self):
        # Custom strategy logic
        pass

    def format_status(self) -> str:
        # Custom status display
        return "My Custom Strategy Status"
```

#### Creating Custom Controllers
```python
from hummingbot.strategy.directional_trading_controller_base import DirectionalTradingControllerBase

class MyDirectionalController(DirectionalTradingControllerBase):
    def get_processed_data(self):
        # Custom signal generation
        return self.generate_custom_signals()
```

## Best Practices

### Strategy Development
1. **Start Simple**: Begin with basic scripts before moving to controllers
2. **Test Thoroughly**: Use paper trading before live deployment
3. **Risk Management**: Always implement stop-loss and position limits
4. **Performance Monitoring**: Regularly review strategy performance
5. **Configuration Management**: Keep configurations organized and documented

### Production Deployment
1. **Environment Separation**: Use different configs for testing and production
2. **Monitoring**: Set up alerts for strategy failures
3. **Backup**: Regular backup of configurations and logs
4. **Updates**: Keep strategies updated with market conditions
5. **Diversification**: Don't put all capital in single strategy

### Common Pitfalls
1. **Over-optimization**: Avoid curve-fitting to historical data
2. **Insufficient Testing**: Inadequate paper trading period
3. **Poor Risk Management**: No stop-loss or position sizing
4. **Market Conditions**: Strategies may not work in all market regimes
5. **Technical Issues**: Network connectivity and exchange API problems
