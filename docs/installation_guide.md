# Hummingbot Installation Guide

## Installation Methods Overview

Hummingbot offers three primary installation methods, each suited for different use cases:

| Method | Best For | Pros | Cons |
|--------|----------|------|------|
| **Dashboard** | Beginners, Multi-bot management | GUI interface, Easy deployment | Requires more resources |
| **Docker** | Most users, Production | Containerized, Simple setup | No code modification |
| **Source** | Developers, Customization | Full control, Latest features | Complex setup, Manual maintenance |

## Method 1: Dashboard Installation (Recommended for Beginners)

### Prerequisites
- Docker Desktop installed
- 4GB+ RAM recommended
- Internet connection

### Installation Steps

```bash
# Clone the Deploy repository
git clone https://github.com/hummingbot/deploy.git
cd deploy

# Run setup script
bash setup.sh
```

### What the Setup Script Does
- Pulls Docker images for Dashboard, Backend-API, and Hummingbot Broker
- Creates necessary containers
- Configures networking between services
- Sets up default authentication (admin/abc)

### Accessing Dashboard
- **URL**: http://localhost:8501
- **Default Credentials**: admin / abc
- **Change Credentials**: Edit `credentials.yml` in deploy folder

### Dashboard Features
- **Configuration Management**: Create and manage strategy configs via GUI
- **Multi-Bot Deployment**: Launch multiple bot instances
- **Performance Monitoring**: View PNL, volume, and other metrics
- **Log Management**: Access both error and general logs
- **Backtesting**: Test strategies with historical data

## Method 2: Docker Installation (Recommended for Most Users)

### Prerequisites by Platform

#### macOS
```bash
# Install Docker Desktop from official website
# https://docs.docker.com/desktop/mac/install/
```

#### Linux (Desktop)
```bash
# Install Docker Desktop from official website
# https://docs.docker.com/desktop/linux/install/
```

#### Linux (Headless Servers)
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER
# Log out and log back in for changes to take effect
```

#### Windows
```bash
# Prerequisites:
# 1. Install Docker Desktop
# 2. Enable WSL2
# 3. Install Ubuntu distribution
# 4. Always run commands in Ubuntu Terminal
```

### Standalone Hummingbot Installation

```bash
# Clone Hummingbot repository
git clone https://github.com/hummingbot/hummingbot.git
cd hummingbot

# Start Hummingbot container
docker compose up -d

# Attach to running container
docker attach hummingbot
```

### Docker Compose Configuration

The `docker-compose.yml` file contains:

```yaml
version: '3.7'
services:
  hummingbot:
    container_name: hummingbot
    image: hummingbot/hummingbot:latest
    volumes:
      - "./hummingbot-files/conf:/home/hummingbot/conf"
      - "./hummingbot-files/logs:/home/hummingbot/logs"
      - "./hummingbot-files/data:/home/hummingbot/data"
    stdin_open: true
    tty: true
```

### Version Management

#### Development Version
Edit `docker-compose.yml`:
```yaml
image: hummingbot/hummingbot:development
```

#### Specific Version
```yaml
image: hummingbot/hummingbot:version-2.2.0
```

### Adding Gateway for DEX Trading

If you need to trade on decentralized exchanges, Gateway must be installed:

```yaml
# Add to docker-compose.yml
gateway:
  container_name: gateway
  image: hummingbot/gateway:latest
  ports:
    - "15888:15888"
  volumes:
    - "./gateway-files/conf:/home/gateway/conf"
    - "./gateway-files/logs:/home/gateway/logs"
  environment:
    - DEV=true
```

## Method 3: Source Installation (For Developers)

### Prerequisites
- Python 3.11 or higher
- Node.js 20+ (for Gateway)
- Git
- Build tools for your platform

### Python Environment Setup

#### Using Conda (Recommended)
```bash
# Install Miniconda/Anaconda
# Download from: https://docs.conda.io/en/latest/miniconda.html

# Clone repository
git clone https://github.com/hummingbot/hummingbot.git
cd hummingbot

