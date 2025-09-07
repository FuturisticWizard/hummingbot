# Hummingbot Troubleshooting Guide

## Installation Issues

### Docker Installation Problems

#### Docker Permission Errors
```bash
# Error: permission denied while trying to connect to Docker daemon
# Solution: Add user to docker group
sudo usermod -aG docker $USER

# Alternative: Fix socket permissions (temporary)
sudo chmod 666 /var/run/docker.sock

# Verify fix
docker ps
```

#### Memory Issues During Installation
```bash
# Error: Installation killed due to insufficient memory
# Symptom: "./install: line 40: 14981 Killed..."

# Solution 1: Increase system RAM to at least 4GB
# Solution 2: Add swap file
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Make permanent
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

#### Missing Build Tools
```bash
# Error: Missing build-essential package
# Solution: Install build tools
sudo apt update && sudo apt upgrade -y && sudo apt install -y build-essential

# For CentOS/RHEL
sudo yum groupinstall "Development Tools"

# For macOS
xcode-select --install
```

### Source Installation Problems

#### Conda Environment Issues
```bash
# Error: Environment creation failed
# Solution: Clean and recreate environment
conda deactivate
conda env remove -n hummingbot
conda env create -f environment.yml
conda activate hummingbot

# Alternative: Use Miniforge for arm64 systems
wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-aarch64.sh
bash Miniforge3-Linux-aarch64.sh
```

#### Python Version Conflicts
```bash
# Error: Incompatible Python version
# Solution: Verify Python 3.11+ is installed
python --version

# Install Python 3.11 on Ubuntu
sudo apt update
sudo apt install software-properties-common
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt install python3.11 python3.11-venv python3.11-dev
```

#### Compilation Errors
```bash
# Error: Cython compilation failed
# Solution: Install required dependencies
sudo apt install python3-dev build-essential

# Clean and recompile
make clean
./compile

# For persistent issues, try
pip install --upgrade setuptools wheel cython
./compile
```

### Dashboard Installation Issues

#### Missing Modules Error
```bash
# Error: ModuleNotFoundError: No module named 'st_pages'
# Solution: Reinstall environment
conda deactivate
make env_remove
make env_create
conda activate dashboard
make run
```

#### Port Conflicts
```bash
# Error: Port 8501 already in use
# Solution: Kill existing process or change port
sudo lsof -i :8501
sudo kill -9 [PID]

# Or change port in docker-compose.yml
ports:
  - "8502:8501"  # Use different external port
```

## Runtime Issues

### Connection Problems

#### Exchange API Connection Failures
```bash
# Error: Failed to connect to exchange
# Troubleshooting steps:

# 1. Test basic connectivity
ping api.binance.com
curl -I https://api.binance.com/api/v3/ping

# 2. Check API credentials
>>> connect binance
# Verify API key and secret are correct

# 3. Check IP whitelisting
# Ensure your server IP is whitelisted on exchange

# 4. Verify API permissions
# Ensure API key has trading permissions enabled
```

#### Gateway Connection Issues
```bash
# Error: GATEWAY: 🔴 OFFLINE
# Troubleshooting steps:

# 1. Check if Gateway is running
curl http://localhost:15888/
docker ps | grep gateway

# 2. Check Gateway logs
docker logs gateway
tail -f gateway-files/logs/gateway.log

# 3. Test Gateway connection
>>> gateway ping

# 4. Verify configuration
>>> gateway config

# 5. Restart Gateway
docker restart gateway
```

#### WebSocket Connection Problems
```bash
# Error: WebSocket connection failed
# Common causes and solutions:

# 1. Network instability
# Solution: Check internet connection stability

# 2. Firewall blocking
# Solution: Configure firewall to allow WebSocket connections
sudo ufw allow out 443
sudo ufw allow out 9443

# 3. Exchange-specific issues
# Solution: Check exchange status page
# Example: https://status.binance.com/
```

### Authentication Errors

#### API Key Issues
```bash
# Error: 401 Unauthorized
# Troubleshooting:

# 1. Verify API credentials
>>> connect [exchange]
# Re-enter API key and secret

