#!/usr/bin/env python3
"""
Simple Gateway connectivity test
"""

import asyncio
import json
import ssl

import aiohttp


async def test_gateway_basic():
    """Test basic Gateway functionality"""
    print("🔍 Testing Gateway Basic Connectivity")
    print("=" * 40)

    gateway_url = "https://localhost:15888"

    # Create SSL context that ignores certificate verification (for self-signed cert)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    connector = aiohttp.TCPConnector(ssl=ssl_context)

    async with aiohttp.ClientSession(connector=connector) as session:
        # Test 1: Gateway status
        try:
            print("📡 Testing Gateway connection...")
            async with session.get(
                f"{gateway_url}/connectors",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Gateway is responding")

                    # Check available connectors
                    connectors = [conn.get('name', 'unknown') for conn in data.get('connectors', [])]
                    print(f"📋 Available connectors: {connectors}")

                    if 'jupiter' in connectors:
                        print("✅ Jupiter connector is available")
                    else:
                        print("❌ Jupiter connector not found")
                        return False
                else:
                    print(f"❌ Gateway returned status {response.status}")
                    return False
        except Exception as e:
            print(f"❌ Gateway connection failed: {e}")
            return False

        # Test 2: Get wallet info
        try:
            print("\n📝 Testing wallet endpoint...")
            async with session.get(
                f"{gateway_url}/wallet",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Wallet endpoint responding")

                    # Check for Solana wallet
                    solana_wallets = [w for w in data.get('wallets', []) if w.get('chain') == 'solana']
                    if solana_wallets:
                        wallet_address = solana_wallets[0].get('walletAddress')
                        print(f"✅ Solana wallet found: {wallet_address}")
                        return True
                    else:
                        print("❌ No Solana wallet configured")
                        return False
                else:
                    print(f"❌ Wallet endpoint returned status {response.status}")
                    return False
        except Exception as e:
            print(f"❌ Wallet endpoint failed: {e}")
            return False


async def test_jupiter_quote():
    """Test Jupiter quote functionality"""
    print("\n💭 Testing Jupiter Quote")
    print("=" * 25)

    gateway_url = "https://localhost:15888"

    # Token addresses
    WIF_ADDRESS = "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm"
    USDC_ADDRESS = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    connector = aiohttp.TCPConnector(ssl=ssl_context)

    async with aiohttp.ClientSession(connector=connector) as session:
        try:
            payload = {
                "chain": "solana",
                "network": "mainnet-beta",
                "connector": "jupiter",
                "inputMint": WIF_ADDRESS,
                "outputMint": USDC_ADDRESS,
                "amount": "2",  # 2 WIF
                "slippage": "1"
            }

            print(f"📤 Requesting quote: 2 WIF → USDC")

            async with session.post(
                f"{gateway_url}/connectors/jupiter/quote",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                if response.status == 200:
                    data = await response.json()

                    in_amount = float(data.get('inAmount', 0)) / 1_000_000
                    out_amount = float(data.get('outAmount', 0)) / 1_000_000
                    price_impact = data.get('priceImpactPct', 0)

                    print(f"✅ Quote successful:")
                    print(f"   Input: {in_amount:.6f} WIF")
                    print(f"   Output: {out_amount:.6f} USDC")
                    print(f"   Price impact: {price_impact}%")
                    print(f"   Rate: {out_amount / in_amount:.6f} USDC per WIF")

                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ Quote failed with status {response.status}")
                    print(f"   Error: {error_text}")
                    return False

        except Exception as e:
            print(f"❌ Quote request failed: {e}")
            return False


async def main():
    """Run all basic tests"""
    print("🧪 Gateway & Jupiter Basic Test Suite")
    print("=====================================\n")

    # Test Gateway basic functionality
    gateway_ok = await test_gateway_basic()

    if gateway_ok:
        # Test Jupiter quote
        jupiter_ok = await test_jupiter_quote()

        if jupiter_ok:
            print("\n✅ ALL BASIC TESTS PASSED")
            print("💡 Gateway and Jupiter are ready for swap testing")
            print("\n🚀 Next step: Run the full swap test:")
            print("   python test_jupiter_swap.py")
        else:
            print("\n❌ JUPITER QUOTE TEST FAILED")
            print("💡 Check Jupiter connector configuration")
    else:
        print("\n❌ GATEWAY BASIC TEST FAILED")
        print("💡 Ensure Gateway is running and configured properly")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
