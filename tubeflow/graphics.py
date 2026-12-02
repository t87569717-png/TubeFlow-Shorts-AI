from __future__ import annotations

import subprocess
from pathlib import Path


class GraphicsDependencyError(RuntimeError):
    pass


def create_gradient_asset(output_path: str | Path, width: int = 1080, height: int = 1920, title: str = "") -> str:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise GraphicsDependencyError("Pillow is required for lightweight graphics assets.") from exc

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (width, height), (12, 18, 31))
    pixels = image.load()
    for y in range(height):
        for x in range(width):
            pixels[x, y] = (
                12 + int(35 * y / height),
                18 + int(30 * y / height),
                31 + int(55 * y / height),
            )
    draw = ImageDraw.Draw(image)
    if title:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 74)
        except OSError:
            font = ImageFont.load_default()
        box = draw.textbbox((0, 0), title, font=font)
        draw.rounded_rectangle((80, 120, width - 80, 120 + box[3] - box[1] + 80), radius=24, fill=(239, 68, 68), outline=(255, 255, 255), width=4)
        draw.text((120, 160), title, fill="white", font=font)
    image.save(output_path, quality=92)
    return str(output_path)


def create_counter_clip(output_path: str | Path, label: str = "Percentage", target: int = 100, duration: float = 3.0, width: int = 360, height: int = 640) -> str:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    escaped_label = label.replace("'", "")
    counter = f"%{{eif\\:{target*0.01}\*t\\:d}}"
    drawtext = (
        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{escaped_label}':x=(w-text_w)/2:y=220:fontsize=42:fontcolor=white,"
        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{counter}%':x=(w-text_w)/2:y=280:fontsize=72:fontcolor=yellow"
    )
    command = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x101820:s={width}x{height}:r=30:d={duration:.3f}", "-vf", drawtext, "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-t", f"{duration:.3f}", "-movflags", "+faststart", str(output_path)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        raise GraphicsDependencyError(result.stderr[-4000:] or "Counter MP4 rendering failed.")
    return str(output_path)


def create_stat_asset(output_path: str | Path, label: str, value: str, accent: str = "#EF4444") -> str:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise GraphicsDependencyError("Pillow is required for lightweight graphics assets.") from exc

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1080, 1920), (12, 18, 31))
    draw = ImageDraw.Draw(image)
    try:
        value_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 180)
        label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
    except OSError:
        value_font = ImageFont.load_default()
        label_font = ImageFont.load_default()
    draw.rounded_rectangle((90, 650, 990, 1270), radius=24, fill=(25, 32, 48), outline=(220, 224, 232), width=5)
    vbox = draw.textbbox((0, 0), value, font=value_font)
    draw.text(((1080 - (vbox[2] - vbox[0])) / 2, 760), value, fill=accent, font=value_font)
    lbox = draw.textbbox((0, 0), label, font=label_font)
    draw.text(((1080 - (lbox[2] - lbox[0])) / 2, 1080), label, fill="white", font=label_font)
    image.save(output_path, quality=92)
    return str(output_path)
