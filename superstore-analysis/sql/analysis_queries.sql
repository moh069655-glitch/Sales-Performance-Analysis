-- analysis_queries.sql
-- The questions behind the README. Each block is standalone, so run the one you need.
-- Figures from these queries are the figures quoted in README.md.

-- ---------------------------------------------------------------------------
-- 1. Sales and profit by year, with year-over-year growth
-- ---------------------------------------------------------------------------
WITH yearly AS (
    SELECT
        YEAR([Order_Date])                                   AS Order_Year,
        COUNT(DISTINCT [Order_ID])                           AS Orders_Count,
        SUM([Sales])                                         AS Sales,
        SUM([Profit])                                        AS Profit,
        CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
        CAST(SUM([Sales]) / COUNT(DISTINCT [Order_ID]) AS DECIMAL(10,2)) AS Avg_Order_Value,
        AVG([Discount])                                      AS Avg_Discount
    FROM [dbo].[Superstore]
    GROUP BY YEAR([Order_Date])
)
SELECT
    Order_Year,
    Orders_Count,
    Sales,
    Profit,
    Margin_Pct,
    Avg_Order_Value,
    CAST(Avg_Discount * 100 AS DECIMAL(6,2)) AS Avg_Discount_Pct,
    CAST((Sales - LAG(Sales) OVER (ORDER BY Order_Year))
         / LAG(Sales) OVER (ORDER BY Order_Year) * 100 AS DECIMAL(6,2)) AS Sales_Growth_Pct,
    CAST((Profit - LAG(Profit) OVER (ORDER BY Order_Year))
         / LAG(Profit) OVER (ORDER BY Order_Year) * 100 AS DECIMAL(6,2)) AS Profit_Growth_Pct
FROM yearly
ORDER BY Order_Year;

-- ---------------------------------------------------------------------------
-- 2. Monthly sales and profit
-- ---------------------------------------------------------------------------
SELECT
    DATEFROMPARTS(YEAR([Order_Date]), MONTH([Order_Date]), 1) AS Month_Start,
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct
FROM [dbo].[Superstore]
GROUP BY DATEFROMPARTS(YEAR([Order_Date]), MONTH([Order_Date]), 1)
ORDER BY Month_Start;

