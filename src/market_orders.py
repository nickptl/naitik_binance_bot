import argparse
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from binance.um_futures import UMFutures
from binance.error import ClientError

# Load API keys from .env
load_dotenv()

api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')
if not api_key or not api_secret:
    raise ValueError("API keys not found in .env")

# Initialize client (testnet)
client = UMFutures(
    key=api_key,
    secret=api_secret,
    base_url='https://testnet.binancefuture.com'
)

# Auto-detect project root and set bot.log path
LOG_FILE = Path(__file__).resolve().parent.parent / "bot.log"
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filemode='a'  # Append to log
)


def validate_basic(symbol: str, side: str, quantity: float):
    """Validate symbol, side, and quantity"""
    try:
        info = client.exchange_info()
        symbols = {s['symbol'] for s in info['symbols'] if s['contractType'] == 'PERPETUAL'}
        if symbol not in symbols:
            raise ValueError(f"Invalid symbol: {symbol}")
        if side not in ('BUY', 'SELL'):
            raise ValueError("Side must be BUY or SELL")
        if quantity <= 0:
            raise ValueError("Quantity must be > 0")
        logging.info(f"Validated: {symbol} {side} {quantity}")
    except Exception as e:
        logging.error(f"Validation failed: {str(e)}")
        raise


def place_market_order(symbol: str, side: str, quantity: float):
    """Place a market order"""
    validate_basic(symbol, side, quantity)
    params = {
        'symbol': symbol,
        'side': side,
        'type': 'MARKET',
        'quantity': quantity
    }
    try:
        response = client.new_order(**params)
        logging.info(f"Market order placed: {response}")
        print(response)
    except ClientError as e:
        error_msg = f"Market error {e.error_code}: {e.error_message}"
        logging.error(error_msg)
        print(f"Error: {e.error_message}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Place a Market Order on Binance USDT-M Futures")
    parser.add_argument('symbol', type=str, help='Symbol (e.g., ETHUSDT)')
    parser.add_argument('side', type=str, help='BUY or SELL')
    parser.add_argument('quantity', type=float, help='Quantity (e.g., 0.05)')

    args = parser.parse_args()
    place_market_order(args.symbol.upper(), args.side.upper(), args.quantity)