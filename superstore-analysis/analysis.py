"""
Superstore sales analysis.

Reads data/superstore.csv, cleans it, answers a fixed set of business questions,
writes the answer tables to results/ and the charts to charts/.

Run:  python3 analysis.py
"""

from pathlib import Path
import csv
import json

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
CHARTS = ROOT / "charts"
EXPECTED_FIELDS = 21
SOURCE_URL = ("https://raw.githubusercontent.com/leonism/sample-superstore/"
              "master/data/superstore.csv")

for d in (RESULTS, CHARTS):
    d.mkdir(parents=True, exist_ok=True)

def money_short(v, _pos=None):
    sign = "-" if v < 0 else ""
    a = abs(v)
    return f"{sign}${a/1000:,.0f}k" if a >= 1000 else f"{sign}${a:,.0f}"


MONEY = FuncFormatter(money_short)
PLAIN = FuncFormatter(lambda v, p: f"{v:,.0f}")


# --------------------------------------------------------------------------
# 1. Load and clean
# --------------------------------------------------------------------------

def ensure_raw():
    """Download the source file on first run if it is not in data/."""
    path = DATA / "superstore.csv"
    if path.exists():
        return path
    import urllib.request

    DATA.mkdir(parents=True, exist_ok=True)
    print(f"data/superstore.csv is missing, downloading it from {SOURCE_URL}")
    urllib.request.urlretrieve(SOURCE_URL, path)
    return path


def load_raw():
    """Read the source file line by line so malformed lines can be counted."""
    rows, bad = [], []
    with open(ensure_raw(), newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader)
        for line_no, row in enumerate(reader, start=2):
            if len(row) != EXPECTED_FIELDS:
                bad.append(line_no)
                continue
            rows.append(row)
    df = pd.DataFrame(rows, columns=header)
    return df, bad, header


