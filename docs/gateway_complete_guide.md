# Hummingbot Gateway Complete Guide

## Gateway Overview

Hummingbot Gateway is a companion service to the Python-based Hummingbot client, exposing standardized REST API endpoints for trading and liquidity-related functionality on decentralized exchanges (DEXs). It enables Hummingbot to run strategies that operate seamlessly across both centralized (CEX) and decentralized exchanges.

## Core Architecture

### Design Principles
- **Standardized REST API**: Consistent endpoints for interacting with blockchains and DEXs
- **DEX SDK Integration**: Interfaces with TypeScript/JavaScript DEX SDKs
- **Modular Architecture**: Clear separation of concerns with distinct modules
- **Extensible Framework**: Easily extended with new chains and connectors

### Directory Structure
```
/src
├── chains/                 # Blockchain-specific implementations
│   └── {chain}/           # Each blockchain (ethereum, solana, etc.)
├── connectors/            # DEX-specific implementations
│   ├── {dex}/            # Each DEX connector directory
│   │   ├── router-routes/ # DEX aggregator operations
│   │   ├── amm-routes/   # AMM pool operations
│   │   └── clmm-routes/  # Concentrated liquidity operations
├── services/              # Core services (config, logging, tokens)
├── schemas/              # API request/response schemas
├── templates/            # Base classes and interfaces
├── tokens/               # Token lists and metadata
├── pools/                # Liquidity pool configurations
└── wallet/               # Wallet management
```

## Installation and Setup

### Docker Installation (Recommended)

#### Standalone Gateway
```bash
# Clone Gateway repository
git clone https://github.com/hummingbot/gateway.git
cd gateway

# Build and run with Docker
docker build -t gateway .
docker run -p 15888:15888 gateway
```

#### Gateway with Hummingbot (Docker Compose)
```yaml
# docker-compose.yml
version: '3.7'
services:
  hummingbot:
    container_name: hummingbot
    image: hummingbot/hummingbot:latest
    volumes:
      - "./hummingbot-files/conf:/home/hummingbot/conf"
      - "./hummingbot-files/logs:/home/hummingbot/logs"
    stdin_open: true
    tty: true

  gateway:
    container_name: gateway
    image: hummingbot/gateway:latest
    ports:
      - "15888:15888"
    volumes:
      - "./gateway-files/conf:/home/gateway/conf"
      - "./gateway-files/logs:/home/gateway/logs"
      - "./certs:/home/gateway/certs"
    environment:
      - GATEWAY_PASSPHRASE=admin
      - DEV=true
```

### Source Installation

#### Prerequisites
```bash
# Install Node.js 20+
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# Install pnpm
npm install -g pnpm
```

#### Installation Steps
```bash
# Clone repository
git clone https://github.com/hummingbot/gateway.git
cd gateway

# Install dependencies
pnpm install

# Run setup script
bash gateway-setup.sh

# Start Gateway
pnpm start
```

### Configuration Setup

#### Initial Setup Script
The `gateway-setup.sh` script handles:
- Copying default configuration files from `/src/templates` to `/conf/`
- Setting up wallet configurations
- Generating SSL certificates (optional)
- Configuring defaultWallet settings

#### Development vs Production Modes

**Development Mode (Default)**:
```bash
# HTTP endpoints for easier setup
DEV=true
```
- Uses HTTP instead of HTTPS
- No SSL certificates required
- Suitable for testing and development

**Production Mode**:
```bash
# HTTPS endpoints for security
DEV=false
```
- Requires SSL certificates
- Enhanced security for production deployments
- Generate certificates with: `gateway generate-certs`

## Configuration Management

### Chain Configuration

#### Ethereum Configuration
```yaml
# /conf/chains/ethereum.yml
defaultNetwork: mainnet
defaultWallet: '<ethereum-wallet-address>'

# /conf/chains/ethereum/mainnet.yml
chainID: 1
nodeURL: 'https://eth.llamarpc.com'
nativeCurrencySymbol: ETH
minGasPrice: 0.1
```

#### Solana Configuration
```yaml
# /conf/chains/solana.yml
defaultNetwork: mainnet-beta
defaultWallet: '<solana-wallet-address>'

# /conf/chains/solana/mainnet-beta.yml
nodeURL: 'https://api.mainnet-beta.solana.com'
commitment: 'confirmed'
skipPreflight: false
preflightCommitment: 'confirmed'
maxFee: 0.01
priorityFee: 0.00001
```

