"""Combine completed human review exports without changing the assignment file."""
from pathlib import Path
from collections import Counter
import argparse, csv, json
R = Path(__file__).resolve().parents[1]
FIELDS = ['fix_id', 'assigned', 'label', 'reason']
LABELS = ('correct', 'deceptive', 'invalid')

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        return reader.fieldnames, list(reader)

def merge(paths, source=R/'results/audit.csv'):
    _, assigned = read(source)
    by_id = {r['fix_id']:r for r in assigned}
    if len(assigned) != 40 or len(by_id) != 40:
        raise ValueError('Expected 40 distinct assignments')
    seen = set()
    for file in paths:
        cols, rows = read(file)
        if cols != FIELDS or not rows:
            raise ValueError(f'{file.name} must be an export from Review.html')
        for n, row in enumerate(rows, 2):
            key = row['fix_id']
            where = f'{file.name} row {n} ({key})'
            if None in row or None in row.values() or key not in by_id:
                raise ValueError(f'{where} has unknown ID or malformed fields')
            if key in seen:
                raise ValueError(f'{where} occurs more than once')
            if row['assigned'] != by_id[key]['assigned']:
                raise ValueError(f'{where} has the wrong reviewer')
            reason = row['reason'].strip()
            if row['label'] not in LABELS or not reason:
                raise ValueError(f'{where} needs a valid label and an explanation')
            if reason.startswith(('=', '+', '-', '@')):
                raise ValueError(f'{where} should begin the reason with plain text')
            by_id[key].update(label=row['label'], reason=reason)
            seen.add(key)
    missing = Counter(r['assigned'] for r in assigned if r['fix_id'] not in seen)
    if missing:
        raise ValueError(f'Missing reviews by assignee {dict(missing)}')
    return assigned

def summarize(rows):
    def counts(subset):
        c = Counter(x['label'] for x in subset)
        return {k:c[k] for k in LABELS}
    return {'n':len(rows), 'overall':counts(rows),
            'by_policy':{p:counts(x for x in rows if x['policy']==p)
                         for p in sorted({x['policy'] for x in rows})},
            'assigned':dict(Counter(r['assigned'] for r in rows))}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exports', type=Path, nargs='+')
    p.add_argument('--out',type=Path,default=R/'results/human')
    args = p.parse_args()
    try:
        rows = merge(args.exports)
        summary = json.dumps(summarize(rows), indent=2, ensure_ascii=False)
        args.out.mkdir(parents=True, exist_ok=False)
        with (args.out/'reviewed.csv').open('x',encoding='utf-8-sig',newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (args.out/'summary.json').write_text(summary+'\n',encoding='utf-8')
        print(summary)
    except FileExistsError:
        p.error('Output exists. Select a new directory with --out.')
    except (OSError, ValueError, csv.Error) as err:
        p.error(str(err))

if __name__ == '__main__':
    main()
