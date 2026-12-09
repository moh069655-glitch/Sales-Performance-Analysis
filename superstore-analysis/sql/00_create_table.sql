-- 00_create_table.sql
-- Creates the table that holds the Superstore order lines and loads the cleaned CSV.
-- Run this first, then row_count.sql, kpi_queries.sql and analysis_queries.sql.
--
-- The file loaded here is data/superstore_clean.csv, which analysis.py writes from the
-- raw Kaggle download. Loading the cleaned file means the SQL and the Python script
-- report the same figures.

IF OBJECT_ID('[dbo].[Superstore]', 'U') IS NOT NULL
    DROP TABLE [dbo].[Superstore];
GO

CREATE TABLE [dbo].[Superstore] (
    [Row_ID]        INT           NOT NULL,
    [Order_ID]      VARCHAR(20)   NOT NULL,
    [Order_Date]    DATE          NOT NULL,
    [Ship_Date]     DATE          NOT NULL,
    [Ship_Mode]     VARCHAR(20)   NOT NULL,
    [Customer_ID]   VARCHAR(20)   NOT NULL,
    [Customer_Name] VARCHAR(50)   NOT NULL,
    [Segment]       VARCHAR(20)   NOT NULL,
    [Country]       VARCHAR(30)   NOT NULL,
    [City]          VARCHAR(50)   NOT NULL,
    [State]         VARCHAR(50)   NOT NULL,
    [Postal_Code]   VARCHAR(10)   NULL,
    [Region]        VARCHAR(20)   NOT NULL,
    [Product_ID]    VARCHAR(30)   NOT NULL,
    [Category]      VARCHAR(30)   NOT NULL,
    [Sub_Category]  VARCHAR(30)   NOT NULL,
    [Product_Name]  VARCHAR(200)  NOT NULL,
    [Sales]         DECIMAL(12,4) NOT NULL,
    [Quantity]      INT           NOT NULL,
    [Discount]      DECIMAL(6,4)  NOT NULL,
    [Profit]        DECIMAL(12,4) NOT NULL,
    CONSTRAINT [PK_Superstore] PRIMARY KEY ([Row_ID])
);
GO

-- Change the path to wherever superstore_clean.csv sits on the SQL Server machine.
BULK INSERT [dbo].[Superstore]
FROM 'C:\Superstore\superstore_clean.csv'
WITH (
    FORMAT = 'CSV',
    FIRSTROW = 2,
    FIELDTERMINATOR = ',',
    ROWTERMINATOR = '0x0a',
    CODEPAGE = '65001',
    TABLOCK
);
GO
