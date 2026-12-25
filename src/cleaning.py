"""Common DuckDB utilities for the fixed 2013-15 extract."""
from pathlib import Path
import os
import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FILES = Path(os.environ.get("BIKE_STAGE", OUT / "processed"))
FILES.mkdir(parents=True, exist_ok=True)
db = duckdb.connect(os.environ.get("BIKE_DB", ":memory:"))
db.execute("set threads=4; set memory_limit='1500MB'; set preserve_insertion_order=false")
db.execute("set temp_directory=?", [str(OUT / 'phase2_spill')])
sql = db.execute


def one(query):
    return sql(query).fetchone()[0]


def check(query):
    if one(query) is not True:
        raise ValueError(f"Failed invariant: {query}")


def unique(table, keys):
    check(f"select count(*)=count(distinct ({keys})) from {table}")
    check(f"select count(*)=0 from {table} where " +
          " or ".join(f"{key} is null" for key in keys.split(',')))


def raw(name):
    path = (ROOT / 'dataset' / (name + '.csv')).as_posix().replace("'", "''")
    return f"read_csv('{path}',header=true,all_varchar=true)"


def save(name, query, csv=False):
    path = FILES / (name + ('.csv' if csv else '.parquet'))
    fmt = "csv, header true" if csv else "parquet, compression zstd"
    n = one(f"copy ({query}) to '{path.as_posix().replace(chr(39), chr(39)*2)}' (format {fmt})")
    print(f"{name}: {n:,} rows", flush=True)
    return n


def load(name, alias):
    path = (FILES / (name + '.parquet')).as_posix().replace("'", "''")
    sql(f"create or replace view {alias} as select * from read_parquet('{path}')")


# US Pacific civil-clock candidates in this extract only.
sql("""create macro clock_flag(t) as case
 when date_trunc('hour',t) in (timestamp '2013-11-03 01:00',timestamp '2014-11-02 01:00') then 'fold'
 when date_trunc('hour',t) in (timestamp '2014-03-09 02:00',timestamp '2015-03-08 02:00') then 'gap'
 else 'ordinary' end""")
