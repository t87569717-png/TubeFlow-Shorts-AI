from pathlib import Path

from tubeflow.graphics import create_counter_clip, create_gradient_asset, create_stat_asset


def test_lightweight_graphics_generate_real_png(tmp_path):
    gradient = create_gradient_asset(tmp_path / "gradient.png", width=270, height=480, title="Test")
    stat = create_stat_asset(tmp_path / "stat.png", "Population", "1.5B", "#EF4444")
    assert tmp_path.joinpath("gradient.png").is_file()
    assert tmp_path.joinpath("stat.png").is_file()


def test_animated_counter_clip(tmp_path):
    path = create_counter_clip(tmp_path / "counter.mp4", "Percentage", 100, 1.0, 360, 640)
    assert tmp_path.joinpath("counter.mp4").is_file()
    assert Path(path).stat().st_size > 0
