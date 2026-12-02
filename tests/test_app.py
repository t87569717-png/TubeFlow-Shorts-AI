from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_app_runs():
    app = AppTest.from_file(ROOT / "app.py", default_timeout=30)
    app.run()
    assert not app.exception


def test_supported_pages_do_not_raise_runtime_exceptions():
    pages = sorted((ROOT / "pages").glob("*.py"))
    for page in pages:
        app = AppTest.from_file(str(page), default_timeout=30)
        app.run()
        assert not app.exception, f"{page} raised: {app.exception}"