# 2. Check API key permissions
# Ensure the following permissions are enabled:
# - Read account information
# - Place orders
# - Cancel orders
# (Do NOT enable withdrawal permissions)

# 3. Check IP restrictions
# If using IP whitelist, add your server's IP address

# 4. Verify API key is not expired
# Some exchanges have API key expiration
```

#### SSL Certificate Errors
```bash
# Error: SSL certificate verification failed
# Solutions:

# 1. Update certificates
sudo apt update && sudo apt install ca-certificates

# 2. For Gateway HTTPS issues
>>> gateway generate-certs

# 3. Disable SSL verification (not recommended for production)
# Edit conf/conf_client.yml:
ssl_verify: false
```

### Trading Errors

#### Insufficient Balance Errors
```bash
# Error: Insufficient balance for order
# Troubleshooting:

# 1. Check account balances
>>> balance
>>> balance [exchange_name]

# 2. Verify trading pair balances
# Ensure you have enough base/quote currency

# 3. Check minimum order requirements
# Most exchanges have minimum order sizes

# 4. Account for trading fees
# Reserve additional balance for fees (typically 0.1-0.25%)
```

#### Order Placement Failures
```bash
# Error: Order placement failed
# Common causes:

# 1. Invalid order parameters
# Check: price, quantity, trading pair format

# 2. Market conditions
# Price may have moved beyond acceptable limits

# 3. Exchange-specific rules
# Check: lot size, tick size, max order size

# 4. Trading pair status
# Verify trading pair is active and not in maintenance
```

#### Position Management Issues
```bash
# Error: Position size exceeded / Margin insufficient
# For perpetual futures:

# 1. Check available margin
>>> positions
>>> balance [exchange_name]

# 2. Verify leverage settings
# Ensure leverage is appropriate for account size

# 3. Check position limits
# Most exchanges have maximum position sizes

# 4. Risk management
# Implement proper stop-loss and position sizing
```

### Strategy Errors

#### Script Execution Errors
```bash
# Error: Strategy script failed to start
# Troubleshooting:

# 1. Check script syntax
python -m py_compile scripts/[script_name].py

# 2. Verify configuration file
# Check YAML syntax and required parameters

# 3. Review error logs
tail -f logs/hummingbot.log

# 4. Test with paper trading first
>>> paper_trade enable
>>> start --script [script] --conf [config]
```

#### Configuration Errors
```bash
# Error: Invalid configuration parameter
# Solutions:

# 1. Regenerate configuration
>>> create --script [script_name]

# 2. Check parameter formats
# Example: trading_pair should be "BTC-USDT" not "BTCUSDT"

# 3. Validate decimal places
# Ensure order amounts meet exchange precision requirements

# 4. Verify exchange support
# Check if trading pair exists on selected exchange
```

#### Controller Loading Errors
```bash
# Error: Controller failed to load
# Troubleshooting:

# 1. Verify controller file exists
ls conf/controllers/

# 2. Check controller configuration syntax
# Validate YAML format

# 3. Ensure controller type matches strategy
# Example: market_making controller for market making strategies

# 4. Check controller dependencies
# Verify all required parameters are set
```

### Performance Issues

#### High CPU Usage
```bash
# Monitor CPU usage
top -p $(pgrep -f hummingbot)
htop

# Common causes and solutions:

# 1. Too many concurrent strategies
# Solution: Reduce number of active strategies

# 2. High frequency trading
# Solution: Increase order refresh intervals

# 3. Inefficient custom code
# Solution: Optimize custom strategy logic

# 4. Excessive logging
# Solution: Reduce log level in conf/conf_client.yml
log_level: WARNING  # Instead of DEBUG
```

#### Memory Leaks
```bash
# Monitor memory usage
ps aux | grep hummingbot
free -h

# Solutions:

# 1. Restart Hummingbot periodically
# Use cron job for automatic restarts

# 2. Check for circular references in custom code
# Use memory profilers for analysis

# 3. Clear old logs regularly
find logs/ -name "*.log" -mtime +7 -delete

