
import json
import re
import time
import html
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
ASSETS_DIR = OUTPUT / "historical_images"
INPUT_FILE = OUTPUT / "shorts_scripts.json"
REPORT_FILE = OUTPUT / "visual_assets.json"

USER_AGENT = "HistoriaAI/2.0 (educational history project)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"


def safe_name(text):
    text = re.sub(r"[^a-zA-Z0-9_-]+", "_", text)
    return text.strip("_")[:55] or "imagen"


def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def request_json(params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{COMMONS_API}?{query}",
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def search_images(topic, limit=8):
    searches = [
        f'"{topic}" historical',
        f'"{topic}" history photograph',
        f'"{topic}" historical painting'
    ]

    results = []
    seen = set()

    for search in searches:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": search,
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 1600,
            "format": "json"
        }

        data = request_json(params)
        pages = data.get("query", {}).get("pages", {})

        for page in pages.values():
            info_list = page.get("imageinfo", [])

            if not info_list:
                continue

            info = info_list[0]
            metadata = info.get("extmetadata", {})
            url = info.get("thumburl") or info.get("url")

            if not url or url in seen:
                continue

            seen.add(url)

            width = info.get("thumbwidth", info.get("width", 0))
            height = info.get("thumbheight", info.get("height", 0))

            if width and height and width < 500:
                continue

            results.append({
                "title": page.get("title", ""),
                "url": url,
                "description_url": info.get("descriptionurl"),
                "artist": clean_text(
                    metadata.get("Artist", {}).get("value", "")
                ),
                "license": clean_text(
                    metadata.get("LicenseShortName", {}).get("value", "")
                ),
                "license_url": metadata.get(
                    "LicenseUrl", {}
                ).get("value", ""),
                "credit": clean_text(
                    metadata.get("Credit", {}).get("value", "")
                ),
                "width": width,
                "height": height
            })

        if len(results) >= 3:
            break

        time.sleep(0.5)

    return results[:3]


def download_image(url, destination):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT}
    )

    with urllib.request.urlopen(request, timeout=45) as response:
        content_type = response.headers.get("Content-Type", "")

        if not content_type.startswith("image/"):
            raise ValueError("El recurso no es una imagen.")

        data = response.read()

    if len(data) < 5000:
        raise ValueError("Imagen de calidad insuficiente.")

    destination.write_bytes(data)


def main():
    OUTPUT.mkdir(exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "No existe output/shorts_scripts.json"
        )

    data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    scripts = data.get("scripts", [])

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Wikimedia Commons",
        "images": [],
        "note": (
            "Revisar correspondencia histórica, atribución y licencia "
            "antes de publicar."
        )
    }

    for index, script in enumerate(scripts[:3], start=1):
        topic = script.get("topic") or script.get("title") or f"tema_{index}"

        print(f"Buscando imágenes de calidad para: {topic}")

        try:
            images = search_images(topic)
        except Exception as error:
            print(f"Error buscando imágenes: {error}")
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
                    "width": item["width"],
                    "height": item["height"],
                    "status": "Pendiente de revisión humana"
                })

                print(f"Imagen guardada: {filename}")

            except Exception as error:
                print(f"Imagen descartada: {error}")

            time.sleep(0.5)

    REPORT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(
        f"Proceso terminado. "
        f"Imágenes descargadas: {len(report['images'])}"
    )


if __name__ == "__main__":
    main()
