"""Score scanners on the seeded set. Unit = (module, defect type): 30 x 6 = 180 decisions, 30 positive."""
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
lab = pd.read_csv(ROOT / "data/seeded_labels.csv")
f = pd.read_parquet(ROOT / "scans/findings.parquet"); f = f[(f.dataset == "seeded") & f.defect_type.notna()]
truth = set(zip(lab.module_id, lab.defect_type)); rows = []
pred = {t: set(zip(g.module_id, g.defect_type)) for t, g in f.groupby("tool")}
pred["either"] = pred["checkov"] | pred["kics"]; pred["both"] = pred["checkov"] & pred["kics"]
for t, p in pred.items():
    tp, fp, fn = len(p & truth), len(p - truth), len(truth - p)
    P, R = tp / (tp + fp), tp / (tp + fn)
    rows.append(dict(tool=t, tp=tp, fp=fp, fn=fn, precision=round(P, 3), recall=round(R, 3), f1=round(2*P*R/(P+R), 3)))
out = pd.DataFrame(rows); out.to_csv(ROOT / "scans/seeded_scores.csv", index=False); print(out.to_string(index=False))
v = lab.set_index("module_id")
for t in ("checkov", "kics"):
    print(f"\n{t} missed:"); [print("  ", m, d, "|", v.loc[m, "variant"]) for m, d in sorted(truth - pred[t])]
    print(f"{t} false alarms:"); [print("  ", m, d, "|", sorted(set(f[(f.tool==t)&(f.module_id==m)&(f.defect_type==d)].check_name + " @ " + f[(f.tool==t)&(f.module_id==m)&(f.defect_type==d)].resource))) for m, d in sorted(pred[t] - truth)]
