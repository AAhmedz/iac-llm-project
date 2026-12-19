"""Benchmark a fixed provider/type aggregation and export cleaned tables."""
from pathlib import Path
import os,sys,time,json,threading,csv,argparse,hashlib
R=Path(__file__).resolve().parents[1]
os.chdir(R)
os.environ.update(SPARK_LOCAL_IP='127.0.0.1',PYSPARK_PYTHON=sys.executable,PYSPARK_DRIVER_PYTHON=sys.executable)
try:
    from jdk4py import JAVA_HOME
    os.environ['JAVA_HOME']=str(JAVA_HOME)
except ImportError:pass
import pandas as pd,psutil,duckdb
from pyspark.sql import SparkSession,functions as f
out=R/'results'
parts=[25,50,100]
def job(frame):
    return frame.select(f.col('ModuleId').cast('long').alias('module'),f.trim('ResourceType').alias('kind'),f.trim('Type').alias('type_name'),f.trim('Name').alias('name'),f.when(f.trim('Provider')!='',f.lower(f.trim('Provider'))).otherwise('unknown').alias('provider')).dropna(subset=['module','type_name']).dropDuplicates(['module','kind','type_name','name'])
def timed(engine,cpu,pct,n,op):
    stop=threading.Event()
    rss=[]
    def monitor():
        p=psutil.Process()
        while not stop.is_set():
            try:rss.append(sum(v.memory_info().rss for v in [p]+p.children(recursive=True))/1048576)
            except psutil.Error: pass
            stop.wait(.08)
    th=threading.Thread(target=monitor,daemon=True)
    th.start()
    start=time.perf_counter()
    try:rows=op()
    finally:
        elapsed=time.perf_counter()-start
        stop.set()
        th.join()
    rows=sorted((a,b,int(c)) for a,b,c in rows)
    rec=dict(engine=engine,cores=cpu,percent=pct,repeat=n,rows=sum(x[2] for x in rows),groups=len(rows),seconds=round(elapsed,4),peak_tree_mib=round(max(rss,default=0),1),digest=hashlib.sha256(json.dumps(rows).encode()).hexdigest())
    with (out/'timings.csv').open('a',newline='') as handle:
        w=csv.DictWriter(handle,fieldnames=rec)
        if not handle.tell():w.writeheader()
        w.writerow(rec)
    print(rec,flush=True)
def go(mode):
    if mode=='prepare':
        # Freeze nested, deterministic inputs. Exclude materialization from timings.
        db=duckdb.connect(config={'threads':2,'memory_limit':'600MB'})
        (R/'spark/inputs').mkdir(exist_ok=True)
        for pct in parts:
            db.execute(f"""COPY (SELECT * FROM read_parquet('terrads/resources/*.parquet') WHERE Id%100<{pct}) TO 'spark/inputs/p{pct}.parquet' (FORMAT PARQUET,ROW_GROUP_SIZE 64000)""")
        return
    if mode=='pandas':
        for pct in parts:
            def baseline():
                d=pd.read_parquet(f'spark/inputs/p{pct}.parquet')
                d['ModuleId']=d.ModuleId.astype('int64')
                for k in ['ResourceType','Type','Name']:d[k]=d[k].str.strip()
                d['Provider']=d.Provider.str.strip().str.lower().replace('','unknown').fillna('unknown')
                d=d.dropna(subset=['ModuleId','Type']).drop_duplicates(['ModuleId','ResourceType','Type','Name'])
                return list(d.groupby(['Provider','Type']).size().reset_index().itertuples(index=False,name=None))
            for i in [1,2]:timed(mode,1,pct,i,baseline)
        return
    cores=2 if mode in ('clean','demo') else int(mode)
    s=(SparkSession.builder.master(f'local[{cores}]').appName('TerraDS-'+mode).config('spark.driver.memory','1500m').config('spark.driver.bindAddress','127.0.0.1').config('spark.sql.shuffle.partitions','8').config('spark.sql.files.maxPartitionBytes','4194304').config('spark.ui.showConsoleProgress','false').config('spark.sql.adaptive.enabled','false').getOrCreate())
    s.sparkContext.setLogLevel('ERROR')
    s.range(5).count()
    if mode=='clean':
        (out/'clean').mkdir(exist_ok=True)
        import pyarrow as pa, pyarrow.parquet as pq
        for k in ['findings','modules','repositories','resources']:
            paths=['scans/findings.parquet'] if k=='findings' else sorted(p.as_posix() for p in (R/'terrads'/k).glob('*.parquet'))
            d=s.read.parquet(*paths)
            before=d.count()
            if k=='resources':d=job(d)
            elif k=='findings':
                d=d.withColumn('line',f.col('line').cast('long')).withColumn('severity',f.coalesce(f.upper('severity'),f.lit('UNRATED'))).dropDuplicates()
            else:d=d.dropna(subset=['Id']).dropDuplicates(['Id'])
            # Local export via Arrow batches avoids any Hadoop native write dependency.
            writer=None
            try:
                total=0
                import itertools
                it=d.toLocalIterator()
                while True:
                    batch=list(itertools.islice(it,25000))
                    if not batch:break
                    table=pa.Table.from_pylist([v.asDict() for v in batch],schema=writer.schema if writer else None)
                    if not writer:writer=pq.ParquetWriter(str(out/'clean'/(k+'.parquet')),table.schema)
                    writer.write_table(table)
                    total+=len(batch)
            finally:
                if writer:writer.close()
            print(k,before,total,flush=True)
            (out/'clean'/(k+'.json')).write_text(json.dumps(dict(before=before,after=total)))
    else:
        for pct in ([25] if mode=='demo' else parts):
            for i in ([1] if mode=='demo' else [1,2]):
                def op():return job(s.read.parquet(f'spark/inputs/p{pct}.parquet')).groupBy('provider','type_name').count().collect()
                if mode=='demo':print(sorted(op(),key=lambda r:-r[2])[:10])
                else:timed('spark',cores,pct,i,op)
    s.stop()
if __name__=='__main__':go(sys.argv[1])
