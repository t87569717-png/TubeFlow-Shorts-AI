import subprocess

from tubeflow.video import build_ass, ffprobe_duration, VideoRenderer


def test_ass_caption_file(tmp_path):
    ass = build_ass([{"scene_id": 1, "start": 0.0, "end": 2.5, "urdu_caption": "یہ ایک کیپشن ہے", "roman_caption": "Yeh ek caption hai"}], tmp_path / "captions.ass")
    content = (tmp_path / "captions.ass").read_text(encoding="utf-8")
    assert "یہ ایک کیپشن ہے" in content
    assert "Noto Naskh Arabic" in content or "DejaVu Sans" in content


def test_short_preview_render(tmp_path):
    voice = tmp_path / "voice.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "pcm_s16le", str(voice)], check=True)
    renderer = VideoRenderer(tmp_path / "renders", preview_width=360, preview_height=640)
    timeline = [{"scene_id": 1, "start": 0.0, "end": 2.0, "duration": 2.0, "urdu_caption": "مختصر", "roman_caption": "Mukhtasar", "camera_movement": "zoom_in", "selected_asset": None}]
    output = tmp_path / "preview.mp4"
    result = renderer.render({"title": "Test"}, timeline, voice, None, output, preview=True)

    assert output.is_file()
    assert abs(result["duration"] - 2.0) < 0.25
    assert result["resolution"] == "360x640"


def test_ffprobe_duration(tmp_path):
    wav = tmp_path / "tone.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=500:duration=1", "-c:a", "pcm_s16le", str(wav)], check=True)
    assert abs(ffprobe_duration(wav) - 1.0) < 0.05
