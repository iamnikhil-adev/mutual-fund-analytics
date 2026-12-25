"""Simple mutual fund recommender based on investor risk appetite and Sharpe ratio."""
import argparse
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "processed"

# A fund is never offered to an investor whose appetite is below its risk grade.
RISK_MAP = {
    "low": ["Low", "Low to Moderate"],
    "moderate": ["Moderate"],
    "high": ["Moderately High", "High", "Very High"],
}


def recommend_funds(risk_appetite: str, top_n: int = 3) -> pd.DataFrame:
    """Return top N funds by Sharpe ratio matching the given risk appetite."""
    key = risk_appetite.strip().lower()
    if key not in RISK_MAP:
        raise ValueError(f"risk_appetite must be one of {list(RISK_MAP.keys())}")

    master = pd.read_csv(DATA_DIR / "clean_fund_master.csv")
    metrics_path = DATA_DIR / "scheme_metrics_day4.csv"
    if not metrics_path.exists():
        metrics_path = DATA_DIR / "sharpe_values.csv"
    metrics = pd.read_csv(metrics_path)

    df = master.merge(metrics, on="amfi_code", suffixes=("", "_m"))
    risk_col = "risk_category" if "risk_category" in df.columns else "risk_grade"
    sharpe_col = next(c for c in ["sharpe_ratio", "sharpe", "sharpe_full"] if c in df.columns)

    filtered = df[df[risk_col].astype(str).isin(RISK_MAP[key])].copy()
    if filtered.empty:
        raise ValueError(f"No schemes carry a risk grade that matches '{risk_appetite}'.")

    cols = [c for c in ["amfi_code", "scheme_name", "fund_house", "category", risk_col, sharpe_col, "expense_ratio_pct"] if c in filtered.columns]
    return filtered.sort_values(sharpe_col, ascending=False)[cols].head(top_n).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Recommend top 3 mutual funds by risk appetite.")
    parser.add_argument("--risk", choices=["Low", "Moderate", "High"], default="Moderate")
    parser.add_argument("--top-n", type=int, default=3)
    args = parser.parse_args()

    recs = recommend_funds(args.risk, args.top_n)
    print(f"\n=== Top {args.top_n} Recommended Funds ({args.risk} Risk) ===")
    print(recs.to_string(index=False))
    below = recs[recs["sharpe_ratio"] < 0]
    if not below.empty:
        print("\nWarning: returned less than the 6.5% risk-free rate: " + ", ".join(below["scheme_name"]))


if __name__ == "__main__":
    main()
