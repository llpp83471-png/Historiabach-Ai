

import json
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

PLAN_FILE = OUTPUT / "content_plan.json"
RESEARCH_FILE = OUTPUT / "youtube_research.json"

SHORTS_FILE = OUTPUT / "shorts_scripts.json"
LONG_FILE = OUTPUT / "long_video_scripts.json"


def load_json(path):
    if not path.exists():
        return {}

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print(f"Aviso: no se pudo leer {path.name}")
        return {}


def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def build_short(topic):
    title = f"El dato que pocos conocen sobre {topic}"

    hook = (
        f"Hay un episodio de la historia de {topic} "
        "que merece mucho más reconocimiento."
    )

    script = [
        {
            "time": "0-5 s",
            "section": "Gancho",
            "text": hook
        },
        {
            "time": "5-15 s",
            "section": "Contexto",
            "text": (
                f"Para entender {topic}, primero hay que conocer "
                "el contexto histórico y sus protagonistas."
            )
        },
        {
            "time": "15-40 s",
            "section": "Historia",
            "text": (
                f"Lo más importante de {topic} fueron sus "
                "acontecimientos principales y las decisiones "
                "que cambiaron su desarrollo."
            )
        },
        {
            "time": "40-55 s",
            "section": "Consecuencia",
            "text": (
                "Sus consecuencias dejaron una huella que "
                "ayuda a comprender mejor la historia."
            )
        },
        {
            "time": "55-60 s",
            "section": "Cierre",
            "text": (
                "¿Conocías este episodio? "
                "Déjanos tu opinión en los comentarios."
            )
        }
    ]

    return {
        "topic": topic,
        "format": "YouTube Short",
        "duration_seconds": 60,
        "title": title,
        "description": (
            f"Descubre más sobre {topic} en este vídeo de historia. "
            "#Historia #HistoriaUniversal #Shorts"
        ),
        "script": script,
        "visual_ideas": [
            "Mapa histórico relacionado con el tema.",
            "Retratos o ilustraciones de los protagonistas.",
            "Imágenes de documentos y lugares históricos.",
            "Subtítulos grandes y fáciles de leer."
        ],
        "thumbnail_idea": (
            f"Imagen histórica relacionada con {topic} "
            "y un texto breve que despierte curiosidad."
        ),
        "verification": [
            "Comprobar fechas y protagonistas.",
            "Contrastar los acontecimientos con fuentes fiables.",
            "Verificar que las imágenes puedan utilizarse legalmente.",
            "Revisar el guion antes de grabar."
        ],
        "status": "Pendiente de revisión humana"
    }


def build_long_video(topic):
    return {
        "topic": topic,
        "format": "Vídeo largo de YouTube",
        "recommended_duration_minutes": 8,
        "title": f"La historia de {topic}: contexto y consecuencias",
        "sections": [
            "Introducción y gancho",
            "Contexto histórico",
            "Protagonistas",
            "Desarrollo cronológico",
            "Consecuencias",
            "Conclusión"
        ],
        "status": "Pendiente de desarrollo y revisión humana"
    }


def main():
    OUTPUT.mkdir(exist_ok=True)

    plan = load_json(PLAN_FILE)
    research = load_json(RESEARCH_FILE)

    topics = []

    for idea in plan.get("ideas", []):
        topic = clean_text(idea.get("topic"))

        if topic and topic.lower() not in [
            item.lower() for item in topics
        ]:
            topics.append(topic)

    if not topics:
        for video in research.get("top_10", []):
            topic = clean_text(
                video.get("title") or video.get("topic")
            )

            if topic and topic.lower() not in [
                item.lower() for item in topics
            ]:
                topics.append(topic)

    shorts = [build_short(topic) for topic in topics]
    long_videos = [build_long_video(topic) for topic in topics[:3]]

    SHORTS_FILE.write_text(
        json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_scripts": len(shorts),
            "scripts": shorts,
            "note": (
                "Los guiones son borradores estructurales. "
                "No contienen investigación histórica verificada."
            )
        }, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    LONG_FILE.write_text(
        json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_scripts": len(long_videos),
            "scripts": long_videos
        }, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Generador de guiones ejecutado correctamente.")
    print(f"Shorts creados: {len(shorts)}")
    print(f"Vídeos largos preparados: {len(long_videos)}")


if __name__ == "__main__":
    main()
