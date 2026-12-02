import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"

def load_json(filename):
    path = OUTPUT / filename
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    research = load_json("youtube_research.json")
    discovery = load_json("discovered_topics.json")

    videos = research.get("top_10", [])
    topics = discovery.get("discovered_topics", [])

    lines = [
        "# INFORME SEMANAL - HISTORIA AI",
        "",
        f"**Generado:** {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "",
        "---",
        "",
        "## 1. Los 10 vídeos destacados",
        ""
    ]

    if videos:
        for i, video in enumerate(videos, 1):
            lines.extend([
                f"### {i}. {video.get('title', 'Sin título')}",
                f"- **Canal:** {video.get('channel') or 'No disponible'}",
                f"- **Visualizaciones:** {video.get('view_count') or 'No disponibles'}",
                f"- **Fecha:** {video.get('upload_date') or 'No disponible'}",
                f"- **Puntuación:** {video.get('score', 'No disponible')}",
                f"- **Enlace:** {video.get('url') or 'No disponible'}",
                ""
            ])
    else:
        lines.append("No se han encontrado vídeos.")

    lines.extend([
        "---",
        "",
        "## 2. Temas históricos detectados",
        ""
    ])

    if topics:
        for topic in topics:
            lines.extend([
                f"### {topic.get('topic', 'Sin nombre')}",
                f"- **Menciones:** {topic.get('mentions', 0)}",
                "- **Vídeos relacionados:**"
            ])

            for title in topic.get("example_videos", []):
                lines.append(f"  - {title}")

            lines.append("")
    else:
        lines.append("No se han detectado temas.")

    lines.extend([
        "---",
        "",
        "## 3. Resumen de la investigación",
        "",
        f"- Vídeos encontrados: {research.get('video_count', 0)}",
        f"- Vídeos analizados: {discovery.get('videos_analyzed', 0)}",
        f"- Temas candidatos: {len(topics)}",
        "",
        "*Informe generado automáticamente por Historia AI. "
        "Los temas detectados son candidatos, no tendencias verificadas.*"
    ])

    report_path = OUTPUT / "informe_semanal.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"Informe creado: {report_path}")

if __name__ == "__main__":
    main()
