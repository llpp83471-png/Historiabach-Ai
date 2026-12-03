

import asyncio
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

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


def find_images(topic, index):
    prefix = f"{index:02d}_"
    images = []

    for extension in ("jpg", "jpeg", "png", "webp"):
        images.extend(ASSETS_DIR.glob(prefix + "*." + extension))

    return sorted(images)[:3]


def prepare_image(source, destination, first_scene=False):
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image = ImageOps.fit(
            image,
            (WIDTH, HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5)
        )

    image = ImageEnhance.Color(image).enhance(0.82)
    image = ImageEnhance.Contrast(image).enhance(1.08)

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 75))
    image = Image.alpha_composite(image.convert("RGBA"), overlay)

    shade = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(shade)

    for y in range(HEIGHT):
        distance = min(y, HEIGHT - y)
        alpha = int(65 * (1 - min(distance / 650, 1)))
        draw.line((0, y, WIDTH, y), fill=(0, 0, 0, alpha))

    image = Image.alpha_composite(image, shade)

    if first_scene:
        draw = ImageDraw.Draw(image)
        font = get_font(32, bold=True)

        draw.text(
            (75, 110),
            "HISTORIA AI",
            font=font,
            fill=(218, 180, 105, 255)
        )

        draw.line(
            (75, 165, 310, 165),
            fill=(218, 180, 105, 220),
            width=3
        )

    image.convert("RGB").save(destination, quality=94)


def create_fallback(title, destination):
    image = Image.new("RGB", (WIDTH, HEIGHT), (18, 19, 23))
    draw = ImageDraw.Draw(image)

    for y in range(HEIGHT):
        shade = int(15 + 20 * y / HEIGHT)
        draw.line(
            (0, y, WIDTH, y),
            fill=(shade, shade, shade + 5)
        )

    small_font = get_font(34, bold=True)
    title_font = get_font(72, bold=True)

    draw.text(
        (75, 120),
        "HISTORIA AI",
        font=small_font,
        fill=(218, 180, 105)
    )

    draw.line(
        (75, 185, 350, 185),
        fill=(218, 180, 105),
        width=3
    )

    words = title.upper().split()
    lines = []
    current = ""

    for word in words:
        candidate = (current + " " + word).strip()

        if draw.textbbox((0, 0), candidate, font=title_font)[2] < 900:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    y = 750

    for line in lines:
        draw.text(
            (75, y),
            line,
            font=title_font,
            fill="white"
        )
        y += 100

    image.save(destination)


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


def wrap_subtitle(text, max_chars=32):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = (current + " " + word).strip()

        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return "\n".join(lines)


def create_subtitles(sections, duration, subtitle_path):
    total_chars = sum(len(section) for section in sections) or 1
    current_time = 0.0
    entries = []

    for index, section in enumerate(sections, start=1):
        segment_duration = duration * len(section) / total_chars
        end_time = min(duration, current_time + segment_duration)

        entries.append(
            f"{index}\n"
            f"{timestamp(current_time)} --> {timestamp(end_time)}\n"
            f"{wrap_subtitle(section)}\n"
        )

        current_time = end_time

    subtitle_path.write_text(
        "\n".join(entries),
        encoding="utf-8"
    )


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


async def create_voice(text, audio_path):
    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate="+5%",
        pitch="+2Hz"
    )

    await communicate.save(str(audio_path))


def escape_filter_path(path):
    return (
        str(path.resolve())
        .replace("\\", "/")
        .replace(":", r"\:")
        .replace("'", r"\'")
    )


def create_video(image_paths, fallback_path, audio_path,
                 subtitle_path, video_path):

    duration = get_audio_duration(audio_path)

    if not image_paths:
        image_paths = [fallback_path]

    prepared_images = []

    for index, source in enumerate(image_paths):
        prepared = VIDEO_DIR / f"{video_path.stem}_escena_{index + 1}.jpg"

        if source != fallback_path:
            prepare_image(
                source,
                prepared,
                first_scene=(index == 0)
            )
        else:
            prepare_image(
                source,
                prepared,
                first_scene=True
            )

        prepared_images.append(prepared)

    scene_duration = duration / len(prepared_images)

    command = ["ffmpeg", "-y"]

    for image in prepared_images:
        command.extend([
            "-loop", "1",
            "-framerate", str(FPS),
            "-t", f"{scene_duration:.3f}",
            "-i", str(image)
        ])

    command.extend(["-i", str(audio_path)])

    filters = []

    for index in range(len(prepared_images)):
        filters.append(
            f"[{index}:v]"
            f"zoompan="
            f"z='min(zoom+0.00025,1.08)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d=1:"
            f"s={WIDTH}x{HEIGHT}:fps={FPS},"
            f"trim=duration={scene_duration:.3f},"
            f"setpts=PTS-STARTPTS"
            f"[v{index}]"
        )

    joined = "".join(
        f"[v{index}]"
        for index in range(len(prepared_images))
    )

    filters.append(
        f"{joined}"
        f"concat=n={len(prepared_images)}:v=1:a=0[base]"
    )

    subtitle_filter = escape_filter_path(subtitle_path)

    filters.append(
        f"[base]subtitles=filename='{subtitle_filter}':"
        "force_style='FontName=DejaVu Sans,"
        "FontSize=22,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00101010,Outline=4,"
        "Shadow=1,Bold=1,Alignment=2,"
        "MarginL=85,MarginR=85,MarginV=260,"
        "WrapStyle=2'[outv]"
    )

    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[outv]",
        "-map", f"{len(prepared_images)}:a",
        "-t", f"{duration:.3f}",
        "-r", str(FPS),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-movflags", "+faststart",
        "-shortest",
        str(video_path)
    ])

    subprocess.run(
        command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE
    )

    return prepared_images


async def main():
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    scripts = load_scripts()

    if not scripts:
        raise ValueError("No hay guiones de Shorts para procesar.")

    results = []

    for index, item in enumerate(scripts[:3], start=1):
        title = item.get("title", f"Short {index}")

        script_sections = item.get("script", [])

        if isinstance(script_sections, list):
            sections = [
                section.get("text", "").strip()
                for section in script_sections
                if isinstance(section, dict)
                and section.get("text", "").strip()
            ]
        elif isinstance(script_sections, str):
            sections = [script_sections.strip()] if script_sections.strip() else []
        else:
            sections = []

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

        create_fallback(title, fallback_path)
        create_subtitles(sections, duration, subtitle_path)

        topic = item.get("topic", title)
        images = find_images(topic, index)

        print(f"Imágenes encontradas: {len(images)}")
        print(f"Montando vídeo: {title}")

        prepared = create_video(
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
            "warning": "Verificar hechos, imágenes y licencias antes de publicar."
        })

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_videos": len(results),
        "videos": results,
        "status": "Pendiente de revisión humana"
    }

    (OUTPUT / "generated_videos.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Proceso terminado. Vídeos creados: {len(results)}")


if __name__ == "__main__":
    asyncio.run(main())
