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


def validate_oco(symbol: str, side: str, qty: float, tp_price: float, sl_trigger: float, sl_limit: float):
    """Validate OCO order parameters"""
    try:
        info = client.exchange_info()
        symbols = {s['symbol'] for s in info['symbols'] if s['contractType'] == 'PERPETUAL'}
        if symbol not in symbols:
            raise ValueError(f"Invalid symbol: {symbol}")
        if side not in ('BUY', 'SELL'):
            raise ValueError("Side must be BUY or SELL")
        if qty <= 0 or tp_price <= 0 or sl_trigger <= 0 or (sl_limit <= 0):
            raise ValueError("All price and quantity values must be > 0")
        
        # Optional: Basic price sanity check
        current_price = float(client.ticker_price(symbol)['price'])
        if side == 'SELL':
            if tp_price <= current_price or sl_trigger >= current_price:
                raise ValueError("For SELL: TP must be > current, SL trigger < current")
        else:  # BUY
            if tp_price >= current_price or sl_trigger <= current_price:
                raise ValueError("For BUY: TP must be < current, SL trigger > current")
        
        logging.info(f"Validated OCO: {symbol} {side} {qty} TP={tp_price} SL={sl_trigger}/{sl_limit}")
    except Exception as e:
        logging.error(f"OCO validation failed: {str(e)}")
        raise


def place_oco(symbol: str, side: str, qty: float, tp_price: float, sl_trigger: float, sl_limit: float):
    """Place simulated OCO using TAKE_PROFIT and STOP orders"""
    validate_oco(symbol, side, qty, tp_price, sl_trigger, sl_limit)

    # Take-Profit Order
    tp_params = {
        'symbol': symbol,
        'side': side,
        'type': 'TAKE_PROFIT',
        'quantity': qty,
        'price': tp_price,
        'stopPrice': tp_price,
        'timeInForce': 'GTC'
    }

    # Stop-Loss Order
    sl_params = {
        'symbol': symbol,
        'side': side,
        'type': 'STOP',
        'quantity': qty,
        'price': sl_limit,
        'stopPrice': sl_trigger,
        'timeInForce': 'GTC'
    }

    try:
        tp_response = client.new_order(**tp_params)
        sl_response = client.new_order(**sl_params)
        
        logging.info(f"OCO Take-Profit placed: {tp_response}")
        logging.info(f"OCO Stop-Loss placed: {sl_response}")
        
        result = {
            "take_profit": tp_response,
            "stop_loss": sl_response
        }
        print(result)
        
    except ClientError as e:
        error_msg = f"OCO error {e.error_code}: {e.error_message}"
        logging.error(error_msg)
        print(f"Error: {e.error_message}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Place Simulated OCO Order on Binance USDT-M Futures")
    parser.add_argument('symbol', type=str, help='Symbol (e.g., ETHUSDT)')
    parser.add_argument('side', type=str, help='BUY or SELL')
    parser.add_argument('quantity', type=float, help='Quantity (e.g., 0.05)')
    parser.add_argument('tp_price', type=float, help='Take-profit price (e.g., 3650)')
    parser.add_argument('sl_trigger', type=float, help='Stop-loss trigger price (e.g., 2950)')
    parser.add_argument('sl_limit', type=float, help='Stop-loss limit price (e.g., 2900)')

    args = parser.parse_args()
    place_oco(
        args.symbol.upper(),
        args.side.upper(),
        args.quantity,
        args.tp_price,
        args.sl_trigger,
        args.sl_limit
    )