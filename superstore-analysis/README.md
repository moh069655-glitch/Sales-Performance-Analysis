# Superstore Sales Analysis

An analysis of four years of US retail orders: where the sales come from, where the profit
comes from, and where it leaks away. The dataset is the public Kaggle Superstore file:
9,994 order lines, 5,009 orders, 793 customers, January 2015 to December 2018.

Headline numbers for the whole period:

| Metric | Value |
| --- | --- |
| Sales | $2,297,200.86 |
| Profit | $286,397.02 |
| Profit margin | 12.47% |
| Orders | 5,009 |
| Customers | 793 |
| Average order value | $458.61 |
| Average discount | 15.62% |
| Order lines that lost money | 1,871 (18.72%), together -$156,131.29 |

## Questions

1. How have sales and profit moved from 2015 to 2018, and does the growth come from more
   orders or bigger orders?
2. Which categories and sub-categories make the profit, and which ones destroy it?
3. What does discounting do to profit?
4. Which products, states and regions lose money?
5. Does shipping mode or delivery time have anything to do with profit?
6. Which customers and segments matter most?
7. How concentrated is the profit?

## Data

**Source:** [Superstore Dataset on Kaggle](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final),
21 columns: order and ship dates, ship mode, customer, segment, location, product,
category, sub-category, sales, quantity, discount and profit.

Kaggle requires an account to download, so `analysis.py` fetches the same file from a public
GitHub mirror of it
([raw CSV](https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv))
on the first run. The mirror matches the Kaggle schema column for column and the row totals
($2,297,200.86 sales, $286,397.02 profit over 9,994 rows) are the same ones the dataset is
normally quoted with.

**Licence.** The Kaggle page lists the licence as "Other (specified in description)". The
description says: "I do not own this data. I merely found it from the Tableau website. All
credits to the original authors/creators. For educational purposes only." (checked on the
Kaggle page, December 2026). That is not a clear grant to redistribute, and the uploader does
not own the data. For that reason **this repository does not include the dataset, raw or
cleaned**. `analysis.py` downloads it on first run and writes the cleaned file locally;
both are gitignored. Using the data for learning and analysis, as done here, fits the
"educational purposes only" note. Do not re-publish the data from this repo. Customer names
are also left out of every table and chart: customers appear as "Top 1" to "Top 10" and
"Bottom 1" to "Bottom 10".

**What the cleaning step does** (`results/00_cleaning_log.csv` records every step with row counts):

| Step | Effect |
| --- | --- |
| Read the file line by line | The mirror file carries 806 trailing non-data lines (region manager names and a stray column fragment) after the last real order. Any line without 21 fields is dropped: 10,800 lines in, 9,994 order lines out. |
| Parse dates | `Order Date` and `Ship Date` read as MM/DD/YYYY and written back as ISO dates. No unparseable values. |
| Cast numbers | Sales, quantity, discount, profit and postal code to numeric. No failures. |
| Postal code | Stored as an integer in the source, which loses leading zeros. Padded back to 5 digits. |
| Duplicates | One order line repeats every field except `Row ID`. It is kept, because `Row ID` identifies the line and the published totals for this dataset count it; the check is recorded rather than silently dropped. |
| Business rules | Ship date on or after order date, quantity and sales above zero, discount between 0 and 1. Zero rows failed any of the three. |

The result is `data/superstore_clean.csv` (created locally, not committed): 9,994 rows, the original 21 columns, ISO dates,
5-digit postal codes, sorted by order date. Everything the analysis needs beyond that
(ship days, year, month, margin, discount band) is derived in code, not baked into the file.

## Method

- `analysis.py` does the cleaning, the analysis and the charts in one pass. It writes one CSV
  per question to `results/` and ten charts to `charts/`.
- **Profit margin** is always sales-weighted: total profit divided by total sales, never the
  average of line-level margins, which would let $5 orders dominate.
