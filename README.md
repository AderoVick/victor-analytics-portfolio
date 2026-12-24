# Victor Analytics Portfolio

[Open the retail report](https://aderovick.github.io/victor-analytics-portfolio/) · [Download sales data](data/sales_report.csv) · [Power BI guide](powerbi/README.md) · [Victor Odhiambo Adero](https://aderovick.github.io/portfolio/)

How much of the value of listed sales turns into net revenue? This interactive case study follows **8,760 simulated sales lines** for 2025 through Python, SQLite, a browser report and Power BI. Filter by quarter, region, channel and product, then adjust a discount ceiling and inspect the monthly reconciliation.

## Reconciliation

| Metric | 2025 simulation |
| --- | ---: |
| Units sold | 100,428 |
| Gross sales | 556,486.50 |
| Discounts | 7,710.15 |
| Net revenue | 548,776.35 |

All amounts use generic currency units. A sales line represents one day, region, product and channel. The dataset does not identify orders or customers. These numbers are fictional. The simulation introduces seasonal variation and an online promotion in late November. Holding quantity fixed answers an accounting question. It cannot tell us whether changing a promotion would cause more sales.

## Reproduce the report

Use Python 3.12, Git and Node.js 22 or later. Activate a virtual environment in the repository root.

```sh
git clone https://github.com/AderoVick/victor-analytics-portfolio.git
cd victor-analytics-portfolio
python -m venv .venv
# Windows PowerShell uses .\.venv\Scripts\Activate.ps1
# On macOS and Linux use source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m src.pipeline
python -m pytest -q
node --test tests/report.test.js
python -m http.server 8080 --bind 127.0.0.1
```

Open [the local report](http://127.0.0.1:8080/). The report uses the bundled CSV and works without an application server on GitHub Pages. The browser exports the selected historical lines. The scenario changes the projected totals separately.

## From source to output

1. The [original six lines](data/sales_sample.csv) remain available as a small input example. Load them using `from src.pipeline import read_sales` and `read_sales("data/sales_sample.csv")`.
2. The [generator](src/simulate.py) creates 365 days × four regions × two channels × three products. The [validation and pricing rules](src/etl/sales.py) use decimal fractions for discounts, so 0.05 means 5%. Line discounts round half up to cents.
3. [The pipeline](src/pipeline.py) writes `data/sales_report.csv` and `data/sales.sqlite3`. It checks the [four SQL rollups](sql/sales_rollups.sql) against Python before publishing those local outputs.
4. Install JupyterLab separately with `python -m pip install jupyterlab` to explore the [reconciliation](notebooks/01_explore_sales.ipynb) and [visual analysis](notebooks/02_viz_quickstart.ipynb). The [Power BI instructions](powerbi/README.md) use the same reporting file.
5. The release workflow builds the CSV and SQLite database and generates provenance for those actual files. Normal pushes run the test workflow.

[MIT licence](LICENSE)