# 4. Optimize data structures
# Avoid storing large amounts of historical data
```

#### Slow Order Execution
```bash
# Causes and solutions:

# 1. Network latency
# Solution: Deploy closer to exchange servers
ping api.binance.com

# 2. Overloaded system
# Solution: Upgrade hardware or reduce load

# 3. Rate limiting
# Solution: Implement proper rate limiting logic

# 4. Exchange performance
# Solution: Check exchange status and consider alternatives
```

## Gateway-Specific Issues

### Node Connection Problems

#### RPC Endpoint Issues
```bash
# Error: Failed to connect to blockchain node
# Solutions:

# 1. Test RPC endpoint directly
curl -X POST [RPC_URL] \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'

# 2. Update node provider
>>> gateway config ethereum-mainnet update
# Enter new nodeURL

# 3. Check node provider status
# Visit provider's status page (Alchemy, Infura, etc.)

# 4. Switch to backup provider
# Keep multiple RPC URLs configured
```

#### Wallet Connection Issues
```bash
# Error: Wallet not connected
# Solutions:

# 1. Re-add wallet
>>> gateway connect ethereum
# Enter private key when prompted

# 2. Check wallet file permissions
ls -la gateway-files/conf/wallets/

# 3. Verify private key format
# Remove '0x' prefix if present
# Ensure 64 characters for Ethereum

# 4. Test wallet functionality
>>> gateway balance ethereum
```

### Transaction Failures

#### Gas Issues (Ethereum)
```bash
# Error: Transaction failed due to gas issues
# Solutions:

# 1. Increase gas price
>>> gateway config ethereum-mainnet update
# Adjust minGasPrice

# 2. Increase gas limit
# Edit connector configuration files

# 3. Check network congestion
# Use https://etherscan.io/gastracker

# 4. Optimize transaction timing
# Avoid peak congestion periods
```

#### Solana Transaction Issues
```bash
# Error: Transaction failed on Solana
# Common causes:

# 1. Insufficient SOL for fees
>>> gateway balance solana
# Ensure adequate SOL balance

# 2. Slippage tolerance too low
# Increase slippage in swap transactions

# 3. Network congestion
# Increase priority fees in configuration

# 4. Outdated blockhash
# Transactions may fail if blockhash is too old
```

### DEX-Specific Problems

#### Uniswap Issues
```bash
# Common problems:

# 1. Token approval required
>>> gateway approve uniswap/amm USDC

# 2. Insufficient liquidity
# Check pool liquidity before large trades

# 3. Price impact too high
# Reduce trade size or increase slippage tolerance

# 4. Router contract outdated
# Update Gateway to latest version
```

#### Jupiter (Solana) Issues
```bash
# Common problems:

# 1. Token not found in Jupiter
>>> gateway token [TOKEN_SYMBOL] update
# Add token manually if needed

# 2. Route not found
# Token pair may not have sufficient liquidity

# 3. Compute unit limits
# Increase defaultComputeUnits in Solana config

# 4. Priority fee too low
# Increase priorityFee for faster execution
```

## Diagnostic Tools

### Log Analysis

#### Essential Log Commands
```bash
# View real-time logs
tail -f logs/hummingbot.log

# Search for errors
grep -i "error" logs/hummingbot.log

# Filter by component
grep "gateway" logs/hummingbot.log

# View last 100 lines
tail -n 100 logs/hummingbot.log

# Search with context
grep -A 5 -B 5 "error" logs/hummingbot.log
```

#### Log Level Configuration
```yaml
# conf/conf_client.yml
log_level: DEBUG    # Most verbose
log_level: INFO     # Standard level
log_level: WARNING  # Warnings and errors only
log_level: ERROR    # Errors only
```

### Network Diagnostics

#### Connectivity Testing
```bash
# Test exchange connectivity
curl -I https://api.binance.com/api/v3/ping
curl -I https://api.coinbase.com/v2/time

# Test WebSocket connections
wscat -c wss://stream.binance.com:9443/ws/btcusdt@ticker

