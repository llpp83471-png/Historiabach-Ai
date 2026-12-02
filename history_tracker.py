import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

CURRENT_FILE = OUTPUT / "youtube_research.json"
HISTORY_FILE = OUTPUT / "history.json"

def main():
    if not CURRENT_FILE.exists():
        raise FileNotFoundError("No existe el informe de YouTube")

    current = json.loads(
        CURRENT_FILE.read_text(encoding="utf-8")
    )

    history = []

    if HISTORY_FILE.exists():
        history = json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )

    videos = current.get("videos", [])

    snapshot = {
        "date": datetime.now(timezone.utc).isoformat(),
        "video_count": len(videos),
        "videos": [
            {
                "title": video.get("title"),
                "url": video.get("url"),
                "channel": video.get("channel"),
                "view_count": video.get("view_count"),
                "upload_date": video.get("upload_date"),
                "score": video.get("score")
            }
            for video in videos
        ]
    }

    history.append(snapshot)

    HISTORY_FILE.write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Historial actualizado: {len(history)} registros")
    print(f"Vídeos guardados: {len(videos)}")

if __name__ == "__main__":
    main()

