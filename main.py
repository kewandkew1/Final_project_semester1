import tkinter as tk
from tkinter import ttk
import threading
import time
from utils import get_price

import config


class PricePoller:
    def __init__(self, root: tk.Tk, symbol: str, on_price, refresh_sec: float = 0.5):
        self.root = root
        self.symbol = symbol
        self.on_price = on_price
        self.refresh_sec = refresh_sec
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def _run(self):
        while not self._stop_event.is_set():
            try:
                data = get_price(self.symbol)
                if data and "price" in data:
                    price = float(data["price"])
                    self.root.after(0, self.on_price, self.symbol, price)

            except Exception:
                pass

            remaining = self.refresh_sec
            while remaining > 0 and not self._stop_event.is_set():
                time.sleep(min(0.2, remaining))
                remaining -= 0.2


class AssetCard(ttk.Frame):
    def __init__(self, parent, symbol: str, on_click, accent: str | None = None):
        super().__init__(parent, padding=16, relief="solid", borderwidth=1)
        self.symbol = symbol
        self.on_click = on_click

        name = symbol.replace("USDT", "")
        display = f"{name}/USDT"

        title = ttk.Label(self, text=display, font=("Arial", 14, "bold"))
        title.pack(anchor="w")

        self.price_label = ttk.Label(self, text="--", font=("Arial", 24))
        self.price_label.pack(anchor="w", pady=(10, 0))

        if accent:
            bar = tk.Frame(self, height=4, bg=accent)
            bar.pack(fill=tk.X, pady=(12, 0))

        self.bind("<Button-1>", self._handle_click)
        for child in self.winfo_children():
            child.bind("<Button-1>", self._handle_click)

    def _handle_click(self, event):
        self.on_click(self.symbol)

    def set_price(self, price: float):
        self.price_label.config(text=f"{price:,.2f}")


class OverviewPage(ttk.Frame):

    def __init__(self, parent, symbols: list[str], on_select):
        super().__init__(parent, padding=20)
        ttk.Label(self, text="Select Asset", font=(
            "Arial", 18, "bold")).pack(anchor="w")

        self.cards: dict[str, AssetCard] = {}

        grid = ttk.Frame(self)
        grid.pack(fill=tk.BOTH, expand=True, pady=(16, 0))

        cols = 3
        for i, sym in enumerate(symbols):
            accent = None
            if hasattr(config, "SYMBOL_ACCENTS"):
                accent = config.SYMBOL_ACCENTS.get(sym)

            card = AssetCard(grid, sym, on_click=on_select, accent=accent)
            r, c = divmod(i, cols)
            card.grid(row=r, column=c, padx=12, pady=12, sticky="nsew")

            self.cards[sym] = card

        for c in range(cols):
            grid.columnconfigure(c, weight=1)