# Check DNS resolution
nslookup api.binance.com
dig api.binance.com

# Test from specific interface
ping -I eth0 api.binance.com
```

#### Firewall Diagnostics
```bash
# Check firewall status
sudo ufw status

# Test specific ports
telnet api.binance.com 443
nc -zv api.binance.com 443

# Check iptables rules
sudo iptables -L
```

### System Health Checks

#### Resource Monitoring
```bash
# CPU and memory usage
top -p $(pgrep -f hummingbot)
ps aux | grep hummingbot

# Disk usage
df -h
du -sh logs/

# Network connections
netstat -an | grep :443
ss -tuln | grep :15888
```

#### Docker Diagnostics
```bash
# Container status
docker ps -a

# Container logs
docker logs hummingbot
docker logs gateway

# Container resource usage
docker stats

# Inspect container configuration
docker inspect hummingbot
```

## Recovery Procedures

### Strategy Recovery

#### Safe Strategy Restart
```bash
# 1. Stop current strategy safely
>>> stop

# 2. Check for open orders
>>> orders

# 3. Cancel orders if necessary
>>> cancel_all

# 4. Check positions
>>> positions

# 5. Restart with same configuration
>>> start --script [script] --conf [config]
```

#### Configuration Backup and Restore
```bash
# Backup configurations
cp -r conf/ conf_backup_$(date +%Y%m%d)

# Restore from backup
cp -r conf_backup_20241201/ conf/

# Export strategy configuration
>>> export my_strategy_backup

# Import configuration
>>> import my_strategy_backup.yml
```

### Database Recovery

#### Reset Trading History
```bash
# Backup current data
cp -r data/ data_backup_$(date +%Y%m%d)

# Clear trading history (if corrupted)
rm -rf data/
mkdir data/

# Restart Hummingbot to regenerate database
```

#### Log Rotation and Cleanup
```bash
# Compress old logs
gzip logs/hummingbot_$(date -d "yesterday" +%Y%m%d).log

# Clean old logs (older than 7 days)
find logs/ -name "*.log" -mtime +7 -delete

# Automated log rotation with logrotate
sudo nano /etc/logrotate.d/hummingbot
```

### Emergency Procedures

#### Force Stop All Trading
```bash
# Emergency stop (preserves orders)
>>> stop

# Force stop (cancels all orders)
>>> stop --force

# Emergency exit
>>> exit -f

# Kill process (last resort)
pkill -f hummingbot
docker kill hummingbot
```

#### Exchange Account Recovery
```bash
# Check account status on exchange website
# Cancel all open orders manually if needed
# Verify balances match expectations

# Re-sync with exchange
>>> balance
>>> orders
>>> positions

# Restart with fresh connection
>>> disconnect [exchange]
>>> connect [exchange]
```

## Prevention and Best Practices

### Monitoring Setup

#### Automated Health Checks
```bash
#!/bin/bash
# healthcheck.sh - Monitor Hummingbot status

# Check if Hummingbot is running
if ! pgrep -f hummingbot > /dev/null; then
    echo "$(date): Hummingbot not running" >> healthcheck.log
    # Optional: restart automatically
    # docker restart hummingbot
fi

# Check log for recent errors
if tail -n 100 logs/hummingbot.log | grep -q "ERROR"; then
    echo "$(date): Errors detected in logs" >> healthcheck.log
fi

# Check disk space
if [ $(df /home | tail -1 | awk '{print $5}' | sed 's/%//') -gt 90 ]; then
    echo "$(date): Disk space critical" >> healthcheck.log
fi
```

#### Alerting System
```bash
# Setup email alerts for critical issues
# Install mailutils
sudo apt install mailutils

# Create alert script
#!/bin/bash
# alert.sh
if grep -q "CRITICAL" logs/hummingbot.log; then
    echo "Critical error detected in Hummingbot" | mail -s "Hummingbot Alert" admin@example.com
fi
```

### Backup Strategies

#### Regular Backups
```bash
#!/bin/bash
# backup.sh - Daily backup script

