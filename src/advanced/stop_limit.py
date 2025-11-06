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
LOG_FILE = Path(__file__).resolve().parent.parent.parent / "bot.log"
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filemode='a'
)


def validate_stop_limit(symbol: str, side: str, qty: float, stop_price: float, limit_price: float):
    """Validate stop-limit order parameters"""
    try:
        info = client.exchange_info()
        symbols = {s['symbol'] for s in info['symbols'] if s['contractType'] == 'PERPETUAL'}
        if symbol not in symbols:
            raise ValueError(f"Invalid symbol: {symbol}")
        if side not in ('BUY', 'SELL'):
            raise ValueError("Side must be BUY or SELL")
        if qty <= 0 or stop_price <= 0 or limit_price <= 0:
            raise ValueError("Quantity, stop_price, and limit_price must be > 0")
        logging.info(f"Validated stop-limit: {symbol} {side} {qty} stop={stop_price} limit={limit_price}")
    except Exception as e:
        logging.error(f"Stop-limit validation failed: {str(e)}")
        raise


def place_stop_limit(symbol: str, side: str, qty: float, stop_price: float, limit_price: float):
    """Place a stop-limit order"""
    validate_stop_limit(symbol, side, qty, stop_price, limit_price)
    params = {
        'symbol': symbol,
        'side': side,
        'type': 'STOP',
        'quantity': qty,
        'price': limit_price,
        'stopPrice': stop_price,
        'timeInForce': 'GTC'
    }
    try:
        response = client.new_order(**params)
        logging.info(f"Stop-limit order placed: {response}")
        print(response)
    except ClientError as e:
        error_msg = f"Stop-limit error {e.error_code}: {e.error_message}"
        logging.error(error_msg)
        print(f"Error: {e.error_message}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Place a Stop-Limit Order on Binance USDT-M Futures")
    parser.add_argument('symbol', type=str, help='Symbol (e.g., ETHUSDT)')
    parser.add_argument('side', type=str, help='BUY or SELL')
    parser.add_argument('quantity', type=float, help='Quantity (e.g., 0.05)')
    parser.add_argument('stop_price', type=float, help='Stop trigger price (e.g., 3150)')
    parser.add_argument('limit_price', type=float, help='Limit price after trigger (e.g., 3100)')

    args = parser.parse_args()
    place_stop_limit(
        args.symbol.upper(),
        args.side.upper(),
        args.quantity,
        args.stop_price,
        args.limit_price
    )