-- ---------------------------------------------------------------------------
-- 3. Profit and margin by sub-category, worst first
-- ---------------------------------------------------------------------------
SELECT
    [Sub_Category],
    [Category],
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(SUM([Sales]) / (SELECT SUM([Sales]) FROM [dbo].[Superstore]) * 100
         AS DECIMAL(6,2))                                    AS Share_Of_All_Sales_Pct,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))              AS Avg_Discount_Pct,
    CAST(SUM(CASE WHEN [Profit] < 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
         AS DECIMAL(6,2))                                    AS Loss_Line_Share_Pct
FROM [dbo].[Superstore]
GROUP BY [Sub_Category], [Category]
ORDER BY Profit;

-- ---------------------------------------------------------------------------
-- 4. Profit by discount band
-- ---------------------------------------------------------------------------
SELECT
    CASE
        WHEN [Discount] = 0                       THEN '0%'
        WHEN [Discount] <= 0.10                   THEN '1-10%'
        WHEN [Discount] <= 0.20                   THEN '11-20%'
        WHEN [Discount] <= 0.30                   THEN '21-30%'
        WHEN [Discount] <= 0.40                   THEN '31-40%'
        WHEN [Discount] <= 0.50                   THEN '41-50%'
        ELSE 'Over 50%'
    END                                                      AS Discount_Band,
    COUNT(*)                                                 AS Order_Lines,
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(SUM([Profit]) / COUNT(*) AS DECIMAL(10,2))          AS Profit_Per_Line,
    CAST(SUM([Sales]) / (SELECT SUM([Sales]) FROM [dbo].[Superstore]) * 100
         AS DECIMAL(6,2))                                    AS Share_Of_All_Sales_Pct
FROM [dbo].[Superstore]
GROUP BY
    CASE
        WHEN [Discount] = 0                       THEN '0%'
        WHEN [Discount] <= 0.10                   THEN '1-10%'
        WHEN [Discount] <= 0.20                   THEN '11-20%'
        WHEN [Discount] <= 0.30                   THEN '21-30%'
        WHEN [Discount] <= 0.40                   THEN '31-40%'
        WHEN [Discount] <= 0.50                   THEN '41-50%'
        ELSE 'Over 50%'
    END
ORDER BY Margin_Pct DESC;

-- ---------------------------------------------------------------------------
-- 5. What the business earns on lines discounted 20% or more, and what the
--    total profit would be without those lines (arithmetic on the same rows,
--    not a forecast)
-- ---------------------------------------------------------------------------
SELECT
    COUNT(*)                                                 AS Lines_At_Or_Above_20_Pct,
    SUM([Sales])                                             AS Sales_At_Or_Above_20_Pct,
    SUM([Profit])                                            AS Profit_At_Or_Above_20_Pct,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_At_Or_Above_20_Pct,
    (SELECT SUM([Profit]) FROM [dbo].[Superstore])           AS Total_Profit_All_Lines,
    (SELECT SUM([Profit]) FROM [dbo].[Superstore])
        - SUM([Profit])                                      AS Total_Profit_Without_Those_Lines
FROM [dbo].[Superstore]
WHERE [Discount] >= 0.20;

-- ---------------------------------------------------------------------------
-- 6. Where the losses sit: loss-making order lines by category
-- ---------------------------------------------------------------------------
SELECT
    [Category],
    COUNT(*)                                                 AS Loss_Lines,
    SUM([Profit])                                            AS Loss_Amount,
    SUM([Sales])                                             AS Sales_On_Loss_Lines,
    CAST(SUM([Profit]) / (SELECT SUM([Profit]) FROM [dbo].[Superstore]
                          WHERE [Profit] < 0) * 100 AS DECIMAL(6,2)) AS Share_Of_All_Loss_Pct
FROM [dbo].[Superstore]
WHERE [Profit] < 0
GROUP BY [Category]
ORDER BY Loss_Amount;

-- ---------------------------------------------------------------------------
-- 7. The 15 products that lost the most money over the four years
-- ---------------------------------------------------------------------------
SELECT TOP 15
    [Product_ID],
    MAX([Product_Name])                                      AS Product_Name,
    MAX([Category])                                          AS Category,
    MAX([Sub_Category])                                      AS Sub_Category,
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))              AS Avg_Discount_Pct,
    COUNT(*)                                                 AS Order_Lines
FROM [dbo].[Superstore]
GROUP BY [Product_ID]
ORDER BY Profit;

-- ---------------------------------------------------------------------------
-- 8. States that lost money
-- ---------------------------------------------------------------------------
SELECT
    [Region],
    [State],
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))              AS Avg_Discount_Pct,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count
FROM [dbo].[Superstore]
GROUP BY [Region], [State]
HAVING SUM([Profit]) < 0
ORDER BY Profit;

-- ---------------------------------------------------------------------------
-- 9. Region: margin against how much the region discounts
-- ---------------------------------------------------------------------------
SELECT
    [Region],
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))              AS Avg_Discount_Pct,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count,
    COUNT(DISTINCT [State])                                  AS States_Count
FROM [dbo].[Superstore]
GROUP BY [Region]
ORDER BY Margin_Pct DESC;

-- ---------------------------------------------------------------------------
-- 10. Shipping mode: share of sales, margin, delivery time
-- ---------------------------------------------------------------------------
SELECT
    [Ship_Mode],
    COUNT(*)                                                 AS Order_Lines,
    SUM([Sales])                                             AS Sales,
    CAST(SUM([Sales]) / (SELECT SUM([Sales]) FROM [dbo].[Superstore]) * 100
         AS DECIMAL(6,2))                                    AS Share_Of_All_Sales_Pct,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG(CAST(DATEDIFF(DAY, [Order_Date], [Ship_Date]) AS FLOAT))
         AS DECIMAL(4,2))                                    AS Avg_Delivery_Days
