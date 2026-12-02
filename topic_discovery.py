
import json
import re
from collections import Counter
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "output" / "youtube_research.json"
OUTPUT = ROOT / "output" / "discovered_topics.json"

STOPWORDS = {
    "historia", "documental", "explicada", "explicado",
    "para", "con", "del", "las", "los", "una", "uno",
    "que", "por", "como", "desde", "sobre", "parte",
    "youtube", "video", "vídeo"
}

def extract_keywords(title):
    words = re.findall(r"[a-záéíóúñü]{4,}", title.lower())
    return [
        word for word in words
        if word not in STOPWORDS
    ]

def main():
    if not INPUT.exists():
        raise FileNotFoundError("No se encuentra youtube_research.json")

    report = json.loads(INPUT.read_text(encoding="utf-8"))
    videos = report.get("videos", [])

    counts = Counter()

    for video in videos:
        title = video.get("title") or ""
        counts.update(set(extract_keywords(title)))

    topics = []

    for word, count in counts.most_common(30):
        if count < 2:
            continue

        matching_videos = [
            video.get("title")
            for video in videos
            if word in (video.get("title") or "").lower()
        ]

        topics.append({
            "topic": word,
            "mentions": count,
            "example_videos": matching_videos[:5]
        })

    OUTPUT.parent.mkdir(exist_ok=True)

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "videos_analyzed": len(videos),
        "discovered_topics": topics,
        "note": (
            "Temas candidatos extraídos de palabras repetidas en títulos. "
            "No representan tendencias verificadas."
        )
    }

    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Vídeos analizados: {len(videos)}")
    print(f"Temas candidatos encontrados: {len(topics)}")

if __name__ == "__main__":
    main()
