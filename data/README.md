# Data

- `raw/`: the ten supplied CSV files, never edited, plus NAV files fetched from mfapi.in, named by scheme code (`mfapi_<code>.csv`). Five of the six codes in the brief return a different fund, so `mfapi_key_schemes.csv` holds the six funds that were meant. Live files are used only as a reality check.
- `processed/`: files written by `python run_pipeline.py`. Names starting with `clean_` are the cleaned datasets. The rest are results, such as `fund_scorecard.csv`, `alpha_beta.csv` and `var_cvar_report.csv`.

Every column is described in [the data dictionary](../reports/data_dictionary.md). NAV history is simulated from real starting values, and investor transactions are synthetic.
