# Ichimoku Mod 3 — 1D Long-Only Crypto Trend-Following Strategy

A non-repainting, **Daily (`1D`) Long-Only Ichimoku Kinko Hyo** trend-following strategy built for **TradingView (Pine Script v6)** and tested in **Python (`backtesting.py` via `FractionalBacktest`)** across 2015–2026 crypto market cycles.

---

## Executive Summary & Research Findings

Standard textbook Ichimoku rules (trading both long and short on lower timeframes such as `4H`, or immediately re-entering after every Kijun-sen cross) suffer severe whipsaw losses during cryptocurrency consolidation phases.

**Mod 3** applies a `1D` long-only trend structure with two anti-churn filters (`Tenkan-sen > Kijun-sen` and a 3-day post-exit cooldown), evaluated strictly on closed daily candles (`00:00 UTC`, net of `0.1%` spot fees per side):

1. **Daily (`1D`) Execution Beats `4H` Entries:** Evaluating signals strictly at the `00:00 UTC` Daily close eliminated intraday stop-hunting noise seen in earlier `4H` pullback tests.
2. **In-Sample Anti-Churn Filters (BTC 2020–2026):** Adding `Tenkan-sen > Kijun-sen` and a 3-day cooldown cut 1-day losing trades from `28` to `2`, raised win rate from `40.91%` to `50.00%`, and lifted Sharpe from `0.737` to `0.833` on BTC-USD (`42` trades). *Note: these filters were chosen after inspecting the 2020–2026 BTC trade log, so this ablation table is in-sample.*
3. **Temporal Out-of-Sample Check Holds on BTC (2015–2020):** Running Mod 3 untouched on the earlier `2015-01-01` to `2020-03-17` cycle (covering the 2017 peak, 2018 bear market, and March 2020 COVID crash) produced `+1,582.83%` vs. `+1,562.89%` Buy & Hold, Sharpe `0.914`, Profit Factor `4.09` (Dollar PF `2.49`), and `50.0%` win rate across `36` trades—though max drawdown remained steep (`-59.01%`).
4. **Mixed Cross-Asset Results (Survivorship & Altcoin Beta):** Across 9 coins over `2020–2026`, Mod 3 generalized well on high-beta winners (`SOL`, `ADA`, `BTC`) and dodged most of `DOT`'s `-86%` collapse, **but lost money on legacy laggards `LTC` (`-26.65%`) and `BCH` (`-45.00%`)** with `-66%` to `-78%` drawdowns and up to `12` consecutive losses.
5. **Sensitive to Manual Slippage:** Switching from `Close` fill to `Next-Open` barely moved results (`+815.36%` vs `+816.95%` on BTC 2020–2026). Adding `0.5%` extra slippage per side cut BTC 2020–2026 return from `+816.95%` to `+514.83%` (trailing Buy & Hold `+772.45%`).

---

## Exact Strategy Rules (`00:00 UTC` Daily Close)

All indicators use standard Ichimoku parameters: **`(9, 26, 52, 26)`**. Signals are evaluated strictly once per day at the `1D` candle close (`process_orders_on_close=true` in Pine Script, `trade_on_close=True` in `backtest.py`). Note that the 26-bar cloud shift matches `backtest.py` exactly and is shifted 1 bar forward relative to TradingView's built-in Ichimoku Cloud (`offset = 25`).

### Long Entry Conditions (All 5 Must Be True)
1. **Cloud Breakout:** `1D Close > 1D Kumo Cloud Top` (`max(Senkou Span A, Senkou Span B)`).
2. **Momentum Alignment:** `1D Tenkan-sen > 1D Kijun-sen`.
3. **Active Trend Slope:** `1D Kijun-sen` is flat or sloping upward (`Kijun[0] >= Kijun[1]`).
4. **Lagging Span Clearance:** `1D Close > Close 26 days ago` (`Chikou Span` above historical price).
5. **Anti-Churn Cooldown:** More than **3 completed Daily candles** have elapsed since the previous exit (`bar_index - lastExitBar > 3`, i.e., eligible on bar 4 after exit).

### Long Exit Condition
* **Trailing Structure Breakdown:** `1D Close < 1D Kijun-sen` (evaluated strictly at the `00:00 UTC` Daily close; intraday wicks below the Kijun-sen do not trigger exits).

---

## Empirical Backtest Results (`FractionalBacktest`, `cash=10,000`, `0.1%` Fee, Close Fill)

> **Metric note:** `backtesting.py`'s built-in **Profit Factor** is calculated from **per-trade percentage returns** (`sum(win %) / |sum(loss %)|`). **Dollar PF** is calculated from compounded dollar PnL (`sum(win $) / |sum(loss $)|`) and is lower when late losses occur on a larger equity base. Sharpe Ratios assume a `0%` risk-free rate.

