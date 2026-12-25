"""Flag unusually large daily moves in each scheme's returns."""

from pathlib import Path

import pandas as pd
from scipy.stats import norm

DATA_DIR = Path("data/processed")
LIMIT = 3.5  # robust z-score; about 1 day in 2,150 for normal returns


def robust_z(returns: pd.DataFrame) -> pd.DataFrame:
    """Distance from the median in robust standard deviations, so outliers do not hide themselves."""
    centre = returns.median()
    return (returns - centre) / (1.4826 * (returns - centre).abs().median())


def main() -> None:
    names = pd.read_csv(DATA_DIR / "clean_fund_master.csv").set_index("amfi_code").scheme_name
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
    returns = nav.pct_change().dropna()
    z = robust_z(returns).stack().rename("z_score")
    flagged = z[z.abs() > LIMIT].reset_index()
    flagged["daily_return_pct"] = [returns.at[d, c] * 100 for d, c in zip(flagged.date, flagged.amfi_code)]
    flagged.insert(2, "scheme_name", flagged.amfi_code.map(names))
    flagged = flagged.sort_values("z_score", key=abs, ascending=False).round({"z_score": 3, "daily_return_pct": 3})
    flagged.to_csv(DATA_DIR / "anomalies.csv", index=False)
    print(f"{len(flagged)} of {z.size:,} daily returns flagged; about {z.size * 2 * norm.sf(LIMIT):.0f} expected from normal returns")


if __name__ == "__main__":
    main()
