"""Exercise validation with synthetic IDs, without writing real human results."""
import csv, tempfile
from pathlib import Path
from merge_reviews import merge, summarize, FIELDS

def test():
    with tempfile.TemporaryDirectory() as root:
        base=Path(root)
        def write(name,rows):
            path=base/name
            with path.open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            return path
        data=[dict(fix_id='test-'+str(i),assigned='fixture-'+str(i%3),label='',reason='',policy='case-'+str(i%2)) for i in range(40)]
        assignment=write('synthetic.csv',data)
        rows=[dict(fix_id=x['fix_id'],assigned=x['assigned'],label='invalid',reason='اختبار، "csv"\nsecond line') for x in data]
        paths=[write(f'part-{i}.csv',rows[i::3]) for i in range(3)]
        result=merge(paths,assignment)
        assert summarize(result)['overall']['invalid']==40 and result[0]['reason']==rows[0]['reason']
        def reject(files):
            try:merge(files,assignment)
            except ValueError:return
            raise AssertionError('Bad data accepted')
        reject(paths[:2])
        reject(paths+[paths[0]])
        for key,value in [('fix_id','unknown'),('assigned','other'),('label','yes'),('reason','  '),('reason','=1+2')]:
            reject([write('bad.csv',[{**rows[0],key:value}]+rows[1:])])
        print('Review CSV tests passed for a complete set and seven invalid sets.')
if __name__=='__main__':test()
