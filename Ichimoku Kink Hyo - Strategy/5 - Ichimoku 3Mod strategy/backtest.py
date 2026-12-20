"""
Ichimoku Mod 3 — 1D Long-Only Crypto Trend-Following Backtest
=============================================================
Reproduces:
  1. Filter progression ablation study on BTC-USD (2020–2026)
  2. True temporal out-of-sample test on BTC-USD (2015–2020 & full cycle)
  3. Cross-asset generalization across survivors and legacy altcoins (2020–2026)
  4. Execution lag & slippage stress test (BTC-USD)
  5. Detailed trade log export (mod3_btc_trades.csv) with self-checks

Requirements:
  pip install -r requirements.txt
"""

import warnings
import numpy as np
import pandas as pd
import yfinance as yf
from backtesting import Backtest, Strategy

try:
    from backtesting.lib import FractionalBacktest
    HAS_FRACTIONAL = True
except ImportError:
    HAS_FRACTIONAL = False

warnings.filterwarnings("ignore")

DEFAULT_END_DATE = "2026-12-20"


# ==============================================================================
# 1. INDICATOR CALCULATION (Standard Ichimoku 9, 26, 52, 26 — No Lookahead Bias)
# ==============================================================================
def add_ichimoku(df: pd.DataFrame, tenkan: int = 9, kijun: int = 26, senkou_b: int = 52, disp: int = 26) -> pd.DataFrame:
    d = df.copy()
    d["tenkan"] = (d["High"].rolling(tenkan).max() + d["Low"].rolling(tenkan).min()) / 2
    d["kijun"] = (d["High"].rolling(kijun).max() + d["Low"].rolling(kijun).min()) / 2

    # 26-bar forward shift matches Ichimoku 3Mod strategy.pine (1 bar shifted vs TradingView built-in 25)
    d["senkou_a"] = ((d["tenkan"] + d["kijun"]) / 2).shift(disp)
    d["senkou_b"] = ((d["High"].rolling(senkou_b).max() + d["Low"].rolling(senkou_b).min()) / 2).shift(disp)

    # Lagging span (Chikou) comparison against price 26 bars ago
    d["close_26_ago"] = d["Close"].shift(disp)

    # Kijun-sen flat or upward slope check
    d["kijun_slope"] = d["kijun"] >= d["kijun"].shift(1)
    return d


def fetch_daily_data(
    ticker: str,
    start_date: str = "2020-01-01",
    end_date: str = DEFAULT_END_DATE,
    warmup_days: int = 0,
) -> pd.DataFrame:
    fetch_start = (
        (pd.Timestamp(start_date) - pd.Timedelta(days=warmup_days)).strftime("%Y-%m-%d")
        if warmup_days > 0
        else start_date
    )
    df = yf.download(ticker, start=fetch_start, end=end_date, interval="1d", progress=False)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = pd.to_datetime(df.index).tz_localize(None)

    # Drop today's unclosed UTC candle so runs are deterministic
    today_utc = pd.Timestamp.now("UTC").date()
    df = df[df.index.date < today_utc]

    df = add_ichimoku(df).dropna()
    if warmup_days > 0:
        df = df.loc[start_date:]
    return df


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
# 3. BACKTEST RUNNER & METRICS
# ==============================================================================
def run_bt(
    df: pd.DataFrame,
    cooldown_days: int = 3,
    require_tk: bool = True,
    commission: float = 0.001,
    trade_on_close: bool = True,
) -> pd.Series:
    if HAS_FRACTIONAL:
        unit = 1e-6
        df_run = df.copy()
        # FractionalBacktest only scales OHLC, not custom price-level indicator columns
        for col in ("tenkan", "kijun", "senkou_a", "senkou_b", "close_26_ago"):
            df_run[col] = df_run[col] * unit
        bt = FractionalBacktest(
            df_run,
            IchimokuMod3,
            cash=10_000,
            fractional_unit=unit,
            commission=commission,
            exclusive_orders=True,
            trade_on_close=trade_on_close,
        )
    else:
        # shortcut: fallback to whole-unit Backtest when backtesting<0.6 lacks FractionalBacktest
        bt = Backtest(
            df,
            IchimokuMod3,
            cash=1_000_000,
            commission=commission,
            exclusive_orders=True,
            trade_on_close=trade_on_close,
        )
    return bt.run(cooldown_days=cooldown_days, require_tk=require_tk)


