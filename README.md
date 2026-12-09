# Sales Performance Analysis

Retail sales work in SQL, Python and Power BI. The main project is the Superstore analysis in
[`superstore-analysis/`](superstore-analysis/).

## Superstore Sales Analysis

An end-to-end analysis of the public Kaggle Superstore dataset: four years of US retail orders,
January 2015 to December 2018. 9,994 order lines, 5,009 orders, 793 customers.

| Metric | Value |
| --- | --- |
| Sales | $2,297,200.86 |
| Profit | $286,397.02 |
| Profit margin | 12.47% |
| Orders | 5,009 |
| Customers | 793 |
| Average order value | $458.61 |
| Order lines that lost money | 1,871 (18.72%), together -$156,131.29 |

It covers sales and profit over time, which categories and sub-categories make or lose money,
what discounting does to profit, which products and states lose money, shipping, customers and
segments, and how concentrated the profit is.

The full write-up is in [`superstore-analysis/README.md`](superstore-analysis/README.md): the
questions, the method, the results with the numbers behind them, and how to reproduce it.

- [`superstore-analysis/analysis.py`](superstore-analysis/analysis.py) cleans the raw file and
  writes every result and chart.
- [`superstore-analysis/sql/`](superstore-analysis/sql/) has the table DDL, row count, KPI
  queries and the analysis queries (T-SQL).
- [`superstore-analysis/results/`](superstore-analysis/results/) has the aggregate CSVs and
  `summary.json`.
- [`superstore-analysis/charts/`](superstore-analysis/charts/) has the charts.

The raw data is not in this repo. The Kaggle page lists the licence as "Other (specified in
description)" and does not clearly allow redistribution, so `analysis.py` downloads the file
from a public mirror on first run.

## Earlier practice: Excel, SQL Server, Power BI

The repo also holds an earlier practice pass on a retail dataset with more than 17,000 records:
cleaned in Excel, imported into SQL Server, queried for sales and customer KPIs, and shown in a
Power BI dashboard with KPI cards, sales by city, trends over time, payment methods and customer
retention.

- [`sql/row_count.sql`](sql/row_count.sql): row count for the imported table.
- [`sql/kpi_queries.sql`](sql/kpi_queries.sql): order counts, revenue, average order value, and
  the customer KPIs.

Those two scripts target the table from that first pass, not the Superstore schema. The
Superstore queries are in [`superstore-analysis/sql/`](superstore-analysis/sql/).
