#!/usr/bin/env python3
"""Investigación inicial de vídeos de Historia en YouTube."""

import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTPUT = ROOT / "output"

def main():
    DATA.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)

    topics_file = DATA / "topics.json"

    if not topics_file.exists():
        topics_file = ROOT / "topics.json"

    topics = json.loads(topics_file.read_text(encoding="utf-8"))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "pendiente_de_conectar_youtube_api",
        "topics": []
    }

    for topic in topics:
        report["topics"].append({
            "title": topic["title"],
            "area": topic["area"],
            "period": topic["period"],
            "research_status": "pendiente",
            "note": "Todavía no se han consultado datos reales de YouTube."
        })

    output_file = OUTPUT / "youtube_research.json"
    output_file.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Informe creado: {output_file}")

if __name__ == "__main__":
    main()
    
    # Historia AI - fase 2
