# Hummingbot Architecture Guide

## Framework Overview

Hummingbot is a modular, extensible Python framework designed for algorithmic trading and market making. The architecture emphasizes separation of concerns, standardization across different exchanges, and flexibility for custom strategy development.

## Core Architecture Principles

### 1. Modular Design
- **Pluggable Components**: Each component can be developed and maintained independently
- **Standardized Interfaces**: Common APIs across different exchange types
- **Loose Coupling**: Components communicate through well-defined interfaces
- **Extensibility**: Easy to add new exchanges, strategies, and features

### 2. Multi-Layer Architecture
```
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   User Layer    │ │   Dashboard     │ │   External APIs │
│   (CLI/GUI)     │ │   (Web UI)      │ │   (REST/WS)     │
└─────────────────┘ └─────────────────┘ └─────────────────┘
         │                   │                   │
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                        │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │  Strategy   │ │ Controller  │ │   Configuration     │   │
│  │  Framework  │ │  Framework  │ │   Management        │   │
│  └─────────────┘ └─────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
         │                   │                   │
┌─────────────────────────────────────────────────────────────┐
│                    Service Layer                            │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │   Market    │ │  Executor   │ │   Data Provider     │   │
│  │   Maker     │ │  Framework  │ │   Services          │   │
│  └─────────────┘ └─────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
         │                   │                   │
┌─────────────────────────────────────────────────────────────┐
│                    Connector Layer                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │    CLOB     │ │   Gateway   │ │    Blockchain       │   │
│  │  Connectors │ │  Connectors │ │    Integration      │   │
│  └─────────────┘ └─────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
         │                   │                   │
┌─────────────────────────────────────────────────────────────┐
│                  Infrastructure Layer                       │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐   │
│  │   Network   │ │   Storage   │ │    Security         │   │
│  │   Layer     │ │   Layer     │ │    Services         │   │
│  └─────────────┘ └─────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 3. Event-Driven Architecture
- **Clock-based Events**: Regular tick events drive strategy execution
- **Market Data Events**: Real-time order book and trade updates
- **Order Events**: Order status changes and fills
- **Network Events**: Connection status and error handling

## Core Components

### 1. Strategy Framework

#### Strategy Base Classes
```python
# Inheritance hierarchy
StrategyBase (Cython)
└── StrategyPyBase (Python base)
    └── ScriptStrategyBase (Simplified)
        └── StrategyV2Base (Executor-based)
            └── Controllers (Event-driven)
```

#### Strategy Types
- **V1 Strategies**: Legacy template-based strategies
- **V1 Scripts**: Simplified script-based strategies
- **V2 Scripts**: Modern executor-based strategies
- **Controllers**: Modular, event-driven strategy components

#### Key Strategy Components
```python
class StrategyV2Base:
    def __init__(self):
        self.market_data_provider = MarketDataProvider()
        self.executor_handlers = {}
        self.controllers = []

    def on_tick(self):
        """Called every clock tick"""
        pass

    def on_order_filled(self, order_filled_event):
        """Called when order is filled"""
        pass

    def format_status(self) -> str:
        """Display strategy status"""
        pass
```

### 2. Market Data Provider

#### Data Sources
- **Historical Data**: OHLCV candles from exchanges
- **Real-time Data**: Order book snapshots and trade feeds
- **Derived Data**: Technical indicators and calculated metrics

#### Data Processing Pipeline
```python
class MarketDataProvider:
    def __init__(self):
        self.candles_factory = CandlesFactory()
        self.order_book_tracker = OrderBookTracker()
        self.trade_feed = TradeFeed()

    def get_candles(self, connector: str, trading_pair: str,
                   interval: str, max_records: int):
        """Fetch historical candle data"""
        pass

    def get_order_book(self, connector: str, trading_pair: str):
        """Get real-time order book"""
        pass
```

### 3. Executor Framework

#### Executor Types
- **Position Executor**: Manages individual trading positions
- **Arbitrage Executor**: Handles cross-exchange arbitrage
- **Grid Executor**: Manages grid trading strategies
- **DCA Executor**: Dollar-cost averaging implementation

#### Executor Lifecycle
```python
class ExecutorBase:
    def __init__(self, strategy, config):
        self.strategy = strategy
        self.config = config
        self.status = ExecutorStatus.NOT_STARTED

    def start(self):
        """Initialize and start executor"""
        self.status = ExecutorStatus.RUNNING

    def stop(self):
        """Stop executor and cleanup"""
        self.status = ExecutorStatus.TERMINATED

    def process_tick(self):
        """Process tick event"""
        pass
```

#### Position Executor (Detailed)
```python
class PositionExecutor(ExecutorBase):
    def __init__(self, strategy, config):
        super().__init__(strategy, config)
        self.position_manager = PositionManager()
        self.risk_manager = RiskManager()

    def execute_buy(self, amount: Decimal, price: Decimal):
        """Execute buy order"""
        order = self.strategy.buy(
            trading_pair=self.config.trading_pair,
            amount=amount,
            price=price
        )
        self.track_order(order)

    def execute_sell(self, amount: Decimal, price: Decimal):
        """Execute sell order"""
        order = self.strategy.sell(
            trading_pair=self.config.trading_pair,
            amount=amount,
            price=price
        )
        self.track_order(order)

    def apply_triple_barrier(self):
        """Apply stop-loss, take-profit, and time barriers"""
        if self.should_stop_loss():
            self.close_position("stop_loss")
        elif self.should_take_profit():
            self.close_position("take_profit")
        elif self.should_time_exit():
            self.close_position("time_exit")