FROM [dbo].[Superstore]
GROUP BY [Ship_Mode]
ORDER BY Sales DESC;

-- ---------------------------------------------------------------------------
-- 11. Delivery time against margin, bucketed so each bucket has enough lines
-- ---------------------------------------------------------------------------
SELECT
    CASE
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 2 THEN '0-2 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 4 THEN '3-4 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 6 THEN '5-6 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 8 THEN '7-8 days'
        ELSE '9+ days'
    END                                                      AS Delivery_Bucket,
    COUNT(*)                                                 AS Order_Lines,
    SUM([Sales])                                             AS Sales,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))              AS Avg_Discount_Pct
FROM [dbo].[Superstore]
GROUP BY
    CASE
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 2 THEN '0-2 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 4 THEN '3-4 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 6 THEN '5-6 days'
        WHEN DATEDIFF(DAY, [Order_Date], [Ship_Date]) <= 8 THEN '7-8 days'
        ELSE '9+ days'
    END
ORDER BY Delivery_Bucket;

-- ---------------------------------------------------------------------------
-- 12. Customers: the ten best and the ten worst by profit
-- ---------------------------------------------------------------------------
WITH customer_profit AS (
    SELECT
        [Customer_ID],
        [Customer_Name],
        [Segment],
        COUNT(DISTINCT [Order_ID])                           AS Orders_Count,
        SUM([Sales])                                         AS Sales,
        SUM([Profit])                                        AS Profit,
        CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
        CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))          AS Avg_Discount_Pct
    FROM [dbo].[Superstore]
    GROUP BY [Customer_ID], [Customer_Name], [Segment]
)
SELECT TOP 10 * FROM customer_profit ORDER BY Profit DESC;

WITH customer_profit AS (
    SELECT
        [Customer_ID],
        [Customer_Name],
        [Segment],
        COUNT(DISTINCT [Order_ID])                           AS Orders_Count,
        SUM([Sales])                                         AS Sales,
        SUM([Profit])                                        AS Profit,
        CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
        CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))          AS Avg_Discount_Pct
    FROM [dbo].[Superstore]
    GROUP BY [Customer_ID], [Customer_Name], [Segment]
)
SELECT TOP 10 * FROM customer_profit ORDER BY Profit;

-- ---------------------------------------------------------------------------
-- 13. How concentrated profit is: what the top 10% of customers by profit
--     (79 of the 793 customers) contribute
-- ---------------------------------------------------------------------------
WITH customer_profit AS (
    SELECT
        [Customer_ID],
        SUM([Profit]) AS Profit
    FROM [dbo].[Superstore]
    GROUP BY [Customer_ID]
),
ranked AS (
    SELECT
        Profit,
        ROW_NUMBER() OVER (ORDER BY Profit DESC) AS Profit_Rank
    FROM customer_profit
),
cut AS (
    SELECT
        COUNT(*)                                    AS Customer_Count,
        CAST(ROUND(COUNT(*) * 0.10, 0) AS INT)      AS Top_Cutoff
    FROM customer_profit
)
SELECT
    cut.Customer_Count,
    cut.Top_Cutoff,
    SUM(CASE WHEN ranked.Profit_Rank <= cut.Top_Cutoff THEN ranked.Profit ELSE 0 END)
        AS Top_Group_Profit,
    SUM(ranked.Profit)                              AS Total_Profit,
    CAST(SUM(CASE WHEN ranked.Profit_Rank <= cut.Top_Cutoff THEN ranked.Profit ELSE 0 END)
         / SUM(ranked.Profit) * 100 AS DECIMAL(6,2)) AS Top_Group_Share_Pct,
    SUM(CASE WHEN ranked.Profit < 0 THEN 1 ELSE 0 END) AS Customers_With_Negative_Profit
FROM ranked
CROSS JOIN cut
GROUP BY cut.Customer_Count, cut.Top_Cutoff;