# Create and activate environment
conda env create -f environment.yml
conda activate hummingbot

# Install dependencies
pip install -e .
```

#### Using Virtual Environment
```bash
python3 -m venv hummingbot-env
source hummingbot-env/bin/activate  # Linux/Mac
# or
hummingbot-env\Scripts\activate  # Windows

pip install -r requirements.txt
pip install -e .
```

### Compilation
```bash
# Compile Cython files
./compile

# Run Hummingbot
python bin/hummingbot.py
```

### Gateway Source Installation

```bash
# Clone Gateway repository
git clone https://github.com/hummingbot/gateway.git
cd gateway

# Install Node.js dependencies using pnpm
npm install -g pnpm
pnpm install

# Run setup script
bash gateway-setup.sh

# Start Gateway
yarn start
```

## Post-Installation Setup

### Initial Configuration
1. **Security Setup**: Set strong passwords for encrypted files
2. **API Keys**: Configure exchange API credentials
3. **Network Settings**: Configure RPC endpoints for DEX trading
4. **Wallet Setup**: Import or create trading wallets

### Essential Commands
```bash
# Check status
status

# Create configuration
create --script [script_name]

# Start trading
start --script [script_name] --conf [config_file]

# Stop trading
stop

# Exit application
exit
```

### Docker Management Commands

```bash
# Update to latest version
docker compose pull
docker compose up -d

# View logs
docker logs hummingbot

# Attach to running container
docker attach hummingbot

# Detach without stopping (Ctrl+P, Ctrl+Q)

# List containers
docker ps

# Stop containers
docker compose down
```

### Running Multiple Instances

#### Docker Method
```bash
# Copy and modify docker-compose.yml for each instance
# Change container names and port mappings
docker compose -f docker-compose-bot1.yml up -d
docker compose -f docker-compose-bot2.yml up -d
```

#### Source Method with Screen
```bash
# Install screen
sudo apt install screen

# Create named sessions
screen -S bot1
python bin/hummingbot.py
# Detach: Ctrl+A, Ctrl+D

screen -S bot2
python bin/hummingbot.py

# List sessions
screen -ls

# Reattach to session
screen -r bot1
```

## Troubleshooting Installation

### Common Issues

#### Docker Permission Errors
```bash
# Add user to docker group
sudo usermod -aG docker $USER
# Or fix socket permissions
sudo chmod 666 /var/run/docker.sock
```

#### Memory Issues (Installation Killed)
- Increase system RAM to 4GB minimum
- Add swap file if hardware upgrade not possible

#### Missing Dependencies
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install -y build-essential

# macOS (install Xcode command line tools)
xcode-select --install
```

#### Environment Issues
```bash
# Reset conda environment
conda deactivate
conda env remove -n hummingbot
conda env create -f environment.yml
```

### Verification Steps

1. **Hummingbot Client**: Should show welcome screen
2. **Gateway Connection**: Look for "GATEWAY: 🟢 ONLINE" in upper right
3. **Exchange Connectivity**: Test with `ping` command
4. **Basic Functionality**: Try `help` and `status` commands

## Security Considerations

### API Key Management
- Use dedicated trading accounts with limited permissions
- Never share API keys in configuration files
- Regularly rotate API credentials
- Use IP whitelisting when possible

### Wallet Security
- Use dedicated wallets for trading
- Keep private keys secure and backed up
- Consider hardware wallets for large amounts
- Test with small amounts first

### Network Security
- Use VPS with proper firewall configuration
- Consider VPN for additional privacy
- Monitor for unusual network activity
- Keep systems updated with security patches

## Performance Optimization

### Hardware Recommendations
- **CPU**: Multi-core processor for multiple strategies
- **RAM**: 8GB+ for Dashboard, 4GB+ for Docker/Source
- **Storage**: SSD for faster I/O operations
- **Network**: Stable, low-latency internet connection

### Configuration Tuning
- **Tick Interval**: Adjust based on strategy requirements
- **Log Levels**: Reduce verbosity in production
- **Database**: Use appropriate database backend for historical data
- **Caching**: Enable order book caching for better performance
