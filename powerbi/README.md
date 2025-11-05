# Power BI Quick Guide

1. Open Power BI Desktop and select **Get Data → Text/CSV**.

2. Import `../data/sales_sample.csv`.

3. Create measures:

   - **Revenue** = SUMX('sales', 'sales'[units] * 'sales'[unit_price] * (1 - 'sales'[discount_pct]))

   - **Units** = SUM('sales'[units])

4. Build visuals:

   - Bar: `Revenue by Region`

   - Bar: `Units by Product`

   - Card: Total Revenue

5. Save as `sales_dashboard.pbix` inside this `powerbi/` folder (not included by default).
