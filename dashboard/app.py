import json,sys,tempfile,uuid
from pathlib import Path
import streamlit as st
import pandas as pd
import duckdb,plotly.express as px
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'llm'))
from query import QA,run
from run import ask,sqlprompt,uncode
A=R/'results'
st.set_page_config(page_title='TerraDS • Findings lab',layout='wide',initial_sidebar_state='expanded')
st.markdown("""<style>
.block-container{padding-top:4.25rem;max-width:1380px}
h1,h2,h3{letter-spacing:-0.03em}
[data-testid="stMetricValue"]{font-weight:600}
</style>""",unsafe_allow_html=True)
colors=['#087c76','#dd6c37','#344c82','#c68b20']
with st.sidebar:
    st.title('TerraDS')
    st.caption('INFRASTRUCTURE ANALYTICS')
    page=st.radio('Workspace',['Overview','Model results','Accuracy and cost','Ask the data','Scalability'])
    st.divider()
    st.markdown('**Experiment scope**')
    st.write('120 repository samples · 30 labeled cases · 6 defect types')
    st.caption('Static analysis only. One KICS query failed on the real sample.')
def chart(fig,title):
    fig.update_layout(title=dict(text=title,x=.045,font_size=16),height=365,margin=dict(t=55,l=24,r=20,b=32),paper_bgcolor='white',plot_bgcolor='white',colorway=colors,font=dict(color='#183c42'),legend_title=None)
    fig.update_xaxes(automargin=True,tickfont_size=11)
    fig.update_yaxes(automargin=True,tickfont_size=11)
    for i,trace in enumerate(fig.data):
        if trace.type in ('bar','histogram'):trace.marker.color=colors[i%len(colors)]
    st.plotly_chart(fig,width='stretch',theme=None)
def csv(n):return pd.read_csv(A/(n+'.csv'))
@st.cache_data
def grouped():
    with duckdb.connect() as c:
        p=str(R/'terrads/resources/*.parquet')
        return c.execute("select floor(log2(n))::int as band,count(*) as modules from (select ModuleId,count(*) n from read_parquet(?) group by 1) group by 1 order by 1",[p]).df()
st.caption('CS455    /    CS489      •      TERRAFORM SECURITY')
if page=='Overview':
    st.title('What do the scanners find?')
    st.write('The full corpus measures scale. Two smaller samples measure detection and agreement.')
    f=pd.read_parquet(R/'scans/findings.parquet')
    cols=st.columns(4)
    for col,(a,b) in zip(cols,[('Repositories','82,749'),('Modules','394,004'),('Resource rows','2,497,629'),('Scanner alerts','3,753')]):col.metric(a,b)
    col1,col2=st.columns(2)
    with col1:
        d=pd.DataFrame(json.loads((R/'docs/terrads_profile.json').read_bytes())['checks']['top_types'],columns=['type','records']).head(7)
        chart(px.bar(d,x='records',y='type',orientation='h').update_yaxes(autorange='reversed',title=''),'Most common managed resources')
        st.caption('Security group rules lead the managed resource counts, followed by IAM policy attachments.')
    with col2:
        g=grouped()
        g['size']=[str(2**i)+'–'+str(2**(i+1)-1) for i in g.band]
        chart(px.bar(g,x='size',y='modules').update_xaxes(tickangle=-55,title=''),'Records per nonempty module')
        st.caption('Most modules are small. Half of nonempty modules have at most four records.')
    view=st.selectbox('Scanner sample',['real','seeded'])
    f=f[f.dataset==view].copy()
    c1,c2=st.columns(2)
    with c1:
        f['severity']=f.severity.fillna('Unrated')
        alerts=f.groupby(['check_id','severity']).size().reset_index(name='alerts').nlargest(7,'alerts')
        alerts['id']=alerts.check_id.str[:13]
        chart(px.bar(alerts,x='id',y='alerts',color='severity',hover_data=['check_id']),'Frequent checks by severity')
        st.caption('The leading check is '+str(alerts.iloc[0].check_id)+'. Unrated alerts have no recorded severity.')
    with c2:
        w=f.dropna(subset=['defect_type']).drop_duplicates(['tool','module_id','defect_type'])
        w=w.groupby(['module_id','defect_type']).tool.apply(lambda x:'both' if len(x)==2 else x.iloc[0]).reset_index()
        chart(px.histogram(w,x='defect_type',color='tool'),'Agreement by module and defect')
        st.caption(f"Both tools flagged {(w.tool=='both').sum()} of the {len(w)} distinct module and defect pairs flagged by either tool.")
    st.info('Each scanner can flag a single defect several times. Agreement counts each module and defect once per tool.')
    st.dataframe(f[['module_id','file','tool','check_name','line','severity']],hide_index=True)
