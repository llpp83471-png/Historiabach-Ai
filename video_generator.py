
import asyncio
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

import edge_tts
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
VIDEO_DIR = OUTPUT / "videos"
ASSETS_DIR = OUTPUT / "historical_images"

INPUT_FILE = OUTPUT / "shorts_scripts.json"
VOICE = "es-ES-AlvaroNeural"
WIDTH, HEIGHT = 1080, 1920
FPS = 30


def load_scripts():
    if not INPUT_FILE.exists():
        raise FileNotFoundError("No existe output/shorts_scripts.json")

    data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    return data.get("scripts", [])


def safe_name(text):
    text = re.sub(r"[^a-zA-Z0-9_-]+", "_", text)
    return text.strip("_")[:55] or "short"


def get_font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    path = Path("/usr/share/fonts/truetype/dejavu") / name

    if path.exists():
        return ImageFont.truetype(str(path), size)

    return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def create_background(title, image_path):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)

    for y in range(HEIGHT):
        shade = int(20 + (y / HEIGHT) * 35)
        draw.line(
            (0, y, WIDTH, y),
            fill=(shade, shade + 12, shade + 35)
        )

    title_font = get_font(76, bold=True)
    small_font = get_font(38, bold=True)
    warning_font = get_font(34, bold=True)

    draw.text((75, 120), "HISTORIA AI", font=small_font, fill="white")
    draw.line((75, 195, 1005, 195), fill=(220, 180, 90), width=5)

    lines = wrap_text(draw, title.upper(), title_font, 900)
    y = 600

    for line in lines:
        draw.text((75, y), line, font=title_font, fill="white")
        y += 105

    draw.rounded_rectangle(
        (75, 1450, 1005, 1570),
        radius=25,
        fill=(130, 35, 35)
    )

    draw.text(
        (115, 1485),
        "BORRADOR - REVISAR HECHOS",
        font=warning_font,
        fill="white"
    )

    image.save(image_path)


def get_audio_duration(audio_path):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


def timestamp(seconds):
    milliseconds = int(seconds * 1000)
    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds_part = (milliseconds % 60000) // 1000
    millis = milliseconds % 1000

    return (
        f"{hours:02}:{minutes:02}:"
        f"{seconds_part:02},{millis:03}"
    )


def create_subtitles(sections, duration, subtitle_path):
    total_chars = sum(len(section) for section in sections) or 1
    current_time = 0
    entries = []

    for index, section in enumerate(sections, start=1):
        segment_duration = duration * len(section) / total_chars
        end_time = min(duration, current_time + segment_duration)

        entries.append(
            f"{index}\n"
            f"{timestamp(current_time)} --> {timestamp(end_time)}\n"
            f"{section}\n"
        )

        current_time = end_time

    subtitle_path.write_text(
        "\n".join(entries),
        encoding="utf-8"
    )


async def create_voice(text, audio_path):
    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate="+10%",
        pitch="+2Hz"
    )

    await communicate.save(str(audio_path))


def find_images(topic, index):
    images = sorted(
        ASSETS_DIR.glob(f"{index:02d}_*.jpg")
    )

    if not images:
        images = sorted(ASSETS_DIR.glob(f"{index:02d}_*.png"))

    return images[:3]


def create_video(image_paths, fallback_path, audio_path,
                 subtitle_path, video_path):

    duration = get_audio_duration(audio_path)

    if not image_paths:
        image_paths = [fallback_path]

    segment_duration = duration / len(image_paths)

    inputs = []
    filters = []

    for index, image_path in enumerate(image_paths):
        inputs.extend([
            "-loop", "1",
            "-framerate", str(FPS),
            "-t", str(segment_duration),
            "-i", str(image_path)
        ])

        input_number = index

        filters.append(
            f"[{input_number}:v]"
            f"scale={WIDTH}:{HEIGHT}:"
            "force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},"
            "setsar=1,"
            f"zoompan=z='min(zoom+0.0008,1.12)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={max(1, int(segment_duration * FPS))}:"
            f"s={WIDTH}x{HEIGHT}:fps={FPS},"
            f"trim=duration={segment_duration},"
            f"setpts=PTS-STARTPTS"
            f"[v{index}]"
        )

    concat_inputs = "".join(
        f"[v{index}]"
        for index in range(len(image_paths))
    )

    filters.append(
        f"{concat_inputs}concat=n={len(image_paths)}:v=1:a=0[base]"
    )

    subtitle_path_filter = (
        str(subtitle_path)
        .replace("\\", "/")
        .replace(":", "\\:")
        .replace("'", "\\'")
    )

    filters.append(
        "[base]subtitles=filename='"
        + subtitle_path_filter
        + "':force_style='FontName=DejaVu Sans,"
        "FontSize=18,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=3,"
        "Bold=1,Alignment=2,MarginV=220'[outv]"
    )

    command = [
        "ffmpeg", "-y",
        *inputs,
        "-i", str(audio_path),
        "-filter_complex", ";".join(filters),
        "-map", "[outv]",
        "-map", f"{len(image_paths)}:a",
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "44100",
        "-movflags", "+faststart",
        "-shortest",
        str(video_path)
    ]

    subprocess.run(
        command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE
    )


async def main():
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    scripts = load_scripts()

    if not scripts:
        raise ValueError("No hay guiones de Shorts para procesar.")

    results = []

    for index, item in enumerate(scripts[:3], start=1):
        title = item.get("title", f"Short {index}")

        sections = [
            section.get("text", "").strip()
            for section in item.get("script", [])
            if section.get("text", "").strip()
        ]

        if not sections:
            print(f"Se omite {title}: no tiene texto.")
            continue

        name = f"{index:02}_{safe_name(title)}"

        audio_path = VIDEO_DIR / f"{name}.mp3"
        fallback_path = VIDEO_DIR / f"{name}.png"
        subtitle_path = VIDEO_DIR / f"{name}.srt"
        video_path = VIDEO_DIR / f"{name}.mp4"

        narration = " ".join(sections)

        print(f"Generando voz: {title}")
        await create_voice(narration, audio_path)

        duration = get_audio_duration(audio_path)

        create_background(title, fallback_path)
        create_subtitles(sections, duration, subtitle_path)

        images = find_images(title, index)

        print(f"Imágenes encontradas: {len(images)}")
        print(f"Montando vídeo: {title}")

        create_video(
            images,
            fallback_path,
            audio_path,
            subtitle_path,
            video_path
        )

        results.append({
            "title": title,
            "video": str(video_path.relative_to(ROOT)),
            "audio": str(audio_path.relative_to(ROOT)),
            "images_used": [str(path.relative_to(ROOT)) for path in images],
            "duration_seconds": round(duration, 2),
            "voice": VOICE,
            "status": "Pendiente de revisión humana",
            "warning": "Verificar hechos y licencias antes de publicar."
        })

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_videos": len(results),
        "videos": results
    }

    (OUTPUT / "generated_videos.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Proceso terminado. Vídeos creados: {len(results)}")


if __name__ == "__main__":
    asyncio.run(main())