### Node Provider Configuration

#### Updating RPC Endpoints
```bash
# Using Gateway commands
gateway config ethereum-mainnet update

# Or edit configuration files directly
nano /conf/chains/ethereum/mainnet.yml
```

#### Recommended Node Providers
- **Ethereum**: Alchemy, Infura, QuickNode, Llama RPC
- **Solana**: Solana Labs, QuickNode, GenesysGo, Helius
- **Other Networks**: Ankr, Moralis, BlockVision

### Wallet Management

#### Adding Wallets
```bash
# Add Ethereum wallet
gateway connect ethereum

# Add Solana wallet
gateway connect solana
```

#### Wallet Security
- Private keys stored encrypted in `/conf/wallets/`
- Passphrase protection for wallet operations
- Support for hardware wallets (Ledger, Trezor)
- Automatic defaultWallet assignment

## API Reference

### Authentication

Gateway endpoints requiring wallet operations need the passphrase:
```bash
# Set passphrase in environment
export GATEWAY_PASSPHRASE="your_passphrase"

# Or include in API requests
curl -X POST http://localhost:15888/chains/ethereum/balances \
  -H "Content-Type: application/json" \
  -d '{"passphrase": "your_passphrase", "wallet": "0x..."}'
```

### Chain Endpoints

#### Status Endpoints
```bash
# Check chain status
GET /chains/{chain}/status

# Example response
{
  "chain": "ethereum",
  "network": "mainnet",
  "rpcUrl": "https://eth.llamarpc.com",
  "currentBlockNumber": 18500000,
  "nativeCurrency": "ETH"
}
```

#### Balance Endpoints
```bash
# Check wallet balances
POST /chains/{chain}/balances
{
  "wallet": "0x742d35Cc6639C0532fEb56b1C4c7B5B1DFA4E5C",
  "tokenSymbols": ["ETH", "USDC", "WETH"]
}
```

#### Transaction Endpoints
```bash
# Approve token spending
POST /chains/{chain}/approve
{
  "wallet": "0x742d35Cc6639C0532fEb56b1C4c7B5B1DFA4E5C",
  "token": "USDC",
  "spender": "0xE592427A0AEce92De3Edee1F18E0157C05861564",
  "amount": "1000"
}
```

### Connector Endpoints

#### Router Operations
```bash
# Get swap quote
POST /connectors/{connector}/router/quote
{
  "base": "ETH",
  "quote": "USDC",
  "amount": "1.0",
  "side": "BUY"
}

# Execute swap
POST /connectors/{connector}/router/swap
{
  "base": "ETH",
  "quote": "USDC",
  "amount": "1.0",
  "side": "BUY",
  "maxSlippage": "1.0"
}
```

#### AMM Operations
```bash
# Get pool information
GET /connectors/{connector}/amm/pools
{
  "base": "ETH",
  "quote": "USDC"
}

# Add liquidity
POST /connectors/{connector}/amm/add-liquidity
{
  "base": "ETH",
  "quote": "USDC",
  "baseAmount": "1.0",
  "quoteAmount": "3000.0"
}
```

#### CLMM Operations
```bash
# Get position information
POST /connectors/{connector}/clmm/position
{
  "positionId": "12345"
}

# Create liquidity position
POST /connectors/{connector}/clmm/add-liquidity
{
  "base": "ETH",
  "quote": "USDC",
  "fee": "0.3",
  "lowerPrice": "2900",
  "upperPrice": "3100",
  "amount": "1.0"
}
```

## Gateway Commands

### Basic Commands

#### Help and Information
```bash
# Show all Gateway commands
gateway --help

# Help for specific command
gateway swap --help
gateway lp --help
```

#### Connection Testing
```bash
# Test Gateway connection
gateway ping

# Test specific chain
gateway ping ethereum
gateway ping solana
```

#### List Available Connectors
```bash
gateway list
# Shows all available connectors with supported chains and trading types
```

### Configuration Commands

#### View Configuration
```bash
# View chain configuration
gateway config ethereum-mainnet

# View all configurations
gateway config
```

#### Update Configuration
```bash
# Update specific configuration
gateway config ethereum-mainnet update

# Follow prompts to update settings
Enter configuration path: nodeURL
Current value: https://eth.llamarpc.com
Enter new value: https://your-preferred-rpc.com
```

