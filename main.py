import threading
import re
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Line, RoundedRectangle
from kivy.storage.jsonstore import JsonStore
from kivy.clock import Clock
from kivy.core.window import Window

from engine import ProTradingEngine

Window.clearcolor = (0.04, 0.06, 0.09, 1)

class LiveChartWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.candles = []
        self.analysis = None
        self.trade_levels = {}
        self.bind(pos=self.redraw, size=self.redraw)

    def update_data(self, candles, analysis=None, trade_levels=None):
        self.candles = candles[-45:] if candles else []
        if analysis:
            self.analysis = analysis
        if trade_levels:
            self.trade_levels = trade_levels
        self.redraw()

    def redraw(self, *args):
        self.canvas.clear()
        with self.canvas:
            # Grafik foni va ramkasi
            Color(0.07, 0.09, 0.14, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[12])
            Color(0.15, 0.22, 0.32, 1)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, 12), width=1.2)

            if not self.candles:
                return

            pad_x, pad_y = 15, 20
            chart_w = self.width - pad_x * 2
            chart_h = self.height - pad_y * 2

            all_highs = [c["high"] for c in self.candles]
            all_lows = [c["low"] for c in self.candles]
            
            # Entry/SL/TP larni ham masshtabga kiritamiz
            for val in self.trade_levels.values():
                if val:
                    all_highs.append(val)
                    all_lows.append(val)

            max_p = max(all_highs)
            min_p = min(all_lows)
            price_range = max(max_p - min_p, 0.00001)

            def price_to_y(p):
                return self.y + pad_y + ((p - min_p) / price_range) * chart_h

            # 1. Orqa fon setkasi (Grid)
            Color(0.12, 0.16, 0.24, 0.6)
            for i in range(1, 5):
                gy = self.y + pad_y + (chart_h / 5) * i
                Line(points=[self.x + pad_x, gy, self.x + self.width - pad_x, gy], width=1)

            # 2. SMC Order Block va Fibonacci chizish
            if self.analysis:
                ob = self.analysis.get("ob")
                if ob:
                    y1 = price_to_y(ob["bottom"])
                    y2 = price_to_y(ob["top"])
                    Color(0.4, 0.2, 0.8, 0.25) if ob["type"] == "BULLISH" else Color(0.8, 0.3, 0.1, 0.25)
                    Rectangle(pos=(self.x + pad_x, min(y1, y2)), size=(chart_w, max(abs(y2 - y1), 4)))

                # Fibonacci 0.618 Golden Zone chizig'i
                fib618 = self.analysis.get("fib_618")
                if fib618:
                    fy = price_to_y(fib618)
                    Color(1, 0.8, 0.1, 0.7)
                    Line(points=[self.x + pad_x, fy, self.x + self.width - pad_x, fy], width=1.1, dash_length=6, dash_offset=4)

            # 3. Shamchalar (Candlesticks) chizish
            n = len(self.candles)
            step_x = chart_w / max(n, 1)
            candle_w = max(step_x * 0.65, 3)

            for i, c in enumerate(self.candles):
                cx = self.x + pad_x + i * step_x + step_x / 2
                y_open = price_to_y(c["open"])
                y_close = price_to_y(c["close"])
                y_high = price_to_y(c["high"])
                y_low = price_to_y(c["low"])

                is_bull = c["close"] >= c["open"]
                if is_bull:
                    Color(0.0, 0.9, 0.55, 1)  # Neon yashil
                else:
                    Color(1.0, 0.25, 0.35, 1)  # Neon qizil

                # Fitil (Wick)
                Line(points=[cx, y_low, cx, y_high], width=1.1)
                # Tana (Body)
                body_bottom = min(y_open, y_close)
                body_h = max(abs(y_close - y_open), 2)
                Rectangle(pos=(cx - candle_w / 2, body_bottom), size=(candle_w, body_h))

            # 4. AI Entry, SL va TP chiziqlari
            if self.trade_levels.get("entry"):
                ey = price_to_y(self.trade_levels["entry"])
                Color(0.1, 0.85, 1.0, 0.95)
                Line(points=[self.x + pad_x, ey, self.x + self.width - pad_x, ey], width=1.6)

            if self.trade_levels.get("sl"):
                sly = price_to_y(self.trade_levels["sl"])
                Color(1.0, 0.2, 0.2, 0.95)
                Line(points=[self.x + pad_x, sly, self.x + self.width - pad_x, sly], width=1.5)

            if self.trade_levels.get("tp"):
                tpy = price_to_y(self.trade_levels["tp"])
                Color(0.1, 1.0, 0.4, 0.95)
                Line(points=[self.x + pad_x, tpy, self.x + self.width - pad_x, tpy], width=1.5)


