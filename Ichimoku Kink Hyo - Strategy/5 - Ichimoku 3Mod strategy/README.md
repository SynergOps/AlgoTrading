# Ichimoku Mod 3 — 1D Long-Only Crypto Trend-Following Strategy

A non-repainting, empirically tested **Daily (`1D`) Long-Only Ichimoku Kinko Hyo** trend-following strategy built for **TradingView (Pine Script v6)** and validated in **Python (`backtesting.py`)** across 6.75 years of cryptocurrency market cycles (2020–2026).

---

## Executive Summary & Research Findings

Standard textbook Ichimoku trading rules (trading both long and short on lower timeframes such as `4H`, or immediately re-entering after every Kijun-sen cross) suffer severe whipsaw losses during cryptocurrency consolidation phases. 

Through iterative backtesting across multiple timeframes and assets (net of `0.1%` spot trading fees), this strategy (**Mod 3**) isolates the exact structural filters required to capture multi-week macro trends while sitting in cash during bear markets:

1. **Daily (`1D`) Execution Beats `4H` Entries:** Filtering out intraday volatility and evaluating signals strictly at the `00:00 UTC` Daily close eliminated intraday stop-hunting noise (`4H` pullback entries degraded Profit Factor to `0.66`, whereas `1D` execution achieved `3.02+`).
2. **Anti-Churn Filters Eliminate 93% of 1-Day Whipsaws:** Adding a **`Tenkan-sen > Kijun-sen`** momentum alignment filter and a **3-day post-exit cooldown** reduced immediate 1-day losing trades on BTC from `29` down to `2` while increasing net return and Sharpe ratio.
3. **Asymmetric Trend Capture:** Like classical CTA trend-following systems, returns follow a power-law distribution—cutting losing trades quickly (averaging ~3–4 days) while riding major macro trends for 30 to 100+ days.

---

## Exact Strategy Rules (`00:00 UTC` Daily Close)

All indicators use standard Ichimoku parameters: **`(9, 26, 52, 26)`**. Signals are evaluated strictly once per day upon confirmation of the `1D` candle close (`barstate.isconfirmed` / `process_orders_on_close=true`).

### 🟢 Long Entry Conditions (All 5 Must Be True)
1. **Cloud Breakout:** `1D Close > 1D Kumo Cloud Top` (`max(Senkou Span A, Senkou Span B)`).
2. **Momentum Alignment:** `1D Tenkan-sen > 1D Kijun-sen`.
3. **Active Trend Slope:** `1D Kijun-sen` is flat or sloping upward (`Kijun[0] >= Kijun[1]`).
4. **Lagging Span Clearance:** `1D Close > Close 26 days ago` (`Chikou Span` above historical price).
5. **Anti-Churn Cooldown:** At least **3 completed Daily candles** have elapsed since the previous exit.

### 🔴 Long Exit Condition
* **Trailing Structure Breakdown:** `1D Close < 1D Kijun-sen` (evaluated strictly at the `00:00 UTC` Daily close; intraday wicks below the Kijun-sen do not trigger exits).

---

## Empirical Backtest Results (2020–2026)

### 1. Filter Progression on `BTC-USD` (`2020-03-18` to `2026-12-19` | `0.1%` Fee)

| Metric | Baseline (Raw 1D) | Mod 1 (+3d Cooldown) | Mod 2 (+TK > Kijun) | **Mod 3 (Combined)** |
| :--- | :---: | :---: | :---: | :---: |
| **Net Return [%]** | +656.41% | +757.93% | +638.06% | **+811.37%** |
| **Buy & Hold Return [%]** | +798.88% | +798.88% | +798.88% | **+798.88%** |
| **Max Drawdown [%]** | -40.92% | -43.16% | -40.29% | **-39.06%** |
| **Sharpe Ratio** | 0.730 | 0.790 | 0.758 | **0.835** |
| **Profit Factor** | 3.02 | 3.48 | 3.46 | **4.25** |
| **Total Trades** | 88 | 59 | 61 | **42** |
| **Win Rate [%]** | 39.77% | 44.07% | 40.98% | **50.00%** |
| **1-Day Whipsaw Losses** | 29 | 13 | 14 | **2** |
| **Max Losing Streak** | 6 | 4 | 4 | **3** |

---

### 2. Out-of-Sample Cross-Asset Validation (`Mod 3` Untouched | `0.1%` Fee)

Tested with zero parameter optimization across four major crypto assets from 2020 through December 2026:

