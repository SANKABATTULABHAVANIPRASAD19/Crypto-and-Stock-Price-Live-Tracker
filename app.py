import streamlit as st
import yfinance as yf
import requests
import plotly.graph_objs as go
from datetime import datetime
import csv
import os
from pygame import mixer

# === CONFIG ===
CSV_FILE = "price_history.csv"
ALERT_SOUND = "alert.mp3"  # use any mp3 file

# === SETUP ===
st.set_page_config(layout="wide")
st.title("🚀 Crypto & Stock Live Tracker with Alerts & Logging")

# Function to play alert sound using pygame
def play_alert_sound():
    mixer.init()
    mixer.music.load(ALERT_SOUND)
    mixer.music.play()

col1, col2 = st.columns(2)

# --- Cryptocurrency Section ---
with col1:
    st.subheader("🔄 Crypto Tracker")
    coins = {
        "Bitcoin": "bitcoin",
        "Ethereum": "ethereum",
        "Dogecoin": "dogecoin",
        "Solana": "solana",
        "Cardano": "cardano"
    }
    selected_crypto = st.selectbox("Choose Cryptocurrency", list(coins.keys()))
    currency = st.selectbox("Currency", ["usd", "inr", "eur"])
    crypto_id = coins[selected_crypto]

    def get_crypto_price():
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={crypto_id}&vs_currencies={currency}"
        response = requests.get(url)
        data = response.json()
        if crypto_id in data and currency in data[crypto_id]:
            return data[crypto_id][currency]
        else:
            st.error(f"API Error: Could not get price for {selected_crypto}")
            st.stop()

    def get_crypto_history():
        url = f"https://api.coingecko.com/api/v3/coins/{crypto_id}/market_chart"
        params = {"vs_currency": currency, "days": "1", "interval": "minutely"}
        response = requests.get(url, params=params)
        data = response.json()
        prices = data.get("prices", [])
        times = [datetime.fromtimestamp(p[0] / 1000.0) for p in prices]
        values = [p[1] for p in prices]
        return times, values

    crypto_price = get_crypto_price()
    st.metric(f"{selected_crypto} Price", f"{crypto_price} {currency.upper()}")

    alert_price_crypto = st.number_input("Set Crypto Alert Price", value=0.0)

    if alert_price_crypto > 0 and crypto_price >= alert_price_crypto:
        st.warning("🔔 Crypto Alert Triggered!")
        play_alert_sound()

# --- Stock Section ---
with col2:
    st.subheader("📈 Stock Tracker")
    stock_options = ["AAPL", "TCS.NS", "GOOGL", "MSFT", "AMZN", "INFY.NS", "TSLA", "RELIANCE.NS"]
    stock_symbol = st.selectbox("Select Stock Symbol", stock_options, index=0)

    is_usd_stock = not stock_symbol.endswith(".NS")
    current_stock_price = 0
    price_in_inr = 0

    try:
        ticker = yf.Ticker(stock_symbol)
        stock_data = ticker.history(period="1d", interval="1m")
        if not stock_data.empty:
            current_stock_price = stock_data['Close'].iloc[-1]

            if is_usd_stock:
                try:
                    forex_url = "https://api.exchangerate-api.com/v4/latest/USD"
                    forex_data = requests.get(forex_url).json()
                    usd_to_inr = forex_data['rates']['INR']
                    price_in_inr = current_stock_price * usd_to_inr
                    st.metric(f"{stock_symbol} Price", f"₹{price_in_inr:.2f}")
                except:
                    st.error("⚠ Error fetching USD to INR exchange rate.")
                    st.metric(f"{stock_symbol} Price (USD)", f"${current_stock_price:.2f}")
            else:
                price_in_inr = current_stock_price
                st.metric(f"{stock_symbol} Price", f"₹{current_stock_price:.2f}")

            alert_price_stock = st.number_input("Set Stock Alert Price", value=0.0)

            if alert_price_stock > 0 and price_in_inr >= alert_price_stock:
                st.warning("🔔 Stock Alert Triggered!")
                play_alert_sound()

        else:
            st.error("⚠ No data found.")
    except Exception as e:
        st.error(f"Error: {e}")

# --- Save to CSV ---
def log_price():
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    price_logged = price_in_inr
    row = [now, selected_crypto, crypto_price, stock_symbol, price_logged]
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Time", "Crypto", "Crypto_Price", "Stock", "Stock_Price_INR"])
        writer.writerow(row)

log_price()

# --- Combined Chart ---
st.subheader("📈 Combined Trend (Crypto + Stock)")

if selected_crypto and stock_symbol and not stock_data.empty:
    try:
        crypto_times, crypto_prices = get_crypto_history()

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=stock_data.index,
            y=stock_data['Close'] * (usd_to_inr if is_usd_stock else 1),
            name=f"{stock_symbol.upper()} Price (INR)",
            line=dict(color='blue')
        ))
        fig.add_trace(go.Scatter(
            x=crypto_times,
            y=crypto_prices,
            name=f"{selected_crypto} Price ({currency.upper()})",
            line=dict(color='orange')
        ))

        fig.update_layout(
            title="Live Trends",
            xaxis_title='Time',
            yaxis_title='Price',
            legend=dict(x=0, y=1),
            margin=dict(l=40, r=40, t=60, b=40)
        )
        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(f"Chart update error: {e}")

# --- Footer ---
st.markdown("---")
st.caption("Live tracker with price alerts, logging & combined trend chart | Powered by Streamlit")
# --- Footer ---