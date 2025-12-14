import json
import threading
import tkinter as tk
from tkinter import ttk

import websocket

from utils.binance_api import get_24hr


class CryptoTicker(ttk.Frame):
    def __init__(self, parent, symbol: str, display_name: str | None = None, accent: str | None = None):
        super().__init__(parent, padding=12, relief="solid", borderwidth=1)

        self.symbol = symbol
        self.display_name = display_name or self._display_symbol(symbol)
        self.accent = accent

        self._ws = None
        self._thread = None
        self._active = False
        self._last_price = None

        head = ttk.Frame(self)
        head.pack(fill=tk.X)

        self.title_label = ttk.Label(head, text=self.display_name, font=("Arial", 14, "bold"))
        self.title_label.pack(side=tk.LEFT)

        self.status_label = ttk.Label(head, text="Disconnected")
        self.status_label.pack(side=tk.RIGHT)

        self.price_label = ttk.Label(self, text="--", font=("Arial", 28, "bold"))
        self.price_label.pack(anchor="w", pady=(10, 0))

        self.change_label = ttk.Label(self, text="--", font=("Arial", 11, "bold"))
        self.change_label.pack(anchor="w", pady=(6, 0))

        self.extra_label = ttk.Label(self, text="", font=("Arial", 10))
        self.extra_label.pack(anchor="w", pady=(6, 0))

        if accent:
            bar = tk.Frame(self, height=4, bg=accent)
            bar.pack(fill=tk.X, pady=(10, 0))

    def start(self):
        if self._active:
            return
        self._active = True
        self._thread = threading.Thread(target=self._run_ws, daemon=True)
        self._thread.start()

    def stop(self):
        self._active = False
        try:
            if self._ws:
                self._ws.close()
        except Exception:
            pass
        self._ws = None

    def set_symbol(self, symbol: str, display_name: str | None = None, accent: str | None = None):
        self.stop()
        self.symbol = symbol
        self.display_name = display_name or self._display_symbol(symbol)
        self.accent = accent

        self.title_label.config(text=self.display_name)
        self.price_label.config(text="--")
        self.change_label.config(text="--")
        self.extra_label.config(text="")
        self.status_label.config(text="Disconnected")

        self.start()
        self.update_rest(symbol)

    def update_rest(self, symbol: str | None = None):
        sym = symbol or self.symbol
        data = get_24hr(sym)
        if not data:
            return
        self._safe_after(0, lambda: self._apply_24hr(data))

    def _run_ws(self):
        url = self._ws_url(self.symbol)

        def on_open(ws):
            self._safe_after(0, lambda: self.status_label.config(text="Connected"))

        def on_close(ws, *args):
            self._safe_after(0, lambda: self.status_label.config(text="Disconnected"))

        def on_error(ws, err):
            self._safe_after(0, lambda: self.status_label.config(text="Error"))

        def on_message(ws, message):
            if not self._active:
                return
            try:
                data = json.loads(message)
                price = float(data.get("c", 0.0))
                change = float(data.get("p", 0.0))
                pct = float(data.get("P", 0.0))
                vol = data.get("v", "")
                qvol = data.get("q", "")
            except Exception:
                return

            self._safe_after(0, lambda: self._apply_ws(price, change, pct, vol, qvol))

        self._ws = websocket.WebSocketApp(
            url,
            on_open=on_open,
            on_close=on_close,
            on_error=on_error,
            on_message=on_message,
        )

        try:
            self._ws.run_forever(ping_interval=20, ping_timeout=10)
        except Exception:
            pass

    def _apply_ws(self, price: float, change: float, pct: float, vol, qvol):
        if (not self._active) or (not self.winfo_exists()):
            return

        self._last_price = price

        sign = "+" if change >= 0 else ""
        color = "green" if change >= 0 else "red"

        self.price_label.config(text=f"{price:,.2f}", foreground=color)
        self.change_label.config(text=f"{sign}{change:,.2f} ({sign}{pct:.2f}%)", foreground=color)

        extra = []
        try:
            if vol != "":
                extra.append(f"Vol: {float(vol):,.4f}")
        except Exception:
            pass
        try:
            if qvol != "":
                extra.append(f"Quote Vol: {float(qvol):,.2f}")
        except Exception:
            pass

        self.extra_label.config(text=" • ".join(extra))

    def _apply_24hr(self, data: dict):
        if (not self._active) or (not self.winfo_exists()):
            return
        try:
            last_price = float(data.get("lastPrice", 0.0))
            change = float(data.get("priceChange", 0.0))
            pct = float(data.get("priceChangePercent", 0.0))
        except Exception:
            return

        sign = "+" if change >= 0 else ""
        color = "green" if change >= 0 else "red"

        self.price_label.config(text=f"{last_price:,.2f}", foreground=color)
        self.change_label.config(text=f"{sign}{change:,.2f} ({sign}{pct:.2f}%)", foreground=color)

    def _safe_after(self, ms: int, func):
        try:
            if not self._active:
                return
            if not self.winfo_exists():
                return
            self.after(ms, func)
        except Exception:
            pass

    @staticmethod
    def _ws_url(symbol: str) -> str:
        return f"wss://stream.binance.com:9443/ws/{symbol.lower()}@ticker"

    @staticmethod
    def _display_symbol(symbol: str) -> str:
        if symbol.endswith("USDT"):
            return f"{symbol[:-4]}/USDT"
        return symbol