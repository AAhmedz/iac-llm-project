"""Freeze the real-module sample: 120 TerraDS modules, one per repository.

Frame : modules whose managed resources include at least one type that can carry
        one of the six defects, with 2-15 managed resources and no parser diagnostics.
Draw  : simple random order (seed 42); keep the first 120 that also pass the source
        checks (top-level .tf files total 300-12,000 bytes, parse as HCL, not a duplicate).
"""
import csv, hashlib, io, json, random, shutil, sys, tarfile
from pathlib import Path, PurePosixPath
import duckdb, hcl2

SEED, N, CANDIDATES = 42, 120, 600
ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/parquet/raw", ROOT / "data/sample"
TYPES = """aws_s3_bucket aws_s3_bucket_acl aws_s3_bucket_policy google_storage_bucket azurerm_storage_account
azurerm_storage_container aws_iam_policy aws_iam_role_policy aws_iam_user_policy aws_iam_group_policy
azurerm_role_definition aws_security_group aws_security_group_rule aws_vpc_security_group_ingress_rule
google_compute_firewall azurerm_network_security_group azurerm_network_security_rule aws_db_instance aws_rds_cluster
aws_rds_cluster_instance aws_redshift_cluster aws_docdb_cluster google_sql_database_instance azurerm_mssql_server
azurerm_mssql_firewall_rule aws_ebs_volume aws_instance aws_launch_template azurerm_managed_disk""".split()

def module_files(blob, path):
    """Top-level .tf files of one module inside a repository tarball."""
    files = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:*") as t:
        members = [m for m in t if m.isfile() and m.name.endswith(".tf")]
        want = PurePosixPath(path)
        for m in members:
            p = PurePosixPath(m.name.removeprefix("./"))
            if p.parent == want or (len(p.parts) > 1 and PurePosixPath(*p.parts[1:]).parent == want):
                files[p.name] = t.extractfile(m).read()
    return files

def main():
    d = duckdb.connect()
    for n in ("repositories", "modules", "resources"):
        d.execute(f"create view {n} as select * from read_parquet('{(RAW / n).as_posix()}/*.parquet')")
    frame = d.execute(f"""
      with s as (select ModuleId, count(*) n, count(*) filter (Type in {tuple(TYPES)}) k
                 from resources where ResourceType='Managed' group by 1)
      select m.Id, m.RepositoryId, m.Path, s.n, r.FullName, r.License, r.HtmlUrl, r.LatestCommitSha
      from s join modules m on m.Id=s.ModuleId join repositories r on r.Id=m.RepositoryId
      where s.k>=1 and s.n between 2 and 15 and (m.DiagnosticMessages is null or m.DiagnosticMessages in ('','[]'))
      order by m.Id""").fetchall()
    rng = random.Random(SEED); order = frame[:]; rng.shuffle(order)
    seen, cand = set(), []
    for r in order:
        if r[1] not in seen:
            seen.add(r[1]); cand.append(r)
        if len(cand) == CANDIDATES: break
    want, blobs = {f"{r[1]}.tar.gz" for r in cand}, {}
    with tarfile.open(ROOT / "data/raw/TerraDS.tar.gz", "r|gz") as t:
        for m in t:
            base = PurePosixPath(m.name).name
            if base in want: blobs[base] = t.extractfile(m).read()
    if OUT.exists(): shutil.rmtree(OUT)
    rows, drop, hashes = [], {}, set()
    def skip(why): drop[why] = drop.get(why, 0) + 1
    for r in cand:
        if len(rows) == N: break
        b = blobs.get(f"{r[1]}.tar.gz")
        if b is None: skip("repository not in archive"); continue
        files = module_files(b, r[2]); size = sum(map(len, files.values()))
        if not files: skip("module path not found"); continue
        if not 300 <= size <= 12_000: skip("size outside 300-12,000 bytes"); continue
        try:
            for c in files.values(): hcl2.loads(c.decode("utf-8") + "\n")
        except Exception: skip("does not parse"); continue
        h = hashlib.sha256(b"".join(files[k] for k in sorted(files))).hexdigest()
        if h in hashes: skip("duplicate content"); continue
        hashes.add(h); mid = f"real_{len(rows)+1:03d}"; (OUT / mid).mkdir(parents=True)
        for k, c in files.items(): (OUT / mid / k).write_bytes(c)
        rows.append(dict(module_id=mid, terrads_module_id=r[0], repository_id=r[1], repository=r[4], path=r[2],
                         license=r[5], commit=r[7], managed_resources=r[3], tf_files=len(files), bytes=size, sha256=h))
    if len(rows) < N: sys.exit(f"only {len(rows)} modules passed: {drop}")
    with open(ROOT / "data/sample_list.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
    info = dict(seed=SEED, frame=len(frame), candidates=len(cand), selected=len(rows), skipped=drop)
    (ROOT / "docs/sample_info.json").write_text(json.dumps(info, indent=1)); print(json.dumps(info, indent=1))

if __name__ == "__main__":
    main()
