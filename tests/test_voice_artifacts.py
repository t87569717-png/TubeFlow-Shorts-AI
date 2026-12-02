from pathlib import Path


def test_aegis_model_files_exist():
    model_dir = Path("data/models/piper")
    assert (model_dir / "ur_PK-aegis_female-medium.onnx").is_file()
    assert (model_dir / "ur_PK-aegis_female-medium.onnx.json").is_file()
    assert (model_dir / "LICENSE").is_file()
