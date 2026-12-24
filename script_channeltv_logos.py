import json
import os
from pathlib import Path
import urllib.parse
from reportlab.graphics import renderPM
import requests
from svglib.svglib import svg2rlg

GITHUB_TVLOGOS_API = (
    "https://api.github.com/repos/tv-logo/tv-logos/contents/countries"
)
RAW_TVLOGOS_BASE = (
    "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries"
)
YOUR_REPO_RAW_BASE = (
    "https://githubusercontent.com"
)

ROOT = Path("v1")
COUNTRIES = ROOT / "countries"
INDEX_FILE = ROOT / "index.json"
MAPPING_FILE = ROOT / "logo-mapping.json"

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "User-Agent": "mrdnkl-channeltv-logos",
})

# Uses GitHub Actions built-in token to avoid 403 rate limits
token = os.environ.get("GITHUB_TOKEN")
if token:
  session.headers["Authorization"] = f"Bearer {token}"


def normalize(name: str) -> str:
  return (
      name.lower()
      .replace("&", "and")
      .replace("tv", "")
      .replace("channel", "")
      .replace("-", "")
      .replace("_", "")
      .replace(" ", "")
  )


def to_raw_url(local_path: Path) -> str:
  rel = local_path.as_posix().lstrip("/")
  return f"{YOUR_REPO_RAW_BASE}/{urllib.parse.quote(rel, safe='/')}"


def convert_svg(svg_path: Path, png_path: Path):
  try:
    drawing = svg2rlg(str(svg_path))
    if drawing:
      renderPM.drawToFile(drawing, str(png_path), fmt="PNG")
  except Exception as e:
    print(f"Failed to convert {svg_path.name}: {e}")


def fetch_tvlogos():
  COUNTRIES.mkdir(parents=True, exist_ok=True)
  index = {}
  logo_lookup = {}

  # 1. Fetch the 54 country folders from api.github.com
  r = session.get(GITHUB_TVLOGOS_API, timeout=30)
  r.raise_for_status()
  countries = r.json()

  for country in countries:
    if country.get("type") != "dir":
      continue

    code = country["name"]
    folder = COUNTRIES / code
    folder.mkdir(exist_ok=True)
    index[code] = []

    # 2. List files inside each country folder
    files_resp = session.get(country["url"], timeout=30)
    files_resp.raise_for_status()

    for f in files_resp.json():
      if f.get("type") != "file":
        continue

      name = f["name"]
      # Download raw image directly from raw.githubusercontent.com
      raw_url = (
          f["download_url"]
          or f"{RAW_TVLOGOS_BASE}/{code}/{urllib.parse.quote(name)}"
      )
      dest_path = folder / name

      img_resp = session.get(raw_url, timeout=30)
      img_resp.raise_for_status()
      dest_path.write_bytes(img_resp.content)

      index[code].append(name)
      key = normalize(dest_path.stem)

      if name.lower().endswith(".svg"):
        png_path = dest_path.with_suffix(".png")
        if not png_path.exists():
          convert_svg(dest_path, png_path)
        logo_lookup[key] = to_raw_url(png_path)
      elif name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        logo_lookup[key] = to_raw_url(dest_path)

  with open(INDEX_FILE, "w", encoding="utf-8") as f:
    json.dump(index, f, indent=2)

  with open(MAPPING_FILE, "w", encoding="utf-8") as f:
    json.dump(logo_lookup, f, indent=2)

  print(
      f"Done! Saved {len(logo_lookup)} logos across {len(index)} countries."
  )


if __name__ == "__main__":
  fetch_tvlogos()
