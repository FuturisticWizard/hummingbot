#!/bin/bash
# Manual Jupiter Transaction Hash Checker

echo "🔧 Manual Jupiter Transaction Hash Checker"
echo "=========================================="

echo ""
echo "🔍 1. Checking recent transaction hash patterns in Hummingbot logs..."

# Check for empty transaction hash arrays (the problem)
echo "❌ Empty transaction hash arrays (the problem):"
grep -n "Transaction hashes: \[\]" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | tail -5

echo ""
echo "✅ Non-empty transaction hash arrays (what we want to see):"
grep -n "Transaction hashes: \[" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | grep -v "\[\]" | tail -5

echo ""
echo "🔍 2. Recent Jupiter order activity:"

# Recent arbitrage opportunities
echo "📈 Recent arbitrage opportunities found:"
grep -n "Found arbitrage opportunity.*jupiter" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | tail -3

# Recent Jupiter order placements
echo ""
echo "📋 Recent Jupiter order placements:"
grep -n "Placing.*order.*jupiter" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | tail -3

# Recent Jupiter failures
echo ""
echo "❌ Recent Jupiter order failures:"
grep -n "Order.*failed.*jupiter\|execute-swap failed" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | tail -3

# Recent Jupiter successes
echo ""
echo "✅ Recent Jupiter order completions:"
grep -n "order completed.*jupiter\|txHash:" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | tail -3

echo ""
echo "🔍 3. Current configuration status:"

# Check confirmation settings
echo "⚙️  Current Solana confirmation settings:"
echo "   Retry Count: $(grep 'confirmRetryCount:' /mnt/d/Builds/hummingbot/gateway-files/conf/chains/solana/mainnet-beta.yml)"
echo "   Retry Interval: $(grep 'confirmRetryInterval:' /mnt/d/Builds/hummingbot/gateway-files/conf/chains/solana/mainnet-beta.yml)"

# Check Jupiter settings
echo ""
echo "⚙️  Current Jupiter settings:"
echo "   Slippage: $(grep 'slippagePct:' /mnt/d/Builds/hummingbot/gateway-files/conf/connectors/jupiter.yml)"
echo "   Max Lamports: $(grep 'maxLamports:' /mnt/d/Builds/hummingbot/gateway-files/conf/connectors/jupiter.yml)"

echo ""
echo "📊 4. Summary Analysis:"

# Count recent empty vs non-empty transaction hashes
empty_count=$(grep -c "Transaction hashes: \[\]" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log)
filled_count=$(grep "Transaction hashes: \[" /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | grep -v "\[\]" | wc -l)

echo "   Total empty transaction hash arrays: $empty_count"
echo "   Total non-empty transaction hash arrays: $filled_count"

if [ $empty_count -gt 0 ] && [ $filled_count -eq 0 ]; then
    echo "   🚨 ISSUE: Only empty transaction hashes found - configuration fix needed"
elif [ $filled_count -gt 0 ]; then
    echo "   ✅ GOOD: Non-empty transaction hashes found - fix appears to be working"
else
    echo "   ℹ️  No transaction polling found - wait for next arbitrage opportunity"
fi

echo ""
echo "🧪 5. Live monitoring commands (run in separate terminals):"
echo ""
echo "Monitor Hummingbot arbitrage logs:"
echo "tail -f /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | grep -E '(Found arbitrage|Placing.*order|Transaction hashes|txHash|Order.*completed)'"
echo ""
echo "Monitor Gateway logs:"
echo "tail -f /mnt/d/Builds/hummingbot/gateway-files/logs/logs_gateway_app.log.$(date +%Y-%m-%d)"
echo ""
echo "Watch for specific success pattern:"
echo "tail -f /mnt/d/Builds/hummingbot/logs/logs_conf_amm_arb_1.log | grep 'Transaction hashes:'"

echo ""
echo "✅ Manual check completed at $(date)"
echo ""
echo "💡 What to look for after restart:"
echo "   BEFORE fix: 'Transaction hashes: []'"
echo "   AFTER fix:  'Transaction hashes: [4a8b3c9d...]'"
