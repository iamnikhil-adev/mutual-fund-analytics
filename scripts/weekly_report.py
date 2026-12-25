"""Build a weekly HTML performance summary and, with --send, email it.

Email settings come from environment variables: SMTP_HOST, SMTP_PORT, SMTP_USER,
SMTP_PASSWORD and REPORT_TO (comma-separated). Without --send, only the file is written.
"""

import argparse
import os
import smtplib
from email.message import EmailMessage
from html import escape
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "processed"
OUTPUT = ROOT / "reports" / "weekly_summary.html"


def table(df: pd.DataFrame) -> str:
    head = "".join(f'<th style="padding:8px;text-align:left;background:#2A0E73;color:#fff">{escape(c)}</th>' for c in df)
    rows = "".join("<tr>" + "".join(f'<td style="padding:8px;border-bottom:1px solid #ddd6fe">{escape(str(v))}</td>' for v in r) + "</tr>" for r in df.itertuples(index=False))
    return f'<table style="border-collapse:collapse;width:100%;font-size:14px"><tr>{head}</tr>{rows}</table>'


def build() -> tuple[str, str]:
    """Return the email subject and HTML body for the latest five trading days."""
    fund = pd.read_csv(DATA_DIR / "clean_fund_master.csv").set_index("amfi_code")
    nav = pd.read_csv(DATA_DIR / "clean_nav.csv", parse_dates=["date"]).pivot(index="date", columns="amfi_code", values="nav")
    week = (nav.iloc[-1] / nav.iloc[-6] - 1).mul(100).sort_values(ascending=False)
    moves = lambda codes: table(pd.DataFrame({"Scheme": fund.scheme_name[codes], "Latest NAV": nav.iloc[-1][codes].map("₹{:,.2f}".format), "Week": week[codes].map("{:+.2f}%".format)}))
    score = pd.read_csv(DATA_DIR / "fund_scorecard.csv").head(5)
    leaders = table(pd.DataFrame({"Rank": score["rank"], "Scheme": score.scheme_name, "Score": (score.composite_score + 1e-9).map("{:.1f}".format), "Sharpe": score.sharpe_ratio.map("{:.2f}".format)}))
    subject = f"Mutual fund weekly summary: {nav.index[-6]:%d %b} to {nav.index[-1]:%d %b %Y}"
    body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{subject}</title></head>
<body style="font-family:Arial,sans-serif;color:#1f1b2e;max-width:680px;margin:auto;padding:20px">
<h1 style="font-size:22px;color:#2A0E73;margin:0 0 6px">{subject}</h1>
<p>{(week > 0).sum()} of {len(week)} schemes gained. The average move was {week.mean():+.2f}%.</p>
<h2 style="font-size:17px;margin:32px 0 8px">Largest gains</h2>{moves(week.index[:5])}
<h2 style="font-size:17px;margin:32px 0 8px">Largest falls</h2>{moves(week.index[:-6:-1])}
<h2 style="font-size:17px;margin:32px 0 8px">Highest scorecard ranks</h2>{leaders}
<p style="font-size:12px;color:#5b5670;margin-top:24px">Based on simulated NAV data. Not investment advice.</p></body></html>"""
    return subject, body


def send(subject: str, body: str) -> None:
    missing = [v for v in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "REPORT_TO") if not os.environ.get(v)]
    if missing:
        raise SystemExit(f"Set these environment variables first: {', '.join(missing)}")
    mail = EmailMessage()
    mail["Subject"], mail["From"], mail["To"] = subject, os.environ["SMTP_USER"], os.environ["REPORT_TO"]
    mail.set_content("Open this email in an HTML reader to see the weekly summary.")
    mail.add_alternative(body, subtype="html")
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", 587)), timeout=30) as server:
        server.starttls()
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(mail)
    print(f"Sent to {mail['To']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the weekly performance summary.")
    parser.add_argument("--send", action="store_true", help="Email the summary as well as saving it.")
    args = parser.parse_args()
    subject, body = build()
    OUTPUT.write_text(body, encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(ROOT)}")
    if args.send:
        send(subject, body)
