from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not (ROOT / "data/processed/meta.json").exists(), reason="run the pipeline first")
def test_dashboard_runs_and_reacts():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    before = app.metric[-1].value
    app.slider[0].set_value(0.25)
    app.select_slider[0].set_value(200).run()
    assert not app.exception and app.metric[-1].value != before
    app.radio[0].set_value("Destinations").run()
    assert not app.exception
