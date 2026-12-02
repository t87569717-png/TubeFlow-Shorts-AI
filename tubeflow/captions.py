from __future__ import annotations

from pathlib import Path


def seconds_to_srt(value: float) -> str:
    total_ms = max(0, round(value * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def seconds_to_vtt(value: float) -> str:
    total_ms = max(0, round(value * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def write_caption_files(timed_scenes: list[dict], output_dir: str | Path, basename: str = "captions") -> dict[str, str]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    urdu_srt = output_dir / f"{basename}-urdu.srt"
    urdu_vtt = output_dir / f"{basename}-urdu.vtt"
    roman_srt = output_dir / f"{basename}-roman.srt"
    roman_vtt = output_dir / f"{basename}-roman.vtt"

    for srt_path, vtt_path, field in (
        (urdu_srt, urdu_vtt, "urdu_caption"),
        (roman_srt, roman_vtt, "roman_urdu_caption"),
    ):
        srt_lines: list[str] = []
        vtt_lines: list[str] = ["WEBVTT", ""]
        index = 1
        for scene in timed_scenes:
            text = str(scene.get(field) or "").strip()
            if not text:
                continue
            start = scene["start_seconds"]
            end = scene["end_seconds"]
            srt_lines.extend([str(index), f"{seconds_to_srt(start)} --> {seconds_to_srt(end)}", text, ""])
            vtt_lines.extend([f"{seconds_to_vtt(start)} --> {seconds_to_vtt(end)}", text, ""])
            index += 1
        srt_path.write_text("\n".join(srt_lines).rstrip() + "\n", encoding="utf-8")
        vtt_path.write_text("\n".join(vtt_lines).rstrip() + "\n", encoding="utf-8")

    return {
        "urdu_srt": str(urdu_srt),
        "urdu_vtt": str(urdu_vtt),
        "roman_srt": str(roman_srt),
        "roman_vtt": str(roman_vtt),
    }