class DetailPage(ttk.Frame):
    def __init__(self, parent, on_back):
        super().__init__(parent, padding=20)
        self.on_back = on_back
        self.metrics = None
        self.orderbook = None
        self.ticker = None
        self.chart = None

        top = ttk.Frame(self)
        top.pack(fill=tk.X)

        ttk.Button(top, text="← Back", command=self.on_back).pack(side=tk.LEFT)

        self.body = ttk.Frame(self)
        self.body.pack(fill=tk.BOTH, expand=True, pady=12)

    def show_symbol(self, symbol):
        if self.ticker:
            try:
                self.ticker.stop()
            except Exception:
                pass
            try:
                self.ticker.destroy()
            except Exception:
                pass
            self.ticker = None

        if self.metrics:
            try:
                self.metrics.stop()
            except Exception:
                pass
            try:
                self.metrics.destroy()
            except Exception:
                pass
            self.metrics = None

        if self.orderbook:
            try:
                self.orderbook.stop()
            except Exception:
                pass
            try:
                self.orderbook.destroy()
            except Exception:
                pass
            self.orderbook = None

        if self.chart:
            try:
                self.chart.stop()
            except Exception:
                pass
            try:
                self.chart.destroy()
            except Exception:
                pass
            self.chart = None

        from components import CryptoTicker, CandleChartPanel, OrderBookPanel, MetricsPanel
        import config

        self.ticker = CryptoTicker(
            self.body, symbol, symbol.replace("USDT", "/USDT"))
        self.ticker.pack(fill=tk.X)
        self.ticker.start()

        self.metrics = MetricsPanel(self.body, symbol, refresh_sec=getattr(
            config, "METRICS_REFRESH_SEC", 25))
        self.metrics.pack(fill=tk.X, pady=(10, 0))
        self.metrics.start()

        self.orderbook = OrderBookPanel(
            self.body, symbol, depth=getattr(config, "ORDERBOOK_DEPTH", 10))
        self.orderbook.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self.orderbook.on_book_update = lambda bid_prices, ask_prices: self.metrics.update_best_prices(
            bid_prices, ask_prices
        )
        self.orderbook.start()
        self.ticker.update_rest(symbol)

        self.chart = CandleChartPanel(
            self.body,
            symbol,
            interval=getattr(config, "CHART_INTERVAL", "1h"),
            refresh_sec=getattr(config, "CHART_REFRESH_SEC", 30),
            limit=getattr(config, "CHART_LIMIT", 120),
        )
        self.chart.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        self.chart.start()


class DashboardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(getattr(config, "WINDOW_TITLE", "Crypto Dashboard"))
        self.root.geometry(getattr(config, "WINDOW_SIZE", "1000x550"))

        self.symbols = config.SYMBOLS

        wrapper = ttk.Frame(root)
        wrapper.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(wrapper, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(
            wrapper, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.container = ttk.Frame(self.canvas)
        self._canvas_window = self.canvas.create_window(
            (0, 0), window=self.container, anchor="nw")
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._scroll_enabled = False

        self.container.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all"))
        )

        self.overview = OverviewPage(
            self.container, self.symbols, on_select=self.show_detail)
        self.detail = DetailPage(self.container, on_back=self.show_overview)

        refresh_sec = getattr(config, "CARD_REFRESH_SEC", 0.5)
        self.pollers: dict[str, PricePoller] = {
            sym: PricePoller(
                root, sym, on_price=self._on_price_update, refresh_sec=refresh_sec)
            for sym in self.symbols
        }

        self.show_overview()

        for p in self.pollers.values():
            p.start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.canvas.bind("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        if not self._scroll_enabled:
            return

        first, last = self.canvas.yview()
        if event.delta > 0 and first <= 0:
            return
        if event.delta < 0 and last >= 1:
            return

        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_price_update(self, symbol: str, price: float):
        # Update card price if card exists
        card = self.overview.cards.get(symbol)
        if card:
            card.set_price(price)

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(
            self._canvas_window, width=self.canvas.winfo_width())

    def show_overview(self):
        self._scroll_enabled = False
        self.canvas.yview_moveto(0)
        self.detail.pack_forget()
        self.overview.pack(fill=tk.BOTH, expand=True)

    def show_detail(self, symbol: str):
        self._scroll_enabled = True
        self.canvas.yview_moveto(0)
        self.overview.pack_forget()
        self.detail.show_symbol(symbol)
        self.detail.pack(fill=tk.BOTH, expand=True)

    def on_closing(self):
        for p in self.pollers.values():
            p.stop()

        try:
            if self.detail.ticker:
                self.detail.ticker.stop()
        except Exception:
            pass

        try:
            if self.detail.metrics:
                self.detail.metrics.stop()
        except Exception:
            pass

        try:
            if self.detail.orderbook:
                self.detail.orderbook.stop()
        except Exception:
            pass

        try:
            if getattr(self.detail, "chart", None):
                self.detail.chart.stop()
        except Exception:
            pass

        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = DashboardApp(root)
    root.mainloop()
