"""Fetch live mutual fund NAV history from the MFAPI endpoint into data/raw/."""

from pathlib import Path
import pandas as pd
import requests

MFAPI_BASE_URL = "https://api.mfapi.in/mf"

KEY_SCHEMES = {
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def fetch_scheme_nav(scheme_code: int, timeout: int = 30) -> pd.DataFrame:
    """Fetch historical NAV JSON from mfapi.in and return as a DataFrame."""
    resp = requests.get(f"{MFAPI_BASE_URL}/{scheme_code}", timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    meta = payload.get("meta", {})
    df = pd.DataFrame(payload["data"])
    df["scheme_code"] = meta.get("scheme_code", scheme_code)
    df["scheme_name"] = meta.get("scheme_name")
    df["fund_house"] = meta.get("fund_house")
    return df


def main(output_dir: Path = Path("data/raw")) -> None:
    """Download scheme NAV histories from MFAPI and save CSVs to output_dir."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Fetch single scheme 125497
    df_125497 = fetch_scheme_nav(125497)
    out_125497 = output_path / "mfapi_125497_hdfc_top_100_direct.csv"
    df_125497.to_csv(out_125497, index=False)
    print(f"Saved {out_125497} | shape={df_125497.shape}")

    # Fetch 5 key schemes
    frames = []
    for code, label in KEY_SCHEMES.items():
        df = fetch_scheme_nav(code)
        out_path = output_path / f"mfapi_{code}.csv"
        df.to_csv(out_path, index=False)
        frames.append(df)
        print(f"Saved {out_path} ({label}) | shape={df.shape}")

    combined = pd.concat(frames, ignore_index=True)
    combined_path = output_path / "mfapi_5_key_schemes.csv"
    combined.to_csv(combined_path, index=False)
    print(f"Saved {combined_path} | shape={combined.shape}")


if __name__ == "__main__":
    main()
