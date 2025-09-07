#!/usr/bin/env python3
"""
Simple Jupiter Gateway test with passphrase authentication
"""

import asyncio
import json
import ssl
from datetime import datetime

import aiohttp


async def test_jupiter_gateway():
    """Test Jupiter Gateway with proper authentication"""

    # Gateway configuration
    gateway_url = "https://localhost:15888"
    passphrase = "V4uDgF89p"

    # Token addresses on Solana mainnet
    WIF_TOKEN = "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm"
    USDC_TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

    # Create SSL context for self-signed certificates
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    connector = aiohttp.TCPConnector(ssl=ssl_context)

    # Create session with authentication header
    headers = {'Authorization': f'Bearer {passphrase}'}

    print("🧪 Testing Jupiter Gateway with Authentication")
    print("=" * 50)

    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:

        # Test 1: Check Gateway status
        print("🔍 1. Testing Gateway connectivity...")
        try:
            async with session.get(
                f"{gateway_url}/connectors",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Gateway is responding")

                    # Check for Jupiter connector
                    connectors = [conn.get('name') for conn in data.get('connectors', [])]
                    if 'jupiter' in connectors:
                        print("✅ Jupiter connector available")
                    else:
                        print("❌ Jupiter connector not found")
                        print(f"   Available: {connectors}")
                        return False
                else:
                    print(f"❌ Gateway error: HTTP {response.status}")
                    error_text = await response.text()
                    print(f"   {error_text}")
                    return False

        except Exception as e:
            print(f"❌ Gateway connection failed: {e}")
            return False

        # Test 2: Get wallet info
        print("\n🏦 2. Testing wallet endpoint...")
        try:
            async with session.get(
                f"{gateway_url}/wallet",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Wallet endpoint responding")

                    # Find Solana wallet
                    solana_wallets = [w for w in data.get('wallets', []) if w.get('chain') == 'solana']
                    if solana_wallets:
                        wallet = solana_wallets[0]
                        address = wallet.get('walletAddress')
                        print(f"✅ Solana wallet: {address}")
                    else:
                        print("❌ No Solana wallet configured")
                        return False
                else:
                    print(f"❌ Wallet endpoint error: HTTP {response.status}")
                    return False

        except Exception as e:
            print(f"❌ Wallet endpoint failed: {e}")
            return False

        # Test 3: Test Jupiter quote
        print("\n💰 3. Testing Jupiter quote (2 WIF → USDC)...")
        try:
            quote_payload = {
                "chain": "solana",
                "network": "mainnet-beta",
                "connector": "jupiter",
                "inputMint": WIF_TOKEN,
                "outputMint": USDC_TOKEN,
                "amount": "2",
                "slippage": "1"
            }

            async with session.post(
                f"{gateway_url}/connectors/jupiter/quote",
                json=quote_payload,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                if response.status == 200:
                    data = await response.json()

                    # Parse amounts (convert from lamports/micro units)
                    in_amount = float(data.get('inAmount', 0)) / 1_000_000
                    out_amount = float(data.get('outAmount', 0)) / 1_000_000
                    price_impact = data.get('priceImpactPct', 0)

                    print("✅ Jupiter quote successful:")
                    print(f"   Input: {in_amount:.6f} WIF")
                    print(f"   Output: {out_amount:.6f} USDC")
                    print(f"   Rate: {out_amount / in_amount:.6f} USDC per WIF")
                    print(f"   Price impact: {price_impact}%")

                    return True
                else:
                    print(f"❌ Quote failed: HTTP {response.status}")
                    error_text = await response.text()
                    print(f"   {error_text}")
                    return False

        except Exception as e:
            print(f"❌ Quote request failed: {e}")
            return False


async def test_jupiter_swap_dry_run():
    """Test Jupiter swap preparation (without execution)"""
    print("\n🔄 4. Testing Jupiter swap preparation...")
    print("   (This tests swap payload preparation without executing)")

    gateway_url = "https://localhost:15888"
    passphrase = "V4uDgF89p"

    WIF_TOKEN = "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm"
    USDC_TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    connector = aiohttp.TCPConnector(ssl=ssl_context)
    headers = {'Authorization': f'Bearer {passphrase}'}

    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
        try:
            # First get a quote
            quote_payload = {
                "chain": "solana",
                "network": "mainnet-beta",
                "connector": "jupiter",
                "inputMint": WIF_TOKEN,
                "outputMint": USDC_TOKEN,
                "amount": "2",
                "slippage": "1"
            }

            async with session.post(
                f"{gateway_url}/connectors/jupiter/quote",
                json=quote_payload,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                if response.status == 200:
                    quote_data = await response.json()
                    print("✅ Quote obtained for swap preparation")

                    # Prepare swap payload (same as quote but for execute-swap endpoint)
                    swap_payload = {
                        "chain": "solana",
                        "network": "mainnet-beta",
                        "connector": "jupiter",
                        "inputMint": WIF_TOKEN,
                        "outputMint": USDC_TOKEN,
                        "amount": "2",
                        "slippage": "1",
                        "computeUnitPrice": 1000000,  # High priority
                        "computeUnitLimit": 200000
                    }

                    print("✅ Swap payload prepared:")
                    print(f"   Chain: {swap_payload['chain']}")
                    print(f"   Network: {swap_payload['network']}")
                    print(f"   Input: 2 WIF")
                    print(f"   Output: USDC")
                    print(f"   Slippage: 1%")
                    print(f"   Compute limit: {swap_payload['computeUnitLimit']}")

                    print("\n💡 Swap execution would use endpoint:")
                    print(f"   POST {gateway_url}/connectors/jupiter/execute-swap")
                    print("   With the payload above")

                    return True
                else:
                    print(f"❌ Quote for swap prep failed: HTTP {response.status}")
                    return False

        except Exception as e:
            print(f"❌ Swap preparation failed: {e}")
            return False


def provide_manual_test_instructions():
    """Provide instructions for manual testing"""
    print("\n📋 Manual Testing Instructions")
    print("=" * 35)

    print("""
🚀 TO EXECUTE ACTUAL SWAP TEST:

1. ENSURE SUFFICIENT BALANCE:
   • Check you have at least 2 WIF in your Solana wallet
   • Check you have enough SOL for gas fees (~0.01 SOL)

2. RUN LIVE SWAP TEST:
   python test_jupiter_swap.py

   This will:
   • Execute: 2 WIF → USDC → WIF roundtrip
   • Capture transaction hashes
   • Verify confirmations
   • Show before/after balances

3. MONITOR LOGS DURING TEST:
   Terminal 1: tail -f /mnt/d/Builds/hummingbot/gateway-files/logs/logs_gateway_app.log.$(date +%Y-%m-%d)
   Terminal 2: Watch the test script output

4. EXPECTED RESULTS:
   ✅ Two transaction hashes returned
   ✅ Both swaps confirmed on Solana
   ✅ Small loss due to fees and slippage
   ✅ Proves Gateway → Jupiter → Solana works correctly

⚠️  RISK WARNING:
This test uses real tokens and gas. Start with small amounts.
Transaction fees will be deducted from your wallet.
""")


async def main():
    """Run the Jupiter Gateway test suite"""
    print(f"🧪 Jupiter Gateway Test - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Testing Gateway connectivity and Jupiter integration")
    print()

    # Run basic tests
    success = await test_jupiter_gateway()

    if success:
        # Test swap preparation
        swap_prep_success = await test_jupiter_swap_dry_run()

        if swap_prep_success:
            print("\n🎉 ALL TESTS PASSED!")
            print("✅ Gateway is properly configured")
            print("✅ Authentication is working")
            print("✅ Jupiter connector is functional")
            print("✅ Ready for live swap testing")

            provide_manual_test_instructions()
        else:
            print("\n⚠️  BASIC TESTS PASSED, SWAP PREP FAILED")
    else:
        print("\n❌ BASIC TESTS FAILED")
        print("💡 Check Gateway configuration and restart if needed")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