def clean(df, bad, header):
    log = []

    def record(step, before, after, note=""):
        log.append(
            {"step": step, "rows_before": int(before), "rows_after": int(after),
             "rows_removed": int(before - after), "note": note}
        )

    record("Read source file (raw data rows)", len(df) + len(bad), len(df),
           f"dropped {len(bad)} lines that did not have {EXPECTED_FIELDS} fields "
           f"(trailing non-data lines in the public mirror)")

    # Whitespace
    before = len(df)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].str.strip()
    df = df.replace({"": np.nan})
    record("Strip whitespace and empty strings", before, len(df))

    # Dates
    before = len(df)
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y", errors="coerce")
    df = df.dropna(subset=["Order Date", "Ship Date"])
    record("Parse dates as MM/DD/YYYY", before, len(df))

    # Numbers
    before = len(df)
    for col in ["Sales", "Quantity", "Discount", "Profit", "Postal Code"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["Sales", "Quantity", "Discount", "Profit"])
    record("Cast Sales, Quantity, Discount, Profit to numbers", before, len(df))

    # Postal code is an integer in the source file, so leading zeros are lost
    df["Postal Code"] = df["Postal Code"].fillna(-1).astype("int64")
    df["Postal Code"] = df["Postal Code"].apply(lambda p: f"{p:05d}" if p > 0 else "")

    # Duplicates: checked, not removed. Row ID identifies the order line, and the
    # published totals for this dataset count every line, so the one repeated line
    # stays in and the count is recorded here instead.
    before = len(df)
    dup_lines = int(df.duplicated(subset=[c for c in header if c != "Row ID"]).sum())
    dup_ids = int(df["Row ID"].duplicated().sum())
    record("Check duplicate order lines and duplicate Row IDs", before, len(df),
           f"{dup_lines} line(s) repeat every field except Row ID and {dup_ids} Row ID(s) "
           "repeat; both kept, see README data quality note")

    # Business-rule checks
    before = len(df)
    df = df[df["Ship Date"] >= df["Order Date"]]
    record("Keep rows where Ship Date is on or after Order Date", before, len(df))

    before = len(df)
    df = df[(df["Quantity"] > 0) & (df["Sales"] > 0)]
    record("Keep rows with Quantity > 0 and Sales > 0", before, len(df))

    before = len(df)
    df = df[(df["Discount"] >= 0) & (df["Discount"] <= 1)]
    record("Keep rows with Discount between 0 and 1", before, len(df))

    # Derived columns
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.month
    df["Year Month"] = df["Order Date"].dt.to_period("M").astype(str)
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Unit Price"] = df["Sales"] / df["Quantity"]
    df["Loss Line"] = df["Profit"] < 0
    bins = [-0.001, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
    labels = ["0%", "1-10%", "11-20%", "21-30%", "31-40%", "41-50%", "Over 50%"]
    df["Discount Band"] = pd.cut(df["Discount"], bins=bins, labels=labels)

    df = df.sort_values(["Order Date", "Order ID", "Row ID"]).reset_index(drop=True)
    return df, log


def write_cleaning_log(log, df):
    pd.DataFrame(log).to_csv(RESULTS / "00_cleaning_log.csv", index=False)
    return log


# --------------------------------------------------------------------------
# 2. Analysis
# --------------------------------------------------------------------------

def pct(x):
    return float(round(x * 100, 2))


def overall_kpis(df):
    orders = df["Order ID"].nunique()
    kpi = {
        "order_lines": int(len(df)),
        "orders": int(orders),
        "customers": int(df["Customer ID"].nunique()),
        "products": int(df["Product ID"].nunique()),
        "sub_categories": int(df["Sub-Category"].nunique()),
        "states": int(df["State"].nunique()),
        "cities": int(df["City"].nunique()),
        "first_order_date": str(df["Order Date"].min().date()),
        "last_order_date": str(df["Order Date"].max().date()),
        "total_sales": round(float(df["Sales"].sum()), 2),
        "total_profit": round(float(df["Profit"].sum()), 2),
        "profit_margin_pct": pct(df["Profit"].sum() / df["Sales"].sum()),
        "avg_order_value": round(float(df["Sales"].sum() / orders), 2),
        "avg_line_sales": round(float(df["Sales"].mean()), 2),
        "total_units": int(df["Quantity"].sum()),
        "avg_discount_pct": pct(df["Discount"].mean()),
        "revenue_share_with_discount_pct": pct(
            df.loc[df["Discount"] > 0, "Sales"].sum() / df["Sales"].sum()),
        "loss_line_share_pct": pct(df["Loss Line"].mean()),
        "loss_lines": int(df["Loss Line"].sum()),
        "total_loss_from_loss_lines": round(float(df.loc[df["Loss Line"], "Profit"].sum()), 2),
    }
    pd.DataFrame([kpi]).T.rename(columns={0: "value"}).to_csv(RESULTS / "01_overall_kpis.csv")
    return kpi


def yearly_trend(df):
    g = df.groupby("Order Year").agg(
        orders=("Order ID", "nunique"),
        customers=("Customer ID", "nunique"),
        sales=("Sales", "sum"),
        profit=("Profit", "sum"),
        units=("Quantity", "sum"),
        avg_discount=("Discount", "mean"),
        loss_line_share=("Loss Line", "mean"),
    ).reset_index()
    g["margin_pct"] = g["profit"] / g["sales"] * 100
    g["avg_order_value"] = g["sales"] / g["orders"]
    g["sales_growth_pct"] = g["sales"].pct_change() * 100
    g["profit_growth_pct"] = g["profit"].pct_change() * 100
    g["avg_discount_pct"] = g["avg_discount"] * 100
    g["loss_line_share_pct"] = g["loss_line_share"] * 100
    out = g[["Order Year", "orders", "customers", "sales", "profit", "margin_pct",
             "avg_order_value", "sales_growth_pct", "profit_growth_pct",
             "avg_discount_pct", "loss_line_share_pct"]].round(2)
    out.to_csv(RESULTS / "02_yearly_trend.csv", index=False)
    return out


def monthly_trend(df):
    g = df.groupby("Year Month").agg(sales=("Sales", "sum"), profit=("Profit", "sum"),
                                     orders=("Order ID", "nunique")).reset_index()
    g["margin_pct"] = (g["profit"] / g["sales"] * 100).round(2)
    g = g.round({"sales": 2, "profit": 2})
    g.to_csv(RESULTS / "03_monthly_trend.csv", index=False)

    season = df.groupby("Order Month").agg(sales=("Sales", "sum"),
                                           profit=("Profit", "sum")).reset_index()
    season["avg_monthly_sales"] = season["sales"] / df["Order Year"].nunique()
    season["margin_pct"] = season["profit"] / season["sales"] * 100
    season = season.round(2)
    season.to_csv(RESULTS / "04_month_seasonality.csv", index=False)
    return g, season


def category_analysis(df):
    cat = df.groupby("Category").agg(
        sales=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique"),
        units=("Quantity", "sum"), avg_discount=("Discount", "mean"),
        loss_line_share=("Loss Line", "mean")).reset_index()
    cat["margin_pct"] = cat["profit"] / cat["sales"] * 100
    cat["sales_share_pct"] = cat["sales"] / cat["sales"].sum() * 100
    cat["profit_share_pct"] = cat["profit"] / cat["profit"].sum() * 100
    cat["avg_discount_pct"] = cat["avg_discount"] * 100
    cat["loss_line_share_pct"] = cat["loss_line_share"] * 100
    cat = cat[["Category", "sales", "sales_share_pct", "profit", "profit_share_pct",
               "margin_pct", "orders", "units", "avg_discount_pct",
               "loss_line_share_pct"]].sort_values("profit", ascending=False).round(2)
    cat.to_csv(RESULTS / "05_category.csv", index=False)

    sub = df.groupby(["Category", "Sub-Category"]).agg(
        sales=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique"),
        units=("Quantity", "sum"), avg_discount=("Discount", "mean"),
        loss_line_share=("Loss Line", "mean")).reset_index()
    sub["margin_pct"] = sub["profit"] / sub["sales"] * 100
    sub["sales_share_pct"] = sub["sales"] / sub["sales"].sum() * 100
    sub["avg_discount_pct"] = sub["avg_discount"] * 100
    sub["loss_line_share_pct"] = sub["loss_line_share"] * 100
    sub = sub[["Sub-Category", "Category", "sales", "sales_share_pct", "profit",
               "margin_pct", "orders", "units", "avg_discount_pct",
               "loss_line_share_pct"]].sort_values("profit", ascending=False).round(2)
    sub.to_csv(RESULTS / "06_sub_category.csv", index=False)
    return cat, sub


def discount_analysis(df):
    bands = df.groupby("Discount Band", observed=True).agg(
        lines=("Row ID", "count"), sales=("Sales", "sum"), profit=("Profit", "sum"),
        avg_discount=("Discount", "mean"), loss_line_share=("Loss Line", "mean")).reset_index()
    bands["sales_share_pct"] = bands["sales"] / bands["sales"].sum() * 100
    bands["margin_pct"] = bands["profit"] / bands["sales"] * 100
    bands["profit_per_line"] = bands["profit"] / bands["lines"]
    bands["avg_discount_pct"] = bands["avg_discount"] * 100
    bands["loss_line_share_pct"] = bands["loss_line_share"] * 100
    bands = bands[["Discount Band", "lines", "sales", "sales_share_pct", "profit",
                   "margin_pct", "profit_per_line", "avg_discount_pct",
                   "loss_line_share_pct"]].round(2)
    bands.to_csv(RESULTS / "07_discount_bands.csv", index=False)

    by_rate = df.groupby("Discount").agg(
        lines=("Row ID", "count"), sales=("Sales", "sum"), profit=("Profit", "sum")).reset_index()
    by_rate["margin_pct"] = by_rate["profit"] / by_rate["sales"] * 100
    by_rate["discount_pct"] = by_rate["Discount"] * 100
    by_rate = by_rate[["discount_pct", "lines", "sales", "profit", "margin_pct"]].round(2)
    by_rate.to_csv(RESULTS / "08_profit_by_discount_rate.csv", index=False)

    corr = float(df["Discount"].corr(df["Profit Margin"]))
    corr_profit = float(df["Discount"].corr(df["Profit"]))

    # Counterfactual arithmetic on the same rows, no modelling
    disc_20 = df[df["Discount"] >= 0.20]
    counterfactual = {
        "lines_at_or_above_20pct": int(len(disc_20)),
        "sales_share_at_or_above_20pct_pct": pct(disc_20["Sales"].sum() / df["Sales"].sum()),
        "profit_from_lines_at_or_above_20pct": round(float(disc_20["Profit"].sum()), 2),
        "margin_at_or_above_20pct_pct": pct(disc_20["Profit"].sum() / disc_20["Sales"].sum()),
        "total_profit_without_those_lines": round(
            float(df["Profit"].sum() - disc_20["Profit"].sum()), 2),
        "profit_change_pct": pct(
            (df["Profit"].sum() - disc_20["Profit"].sum()) / df["Profit"].sum() - 1),
        "discount_profit_margin_correlation": round(corr, 3),
        "discount_profit_correlation": round(corr_profit, 3),
    }
    pd.DataFrame([counterfactual]).T.rename(columns={0: "value"}).to_csv(
        RESULTS / "09_discount_counterfactual.csv")
    return bands, by_rate, counterfactual


def loss_analysis(df):
    losses = df[df["Loss Line"]]
    by_cat = losses.groupby("Category").agg(
        loss_lines=("Row ID", "count"), loss=("Profit", "sum"),
        loss_sales=("Sales", "sum")).reset_index()
    by_cat["share_of_all_loss_lines_pct"] = by_cat["loss_lines"] / len(losses) * 100
    by_cat["share_of_total_loss_pct"] = by_cat["loss"] / losses["Profit"].sum() * 100
    by_cat.round(2).to_csv(RESULTS / "10_losses_by_category.csv", index=False)

    prod = df.groupby("Product ID").agg(
        Product_Name=("Product Name", "first"), Category=("Category", "first"),
        Sub_Category=("Sub-Category", "first"), sales=("Sales", "sum"),
        profit=("Profit", "sum"), units=("Quantity", "sum"),
        lines=("Row ID", "count"), avg_discount=("Discount", "mean")).reset_index()
    prod["margin_pct"] = prod["profit"] / prod["sales"] * 100
    prod["avg_discount_pct"] = prod["avg_discount"] * 100
    prod = prod.sort_values("profit")
    prod.round(2).to_csv(RESULTS / "11_product_profit_all.csv", index=False)
    prod.head(15).round(2).to_csv(RESULTS / "12_products_worst.csv", index=False)
    prod.tail(10).sort_values("profit", ascending=False).round(2).to_csv(
        RESULTS / "13_products_best.csv", index=False)

    states = df.groupby(["Region", "State"]).agg(
        sales=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique"),
        customers=("Customer ID", "nunique"), avg_discount=("Discount", "mean")).reset_index()
    states["margin_pct"] = states["profit"] / states["sales"] * 100
    states["avg_discount_pct"] = states["avg_discount"] * 100
    states = states.sort_values("profit")
    states.round(2).to_csv(RESULTS / "14_state_profit.csv", index=False)

    region = df.groupby("Region").agg(
        sales=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique"),
        states=("State", "nunique"), avg_discount=("Discount", "mean")).reset_index()
    region["margin_pct"] = region["profit"] / region["sales"] * 100
    region["sales_share_pct"] = region["sales"] / region["sales"].sum() * 100
    region["avg_discount_pct"] = region["avg_discount"] * 100
    region.round(2).to_csv(RESULTS / "15_region.csv", index=False)

    summary = {
        "loss_lines": int(len(losses)),
        "loss_line_share_pct": pct(len(losses) / len(df)),
        "total_loss": round(float(losses["Profit"].sum()), 2),
        "loss_sales": round(float(losses["Sales"].sum()), 2),
        "products_with_negative_total_profit": int((prod["profit"] < 0).sum()),
        "products_total": int(len(prod)),
        "worst_product": prod.iloc[0]["Product_Name"],
        "worst_product_profit": round(float(prod.iloc[0]["profit"]), 2),
        "states_with_negative_profit": int((states["profit"] < 0).sum()),
        "states_total": int(len(states)),
        "worst_state": states.iloc[0]["State"],
        "worst_state_profit": round(float(states.iloc[0]["profit"]), 2),
        "best_state": states.iloc[-1]["State"],
        "best_state_profit": round(float(states.iloc[-1]["profit"]), 2),
    }
    return prod, states, region, summary


def shipping_analysis(df):
    mode = df.groupby("Ship Mode").agg(
        lines=("Row ID", "count"), orders=("Order ID", "nunique"), sales=("Sales", "sum"),
        profit=("Profit", "sum"), avg_ship_days=("Ship Days", "mean"),
        avg_discount=("Discount", "mean"), loss_line_share=("Loss Line", "mean")).reset_index()
    mode["sales_share_pct"] = mode["sales"] / mode["sales"].sum() * 100
    mode["margin_pct"] = mode["profit"] / mode["sales"] * 100
    mode["avg_discount_pct"] = mode["avg_discount"] * 100
    mode["loss_line_share_pct"] = mode["loss_line_share"] * 100
    mode = mode[["Ship Mode", "lines", "orders", "sales", "sales_share_pct", "profit",
                 "margin_pct", "avg_ship_days", "avg_discount_pct",
                 "loss_line_share_pct"]].sort_values("sales", ascending=False).round(2)
    mode.to_csv(RESULTS / "16_ship_mode.csv", index=False)

    days = df.groupby("Ship Days").agg(
        lines=("Row ID", "count"), sales=("Sales", "sum"), profit=("Profit", "sum"),
        avg_discount=("Discount", "mean")).reset_index()
    days["margin_pct"] = days["profit"] / days["sales"] * 100
    days["sales_share_pct"] = days["sales"] / days["sales"].sum() * 100
    days["avg_discount_pct"] = days["avg_discount"] * 100
    days = days[["Ship Days", "lines", "sales", "sales_share_pct", "profit", "margin_pct",
                 "avg_discount_pct"]].round(2)
    days.to_csv(RESULTS / "17_ship_days.csv", index=False)

    # Bucketed so each bucket has enough lines to compare
    buckets = pd.cut(df["Ship Days"], bins=[-0.1, 2, 4, 6, 8, 30],
                     labels=["0-2 days", "3-4 days", "5-6 days", "7-8 days", "9+ days"])
    b = df.groupby(buckets, observed=True).agg(
        lines=("Row ID", "count"), sales=("Sales", "sum"), profit=("Profit", "sum"),
        avg_discount=("Discount", "mean")).reset_index(names="Ship Days Bucket")
    b["margin_pct"] = b["profit"] / b["sales"] * 100
    b["avg_discount_pct"] = b["avg_discount"] * 100
    b["sales_share_pct"] = b["sales"] / b["sales"].sum() * 100
    b = b[["Ship Days Bucket", "lines", "sales", "sales_share_pct", "profit", "margin_pct",
           "avg_discount_pct"]].round(2)
    b.to_csv(RESULTS / "18_ship_days_bucket.csv", index=False)

    # Does speed itself explain profit, or is it the discount that comes with it?
    stats = {
        "ship_days_profit_margin_correlation": round(
            float(df["Ship Days"].corr(df["Profit Margin"])), 3),
        "ship_days_discount_correlation": round(
            float(df["Ship Days"].corr(df["Discount"])), 3),
        "fastest_mode": mode.sort_values("avg_ship_days").iloc[0]["Ship Mode"],
        "fastest_mode_days": float(mode["avg_ship_days"].min()),
        "slowest_mode": mode.sort_values("avg_ship_days").iloc[-1]["Ship Mode"],
        "slowest_mode_days": float(mode["avg_ship_days"].max()),
        "mode_with_highest_margin": mode.sort_values("margin_pct").iloc[-1]["Ship Mode"],
        "mode_with_highest_margin_pct": float(mode["margin_pct"].max()),
        "mode_with_lowest_margin": mode.sort_values("margin_pct").iloc[0]["Ship Mode"],
        "mode_with_lowest_margin_pct": float(mode["margin_pct"].min()),
        "orders_5_plus_days_pct": pct((df["Ship Days"] >= 5).mean()),
        "median_ship_days": float(df["Ship Days"].median()),
    }
    return mode, days, b, stats


def customer_analysis(df):
    cust = df.groupby(["Customer ID", "Customer Name", "Segment"]).agg(
        orders=("Order ID", "nunique"), sales=("Sales", "sum"), profit=("Profit", "sum"),
        units=("Quantity", "sum"), avg_discount=("Discount", "mean")).reset_index()
    cust["margin_pct"] = cust["profit"] / cust["sales"] * 100
    cust["avg_discount_pct"] = cust["avg_discount"] * 100
    cust = cust.sort_values("profit", ascending=False).round(2)
    # Customer names and IDs never leave this function: published tables and
    # charts use anonymous labels, so the output is safe to share.
    keep = ["Segment", "orders", "sales", "profit", "units", "margin_pct",
            "avg_discount_pct"]
    top = cust.head(10)[keep].copy()
    top.insert(0, "Customer", [f"Top {i}" for i in range(1, 11)])
    bottom = cust.tail(10).sort_values("profit")[keep].copy()
    bottom.insert(0, "Customer", [f"Bottom {i}" for i in range(1, 11)])
    top.to_csv(RESULTS / "19_customers_top10_anonymised.csv", index=False)
    bottom.to_csv(RESULTS / "20_customers_bottom10_anonymised.csv", index=False)
    cust = cust.reset_index(drop=True)

    s = cust["profit"].sort_values(ascending=False).reset_index(drop=True)
    n = len(s)
    top10pct_n = int(round(n * 0.10))
    conc = {
        "customers": int(n),
        "top_10pct_customers": top10pct_n,
        "top_10pct_profit_share_pct": pct(s.head(top10pct_n).sum() / s.sum()),
        "top_10_customers_profit_share_pct": pct(s.head(10).sum() / s.sum()),
        "customers_with_negative_profit": int((s < 0).sum()),
        "negative_profit_customers_total_loss": round(float(s[s < 0].sum()), 2),
        "best_customer": "Top 1 (anonymised)",
        "best_customer_profit": float(cust.iloc[0]["profit"]),
        "worst_customer": "Bottom 1 (anonymised)",
        "worst_customer_profit": float(cust.iloc[-1]["profit"]),
    }

    seg = df.groupby("Segment").agg(
        orders=("Order ID", "nunique"), customers=("Customer ID", "nunique"),
        sales=("Sales", "sum"), profit=("Profit", "sum"),
        avg_discount=("Discount", "mean")).reset_index()
    seg["margin_pct"] = seg["profit"] / seg["sales"] * 100
    seg["sales_share_pct"] = seg["sales"] / seg["sales"].sum() * 100
    seg["avg_discount_pct"] = seg["avg_discount"] * 100
    seg.round(2).to_csv(RESULTS / "22_segment.csv", index=False)
    return top, bottom, conc, seg


# --------------------------------------------------------------------------
# 3. Charts
# --------------------------------------------------------------------------

def style():
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.edgecolor": "#444444",
        "axes.grid": True,
        "grid.color": "#dddddd",
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "legend.frameon": False,
    })


