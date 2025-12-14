import threading
import time
import tkinter as tk
from tkinter import ttk
from datetime import datetime

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from utils.binance_api import get_klines


class CandleChartPanel(ttk.Frame):
    def __init__(self, parent, symbol: str, interval: str = "1h", refresh_sec: float = 30.0, limit: int = 120):
        super().__init__(parent, padding=12, relief="solid", borderwidth=1)

        self.symbol = symbol
        self.interval = interval
        self.refresh_sec = float(refresh_sec)
        self.limit = int(limit)

        self._stop_event = threading.Event()
        self._thread = None
        self._session = 0

        head = ttk.Frame(self)
        head.pack(fill=tk.X)

        self.title = ttk.Label(head, text=f"Chart • {self._display_symbol(symbol)}", font=("Arial", 12, "bold"))
        self.title.pack(side=tk.LEFT)

        self.status = ttk.Label(head, text="Idle")
        self.status.pack(side=tk.RIGHT)

        self.figure = Figure(figsize=(6, 3), dpi=100)
        self.ax = self.figure.add_subplot(111)

        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        self._init_axes()

    def _init_axes(self):
        self.ax.clear()
        self.ax.set_title("")
        self.ax.set_xlabel("")
        self.ax.set_ylabel("")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def set_symbol(self, symbol: str):
        self.stop()
        self.symbol = symbol
        self.title.config(text=f"Chart • {self._display_symbol(symbol)}")
        self._init_axes()
        self.start()

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._session += 1
        session_id = self._session
        self._thread = threading.Thread(target=self._run, args=(session_id,), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._session += 1

    def _run(self, session_id: int):
        while not self._stop_event.is_set() and session_id == self._session:
            self._safe_after(0, lambda: self.status.config(text="Loading"), session_id)

            data = get_klines(self.symbol, interval=self.interval, limit=self.limit)

            if self._stop_event.is_set() or session_id != self._session:
                return

            if data:
                parsed = self._parse_klines(data)
                self._safe_after(0, lambda p=parsed: self._draw(p), session_id)
                self._safe_after(0, lambda: self.status.config(text="Updated"), session_id)
            else:
                self._safe_after(0, lambda: self.status.config(text="No data"), session_id)

            remaining = self.refresh_sec
            while remaining > 0 and not self._stop_event.is_set() and session_id == self._session:
                time.sleep(min(0.2, remaining))
                remaining -= 0.2

    
    def _safe_after(self, ms: int, func, session_id: int):
        try:
            if self._stop_event.is_set() or session_id != self._session:
                return
            if not self.winfo_exists():
                return
            self.after(ms, func)
        except Exception:
            pass

    @staticmethod
    def _parse_klines(klines):
        rows = []
        for k in klines:
            try:
                ts = int(k[0])
                o = float(k[1])
                h = float(k[2])
                l = float(k[3])
                c = float(k[4])
            except Exception:
                continue
            rows.append((ts, o, h, l, c))
        return rows

    def _draw(self, rows):
        if not rows or (not self.winfo_exists()):
            return

        import matplotlib.dates as mdates
        import matplotlib.patches as patches

        self.ax.clear()

        xs = [mdates.date2num(datetime.fromtimestamp(ts / 1000.0)) for ts, *_ in rows]

        if len(xs) >= 2:
            dx = sorted([xs[i+1] - xs[i] for i in range(len(xs)-1)])
            step = dx[len(dx)//2]
            width = step * 0.7
        else:
            width = 0.02

        for x, (ts, o, h, l, c) in zip(xs, rows):
            
            self.ax.vlines(x, l, h, linewidth=1)

          
            lower = min(o, c)
            height = abs(c - o)
            if height == 0:
                height = 1e-9

            up = (c >= o)
            face = "green" if up else "red"

            rect = patches.Rectangle(
                (x - width / 2, lower),
                width,
                height,
                facecolor=face,
                edgecolor=face,
                linewidth=1,
                alpha=0.6
            )
            self.ax.add_patch(rect)

        self.ax.xaxis_date()
        self.ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
        self.ax.tick_params(axis="x", rotation=15)

        self.ax.set_title(f"{self._display_symbol(self.symbol)} • {self.interval}")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    @staticmethod
    def _display_symbol(symbol: str) -> str:
        if symbol.endswith("USDT"):
            return f"{symbol[:-4]}/USDT"
        return symbol