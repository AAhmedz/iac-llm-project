"""Run Checkov and KICS on both sets; write raw JSON and scans/findings.parquet."""
import csv, json, os, re, subprocess, sys, time
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
SETS = {"seeded": ROOT / "data/seeded", "real": ROOT / "data/sample"}
KICS = "checkmarx/kics@sha256:3a4b37f6dc3e76b0169130e670f439f6d58e3a297734ff9ce1ceac5430634120"
RAW = ROOT / "scans/raw"

def scan(name, src):
    out = []
    env = dict(os.environ, PYTHONUTF8="1", LOG_LEVEL="ERROR")
    t = time.perf_counter()
    p = subprocess.run([sys.executable, "-m", "checkov.main", "-d", ".", "--framework", "terraform", "--compact",
                        "--skip-download", "-o", "json", "--soft-fail"], cwd=src, env=env, capture_output=True)
    out.append((name, "checkov", round(time.perf_counter() - t, 2), p.returncode))
    (RAW / f"checkov_{name}.json").write_bytes(p.stdout)
    if p.returncode: print(p.stderr.decode(errors="replace")[-1500:])
    t = time.perf_counter()
    # offline, read-only input
    p = subprocess.run(["docker", "run", "--rm", "--network", "none", "-v", f"{src}:/in:ro", "-v", f"{RAW}:/out", KICS,
                        "scan", "-p", "/in", "-t", "Terraform", "--report-formats", "json", "-o", "/out",
                        "--output-name", f"kics_{name}", "--ignore-on-exit", "results", "--disable-secrets", "--no-progress"],
                       capture_output=True)
    out.append((name, "kics", round(time.perf_counter() - t, 2), p.returncode))
    if p.returncode: print(p.stdout.decode(errors="replace")[-1500:], p.stderr.decode(errors="replace")[-800:])
    return out

def load(name):
    rows = []
    c = json.loads((RAW / f"checkov_{name}.json").read_text(encoding="utf-8"))
    for block in c if isinstance(c, list) else [c]:
        for f in block["results"]["failed_checks"]:
            path = f["file_path"].replace("\\", "/").lstrip("/")
            rows.append((name, path.split("/")[0], path, "checkov", f["check_id"], f["check_name"], f.get("severity"),
                         f["resource"], f["file_line_range"][0], f["file_line_range"][1], ""))
    k = json.loads((RAW / f"kics_{name}.json").read_text(encoding="utf-8"))
    for q in k["queries"]:
        for f in q["files"]:
            path = f["file_name"].replace("\\", "/").split("/in/", 1)[-1].removeprefix("../in/")
            res = f"{f.get('resource_type','')}.{f.get('resource_name','')}"
            rows.append((name, path.split("/")[0], path, "kics", q["query_id"], q["query_name"], q["severity"],
                         res, f["line"], f["line"], f"{f.get('actual_value','')} | {f.get('search_key','')}"))
    return rows

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    if "--parse-only" not in sys.argv:
        t = [r for n, s in SETS.items() for r in scan(n, s)]
        pd.DataFrame(t, columns=["dataset", "tool", "seconds", "exit_code"]).to_csv(ROOT / "scans/scan_times.csv", index=False)
        print(t)
    df = pd.DataFrame([r for n in SETS for r in load(n)], columns=["dataset", "module_id", "file", "tool", "check_id",
                      "check_name", "severity", "resource", "line", "line_end", "detail"])
    m = {(r["tool"], r["check_id"]): r for r in csv.DictReader(open(ROOT / "data/check_mapping.csv", encoding="utf-8"))}
    def defect(r):
        x = m.get((r.tool, r.check_id))
        if not x: return None
        if x["condition"] == "ssh" and not re.search(r"\b22\b|ssh", r.detail, re.I): return None
        return x["defect_type"]
    df["defect_type"] = [defect(r) for r in df.itertuples()]
    df.to_parquet(ROOT / "scans/findings.parquet", index=False); df.to_csv(ROOT / "scans/findings.csv", index=False)
    print(df.groupby(["dataset", "tool"]).agg(findings=("check_id", "size"), modules=("module_id", "nunique"),
                                              mapped=("defect_type", "count")))

if __name__ == "__main__":
    main()
