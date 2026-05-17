from __future__ import annotations

import io
import json
import random
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

from validation_service.io_utils import fetch_remote_prefix, open_remote_file


def read_parquet_schema(url: str) -> pa.Schema:
    with open_remote_file(url) as handle:
        return pq.read_schema(handle)


def read_csv_header(url: str) -> list[str]:
    chunk = next(fetch_remote_prefix(url, 64 * 1024))
    table = pacsv.read_csv(io.BytesIO(chunk))
    return table.column_names


def sample_parquet(url: str, ratio: float, seed: int | None = None) -> pd.DataFrame:
    rng = random.Random(seed)
    with open_remote_file(url) as handle:
        parquet_file = pq.ParquetFile(handle)
        num_groups = parquet_file.num_row_groups
        if num_groups == 0:
            return pd.DataFrame()
        if ratio >= 1.0:
            return parquet_file.read().to_pandas()
        groups_to_read = max(1, int(num_groups * ratio))
        indices = sorted(rng.sample(range(num_groups), k=min(groups_to_read, num_groups)))
        table = parquet_file.read_row_groups(indices)
    df = table.to_pandas()
    if ratio < 1.0 and len(df) > 1:
        n = max(1, int(len(df) * ratio))
        return df.sample(n=min(n, len(df)), random_state=seed)
    return df


def sample_csv(url: str, ratio: float, seed: int | None = None) -> pd.DataFrame:
    with open_remote_file(url) as handle:
        table = pacsv.read_csv(handle)
    df = table.to_pandas()
    if df.empty or ratio >= 1.0:
        return df
    if ratio <= 0.0:
        return df.head(0)
    n = max(1, int(len(df) * ratio))
    return df.sample(n=min(n, len(df)), random_state=seed)


def read_json(url: str) -> Any:
    with open_remote_file(url) as handle:
        return json.load(handle)
