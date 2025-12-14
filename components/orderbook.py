import json
import threading
import time
import tkinter as tk
from tkinter import ttk

import websocket


class OrderBookPanel(ttk.Frame):
    def __init__(self, parent, symbol: str, depth: int = 10, throttle_ms: int = 120):
        super().__init__(parent, padding=12, relief="solid", borderwidth=1)

        self.symbol = symbol
        self.depth = int(depth)
        self.throttle_ms = int(throttle_ms)

        self.on_book_update = None

        self._stop_event = threading.Event()
        self._thread = None
        self._ws = None

        self._last_ui_ts = 0.0
        self._pending_bids = None
        self._pending_asks = None

        header = ttk.Frame(self)
        header.pack(fill=tk.X)

        ttk.Label(header, text="Order Book", font=("Arial", 12, "bold")).pack(side=tk.LEFT)
        self._status = ttk.Label(header, text="Disconnected")
        self._status.pack(side=tk.RIGHT)

        body = ttk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        left = ttk.Frame(body)
        right = ttk.Frame(body)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8, 0))

        ttk.Label(left, text="Bids", font=("Arial", 10, "bold")).pack(anchor="w")
        ttk.Label(right, text="Asks", font=("Arial", 10, "bold")).pack(anchor="w")

        self.bids_tree = ttk.Treeview(left, columns=("price", "qty"), show="headings", height=self.depth)
        self.asks_tree = ttk.Treeview(right, columns=("price", "qty"), show="headings", height=self.depth)

        for t in (self.bids_tree, self.asks_tree):
            t.heading("price", text="Price")
            t.heading("qty", text="Qty")
            t.column("price", anchor="e", width=120, stretch=True)
            t.column("qty", anchor="e", width=120, stretch=True)
            t.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        self._set_symbol_label()

    def _set_symbol_label(self):
        sym = self.symbol
        if sym.endswith("USDT"):
            sym = f"{sym[:-4]}/USDT"
        self._status.config(text=f"Disconnected • {sym}")

    def set_symbol(self, symbol: str):
        self.stop()
        self.symbol = symbol
        self._clear_trees()
        self._set_symbol_label()
        self.start()

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        try:
            if self._ws:
                self._ws.close()
        except Exception:
            pass
        self._ws = None

    def _run(self):
        url = self._ws_url(self.symbol)

        def on_open(ws):
            self._safe_after(0, lambda: self._status.config(text=f"Connected • {self._display_symbol(self.symbol)}"))

        def on_close(ws, *args):
            self._safe_after(0, lambda: self._status.config(text=f"Disconnected • {self._display_symbol(self.symbol)}"))

        def on_error(ws, error):
            self._safe_after(0, lambda: self._status.config(text=f"Error • {self._display_symbol(self.symbol)}"))


        def on_message(ws, message):
            if self._stop_event.is_set():
                return
            try:
                data = json.loads(message)
                bids = data.get("b", [])
                asks = data.get("a", [])
                self._handle_book(bids, asks)
            except Exception:
                return

        self._ws = websocket.WebSocketApp(
            url,
            on_open=on_open,
            on_close=on_close,
            on_error=on_error,
            on_message=on_message,
        )

        while not self._stop_event.is_set():
            try:
                self._ws.run_forever(ping_interval=20, ping_timeout=10)
            except Exception:
                pass

            if self._stop_event.is_set():
                break
            time.sleep(1.0)

    def _safe_after(self, ms: int, func):
        try:
            if self._stop_event.is_set():
                return
            if not self.winfo_exists():
                return
            self.after(ms, func)
        except Exception:
            pass

    def _handle_book(self, bids, asks):
        b = self._top_n(bids, is_bid=True, n=self.depth)
        a = self._top_n(asks, is_bid=False, n=self.depth)

        now = time.time()
        if (now - self._last_ui_ts) * 1000.0 >= self.throttle_ms:
            self._last_ui_ts = now
            self._safe_after(0, lambda: self._apply_book(b, a))
        else:
            self._pending_bids = b
            self._pending_asks = a
            self._safe_after(self.throttle_ms, self._flush_pending)

    def _flush_pending(self):
        if self._pending_bids is None or self._pending_asks is None:
            return
        b = self._pending_bids
        a = self._pending_asks
        self._pending_bids = None
        self._pending_asks = None
        self._last_ui_ts = time.time()
        self._apply_book(b, a)

    def _apply_book(self, bids, asks):
        if self._stop_event.is_set() or (not self.winfo_exists()):
            return
        self._fill_tree(self.bids_tree, bids)
        self._fill_tree(self.asks_tree, asks)

        if callable(self.on_book_update):
            try:
                bid_prices = [p for p, q in bids]
                ask_prices = [p for p, q in asks]
                self.on_book_update(bid_prices, ask_prices)
            except Exception:
                pass

    def _fill_tree(self, tree: ttk.Treeview, rows):
        if self._stop_event.is_set() or (not self.winfo_exists()):
            return
        tree.delete(*tree.get_children())
        for price, qty in rows:
            tree.insert("", "end", values=(f"{float(price):,.2f}", self._fmt_qty(qty)))

    def _clear_trees(self):
        self.bids_tree.delete(*self.bids_tree.get_children())
        self.asks_tree.delete(*self.asks_tree.get_children())

    @staticmethod
    def _fmt_qty(qty):
        try:
            q = float(qty)
        except Exception:
            return str(qty)
        if q >= 1:
            return f"{q:,.4f}"
        return f"{q:.6f}"

    @staticmethod
    def _top_n(levels, is_bid: bool, n: int):
        cleaned = []
        for p, q in levels:
            try:
                pf = float(p)
                qf = float(q)
            except Exception:
                continue
            if qf <= 0:
                continue
            cleaned.append((pf, qf))

        cleaned.sort(key=lambda x: x[0], reverse=is_bid)
        cleaned = cleaned[:n]
        return [(p, q) for p, q in cleaned]

    @staticmethod
    def _ws_url(symbol: str) -> str:
        s = symbol.lower()
        return f"wss://stream.binance.com:9443/ws/{s}@depth"

    @staticmethod
    def _display_symbol(symbol: str) -> str:
        if symbol.endswith("USDT"):
            return f"{symbol[:-4]}/USDT"
        return symbol