DATE=$(date +%Y%m%d)
BACKUP_DIR="/backup/hummingbot_$DATE"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Backup configurations
cp -r conf/ "$BACKUP_DIR/conf/"

# Backup logs (last 7 days)
find logs/ -name "*.log" -mtime -7 -exec cp {} "$BACKUP_DIR/logs/" \;

# Backup data
cp -r data/ "$BACKUP_DIR/data/"

# Compress backup
tar -czf "hummingbot_backup_$DATE.tar.gz" "$BACKUP_DIR"

# Clean old backups (keep 30 days)
find /backup/ -name "hummingbot_backup_*.tar.gz" -mtime +30 -delete
```

#### Cloud Backup
```bash
# Sync to cloud storage (AWS S3 example)
aws s3 sync conf/ s3://my-hummingbot-backups/conf/
aws s3 sync logs/ s3://my-hummingbot-backups/logs/

# Or use rclone for other providers
rclone sync conf/ gdrive:hummingbot-backups/conf/
```

### Security Hardening

#### System Security
```bash
# Update system regularly
sudo apt update && sudo apt upgrade

# Configure firewall
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 15888  # Gateway port

# Disable unnecessary services
sudo systemctl disable apache2
sudo systemctl disable mysql
```

#### Application Security
```bash
# Use dedicated trading accounts
# Limit API key permissions (no withdrawal)
# Enable IP whitelisting on exchanges
# Use strong passwords for encryption
# Regular API key rotation

# Secure file permissions
chmod 600 conf/encrypted_*
chmod 700 conf/keys/
```

### Performance Optimization

#### System Optimization
```bash
# Increase file descriptor limits
echo "* soft nofile 65536" >> /etc/security/limits.conf
echo "* hard nofile 65536" >> /etc/security/limits.conf

# Optimize network settings
echo "net.core.rmem_max = 16777216" >> /etc/sysctl.conf
echo "net.core.wmem_max = 16777216" >> /etc/sysctl.conf

# Apply changes
sysctl -p
```

#### Application Optimization
```yaml
# conf/conf_client.yml - Optimize settings
log_level: WARNING  # Reduce log verbosity
debug_console: false
kill_switch_enabled: true
kill_switch_rate: -0.05  # 5% loss limit
```

## Common Error Messages

### Exchange API Errors

#### Binance Errors
```bash
# Error: "Timestamp for this request is outside of the recvWindow"
# Solution: Synchronize system time
sudo ntpdate -s time.nist.gov
# Or install NTP client
sudo apt install ntp

# Error: "Account has insufficient balance"
# Solution: Check available balance vs required amount + fees
>>> balance binance

# Error: "Filter failure: LOT_SIZE"
# Solution: Adjust order size to meet exchange requirements
# Check trading rules on Binance API documentation
```

#### Coinbase Errors
```bash
# Error: "Insufficient funds"
# Solution: Account for fees in order calculation
# Coinbase Pro charges ~0.5% fee

# Error: "Invalid order size"
# Solution: Check minimum/maximum order sizes
# Coinbase has specific increment rules per trading pair

# Error: "Rate limit exceeded"
# Solution: Implement exponential backoff
# Reduce order frequency or use multiple API keys
```

### Gateway Errors

#### Token Errors
```bash
# Error: "Token not supported"
# Solution: Add token to tokenlist manually
>>> gateway token [TOKEN_ADDRESS] update

# Error: "Insufficient allowance"
# Solution: Approve token for trading
>>> gateway approve uniswap/amm USDC
```

#### Network Errors
```bash
# Error: "Gas estimation failed"
# Solution: Increase gas limit or check network congestion
>>> gateway config ethereum-mainnet update

# Error: "Nonce too low"
# Solution: Wait for pending transactions to clear
# Or reset nonce in wallet

# Error: "Block timeout"
# Solution: Use faster RPC endpoint
# Increase timeout settings in configuration
```

### Application Errors

#### Python Errors
```bash
# Error: "ModuleNotFoundError"
# Solution: Reinstall dependencies
pip install -r requirements.txt
conda env update -f environment.yml