- **Delivery time** is ship date minus order date, in days.
- **Discount bands** group the discount rate: 0%, 1-10%, 11-20%, 21-30%, 31-40%, 41-50%, over 50%.
- **Loss line** means an order line with negative profit.
- The SQL in `sql/` is written for SQL Server (T-SQL) and answers the same questions. **It
  was not run on a SQL Server instance.** It was cross-checked another way: the same
  aggregation logic was run in SQLite over the cleaned CSV and compared with the Python
  output, and the two agree to the cent (differences are one-cent floating-point rounding).
  That confirms the logic, not T-SQL syntax or the `BULK INSERT` step; test those on your
  own server.

## Results

### 1. Sales grow, margin does not

![Monthly sales and profit](charts/01_monthly_sales_profit.png)

| Year | Orders | Sales | Profit | Margin | Avg order value |
| --- | --- | --- | --- | --- | --- |
| 2015 | 969 | $484,247.50 | $49,543.97 | 10.23% | $499.74 |
| 2016 | 1,038 | $470,532.51 | $61,618.60 | 13.10% | $453.31 |
| 2017 | 1,315 | $609,205.60 | $81,795.17 | 13.43% | $463.27 |
| 2018 | 1,687 | $733,215.26 | $93,439.27 | 12.74% | $434.63 |

Sales rose 51.4% from 2015 to 2018 and profit rose 88.6%, but the growth is entirely volume:
orders are up 74% while the average order value fell 13% from $499.74 to $434.63. 2016 is the
only year sales went down (-2.83%) and it was also the year margin jumped from 10.23% to
13.10%, which is why profit still grew 24.37%.

![Yearly sales and margin](charts/02_yearly_sales_margin.png)

The year has a clear shape: November, December and September together carry 42.9% of all
sales. November alone averages $88,115 of sales per year, more than five times February.

### 2. Technology and Office Supplies carry the profit, Furniture barely participates

![Category shares](charts/04_category_sales_profit.png)

| Category | Sales | Share of sales | Profit | Share of profit | Margin | Loss lines |
| --- | --- | --- | --- | --- | --- | --- |
| Technology | $836,154.03 | 36.4% | $145,454.95 | 50.8% | 17.40% | 14.67% |
| Office Supplies | $719,047.03 | 31.3% | $122,490.80 | 42.8% | 17.04% | 14.70% |
| Furniture | $741,999.80 | 32.3% | $18,451.27 | 6.4% | 2.49% | 33.66% |

Furniture is a third of sales and 6% of profit. A third of its order lines lose money, more
than twice the rate of the other two categories.

![Profit by sub-category](charts/03_subcategory_profit.png)

At sub-category level the spread is wider than the category view suggests:

- Copiers make $55,617.82 on $149,528.03 (37.20%) and never sell at a loss.
- Paper makes $34,053.57 at a 43.39% margin, Envelopes $6,964.18 at 42.27%, Labels $5,546.25 at 44.42%.
- Machines sell $189,238.63 and keep $3,384.76 (1.79%) because the average discount on them is 30.61%.
- Tables lose $17,725.48 on $206,965.53 of sales (-8.56%) with 63.64% of their lines unprofitable.
  Bookcases lose $3,472.56 and Supplies $1,189.10.

Tables plus Bookcases is -$21,198.04. Had those two sub-categories merely broken even, total
profit would be $307,595.06 instead of $286,397.02.

### 3. Discounting is where the profit goes

![Margin by discount band](charts/05_discount_bands_margin.png)

| Discount | Order lines | Share of sales | Profit | Margin |
| --- | --- | --- | --- | --- |
| 0% | 4,798 | 47.36% | $320,987.60 | 29.51% |
| 1-10% | 94 | 2.37% | $9,029.18 | 16.61% |
| 11-20% | 3,709 | 34.48% | $91,756.30 | 11.58% |
| 21-30% | 227 | 4.49% | -$10,369.28 | -10.05% |
| 31-40% | 233 | 5.70% | -$25,448.19 | -19.44% |
| 41-50% | 77 | 2.80% | -$22,999.54 | -35.71% |
| Over 50% | 856 | 2.80% | -$76,559.05 | -119.20% |

