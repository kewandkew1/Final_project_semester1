# Crypto Dashboard with Tkinter

## Overview
This project is a real-time cryptocurrency dashboard built with Python and Tkinter.
The application displays live market data from Binance including price ticker, 24-hour metrics, order book, and candlestick charts.

## Features
- Asset selection interface for BTC, ETH, and SOL.
- Real-time price ticker using WebSocket streams.
- Order book showing live bid and ask levels.
- Market metrics including best bid, best ask, and 24-hour price change.
- Candlestick chart rendered with Matplotlib.

## Project Structure
main.py — Application entry point; manages window layout, navigation, scrolling, and page switching.  
config.py — Central configuration for symbols, refresh rates, chart interval, and order book depth.  
utils/binance_api.py — Helper functions for Binance REST API (price, 24h stats, order book snapshot, klines).  

## components  
- ticker.py — Live ticker widget (WebSocket + REST fallback).  
- metrics.py — Metrics panel (best bid/ask, spread, 24h stats).  
- orderbook.py — Order book panel (REST snapshot + WebSocket updates).  
- charts.py — Candlestick chart component using Matplotlib

## Project Structure
- main.py — Application entry point and UI navigation.
- config.py — Dashboard configuration (symbols, refresh rates, chart settings).
- utils/binance_api.py — Binance REST API helper functions.
- components/
  - ticker.py — Live price ticker component.
  - metrics.py — Market metrics panel.
  - orderbook.py — Order book visualization.
  - charts.py — Candlestick chart component.

## Installation & Run
Install dependencies and start the application:

```bash
pip install -r requirements.txt
python main.py
```

## Configuration
Edit config.py to customize the dashboard:
- SYMBOLS — List of trading pairs to display.
- ORDERBOOK_DEPTH — Number of bid/ask levels shown.
- CHART_INTERVAL — Candlestick interval (e.g. 1h).
- CHART_REFRESH_SEC — Chart refresh frequency.
- METRICS_REFRESH_SEC — Metrics update interval.

## Video
you can download file example.mp4 to watch or you open this link https://drive.google.com/drive/folders/1NjO3d2hTdW4TPSYPfzZiaDrfgWYryokX?usp=sharing