BLUE = "#2f6fb5"
ORANGE = "#e07b39"
RED = "#c0392b"
GREEN = "#2e8b57"
GREY = "#8a8a8a"


def save(fig, name):
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


def chart_monthly(monthly):
    m = monthly.copy()
    m["date"] = pd.to_datetime(m["Year Month"] + "-01")
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.bar(m["date"], m["sales"], width=22, color=BLUE, alpha=0.85, label="Sales")
    ax.set_ylabel("Sales")
    ax.yaxis.set_major_formatter(MONEY)
    ax2 = ax.twinx()
    ax2.plot(m["date"], m["profit"], color=ORANGE, linewidth=1.8, label="Profit")
    ax2.axhline(0, color=GREY, linewidth=0.8)
    ax2.set_ylabel("Profit")
    ax2.yaxis.set_major_formatter(MONEY)
    ax2.grid(False)
    ax.set_title("Monthly sales and profit, January 2015 to December 2018")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=2)
    ax.set_axisbelow(True)
    save(fig, "01_monthly_sales_profit.png")


def chart_yearly(yearly):
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(7.5, 5.6), sharex=True,
                                 gridspec_kw={"height_ratios": [2, 1]})
    x = np.arange(len(yearly))
    ax.bar(x, yearly["sales"], color=BLUE, width=0.55, label="Sales")
    ax.set_ylabel("Sales")
    ax.yaxis.set_major_formatter(MONEY)
    for xi, (sales, profit) in enumerate(zip(yearly["sales"], yearly["profit"])):
        ax.text(xi, sales * 0.94, f"${sales/1000:,.0f}k", ha="center", va="top",
                fontsize=9, color="white")
        ax.text(xi, sales * 0.45, f"profit\n${profit/1000:,.0f}k", ha="center",
                va="center", color="white", fontsize=9)
    ax.set_ylim(0, yearly["sales"].max() * 1.08)
    ax.set_title("Sales up 52% from 2015 to 2018, margin peaked in 2017")

    ax2.plot(x, yearly["margin_pct"], color=ORANGE, marker="o", linewidth=2)
    ax2.set_ylabel("Margin (%)")
    ax2.set_ylim(0, max(yearly["margin_pct"]) * 1.35)
    ax2.set_xticks(x)
    ax2.set_xticklabels(yearly["Order Year"].astype(str))
    ax2.set_xlabel("Order year")
    for xi, v in enumerate(yearly["margin_pct"]):
        ax2.annotate(f"{v:.1f}%", (xi, v), textcoords="offset points", xytext=(0, 8),
                     ha="center", color=ORANGE, fontsize=9, fontweight="bold")
    save(fig, "02_yearly_sales_margin.png")


