import threading
import time
import tkinter as tk
from tkinter import ttk

from utils.binance_api import get_24hr


class MetricsPanel(ttk.Frame):
    def __init__(self, parent, symbol: str, refresh_sec: float = 25.0):
        super().__init__(parent, padding=12, relief="solid", borderwidth=1)

        self.symbol = symbol
        self.refresh_sec = float(refresh_sec)

        self._stop_event = threading.Event()
        self._thread = None

        self._rows: dict[str, ttk.Label] = {}

        title = ttk.Label(self, text="Metrics", font=("Arial", 12, "bold"))
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        self._add_row("Symbol", self._display_symbol(symbol), row=1)
        self._add_row("Last", "--", row=2)
        self._add_row("24h Change", "--", row=3)
        self._add_row("24h High", "--", row=4)
        self._add_row("24h Low", "--", row=5)
        self._add_row("Base Volume", "--", row=6)
        self._add_row("Quote Volume", "--", row=7)
        self._add_row("Best Bid", "--", row=8)
        self._add_row("Best Ask", "--", row=9)

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

    def _add_row(self, label: str, value: str, row: int):
        ttk.Label(self, text=f"{label}:", font=("Arial", 10)).grid(
            row=row, column=0, sticky="w", padx=(0, 10), pady=2
        )
        v = ttk.Label(self, text=value, font=("Arial", 10, "bold"))
        v.grid(row=row, column=1, sticky="e", pady=2)
        self._rows[label] = v

    def set_symbol(self, symbol: str):
        self.symbol = symbol
        self._rows["Symbol"].config(text=self._display_symbol(symbol))
        self.refresh_once()

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def refresh_once(self):
        data = get_24hr(self.symbol)
        if data:
            self.after(0, self._apply_24hr, data)

    def _run(self):
        while not self._stop_event.is_set():
            data = get_24hr(self.symbol)
            if data:
                self.after(0, self._apply_24hr, data)

            remaining = self.refresh_sec
            while remaining > 0 and not self._stop_event.is_set():
                time.sleep(min(0.2, remaining))
                remaining -= 0.2

    def _apply_24hr(self, data: dict):
        try:
            last_price = float(data.get("lastPrice", 0.0))
            change = float(data.get("priceChange", 0.0))
            change_pct = float(data.get("priceChangePercent", 0.0))
            high = float(data.get("highPrice", 0.0))
            low = float(data.get("lowPrice", 0.0))
            vol = float(data.get("volume", 0.0))
            qvol = float(data.get("quoteVolume", 0.0))
        except Exception:
            return

        sign = "+" if change >= 0 else ""
        self._rows["Last"].config(text=f"{last_price:,.2f}")
        self._rows["24h Change"].config(text=f"{sign}{change:,.2f} ({sign}{change_pct:.2f}%)")
        self._rows["24h High"].config(text=f"{high:,.2f}")
        self._rows["24h Low"].config(text=f"{low:,.2f}")
        self._rows["Base Volume"].config(text=f"{vol:,.4f}")
        self._rows["Quote Volume"].config(text=f"{qvol:,.2f}")

        try:
            color = "green" if change >= 0 else "red"
            self._rows["24h Change"].config(foreground=color)
        except Exception:
            pass

    def update_best_prices(self, bid_prices, ask_prices):
        best_bid = self._best_price(bid_prices, is_bid=True)
        best_ask = self._best_price(ask_prices, is_bid=False)

        if best_bid is not None:
            self._rows["Best Bid"].config(text=f"{best_bid:,.2f}")
        if best_ask is not None:
            self._rows["Best Ask"].config(text=f"{best_ask:,.2f}")

    @staticmethod
    def _best_price(values, is_bid: bool):
        if not values:
            return None
        try:
            nums = [float(v) for v in values]
        except Exception:
            return None
        return max(nums) if is_bid else min(nums)

    @staticmethod
    def _display_symbol(symbol: str) -> str:
        if symbol.endswith("USDT"):
            return f"{symbol[:-4]}/USDT"
        return symbol