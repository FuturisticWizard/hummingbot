# Hummingbot Client Interface Guide

## Overview

The Hummingbot Client is the primary command-line interface (CLI) for interacting with the Hummingbot framework. It provides a comprehensive set of commands for strategy management, configuration, monitoring, and trading operations.

## Interface Layout

### Main Interface Elements

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Hummingbot Client v2.2.0                       │
│                  ===============================                    │
│                                                                     │
│  Strategy: v2_directional_rsi        Status: RUNNING               │
│  Market: binance_perpetual.ETH-USDT  Gateway: 🟢 ONLINE            │
│                                                                     │
│  [Main Display Area - Status/Logs/Tables]                          │
│                                                                     │
│  >>> [Command Input Area]                                          │
└─────────────────────────────────────────────────────────────────────┘
```

### Status Indicators

#### Gateway Status
- **🟢 ONLINE**: Gateway connected and operational
- **🔴 OFFLINE**: Gateway disconnected or not running
- **🟡 CONNECTING**: Gateway connection in progress

#### Strategy Status
- **RUNNING**: Strategy actively executing
- **STOPPED**: Strategy halted
- **ERROR**: Strategy encountered an error
- **READY**: Strategy configured but not started

### Display Modes

#### Standard Mode
- Command input at bottom
- Scrollable output area
- Real-time status updates
- Log messages displayed chronologically

#### Tabs Feature
Users can open additional tabs for specific functions:
- **order_book**: Real-time order book display
- **trades**: Recent trade history
- **positions**: Current position summary
- **performance**: Strategy performance metrics

## Command Categories

### Strategy Management Commands

#### Creating Configurations
```bash
# Create script configuration
create --script [script_name]
>>> create --script v2_directional_rsi.py

# Create controller configuration
create --controller-config [controller_name]
>>> create --controller-config pmm_simple

# Create V1 strategy configuration (legacy)
create [strategy_name]
>>> create pure_market_making
```

#### Running Strategies
```bash
# Start script with configuration
start --script [script_file] --conf [config_file]
>>> start --script v2_directional_rsi.py --conf conf_v2_directional_rsi_1.yml

# Start V1 strategy
start
>>> start

# Auto-start on launch
start --script [script_file] --conf [config_file] --auto-start
```

#### Strategy Control
```bash
# Stop current strategy
stop
>>> stop

# Force stop (in case of errors)
stop --force
>>> stop --force

# Restart strategy
restart
>>> restart
```

### Configuration Management

#### Import/Export Configurations
```bash
# Import existing configuration
import [config_file]
>>> import conf_pure_mm_1.yml

# Export current configuration
export [new_config_name]
>>> export my_strategy_backup
```

#### Configuration Templates
```bash
# List available strategy templates
list
>>> list

# Show configuration parameters for strategy
config [strategy_name]
>>> config pure_market_making
```

### Market Data and Monitoring

#### Status Commands
```bash
# Overall bot status
status
>>> status

# Current balance across all exchanges
balance
>>> balance [exchange_name]

# Active orders
orders
>>> orders [exchange_name]

# Open positions (for perpetual exchanges)
positions
>>> positions [exchange_name]
```

#### Performance Tracking
```bash
# Trading history
history
>>> history [--days=7] [--export]

# Profit and loss summary
pnl
>>> pnl [--days=30]

# Performance metrics
performance
>>> performance [--export]
```

#### Real-time Market Data
```bash
# Order book display
order_book [exchange] [trading_pair]
>>> order_book binance BTC-USDT

# Recent trades
trades [exchange] [trading_pair]
>>> trades binance BTC-USDT [--lines=20]

# Price ticker
ticker [exchange] [trading_pair]
>>> ticker binance BTC-USDT
```

### Exchange and API Management

#### Connection Testing
```bash
# Test exchange connectivity
ping [exchange_name]
>>> ping binance

# Test all configured exchanges
ping
>>> ping
```

#### API Key Management
```bash
# Connect to exchange
connect [exchange_name]
>>> connect binance

# List connected exchanges
exchanges
>>> exchanges

# Disconnect from exchange
disconnect [exchange_name]
>>> disconnect binance
```

### Gateway Commands

#### Gateway Status
```bash
# Test Gateway connection
gateway ping
>>> gateway ping [chain]

# List available Gateway connectors
gateway list
>>> gateway list
```

#### Wallet Management
```bash
# Connect wallet to Gateway
gateway connect [chain]
>>> gateway connect ethereum
>>> gateway connect solana

# Check wallet balances
gateway balance [chain] [wallet_address]
>>> gateway balance ethereum
>>> gateway balance solana
```

#### DEX Trading
```bash
# Get swap quote
gateway swap [connector] quote [base] [quote] [amount] [side]
>>> gateway swap uniswap/router quote ETH USDC 1.0 BUY

# Execute swap
gateway swap [connector] swap [base] [quote] [amount] [side]
>>> gateway swap uniswap/router swap ETH USDC 1.0 BUY

