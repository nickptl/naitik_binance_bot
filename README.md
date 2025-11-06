# 1. Market Buy
python src/market_orders.py ETHUSDT BUY 0.05

# 2. Limit Sell
python src/limit_orders.py ETHUSDT SELL 0.05 3400

# 3. Stop-Limit Buy
python src/advanced/stop_limit.py ETHUSDT BUY 0.05 3150 3100

# 4. OCO (TP + SL) ← THIS ONE WORKS
python src/advanced/oco.py ETHUSDT SELL 0.05 3650 2950 2900

# 5. TWAP
python src/advanced/twap.py ETHUSDT BUY 0.2 20 4

# 6. Grid
python src/advanced/grid.py ETHUSDT 3100 3600 5 0.04