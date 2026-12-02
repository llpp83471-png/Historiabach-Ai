
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

HISTORY_FILE = OUTPUT / "history.json"
TRENDS_FILE = OUTPUT / "trends.json"


def main():
    if not HISTORY_FILE.exists():
        raise FileNotFoundError("No existe history.json")

    history = json.loads(
        HISTORY_FILE.read_text(encoding="utf-8")
    )

    results = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "status": "insufficient_data",
        "videos_with_growth": [],
        "new_videos": [],
        "message": ""
    }

    if len(history) < 2:
        results["message"] = "Se necesitan al menos dos investigaciones."
    else:
        previous = history[-2]
        current = history[-1]

        old_videos = {
            v.get("url"): v
            for v in previous.get("videos", [])
            if v.get("url")
        }

        new_videos = {
            v.get("url"): v
            for v in current.get("videos", [])
            if v.get("url")
        }

        growth = []

        previous_date = datetime.fromisoformat(previous["date"])
        current_date = datetime.fromisoformat(current["date"])

        days = (current_date - previous_date).total_seconds() / 86400

        for url, video in new_videos.items():
            old_video = old_videos.get(url)

            if old_video is None:
                results["new_videos"].append({
                    "title": video.get("title"),
                    "channel": video.get("channel"),
                    "url": url,
                    "view_count": video.get("view_count")
                })
                continue

            old_views = old_video.get("view_count")
            new_views = video.get("view_count")

            if (
                isinstance(old_views, (int, float))
                and isinstance(new_views, (int, float))
                and days > 0
            ):
                difference = new_views - old_views

                growth.append({
                    "title": video.get("title"),
                    "channel": video.get("channel"),
                    "url": url,
                    "previous_views": old_views,
                    "current_views": new_views,
                    "views_gained": difference,
                    "views_per_day": round(difference / days, 2)
                })

        growth.sort(
            key=lambda v: v["views_per_day"],
            reverse=True
        )

        results["videos_with_growth"] = growth[:10]
        results["status"] = "ok"
        results["previous_date"] = previous.get("date")
        results["current_date"] = current.get("date")
        results["days_between_snapshots"] = round(days, 3)
        results["message"] = (
            "Comparación de visualizaciones y crecimiento medio diario."
        )

    OUTPUT.mkdir(exist_ok=True)

    TRENDS_FILE.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Análisis de tendencias terminado.")
    print(f"Vídeos nuevos: {len(results['new_videos'])}")
    print(f"Vídeos comparados: {len(results['videos_with_growth'])}")


if __name__ == "__main__":
    main()