def extract_metrics(stats: pd.Series, df: pd.DataFrame = None, show_dates: bool = False) -> dict:
    trades = stats["_trades"].copy()
    if len(trades) > 0:
        trades["Days"] = (pd.to_datetime(trades["ExitTime"]) - pd.to_datetime(trades["EntryTime"])).dt.days
        one_day_losses = int(((trades["Days"] <= 1) & (trades["PnL"] <= 0)).sum())
        is_loss = trades["PnL"] <= 0
        max_streak = int(is_loss.groupby((~is_loss).cumsum()).cumsum().max())
        pnl = trades["PnL"]
        pnl_losses = pnl[pnl <= 0]
        if len(pnl_losses) > 0 and pnl_losses.sum() < 0:
            dollar_pf = round(float(pnl[pnl > 0].sum() / abs(pnl_losses.sum())), 2)
        else:
            dollar_pf = float("inf") if (pnl > 0).any() else 0.0
    else:
        one_day_losses = 0
        max_streak = 0
        dollar_pf = 0.0

    def _safe_round(val, digits):
        return round(float(val), digits) if pd.notna(val) else 0.0

    row = {}
    if show_dates and df is not None and not df.empty:
        row["Start Date"] = str(df.index.min().date())
        row["End Date"] = str(df.index.max().date())
    row.update({
        "Return [%]": _safe_round(stats["Return [%]"], 2),
        "Buy & Hold [%]": _safe_round(stats["Buy & Hold Return [%]"], 2),
        "Max Drawdown [%]": _safe_round(stats["Max. Drawdown [%]"], 2),
        "Sharpe Ratio": _safe_round(stats["Sharpe Ratio"], 3),
        "Profit Factor": _safe_round(stats["Profit Factor"], 2),
        "Dollar PF": dollar_pf,
        "# Trades": int(stats["# Trades"]),
        "Win Rate [%]": _safe_round(stats["Win Rate [%]"], 2),
        "1-Day Losses": one_day_losses,
        "Max Loss Streak": max_streak,
    })
    return row


