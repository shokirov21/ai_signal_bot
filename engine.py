import requests
import json

class AITradingEngine:
    def __init__(self, twelve_api_key, gemini_api_key):
        self.twelve_api_key = twelve_api_key.strip()
        self.gemini_api_key = gemini_api_key.strip()
        self.twelve_url = "https://twelvedata.com"
        self.gemini_url = f"https://googleapis.com{self.gemini_api_key}"

    def fetch_candles(self, symbol, interval="15min", outputsize=100):
        params = {
            "symbol": symbol,
            "interval": interval,
            "outputsize": outputsize,
            "apikey": self.twelve_api_key
        }
        try:
            r = requests.get(self.twelve_url, params=params, timeout=12).json()
            if "values" not in r:
                return None, r.get("message", "Bozor ma'lumotlari topilmadi")
            candles = []
            for item in reversed(r["values"]):
                candles.append({
                    "time": item["datetime"],
                    "open": float(item["open"]),
                    "high": float(item["high"]),
                    "low": float(item["low"]),
                    "close": float(item["close"])
                })
            return candles, None
        except Exception as e:
            return None, str(e)

    def calculate_indicators(self, candles):
        closes = [c["close"] for c in candles]
        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]

        # 1. Klassik: EMA 50 va RSI 14
        k = 2 / (50 + 1)
        ema50 = closes[0]
        for price in closes[1:]:
            ema50 = price * k + ema50 * (1 - k)

        gains, losses = [], []
        for i in range(1, 15):
            diff = closes[-i] - closes[-i-1]
            if diff >= 0:
                gains.append(diff)
            else:
                losses.append(abs(diff))
        avg_gain = sum(gains) / 14 if gains else 0.00001
        avg_loss = sum(losses) / 14 if losses else 0.00001
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        # 2. SNR: Kuchli Support va Resistance (oxirgi 40 sham)
        resistance = max(highs[-40:])
        support = min(lows[-40:])

        # 3. SMC: FVG (Imbalance) va Order Block qidirish
        fvg_list = []
        ob_list = []
        for i in range(len(candles) - 15, len(candles) - 2):
            c1, c2, c3 = candles[i], candles[i+1], candles[i+2]
            if c3["low"] > c1["high"]:
                fvg_list.append(f"Bullish FVG ({c1['high']} - {c3['low']})")
                ob_list.append(f"Bullish OB ({c1['low']} - {c1['high']})")
            elif c3["high"] < c1["low"]:
                fvg_list.append(f"Bearish FVG ({c3['high']} - {c1['low']})")
                ob_list.append(f"Bearish OB ({c1['low']} - {c1['high']})")

        return {
            "current_price": closes[-1],
            "ema50": round(ema50, 5),
            "rsi": round(rsi, 2),
            "support": support,
            "resistance": resistance,
            "fvg": fvg_list[-1] if fvg_list else "Topilmadi",
            "ob": ob_list[-1] if ob_list else "Topilmadi",
            "last_10_candles": candles[-10:]
        }

    def ask_gemini(self, symbol, timeframe, tech_data):
        prompt = f"""
Sen professional SMC (Smart Money Concepts), SNR va Klassik texnik tahlil treyderisan.
Quyidagi {symbol} ({timeframe} taymfreym) bozor ma'lumotlarini chuqur tahlil qil:

- Joriy narx: {tech_data['current_price']}
- EMA 50: {tech_data['ema50']}
- RSI (14): {tech_data['rsi']}
- SNR Zonalar: Support = {tech_data['support']}, Resistance = {tech_data['resistance']}
- SMC Zonalar: {tech_data['ob']}, {tech_data['fvg']}
- Oxirgi 10 ta shamcha: {json.dumps(tech_data['last_10_candles'])}

Vazifa:
1. SMC (Order Block, FVG, likvidlik), SNR darajalari va Klassik indikatorlar bir-birini tasdiqlashini (Confluence) tekshir.
2. Agar aniq kirish nuqtasi bo'lsa BUY yoki SELL ber, xavfli yoki noaniq bo'lsa KUTISH degin.
3. Javobni faqat o'zbek tilida, aniq va lo'nda quyidagi shablonda yoz (ortiqcha so'z qo'shma):

📊 {symbol} ({timeframe})
🎯 SIGNAL: [BUY / SELL / KUTISH]
📍 Entry Zona: [narx oralig'i]
🛑 Stop Loss: [narx]
✅ Take Profit: [narx]
💡 Tahlil: [2 qatorlik qisqa asos]
"""
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2}
        }

        try:
            res = requests.post(self.gemini_url, json=payload, timeout=15).json()
            if "candidates" in res:
                return res["candidates"][0]["content"]["parts"][0]["text"]
            return f"❌ Gemini xatosi: {res.get('error', {}).get('message', 'Noma`lum xato')}"
        except Exception as e:
            return f"❌ Internet/API xatosi: {str(e)}"

    def run_analysis(self, symbol, timeframe="15min"):
        if not self.twelve_api_key or not self.gemini_api_key:
            return "⚠️ Iltimos, avval Sozlamalar (Settings) bo'limidan API kalitlarni kiriting!"
        
        candles, err = self.fetch_candles(symbol, timeframe)
        if err:
            return f"⚠️ {symbol} xatosi: {err}"
        
        tech_data = self.calculate_indicators(candles)
        return self.ask_gemini(symbol, timeframe, tech_data)

