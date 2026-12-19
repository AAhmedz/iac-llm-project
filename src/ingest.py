"""TerraDS SQLite -> raw Parquet (no cleaning; cleaning belongs to the PySpark step).
Also writes docs/terrads_profile.json with the counts used in Table I."""
import json, sqlite3
from pathlib import Path
import duckdb, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DB, OUT = ROOT / "data/raw/TerraDS.sqlite", ROOT / "data/parquet/raw"
TABLES = {"Repositories": "repositories", "Modules": "modules", "Resources": "resources"}

def main():
    con = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)
    prof = {}
    for t, name in TABLES.items():
        cols = con.execute(f'pragma table_info("{t}")').fetchall()
        schema = pa.schema([(c[1], pa.int64() if c[2] == "INTEGER" else pa.string()) for c in cols])
        out = OUT / name; out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.parquet"): old.unlink()
        n = 0
        for i, df in enumerate(pd.read_sql(f'select * from "{t}" order by Id', con, chunksize=250_000)):
            pq.write_table(pa.Table.from_pandas(df, schema=schema, preserve_index=False),
                           out / f"part-{i:03d}.parquet", compression="snappy")
            n += len(df)
        src = con.execute(f'select count(*) from "{t}"').fetchone()[0]
        assert n == src, (t, n, src)
        prof[name] = {"rows": n, "columns": len(cols),
                      "parquet_mb": round(sum(p.stat().st_size for p in out.glob("*.parquet")) / 1e6, 1)}
    d = duckdb.connect()
    for n in TABLES.values():
        d.execute(f"create view {n} as select * from read_parquet('{(OUT / n).as_posix()}/*.parquet')")
    q = lambda s: d.execute(s).fetchall()
    prof["checks"] = {
        "managed_vs_data": dict(q("select ResourceType,count(*) from resources group by 1")),
        "distinct_resource_types": q("select count(distinct Type) from resources")[0][0],
        "distinct_providers": q("select count(distinct Provider) from resources")[0][0],
        "top_providers": q("select Provider,count(*) c from resources group by 1 order by c desc limit 6"),
        "top_types": q("select Type,count(*) c from resources where ResourceType='Managed' group by 1 order by c desc limit 10"),
        "duplicate_resource_rows": q("select coalesce(sum(c-1),0) from (select count(*) c from resources group by ModuleId,ResourceType,Type,Name) where c>1")[0][0],
        "modules_without_resources": q("select count(*) from modules m where not exists(select 1 from resources r where r.ModuleId=m.Id)")[0][0],
        "modules_with_diagnostics": q("select count(*) from modules where DiagnosticMessages is not null and DiagnosticMessages not in ('','[]')")[0][0],
        "orphan_resources": q("select count(*) from resources r where not exists(select 1 from modules m where m.Id=r.ModuleId)")[0][0],
        "empty_provider": q("select count(*) from resources where trim(Provider)=''")[0][0],
        "repos_missing_description": q("select count(*) from repositories where Description is null or Description=''")[0][0],
        "repos_missing_license": q("select count(*) from repositories where License is null or License=''")[0][0],
        "repo_created": q("select min(CreatedAt),max(CreatedAt) from repositories")[0],
        "repo_latest_commit": q("select min(LatestCommitAt),max(LatestCommitAt) from repositories")[0],
        "resources_per_module": q("select avg(c),median(c),quantile_cont(c,0.95),max(c) from (select count(*) c from resources group by ModuleId)")[0],
    }
    (ROOT / "docs/terrads_profile.json").write_text(json.dumps(prof, indent=1, default=str))
    print(json.dumps(prof, indent=1, default=str))

if __name__ == "__main__":
    main()
