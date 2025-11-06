import argparse
import logging
import os
import time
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


def validate_twap(symbol: str, side: str, total_qty: float, duration: int, chunks: int):
    """Validate TWAP parameters"""
    try:
        info = client.exchange_info()
        symbols = {s['symbol'] for s in info['symbols'] if s['contractType'] == 'PERPETUAL'}
        if symbol not in symbols:
            raise ValueError(f"Invalid symbol: {symbol}")
        if side not in ('BUY', 'SELL'):
            raise ValueError("Side must be BUY or SELL")
        if total_qty <= 0 or duration <= 0 or chunks <= 0:
            raise ValueError("Total quantity, duration, and chunks must be > 0")
        if chunks > 100:
            raise ValueError("Maximum 100 chunks allowed")
        logging.info(f"Validated TWAP: {symbol} {side} {total_qty} over {duration}s in {chunks} chunks")
    except Exception as e:
        logging.error(f"TWAP validation failed: {str(e)}")
        raise


def execute_twap(symbol: str, side: str, total_qty: float, duration: int, chunks: int):
    """Execute Time-Weighted Average Price (TWAP) strategy"""
    validate_twap(symbol, side, total_qty, duration, chunks)
    
    qty_per_chunk = total_qty / chunks
    sleep_time = duration / chunks
    results = []

    logging.info(f"Starting TWAP: {chunks} chunks, {sleep_time:.2f}s each")

    for i in range(chunks):
        params = {
            'symbol': symbol,
            'side': side,
            'type': 'MARKET',
            'quantity': round(qty_per_chunk, 6)
        }
        try:
            response = client.new_order(**params)
            logging.info(f"TWAP chunk {i+1}/{chunks} placed: {response}")
            results.append(response)
            print(f"Chunk {i+1}/{chunks} executed: {response.get('orderId')}")
            if i < chunks - 1:  # Don't sleep after last chunk
                time.sleep(sleep_time)
        except ClientError as e:
            error_msg = f"TWAP chunk {i+1} error {e.error_code}: {e.error_message}"
            logging.error(error_msg)
            print(f"Chunk {i+1} failed: {e.error_message}")
            results.append({"error": str(e)})
    
    final_result = {"twap_chunks": results}
    logging.info(f"TWAP completed: {final_result}")
    print(final_result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Execute TWAP Strategy on Binance USDT-M Futures")
    parser.add_argument('symbol', type=str, help='Symbol (e.g., ETHUSDT)')
    parser.add_argument('side', type=str, help='BUY or SELL')
    parser.add_argument('total_quantity', type=float, help='Total quantity to trade (e.g., 0.2)')
    parser.add_argument('duration_sec', type=int, help='Total duration in seconds (e.g., 20)')
    parser.add_argument('chunks', type=int, help='Number of market orders (e.g., 4)')

    args = parser.parse_args()
    execute_twap(
        args.symbol.upper(),
        args.side.upper(),
        args.total_quantity,
        args.duration_sec,
        args.chunks
    )