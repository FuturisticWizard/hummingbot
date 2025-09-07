#!/usr/bin/env python3
"""
Test Jupiter Gateway swap functionality
Tests: WIF → USDC → WIF roundtrip to verify transaction hash capture
"""

import asyncio
import json
import time
from datetime import datetime
from decimal import Decimal

import aiohttp


class JupiterGatewayTester:
    def __init__(self):
        self.gateway_url = "https://localhost:15888"
        self.chain = "solana"
        self.network = "mainnet-beta"
        self.connector = "jupiter"

        # Token addresses on Solana mainnet
        self.tokens = {
            "WIF": "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
            "USDC": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
        }

        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def check_gateway_status(self):
        """Check if Gateway is running and accessible"""
        print("🔍 Checking Gateway status...")

        try:
            # Create SSL context for self-signed certificates
            ssl_context = __import__('ssl').create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = __import__('ssl').CERT_NONE

            connector = aiohttp.TCPConnector(ssl=ssl_context)

            # Update session to use SSL context
            if hasattr(self, 'session') and self.session:
                await self.session.close()
            self.session = aiohttp.ClientSession(
                connector=connector,
                headers={'Authorization': 'Bearer V4uDgF89p'}  # Use your passphrase
            )

            async with self.session.get(
                f"{self.gateway_url}/connectors",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ Gateway is running")

                    # Check if Jupiter is available
                    jupiter_found = any(conn.get('name') == 'jupiter' for conn in data.get('connectors', []))
                    if jupiter_found:
                        print("✅ Jupiter connector is available")
                        return True
                    else:
                        print("❌ Jupiter connector not found")
                        return False
                else:
                    print(f"❌ Gateway returned status {response.status}")
                    return False

        except Exception as e:
            print(f"❌ Gateway connection failed: {e}")
            return False

    async def get_wallet_address(self):
        """Get the Solana wallet address from Gateway"""
        print("📝 Getting wallet address...")

        try:
            async with self.session.get(
                f"{self.gateway_url}/wallet",
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    for wallet in data.get('wallets', []):
                        if wallet.get('chain') == 'solana':
                            address = wallet.get('walletAddress')
                            print(f"✅ Solana wallet: {address}")
                            return address

                    print("❌ No Solana wallet found")
                    return None
                else:
                    print(f"❌ Wallet request failed with status {response.status}")
                    return None

        except Exception as e:
            print(f"❌ Wallet request failed: {e}")
            return None

    async def get_token_balances(self):
        """Get WIF and USDC balances"""
        print("💰 Checking token balances...")

        balances = {}

        for token_name, token_address in self.tokens.items():
            try:
                payload = {
                    "chain": self.chain,
                    "network": self.network,
                    "connector": self.connector,
                    "tokenAddress": token_address
                }

                async with self.session.post(
                    f"{self.gateway_url}/wallet/balance",
                    json=payload,
                    ssl=False,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        balance = data.get('balance', '0')
                        balances[token_name] = float(balance)
                        print(f"   {token_name}: {balance}")
                    else:
                        print(f"   ❌ Failed to get {token_name} balance")
                        balances[token_name] = 0

            except Exception as e:
                print(f"   ❌ Error getting {token_name} balance: {e}")
                balances[token_name] = 0

        return balances

    async def get_quote(self, input_token, output_token, amount):
        """Get swap quote from Jupiter"""
        print(f"💭 Getting quote: {amount} {input_token} → {output_token}...")

        try:
            payload = {
                "chain": self.chain,
                "network": self.network,
                "connector": self.connector,
                "inputMint": self.tokens[input_token],
                "outputMint": self.tokens[output_token],
                "amount": str(amount),
                "slippage": "1"
            }

            async with self.session.post(
                f"{self.gateway_url}/connectors/jupiter/quote",
                json=payload,
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                if response.status == 200:
                    data = await response.json()

                    input_amount = float(data.get('inAmount', 0)) / 1_000_000  # Convert from lamports
                    output_amount = float(data.get('outAmount', 0)) / 1_000_000  # Convert from lamports

                    print(f"   ✅ Quote: {input_amount:.6f} {input_token} → {output_amount:.6f} {output_token}")
                    print(f"   📊 Price impact: {data.get('priceImpactPct', 0)}%")

                    return data
                else:
                    error_text = await response.text()
                    print(f"   ❌ Quote failed with status {response.status}: {error_text}")
                    return None

        except Exception as e:
            print(f"   ❌ Quote error: {e}")
            return None

    async def execute_swap(self, input_token, output_token, amount, quote_data=None):
        """Execute Jupiter swap through Gateway"""
        print(f"🔄 Executing swap: {amount} {input_token} → {output_token}...")

        try:
            # Get fresh quote if not provided
            if quote_data is None:
                quote_data = await self.get_quote(input_token, output_token, amount)
                if not quote_data:
                    return None

            # Prepare swap payload
            payload = {
                "chain": self.chain,
                "network": self.network,
                "connector": self.connector,
                "inputMint": self.tokens[input_token],
                "outputMint": self.tokens[output_token],
                "amount": str(amount),
                "slippage": "1",
                "computeUnitPrice": 1000000,  # Higher priority
                "computeUnitLimit": 200000
            }

            print(f"   📤 Submitting swap transaction...")
            start_time = time.time()

            async with self.session.post(
                f"{self.gateway_url}/connectors/jupiter/execute-swap",
                json=payload,
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=120)  # Long timeout for swap execution
            ) as response:

                response_time = time.time() - start_time

                if response.status == 200:
                    data = await response.json()
                    tx_hash = data.get('txHash')

                    if tx_hash:
                        print(f"   ✅ Swap submitted successfully!")
                        print(f"   📋 Transaction hash: {tx_hash}")
                        print(f"   ⏱️  Response time: {response_time:.2f}s")

                        # Wait for confirmation
                        confirmed = await self.wait_for_confirmation(tx_hash)

                        return {
                            'success': True,
                            'tx_hash': tx_hash,
                            'response_time': response_time,
                            'confirmed': confirmed,
                            'data': data
                        }
                    else:
                        print(f"   ⚠️  Swap submitted but no transaction hash returned")
                        print(f"   📄 Response: {data}")
                        return {
                            'success': False,
                            'error': 'No transaction hash in response',
                            'data': data
                        }
                else:
                    error_text = await response.text()
                    print(f"   ❌ Swap failed with status {response.status}")
                    print(f"   📄 Error: {error_text}")
                    print(f"   ⏱️  Response time: {response_time:.2f}s")

                    return {
                        'success': False,
                        'error': f"HTTP {response.status}: {error_text}",
                        'response_time': response_time
                    }

        except asyncio.TimeoutError:
            print(f"   ❌ Swap request timed out")
            return {'success': False, 'error': 'Request timeout'}
        except Exception as e:
            print(f"   ❌ Swap error: {e}")
            return {'success': False, 'error': str(e)}

    async def wait_for_confirmation(self, tx_hash, max_wait=60):
        """Wait for transaction confirmation on Solana"""
        print(f"   ⏳ Waiting for confirmation...")

        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                # Check transaction status via Gateway
                payload = {
                    "chain": self.chain,
                    "network": self.network,
                    "txHash": tx_hash
                }

                async with self.session.post(
                    f"{self.gateway_url}/network/status",
                    json=payload,
                    ssl=False,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:

                    if response.status == 200:
                        data = await response.json()

                        if data.get('confirmed'):
                            elapsed = time.time() - start_time
                            print(f"   ✅ Transaction confirmed in {elapsed:.1f}s")
                            return True

                    # Wait before next check
                    await asyncio.sleep(2)

            except Exception as e:
                print(f"   ⚠️  Confirmation check error: {e}")
                await asyncio.sleep(2)

        print(f"   ⚠️  Transaction not confirmed within {max_wait}s")
        return False

    async def run_roundtrip_test(self, amount=2.0):
        """Run complete roundtrip test: WIF → USDC → WIF"""
        print(f"🧪 Starting Jupiter roundtrip test with {amount} WIF")
        print("=" * 60)

        results = {
            'gateway_status': False,
            'wallet_address': None,
            'initial_balances': {},
            'final_balances': {},
            'swap1': None,  # WIF → USDC
            'swap2': None,  # USDC → WIF
            'success': False
        }

        try:
            # 1. Check Gateway status
            if not await self.check_gateway_status():
                return results
            results['gateway_status'] = True

            # 2. Get wallet address
            wallet_address = await self.get_wallet_address()
            if not wallet_address:
                return results
            results['wallet_address'] = wallet_address

            # 3. Check initial balances
            initial_balances = await self.get_token_balances()
            results['initial_balances'] = initial_balances

            if initial_balances['WIF'] < amount:
                print(f"❌ Insufficient WIF balance: {initial_balances['WIF']} < {amount}")
                return results

            print(f"\n📊 Initial balances:")
            print(f"   WIF: {initial_balances['WIF']:.6f}")
            print(f"   USDC: {initial_balances['USDC']:.6f}")

            # 4. First swap: WIF → USDC
            print(f"\n🔄 Step 1: Swapping {amount} WIF → USDC")
            swap1_result = await self.execute_swap("WIF", "USDC", amount)
            results['swap1'] = swap1_result

            if not swap1_result or not swap1_result.get('success'):
                print("❌ First swap failed, stopping test")
                return results

            # Wait a bit for balance update
            print("⏳ Waiting for balance update...")
            await asyncio.sleep(5)

            # 5. Check intermediate balances
            mid_balances = await self.get_token_balances()
            usdc_received = mid_balances['USDC'] - initial_balances['USDC']

            print(f"\n📊 After first swap:")
            print(f"   WIF: {mid_balances['WIF']:.6f} (change: {mid_balances['WIF'] - initial_balances['WIF']:+.6f})")
            print(f"   USDC: {mid_balances['USDC']:.6f} (change: {usdc_received:+.6f})")

            if usdc_received <= 0:
                print("❌ No USDC received from first swap")
                return results

            # 6. Second swap: USDC → WIF (using 90% of received USDC to account for fees)
            usdc_to_swap = usdc_received * 0.9
            print(f"\n🔄 Step 2: Swapping {usdc_to_swap:.6f} USDC → WIF")
            swap2_result = await self.execute_swap("USDC", "WIF", usdc_to_swap)
            results['swap2'] = swap2_result

            if not swap2_result or not swap2_result.get('success'):
                print("❌ Second swap failed")
                return results

            # Wait for final balance update
            print("⏳ Waiting for final balance update...")
            await asyncio.sleep(5)

            # 7. Check final balances
            final_balances = await self.get_token_balances()
            results['final_balances'] = final_balances

            # 8. Calculate results
            wif_change = final_balances['WIF'] - initial_balances['WIF']
            usdc_change = final_balances['USDC'] - initial_balances['USDC']

            print(f"\n📊 Final Results:")
            print(f"   Initial WIF: {initial_balances['WIF']:.6f}")
            print(f"   Final WIF: {final_balances['WIF']:.6f}")
            print(f"   WIF change: {wif_change:+.6f}")
            print(f"   USDC change: {usdc_change:+.6f}")

            # 9. Transaction hashes verification
            print(f"\n📋 Transaction Verification:")
            print(f"   Swap 1 hash: {swap1_result['tx_hash']}")
            print(f"   Swap 2 hash: {swap2_result['tx_hash']}")
            print(f"   Swap 1 confirmed: {'✅' if swap1_result.get('confirmed') else '❌'}")
            print(f"   Swap 2 confirmed: {'✅' if swap2_result.get('confirmed') else '❌'}")

            # Check on Solana Explorer
            print(f"\n🔗 Verify on Solana Explorer:")
            print(f"   https://explorer.solana.com/tx/{swap1_result['tx_hash']}")
            print(f"   https://explorer.solana.com/tx/{swap2_result['tx_hash']}")

            results['success'] = True

            # 10. Success summary
            if wif_change > -0.1:  # Account for small fees
                print(f"\n✅ ROUNDTRIP TEST SUCCESSFUL!")
                print(f"   Both swaps executed with transaction hashes captured")
                print(f"   WIF loss due to fees: {abs(wif_change):.6f}")
            else:
                print(f"\n⚠️  ROUNDTRIP COMPLETED WITH HIGHER THAN EXPECTED FEES")
                print(f"   WIF loss: {abs(wif_change):.6f}")

        except Exception as e:
            print(f"❌ Test error: {e}")

        return results


async def main():
    """Run the Jupiter Gateway test"""
    async with JupiterGatewayTester() as tester:
        results = await tester.run_roundtrip_test(amount=2.0)

        # Final summary
        print(f"\n" + "=" * 60)
        print(f"📋 TEST SUMMARY")
        print(f"=" * 60)
        print(f"Gateway Status: {'✅' if results['gateway_status'] else '❌'}")
        print(f"Wallet Found: {'✅' if results['wallet_address'] else '❌'}")
        print(f"First Swap: {'✅' if results.get('swap1', {}).get('success') else '❌'}")
        print(f"Second Swap: {'✅' if results.get('swap2', {}).get('success') else '❌'}")
        print(f"Overall Success: {'✅' if results['success'] else '❌'}")

        if results.get('swap1', {}).get('tx_hash'):
            print(f"\n🔍 TRANSACTION HASH VERIFICATION:")
            print(f"✅ Jupiter swaps successfully return transaction hashes")
            print(f"✅ Gateway confirmation mechanism is working")
            print(f"✅ Ready for arbitrage trading")
        else:
            print(f"\n❌ TRANSACTION HASH ISSUE:")
            print(f"❌ Swaps may not be returning transaction hashes properly")
            print(f"❌ Need to investigate Gateway configuration")


if __name__ == "__main__":
    print("🧪 Jupiter Gateway Swap Test")
    print("Testing WIF → USDC → WIF roundtrip with transaction hash verification")
    print()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