def chart_subcategory(sub):
    s = sub.sort_values("profit")
    fig, ax = plt.subplots(figsize=(8, 7))
    colors = [RED if v < 0 else GREEN for v in s["profit"]]
    ax.barh(s["Sub-Category"], s["profit"], color=colors, alpha=0.9)
    ax.axvline(0, color="#333333", linewidth=1)
    ax.set_xlabel("Total profit, 2015 to 2018")
    ax.xaxis.set_major_formatter(MONEY)
    for y, (v, m) in enumerate(zip(s["profit"], s["margin_pct"])):
        if v >= 0:
            ax.text(v + 700, y, f"${v/1000:,.1f}k ({m:.1f}%)", va="center", ha="left",
                    fontsize=8)
        else:
            ax.text(700, y, f"${v/1000:,.1f}k ({m:.1f}%)", va="center", ha="left",
                    fontsize=8, color=RED, fontweight="bold")
    ax.set_xlim(s["profit"].min() * 1.12, s["profit"].max() * 1.4)
    ax.set_title("Profit by sub-category (margin in brackets)")
    save(fig, "03_subcategory_profit.png")


def chart_category(cat):
    c = cat.sort_values("sales_share_pct")
    fig, ax = plt.subplots(figsize=(8, 3.9))
    y = np.arange(len(c))
    ax.barh(y + 0.19, c["sales_share_pct"], height=0.36, color=BLUE,
            label="Share of sales")
    ax.barh(y - 0.19, c["profit_share_pct"], height=0.36, color=GREEN,
            label="Share of profit")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{n}\n(margin {m:.1f}%)" for n, m in zip(c["Category"],
                                                                 c["margin_pct"])],
                       fontsize=9)
    ax.set_xlabel("Share of the four-year total (%)")
    for yy, (s, p) in enumerate(zip(c["sales_share_pct"], c["profit_share_pct"])):
        ax.text(s + 0.8, yy + 0.19, f"{s:.1f}%", va="center", fontsize=9)
        ax.text(p + 0.8, yy - 0.19, f"{p:.1f}%", va="center", fontsize=9)
    ax.set_xlim(0, max(c["sales_share_pct"].max(), c["profit_share_pct"].max()) * 1.18)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    ax.set_title("Furniture is a third of sales and 6% of profit", pad=26)
    save(fig, "04_category_sales_profit.png")


