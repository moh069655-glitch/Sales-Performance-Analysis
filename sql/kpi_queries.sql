SELECT 
    COUNT(DISTINCT [Order_ID]) AS Total_Orders,
    COUNT(DISTINCT [Customer_ID]) AS Total_Customers,
    SUM([Total_Amount]) AS Total_Revenue,
    AVG([Total_Amount]) AS Avg_Order_Value
FROM [dbo].[المشروع];
SELECT 
    [Product_Category],
    SUM([Total_Amount]) AS Category_Revenue,
    COUNT([Order_ID]) AS Orders_Count,
    AVG(CAST([Customer_Rating] AS FLOAT)) AS Avg_Rating
FROM [dbo].[المشروع]
GROUP BY [Product_Category]
ORDER BY Category_Revenue DESC;
SELECT 
    [Has_Discount],
    COUNT([Order_ID]) AS Total_Orders,
    SUM([Total_Amount]) AS Total_Revenue,
    AVG([Total_Amount]) AS Avg_Order_Value
FROM [dbo].[المشروع]
GROUP BY [Has_Discount];
SELECT 
    [Is_Returning_Customer],
    COUNT(DISTINCT [Customer_ID]) AS Customer_Count,
    SUM([Total_Amount]) AS Revenue
FROM [dbo].[المشروع]
GROUP BY [Is_Returning_Customer];
SELECT 
    [Delivery_Time_Days],
    AVG(CAST([Customer_Rating] AS FLOAT)) AS Avg_Rating,
    COUNT([Order_ID]) AS Orders_Count
FROM [dbo].[المشروع]
GROUP BY [Delivery_Time_Days]
ORDER BY [Delivery_Time_Days];
