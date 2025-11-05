from pathlib import Path
from typing import Optional, Dict, Any
import pandas as pd

def load_csv(path: str, dtype: Optional[Dict[str, Any]] = None, **read_csv_kwargs) -> pd.DataFrame:
    """Load a CSV into a DataFrame with optional dtype mapping.


    Example:

        df = load_csv("data/sales_sample.csv", dtype={"units": "Int64"}, parse_dates=["date"]) 

    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"CSV not found: {p}")
    return pd.read_csv(p, dtype=dtype, **read_csv_kwargs)
