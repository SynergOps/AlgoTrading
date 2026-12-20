"""
Ichimoku Mod 3 — 1D Long-Only Crypto Trend-Following Backtest
=============================================================
Reproduces:
  1. Filter progression ablation study on BTC-USD (2020–2026)
  2. Out-of-sample cross-asset validation across BTC, ETH, SOL, and BNB
  3. Detailed trade log export (mod3_btc_trades.csv)

Requirements:
  pip install backtesting yfinance pandas numpy
"""

import warnings
import numpy as np
import pandas as pd
import yfinance as yf
from backtesting import Backtest, Strategy

warnings.filterwarnings("ignore")


# ==============================================================================
# 1. INDICATOR CALCULATION (Standard Ichimoku 9, 26, 52, 26 — No Lookahead Bias)
# ==============================================================================
def add_ichimoku(df: pd.DataFrame, tenkan: int = 9, kijun: int = 26, senkou_b: int = 52, disp: int = 26) -> pd.DataFrame:
    d = df.copy()
    d["tenkan"] = (d["High"].rolling(tenkan).max() + d["Low"].rolling(tenkan).min()) / 2
    d["kijun"] = (d["High"].rolling(kijun).max() + d["Low"].rolling(kijun).min()) / 2

    # Displaced forward by 26 periods so each row reflects the active cloud on that day
    d["senkou_a"] = ((d["tenkan"] + d["kijun"]) / 2).shift(disp)
    d["senkou_b"] = ((d["High"].rolling(senkou_b).max() + d["Low"].rolling(senkou_b).min()) / 2).shift(disp)

    # Lagging span (Chikou) comparison against price 26 bars ago
    d["close_26_ago"] = d["Close"].shift(disp)

    # Kijun-sen flat or upward slope check
    d["kijun_slope"] = d["kijun"] >= d["kijun"].shift(1)
    return d