def chart_discount(bands):
    fig, ax = plt.subplots(figsize=(8.5, 4.7))
    x = np.arange(len(bands))
    colors = [RED if m < 0 else GREEN for m in bands["margin_pct"]]
    ax.bar(x, bands["margin_pct"], color=colors, alpha=0.9, width=0.6)
    ax.axhline(0, color="#333333", linewidth=1)
    ticks = [f"{b}\n{s:.0f}% of sales" for b, s in zip(bands["Discount Band"],
                                                     bands["sales_share_pct"])]
    ax.set_xticks(x)
    ax.set_xticklabels(ticks, fontsize=9)
    ax.set_xlabel("Discount band, and that band's share of total sales")
    ax.set_ylabel("Profit margin (%)")
    lo = min(bands["margin_pct"].min(), 0)
    ax.set_ylim(lo * 1.18, max(bands["margin_pct"].max() * 1.3, 5))
    for i, v in enumerate(bands["margin_pct"]):
        ax.text(i, v + (1.2 if v >= 0 else -1.2), f"{v:.1f}%", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=9, fontweight="bold")
    ax.set_title("Profit turns negative once the discount passes 20%")
    save(fig, "05_discount_bands_margin.png")


def chart_discount_scatter(df):
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.scatter(df["Discount"] * 100, df["Profit Margin"] * 100, s=6, alpha=0.15,
               color=BLUE, linewidths=0)
    med = df.groupby("Discount")["Profit Margin"].median() * 100
    med = med[(med > -160) & (med < 75)]
    ax.plot(med.index * 100, med.values, color=ORANGE, marker="o", linewidth=2,
            label="Median margin at each discount level")
    ax.axhline(0, color="#333333", linewidth=1)
    ax.set_xlabel("Discount (%), one dot per order line")
    ax.set_ylabel("Profit margin of the order line (%)")
    ax.set_ylim(-160, 75)
    ax.legend(loc="lower left")
    ax.set_title("Discount against profit margin, every order line")
    save(fig, "06_discount_vs_margin_scatter.png")


