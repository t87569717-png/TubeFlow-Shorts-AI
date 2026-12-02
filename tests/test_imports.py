def test_app_modules_import():
    import app
    from tubeflow.database import Database
    from tubeflow.ui import init_page

    assert app.db is not None
    assert Database is not None
    assert init_page is not None