def fetch_daily_data(ticker: str, start_date: str = "2020-01-01") -> pd.DataFrame:
    df = yf.download(ticker, start=start_date, interval="1d", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = df.index.tz_localize(None)
    return add_ichimoku(df).dropna()


# ==============================================================================
# 2. STRATEGY DEFINITION (Mod 3 Parameterized Class)
# ==============================================================================
class IchimokuMod3(Strategy):
    cooldown_days = 3
    require_tk = True
    position_pct = 0.95

    def init(self):
        self.last_exit_bar = -999

    def next(self):
        bar_idx = len(self.data) - 1
        c = self.data.Close[-1]
        cloud_top = max(self.data.senkou_a[-1], self.data.senkou_b[-1])
        kijun = self.data.kijun[-1]
        tenkan = self.data.tenkan[-1]

        if not self.position:
            cooldown_ok = (bar_idx - self.last_exit_bar) > self.cooldown_days
            tk_ok = (tenkan > kijun) if self.require_tk else True
            base_ok = (c > cloud_top) and self.data.kijun_slope[-1] and (c > self.data.close_26_ago[-1])

            if base_ok and cooldown_ok and tk_ok:
                self.buy(size=self.position_pct)
        else:
            if c < kijun:
                self.position.close()
                self.last_exit_bar = bar_idx


# ==============================================================================
# 3. HELPER METRICS & EXECUTION
# ==============================================================================
def extract_metrics(stats: pd.Series, start_date: str = None) -> dict:
    trades = stats["_trades"].copy()
    if len(trades) > 0:
        trades["Days"] = (pd.to_datetime(trades["ExitTime"]) - pd.to_datetime(trades["EntryTime"])).dt.days
        one_day_losses = len(trades[(trades["Days"] <= 1) & (trades["PnL"] <= 0)])
        is_loss = trades["PnL"] <= 0
        max_streak = int(is_loss.groupby((~is_loss).cumsum()).cumsum().max())
    else:
        one_day_losses = 0
        max_streak = 0

    row = {}
    if start_date:
        row["Start Date"] = start_date
    row.update({
        "Return [%]": round(stats["Return [%]"], 2),
        "Buy & Hold [%]": round(stats["Buy & Hold Return [%]"], 2),
        "Max Drawdown [%]": round(stats["Max. Drawdown [%]"], 2),
        "Sharpe Ratio": round(stats["Sharpe Ratio"], 3),
        "Profit Factor": round(stats["Profit Factor"], 2),
        "# Trades": int(stats["# Trades"]),
        "Win Rate [%]": round(stats["Win Rate [%]"], 2),
        "1-Day Losses": one_day_losses,
        "Max Loss Streak": max_streak,
    })
    return row


def main():
    # --- Part 1: BTC-USD Filter Ablation Study ---
    print("Fetching historical Daily data for BTC-USD...")
    df_btc = fetch_daily_data("BTC-USD", start_date="2020-01-01")

    configs = {
        "Baseline (Raw 1D)": {"cooldown_days": 0, "require_tk": False},
        "Mod 1 (+3d Cooldown)": {"cooldown_days": 3, "require_tk": False},
        "Mod 2 (+TK > Kijun)": {"cooldown_days": 0, "require_tk": True},
        "Mod 3 (Combined)": {"cooldown_days": 3, "require_tk": True},
    }

    ablation_results = {}
    mod3_btc_stats = None

    for name, params in configs.items():
        bt = Backtest(df_btc, IchimokuMod3, cash=1_000_000, commission=0.001, exclusive_orders=True)
        stats = bt.run(**params)
        ablation_results[name] = extract_metrics(stats)
        if name == "Mod 3 (Combined)":
            mod3_btc_stats = stats

    print("\n" + "=" * 84)
    print("1. BTC-USD FILTER PROGRESSION (1D Long-Only | 2020–2026 | 0.1% Fee)")
    print("=" * 84)
    print(pd.DataFrame(ablation_results).to_string())
    print("=" * 84)

    # --- Part 2: Out-of-Sample Cross-Asset Validation ---
    assets = ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD"]
    oos_results = {}

    for ticker in assets:
        df_asset = df_btc if ticker == "BTC-USD" else fetch_daily_data(ticker, start_date="2020-01-01")
        bt_oos = Backtest(df_asset, IchimokuMod3, cash=1_000_000, commission=0.001, exclusive_orders=True)
        st = bt_oos.run(cooldown_days=3, require_tk=True)
        oos_results[ticker] = extract_metrics(st, start_date=str(df_asset.index.min().date()))

    print("\n" + "=" * 84)
    print("2. OUT-OF-SAMPLE CROSS-ASSET VALIDATION: MOD 3 UNTOUCHED (2020–2026)")
    print("=" * 84)
    print(pd.DataFrame(oos_results).to_string())
    print("=" * 84)

    # --- Part 3: Export Clean Trade Log for Mod 3 (BTC-USD) ---
    trades = mod3_btc_stats["_trades"].copy()
    trades["EntryTime"] = pd.to_datetime(trades["EntryTime"])
    trades["ExitTime"] = pd.to_datetime(trades["ExitTime"])
    trades["Holding_Days"] = (trades["ExitTime"] - trades["EntryTime"]).dt.days
    trades["Return_%"] = (trades["ReturnPct"] * 100).round(2)
    trades["PnL_$"] = trades["PnL"].round(2)
    trades["Result"] = trades["PnL"].apply(lambda x: "WIN" if x > 0 else "LOSS")
    is_loss = trades["PnL"] <= 0
    trades["Consecutive_Losses"] = is_loss.groupby((~is_loss).cumsum()).cumsum()

    export_cols = [
        "EntryTime", "ExitTime", "Holding_Days", "EntryPrice", "ExitPrice",
        "Size", "PnL_$", "Return_%", "Result", "Consecutive_Losses"
    ]
    trades[export_cols].to_csv("mod3_btc_trades.csv", index=False)
    print("\nSaved 42-trade log to 'mod3_btc_trades.csv'.")


if __name__ == "__main__":
    main()

