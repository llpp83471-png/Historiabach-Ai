#!/usr/bin/env python3

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

QUERIES = [
    "historia de España explicada",
    "historia universal documental",
    "historia antigua curiosidades",
    "historia contemporánea acontecimientos",
    "historia para bachillerato",
]

def search_youtube(query):
    command = [
        "yt-dlp",
        "--dump-single-json",
        "--flat-playlist",
        "--no-warnings",
        "--playlist-end", "10",
        f"ytsearch10:{query}",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )

        data = json.loads(result.stdout)
        videos = []

        for item in data.get("entries", []):
            if not item:
                continue

            video_id = item.get("id")

            videos.append({
                "title": item.get("title"),
                "channel": item.get("channel") or item.get("uploader"),
                "url": f"https://www.youtube.com/watch?v={video_id}" if video_id else None,
                "upload_date": item.get("upload_date"),
                "view_count": item.get("view_count"),
                "duration_seconds": item.get("duration"),
                "search_query": query,
            })

        return videos, None

    except Exception as error:
        return [], str(error)


def main():
    OUTPUT.mkdir(exist_ok=True)

    all_videos = []
    errors = []

    for query in QUERIES:
        print(f"Buscando: {query}")
        videos, error = search_youtube(query)
        all_videos.extend(videos)

        if error:
            errors.append({"query": query, "error": error})

    unique = {}

    for video in all_videos:
        key = video.get("url") or video.get("title")
        if key:
            unique[key] = video

    videos = list(unique.values())

    # Priorizar vídeos con muchas visitas y publicados recientemente.
    today = datetime.now(timezone.utc).date()

    for video in videos:
        views = video.get("view_count") or 0
        date = video.get("upload_date")

        try:
            published = datetime.strptime(date, "%Y%m%d").date()
            days_old = max((today - published).days, 0)
        except (ValueError, TypeError):
            days_old = 3650

        recency_score = 1 / (1 + days_old / 30)
        popularity_score = min(views / 100000, 1)

        video["score"] = round(
            recency_score * 60 + popularity_score * 40, 2
        )

    videos.sort(key=lambda item: item["score"], reverse=True)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "ok" if videos else "sin_resultados",
        "method": "yt-dlp, búsqueda pública sin API key",
        "video_count": len(videos),
        "top_10": videos[:10],
        "videos": videos,
        "errors": errors,
        "note": "Puntuación orientativa: 60% actualidad y 40% visualizaciones. No es un ranking oficial de YouTube."
    }

    output_file = OUTPUT / "youtube_research.json"
    output_file.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Informe creado: {output_file}")
    print(f"Vídeos encontrados: {len(videos)}")
    print("Top 10 seleccionados correctamente.")


if __name__ == "__main__":
    main()
