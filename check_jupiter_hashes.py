#!/usr/bin/env python3
"""
Manual Jupiter transaction hash checker for Hummingbot
"""

import asyncio
import json
import time
from datetime import datetime, timedelta

import aiohttp


async def test_gateway_jupiter_quote():
    """Test Jupiter quote API through Gateway"""
    print("🔍 Testing Jupiter Quote API...")

    quote_payload = {
        "chain": "solana",
        "network": "mainnet-beta",
        "connector": "jupiter",
        "inputMint": "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",  # WIF
        "outputMint": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
        "amount": "10",
        "slippage": "1"
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'https://localhost:15888/connectors/jupiter/quote',
                json=quote_payload,
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Jupiter quote API working")
                    print(f"   Expected output: {data.get('outAmount', 'N/A')} USDC")
                    print(f"   Route found: {'✅' if data.get('routePlan') else '❌'}")
                    return True
                else:
                    print(f"❌ Quote API failed with status {response.status}")
                    text = await response.text()
                    print(f"   Error: {text}")
                    return False

    except Exception as e:
        print(f"❌ Quote API error: {e}")
        return False


async def monitor_gateway_logs():
    """Monitor Gateway logs in real-time for Jupiter transactions"""
    print("\n📡 Monitoring Gateway logs for Jupiter transactions...")
    print("   (This will show real-time logs when trades execute)")

    log_file = "/mnt/d/Builds/hummingbot/gateway-files/logs/logs_gateway_app.log.2025-09-07"

    try:
        # Get current file size to start monitoring from the end
        with open(log_file, 'r') as f:
            f.seek(0, 2)  # Go to end of file
            current_pos = f.tell()

        print(f"✅ Monitoring Gateway logs from position {current_pos}")
        print("   🔍 Looking for Jupiter swap attempts, transaction hashes, and confirmations...")
        print("   ⏱️  Monitoring for 30 seconds...")

        start_time = time.time()
        last_pos = current_pos

        while time.time() - start_time < 30:  # Monitor for 30 seconds
            try:
                with open(log_file, 'r') as f:
                    f.seek(last_pos)
                    new_lines = f.readlines()

                if new_lines:
                    for line in new_lines:
                        line = line.strip()
                        if any(keyword in line.lower() for keyword in ['jupiter', 'swap', 'transaction', 'hash']):
                            timestamp = datetime.now().strftime('%H:%M:%S')
                            print(f"   [{timestamp}] {line}")

                    last_pos = f.tell()

            except FileNotFoundError:
                print(f"   📝 Gateway log file not found: {log_file}")
                break

            await asyncio.sleep(1)

        print("   ⏰ Monitoring period completed")

    except Exception as e:
        print(f"❌ Error monitoring logs: {e}")


def check_recent_transaction_hashes():
    """Check recent Hummingbot logs for transaction hash patterns"""
    print("\n🔍 Checking Recent Transaction Hashes in Hummingbot Logs...")

    log_file = "/mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log"

    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()

        # Look for transaction-related patterns in the last 2000 lines
        recent_lines = lines[-2000:]

        # Patterns to look for
        patterns = {
            'polling_empty': 'Polling for order status updates.*Transaction hashes: []',
            'polling_with_hashes': 'Polling for order status updates.*Transaction hashes: [^\\[\\]]+',
            'tx_hash_received': 'txHash:',
            'order_completed_jupiter': 'order completed.*jupiter',
            'swap_execution': 'execute-swap',
            'gateway_failed': 'Call to.*execute-swap failed'
        }

        results = {pattern: [] for pattern in patterns}

        for line in recent_lines:
            for pattern_name, pattern_regex in patterns.items():
                import re
                if re.search(pattern_regex, line, re.IGNORECASE):
                    timestamp = line.split(' - ')[0] if ' - ' in line else 'Unknown time'
                    results[pattern_name].append(timestamp)

        # Display results
        print("   📊 Recent Transaction Hash Activity:")

        if results['polling_empty']:
            print(f"   ❌ Empty transaction hashes: {len(results['polling_empty'])} occurrences")
            print(f"      Latest: {results['polling_empty'][-1] if results['polling_empty'] else 'None'}")

        if results['polling_with_hashes']:
            print(f"   ✅ Non-empty transaction hashes: {len(results['polling_with_hashes'])} occurrences")
            print(f"      Latest: {results['polling_with_hashes'][-1] if results['polling_with_hashes'] else 'None'}")

        if results['tx_hash_received']:
            print(f"   ✅ Transaction hashes received: {len(results['tx_hash_received'])} occurrences")
            print(f"      Latest: {results['tx_hash_received'][-1] if results['tx_hash_received'] else 'None'}")

        if results['order_completed_jupiter']:
            print(f"   ✅ Jupiter orders completed: {len(results['order_completed_jupiter'])} occurrences")
            print(f"      Latest: {results['order_completed_jupiter'][-1] if results['order_completed_jupiter'] else 'None'}")

        if results['gateway_failed']:
            print(f"   ❌ Gateway swap failures: {len(results['gateway_failed'])} occurrences")
            print(f"      Latest: {results['gateway_failed'][-1] if results['gateway_failed'] else 'None'}")

        # Summary
        empty_hash_count = len(results['polling_empty'])
        filled_hash_count = len(results['polling_with_hashes'])

        if empty_hash_count > 0 and filled_hash_count == 0:
            print("\n   🚨 ISSUE DETECTED: Only empty transaction hash arrays found")
            print("      This confirms the original problem - transactions timeout before hashes are captured")
        elif filled_hash_count > 0:
            print("\n   ✅ GOOD: Non-empty transaction hashes found")
            print("      Configuration fixes appear to be working")
        else:
            print("\n   ℹ️  No recent transaction polling activity found")
            print("      Wait for next arbitrage opportunity to test")

    except Exception as e:
        print(f"❌ Error checking transaction hashes: {e}")


def provide_manual_testing_instructions():
    """Provide instructions for manual testing"""
    print("\n🧪 Manual Testing Instructions:")
    print("""
1. **Start Real-time Monitoring** (run this in a separate terminal):
   ```bash
   tail -f /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | grep -E "(Found arbitrage|Placing.*order|Polling.*Transaction|txHash|Order.*completed)"
   ```

2. **Monitor Gateway Logs** (another terminal):
   ```bash
   tail -f /mnt/d/Builds/hummingbot/gateway-files/logs/logs_gateway_app.log.$(date +%Y-%m-%d) | grep -i jupiter
   ```

3. **In Hummingbot Console**, watch for these success indicators:
   • "Found arbitrage opportunity!"
   • "Placing BUY/SELL order for X.X WIF at jupiter/router"
   • "Polling for order status updates of 1 orders. Transaction hashes: [XXXXXXX]" (NOT empty [])
   • "Buy/Sell order completed on jupiter/router: <order_id>. txHash: <hash>"

4. **Failure indicators to watch for**:
   • "Polling for order status updates of 1 orders. Transaction hashes: []" (empty array)
   • "Call to https://localhost:15888/connectors/jupiter/router/execute-swap failed"
   • "Order <id> seems to have failed in this arbitrage opportunity"

5. **Test with small amounts first**:
   • Set order_amount to 1.0 WIF for initial testing
   • Once you see successful hash capture, increase back to 10.0 WIF

6. **Verify on-chain** (if you get a transaction hash):
   • Copy the txHash from logs
   • Check on Solana Explorer: https://explorer.solana.com/tx/<hash>
   • Confirm the swap actually executed even if Hummingbot marked it as "failed"
""")


async def main():
    """Run all manual checks"""
    print("🔧 Manual Jupiter Transaction Hash Checker")
    print("=" * 60)

    # Test Gateway connectivity and Jupiter API
    await test_gateway_jupiter_quote()

    # Check historical transaction hash patterns
    check_recent_transaction_hashes()

    # Provide testing instructions
    provide_manual_testing_instructions()

    # Offer real-time monitoring
    print("\n🔍 Real-time Monitoring Option:")
    response = input("Would you like to monitor Gateway logs in real-time for 30 seconds? (y/n): ").lower()

    if response == 'y':
        await monitor_gateway_logs()

    print(f"\n✅ Manual check completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n💡 Next steps:")
    print("   1. Restart Gateway if you haven't already")
    print("   2. Start Hummingbot arbitrage strategy")
    print("   3. Wait for next arbitrage opportunity")
    print("   4. Watch logs for 'Transaction hashes: [hash]' instead of 'Transaction hashes: []'")


if __name__ == "__main__":
    asyncio.run(main())
