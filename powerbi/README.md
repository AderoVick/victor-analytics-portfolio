# Retail revenue in Power BI

Build a one-page trading report from [the annual report CSV](../data/sales_report.csv). The file contains 8,760 fictional sales lines for 2025. Each line describes a product, date, region and channel. Amounts use generic currency units (CU). A hundred cents equal one CU.

## 1. Import the annual report

1. Download `data/sales_report.csv` from the repository. Keep it in a stable folder so Power BI can refresh it. The six-row `sales_sample.csv` is a separate starter file.
2. In Power BI Desktop choose **Get data → Text/CSV**, select the downloaded report, check the comma delimiter, then choose **Transform Data**.
3. Rename the query **Sales**. Check the column types below. For a system using decimal commas, choose **Change Type → Using Locale** with English (United States) for the dot-decimal fields.
4. Choose **Close & Apply**.

| Column | Type | Check |
| --- | --- | --- |
| `date` | Date | From 1 January to 31 December 2025 |
| `region`, `product`, `channel` | Text | Four regions, three products, two channels |
| `units`, `gross_cents`, `discount_cents`, `net_cents` | Whole number | Keep cents as integers |
| `unit_price` | Fixed decimal number | Display two decimals |
| `discount_pct` | Decimal number | Format as percentage. A stored 0.05 means 5% |

## 2. Define the measures

Choose **New measure** on **Sales** for each block. The pipeline rounds each line discount once. Adding those integer cents before converting to CU preserves the original totals.

```dax
Gross Sales = DIVIDE(SUM('Sales'[gross_cents]), 100)
```

```dax
Discounts = DIVIDE(SUM('Sales'[discount_cents]), 100)
```

```dax
Net Sales = DIVIDE(SUM('Sales'[net_cents]), 100)
```

```dax
Units Sold = SUM('Sales'[units])
```

```dax
Effective Discount = DIVIDE([Discounts], [Gross Sales])
```

```dax
Net per Unit = DIVIDE([Net Sales], [Units Sold])
```

```dax
Reconciliation Cents =
    SUM('Sales'[gross_cents])
    - SUM('Sales'[discount_cents])
    - SUM('Sales'[net_cents])
```

Format **Effective Discount** as a percentage with two decimals. It weights the discount by gross sales within each filter. Format CU measures as decimal numbers with two decimals and thousands separators. Use whole numbers for units and reconciliation. Set card display units to **None** during the total check.

## 3. Build a trading review

- Place slicers for region, product and channel along the top. Keep multi-select available.
- Use cards for **Net Sales**, **Units Sold**, **Discounts** and **Effective Discount**.
- In a stacked column chart, use the date hierarchy through month, with **Net Sales** and **Discounts** as the two series. The full height equals gross sales. Order by date.
- In a matrix, place region above product on rows and channel on columns. Add **Net Sales**, **Net per Unit** and **Effective Discount**. Use the measures so total rows recalculate ratios in the current filter context.
- Keep **Reconciliation Cents** visible as a small audit card. Its value should remain zero when changing the slicers.

## 4. Match the source

Clear every slicer and compare with [the revenue notebook](../notebooks/01_explore_sales.ipynb).

| 2025 control | Expected value |
| --- | ---: |
| Gross sales | 556,486.50 CU |
| Discounts | 7,710.15 CU |
| Net sales | 548,776.35 CU |
| Units sold | 100,428 |
| Effective discount | 1.39% |
| Reconciliation | 0 cents |

Filter to November. The discount total should be **1,503.93 CU**. The [scenario notebook](../notebooks/02_viz_quickstart.ipynb) shows how a proposed cap changes line revenue if the original volumes are held fixed. The dataset has no order IDs or cost figures, so order value and margin cannot be derived.

Save the report locally as `Retail Revenue.pbix`. To refresh after rebuilding the data, replace the source CSV at the same path and select **Refresh**.

[Explore the interactive revenue report](https://aderovick.github.io/victor-analytics-portfolio/) · [Research data analysis services](https://aderovick.github.io/research-data-analysis/)
