from tubeflow.visual import PexelsProvider


def test_pexels_without_key_is_inactive():
    assert not PexelsProvider(None).available()
    assert PexelsProvider(None).search("moon") == []