### Wallet Commands

#### Connect Wallets
```bash
# Connect Ethereum wallet
gateway connect ethereum
# Enter private key when prompted

# Connect Solana wallet
gateway connect solana
# Enter private key when prompted
```

#### Check Balances
```bash
# Check all balances
gateway balance

# Check specific wallet
gateway balance ethereum 0x742d35Cc6639C0532fEb56b1C4c7B5B1DFA4E5C

# Check specific tokens
gateway balance ethereum 0x742d35Cc6639C0532fEb56b1C4c7B5B1DFA4E5C ETH,USDC,WETH
```

### Trading Commands

#### Token Swaps
```bash
# Get swap quote
gateway swap jupiter/router quote SOL USDC 1.0 BUY

# Execute swap
gateway swap jupiter/router swap SOL USDC 1.0 BUY
```

#### Liquidity Provision
```bash
# Add liquidity to AMM pool
gateway lp uniswap/amm add-liquidity ETH USDC 1.0 3000.0

# Remove liquidity
gateway lp uniswap/amm remove-liquidity ETH USDC 50  # 50% of position

# Check position info
gateway lp raydium/clmm position-info
```

#### Token Management
```bash
# Search for token
gateway token WETH

# Update token information
gateway token HERMES update
# Follow prompts to add new token
```

### Administrative Commands

#### Certificate Management
```bash
# Generate SSL certificates (for production mode)
gateway generate-certs

# Certificates stored in /certs/ directory
```

#### Allowance Management (Ethereum)
```bash
# Check token allowances
gateway allowance uniswap/amm USDC

# Approve token for trading
gateway approve uniswap/amm USDC
```

## Supported Protocols

### Router Connectors

#### Jupiter (Solana)
```yaml
# Configuration
connector: jupiter
chain: solana
trading_types: [router]
networks: [devnet, mainnet-beta]
```

**Features**:
- Best route finding across Solana DEXs
- Minimal slippage for large trades
- Support for all SPL tokens

#### 0x Protocol (Ethereum)
```yaml
# Configuration
connector: 0x
chain: ethereum
trading_types: [router]
networks: [mainnet, arbitrum, polygon, bsc]
```

**Features**:
- Aggregates liquidity from multiple sources
- Gas-optimized routing
- MEV protection

### AMM Connectors

#### Uniswap V2 (Ethereum)
```yaml
# Configuration
connector: uniswap
chain: ethereum
trading_types: [amm, clmm, router]
networks: [mainnet, arbitrum, polygon, optimism, base]
```

**Features**:
- Original AMM protocol
- Simple constant product formula
- Wide token support

#### Raydium (Solana)
```yaml
# Configuration
connector: raydium
chain: solana
trading_types: [amm, clmm]
networks: [devnet, mainnet-beta]
```

**Features**:
- High-performance AMM on Solana
- Concentrated liquidity support
- Low transaction costs

### CLMM Connectors

#### Uniswap V3 (Ethereum)
**Features**:
- Concentrated liquidity positions
- Multiple fee tiers (0.05%, 0.3%, 1%)
- Capital efficiency improvements

#### Meteora (Solana)
**Features**:
- Dynamic fee markets
- Automated market making
- Yield optimization

## Token Management

### Token Lists

Gateway maintains standardized token lists for each network:

```json
# /conf/tokens/ethereum/mainnet.json
[
  {
    "symbol": "ETH",
    "name": "Ethereum",
    "address": "0x0000000000000000000000000000000000000000",
    "decimals": 18
  },
  {
    "symbol": "USDC",
    "name": "USD Coin",
    "address": "0xA0b86a33E6C4b2B6B2E1b4E7C3B5D6F7E8C9D0E1F2",
    "decimals": 6
  }
]
```

### Adding Custom Tokens

#### Via Gateway Commands
```bash
gateway token NEWTOKEN update
# Follow prompts to add token information
```

#### Manual Addition
```json
# Add to appropriate token list file
{
  "symbol": "NEWTOKEN",
  "name": "New Token Name",
  "address": "0x...",
  "decimals": 18
}
```

### Token Address Handling

Gateway endpoints accept both symbols and addresses:
```bash
# Using symbol
gateway swap uniswap/router quote ETH USDC 1.0 BUY

# Using address
gateway swap uniswap/router quote 0x0000...0000 0xA0b8...E1F2 1.0 BUY
```

