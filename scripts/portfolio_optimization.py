"""Markowitz efficient frontier for the five highest-scoring equity funds (long only)."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

DATA_DIR = Path("data/processed")
CHART_DIR = Path("reports/charts")
RISK_FREE, MAX_WEIGHT = 0.065, 0.40  # the cap stops one fund from taking the whole portfolio


def optimise(mean: np.ndarray, cov: np.ndarray, target: float | None = None, sharpe: bool = False) -> np.ndarray:
    """Weights for the lowest risk, the lowest risk at a target return, or the best Sharpe ratio."""
    n = len(mean)
    risk = lambda w: np.sqrt(w @ cov @ w)
    goal = (lambda w: -(w @ mean - RISK_FREE) / risk(w)) if sharpe else risk
    rules = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
    if target is not None:
        rules.append({"type": "eq", "fun": lambda w: w @ mean - target})
    result = minimize(goal, np.full(n, 1 / n), bounds=[(0, MAX_WEIGHT)] * n, constraints=rules, method="SLSQP")
    if not result.success:
        raise RuntimeError(f"Optimiser failed: {result.message}")
    return result.x


def main() -> None:
    score = pd.read_csv(DATA_DIR / "fund_scorecard.csv")
    top = score[score.category == "Equity"].head(5).set_index("amfi_code")
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")[top.index]
    returns = nav.pct_change().dropna()
    mean, cov = returns.mean().to_numpy() * 252, returns.cov().to_numpy() * 252
    names = top.scheme_name.str.split(" - ").str[0]

    portfolios = {"Minimum risk": optimise(mean, cov), "Best Sharpe": optimise(mean, cov, sharpe=True), "Equal weight": np.full(5, 0.2)}
    table = pd.DataFrame([{"portfolio": k, "return_pct": w @ mean * 100, "risk_pct": np.sqrt(w @ cov @ w) * 100,
                           "sharpe": (w @ mean - RISK_FREE) / np.sqrt(w @ cov @ w), **dict(zip(names, w * 100))} for k, w in portfolios.items()]).round(2)
    table.to_csv(DATA_DIR / "optimal_portfolios.csv", index=False)
    print(table.to_string(index=False))

    ordered = np.sort(mean)[::-1]
    highest = MAX_WEIGHT * ordered[:2].sum() + (1 - 2 * MAX_WEIGHT) * ordered[2]
    targets = np.linspace(portfolios["Minimum risk"] @ mean, highest - 1e-6, 30)
    line = [optimise(mean, cov, target=t) for t in targets]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot([np.sqrt(w @ cov @ w) * 100 for w in line], targets * 100, color="#5B3FD6", lw=2.5, label="Efficient frontier")
    ax.scatter(np.sqrt(np.diag(cov)) * 100, mean * 100, color="#A78BFA", s=60, label="Single funds")
    # Alternate above and below, because several funds have almost the same return
    for i, (x, y, name) in enumerate(zip(np.sqrt(np.diag(cov)) * 100, mean * 100, names)):
        ax.annotate(name, (x, y), xytext=(0, 9 if i % 2 else -16), textcoords="offset points", fontsize=8.5, ha="center")
    for (_, r), marker, colour in zip(table.iterrows(), "D*s", ["#0F9D8A", "#F97316", "#1F1147"]):
        ax.scatter(r.risk_pct, r.return_pct, marker=marker, s=170, color=colour, zorder=3, label=r.portfolio)
    ax.set(title="Efficient frontier for the five highest-scoring equity funds", xlabel="Annual volatility (%)", ylabel="Expected annual return (%)")
    ax.title.set_fontweight("bold")
    ax.margins(x=0.12, y=0.12)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHART_DIR / "efficient_frontier.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