Full-price lines run at a 29.51% margin and are 47% of sales. Every band above 20% loses
money, and the loss deepens with the discount. The correlation between the discount rate and
the profit margin of an order line is -0.864.

![Discount against margin](charts/06_discount_vs_margin_scatter.png)

Lines sold at 20% off or more are 5,050 lines and 49.08% of sales, and they lose $45,038.75
between them, a -4.00% margin. This is arithmetic on the same rows, not a forecast: drop those
lines and the remaining business would have shown $331,435.77 of profit, 15.73% more.

The heatmap shows where the deep discounts sit. Binders is the clearest example: $30,221.76 of
profit overall, but its lines sold above 50% off lose $38,510.50 on their own. Tables loses
money in every discount band above 20% that it uses.

![Sub-category by discount band](charts/10_subcategory_discount_heatmap.png)

### 4. Loss-making products and states

1,871 order lines (18.72%) lose money, -$156,131.29 in total on $468,707.15 of sales. Furniture
supplies 38.16% of those lines and 39.03% of the loss, Office Supplies 47.35% of the lines and
36.26% of the loss, Technology 14.48% of the lines and 24.71% of the loss.

301 of the 1,862 products lose money over the four years. The worst:

| Product | Sub-category | Sales | Profit | Avg discount |
| --- | --- | --- | --- | --- |
| Cubify CubeX 3D Printer Double Head Print | Machines | $11,099.96 | -$8,879.97 | 53.33% |
| Lexmark MX611dhe Monochrome Laser Printer | Machines | $16,829.90 | -$4,589.97 | 40.00% |
| Cubify CubeX 3D Printer Triple Head Print | Machines | $7,999.98 | -$3,839.99 | 50.00% |
| Chromcraft Bull-Nose Wood Oval Conference Tables & Bases | Tables | $9,917.64 | -$2,876.12 | 28.00% |
| Bush Advantage Collection Racetrack Conference Table | Tables | $9,544.72 | -$1,934.40 | 35.00% |

![States](charts/08_states_profit.png)

Ten of the 49 states lose money. Texas is the worst at -$25,729.36 on $170,188.05 of sales,
with an average discount of 37.02%. Then Ohio (-$16,971.38), Pennsylvania (-$15,559.96),
Illinois (-$12,607.89), North Carolina (-$7,490.91), Colorado (-$6,527.86), Tennessee
(-$5,341.69), Arizona (-$3,427.92), Florida (-$3,399.30) and Oregon (-$1,190.47). California
(+$76,381.39) and New York (+$74,038.55) earn the most, and they discount the least, at 7.28%
and 5.53%.

| Region | Sales | Profit | Margin | Avg discount |
| --- | --- | --- | --- | --- |
| West | $725,457.82 | $108,418.45 | 14.94% | 10.93% |
| East | $678,781.24 | $91,522.78 | 13.48% | 14.54% |
| South | $391,721.90 | $46,749.43 | 11.93% | 14.73% |
| Central | $501,239.89 | $39,706.36 | 7.92% | 24.04% |

Central discounts more than twice as much as West and earns half the margin.

### 5. Shipping mode and delivery time are not the problem

![Shipping](charts/07_shipping_mode_and_delivery.png)

| Ship mode | Order lines | Share of sales | Profit | Margin | Avg delivery days |
| --- | --- | --- | --- | --- | --- |
| Standard Class | 5,968 | 59.12% | $164,088.79 | 12.08% | 5.01 |
| Second Class | 1,945 | 19.99% | $57,446.64 | 12.51% | 3.24 |
| First Class | 1,538 | 15.30% | $48,969.84 | 13.93% | 2.18 |
| Same Day | 543 | 5.59% | $15,891.76 | 12.38% | 0.04 |

Delivery speed barely moves the margin. Bucketed by days from order to ship, the margin is
13.55% for 0-2 days, 11.72% for 3-4 days, 12.52% for 5-6 days and 12.34% for 7-8 days. The
correlation between delivery days and line margin is -0.012, effectively zero, and the
correlation between delivery days and discount is 0.00. Standard Class is the slowest mode at
5.01 days, and 40% of all order lines take 5 days or more; its 12.08% margin is only 1.85
points below First Class, which is 2.8 days faster. Whatever is costing this business money,
it is not in the warehouse or the carrier.