```

### 4. Controller Framework

#### Controller Base Classes
```python
class ControllerBase:
    def __init__(self, config):
        self.config = config
        self.executor_handlers = {}

    def start(self):
        """Start controller"""
        pass

    def stop(self):
        """Stop controller"""
        pass

    def process_tick(self, timestamp: int):
        """Process tick event"""
        pass

class DirectionalTradingControllerBase(ControllerBase):
    def get_processed_data(self):
        """Get technical indicators and signals"""
        pass

    def get_signal(self) -> int:
        """Generate trading signal (-1, 0, 1)"""
        pass

class MarketMakingControllerBase(ControllerBase):
    def get_proposal(self) -> List[OrderCandidate]:
        """Generate order proposals"""
        pass

    def adjust_proposal_to_budget(self, proposal):
        """Adjust orders based on available balance"""
        pass
```

#### Controller Communication
Controllers communicate through an event queue system:
```python
class ControllerEventQueue:
    def __init__(self):
        self.events = Queue()

    def put_event(self, event: ControllerEvent):
        """Add event to queue"""
        self.events.put(event)

    def get_event(self) -> ControllerEvent:
        """Get next event from queue"""
        return self.events.get()
```

## Connector Architecture

### 1. CLOB Connectors

#### Connector Structure
```
/hummingbot/connector/exchange/[exchange_name]/
├── [exchange_name]_exchange.py          # Main exchange class
├── [exchange_name]_api_user_stream_data_source.py  # WebSocket private data
├── [exchange_name]_api_order_book_data_source.py   # WebSocket public data
├── [exchange_name]_auth.py              # Authentication handling
├── [exchange_name]_utils.py             # Utility functions
├── [exchange_name]_constants.py         # Constants and endpoints
└── __init__.py                          # Package initialization
```

#### Exchange Base Class
```python
class ExchangeBase:
    def __init__(self):
        self._order_book_tracker = OrderBookTracker()
        self._user_stream_tracker = UserStreamTracker()
        self._trading_rules = {}

    # Order management
    async def place_order(self, order: OrderCandidate) -> str:
        """Place order on exchange"""
        pass

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order on exchange"""
        pass

    # Market data
    def get_order_book(self, trading_pair: str) -> OrderBook:
        """Get current order book"""
        pass

    def get_price(self, trading_pair: str, is_buy: bool) -> Decimal:
        """Get current price"""
        pass

    # Account data
    def get_all_balances(self) -> Dict[str, Decimal]:
        """Get account balances"""
        pass
```

#### WebSocket Data Sources
```python
class APIOrderBookDataSource:
    def __init__(self, trading_pairs: List[str]):
        self._trading_pairs = trading_pairs
        self._message_queue = asyncio.Queue()

    async def listen_for_order_book_diffs(self, ev_loop, output):
        """Listen for order book updates"""
        pass

    async def listen_for_order_book_snapshots(self, ev_loop, output):
        """Listen for order book snapshots"""
        pass

class APIUserStreamDataSource:
    def __init__(self, auth: AuthBase):
        self._auth = auth
        self._last_recv_time = 0

    async def listen_for_user_stream(self, ev_loop, output):
        """Listen for user account updates"""
        pass
```

### 2. Gateway Connectors

#### Gateway Architecture
```
/gateway/src/
├── chains/                   # Blockchain implementations
│   ├── ethereum/            # Ethereum chain support
│   └── solana/              # Solana chain support
├── connectors/              # DEX connectors
│   ├── uniswap/            # Uniswap connector
│   ├── jupiter/            # Jupiter connector
│   └── raydium/            # Raydium connector
├── services/               # Core services
├── schemas/                # API schemas
└── templates/              # Base templates
```

#### Chain Interface
```typescript
interface ChainBase {
  // Network info
  getNetworkInfo(): NetworkInfo;

  // Wallet management
  getWallet(address: string): Wallet;

  // Transaction handling
  sendTransaction(transaction: Transaction): Promise<string>;

  // Balance queries
  getBalances(wallet: string, tokens: string[]): Promise<Balance[]>;
}
```

#### Connector Interface
```typescript
interface ConnectorBase {
  // Trading operations
  getQuote(request: QuoteRequest): Promise<QuoteResponse>;
  executeTrade(request: TradeRequest): Promise<TradeResponse>;

  // Pool operations (AMM/CLMM)
  addLiquidity(request: LiquidityRequest): Promise<LiquidityResponse>;
  removeLiquidity(request: LiquidityRequest): Promise<LiquidityResponse>;

  // Information queries
  getPoolInfo(base: string, quote: string): Promise<PoolInfo>;
}
```

## Data Management

### 1. Order Book Management

#### Order Book Structure
```python
class OrderBook:
    def __init__(self, trading_pair: str):
        self.trading_pair = trading_pair
        self.bids = {}  # Dict[price, amount]
        self.asks = {}  # Dict[price, amount]
        self.last_update_id = 0

    def apply_diffs(self, message: OrderBookMessage):
        """Apply order book updates"""
        if message.type == OrderBookMessageType.DIFF:
            self._apply_diff(message)
        elif message.type == OrderBookMessageType.SNAPSHOT:
            self._apply_snapshot(message)

    def get_price(self, is_buy: bool, amount: Decimal) -> Decimal:
        """Calculate price for given amount"""
        if is_buy:
            return self._get_vwap_for_amount(self.asks, amount)
        else:
            return self._get_vwap_for_amount(self.bids, amount)
```

#### Order Book Tracking
```python
class OrderBookTracker:
    def __init__(self, trading_pairs: List[str]):
        self._trading_pairs = trading_pairs
        self._order_books = {}
        self._tracking_tasks = []

    async def start(self):
        """Start order book tracking"""
        for trading_pair in self._trading_pairs:
            task = asyncio.create_task(
                self._track_single_book(trading_pair)
            )
            self._tracking_tasks.append(task)

    async def _track_single_book(self, trading_pair: str):
        """Track single trading pair order book"""
        while True:
            try:
                message = await self._message_queue.get()
                order_book = self._order_books[trading_pair]
                order_book.apply_diffs(message)
            except Exception as e:
                self.logger.error(f"Error tracking {trading_pair}: {e}")
```

### 2. Trade and Order Management

#### Order Lifecycle
```python
class InFlightOrder:
    def __init__(self, client_order_id: str, trading_pair: str,
                 order_type: OrderType, trade_type: TradeType,
                 amount: Decimal, price: Decimal):
        self.client_order_id = client_order_id
        self.trading_pair = trading_pair
        self.order_type = order_type
        self.trade_type = trade_type
        self.amount = amount
        self.price = price
        self.executed_amount_base = Decimal("0")
        self.executed_amount_quote = Decimal("0")
        self.fee_asset = ""
        self.fee_paid = Decimal("0")
        self.last_state = OrderState.PENDING_CREATE

    def update_with_trade_update(self, trade_update: TradeUpdate):
        """Update order with trade information"""
        self.executed_amount_base += trade_update.fill_base_amount
        self.executed_amount_quote += trade_update.fill_quote_amount
        self.fee_paid += trade_update.fee_amount

        if self.is_completely_filled():
            self.last_state = OrderState.FILLED
```

#### Trade History Management
```python
class TradeFill:
    def __init__(self, trade_id: str, client_order_id: str,
                 trading_pair: str, trade_type: TradeType,
                 order_type: OrderType, price: Decimal,
                 amount: Decimal, trade_fee: TradeFeeBase,
                 exchange_trade_id: str = "", timestamp: int = 0):
        self.trade_id = trade_id
        self.client_order_id = client_order_id
        self.trading_pair = trading_pair
        self.trade_type = trade_type
        self.order_type = order_type
        self.price = price
        self.amount = amount
        self.trade_fee = trade_fee
        self.exchange_trade_id = exchange_trade_id
        self.timestamp = timestamp or int(time.time() * 1000)
```

### 3. Configuration Management

#### Configuration Framework
```python
class ConfigVar:
    def __init__(self, key: str, prompt: str, default=None,
                 type_str: str = "str", required_if: callable = None,
                 validator: callable = None):
        self.key = key
        self.prompt = prompt
        self.default = default
        self.type_str = type_str
        self.required_if = required_if
        self.validator = validator

class StrategyConfigBase:
    def __init__(self):
        self.config_vars = {}

    def add_config_var(self, config_var: ConfigVar):
        """Add configuration variable"""
        self.config_vars[config_var.key] = config_var

    def validate_config(self, config_map: Dict):
        """Validate configuration values"""
        for key, config_var in self.config_vars.items():
            if key in config_map:
                value = config_map[key]
                if config_var.validator:
                    config_var.validator(value)
```

## Network and Communication

### 1. WebSocket Management

#### Connection Handling
```python
class HummingbotWebSocket:
    def __init__(self, uri: str):
        self._uri = uri
        self._websocket = None
        self._last_recv_time = 0

    async def connect(self):
        """Establish WebSocket connection"""
        try:
            self._websocket = await websockets.connect(
                self._uri,
                ping_interval=30,
                ping_timeout=10
            )
            await self._ping_loop()
        except Exception as e:
            self.logger.error(f"WebSocket connection failed: {e}")

    async def _ping_loop(self):
        """Maintain connection with ping/pong"""
        while True:
            try:
                await asyncio.sleep(30)
                if self._websocket:
                    await self._websocket.ping()
            except Exception as e:
                self.logger.error(f"Ping failed: {e}")
                break
```

#### Message Processing
```python
class WebSocketMessageProcessor:
    def __init__(self):
        self._message_handlers = {}

    def register_handler(self, message_type: str, handler: callable):
        """Register message handler"""
        self._message_handlers[message_type] = handler

    async def process_message(self, raw_message: str):
