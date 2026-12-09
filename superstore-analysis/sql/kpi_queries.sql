-- kpi_queries.sql
-- The headline numbers: total revenue and orders, then the same cuts as the
-- original version of this file, rewritten for the Superstore columns
-- (the Superstore file has no customer rating, so discount, segment and
-- delivery time are used instead).

-- 1. Revenue, orders and customers
SELECT
    COUNT(DISTINCT [Order_ID])                              AS Total_Orders,
    COUNT(DISTINCT [Customer_ID])                           AS Total_Customers,
    SUM([Sales])                                            AS Total_Revenue,
    SUM([Profit])                                           AS Total_Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Profit_Margin_Pct,
    CAST(SUM([Sales]) / COUNT(DISTINCT [Order_ID]) AS DECIMAL(10,2)) AS Avg_Order_Value,
    CAST(AVG([Discount]) * 100 AS DECIMAL(6,2))             AS Avg_Discount_Pct
FROM [dbo].[Superstore];

-- 2. Revenue, profit and margin by category
SELECT
    [Category],
    SUM([Sales])                                             AS Category_Revenue,
    SUM([Profit])                                            AS Category_Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count
FROM [dbo].[Superstore]
GROUP BY [Category]
ORDER BY Category_Profit DESC;

-- 3. Discounted orders against full-price orders
SELECT
    CASE WHEN [Discount] > 0 THEN 'Discounted' ELSE 'Full price' END AS Has_Discount,
    COUNT(*)                                                 AS Order_Lines,
    SUM([Sales])                                             AS Total_Revenue,
    SUM([Profit])                                            AS Total_Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct,
    CAST(AVG([Sales]) AS DECIMAL(10,2))                      AS Avg_Line_Value
FROM [dbo].[Superstore]
GROUP BY CASE WHEN [Discount] > 0 THEN 'Discounted' ELSE 'Full price' END;

-- 4. Customers and revenue by segment
SELECT
    [Segment],
    COUNT(DISTINCT [Customer_ID])                            AS Customer_Count,
    COUNT(DISTINCT [Order_ID])                               AS Orders_Count,
    SUM([Sales])                                             AS Revenue,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct
FROM [dbo].[Superstore]
GROUP BY [Segment]
ORDER BY Revenue DESC;

-- 5. Delivery time in days against profit and margin
SELECT
    DATEDIFF(DAY, [Order_Date], [Ship_Date])                 AS Delivery_Time_Days,
    COUNT(*)                                                 AS Order_Lines,
    SUM([Sales])                                             AS Revenue,
    SUM([Profit])                                            AS Profit,
    CAST(SUM([Profit]) / SUM([Sales]) * 100 AS DECIMAL(6,2)) AS Margin_Pct
FROM [dbo].[Superstore]
GROUP BY DATEDIFF(DAY, [Order_Date], [Ship_Date])
ORDER BY Delivery_Time_Days;
