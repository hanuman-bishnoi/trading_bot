# Binance Futures Testnet Trading Bot

Python CLI for placing orders on Binance Futures Testnet (USDT-M).

## Features

- MARKET and LIMIT orders
- STOP-LIMIT orders (Bonus)
- BUY and SELL sides
- CLI with input validation
- Structured logging to file
- Error handling for API and network issues

## Project Structure

```
trading_bot/
├── bot/
│   ├── client.py         # Binance API client
│   ├── orders.py         # Order placement logic
│   ├── validators.py     # Input validation
│   └── logging_config.py # Logging setup
├── logs/                 # Log files
├── cli.py                # CLI entry point
├── requirements.txt
└── README.md
```

## Setup

### 1. Get Testnet API Keys

1. Go to https://testnet.binancefuture.com
2. Log in with GitHub/Google
3. Go to API Management → Create API
4. Copy the Key and Secret

### 2. Install

```bash
cd trading_bot
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 3. Configure

Create `.env` file:
```
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
```

## Usage

### Place Orders

```bash
# Market order (min $100 notional - use qty >= 0.002 for BTC)
python cli.py order -s BTCUSDT --side BUY -t MARKET -q 0.002

# Limit order
python cli.py order -s BTCUSDT --side SELL -t LIMIT -q 0.002 -p 95000

# Stop-limit order
python cli.py order -s BTCUSDT --side BUY -t STOP -q 0.002 -p 45100 --stop-price 45000
```

### Other Commands

```bash
python cli.py price -s BTCUSDT     # Get price
python cli.py account              # View balances
python cli.py orders               # List open orders
python cli.py cancel -s BTCUSDT -o 123456  # Cancel order
```

### Options

| Option | Description |
|--------|-------------|
| `-s, --symbol` | Trading pair (BTCUSDT) |
| `--side` | BUY or SELL |
| `-t, --type` | MARKET, LIMIT, or STOP |
| `-q, --quantity` | Order quantity |
| `-p, --price` | Limit price |
| `--stop-price` | Stop trigger price |
| `-v, --verbose` | Debug logging |

## Logs

Logs are saved to `logs/` with timestamps. Includes:
- API requests and responses
- Validation details
- Order summaries
- Errors

## Notes

- Testnet only - uses fake USDT
- Minimum order value is $100
- For BTC at ~$68,000, use quantity >= 0.002
