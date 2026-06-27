from flask import Flask, jsonify, render_template
import yfinance as yf
import threading
import time
from datetime import datetime, timezone

app = Flask(__name__)

STOCKS = [
    {"symbol": "RELIANCE.NS", "name": "Reliance Industries", "short": "RELIANCE"},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank", "short": "HDFCBANK"},
    {"symbol": "TCS.NS", "name": "Tata Consultancy Services", "short": "TCS"},
    {"symbol": "INFY.NS", "name": "Infosys", "short": "INFY"},
    {"symbol": "LT.NS", "name": "Larsen & Toubro", "short": "L&T"},
]

_cache = {"prices": [], "updated_at": None}
_lock = threading.Lock()


def fetch_prices():
    prices = []
    for s in STOCKS:
        try:
            ticker = yf.Ticker(s["symbol"])
            fi = ticker.fast_info
            price = fi.last_price
            prev = fi.previous_close
            if price is None or prev is None:
                continue
            change = float(price) - float(prev)
            change_pct = (change / float(prev)) * 100
            prices.append({
                "symbol": s["short"],
                "name": s["name"],
                "price": round(float(price), 2),
                "change": round(change, 2),
                "change_pct": round(change_pct, 2),
            })
        except Exception as e:
            print(f"[{s['short']}] fetch error: {e}", flush=True)
    return prices


def background_updater():
    while True:
        try:
            prices = fetch_prices()
            if prices:
                with _lock:
                    _cache["prices"] = prices
                    _cache["updated_at"] = datetime.now(timezone.utc).isoformat()
                print(f"[updater] refreshed {len(prices)} stocks", flush=True)
        except Exception as e:
            print(f"[updater] error: {e}", flush=True)
        time.sleep(10)


# Start background thread when module is imported (gunicorn --workers 1)
_thread = threading.Thread(target=background_updater, daemon=True)
_thread.start()


@app.route("/api/prices")
def api_prices():
    with _lock:
        return jsonify({"prices": _cache["prices"], "updated_at": _cache["updated_at"]})


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
