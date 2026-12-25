"""Project NAV five years ahead with uncertainty bands, using Monte Carlo simulation."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from recommender import recommend_funds

DATA_DIR = Path("data/processed")
CHART_DIR = Path("reports/charts")
YEARS, PATHS, SEED = 5, 10_000, 42


def simulate(nav: pd.Series, years: int = YEARS, paths: int = PATHS, seed: int = SEED) -> np.ndarray:
    """Simulate month-end NAVs from the mean and volatility of past daily log returns."""
    log_returns = np.log(nav).diff().dropna()
    steps = np.random.default_rng(seed).normal(log_returns.mean() * 21, log_returns.std() * np.sqrt(21), (paths, years * 12))
    return nav.iloc[-1] * np.exp(np.hstack([np.zeros((paths, 1)), steps.cumsum(axis=1)]))


def main() -> None:
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
    picks = recommend_funds("Moderate")
    rows = []
    for i, fund in enumerate(picks.itertuples()):
        paths = simulate(nav[fund.amfi_code])
        low, mid, high = np.percentile(paths[:, -1], [5, 50, 95])
        rows.append({"amfi_code": fund.amfi_code, "scheme_name": fund.scheme_name, "nav_today": paths[0, 0], "nav_5yr_p5": low, "nav_5yr_median": mid,
                     "nav_5yr_p95": high, "chance_of_loss_pct": (paths[:, -1] < paths[0, 0]).mean() * 100})
        if i == 0:
            bands = np.percentile(paths, [5, 25, 50, 75, 95], axis=0)
            months = pd.date_range(nav.index[-1], periods=paths.shape[1], freq="ME")
            fig, ax = plt.subplots(figsize=(11, 5.5))
            ax.plot(nav[fund.amfi_code], color="#1F1147", lw=1.5, label="Past NAV")
            ax.fill_between(months, bands[0], bands[4], color="#5B3FD6", alpha=0.15, label="90% of outcomes")
            ax.fill_between(months, bands[1], bands[3], color="#5B3FD6", alpha=0.3, label="50% of outcomes")
            ax.plot(months, bands[2], color="#F97316", lw=2.2, label="Median")
            ax.set_title(f"Five-year NAV projection: {fund.scheme_name.split(' - ')[0]}", fontweight="bold")
            ax.set_ylabel("NAV (₹)")
            ax.grid(alpha=0.3)
            ax.legend(loc="upper left")
            fig.tight_layout()
            fig.savefig(CHART_DIR / "monte_carlo_projection.png", dpi=200)
            plt.close(fig)
    summary = pd.DataFrame(rows).round(2)
    summary.to_csv(DATA_DIR / "monte_carlo_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
