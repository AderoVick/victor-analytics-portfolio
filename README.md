# Victor Analytics Portfolio

**Author:** Victor Bornface  
**Role:** Data Analyst & Programmer

A polished, reusable starter repo for analytics and lightweight ML—with SQL examples and a Power BI-ready dataset.

## Highlights
- 📦 Ready to import: clean structure, README, license, gitignore
- 📓 Jupyter notebooks for EDA & viz
- 🧰 `src/` modules for ETL and plotting
- 🧪 `pytest` scaffolding
- 🗄️ `sql/` with sample queries
- 📊 `powerbi/` with a dataset and notes to build a report

## Quickstart
```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
jupyter lab
```

## Structure
```
.
├─ data/
│  └─ sales_sample.csv
├─ notebooks/
│  ├─ 01_explore_sales.ipynb
│  └─ 02_viz_quickstart.ipynb
├─ powerbi/
│  └─ README.md
├─ sql/
│  └─ sales_rollups.sql
├─ src/
│  ├─ etl/
│  │  └─ loaders.py
│  ├─ utils/
│  │  └─ strings.py
│  └─ viz/
│     └─ plots.py
├─ tests/
│  └─ test_example.py
├─ .gitignore
├─ LICENSE
├─ Makefile
└─ requirements.txt
```

## Notes
- Replace `<your-username>/<your-repo>` and personalize badges if you want.
- The `powerbi/` folder includes a quick guide—import `data/sales_sample.csv` to build a simple dashboard.
- MIT License © 2025 Victor Bornface