### 6. Customers: a small group carries the profit

- The 79 most profitable customers, 10% of the 793, hold 57.29% of total profit. The top ten
  hold 17.52%.
- 155 customers have negative profit over the four years, -$71,224.49 together.
- Best customer (shown as "Top 1", names are anonymised): $8,981.32 profit on $19,052.22 of sales (47.14% margin, 11.67% average discount).
- Worst customer ("Bottom 1"): -$6,626.39 on $5,690.05 of sales (-116.46% margin, 20.00% average discount).

![Customers](charts/09_customers_profit.png)

| Segment | Sales | Share of sales | Profit | Margin |
| --- | --- | --- | --- | --- |
| Consumer | $1,161,401.34 | 50.56% | $134,119.21 | 11.55% |
| Corporate | $706,146.37 | 30.74% | $91,979.13 | 13.03% |
| Home Office | $429,653.15 | 18.70% | $60,298.68 | 14.03% |

Consumer is half the revenue at the lowest margin; Home Office is the smallest segment at the
highest margin.

## What the numbers say

The business grew every year except 2016, and it grew by finding more orders, not bigger ones.
Its profit problem shows up in pricing, not in logistics: deep discounts are associated with
losses in this dataset, though this data cannot prove they cause them. Nearly half
of all revenue is sold at a discount of 20% or more, those lines lose money as a group, and the
losses concentrate in Furniture, in a handful of machines sold at 40-55% off, and in states
like Texas and Illinois where the average discount runs near 37-39%. Delivery speed has no
measurable relationship with margin, so a faster or slower warehouse would not have changed
the profit line.

## Limitations

- The dataset is a well-known teaching sample, not a live retailer. It has no cost of goods,
  no returns and no shipping cost, so "profit" here means the profit field the file provides.
- Because there is no shipping cost column, delivery speed is only compared with margin. A
  real study of shipping economics would need the freight cost per order.
- Deep discounts are associated with losses here; they are not proven to cause them. The
  association is large and consistent, but this data cannot separate "discounts caused the losses" from "loss-making orders were discounted to
  move them".
- 2018 is a full year in this file, so year-over-year comparisons are like for like, but the
  four years are all there is.

## Repository layout

```
analysis.py                 cleaning, analysis and charts in one run
requirements.txt
data/                       created on first run, not committed (see Licence)
sql/00_create_table.sql     table definition and bulk load
sql/row_count.sql           row counts and data quality checks
sql/kpi_queries.sql         headline KPIs, category, discount, segment, delivery time
sql/analysis_queries.sql    the thirteen queries behind the results above
results/                    one CSV per question, plus the cleaning log and summary.json
charts/                     ten PNG charts
```

## How to reproduce

Python side:

```bash
pip install -r requirements.txt
python analysis.py
```

The script downloads the source CSV into `data/` if it is not there, writes
`data/superstore_clean.csv`, every table in `results/` and every chart in `charts/`. It prints
the key figures at the end. Python 3.10 or newer; pandas, numpy and matplotlib only.

SQL side (SQL Server):

1. Run `sql/00_create_table.sql` after pointing the `BULK INSERT` path at
   `data/superstore_clean.csv`, which `analysis.py` creates.
2. Run `sql/row_count.sql` and check that the counts match the table above.
3. Run `sql/kpi_queries.sql` for the headline numbers.
4. Run the individual blocks in `sql/analysis_queries.sql` for each result section.

## Note on the earlier version of this repository

This repository previously held `sql/row_count.sql` and `sql/kpi_queries.sql` written against
a different dataset (a customer shopping-trends table with ratings, a returning-customer flag
and a table named `[dbo].[المشروع]`). Both files are now written for the Superstore table so
the SQL matches the data in this project. The earlier versions are still in the git history.
