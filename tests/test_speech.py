from tubeflow.captions import seconds_to_srt, seconds_to_vtt, write_caption_files
from tubeflow.speech import PiperSynthesizer


def test_caption_timestamp_formats():
    assert seconds_to_srt(65.125) == "00:01:05,125"
    assert seconds_to_vtt(65.125) == "00:01:05.125"


def test_caption_files(tmp_path):
    scenes = [{"start_seconds": 0.0, "end_seconds": 3.5, "urdu_caption": "سلام", "roman_urdu_caption": "Assalam"}]
    paths = write_caption_files(scenes, tmp_path)
    assert "سلام" in open(paths["urdu_srt"], encoding="utf-8").read()
    assert "Assalam" in open(paths["roman_srt"], encoding="utf-8").read()


def test_piper_voice_availability_check(tmp_path):
    synthesizer = PiperSynthesizer(tmp_path / "missing.onnx")
    assert not synthesizer.available()
