-- row_count.sql
-- Shape check for the imported table. Expect 9994 order lines, 5009 orders,
-- 793 customers, 1862 products, and orders from 2015-01-03 to 2018-12-30.

SELECT COUNT(*) AS Total_Rows FROM [dbo].[Superstore];

SELECT
    COUNT(*)                      AS Total_Rows,
    COUNT(DISTINCT [Order_ID])    AS Total_Orders,
    COUNT(DISTINCT [Customer_ID]) AS Total_Customers,
    COUNT(DISTINCT [Product_ID])  AS Total_Products,
    COUNT(DISTINCT [State])       AS Total_States,
    MIN([Order_Date])             AS First_Order_Date,
    MAX([Order_Date])             AS Last_Order_Date
FROM [dbo].[Superstore];

-- Data quality check. Every column should come back as 0.
SELECT
    SUM(CASE WHEN [Ship_Date] < [Order_Date] THEN 1 ELSE 0 END)        AS Ship_Before_Order,
    SUM(CASE WHEN [Quantity] <= 0 THEN 1 ELSE 0 END)                   AS Non_Positive_Quantity,
    SUM(CASE WHEN [Sales] <= 0 THEN 1 ELSE 0 END)                      AS Non_Positive_Sales,
    SUM(CASE WHEN [Discount] < 0 OR [Discount] > 1 THEN 1 ELSE 0 END)  AS Discount_Out_Of_Range,
    SUM(CASE WHEN [Profit] IS NULL THEN 1 ELSE 0 END)                  AS Missing_Profit,
    SUM(CASE WHEN [Postal_Code] IS NULL OR [Postal_Code] = '' THEN 1 ELSE 0 END) AS Missing_Postal_Code
FROM [dbo].[Superstore];