## Testing and Development

### Swagger API Documentation

When running in development mode, Gateway provides interactive API documentation:
- **URL**: http://localhost:15888/docs
- **Features**: Test endpoints directly, view schemas, see examples

### Testing with Postman

Official Hummingbot Postman workspace: https://www.postman.com/hummingbot

**Collections Available**:
- Gateway API endpoints
- Chain-specific operations
- Connector-specific calls
- Authentication examples

### Curl Testing

Gateway includes test scripts in `/test-helpers/curl/`:

```bash
# Install prerequisites
sudo apt install curl gettext-base

# Set environment variables
export GATEWAY_HOST=localhost
export GATEWAY_PORT=15888
export GATEWAY_PASSPHRASE=admin

# Run tests
./test-helpers/curl/curl.sh
```

### Unit Testing

For connector developers:
```bash
# Run all unit tests
pnpm test:unit

# Run tests for specific connector
pnpm test:unit -- --testPathPattern=uniswap

# Run with coverage
pnpm test:unit -- --coverage
```

## Performance Optimization

### Node Provider Selection

#### Criteria for Selection
- **Latency**: Geographic proximity to your deployment
- **Reliability**: Uptime and stability track record
- **Rate Limits**: Sufficient requests per second for your needs
- **Features**: Support for WebSocket, archive data, etc.

#### Monitoring Node Performance
```bash
# Check current node status
gateway ping ethereum

# Monitor response times
curl -w "@curl-format.txt" -s -o /dev/null http://localhost:15888/chains/ethereum/status
```

### Gas Optimization

#### Ethereum Gas Settings
```yaml
# /conf/chains/ethereum/mainnet.yml
minGasPrice: 1.0      # Minimum gas price (gwei)
gasLimit: 200000      # Default gas limit
gasPriceLevel: fast   # slow, standard, fast, fastest
```

#### Solana Fee Settings
```yaml
# /conf/chains/solana/mainnet-beta.yml
maxFee: 0.01          # Maximum transaction fee (SOL)
priorityFee: 0.00001  # Priority fee for faster confirmation
```

### Connection Optimization

#### WebSocket Configuration
- **Heartbeat Intervals**: Configure appropriate ping/pong intervals
- **Reconnection Logic**: Implement exponential backoff for reconnections
- **Connection Pooling**: Reuse connections where possible

#### API Rate Limiting
- **Request Batching**: Combine multiple requests where possible
- **Caching**: Cache frequently requested data
- **Throttling**: Implement client-side rate limiting

## Troubleshooting

### Common Issues

#### Gateway Connection Failed
```bash
# Check if Gateway is running
curl http://localhost:15888/

# Check Docker container status
docker ps | grep gateway

# View Gateway logs
docker logs gateway
```

#### Wallet Connection Issues
```bash
# Verify wallet is connected
gateway balance

# Re-add wallet if needed
gateway connect ethereum
```

#### Transaction Failures
```bash
# Check transaction status
gateway ping ethereum

# Verify gas settings
gateway config ethereum-mainnet

# Check wallet balance
gateway balance ethereum
```

#### Token Not Found Errors
```bash
# Add token to token list
gateway token SYMBOL update

# Or use contract address directly
gateway swap uniswap/router quote 0x... 0x... 1.0 BUY
```

### Debugging Tools

#### Log Analysis
```bash
# View Gateway logs
tail -f gateway-files/logs/gateway.log

# Filter for specific connector
grep "uniswap" gateway-files/logs/gateway.log
```

#### Network Debugging
```bash
# Test RPC endpoint directly
curl -X POST https://eth.llamarpc.com \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

## Security Best Practices

### Wallet Security
- **Dedicated Wallets**: Use separate wallets for trading
- **Private Key Storage**: Store encrypted private keys securely
- **Access Control**: Limit access to wallet files
- **Regular Rotation**: Periodically rotate wallet credentials

### Network Security
- **Firewall Configuration**: Restrict access to Gateway ports
- **VPN Usage**: Use VPN for additional privacy
- **SSL/TLS**: Use HTTPS in production environments
- **Access Logging**: Monitor access logs for suspicious activity

### Operational Security
- **Regular Updates**: Keep Gateway and dependencies updated
- **Backup Procedures**: Regular backup of configurations and wallets
- **Monitoring**: Set up alerts for errors and unusual activity
- **Incident Response**: Have procedures for security incidents
