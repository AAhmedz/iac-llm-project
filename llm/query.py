"""Read-only benchmark over one aggregate-free table."""
import json,re,threading
import duckdb
from pathlib import Path
R=Path(__file__).resolve().parents[1]
QA=[
 ('How many alerts are there?', 'SELECT count(*) FROM findings'),
 ('How many distinct modules appear?', 'SELECT count(DISTINCT module_id) FROM findings'),
 ('Count alerts by scanner.', 'SELECT tool,count(*) FROM findings GROUP BY tool'),
 ('How many real alerts did KICS report?', "SELECT count(*) FROM findings WHERE dataset='real' AND tool='kics'"),
 ('How many seeded alerts did Checkov report?', "SELECT count(*) FROM findings WHERE dataset='seeded' AND tool='checkov'"),
 ('Which real modules had a public storage bucket alert?', "SELECT DISTINCT module_id FROM findings WHERE dataset='real' AND defect_type='public_bucket'"),
 ('Count high severity alerts per scanner.',"SELECT tool,count(*) FROM findings WHERE upper(severity)='HIGH' GROUP BY tool"),
 ('How many different KICS checks triggered?', "SELECT count(DISTINCT check_id) FROM findings WHERE tool='kics'"),
 ('Which seeded modules had an open SSH alert?', "SELECT DISTINCT module_id FROM findings WHERE dataset='seeded' AND defect_type='open_ssh'"),
 ('Count real alerts by known defect type, excluding null types.',"SELECT defect_type,count(*) FROM findings WHERE dataset='real' AND defect_type IS NOT NULL GROUP BY defect_type"),
 ('How many alerts have no recorded severity?', "SELECT count(*) FROM findings WHERE severity IS NULL OR severity=''"),
 ('Which modules have alerts from both tools?', 'SELECT module_id FROM findings GROUP BY module_id HAVING count(DISTINCT tool)=2'),
 ('Count alerts by dataset and tool.', 'SELECT dataset,tool,count(*) FROM findings GROUP BY dataset,tool'),
 ('How many seeded alerts involve wildcard IAM permissions?', "SELECT count(*) FROM findings WHERE dataset='seeded' AND defect_type='wildcard_iam'"),
 ('Count real modules with an unencrypted disk alert.',"SELECT count(DISTINCT module_id) FROM findings WHERE dataset='real' AND defect_type='unencrypted_disk'")]
SCHEMA="""DuckDB table findings(dataset VARCHAR 'real' or 'seeded', module_id VARCHAR, tool VARCHAR 'checkov' or 'kics', check_id VARCHAR, severity VARCHAR uppercase or NULL, defect_type VARCHAR 'public_bucket','open_ssh','public_database','unencrypted_database','wildcard_iam','unencrypted_disk' or NULL). Each row is one alert. Return only a single SELECT query on findings. Return only requested columns in question order."""
def build():
    db=R/'results/findings.duckdb'
    with duckdb.connect(str(db)) as con:
        con.execute('CREATE OR REPLACE TABLE findings AS SELECT * FROM read_parquet(?)',[str(R/'scans/findings.parquet')])
        con.execute('CREATE OR REPLACE TABLE modules AS SELECT * FROM read_csv_auto(?)',[str(R/'data/sample_index.csv')])
def run(sql):
    sql=sql.strip().rstrip(';').strip()
    if len(sql)>1200 or not re.fullmatch(r"(?is)select\s+[\w\s'().,=<>!*+-]+",sql): raise ValueError('Unsupported query')
    if len(re.findall(r'(?i)\b(?:select|from)\b',sql))!=2 or not re.search(r'(?i)\bfrom\s+findings\b',sql): raise ValueError('Use a single SELECT on findings')
    if re.search(r'(?i)\b(join|union|unnest|repeat|range|recursive|install|load|attach|copy|pragma|call|read_csv|read_parquet|httpfs|query|lateral|offset)\b|--|from\s+findings\s*[,()]',sql): raise ValueError('Unsupported clause')
    if any(f.lower() not in ['count','sum','min','max','avg','upper','lower','coalesce','in','and','or','where','distinct','nullif','round'] for f in re.findall(r'(\w+)\s*\(',sql)): raise ValueError('Unsupported function')
    with duckdb.connect(str(R/'results/findings.duckdb'),read_only=True,config={'enable_external_access':'false','threads':1,'memory_limit':'128MB'}) as c:
        timer=threading.Timer(4,c.interrupt)
        timer.start()
        try:
            rows=c.execute(sql).fetchmany(4001)
            if len(rows)>4000: raise ValueError('Too many rows')
            return sorted(rows,key=str)
        finally:timer.cancel()
if __name__=='__main__':
    build()
    (R/'results/gold.json').write_text(json.dumps([dict(question=q,sql=s,answer=run(s)) for q,s in QA],indent=2))
