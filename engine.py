import urllib.request, urllib.parse, ssl
import json

class ProTradingEngine:
    def __init__(self, twelve_api_key, gemini_api_key):
        self.twelve_api_key = twelve_api_key.strip()
        self.gemini_api_key = gemini_api_key.strip()
        self.twelve_url = "https://twelvedata.com"
        self.gemini_url = f"https://googleapis.com{self.gemini_api_key}"

    def fetch_candles(self, symbol, interval="15min", outputsize=80):
        params = {
            "symbol": symbol,
            "interval": interval,
            "outputsize": outputsize,
            "apikey": self.twelve_api_key
        }
        try:
            ctx = ssl._create_unverified_context()
            full_url = f"{self.twelve_url}?{urllib.parse.urlencode(params)}"
            req = urllib.request.urlopen(full_url, timeout=12, context=ctx)
            r = json.loads(req.read().decode("utf-8"))
            if "values" not in r:
                return None, r.get("message", "Bozor ma'lumotlari kelmadi")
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

    def deep_technical_analysis(self, candles):
        closes = [c["close"] for c in candles]
        highs = [c["high"] for c in candles]
        lows = [c["low"] for c in candles]
        current_price = closes[-1]

        # 1. KLASSIK: EMA 20, EMA 50 va RSI 14
        def calc_ema(data, period):
            k = 2 / (period + 1)
            ema = data[0]
            for p in data[1:]:
                ema = p * k + ema * (1 - k)
            return ema

        ema20 = calc_ema(closes[-30:], 20)
        ema50 = calc_ema(closes, 50)

        gains, losses = [], []
        for i in range(1, 15):
            diff = closes[-i] - closes[-i-1]
            if diff >= 0: gains.append(diff)
            else: losses.append(abs(diff))
        rs = (sum(gains)/14 if gains else 0.00001) / (sum(losses)/14 if losses else 0.00001)
        rsi = round(100 - (100 / (1 + rs)), 2)

        # 2. SNR (Support & Resistance)
        res_level = max(highs[-45:])
        sup_level = min(lows[-45:])

        # 3. FIBONACCI RETRACEMENT (Golden Zone 0.5 - 0.618 - 0.786)
        swing_high = max(highs[-35:])
        swing_low = min(lows[-35:])
        diff = swing_high - swing_low
        is_uptrend = closes[-1] > ema50
        if is_uptrend:
            fib_50 = round(swing_high - diff * 0.50, 5)
            fib_618 = round(swing_high - diff * 0.618, 5)
            fib_786 = round(swing_high - diff * 0.786, 5)
        else:
            fib_50 = round(swing_low + diff * 0.50, 5)
            fib_618 = round(swing_low + diff * 0.618, 5)
            fib_786 = round(swing_low + diff * 0.786, 5)

        # 4. SMC: CHoCH / BOS, Order Block (OB) va FVG
        structure = "BOS (Trend davomi)" if (closes[-1] > max(highs[-15:-2]) or closes[-1] < min(lows[-15:-2])) else "CHoCH (Struktura o'zgarishi kutilmoqda)"
        
        fvg_box = None
        ob_box = None
        for i in range(len(candles) - 18, len(candles) - 2):
            c1, c2, c3 = candles[i], candles[i+1], candles[i+2]
            if c3["low"] > c1["high"]:
                fvg_box = {"type": "BULLISH", "top": c3["low"], "bottom": c1["high"]}
                ob_box = {"type": "BULLISH", "top": c1["high"], "bottom": c1["low"]}
            elif c3["high"] < c1["low"]:
                fvg_box = {"type": "BEARISH", "top": c1["low"], "bottom": c3["high"]}
                ob_box = {"type": "BEARISH", "top": c1["high"], "bottom": c1["low"]}

        # 5. PRICE ACTION: Doji va Impuls shamlar
        last_c = candles[-1]
        body = abs(last_c["close"] - last_c["open"])
        full_range = max(last_c["high"] - last_c["low"], 0.00001)
        avg_range = sum([c["high"] - c["low"] for c in candles[-10:-1]]) / 9

        candle_pattern = "Oddiy sham"
        if body / full_range < 0.15:
            candle_pattern = "DOJI (Bozor ikkilanishi / Burilish belgisi)"
        elif full_range > avg_range * 1.6 and body / full_range > 0.65:
            candle_pattern = "KUCHLI IMPULS (Yirik o'yinchilar kirishi)"

        return {
            "current_price": current_price,
            "ema20": round(ema20, 5),
            "ema50": round(ema50, 5),
            "rsi": rsi,
            "support": sup_level,
            "resistance": res_level,
            "fib_50": fib_50,
            "fib_618": fib_618,
            "fib_786": fib_786,
            "structure": structure,
            "fvg": fvg_box,
            "ob": ob_box,
            "pattern": candle_pattern,
            "candles": candles
        }

    def ask_gemini_pro(self, symbol, mode, timeframe, data):
        prompt = f"""
Sen institutsional darajadagi treyder va texnik tahlilchi AI san.
Rejim: {mode} | Aktiv: {symbol} | Taymfreym: {timeframe}

Bozor ma'lumotlari:
- Joriy narx: {data['current_price']}
- Trend (EMA 20/50): EMA20={data['ema20']}, EMA50={data['ema50']} | RSI={data['rsi']}
- Struktura (SMC): {data['structure']}
- Order Block: {data['ob']} | FVG: {data['fvg']}
- Fibonacci Golden Zone: 0.5={data['fib_50']}, 0.618={data['fib_618']}, 0.786={data['fib_786']}
- SNR Darajalar: Support={data['support']}, Resistance={data['resistance']}
- Oxirgi shamcha xarakteri: {data['pattern']}

Vazifa:
{mode} savdo uslubiga mos ravishda barcha strategiyalarni (SMC + Fibonacci + SNR + Price Action + Klassik) birlashtir.
Faqat o'zbek tilida, aniq va qisqa formatda javob ber (raqamlarni aniq yoz):

SIGNAL: [BUY / SELL / KUTISH]
ENTRY: [aniq narx]
SL: [aniq Stop Loss narxi]
TP: [aniq Take Profit narxi]
MANTIQ: [3 qatorlik kuchli SMC, Fibonacci va Price Action asoslangan tahlil]
"""
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.15}
        }
        try:
            ctx = ssl._create_unverified_context()
            data_bytes = json.dumps(payload).encode("utf-8")
            req_obj = urllib.request.Request(self.gemini_url, data=data_bytes, headers={"Content-Type": "application/json"})
            res = json.loads(urllib.request.urlopen(req_obj, timeout=15, context=ctx).read().decode("utf-8"))
            if "candidates" in res:
                return res["candidates"][0]["content"]["parts"][0]["text"]
            return f"SIGNAL: XATO\nMANTIQ: {res.get('error', {}).get('message', 'API xatosi')}"
        except Exception as e:
            return f"SIGNAL: XATO\nMANTIQ: Internet aloqasi yo'q ({str(e)})"

