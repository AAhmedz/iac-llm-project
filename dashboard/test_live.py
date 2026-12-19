"""End-to-end check. Start coder15 on localhost port 8192 before running."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
import sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'llm'))
from query import run
app=AppTest.from_file(str(R/'dashboard/app.py'),default_timeout=180).run()
app.sidebar.radio[0].set_value('Ask the data').run()
assert not app.exception and len(app.code)==2
app.text_input[0].set_value('How many alerts are there?').run()
app.button[0].click().run()
assert not app.exception and not app.error and len(app.code)==3, (app.error,app.warning)
sql=app.code[-1].value
assert run(sql)==[(3753,)]
assert len(app.dataframe)==3 and int(app.dataframe[-1].value.iloc[0,0])==3753
print('Live coder15, generated SQL and rendered result verified.',sql,3753)