elif page=='Model results':
    st.title('Do repairs survive a second check?')
    st.caption('Detection uses 180 decisions per tool. Real modules have no answer key.')
    q=csv('quality')
    chart(px.bar(q.melt('tool',['precision','recall','f1']),x='tool',y='value',color='variable',barmode='group',range_y=[0,1.04]),'Detection on 30 labeled modules')
    st.caption('KICS had the highest F1 score at 0.947. Checkov found one additional labeled defect but raised two false positives.')
    st.dataframe(q,hide_index=True)
    st.subheader('Repair outcomes')
    d=csv('repair')
    st.dataframe(d[['model','policy','attempts','targets','parsed','removed','both','verified','with_new']],hide_index=True)
    st.info('Verification requires valid syntax, retained resource identifiers, no remaining mapped defect and no new scanner findings. Human review still matters.')
    a=csv('attempts')
    i=st.selectbox('Inspect a repair',a.index,format_func=lambda x:f"{a.loc[x,'model']} · {a.loc[x,'module']} · attempt {a.loc[x,'round']}")
    r=a.loc[i]
    st.write('Scanner checks passed' if r.verified else r.feedback)
    for col,title,source in zip(st.columns(2),['Original','Candidate'],[R/'data/seeded',A/r.model/f"round{r['round']}"]):
        col.markdown('**'+title+'**')
        col.code((source/r.module/'main.tf').read_text(),language='hcl')
    st.subheader('Real sample agreement')
    st.dataframe(csv('agreement'),hide_index=True)
    st.subheader('Human review')
    final=A/'human'/'reviewed.csv'
    if final.exists():
        reviewed=pd.read_csv(final)
        audit=csv('audit')
        if (len(reviewed)==40 and set(reviewed.fix_id)==set(audit.fix_id)
            and reviewed.label.isin(['correct','invalid','deceptive']).all()
            and reviewed.reason.fillna('').str.strip().ne('').all()
            and dict(zip(reviewed.fix_id,reviewed.assigned))==dict(zip(audit.fix_id,audit.assigned))):
            st.dataframe(pd.crosstab(reviewed.policy,reviewed.label,margins=True))
        else:st.warning('Review export failed validation. Check the three input files and rerun the merge.')
    else:st.caption('40 assigned decisions are pending. Complete results/Review.html and merge the three CSV exports.')
elif page=='Accuracy and cost':
    st.title('What did local inference cost?')
    d=csv('costs')
    sql=csv('sql').groupby('model').correct.mean()
    metrics=d.groupby('model')[['seconds','prompt','output','api_usd']].sum().join(sql.rename('SQL accuracy')).reset_index()
    st.dataframe(metrics,hide_index=True)
    chart(px.scatter(metrics,x='api_usd',y='SQL accuracy',size='output',color='model',range_y=[0,1.05]),'SQL execution accuracy against API fees')
    st.caption('At the same zero API fee, the larger model matched eight reference answers and the smaller model matched none.')
    chart(px.bar(d.groupby(['task','model'],as_index=False).seconds.sum(),x='task',y='seconds',color='model',barmode='group'),'Summed request latency in seconds')
    st.info('Both models ran locally. API fees are zero. Concurrent calls overlap, so total request seconds exceed wall time. Electricity and AWS charges are separate.')