# Error: "Permission denied"
# Solution: Fix file permissions
chmod +x bin/hummingbot.py
sudo chown -R $USER:$USER hummingbot/

# Error: "Port already in use"
# Solution: Kill process using port
sudo lsof -i :15888
sudo kill -9 [PID]
```

## Advanced Troubleshooting

### Performance Profiling

#### CPU Profiling
```python
# Add to strategy for performance analysis
import cProfile
import pstats

def profile_strategy():
    profiler = cProfile.Profile()
    profiler.enable()

    # Strategy logic here

    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)
```

#### Memory Profiling
```python
# Install memory profiler
pip install memory-profiler

# Add to strategy
from memory_profiler import profile

@profile
def memory_intensive_function():
    # Function to analyze
    pass
```

#### Network Profiling
```bash
# Monitor network connections
netstat -an | grep :443
ss -i

# Capture network traffic
sudo tcpdump -i any host api.binance.com

# Analyze with Wireshark
tshark -i any -f "host api.binance.com"
```

### Database Debugging

#### SQLite Issues
```bash
# Check database integrity
sqlite3 data/hummingbot.db "PRAGMA integrity_check;"

# Repair corrupted database
sqlite3 data/hummingbot.db ".recover" | sqlite3 data/hummingbot_repaired.db

# Analyze database size
sqlite3 data/hummingbot.db "SELECT name, COUNT(*) FROM sqlite_master WHERE type='table' GROUP BY name;"
```

#### Data Recovery
```python
# Export trading data
import sqlite3
import pandas as pd

conn = sqlite3.connect('data/hummingbot.db')
trades_df = pd.read_sql_query("SELECT * FROM trades", conn)
trades_df.to_csv('trades_backup.csv', index=False)
conn.close()
```

### Custom Error Handling

#### Strategy Error Handling
```python
# Robust error handling in custom strategies
import logging
from typing import Optional

class RobustStrategy(StrategyV2Base):
    def on_tick(self):
        try:
            # Strategy logic
            self.execute_strategy_logic()
        except ConnectionError as e:
            self.logger.error(f"Connection error: {e}")
            self.handle_connection_error()
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            self.stop_strategy_safely()

    def handle_connection_error(self):
        # Implement reconnection logic
        self.reconnect_to_exchange()

    def stop_strategy_safely(self):
        # Cancel all orders and stop strategy
        self.cancel_all_orders()
        self.stop()
```

#### Exchange Connector Error Handling
```python
# Custom exception handling for exchange connectors
class ExchangeConnectionError(Exception):
    pass

class InsufficientBalanceError(Exception):
    pass

def handle_exchange_error(self, error_code: str, error_message: str):
    if error_code == "INSUFFICIENT_BALANCE":
        raise InsufficientBalanceError(error_message)
    elif error_code == "CONNECTION_FAILED":
        raise ExchangeConnectionError(error_message)
    else:
        raise Exception(f"Unknown error: {error_code} - {error_message}")
```

## Getting Help

### Community Support

#### Discord Channels
- **#support**: General support questions
- **#developer-chat**: Technical development discussion
- **#strategy-discussion**: Strategy-related questions
- **#gateway**: Gateway-specific issues

#### GitHub Issues
```bash
# Before creating issue, search existing issues
# Provide detailed information:
# - Hummingbot version
# - Operating system
# - Complete error message
# - Steps to reproduce
# - Relevant log excerpts
```

### Professional Support

#### Botcamp Training
- Official training program
- Comprehensive strategy development
- Expert guidance and certification
- Website: https://www.botcamp.xyz

#### Custom Development
- Contact Foundation for custom connector development
- Email: operations@hummingbot.org
- Bounty system for community contributions

### Documentation Resources

#### Official Documentation
- Main docs: https://hummingbot.org/docs/
- API reference: https://hummingbot.org/developers/
- Gateway docs: https://hummingbot.org/gateway/
- FAQ: https://hummingbot.org/faq/

#### Community Resources
- YouTube tutorials and walkthroughs
- Community-contributed guides
- Blog posts and case studies
- Academic papers and research
