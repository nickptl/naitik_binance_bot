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


def validate_grid(symbol: str, low: float, high: float, orders: int, qty: float):
    """Validate grid trading parameters"""
    try:
        info = client.exchange_info()
        symbols = {s['symbol'] for s in info['symbols'] if s['contractType'] == 'PERPETUAL'}
        if symbol not in symbols:
            raise ValueError(f"Invalid symbol: {symbol}")
        if low >= high:
            raise ValueError("Lower price must be less than upper price")
        if orders < 2:
            raise ValueError("Number of orders must be at least 2")
        if qty <= 0:
            raise ValueError("Quantity per order must be > 0")
        
        logging.info(f"Validated grid: {symbol} {low}-{high} {orders} orders qty={qty}")
    except Exception as e:
        logging.error(f"Grid validation failed: {str(e)}")
        raise


def place_grid(symbol: str, low: float, high: float, orders: int, qty: float):
    """Place a grid of limit orders (buy below, sell above current price)"""
    validate_grid(symbol, low, high, orders, qty)
    
    price_step = (high - low) / (orders - 1)
    current_price = float(client.ticker_price(symbol)['price'])
    results = []

    logging.info(f"Current price: {current_price} | Grid: {low} → {high} ({orders} levels)")

    for i in range(orders):
        price = round(low + i * price_step, 2)
        side = 'BUY' if price < current_price else 'SELL'
        
        params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': qty,
            'price': price,
            'timeInForce': 'GTC'
        }
        
        try:
            response = client.new_order(**params)
            logging.info(f"Grid {side} @ {price}: {response}")
            results.append(response)
            print(f"{side} limit @ {price} → orderId: {response.get('orderId')}")
        except ClientError as e:
            error_msg = f"Grid error @ {price}: {e.error_message}"
            logging.error(error_msg)
            print(error_msg)
            results.append({"error": str(e), "price": price})
    
    final_result = {"grid_orders": results}
    logging.info(f"Grid placement complete: {final_result}")
    print(final_result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Place Grid Orders on Binance USDT-M Futures")
    parser.add_argument('symbol', type=str, help='Symbol (e.g., ETHUSDT)')
    parser.add_argument('lower_price', type=float, help='Lowest price in grid (e.g., 3100)')
    parser.add_argument('upper_price', type=float, help='Highest price in grid (e.g., 3600)')
    parser.add_argument('num_orders', type=int, help='Number of grid levels (e.g., 5)')
    parser.add_argument('qty_per', type=float, help='Quantity per order (e.g., 0.04)')

    args = parser.parse_args()
    place_grid(
        args.symbol.upper(),
        args.lower_price,
        args.upper_price,
        args.num_orders,
        args.qty_per
    )