class ProSignalApp(App):
    def build(self):
        self.title = "AI Institutional Terminal"
        self.store = JsonStore("pro_keys.json")
        self.mode = "SCALPING"
        self.selected_tf = "5min"
        self.current_symbol = "XAU/USD"
        self.live_event = None

        root = BoxLayout(orientation="vertical", padding=12, spacing=8)

        # 1. Yuqori Header
        header = Label(
            text="[b][color=#00E5FF]⚡ NEXUS AI[/color] [color=#FFFFFF]QUANT TERMINAL[/color][/b]",
            markup=True,
            size_hint_y=None,
            height=34,
            font_size="17sp"
        )
        root.add_widget(header)

        # 2. API Kalitlar (Ixcham panel)
        keys_row = BoxLayout(size_hint_y=None, height=38, spacing=6)
        saved_tw = self.store.get("keys")["twelve"] if self.store.exists("keys") else ""
        saved_gm = self.store.get("keys")["gemini"] if self.store.exists("keys") else ""

        self.tw_input = TextInput(text=saved_tw, hint_text="TwelveData Key", multiline=False, font_size="12sp", background_color=(0.1, 0.13, 0.19, 1), foreground_color=(1,1,1,1))
        self.gm_input = TextInput(text=saved_gm, hint_text="Gemini API Key", multiline=False, font_size="12sp", background_color=(0.1, 0.13, 0.19, 1), foreground_color=(1,1,1,1))
        save_btn = Button(text="💾", size_hint_x=None, width=45, background_color=(0.0, 0.65, 0.4, 1))
        save_btn.bind(on_press=self.save_keys)

        keys_row.add_widget(self.tw_input)
        keys_row.add_widget(self.gm_input)
        keys_row.add_widget(save_btn)
        root.add_widget(keys_row)

        # 3. SCALPING va SWING rejim tugmalari
        mode_row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        self.scalp_btn = Button(text="⚡ SCALPING (M1-M15)", bold=True, background_color=(0.0, 0.6, 0.85, 1))
        self.swing_btn = Button(text="🌊 SWING (H1-H4)", bold=True, background_color=(0.14, 0.18, 0.25, 1))
        self.scalp_btn.bind(on_press=lambda x: self.set_mode("SCALPING"))
        self.swing_btn.bind(on_press=lambda x: self.set_mode("SWING"))
        mode_row.add_widget(self.scalp_btn)
        mode_row.add_widget(self.swing_btn)
        root.add_widget(mode_row)

        # 4. Taymfreym tugmalari (M1, M5, M15, H1, H4)
        tf_row = BoxLayout(size_hint_y=None, height=34, spacing=5)
        self.tf_map = {"M1": "1min", "M5": "5min", "M15": "15min", "H1": "1h", "H4": "4h"}
        self.tf_btns = {}
        for label_tf, api_tf in self.tf_map.items():
            b = Button(text=label_tf, font_size="13sp", bold=True, background_color=(0.15, 0.45, 0.75, 1) if api_tf == self.selected_tf else (0.12, 0.15, 0.22, 1))
            b.bind(on_press=self.change_tf)
            self.tf_btns[label_tf] = b
            tf_row.add_widget(b)
        root.add_widget(tf_row)

        # 5. JONLI HARAKATLANUVCHI GRAFIK (Canvas)
        self.chart = LiveChartWidget(size_hint_y=None, height=230)
        root.add_widget(self.chart)

        # 6. Juftliklar tugmalari
        pairs_grid = GridLayout(cols=3, size_hint_y=None, height=74, spacing=5)
        for pair in ["XAU/USD", "BTC/USD", "EUR/USD", "GBP/USD", "USD/JPY", "ETH/USD"]:
            pb = Button(text=pair, bold=True, font_size="13sp", background_color=(0.12, 0.22, 0.35, 1))
            pb.bind(on_press=self.trigger_analysis)
            pairs_grid.add_widget(pb)
        root.add_widget(pairs_grid)

        # 7. AI Tahlil va Signal Natijasi
        scroll = ScrollView()
        self.output_lbl = Label(
            text="⚡ Tayyor! Kalitlarni saqlang va aktivni bosing.\nGrafikda SMC OB (binafsha), Fibo 0.618 (sariq), Entry (moviy), SL (qizil) va TP (yashil) chiziladi.",
            size_hint_y=None,
            halign="left",
            valign="top",
            padding=(8, 8),
            color=(0.92, 0.96, 1, 1),
            font_size="14sp"
        )
        self.output_lbl.bind(texture_size=self.output_lbl.setter("size"))
        self.output_lbl.bind(width=lambda *x: self.output_lbl.setter("text_size")(self.output_lbl, (self.output_lbl.width, None)))
        scroll.add_widget(self.output_lbl)
        root.add_widget(scroll)

        return root

    def save_keys(self, instance):
        self.store.put("keys", twelve=self.tw_input.text, gemini=self.gm_input.text)
        self.output_lbl.text = "✅ Kalitlar saqlandi! Endi aktiv tugmasini bosing."

    def set_mode(self, mode):
        self.mode = mode
        if mode == "SCALPING":
            self.scalp_btn.background_color = (0.0, 0.6, 0.85, 1)
            self.swing_btn.background_color = (0.14, 0.18, 0.25, 1)
            self.select_tf_by_label("M5")
        else:
            self.swing_btn.background_color = (0.55, 0.25, 0.85, 1)
            self.scalp_btn.background_color = (0.14, 0.18, 0.25, 1)
            self.select_tf_by_label("H1")

    def select_tf_by_label(self, lbl):
        self.selected_tf = self.tf_map[lbl]
        for k, btn in self.tf_btns.items():
            btn.background_color = (0.15, 0.45, 0.75, 1) if k == lbl else (0.12, 0.15, 0.22, 1)

    def change_tf(self, instance):
        self.select_tf_by_label(instance.text)
        self.start_worker(self.current_symbol)

    def trigger_analysis(self, instance):
        self.current_symbol = instance.text
        self.start_worker(self.current_symbol)

    def start_worker(self, symbol):
        self.output_lbl.text = f"🔄 {symbol} ({self.mode} | {self.selected_tf}) chuqur tahlil qilinmoqda...\nSMC, Fibonacci, CHoCH, Doji/Impuls va Gemini AI ishlamoqda..."
        threading.Thread(target=self.process_market, args=(symbol, self.selected_tf, self.mode), daemon=True).start()

        # Jonli grafik yangilanishini yoqish (har 12 soniyada shamlar qimirlaydi)
        if self.live_event:
            self.live_event.cancel()
        self.live_event = Clock.schedule_interval(lambda dt: threading.Thread(target=self.refresh_live_candles, daemon=True).start(), 12)

    def refresh_live_candles(self):
        if not self.tw_input.text.strip():
            return
        eng = ProTradingEngine(self.tw_input.text, self.gm_input.text)
        candles, err = eng.fetch_candles(self.current_symbol, self.selected_tf, outputsize=50)
        if candles:
            Clock.schedule_once(lambda dt: self.chart.update_data(candles))

    def parse_levels(self, text):
        levels = {}
        for key, pattern in [("entry", r"ENTRY:\s*([0-9.]+)"), ("sl", r"SL:\s*([0-9.]+)"), ("tp", r"TP:\s*([0-9.]+)")]:
            m = re.search(pattern, text)
            if m:
                try:
                    levels[key] = float(m.group(1))
                except ValueError:
                    pass
        return levels

    def process_market(self, symbol, tf, mode):
        eng = ProTradingEngine(self.tw_input.text, self.gm_input.text)
        candles, err = eng.fetch_candles(symbol, tf, outputsize=80)
        if err:
            Clock.schedule_once(lambda dt: setattr(self.output_lbl, "text", f"⚠️ Xatolik: {err}"))
            return

        analysis = eng.deep_technical_analysis(candles)
        ai_text = eng.ask_gemini_pro(symbol, mode, tf, analysis)
        levels = self.parse_levels(ai_text)

        full_report = (
            f"📌 {symbol} | {mode} ({tf}) | Narx: {analysis['current_price']}\n"
            f"📐 Fibo 0.618: {analysis['fib_618']} | RSI: {analysis['rsi']}\n"
            f"🕯 Sham: {analysis['pattern']}\n"
            f"----------------------------------------\n"
            f"{ai_text}"
        )

        def ui_update(dt):
            self.chart.update_data(candles, analysis, levels)
            self.output_lbl.text = full_report

        Clock.schedule_once(ui_update)

if __name__ == "__main__":
    ProSignalApp().run()

