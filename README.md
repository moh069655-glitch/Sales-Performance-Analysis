# Sales Performance Analysis

A retail sales analysis project using Excel, SQL Server, and Power BI.

## Project overview

This project analyzes a retail dataset with more than 17,000 records. The data was cleaned in Excel, imported into SQL Server, and queried for sales and customer KPIs. The Power BI dashboard presents KPI cards, sales by city, trends over time, payment methods, and customer retention.

## Data source

The project uses a public Kaggle dataset. The dataset name and source link have not been added yet. If you know the exact Kaggle page, please add its link here.

## Tools and workflow

- **Excel:** Cleaned the dataset before analysis.
- **SQL Server:** Imported the cleaned data and queried the sales table.
- **Power BI:** Built an interactive dashboard for sales and customer analysis.

## SQL analysis

The queries in [`sql/`](sql/) include:

- A row count for the imported table.
- Overall distinct order and customer counts, total revenue, and average order value.
- Revenue, order counts, and average customer rating by product category.
- Order counts, revenue, and average order value grouped by discount status.
- Customer counts and revenue grouped by returning-customer status.
- Average rating and order counts grouped by delivery time in days.

These scripts define the analyses; this README does not claim specific results.

## Project files

- [`Sales_Dashboard.pbix`](Sales_Dashboard.pbix): Power BI report file.
- [`sql/row_count.sql`](sql/row_count.sql): Query to count rows in the imported table.
- [`sql/kpi_queries.sql`](sql/kpi_queries.sql): Sales and customer KPI queries.