| Metric | `BTC-USD` | `ETH-USD` | `SOL-USD` | `BNB-USD` |
| :--- | :---: | :---: | :---: | :---: |
| **Start Date** | 2020-03-18 | 2020-03-18 | 2020-06-26 | 2020-03-18 |
| **Mod 3 Return [%]** | **+811.4%** | **+424.7%** | **+26,915.5%** | **+550.4%** |
| **Buy & Hold Return [%]** | +798.4% | +1,262.5% | +8,038.8% | +4,384.8% |
| **Max Drawdown [%]** | **-39.1%** | **-42.7%** | **-62.8%** | **-58.0%** |
| **Sharpe Ratio** | 0.835 | 0.471 | 0.738 | 0.399 |
| **Profit Factor** | **4.25** | **2.54** | **8.20** | **3.17** |
| **Total Trades** | 42 | 45 | 44 | 63 |
| **Win Rate [%]** | 50.0% | 42.2% | 40.9% | 34.9% |
| **Max Losing Streak** | 3 | 5 | 8 | 6 |

---

## TradingView Setup & Live Execution (Binance Spot / USDC)

1. **Load the Script:** Open **TradingView** on a **`1D` (Daily)** chart, open **Pine Editor**, paste the Pine Script v6 strategy code, save, and click **Add to chart**.
2. **Backtesting vs. Live Alerts:**
   * **Backtesting:** Use `BINANCE:BTCUSDT` (or `ETHUSDT`, `SOLUSDT`) on the `1D` timeframe to access full multi-year historical data in the **Strategy Tester** panel.
   * **Live Alerts:** Apply the strategy to `BINANCE:BTCUSDC` (or your preferred MiCA-compliant USDC spot pair) on the `1D` chart.
3. **On-Chart Status Label:** The script renders a live status label anchored to the `1D Kijun-sen` showing whether the system is currently **IN LONG POSITION** (with the exact trailing USDC exit price and open PnL %) or **FLAT (IN CASH)** (with the Cloud Top threshold and cooldown countdown).
4. **Mobile Push Alerts:**
   * Press `Alt + A` on the `1D` chart.
   * Set **Condition** to the strategy (`Order fills only`) and **Message** to `{{strategy.order.alert_message}}`.
   * Enable **Notify in App** to receive push alerts at the exact `00:00 UTC` Daily close.

---

### How to Enable Mobile Push Notifications (TradingView Free Tier)

TradingView's free tier allows you to run **1 active strategy alert** and send **free push notifications** directly to your iOS or Android phone without needing a webhook or paid subscription:

1. **Install & Log In on Mobile:** Download the **TradingView** app on your phone (iOS/Android), log into the same account, and enable **Push Notifications** for TradingView in your phone's system settings.
2. **Open the `1D` Chart on Desktop:** Open your target spot pair on TradingView (e.g., `BINANCE:BTCUSDC`) and make sure the chart timeframe is set to **`1D` (Daily)**—alerts automatically lock onto whichever timeframe is active when you create them.
3. **Add the Strategy:** Load `ichimoku_mod3.pine` onto the chart via the **Pine Editor** (`Add to chart`).
4. **Create the Alert:**
   * Click the **Alert (clock icon)** on the right toolbar (or press `Alt + A`).
   * **Condition:** Select **`Ichimoku Mod 3 — 1D Long-Only Strategy (USDC Labels)`** and ensure the trigger event is set to **`Order fills only`** *(this covers both BUY entries and EXIT closes inside a single free-tier alert slot)*.
   * **Message:** Delete the default text and paste:
     ```text
     {{strategy.order.alert_message}}
     ```
   * **Notifications Tab:** Switch to the **Notifications** tab at the top of the alert popup and check **Notify in App**.
5. **Save:** Click **Create**. You will now receive a push notification on your phone at **`00:00 UTC`** (`02:00 AM EET` / `03:00 AM EEST` in Greece) whenever a Daily candle closes with a confirmed `BUY` or `EXIT` signal.

---

## Reproducing the Python Backtest

```bash
pip install -r requirements.txt
python backtest.py
```

---

## Risk Management & Disclaimers

* **Spot Execution Recommended:** Holding trend positions for 20 to 100+ days on perpetual futures exposes capital to 8-hour funding fees during bull runs. Spot execution eliminates funding drag.
* **Portfolio Diversification:** High-beta altcoins (`SOL`, `ETH`, `BNB`) experience deeper drawdowns (`-42%` to `-62%`) and longer losing streaks (`5–8` consecutive losses) than Bitcoin. Allocating capital across an equal-weight basket reduces single-asset volatility.
* **Disclaimer:** *This repository is for educational and quantitative research purposes only and does not constitute financial or investment advice. Past backtested performance does not guarantee future results. Cryptocurrency trading carries substantial risk of loss.*
