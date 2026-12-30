"""Print the same cleaning summary for every dataset."""

import pandas as pd


def log_cleaning(name: str, raw: pd.DataFrame, clean: pd.DataFrame, duplicates: int, rejected: int,
                 checks: dict[str, bool], filled: int = 0) -> bool:
    """Report what cleaning changed. Returns True when every check passes and every row is accounted for."""
    types = [f"{c} ({raw[c].dtype} to {clean[c].dtype})" for c in raw.columns if raw[c].dtype != clean[c].dtype]
    checks = {"every row accounted for": len(raw) - duplicates - rejected + filled == len(clean)} | checks
    failed = [check for check, ok in checks.items() if not ok]
    print(f"\n{name}")
    print(f"  Rows in / out            : {len(raw):,} / {len(clean):,}")
    print(f"  Duplicates removed       : {duplicates:,}")
    print(f"  Missing values filled    : {filled:,}")
    print(f"  Invalid records rejected : {rejected:,}")
    print(f"  Missing values remaining : {int(clean.isna().sum().sum()):,}")
    print(f"  Data types corrected     : {', '.join(types) or 'none needed'}")
    print(f"  Validation status        : {'FAILED: ' + ', '.join(failed) if failed else f'PASSED ({len(checks)} checks)'}")
    return not failed