# Manage liquidity positions
gateway lp [connector] [action]
>>> gateway lp uniswap/amm add-liquidity
>>> gateway lp raydium/clmm position-info
```

#### Gateway Configuration
```bash
# View Gateway configuration
gateway config [chain-network]
>>> gateway config ethereum-mainnet

# Update Gateway settings
gateway config [chain-network] update
>>> gateway config solana-mainnet-beta update

# Generate SSL certificates (production mode)
gateway generate-certs
>>> gateway generate-certs
```

### System and Utility Commands

#### Help and Documentation
```bash
# General help
help
>>> help

# Command-specific help
help [command]
>>> help create
>>> help gateway swap
```

#### System Information
```bash
# Client version and build info
version
>>> version

# Security and encryption status
security
>>> security

# Debug information
debug
>>> debug
```

#### File and Data Management
```bash
# Show configuration directory
config_path
>>> config_path

# Show log directory
log_path
>>> log_path

# Export data
export_data [data_type]
>>> export_data trades
>>> export_data orders
```

### Paper Trading Commands

#### Paper Trading Mode
```bash
# Enable paper trading
paper_trade enable
>>> paper_trade enable

# Disable paper trading
paper_trade disable
>>> paper_trade disable

# Check paper trading status
paper_trade status
>>> paper_trade status
```

## Advanced Command Usage

### Command Auto-completion

The Hummingbot CLI provides intelligent auto-completion:

#### Script Files
```bash
# Auto-complete available scripts
>>> start --script [TAB]
v2_directional_rsi.py
v2_market_making.py
simple_pmm_example.py
```

#### Configuration Files
```bash
# Auto-complete configuration files
>>> start --script v2_directional_rsi.py --conf [TAB]
conf_v2_directional_rsi_1.yml
conf_v2_directional_rsi_2.yml
```

#### Exchange Names
```bash
# Auto-complete exchange names
>>> connect [TAB]
binance
coinbase_pro
kraken
```

### Command History

#### Navigation
- **Up Arrow**: Previous command
- **Down Arrow**: Next command
- **Ctrl+R**: Reverse search through command history

#### History Management
```bash
# View command history
history --commands
>>> history --commands

# Clear command history
clear_history
>>> clear_history
```

### Keyboard Shortcuts

#### Navigation Shortcuts
- **Ctrl+A**: Move to beginning of line
- **Ctrl+E**: Move to end of line
- **Ctrl+K**: Delete from cursor to end of line
- **Ctrl+U**: Delete from cursor to beginning of line

#### Control Shortcuts
- **Ctrl+C**: Interrupt current operation
- **Ctrl+C** (twice): Force exit Hummingbot
- **Ctrl+L**: Clear screen
- **Ctrl+Z**: Suspend process (not recommended)

#### Docker-specific Shortcuts
- **Ctrl+P, Ctrl+Q**: Detach from Docker container without stopping

### Text Selection and Copying

#### Linux/WSL
```bash
# Enable mouse reporting for text selection
# Hold Shift + Left Mouse Button and drag to select text
# Right-click to copy selected text
```

#### macOS Terminal
```bash
# Enable "Allow Mouse Reporting" in Terminal menu
# ⌘ + R or View > Allow Mouse Reporting
# Select text normally with mouse
```

#### Windows (Command Prompt)
```bash
# Enable copy/paste shortcuts
# Right-click title bar > Properties
# Check "Use Ctrl+Shift+C/V as Copy/Paste"
```

## Configuration Files

### File Locations

#### Main Configuration Directory
```bash
# Default locations
/conf/                 # Configuration root
├── scripts/          # Script configurations
├── controllers/      # Controller configurations
├── strategies/       # V1 strategy configurations
├── logs/            # Log files
└── keys/            # Encrypted API keys
```

#### Configuration File Types
```bash
# Script configurations
conf/scripts/conf_v2_directional_rsi_1.yml

# Controller configurations
conf/controllers/conf_market_making.pmm_simple_1.yml

# V1 strategy configurations
conf/strategies/conf_pure_market_making_1.yml

# Global client configuration
conf/conf_client.yml
```

### Configuration Parameters

#### Script Configuration Example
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
config_update_interval: 60
```

#### Controller Configuration Example
```yaml
# conf/controllers/conf_market_making.pmm_simple_1.yml
controller_name: pmm_simple
controller_type: market_making
exchange: binance
trading_pair: ETH-USDT
bid_spread: 0.1
ask_spread: 0.1
order_amount: 100
order_refresh_time: 30
```

#### Global Client Configuration
```yaml
# conf/conf_client.yml
template_version: 24
log_level: INFO
debug_console: false
strategy_autostart: false
gateway_enabled: true
gateway_host: localhost
gateway_port: 15888
gateway_use_ssl: false
```

## Monitoring and Logging

### Log Management

