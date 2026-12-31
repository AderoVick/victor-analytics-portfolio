# Victor Analytics Portfolio

**Follow a year of retail sales from source lines to net revenue, test a discount ceiling, and find out whether the November promotion paid**

Victor Odhiambo Adero · independent researcher · working paper, 31 December 2026

[Open the retail report](https://aderovick.github.io/victor-analytics-portfolio/) · [Paper (HTML)](https://aderovick.github.io/victor-analytics-portfolio/paper.html) · [PDF](https://aderovick.github.io/victor-analytics-portfolio/paper.pdf) · [Brief](https://aderovick.github.io/victor-analytics-portfolio/brief.html) · [Download sales data](data/sales_report.csv) · [Power BI guide](powerbi/README.md) · [Portfolio](https://aderovick.github.io/portfolio/)

[![Validation](https://github.com/AderoVick/victor-analytics-portfolio/actions/workflows/test.yml/badge.svg)](https://github.com/AderoVick/victor-analytics-portfolio/actions/workflows/test.yml)

How much of the value of listed sales turns into net revenue? This interactive case study follows **8,760 simulated sales lines** for 2025 through Python, SQLite, a browser report and Power BI. Filter by quarter, region, channel and product, then set a discount ceiling, say how many units the capped lines would lose, and inspect the monthly reconciliation.

The repository also holds a working paper, *Did the discount pay? A known-truth test of a retail report's discount scenario and of promotion estimates from its own sales ledger*. It re-runs the report's sales generator with and without its November promotion, so the promotion's true effect is known, and scores the report's scenario and four ways of measuring a promotion from the ledger.

## Key results

<!-- key-results:start -->
A known-truth study re-ran the report's own sales generator for 75,200 simulated years, with and without the November promotion, and scored the report's discount scenario and four ways of measuring the promotion from the sales ledger against the true effect.

| Method | Lift estimated from the published ledger | Change in net revenue it reports | Right about whether a 22% lift paid (report's generator / busy season / channel switching / pull-forward dip) |
|---|---:|---:|---:|
| Truth | 22.0% | +462.55 | |
| The report's rule (units held fixed) | not estimated | −843.22 | 0.0% / 0.0% / 99.9% / 100.0% |
| Before and after | 24.3% | +583.81 | 100.0% / 100.0% / 0.1% / 0.0% |
| Online vs retail, five weeks | 23.1% | +542.94 | 99.0% / 98.3% / 0.1% / 1.5% |
| Online vs retail, full year | 24.0% | +423.25 | 87.1% / 90.6% / 0.2% / 100.0% |
| Regional holdout | (design not run) | | 71.1% / 75.1% / 50.4% / 98.2% |

* **The report's constant-volume logic gets the promotion's sign wrong.** At its default setting, the scenario says a 5% cap on the promotion's discount would have added 549.50 in net revenue; compared with routine discounts on the same units, the same logic says the November promotion cost 843.22. In the generator, the promotion added 462.55. A rule that holds units fixed can never find that a discount paid.
* **Comparing online with retail recovered the lift, until customers switched channels.** Under busy-season shocks, which hit both channels alike in this generator, the channel comparison stayed nearly unbiased while before-and-after overstated the lift by 33.3 points. When retail lost 10% of its units to the promotion, the channel comparison overstated the lift by 13.6 points and said the promotion paid in almost every year. It did not.
* **Only methods that look past the promotion week caught a pull-forward dip.** With online sales 15% lower for two weeks afterwards, the promotion lost money at every lift studied. At the report's 22% lift, the full-year comparison with an after term and the regional holdout said so in nearly every year; before and after and the five-week comparison, which stop at the promotion week, said it paid.
* **A holdout is the robust design, but one promotion week in two regions is not enough.** Promoting in two regions only stayed close to the truth under every condition studied, but its error was nearly three times that of the five-week channel comparison. In the baseline condition at the report's lift, it was right about whether the promotion paid in 71.1% of years.

The report now asks how many units a capped line would lose and shows the loss at which a discount ceiling stops raising net revenue. All data are synthetic.
<!-- key-results:end -->

## Reconciliation

| Metric | 2025 simulation |
| --- | ---: |
| Units sold | 100,428 |
| Gross sales | 556,486.50 |
| Discounts | 7,710.15 |
| Net revenue | 548,776.35 |

All amounts use generic currency units. A sales line represents one day, region, product and channel. The dataset does not identify orders or customers. These numbers are fictional. The simulation introduces seasonal variation and an online promotion in late November. Holding quantity fixed answers an accounting question. It cannot tell us whether changing a promotion would cause more sales. The report therefore asks how many units the capped lines would lose, and shows the loss at which a discount ceiling stops adding net revenue.

## Reproduce the report

Use Python 3.12 or later, Git and Node.js 22 or later. Activate a virtual environment in the repository root.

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
2. The [generator](src/simulate.py) creates 365 days × four regions × two channels × three products. `simulate(promotion=False)` draws the same year without the November promotion; every other line and every random draw is unchanged. The [validation and pricing rules](src/etl/sales.py) use decimal fractions for discounts, so 0.05 means 5%. Line discounts round half up to cents.
3. [The pipeline](src/pipeline.py) writes `data/sales_report.csv` and `data/sales.sqlite3`. It checks the [four SQL rollups](sql/sales_rollups.sql) against Python before publishing those local outputs.
4. Install JupyterLab separately with `python -m pip install jupyterlab` to explore the [reconciliation](notebooks/01_explore_sales.ipynb) and [visual analysis](notebooks/02_viz_quickstart.ipynb). The [Power BI instructions](powerbi/README.md) use the same reporting file.
5. The release workflow builds the CSV and SQLite database and generates provenance for those actual files. Normal pushes run the test workflow.

## Reproduce the study

```sh
python -m pip install -r requirements-study.txt
python experiments/study.py          # 98,200 paired simulated years (a few minutes)
python experiments/summarize.py      # results/summary_*.csv and results/key_numbers.json
python experiments/make_figures.py   # figures/
python experiments/build_paper.py    # paper/paper.md and the key results above
python experiments/build_site.py     # paper.html, brief.html, the research section of index.html, paper.pdf
python experiments/build_deposit.py  # deposit/zenodo.json and the paper bundle
```

`study.py` saves every simulated year to `results/study_years.csv.gz` and `results/sensitivity_years.csv.gz`. `build_site.py` prints the PDF with Microsoft Edge or Google Chrome. Every number in the paper, the brief, this README and the website comes from `results/key_numbers.json` through named placeholders, and `build_paper.py` stops if a sentence no longer matches the results. Edit `paper/paper.template.md`, not `paper/paper.md`.

## Cite

Adero, V. O. (2026). *Did the discount pay? A known-truth test of a retail report's discount scenario and of promotion estimates from its own sales ledger*. Working paper, version 2.0.0. Zenodo. [https://doi.org/10.5281/zenodo.25828670](https://doi.org/10.5281/zenodo.25828670)

BibTeX is in [CITATION.bib](CITATION.bib); GitHub's "Cite this repository" button reads [CITATION.cff](CITATION.cff).

## Licence

Code: [MIT](LICENSE). The paper, brief, figures, synthetic data and saved results are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
