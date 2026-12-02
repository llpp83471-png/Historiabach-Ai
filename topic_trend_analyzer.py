
import json
import re
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

DISCOVERED_FILE = OUTPUT / "discovered_topics.json"
TRENDS_FILE = OUTPUT / "trends.json"
RESULT_FILE = OUTPUT / "topic_trends.json"


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo: {path.name}")

    return json.loads(path.read_text(encoding="utf-8"))


def extract_terms(data):
    terms = set()

    def explore(obj, key=""):
        if isinstance(obj, dict):
            for k, value in obj.items():
                explore(value, k.lower())

        elif isinstance(obj, list):
            for item in obj:
                explore(item, key)

        elif isinstance(obj, str):
            if key in ("topic", "word", "keyword", "term", "name"):
                term = obj.strip().lower()
                if len(term) >= 4:
                    terms.add(term)

    explore(data)
    return terms


def main():
    discovered = load_json(DISCOVERED_FILE)
    trends = load_json(TRENDS_FILE)

    terms = extract_terms(discovered)

    videos = trends.get("videos_with_growth", [])

    results = []

    for term in terms:
        matches = []

        for video in videos:
            title = video.get("title", "").lower()

            if re.search(r"\b" + re.escape(term) + r"\b", title):
                matches.append(video)

        if not matches:
            continue

        daily_growth = [
            video.get("views_per_day", 0)
            for video in matches
            if isinstance(video.get("views_per_day"), (int, float))
        ]

        if not daily_growth:
            continue

        results.append({
            "topic": term,
            "videos_found": len(matches),
            "average_views_per_day": round(
                sum(daily_growth) / len(daily_growth), 2
            ),
            "videos": [
                {
                    "title": video.get("title"),
                    "channel": video.get("channel"),
                    "views_per_day": video.get("views_per_day"),
                    "url": video.get("url")
                }
                for video in matches
            ]
        })

    results.sort(
        key=lambda item: item["average_views_per_day"],
        reverse=True
    )

    output = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "topics_analyzed": len(terms),
        "trending_topics": results,
        "message": "Temas ordenados por crecimiento medio diario de visitas."
    }

    OUTPUT.mkdir(exist_ok=True)

    RESULT_FILE.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Análisis de tendencias por temas terminado.")
    print(f"Temas analizados: {len(terms)}")
    print(f"Temas con crecimiento: {len(results)}")


if __name__ == "__main__":
    main()
