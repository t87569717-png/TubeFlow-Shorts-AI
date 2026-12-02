from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path


class SpeechError(RuntimeError):
    pass


class PiperSynthesizer:
    def __init__(self, model_path: str | Path) -> None:
        self.model_path = Path(model_path)
        self.config_path = Path(f"{self.model_path}.json")

    def available(self) -> bool:
        return self.model_path.is_file() and self.config_path.is_file()

    @staticmethod
    def wav_duration(path: str | Path) -> float:
        with wave.open(str(path), "rb") as audio:
            return audio.getnframes() / float(audio.getframerate())

    def synthesize(self, text: str, output_path: str | Path, length_scale: float = 1.0) -> float:
        if not text.strip():
            raise SpeechError("Narration text is empty.")
        if not self.available():
            raise SpeechError("Aegis Piper voice model or config is missing.")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            "piper",
            "-m", str(self.model_path),
            "-c", str(self.config_path),
            "-f", str(output_path),
            "--length-scale", str(length_scale),
        ]
        try:
            completed = subprocess.run(
                command,
                input=text,
                text=True,
                capture_output=True,
                timeout=180,
                check=True,
            )
        except (subprocess.SubprocessError, FileNotFoundError) as exc:
            stderr = getattr(exc, "stderr", "")
            raise SpeechError(f"Piper synthesis failed: {stderr or exc}")

        if not output_path.is_file():
            raise SpeechError("Piper completed without producing a WAV file.")
        return self.wav_duration(output_path)

    def render_scenes(self, job: dict, script: dict, output_dir: str | Path) -> dict:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        scenes = script.get("scenes", [])
        if not isinstance(scenes, list) or not scenes:
            raise SpeechError("Structured script has no scenes.")

        rendered: list[dict] = []
        scene_paths: list[Path] = []
        elapsed = 0.0
        for scene in scenes:
            text = str(scene.get("urdu_caption") or scene.get("narration") or "").strip()
            if not text:
                continue
            scene_path = output_dir / f"scene-{int(scene['order']):03d}.wav"
            duration = self.synthesize(text, scene_path)
            rendered.append({
                "order": int(scene["order"]),
                "start_seconds": elapsed,
                "end_seconds": elapsed + duration,
                "urdu_caption": text,
                "roman_urdu_caption": str(scene.get("roman_urdu_caption") or ""),
            })
            scene_paths.append(scene_path)
            elapsed += duration

        if not scene_paths:
            raise SpeechError("No scene audio could be rendered.")

        combined_path = output_dir / "voiceover.wav"
        concat_file = output_dir / "scene-list.txt"
        concat_file.write_text("".join(f"file '{path.resolve().as_posix()}'\n" for path in scene_paths), encoding="utf-8")
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-ac", "1", "-ar", "22050", str(combined_path)],
                check=True,
                capture_output=True,
                timeout=180,
            )
        except (subprocess.SubprocessError, FileNotFoundError) as exc:
            raise SpeechError(f"Voiceover concatenation failed: {exc}")

        return {"voice_path": str(combined_path), "duration": elapsed, "timed_scenes": rendered}