def main():
    mode = "FractionalBacktest (cash=10,000)" if HAS_FRACTIONAL else "Backtest (whole-unit, cash=1,000,000)"
    print(f"Engine: {mode} | Default fills: trade_on_close=True | End cutoff: < {DEFAULT_END_DATE} UTC")

    # --- Part 1: BTC-USD Filter Ablation Study (In-Sample, 2020–2026) ---
    print("Fetching historical Daily data for BTC-USD...")
    df_btc = fetch_daily_data("BTC-USD", start_date="2020-01-01", end_date=DEFAULT_END_DATE)
    assert not df_btc.empty, "BTC-USD download returned empty DataFrame"
    assert not df_btc.isna().any().any(), "BTC-USD DataFrame contains NaN values"
    assert df_btc.index[-1].date() < pd.Timestamp.now("UTC").date(), "BTC-USD contains unclosed UTC bar"

    configs = {
        "Baseline (Raw 1D)": {"cooldown_days": 0, "require_tk": False},
        "Mod 1 (+3d Cooldown)": {"cooldown_days": 3, "require_tk": False},
        "Mod 2 (+TK > Kijun)": {"cooldown_days": 0, "require_tk": True},
        "Mod 3 (Combined)": {"cooldown_days": 3, "require_tk": True},
    }

    ablation_results = {}
    mod3_btc_stats = None

    for name, params in configs.items():
        stats = run_bt(df_btc, **params)
        ablation_results[name] = extract_metrics(stats)
        if name == "Mod 3 (Combined)":
            mod3_btc_stats = stats

    print("\n" + "=" * 96)
    print(f"1. BTC-USD FILTER PROGRESSION ({df_btc.index.min().date()} to {df_btc.index.max().date()} | 0.1% Fee | Close Fill)")
    print("=" * 96)
    print(pd.DataFrame(ablation_results).to_string())
    print("=" * 96)

    # --- Part 2: True Temporal Out-of-Sample (BTC-USD Pre-2020 & Full Cycle) ---
    df_btc_pre2020 = fetch_daily_data("BTC-USD", start_date="2015-01-01", end_date="2020-03-18", warmup_days=120)
    df_btc_full = fetch_daily_data("BTC-USD", start_date="2015-01-01", end_date=DEFAULT_END_DATE, warmup_days=120)

    temporal_windows = {
        "Pre-2020 OOS": df_btc_pre2020,
        "In-Sample 2020-26": df_btc,
        "Full Cycle 2015-26": df_btc_full,
    }
    temporal_results = {}
    for label, df_win in temporal_windows.items():
        st = run_bt(df_win, cooldown_days=3, require_tk=True)
        temporal_results[label] = extract_metrics(st, df=df_win, show_dates=True)

    print("\n" + "=" * 96)
    print("2. TEMPORAL OUT-OF-SAMPLE TEST: BTC-USD MOD 3 UNTOUCHED (0.1% Fee | Close Fill)")
    print("=" * 96)
    print(pd.DataFrame(temporal_results).to_string())
    print("=" * 96)

    # --- Part 3: Cross-Asset Generalization (Survivors & Legacy/Non-Survivors) ---
    assets = ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "LTC-USD", "XRP-USD", "ADA-USD", "BCH-USD", "DOT-USD"]
    cross_results = {}

    for ticker in assets:
        df_asset = df_btc if ticker == "BTC-USD" else fetch_daily_data(ticker, start_date="2020-01-01", end_date=DEFAULT_END_DATE)
        if df_asset.empty:
            print(f"Skipping {ticker}: no data returned.")
            continue
        st = run_bt(df_asset, cooldown_days=3, require_tk=True)
        cross_results[ticker] = extract_metrics(st, df=df_asset, show_dates=True)

    print("\n" + "=" * 96)
    print("3. CROSS-ASSET VALIDATION: MOD 3 UNTOUCHED (2020–2026 | 0.1% Fee | Close Fill)")
    print("=" * 96)
    print(pd.DataFrame(cross_results).to_string())
    print("=" * 96)

    # --- Part 4: Execution Lag & Slippage Stress Test (BTC-USD) ---
    scenarios = [
        ("Close + 0.1% fee", True, 0.001),
        ("Next-Open + 0.1% fee", False, 0.001),
        ("Next-Open + 0.6% (0.5% slip)", False, 0.006),
        ("Next-Open + 1.1% (1.0% slip)", False, 0.011),
    ]

    for win_name, df_win in [("2020-03-18 to 2026-12-19", df_btc), ("2015-01-01 to 2020-03-17 (OOS)", df_btc_pre2020)]:
        slip_results = {}
        for label, toc, comm in scenarios:
            st = run_bt(df_win, cooldown_days=3, require_tk=True, commission=comm, trade_on_close=toc)
            slip_results[label] = extract_metrics(st)
        print("\n" + "=" * 96)
        print(f"4. EXECUTION LAG & SLIPPAGE STRESS TEST — BTC-USD ({win_name})")
        print("=" * 96)
        print(pd.DataFrame(slip_results).to_string())
        print("=" * 96)

    # --- Part 5: Export Clean Trade Log & Self-Check Assertions ---
    trades = mod3_btc_stats["_trades"].copy()
    assert len(trades) == int(mod3_btc_stats["# Trades"]), "Trade count mismatch"
    for i in range(1, len(trades)):
        gap = int(trades["EntryBar"].iloc[i] - trades["ExitBar"].iloc[i - 1])
        assert gap > IchimokuMod3.cooldown_days, (
            f"Cooldown violated between trade {i-1} and {i}: gap={gap}"
        )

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
        "Size", "PnL_$", "Return_%", "Result", "Consecutive_Losses",
    ]
    trades[export_cols].to_csv("mod3_btc_trades.csv", index=False)
    print(f"\nSaved {len(trades)}-trade log to 'mod3_btc_trades.csv'. All self-checks passed.")


if __name__ == "__main__":
    main()
