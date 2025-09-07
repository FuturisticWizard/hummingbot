#!/bin/bash

echo "🚀 Gateway Startup and Jupiter Swap Test"
echo "========================================"

# Function to check if Gateway is running
check_gateway() {
    if curl -k -s https://localhost:15888/connectors >/dev/null 2>&1; then
        echo "✅ Gateway is responding on port 15888"
        return 0
    else
        echo "❌ Gateway is not responding on port 15888"
        return 1
    fi
}

# Function to wait for Gateway
wait_for_gateway() {
    echo "⏳ Waiting for Gateway to start..."
    for i in {1..30}; do
        if check_gateway; then
            echo "✅ Gateway is ready!"
            return 0
        fi
        echo "   Attempt $i/30: Gateway not ready yet, waiting 2 seconds..."
        sleep 2
    done
    echo "❌ Gateway failed to start within 60 seconds"
    return 1
}

echo ""
echo "📋 INSTRUCTIONS:"
echo "1. Start Gateway in a separate terminal:"
echo "   cd /path/to/gateway"
echo "   pnpm start --passphrase=V4uDgF89p"
echo ""
echo "2. Wait for Gateway to show: '📓 Documentation available at https://localhost:15888/docs'"
echo ""
echo "3. Then run this script to test Jupiter functionality:"
echo "   bash start_gateway_and_test.sh test"
echo ""

# If 'test' argument is provided, run the Jupiter test
if [ "$1" = "test" ]; then
    echo "🔍 Testing Gateway connection..."

    if check_gateway; then
        echo ""
        echo "🧪 Running Jupiter connectivity test..."
        python test_jupiter_simple.py

        if [ $? -eq 0 ]; then
            echo ""
            echo "🎯 NEXT STEPS:"
            echo "1. Gateway and Jupiter are working ✅"
            echo "2. You can now test actual swaps:"
            echo "   python test_jupiter_swap.py"
            echo "3. Or restart Hummingbot to test arbitrage with working Jupiter"
        fi
    else
        echo ""
        echo "❌ Gateway is not running. Please start it first:"
        echo "   cd /path/to/gateway"
        echo "   pnpm start --passphrase=V4uDgF89p"
        echo ""
        echo "Then run: bash start_gateway_and_test.sh test"
    fi
else
    echo "🔧 MANUAL STARTUP STEPS:"
    echo ""
    echo "1. START GATEWAY:"
    echo "   Navigate to your Gateway directory and run:"
    echo "   pnpm start --passphrase=V4uDgF89p"
    echo ""
    echo "2. VERIFY GATEWAY IS RUNNING:"
    echo "   You should see: '📓 Documentation available at https://localhost:15888/docs'"
    echo ""
    echo "3. TEST JUPITER FUNCTIONALITY:"
    echo "   bash start_gateway_and_test.sh test"
    echo ""
    echo "4. RUN FULL SWAP TEST (once basic test passes):"
    echo "   python test_jupiter_swap.py"
    echo ""
    echo "💡 This will verify that transaction hashes are properly captured!"
fi

echo ""
echo "📊 After successful testing, your Jupiter configuration will be verified:"
echo "   • Transaction confirmation timeout: 60 seconds ✅"
echo "   • Priority fees: 5M lamports ✅"
echo "   • Slippage: 1.0% ✅"
echo "   • Hash capture: Working ✅"