def chart_shipmode(mode, buckets):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    m = mode.sort_values("avg_ship_days")
    x = np.arange(len(m))
    ax1.bar(x, m["avg_ship_days"], color=BLUE, width=0.55)
    ax1.set_xticks(x)
    ax1.set_xticklabels([s.replace(" Class", "\nClass") for s in m["Ship Mode"]], fontsize=8)
    ax1.set_ylabel("Average delivery days")
    for i, (d, share) in enumerate(zip(m["avg_ship_days"], m["sales_share_pct"])):
        ax1.text(i, d, f"{d:.1f}d", ha="center", va="bottom", fontsize=9)
        if d > 0.8:
            ax1.text(i, d * 0.45, f"{share:.0f}%\nof sales", ha="center", va="center",
                     color="white", fontsize=8)
        else:
            ax1.text(i, d + 0.4, f"{share:.0f}% of sales", ha="center", va="bottom",
                     color="#555555", fontsize=8)
    ax1.set_title("Delivery speed by shipping mode")

    b = buckets
    x2 = np.arange(len(b))
    colors = [RED if v < 0 else GREEN for v in b["margin_pct"]]
    ax2.bar(x2, b["margin_pct"], color=colors, width=0.55)
    ax2.axhline(0, color="#333333", linewidth=1)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(b["Ship Days Bucket"], fontsize=9)
    ax2.set_xlabel("Delivery time")
    ax2.set_ylabel("Profit margin (%)")
    for i, v in enumerate(b["margin_pct"]):
        ax2.text(i, v, f"{v:.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    ax2.set_title("Profit margin by delivery time")
    save(fig, "07_shipping_mode_and_delivery.png")


def chart_states(states):
    s = states.sort_values("profit")
    worst, best = s.head(10), s.tail(10).sort_values("profit", ascending=False)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
    ax1.barh(worst["State"], worst["profit"], color=RED, alpha=0.9)
    ax1.axvline(0, color="#333333", linewidth=1)
    ax1.set_title("Ten states with the lowest profit")
    ax1.xaxis.set_major_formatter(MONEY)
    ax1.set_xlabel("Total profit")
    for y, v in enumerate(worst["profit"]):
        ax1.text(v - 500, y, money_short(v), va="center", ha="right", fontsize=8)
    ax1.set_xlim(worst["profit"].min() * 1.5, 0)

    ax2.barh(best["State"], best["profit"], color=GREEN, alpha=0.9)
    ax2.set_title("Ten states with the highest profit")
    ax2.xaxis.set_major_formatter(MONEY)
    ax2.set_xlabel("Total profit")
    for y, v in enumerate(best["profit"]):
        ax2.text(v + 400, y, money_short(v), va="center", ha="left", fontsize=8)
    ax2.set_xlim(0, best["profit"].max() * 1.3)
    save(fig, "08_states_profit.png")


def chart_customers(top, bottom):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1.barh(top["Customer"][::-1], top["profit"][::-1], color=GREEN, alpha=0.9)
    ax1.set_title("Ten most profitable customers (anonymised)")
    ax1.xaxis.set_major_formatter(MONEY)
    for y, v in enumerate(top["profit"][::-1]):
        ax1.text(v + 120, y, money_short(v), va="center", ha="left", fontsize=8)
    ax1.set_xlim(0, top["profit"].max() * 1.3)

    ax2.barh(bottom["Customer"], bottom["profit"], color=RED, alpha=0.9)
    ax2.set_title("Ten least profitable customers (anonymised)")
    ax2.xaxis.set_major_formatter(MONEY)
    for y, v in enumerate(bottom["profit"]):
        ax2.text(v - 100, y, money_short(v), va="center", ha="right", fontsize=8)
    ax2.set_xlim(bottom["profit"].min() * 1.35, 0)
    save(fig, "09_customers_profit.png")


def chart_heatmap(df):
    pivot = (df.pivot_table(index="Sub-Category", columns="Discount Band",
                            values="Profit", aggfunc="sum", observed=True) / 1000)
    order = df.groupby("Sub-Category")["Sales"].sum().sort_values(ascending=False).index
    pivot = pivot.reindex(order)
    fig, ax = plt.subplots(figsize=(8.5, 7))
    data = pivot.values
    vmax = np.nanmax(np.abs(data))
    ax.set_facecolor("#eeeeee")
    im = ax.imshow(data, cmap="RdYlGn", vmin=-vmax, vmax=vmax, aspect="auto")
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(pivot.columns, rotation=25, ha="right", fontsize=9)
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(pivot.index, fontsize=9)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            if not np.isnan(v) and abs(v) >= 0.5:
                ax.text(j, i, f"{v:,.0f}", ha="center", va="center", fontsize=7,
                        color="#222222")
    ax.set_title("Profit in thousands of dollars by sub-category and discount band\n"
                 "grey cells are discount bands that sub-category never used")
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.7, label="Profit (thousand USD)")
    save(fig, "10_subcategory_discount_heatmap.png")


