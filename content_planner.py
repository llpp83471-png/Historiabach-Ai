

import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

TOPIC_TRENDS_FILE = OUTPUT / "topic_trends.json"
DISCOVERED_FILE = OUTPUT / "discovered_topics.json"
RESEARCH_FILE = OUTPUT / "youtube_research.json"

PLAN_JSON = OUTPUT / "content_plan.json"
PLAN_MD = OUTPUT / "content_plan.md"


def load_json(path):
    if not path.exists():
        return {}

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"Aviso: no se pudo leer {path.name}")
        return {}


def get_topics():
    trends = load_json(TOPIC_TRENDS_FILE)
    discovered = load_json(DISCOVERED_FILE)

    candidates = {}

    for topic in trends.get("trending_topics", []):
        name = topic.get("topic", "").strip()

        if name:
            candidates[name.lower()] = {
                "topic": name,
                "source": "crecimiento_detectado",
                "average_views_per_day": topic.get(
                    "average_views_per_day", 0
                ),
                "videos_found": topic.get("videos_found", 0),
                "examples": topic.get("videos", [])
            }

    for topic in discovered.get("discovered_topics", []):
        name = topic.get("topic", "").strip()

        if name and name.lower() not in candidates:
            candidates[name.lower()] = {
                "topic": name,
                "source": "palabra_repetida",
                "average_views_per_day": 0,
                "videos_found": 0,
                "examples": topic.get("example_videos", [])
            }

    return list(candidates.values())


def create_idea(topic_data):
    topic = topic_data["topic"]
    source = topic_data["source"]

    title = f"La historia de {topic}: lo que ocurrió realmente"

    hook = (
        f"¿Cuánto sabes sobre {topic}? "
        "Hay acontecimientos y detalles históricos que merece la pena descubrir."
    )

    structure = [
        {
            "part": "Introducción",
            "content": f"Presentación de {topic} y su importancia histórica."
        },
        {
            "part": "Contexto",
            "content": "Explicar la época, los protagonistas y la situación previa."
        },
        {
            "part": "Desarrollo",
            "content": "Narrar los acontecimientos principales en orden cronológico."
        },
        {
            "part": "Consecuencias",
            "content": "Analizar los cambios y las consecuencias históricas."
        },
        {
            "part": "Conclusión",
            "content": "Resumir su importancia y plantear una reflexión final."
        }
    ]

    shorts = [
        f"¿Qué ocurrió con {topic}?",
        f"Un dato histórico sobre {topic}",
        f"El momento clave de {topic}"
    ]

    return {
        "topic": topic,
        "priority_source": source,
        "average_views_per_day": topic_data.get(
            "average_views_per_day", 0
        ),
        "videos_found": topic_data.get("videos_found", 0),
        "suggested_title": title,
        "opening_hook": hook,
        "recommended_duration_minutes": 8,
        "structure": structure,
        "shorts_ideas": shorts,
        "research_checklist": [
            "Contrastar los acontecimientos con fuentes fiables.",
            "Comprobar fechas, nombres y cifras.",
            "Distinguir hechos documentados de interpretaciones.",
            "Revisar derechos de imágenes, vídeos y música.",
            "Verificar el guion antes de producir el vídeo."
        ],
        "status": "Pendiente de revisión humana"
    }


def create_markdown(ideas):
    lines = [
        "# PLAN DE CONTENIDOS - HISTORIA AI",
        "",
        f"Generado: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"Propuestas encontradas: {len(ideas)}",
        "",
        "Este documento contiene ideas automáticas que deben "
        "investigarse y revisarse antes de publicar.",
        ""
    ]

    for index, idea in enumerate(ideas, start=1):
        lines.extend([
            "---",
            "",
            f"## {index}. {idea['topic'].title()}",
            "",
            f"**Título sugerido:** {idea['suggested_title']}",
            "",
            f"**Gancho inicial:** {idea['opening_hook']}",
            "",
            f"**Duración recomendada:** "
            f"{idea['recommended_duration_minutes']} minutos",
            "",
            "**Estructura del vídeo:**",
            ""
        ])

        for step in idea["structure"]:
            lines.append(
                f"- **{step['part']}:** {step['content']}"
            )

        lines.extend([
            "",
            "**Ideas para Shorts:**",
            ""
        ])

        for short in idea["shorts_ideas"]:
            lines.append(f"- {short}")

        lines.extend([
            "",
            "**Comprobaciones antes de publicar:**",
            ""
        ])

        for item in idea["research_checklist"]:
            lines.append(f"- [ ] {item}")

        lines.extend([
            "",
            f"**Estado:** {idea['status']}",
            ""
        ])

    return "\n".join(lines)


def main():
    OUTPUT.mkdir(exist_ok=True)

    topics = get_topics()

    ideas = [
        create_idea(topic)
        for topic in topics
    ]

    ideas.sort(
        key=lambda item: (
            item["average_views_per_day"],
            item["videos_found"]
        ),
        reverse=True
    )

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_ideas": len(ideas),
        "ideas": ideas,
        "note": (
            "Propuestas automáticas. Los títulos, ganchos y estructuras "
            "son borradores y requieren revisión humana."
        )
    }

    PLAN_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    PLAN_MD.write_text(
        create_markdown(ideas),
        encoding="utf-8"
    )

    print("Plan de contenidos generado correctamente.")
    print(f"Propuestas creadas: {len(ideas)}")
    print(f"Archivo JSON: {PLAN_JSON}")
    print(f"Archivo Markdown: {PLAN_MD}")


if __name__ == "__main__":
    main()
