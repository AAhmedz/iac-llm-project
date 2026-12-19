from pathlib import Path
from streamlit.testing.v1 import AppTest
s=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=100).run()
assert not s.exception,s.exception
for option in s.sidebar.radio[0].options:
    s.sidebar.radio[0].set_value(option).run()
    print(option, s.title[0].value,flush=True)
    assert not s.exception,s.exception
