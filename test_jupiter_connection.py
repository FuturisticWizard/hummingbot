#!/usr/bin/env python3
"""
Test Jupiter/Gateway connection and transaction confirmation
"""

import asyncio
import json
from datetime import datetime

import aiohttp


async def test_gateway_connection():
    """Test basic Gateway connectivity"""
    print("🔍 Testing Gateway Connection...")

    try:
        async with aiohttp.ClientSession() as session:
            # Test Gateway status
            async with session.get('https://localhost:15888/connectors',
                                   ssl=False,
                                   timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Gateway is running and responding")

                    # Check Jupiter connector
                    jupiter_found = any(conn.get('name') == 'jupiter' for conn in data.get('connectors', []))
                    if jupiter_found:
                        print("✅ Jupiter connector is available")
                    else:
                        print("❌ Jupiter connector not found in available connectors")
                else:
                    print(f"❌ Gateway returned status {response.status}")

    except aiohttp.ClientConnectorError:
        print("❌ Cannot connect to Gateway - is it running on port 15888?")
    except asyncio.TimeoutError:
        print("❌ Gateway connection timed out")
    except Exception as e:
        print(f"❌ Gateway connection error: {e}")


async def test_jupiter_configuration():
    """Test Jupiter connector configuration"""
    print("\n🔧 Testing Jupiter Configuration...")

    try:
        # Check if configuration files exist and are readable
        config_path = "/mnt/d/Builds/hummingbot/gateway-files/conf/connectors/jupiter.yml"
        with open(config_path, 'r') as f:
            content = f.read()

        print("✅ Jupiter configuration file is readable")

        # Check for key configuration values
        if "slippagePct:" in content:
            print("✅ Slippage configuration found")
        if "priorityLevel:" in content:
            print("✅ Priority level configuration found")
        if "maxLamports:" in content:
            print("✅ Max lamports configuration found")

        # Check Solana chain configuration
        solana_config_path = "/mnt/d/Builds/hummingbot/gateway-files/conf/chains/solana/mainnet-beta.yml"
        with open(solana_config_path, 'r') as f:
            solana_content = f.read()

        print("✅ Solana configuration file is readable")

        if "confirmRetryCount:" in solana_content:
            # Extract the retry count value
            for line in solana_content.split('\n'):
                if 'confirmRetryCount:' in line:
                    retry_count = line.split(':')[1].strip()
                    print(f"✅ Confirmation retry count: {retry_count}")
                    break

        if "confirmRetryInterval:" in solana_content:
            # Extract the retry interval value
            for line in solana_content.split('\n'):
                if 'confirmRetryInterval:' in line:
                    retry_interval = line.split(':')[1].strip()
                    print(f"✅ Confirmation retry interval: {retry_interval}s")
                    break

    except FileNotFoundError as e:
        print(f"❌ Configuration file not found: {e}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")


async def check_recent_failed_orders():
    """Check recent failed orders in logs"""
    print("\n📋 Checking Recent Failed Orders...")

    try:
        log_path = "/mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log"

        with open(log_path, 'r') as f:
            lines = f.readlines()

        # Look for recent MarketOrderFailureEvent entries
        recent_failures = []
        for line in reversed(lines[-1000:]):  # Check last 1000 lines
            if "MarketOrderFailureEvent" in line and "jupiter/router" in line:
                recent_failures.append(line.strip())

        if recent_failures:
            print(f"⚠️  Found {len(recent_failures)} recent Jupiter order failures:")
            for failure in recent_failures[:3]:  # Show last 3
                # Extract timestamp
                timestamp = failure.split(' - ')[0]
                print(f"   • {timestamp}")
        else:
            print("✅ No recent Jupiter order failures found")

        # Look for successful Jupiter transactions
        recent_successes = []
        for line in reversed(lines[-1000:]):
            if ("Sell order completed" in line or "Buy order completed" in line) and "jupiter" in line:
                recent_successes.append(line.strip())

        if recent_successes:
            print(f"✅ Found {len(recent_successes)} recent Jupiter order successes")
        else:
            print("⚠️  No recent successful Jupiter orders found")

    except FileNotFoundError:
        print("❌ Log file not found")
    except Exception as e:
        print(f"❌ Error checking logs: {e}")


def print_recommendations():
    """Print troubleshooting recommendations"""
    print("\n💡 Troubleshooting Recommendations:")
    print("""
1. **Gateway Restart Required**:
   After configuration changes, restart Gateway for changes to take effect:
   • Stop Hummingbot: `stop`
   • Restart Gateway service
   • Start Hummingbot: `start`

2. **Configuration Changes Made**:
   • Increased transaction confirmation timeout: 5s → 60s
   • Increased priority fee budget: 2M → 5M lamports
   • Reduced slippage: 2.0% → 1.0%

3. **Monitor Next Arbitrage**:
   • Watch logs for "Polling for order status updates" messages
   • Transaction hashes should now appear instead of empty array: []
   • Successful transactions should complete within 60 seconds

4. **If Issues Persist**:
   • Check Solana network status: https://status.solana.com
   • Verify wallet has sufficient SOL for gas fees
   • Consider using Jupiter API key for better rate limits

5. **Success Indicators**:
   • "Buy/Sell order completed on jupiter/router: <order_id>"
   • "txHash: <solana_transaction_hash>"
   • Profit tracker should record successful arbitrage pairs
""")


async def main():
    """Run all tests"""
    print("🧪 Jupiter/Gateway Connection Test")
    print("=" * 50)

    await test_gateway_connection()
    await test_jupiter_configuration()
    await check_recent_failed_orders()

    print_recommendations()

    print(f"\n✅ Test completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    asyncio.run(main())