### 1. In-Sample Filter Progression on `BTC-USD` (`2020-03-18` to `2026-12-18`)

| Metric | Baseline (Raw 1D) | Mod 1 (+3d Cooldown) | Mod 2 (+TK > Kijun) | **Mod 3 (Combined)** |
| :--- | :---: | :---: | :---: | :---: |
| **Net Return [%]** | +684.23% | +760.97% | +641.12% | **+815.36%** |
| **Buy & Hold Return [%]** | +772.45% | +772.45% | +772.45% | **+772.45%** |
| **Max Drawdown [%]** | -41.10% | -43.43% | -40.41% | **-39.43%** |
| **Sharpe Ratio** | 0.737 | 0.789 | 0.757 | **0.833** |
| **Profit Factor (%-Return)** | 3.05 | 3.48 | 3.46 | **4.25** |
| **Dollar PF (Compounded)** | 1.88 | 2.25 | 1.91 | **2.33** |
| **Total Trades** | 88 | 59 | 61 | **42** |
| **Win Rate [%]** | 40.91% | 44.07% | 40.98% | **50.00%** |
| **1-Day Whipsaw Losses** | 28 | 13 | 14 | **2** |
| **Max Losing Streak** | 6 | 4 | 4 | **3** |

---

### 2. True Temporal Out-of-Sample Test on `BTC-USD` (`Mod 3` Untouched)

| Metric | Pre-2020 OOS (`2015-01-01` – `2020-03-17`) | In-Sample (`2020-03-18` – `2026-12-18`) | Full Cycle (`2015-01-01` – `2026-12-18`) |
| :--- | :---: | :---: | :---: |
| **Net Return [%]** | +1,582.83% | +815.36% | +15,303.88% |
| **Buy & Hold Return [%]** | +1,562.89% | +772.45% | +14,443.51% |
| **Max Drawdown [%]** | -59.01% | -39.43% | -59.01% |
| **Sharpe Ratio** | 0.914 | 0.833 | 0.876 |
| **Profit Factor (%-Return)** | 4.09 | 4.25 | 4.16 |
| **Dollar PF (Compounded)** | 2.49 | 2.33 | 2.34 |
| **Total Trades** | 36 | 42 | 78 |
| **Win Rate [%]** | 50.00% | 50.00% | 50.00% |
| **1-Day Whipsaw Losses** | 3 | 2 | 5 |
| **Max Losing Streak** | 5 | 3 | 5 |

---

### 3. Cross-Asset Validation (`Mod 3` Untouched | `2020–2026` to `2026-12-18`)

Same `2020–2026` macro window across correlated crypto assets, including both major survivors and legacy/lagging altcoins:

| Metric | `BTC-USD` | `ETH-USD` | `SOL-USD` | `BNB-USD` | `LTC-USD` | `XRP-USD` | `ADA-USD` | `BCH-USD` | `DOT-USD` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Start Date** | 2020-03-18 | 2020-03-18 | 2020-06-26 | 2020-03-18 | 2020-03-18 | 2020-03-18 | 2020-03-18 | 2020-03-18 | 2020-11-05 |
| **Mod 3 Return [%]** | +815.36% | +436.09% | +26,803.33% | +547.57% | **-26.65%** | +225.70% | +1,506.64% | **-45.00%** | +138.51% |
| **Buy & Hold [%]** | +772.45% | +1,219.02% | +7,684.40% | +4,276.62% | +24.05% | +438.08% | +416.98% | -0.19% | -86.22% |
| **Max Drawdown [%]** | -39.43% | -42.71% | -62.79% | -57.78% | -77.71% | -71.67% | -65.99% | -68.07% | -73.23% |
| **Sharpe Ratio** | 0.833 | 0.476 | 0.738 | 0.399 | -0.093 | 0.253 | 0.570 | -0.164 | 0.217 |
| **Profit Factor (%-Ret)** | 4.25 | 2.56 | 8.18 | 3.17 | 1.07 | 2.40 | 4.37 | 1.01 | 2.76 |
| **Dollar PF (Comp.)** | 2.33 | 1.53 | 1.97 | 1.55 | 0.93 | 1.31 | 1.38 | 0.80 | 1.27 |
| **Total Trades** | 42 | 45 | 44 | 63 | 58 | 42 | 43 | 53 | 38 |
| **Win Rate [%]** | 50.00% | 42.22% | 40.91% | 34.92% | 29.31% | 35.71% | 37.21% | 26.42% | 34.21% |
| **1-Day Losses** | 2 | 3 | 5 | 7 | 10 | 5 | 10 | 5 | 7 |
| **Max Losing Streak** | 3 | 5 | 8 | 6 | 7 | 7 | 7 | 12 | 5 |

---

### 4. Execution Lag & Slippage Stress Test (`BTC-USD`, Fee + Slippage per Side)

