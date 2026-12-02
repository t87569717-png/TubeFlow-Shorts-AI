from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Callable


class RenderError(RuntimeError):
    pass


def ffprobe_duration(path: str | Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RenderError(result.stderr.strip() or "FFprobe could not read the media duration.")
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise RenderError("FFprobe returned an invalid duration.") from exc


def ass_timestamp(value: float) -> str:
    centiseconds = max(0, round(value * 100))
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    seconds, hundredths = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{hundredths:02d}"


def escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def find_urdu_font() -> str:
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNastaliqUrdu-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return "Noto Naskh Arabic"


def build_ass(timeline: list[dict], output_path: str | Path, language: str = "Urdu", font_size: int = 54) -> str:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    font_name = "Noto Naskh Arabic" if not find_urdu_font().endswith("DejaVuSans.ttf") else "DejaVu Sans"
    position = 140
    header = "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
    header += "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    header += f"Style: Default,{font_name},{font_size},&H00FFFFFF,&H000000FF,&H00101010,&H78000000,-1,0,0,0,100,100,0,0,3,3,1,2,90,90,{position},1\n"
    header += "Style: Roman,DejaVu Sans,48,&H00FFFFFF,&H000000FF,&H00101010,&H78000000,-1,0,0,0,100,100,0,0,3,2,1,2,70,70,70,1\n\n"
    header += "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    events = []
    for scene in sorted(timeline, key=lambda item: item["start"]):
        text = scene.get("urdu_caption") if language == "Urdu" else scene.get("roman_caption", "")
        if not text:
            continue
        style = "Default" if language == "Urdu" else "Roman"
        events.append(f"Dialogue: 0,{ass_timestamp(scene['start'])},{ass_timestamp(scene['end'])},{style},,{90 if style == 'Default' else 70},{90 if style == 'Default' else 70},{position if style == 'Default' else 70},,{escape_ass(text)}")
    output_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return str(output_path)


class VideoRenderer:
    def __init__(self, output_root: str | Path = "media/renders", preview_width: int = 360, preview_height: int = 640) -> None:
        self.output_root = Path(output_root)
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.preview_width = preview_width
        self.preview_height = preview_height
        self.cancel_requested = False

    def cancel(self) -> None:
        self.cancel_requested = True

    def _run(self, command: list[str], progress_callback: Callable[[float], None] | None = None, total: float | None = None) -> subprocess.Popen:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            line = line.strip()
            if progress_callback and total:
                if "time=" in line:
                    try:
                        value = line.split("time=", 1)[1].split(" ", 1)[0]
                        hours, minutes, seconds = value.split(":")
                        elapsed = float(hours) * 3600 + float(minutes) * 60 + float(seconds)
                        progress_callback(min(100.0, elapsed / total * 100.0))
                    except (ValueError, IndexError):
                        pass
            if self.cancel_requested:
                process.terminate()
                break
        process.wait()
        if process.returncode != 0:
            raise RenderError("FFmpeg rendering failed. Check the render error log.")
        return process

    def build_timeline(self, job: dict, voice_scenes: list[dict], visual_scenes: list[dict], assets: list[dict], preset: str) -> list[dict]:
        timeline = []
        preset_moves = {
            "science": "zoom_in", "history": "pan_slow", "animals": "zoom_out",
            "facts": "zoom_in", "horror": "slow_zoom", "technology": "slide",
            "motivation": "zoom_in", "education": "center",
        }
        by_asset_scene = {asset["scene_number"]: asset for asset in assets if asset.get("scene_number") is not None}
        fallback_asset = assets[0] if assets else None
        elapsed = 0.0
        for index, voice in enumerate(voice_scenes):
            start = float(voice["start_seconds"])
            end = float(voice["end_seconds"])
            duration = max(0.1, end - start)
            if elapsed > start:
                start = elapsed
                end = start + duration
            elapsed = end
            visual = next((item for item in visual_scenes if item["scene_number"] == voice["order"]), None)
            asset = by_asset_scene.get(voice["order"])
            timeline.append({
                "scene_id": voice["order"], "start": start, "end": end, "duration": duration,
                "narration": voice["urdu_caption"], "roman_caption": voice.get("roman_urdu_caption", ""),
                "urdu_caption": voice["urdu_caption"], "selected_asset": asset or fallback_asset,
                "crop_position": "center", "camera_movement": preset_moves.get(preset, "zoom_in"),
                "transition": "hard_cut" if index == 0 else ("crossfade" if preset in {"motivation", "history", "animals"} else "hard_cut"),
                "visual_direction": visual.get("visual_direction") if visual else "",
                "graphic_overlays": [], "audio_track": "voiceover",
            })
        return timeline

    def render_scene_clip(self, scene: dict, output_path: str | Path, width: int, height: int, duration: float) -> str:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        asset = scene.get("selected_asset")
        local_path = asset.get("local_path") if asset else None
        movement = scene.get("camera_movement", "zoom_in")

        if local_path and Path(local_path).is_file():
            is_video = asset.get("media_type") == "video" or Path(local_path).suffix.lower() in {".mp4", ".mov", ".m4v", ".webm"}
            if is_video:
                command = ["ffmpeg", "-y", "-v", "error", "-i", local_path, "-t", f"{duration:.3f}", "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps=30,format=yuv420p", "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-movflags", "+faststart", str(output_path)]
            else:
                zoom = "1.06" if movement in {"zoom_in", "slow_zoom"} else "1.0"
                filter_value = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},zoompan=z='min(zoom+0.0003,{zoom})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={max(30, round(duration*30))}:s={width}x{height}:fps=30,format=yuv420p"
                command = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", local_path, "-t", f"{duration:.3f}", "-vf", filter_value, "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-movflags", "+faststart", str(output_path)]
        else:
            filter_value = f"color=c=0x101820:s={width}x{height}:r=30:d={duration:.3f},format=yuv420p"
            command = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", filter_value, "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-movflags", "+faststart", str(output_path)]

        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            raise RenderError(result.stderr.strip()[-4000:] or "Scene clip rendering failed.")
        actual = ffprobe_duration(output_path)
        if actual + 0.08 < duration:
            raise RenderError(f"Scene clip is shorter than narration: {actual:.3f}s vs {duration:.3f}s")
        return str(output_path)

    def render(self, job: dict, timeline: list[dict], voice_path: str | Path, music_path: str | Path | None, output_path: str | Path, preview: bool = False, language: str = "Urdu", font_size: int = 54, narration_volume: float = 1.0, music_volume: float = 0.12, progress_callback: Callable[[float], None] | None = None, cancel_flag: str | Path | None = None) -> dict:
        width, height = (360, 640) if preview else (1080, 1920)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        work_dir = output_path.parent / "tmp" / f"render-{int(time.time())}"
        tmp_root = work_dir.parent
        for stale_dir in tmp_root.glob("render-*"):
            if stale_dir.is_dir():
                shutil.rmtree(stale_dir, ignore_errors=True)
        work_dir.mkdir(parents=True, exist_ok=True)

        master_duration = ffprobe_duration(voice_path)
        expected_duration = sum(scene["duration"] for scene in timeline)
        if abs(master_duration - expected_duration) > 0.5:
            raise RenderError(f"Timeline duration {expected_duration:.3f}s does not match narration audio {master_duration:.3f}s.")

        clips = []
        for index, scene in enumerate(timeline):
            if cancel_flag and Path(cancel_flag).exists():
                shutil.rmtree(work_dir, ignore_errors=True)
                raise RenderError("Rendering cancelled by the user.")
            clip = work_dir / f"scene-{index+1:03d}.mp4"
            self.render_scene_clip(scene, clip, width, height, scene["duration"])
            clips.append(str(clip))
            if progress_callback:
                progress_callback(10 + (70 * (index + 1) / len(timeline)))

        concat_file = work_dir / "scenes.txt"
        concat_file.write_text("".join(f"file '{Path(clip).resolve().as_posix()}'\n" for clip in clips), encoding="utf-8")
        video_only = work_dir / "video-only.mp4"
        concat_result = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", "-threads", "2", "-movflags", "+faststart", str(video_only)], capture_output=True, text=True, timeout=300)
        if concat_result.returncode != 0:
            raise RenderError(concat_result.stderr.strip()[-4000:] or "Scene concatenation failed.")

        ass_path = build_ass(timeline, work_dir / "captions.ass", language, font_size)
        subtitle_video = work_dir / "with-captions.mp4"
        subtitle_filter = f"subtitles={Path(ass_path).as_posix():}:force_style='FontName=Noto Naskh Arabic'"
        subtitle_result = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video_only), "-vf", subtitle_filter, "-an", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "22" if preview else "20", "-r", "30", "-movflags", "+faststart", str(subtitle_video)], capture_output=True, text=True, timeout=600)
        if subtitle_result.returncode != 0:
            raise RenderError(subtitle_result.stderr.strip()[-4000:] or "Subtitle rendering failed.")

        if music_path and Path(music_path).is_file():
            filter_complex = f"[1:a]volume={narration_volume}[voice];[2:a]volume={music_volume},afade=t=in:d=1,afade=t=out:st={max(0, master_duration-2):.3f}:d=2[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[a]"
            command = ["ffmpeg", "-y", "-v", "error", "-i", str(subtitle_video), "-i", str(voice_path), "-stream_loop", "-1", "-i", str(music_path), "-filter_complex", filter_complex, "-map", "0:v:0", "-map", "[a]", "-t", f"{master_duration:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-threads", "2", "-movflags", "+faststart", str(output_path)]
        else:
            command = ["ffmpeg", "-y", "-v", "error", "-i", str(subtitle_video), "-i", str(voice_path), "-filter:a", f"volume={narration_volume},loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{master_duration:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-threads", "2", "-movflags", "+faststart", str(output_path)]

        final_result = subprocess.run(command, capture_output=True, text=True, timeout=600)
        if final_result.returncode != 0:
            raise RenderError(final_result.stderr.strip()[-4000:] or "Final mux failed.")

        shutil.rmtree(work_dir, ignore_errors=True)
        if progress_callback:
            progress_callback(100.0)
        return {
            "output_path": str(output_path), "duration": ffprobe_duration(output_path),
            "resolution": f"{width}x{height}", "file_size": output_path.stat().st_size,
        }
