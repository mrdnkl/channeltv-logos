import json
import os
from pathlib import Path
import time
import urllib.parse
from reportlab.graphics import renderPM
import requests
from requests.adapters import HTTPAdapter
from svglib.svglib import svg2rlg
from urllib3.util.retry import Retry

# ---------------- CONFIG ---------------- #
GITHUB_TVLOGOS_API = (
    "https://api.github.com/repos/tv-logo/tv-logos/contents/countries"
)
RAW_TVLOGOS_BASE = (
    "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries"
)
YOUR_REPO_RAW_BASE = (
    "https://raw.githubusercontent.com/mrdnkl/channeltv-logos/main"
)

ROOT = Path("v1")
COUNTRIES = ROOT / "countries"
INDEX_FILE = ROOT / "index.json"
MAPPING_FILE = ROOT / "logo-mapping.json"
SHA_CACHE_FILE = ROOT / "sha-cache.json"

# ---------------- SESSION + RETRIES ---------------- #
session = requests.Session()
retry_strategy = Retry(
    total=5,
    backoff_factor=1.5,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    raise_on_status=False,
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session.mount("https://", adapter)
session.mount("http://", adapter)

session.headers.update({
    "Accept": "application/vnd.github+json",
    "User-Agent": "mrdnkl-channeltv-logos",
})

token = os.environ.get("GITHUB_TOKEN")
if token:
  session.headers["Authorization"] = f"Bearer {token}"

# ---------------- HELPERS ---------------- #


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


def load_sha_cache() -> dict:
  if SHA_CACHE_FILE.exists():
    try:
      return json.loads(SHA_CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
      return {}
  return {}


# ---------------- MAIN FETCH ---------------- #


def fetch_tvlogos():
  COUNTRIES.mkdir(parents=True, exist_ok=True)
  old_cache = load_sha_cache()
  new_cache = {}
  index = {}
  logo_lookup = {}

  downloaded_count = 0
  skipped_count = 0

  # 1. Fetch country folders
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
    remote_files = files_resp.json()

    valid_filenames = set()

    for f in remote_files:
      if f.get("type") != "file":
        continue

      name = f["name"]
      remote_sha = f.get("sha", "")
      cache_key = f"{code}/{name}"
      dest_path = folder / name
      is_svg = name.lower().endswith(".svg")
      png_path = dest_path.with_suffix(".png") if is_svg else None

      valid_filenames.add(name)
      if png_path:
        valid_filenames.add(png_path.name)

      # Skip download if file exists locally and its Git SHA matches the cache
      already_up_to_date = (
          dest_path.exists()
          and old_cache.get(cache_key) == remote_sha
          and (not is_svg or (png_path and png_path.exists()))
      )

      if already_up_to_date:
        skipped_count += 1
      else:
        raw_url = (
            f.get("download_url")
            or f"{RAW_TVLOGOS_BASE}/{code}/{urllib.parse.quote(name)}"
        )
        img_resp = session.get(raw_url, timeout=30)
        img_resp.raise_for_status()
        dest_path.write_bytes(img_resp.content)

        if is_svg and png_path:
          convert_svg(dest_path, png_path)

        downloaded_count += 1
        time.sleep(0.1)  # Gentle pacing on actual downloads

      new_cache[cache_key] = remote_sha
      index[code].append(name)
      key = normalize(dest_path.stem)

      if is_svg and png_path:
        logo_lookup[key] = to_raw_url(png_path)
      elif name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        logo_lookup[key] = to_raw_url(dest_path)

    # 3. Remove local files that were deleted upstream in tv-logo/tv-logos
    for existing_file in folder.iterdir():
      if existing_file.is_file() and existing_file.name not in valid_filenames:
        existing_file.unlink()
        print(f"Removed deleted upstream logo: {code}/{existing_file.name}")

  # Save updated index, mapping, and SHA cache
  INDEX_FILE.write_text(json.dumps(index, indent=2), encoding="utf-8")
  MAPPING_FILE.write_text(json.dumps(logo_lookup, indent=2), encoding="utf-8")
  SHA_CACHE_FILE.write_text(json.dumps(new_cache, indent=2), encoding="utf-8")

  print(
      f"Completed! Downloaded: {downloaded_count} | Skipped (cached):"
      f" {skipped_count} | Total mapped: {len(logo_lookup)}"
  )


if __name__ == "__main__":
  fetch_tvlogos()