| Window / Metric | Close + 0.1% fee | Next-Open + 0.1% fee | Next-Open + 0.6% (`0.5%` slip) | Next-Open + 1.1% (`1.0%` slip) |
| :--- | :---: | :---: | :---: | :---: |
| **`2020–2026` Return [%]** | +815.36% | +816.95% | +514.83% | +312.33% |
| **`2020–2026` Sharpe** | 0.833 | 0.834 | 0.703 | 0.562 |
| **`2020–2026` PF / Dollar PF** | 4.25 / 2.33 | 4.25 / 2.33 | 3.34 / 1.89 | 2.67 / 1.57 |
| **`2020–2026` Max DD [%]** | -39.43% | -39.23% | -42.04% | -44.72% |
| **`2015–2020 OOS` Return [%]** | +1,582.83% | +1,607.91% | +1,112.08% | +760.32% |
| **`2015–2020 OOS` Sharpe** | 0.914 | 0.918 | 0.830 | 0.736 |
| **`2015–2020 OOS` PF / Dollar PF** | 4.09 / 2.49 | 4.11 / 2.50 | 3.50 / 2.25 | 3.00 / 2.03 |
| **`2015–2020 OOS` Max DD [%]** | -59.01% | -58.38% | -60.49% | -62.58% |

---

## TradingView Setup & Live Execution

1. **Load the Script:** Open **TradingView** on a **`1D` (Daily)** chart, open **Pine Editor**, paste [`Ichimoku 3Mod strategy.pine`](Ichimoku%203Mod%20strategy.pine), save, and click **Add to chart**.
   * The script enforces a `1D` timeframe guard: if opened on a non-daily chart (e.g., `4H`), entries are blocked and a red warning label prompts you to switch back to `1D`.
   * Quote currency labels and alert messages dynamically read `syminfo.currency` (works cleanly on `USDT`, `USDC`, `USD`, etc.).
2. **Backtesting vs. Live Alerts:**
   * **Backtesting:** Use `BINANCE:BTCUSDT` (or `ETHUSDT`, `SOLUSDT`) on `1D` for full multi-year history in **Strategy Tester**.
   * **Live Execution:** Switch to your preferred spot pair (e.g., `BINANCE:BTCUSDC`).
3. **On-Chart Status Label:** Anchored to the `1D Kijun-sen` on the latest bar, computing post-order state for that bar (`IN LONG POSITION` with trailing exit level and open PnL %, or `FLAT (IN CASH)` with Cloud Top and cooldown countdown).
4. **Alerts & Plan Limits:**
   * Open **Create Alert (`Alt + A`)** on the `1D` chart, select the strategy (`Order fills only`), set **Message** to `{{strategy.order.alert_message}}`, and enable **Notify in App**.
   * **TradingView Basic (Free) Caveat:** TradingView Basic restricts script/strategy alerts and webhooks. Confirm whether your account allows creating a strategy alert on `Order fills only`—if not, upgrade to a paid tier or run a small scheduled Python script (e.g., GitHub Actions at `00:02 UTC`) that checks closed `1D` exchange klines and pushes alerts to Telegram or ntfy.

---

## Reproducing the Python Backtest

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python backtest.py
```

`backtest.py` drops today's unclosed UTC candle, pins `DEFAULT_END_DATE = "2026-12-20"`, uses `FractionalBacktest` (`cash=10,000`, `trade_on_close=True`), runs all four validation suites above, validates cooldown spacing with assertions, and exports `mod3_btc_trades.csv`.

---

## Risk Management & Disclaimers

* **No Intrabar Hard Stop-Loss:** Exits only trigger at the `00:00 UTC` Daily close below `1D Kijun-sen`. After parabolic moves, the 26-day Kijun-sen can trail `20%–35%` below price, and intraday flash crashes are absorbed until the daily close.
* **Manual Morning Execution Lag:** Signals fire at `00:00 UTC` (`02:00 AM EET` / `03:00 AM EEST`). Delaying execution until morning can introduce `0.5%–1.0%+` slippage per side—see the stress test table above for its impact on returns and Sharpe.
* **Position Sizing:** Both scripts default to **`95%` equity on a single coin** (`initial_capital=500` in Pine Script). If trading a multi-coin basket to reduce single-asset drawdowns (`-42%` to `-78%`) and losing streaks (`5–12`), scale `default_qty_value` / `position_pct` down accordingly (e.g., `25%` per coin across 4 coins).
* **Spot Execution Recommended:** Holding trend positions for 20 to 100+ days on perpetual futures exposes capital to 8-hour funding fees during bull runs. Spot execution eliminates funding drag.
* **Disclaimer:** *This repository is for educational and quantitative research purposes only and does not constitute financial or investment advice. Past backtested performance does not guarantee future results. Cryptocurrency trading carries substantial risk of loss.*
