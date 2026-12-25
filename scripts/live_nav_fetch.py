"""Fetch live NAV history from mfapi.in and check scheme codes against real fund names.

The project brief gives six codes to fetch. Five of them belong to a different fund, so this
script saves both the file for each brief code and the file for the fund that was meant.
"""

import re
from pathlib import Path

import pandas as pd
import requests

MFAPI_BASE_URL = "https://api.mfapi.in/mf"
RAW_DIR = Path("data/raw")
MASTER = Path("data/processed/clean_fund_master.csv")
CODE_CHECK = Path("data/processed/scheme_code_check.csv")

# Name in the brief -> (code in the brief, correct code, current official name).
# Fund houses have since renamed most of these funds from "Bluechip" or "Top 100" to "Large Cap".
KEY_SCHEMES = {
    "HDFC Top 100 Direct": (125497, 119018, "HDFC Large Cap"),
    "SBI Bluechip": (119551, 103504, "SBI Large Cap"),
    "ICICI Bluechip": (120503, 108466, "ICICI Prudential Large Cap"),
    "Nippon Large Cap": (118632, 106235, "Nippon India Large Cap"),
    "Axis Bluechip": (119092, 112277, "Axis Large Cap"),
    "Kotak Bluechip": (120841, 114458, "Kotak Large Cap"),
}
ALIASES = [("absl", "aditya birla sun life"), ("icici pru ", "icici prudential "), ("bluechip", "large cap"), ("top 100 equity", "large cap"), ("top 100", "large cap"),
           ("mid-cap", "mid cap"), ("midcap", "mid cap"), ("flexicap", "flexi cap"), ("tax saver", "elss")]


def fetch_scheme_nav(scheme_code: int, timeout: int = 30) -> pd.DataFrame:
    """Fetch historical NAV JSON from mfapi.in and return as a DataFrame."""
    resp = requests.get(f"{MFAPI_BASE_URL}/{scheme_code}", timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    meta = payload.get("meta") or {}
    df = pd.DataFrame(payload.get("data") or [], columns=["date", "nav"])
    df["scheme_code"] = meta.get("scheme_code", scheme_code)
    df["scheme_name"] = meta.get("scheme_name")
    df["fund_house"] = meta.get("fund_house")
    return df


def same_fund(expected: str, returned: str) -> bool:
    """True when every identifying word of the expected fund appears in the returned name."""
    def clean(name: str) -> str:
        name = name.lower()
        for old, new in ALIASES:
            name = name.replace(old, new)
        return name

    ignore = {"fund", "plan", "regular", "direct", "growth", "option", "opportunities"}
    words = set(re.findall(r"[a-z0-9]+", clean(expected))) - ignore
    return words <= set(re.findall(r"[a-z0-9]+", clean(returned)))


def check_master_codes() -> pd.DataFrame:
    """Compare every scheme code in the fund master with the name mfapi.in returns for it."""
    rows = []
    for fund in pd.read_csv(MASTER).itertuples():
        resp = requests.get(f"{MFAPI_BASE_URL}/{fund.amfi_code}/latest", timeout=30)
        returned = ((resp.json().get("meta") or {}).get("scheme_name") or "") if resp.ok else ""
        plan_ok = ("direct" in returned.lower()) == (fund.plan == "Direct")
        status = "code not found" if not returned else "different fund" if not same_fund(fund.scheme_name, returned) else "match" if plan_ok else "right fund, other plan"
        rows.append({"amfi_code": fund.amfi_code, "name_in_dataset": fund.scheme_name, "name_on_mfapi": returned, "status": status})
    return pd.DataFrame(rows)


def main(output_dir: Path = RAW_DIR) -> None:
    """Save NAV history for the brief's codes and for the funds that were meant."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    intended = []
    for label, (brief_code, correct_code, current_name) in KEY_SCHEMES.items():
        for code in (brief_code, correct_code):
            df = fetch_scheme_nav(code)
            if df.empty:
                print(f"  WARNING: no data for {code} ({label}); existing file kept")
                continue
            returned = df["scheme_name"].iloc[0]
            df.to_csv(output_path / f"mfapi_{code}.csv", index=False)
            print(f"Saved mfapi_{code}.csv | {len(df):,} rows | {returned}")
            if not same_fund(current_name, returned):
                print(f"  WARNING: the brief calls {code} '{label}', but it is a different fund")
            elif code == correct_code:
                intended.append(df)
    pd.concat(intended, ignore_index=True).to_csv(output_path / "mfapi_key_schemes.csv", index=False)
    print(f"Saved mfapi_key_schemes.csv with {len(intended)} correctly matched funds")


if __name__ == "__main__":
    main()
    if MASTER.exists():
        check = check_master_codes()
        check.to_csv(CODE_CHECK, index=False)
        print("\nScheme codes in the fund master:\n" + check["status"].value_counts().to_string())