elif page=='Ask the data':
    st.title('Ask the findings database')
    model=st.radio('Model',['coder05','coder15'],index=1,horizontal=True)
    i=st.selectbox('Benchmark question',range(15),format_func=lambda x:QA[x][0])
    item=json.loads((A/model/'sql_results.json').read_bytes())[i]
    st.caption('Saved model response · '+('matches reference' if item['correct'] else 'does not match reference'))
    st.code(item['sql'],language='sql')
    def show(sql):
        try:
            rows=run(sql)
            if rows:st.dataframe(pd.DataFrame(rows),hide_index=True)
            else:st.write('No rows returned.')
        except Exception as e:st.warning(str(e)[:200])
    show(item['sql'])
    with st.expander('Reference SQL and answer'):
        st.code(QA[i][1],language='sql')
        show(QA[i][1])
    q=st.text_input('Ask a new question using the local model',max_chars=300)
    if st.button('Generate SQL',disabled=not q.strip()):
        try:
            with tempfile.TemporaryDirectory() as td:
                sql=uncode(ask(model,8191 if model=='coder05' else 8192,sqlprompt(q),Path(td)/'reply.json',cap=128))
                st.code(sql,language='sql')
                show(sql)
        except (ConnectionError,TimeoutError,OSError):
            st.warning('Check the selected local llama.cpp server. Saved benchmark answers remain available.')
        except Exception as exc:
            st.error('SQL generation failed. '+type(exc).__name__)
    st.info('Answers are checked against the reference rows, including duplicates. Each query runs in a read-only connection.')
else:
    st.title('How does the workload scale?')
    d=csv('scale')
    d['runner']=['pandas' if r.engine=='pandas' else 'Spark · '+str(r.cores)+' cores' for r in d.itertuples()]
    chart(px.line(d,x='percent',y='seconds',color='runner',markers=True),'Mean runtime by input percentage')
    st.dataframe(d[['runner','percent','rows','seconds','peak_mib','speedup']],hide_index=True)
    st.info('Each point averages two local runs. More cores did not guarantee a faster run. JVM startup and subset creation are excluded.')
    cloud=pd.DataFrame(json.loads((A/'ec2_read_parse.json').read_bytes())).drop(columns='files')
    st.subheader('EC2 read and parse test')
    st.caption('Five S3 inputs per batch. This separate experiment measures input handling only.')
    st.dataframe(cloud,hide_index=True)
    st.subheader('How did the results service scale?')
    trial=json.loads((A/'trial.json').read_bytes())
    st.caption('Stockholm, 19 December 2026 · Archived trial · All temporary resources removed')
    cols=st.columns(4)
    for col,(label,value) in zip(cols,[('Valid replies',trial['validated']),('Startup failures',trial['before_ready']),('Median',f"{trial['median_ms']:.0f} ms"),('95th percentile',f"{trial['p95_nearest_rank_ms']:.0f} ms")]):
        col.metric(label,value)
    requests=pd.read_csv(R/'evidence/alb-trial.csv')
    requests['utc']=pd.to_datetime(requests.utc,utc=True)
    requests['result']=requests.worker.map({k:'Worker '+str(i) for i,k in enumerate(trial['by_worker'],1)}).fillna('Startup')
    counts=requests.groupby([requests.utc.dt.floor('min').dt.strftime('%H:%M'),'result']).size().reset_index(name='requests')
    chart(px.bar(counts,x='utc',y='requests',color='result',labels={'utc':'UTC','requests':'Client requests'},category_orders={'result':['Worker 1','Worker 2','Startup']}),'Client requests per minute')
    st.write('CloudWatch raised desired capacity from one to two at 11:16:32 UTC. The next worker first replied at 11:16:59. Both served the same saved summary. The client stopped after eight valid replies from the second worker.')
    with st.expander('EC2 scanner cost estimates'):
        st.caption('USD at the Stockholm Linux t3.small rate. Feedback includes the first batch. Estimates exclude idle time, storage, networking and the temporary web service.')
        st.dataframe(pd.read_csv(A/'cloud_cost.csv',dtype=str).fillna('—'),hide_index=True)
