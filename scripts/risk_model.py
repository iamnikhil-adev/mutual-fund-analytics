"""Classify each scheme's risk grade from its measured risk, tested by cross-validation."""

from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA_DIR = Path("data/processed")
FEATURES = ["volatility_ann_pct", "downside_dev_pct", "max_drawdown_pct", "var_95_daily", "cvar_95_daily"]


def main() -> None:
    risk = pd.read_csv(DATA_DIR / "var_cvar_report.csv")
    data = pd.read_csv(DATA_DIR / "scheme_metrics_day4.csv").merge(risk[["amfi_code", "var_95_daily", "cvar_95_daily", "risk_category"]], on="amfi_code")
    models = {
        "Baseline (most common grade)": DummyClassifier(),
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")),
        "Random forest": RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=42),
    }
    folds = StratifiedKFold(4, shuffle=True, random_state=42)  # the smallest grade has four schemes
    rows, predictions = [], {}
    for name, model in models.items():
        predictions[name] = cross_val_predict(model, data[FEATURES], data.risk_category, cv=folds)
        rows.append({"model": name, "accuracy_pct": accuracy_score(data.risk_category, predictions[name]) * 100,
                     "balanced_accuracy_pct": balanced_accuracy_score(data.risk_category, predictions[name]) * 100})
    results = pd.DataFrame(rows).round(1)
    results.to_csv(DATA_DIR / "risk_model_results.csv", index=False)
    print(results.to_string(index=False))
    best = results.loc[results.balanced_accuracy_pct.idxmax(), "model"]
    print(f"\n{best}: actual grade (rows) against predicted grade (columns)")
    print(pd.crosstab(data.risk_category, predictions[best]).to_string())


if __name__ == "__main__":
    main()
