# Power BI Setup Guide

## 1. Load the source tables
In Power BI Desktop choose **Home → Get data → Text/CSV** and import:
- `data/sales_data.csv` → rename table to `Sales`
- `data/promotion_master.csv` → rename table to `Promotion`
- `data/sales_promotion_bridge.csv` → rename table to `SalesPromotionBridge`

Check data types:
- `Sales[Date]`, `Promotion[Start_Date]`, `Promotion[End_Date]`: Date
- Keys and flags: Whole number or Text as appropriate
- Revenue, cost, price and discount fields: Decimal number

## 2. Create relationships
In Model view create:
- `Sales[Sales_Key]` (1) → `SalesPromotionBridge[Sales_Key]` (*)
- `Promotion[Promotion_ID]` (1) → `SalesPromotionBridge[Promotion_ID]` (*)

Use single-direction relationships. Do not create a direct many-to-many relationship between Sales and Promotion. The campaign-aware DAX measures use `TREATAS` to transfer the selected bridge Sales_Key values onto Sales.

Create `DateTable` using the calculated table formula in `measures.dax`, then create:
- `DateTable[Date]` (1) → `Sales[Date]` (*)

Mark DateTable as the Date table. Sort Month by Month Number.

## 3. Add measures
Open `powerbi/measures.dax`. Copy each measure into **Modeling → New measure**. Create the DateTable expression separately using **Modeling → New table**. Do not paste the entire file into one measure.

## 4. Apply theme
Choose **View → Themes → Browse for themes** and select `powerbi/theme.json`.

## 5. Build report pages

### Page 1 – Executive Overview
- KPI cards: Total Revenue, Total Profit, Total Discount, Total Units, Profit Margin %
- Line chart: DateTable[Year-Month] vs Total Revenue
- Clustered column chart: Promotion vs Non-Promotion Revenue
- Bar chart: Category vs Total Revenue
- Slicers: DateTable[Date], Sales[Store], Sales[Category]

### Page 2 – Promotion Analysis
- Bar chart: Promotion[Promotion_Name] vs Attributed Campaign Revenue
- Bar chart: Promotion[Promotion_Name] vs Attributed Campaign Profit
- Table: Promotion_Name, Advertised_Discount_Pct, Attributed Campaign Revenue, Attributed Campaign Profit
- Slicer: Promotion[Promotion_Name]

### Page 3 – Product & Category
- Bar chart: Sales[Product_Name] vs Total Revenue
- Donut chart: Sales[Category] by Total Revenue
- Scatter chart: Sales[Discount_Pct] vs Sales[Net_Revenue], details by Product_Name
- Matrix: Category and Product_Name with Total Units, Total Revenue and Total Profit

### Page 4 – Data Quality
- KPI cards: Zero Sales Rows, Injected Outlier Rows
- Table: Sales_Key, Date, Store, Product_Name, Units_Sold, Net_Revenue, Injected_Outlier
- Line chart: DateTable[Date] vs Total Revenue
- Slicers: Store, Category, Date

## 6. Important interpretation
Campaign-attributed totals overlap when one sale is associated with multiple campaigns. Do not add campaign totals together and present them as unique company revenue. Use the Sales fact table for unique overall totals.

## 7. Save
Save the finished report as `HCL_Project_5_Discount_Promotion_Impact.pbix`. This final save must be performed in Power BI Desktop; the package includes the complete source data, DAX, theme, report layout and an interactive HTML dashboard as a ready reference.

## Advanced report enhancements
Add the following visuals to strengthen the analytical story:
- KPI cards: Total Revenue, Total Profit, Profit Margin %, Discount Rate %, Total Units.
- Discount effectiveness: clustered column chart with Discount Band on axis and Revenue/Profit as values; add Profit Margin % as a tooltip.
- Store-category profitability: matrix with Store and Category rows; Revenue, Profit and Profit Margin % values; apply conditional formatting to margin.
- Campaign scorecard: use the supplied `advanced_campaign_scorecard.csv` as a supporting table for campaign revenue, profit and unit uplift percentages. Keep the overlap warning visible.
- Data quality: cards for zero-unit records and injected outlier records.

Import the advanced CSV outputs from `outputs/` if you want these pre-aggregated analysis tables in the report. They are supplementary analysis outputs; do not create relationships that multiply sales fact rows. The native `.pbix` must still be created and saved in Power BI Desktop.
