

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
ASSETS_DIR = OUTPUT / "historical_images"
INPUT_FILE = OUTPUT / "shorts_scripts.json"
REPORT_FILE = OUTPUT / "visual_assets.json"

USER_AGENT = "HistoriaAI/1.0 (educational project)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"


def safe_name(text):
    text = re.sub(r"[^a-zA-Z0-9_-]+", "_", text)
    return text.strip("_")[:55] or "imagen"


def request_json(params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{COMMONS_API}?{query}",
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def search_images(topic, limit=3):
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"{topic} historical",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 1080,
        "format": "json"
    }

    data = request_json(params)
    pages = data.get("query", {}).get("pages", {})

    results = []

    for page in pages.values():
        image_info = page.get("imageinfo", [])

        if not image_info:
            continue

        info = image_info[0]
        metadata = info.get("extmetadata", {})

        results.append({
            "title": page.get("title", ""),
            "url": info.get("thumburl") or info.get("url"),
            "description_url": info.get("descriptionurl"),
            "artist": metadata.get("Artist", {}).get("value", ""),
            "license": metadata.get("LicenseShortName", {}).get("value", ""),
            "license_url": metadata.get("LicenseUrl", {}).get("value", ""),
            "credit": metadata.get("Credit", {}).get("value", "")
        })

    return results


def download_image(url, destination):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=45) as response:
        content_type = response.headers.get("Content-Type", "")

        if not content_type.startswith("image/"):
            raise ValueError("El recurso descargado no es una imagen.")

        data = response.read()

    if len(data) < 1000:
        raise ValueError("La imagen descargada es demasiado pequeña.")

    destination.write_bytes(data)


def main():
    OUTPUT.mkdir(exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_FILE.exists():
        raise FileNotFoundError("No existe output/shorts_scripts.json")

    data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    scripts = data.get("scripts", [])

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Wikimedia Commons",
        "images": [],
        "note": (
            "Las imágenes y sus licencias deben revisarse "
            "antes de utilizarlas en vídeos publicados."
        )
    }

    for index, script in enumerate(scripts[:3], start=1):
        topic = script.get("topic") or script.get("title") or f"tema_{index}"

        print(f"Buscando imágenes para: {topic}")

        try:
            images = search_images(topic, limit=3)
        except Exception as error:
            print(f"Error de búsqueda: {error}")
            images = []

        for image_index, item in enumerate(images, start=1):
            filename = (
                f"{index:02}_{safe_name(topic)}_"
                f"{image_index}.jpg"
            )
            destination = ASSETS_DIR / filename

            try:
                download_image(item["url"], destination)

                report["images"].append({
                    "topic": topic,
                    "file": str(destination.relative_to(ROOT)),
                    "commons_title": item["title"],
                    "description_url": item["description_url"],
                    "artist": item["artist"],
                    "license": item["license"],
                    "license_url": item["license_url"],
                    "credit": item["credit"],
                    "status": "Pendiente de revisión humana"
                })

                print(f"Imagen descargada: {filename}")

            except Exception as error:
                print(f"No se pudo descargar {filename}: {error}")

            time.sleep(1)

    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Proceso terminado. Imágenes guardadas: {len(report['images'])}")


if __name__ == "__main__":
    main()