#### Log Levels
- **DEBUG**: Detailed debugging information
- **INFO**: General information messages
- **WARNING**: Warning messages for potential issues
- **ERROR**: Error messages for failures
- **CRITICAL**: Critical errors that may cause shutdown

#### Log File Locations
```bash
# Main log files
logs/hummingbot.log              # Main application log
logs/trades/                     # Trading history logs
logs/strategy/                   # Strategy-specific logs
```

#### Viewing Logs
```bash
# View logs in real-time
tail -f logs/hummingbot.log

# Search logs for specific content
grep "ERROR" logs/hummingbot.log

# View last N lines
tail -n 100 logs/hummingbot.log
```

### Performance Monitoring

#### Real-time Status Display
The `status` command provides comprehensive information:
```bash
>>> status

Assets:
  ETH: 1.5 (≈ $4,500)
  USDT: 2,000.0
  Total: ≈ $6,500

Orders:
  Level  Amount  Price    Age
  buy    0.1 ETH $2,995   00:00:05
  sell   0.1 ETH $3,005   00:00:05

Active Strategy: v2_directional_rsi
Last RSI: 65.2 (Target: <30 or >70)
```

#### Performance Metrics
```bash
>>> performance

Trading Performance Summary:
Period: Last 7 days
Total Trades: 45
Profitable Trades: 28 (62.2%)
Total Volume: $12,450
Gross P&L: +$125.50
Net P&L: +$98.30 (after fees)
Return: +1.51%
Sharpe Ratio: 0.85
Max Drawdown: -2.3%
```

### Error Handling

#### Common Error Types
- **Connection Errors**: Network or API connectivity issues
- **Authentication Errors**: Invalid or expired API keys
- **Order Errors**: Insufficient balance, invalid parameters
- **Strategy Errors**: Logic errors in custom strategies

#### Error Recovery
```bash
# Stop strategy safely
stop

# Check for error details
status

# Restart with error handling
start --script [script] --conf [config]
```

## Customization and Extensions

### Custom Commands

#### Adding New Commands
```python
# Location: hummingbot/client/command/
# Create new file: my_command_command.py

class MyCommandCommand:
    def my_command(self, args: str):
        """
        Custom command description
        """
        # Command implementation
        pass
```

#### Command Registration
```python
# Add to hummingbot/client/command/__init__.py
from .my_command_command import MyCommandCommand

# Register in application class
class HummingbotApplication(MyCommandCommand):
    pass
```

### Interface Customization

#### Color Themes
```python
# Customize colors in hummingbot/client/ui/
HEADER_COLOR = "cyan"
ERROR_COLOR = "red"
SUCCESS_COLOR = "green"
WARNING_COLOR = "yellow"
```

#### Display Formatting
```python
# Custom status formatting
def format_status(self) -> str:
    lines = []
    lines.append(f"Custom Strategy Status: {self.strategy_name}")
    lines.append(f"Custom Metric: {self.get_custom_metric()}")
    return "\n".join(lines)
```

## Troubleshooting

### Common Interface Issues

#### Command Not Found
```bash
# Check available commands
help

# Verify command spelling
help [command_name]
```

#### Auto-completion Not Working
```bash
# Restart client
exit
# Re-launch Hummingbot
```

#### Display Issues
```bash
# Clear screen
clear

# Reset terminal
reset

# Check terminal compatibility
echo $TERM
```

### Connection Problems

#### Exchange Connection Failed
```bash
# Test connectivity
ping [exchange]

# Check API keys
connect [exchange]

# Verify network connection
curl -I https://api.binance.com/api/v3/ping
```

#### Gateway Connection Issues
```bash
# Check Gateway status
gateway ping

# Verify Gateway is running
curl http://localhost:15888/

# Check configuration
gateway config
```

### Performance Issues

#### Slow Response Times
- **Check System Resources**: Monitor CPU and memory usage
- **Network Latency**: Test connection speed to exchanges
- **Log Level**: Reduce log verbosity for better performance

#### Memory Usage
```bash
# Monitor memory usage
ps aux | grep hummingbot

# Check for memory leaks in logs
grep -i "memory" logs/hummingbot.log
```

## Security Considerations

### API Key Security
- **Encryption**: All API keys are encrypted at rest
- **Permissions**: Use trading-only permissions (no withdrawal)
- **IP Whitelisting**: Restrict API access to your server IP
- **Regular Rotation**: Periodically rotate API credentials

### Access Control
- **File Permissions**: Restrict access to configuration files
- **Screen/Tmux**: Use for secure remote sessions
- **VPN**: Consider VPN for additional security
- **Monitoring**: Monitor for unauthorized access attempts

### Best Practices
- **Separate Accounts**: Use dedicated trading accounts
- **Limited Funds**: Don't risk more than you can afford to lose
- **Regular Backups**: Backup configurations and logs
- **Updates**: Keep Hummingbot updated with latest security patches
