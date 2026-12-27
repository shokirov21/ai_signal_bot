import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.storage.jsonstore import JsonStore
from kivy.clock import Clock
from kivy.core.window import Window

from engine import AITradingEngine

# Ilova foni (To'q ko'k-qora zamonaviy tema)
Window.clearcolor = (0.07, 0.09, 0.13, 1)

class SignalBotApp(App):
    def build(self):
        self.title = "AI SMC Signal Bot"
        self.store = JsonStore("api_keys.json")
        self.selected_tf = "15min"

        main_layout = BoxLayout(orientation="vertical", padding=15, spacing=10)

        # 1. Sarlavha
        header = Label(
            text="[b]AI TRADING TERMINAL (SMC + SNR + GEMINI)[/b]",
            markup=True,
            size_hint_y=None,
            height=40,
            color=(0.2, 0.8, 1, 1),
            font_size="16sp"
        )
        main_layout.add_widget(header)

        # 2. API Kalitlarni kiritish bo'limi
        keys_box = BoxLayout(orientation="vertical", size_hint_y=None, height=130, spacing=5)
        
        saved_twelve = self.store.get("keys")["twelve"] if self.store.exists("keys") else ""
        saved_gemini = self.store.get("keys")["gemini"] if self.store.exists("keys") else ""

        self.twelve_input = TextInput(
            text=saved_twelve,
            hint_text="Twelve Data API Key kiriting...",
            multiline=False,
            background_color=(0.15, 0.18, 0.25, 1),
            foreground_color=(1, 1, 1, 1)
        )
        self.gemini_input = TextInput(
            text=saved_gemini,
            hint_text="Gemini AI API Key kiriting...",
            multiline=False,
            background_color=(0.15, 0.18, 0.25, 1),
            foreground_color=(1, 1, 1, 1)
        )
        save_btn = Button(
            text="Kalitlarni Saqlash",
            size_hint_y=None,
            height=38,
            background_color=(0.1, 0.6, 0.3, 1)
        )
        save_btn.bind(on_press=self.save_keys)

        keys_box.add_widget(self.twelve_input)
        keys_box.add_widget(self.gemini_input)
        keys_box.add_widget(save_btn)
        main_layout.add_widget(keys_box)

        # 3. Taymfreym tanlash tugmalari
        tf_layout = BoxLayout(size_hint_y=None, height=40, spacing=5)
        self.tf_buttons = {}
        for tf in ["5min", "15min", "1h", "4h"]:
            btn = Button(
                text=tf,
                background_color=(0.2, 0.5, 0.8, 1) if tf == self.selected_tf else (0.2, 0.23, 0.3, 1)
            )
            btn.bind(on_press=self.select_timeframe)
            self.tf_buttons[tf] = btn
            tf_layout.add_widget(btn)
        main_layout.add_widget(tf_layout)

        # 4. Aktivlar (Juftliklar) tugmalari
        pairs_label = Label(text="Tahlil qilish uchun juftlikni bosing:", size_hint_y=None, height=25, color=(0.8, 0.8, 0.8, 1))
        main_layout.add_widget(pairs_label)

        pairs_grid = GridLayout(cols=3, size_hint_y=None, height=90, spacing=6)
        pairs = ["XAU/USD", "BTC/USD", "EUR/USD", "GBP/USD", "USD/JPY", "ETH/USD"]
        for pair in pairs:
            btn = Button(
                text=pair,
                bold=True,
                background_color=(0.15, 0.35, 0.55, 1)
            )
            btn.bind(on_press=self.start_analysis)
            pairs_grid.add_widget(btn)
        main_layout.add_widget(pairs_grid)

        # 5. Natija oynasi (Scroll qilinadigan)
        scroll = ScrollView()
        self.result_label = Label(
            text="Tayyor. API kalitlarni saqlang va yuqoridagi juftliklardan birini tanlang...",
            size_hint_y=None,
            halign="left",
            valign="top",
            padding=(10, 10),
            color=(0.95, 0.95, 0.95, 1),
            font_size="15sp"
        )
        self.result_label.bind(texture_size=self.result_label.setter("size"))
        self.result_label.bind(width=lambda *x: self.result_label.setter("text_size")(self.result_label, (self.result_label.width, None)))
        scroll.add_widget(self.result_label)
        main_layout.add_widget(scroll)

        return main_layout

    def save_keys(self, instance):
        self.store.put("keys", twelve=self.twelve_input.text, gemini=self.gemini_input.text)
        self.result_label.text = "✅ API kalitlar muvaffaqiyatli saqlandi! Endi juftlikni tanlang."

    def select_timeframe(self, instance):
        self.selected_tf = instance.text
        for tf, btn in self.tf_buttons.items():
            btn.background_color = (0.2, 0.5, 0.8, 1) if tf == self.selected_tf else (0.2, 0.23, 0.3, 1)

    def start_analysis(self, instance):
        symbol = instance.text
        self.result_label.text = f"⏳ {symbol} ({self.selected_tf}) bozori yuklanmoqda va Gemini AI tahlil qilmoqda...\nIltimos kuting..."
        # Ilova qotib qolmasligi uchun fonda ishga tushiramiz
        threading.Thread(target=self.run_worker, args=(symbol, self.selected_tf), daemon=True).start()

    def run_worker(self, symbol, tf):
        engine = AITradingEngine(self.twelve_input.text, self.gemini_input.text)
        report = engine.run_analysis(symbol, tf)
        Clock.schedule_once(lambda dt: self.update_result(report))

    def update_result(self, text):
        self.result_label.text = text

if __name__ == "__main__":
    SignalBotApp().run()