# --------------------------------------------------------------------------
# 4. Main
# --------------------------------------------------------------------------

def main():
    raw, bad, header = load_raw()
    print(f"raw rows: {len(raw)}, malformed lines dropped: {len(bad)}")
    df, log = clean(raw, bad, header)
    write_cleaning_log(log, df)
    clean_out = df[header].copy()
    clean_out["Order Date"] = df["Order Date"].dt.strftime("%Y-%m-%d")
    clean_out["Ship Date"] = df["Ship Date"].dt.strftime("%Y-%m-%d")
    clean_out["Quantity"] = df["Quantity"].astype(int)
    clean_out.to_csv(DATA / "superstore_clean.csv", index=False)
    print("clean rows:", len(df))

    kpi = overall_kpis(df)
    yearly = yearly_trend(df)
    monthly, season = monthly_trend(df)
    cat, sub = category_analysis(df)
    bands, by_rate, counterfactual = discount_analysis(df)
    prod, states, region, loss_summary = loss_analysis(df)
    mode, days, buckets, ship_stats = shipping_analysis(df)
    cust_top, cust_bottom, conc, seg = customer_analysis(df)

    summary = {
        "cleaning": log,
        "overall": kpi,
        "yearly": yearly.to_dict(orient="records"),
        "category": cat.to_dict(orient="records"),
        "sub_category": sub.to_dict(orient="records"),
        "discount": counterfactual,
        "losses": loss_summary,
        "shipping": ship_stats,
        "customers": conc,
        "region": region.to_dict(orient="records"),
        "segment": seg.to_dict(orient="records"),
    }
    with open(RESULTS / "summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    style()
    chart_monthly(monthly)
    chart_yearly(yearly)
    chart_category(cat)
    chart_subcategory(sub)
    chart_discount(bands)
    chart_discount_scatter(df)
    chart_shipmode(mode, buckets)
    chart_states(states)
    chart_customers(cust_top, cust_bottom)
    chart_heatmap(df)

    print("\n=== KEY FIGURES ===")
    print(json.dumps({k: v for k, v in summary.items() if k != "cleaning"}, indent=2,
                     default=str))


if __name__ == "__main__":
    main()
