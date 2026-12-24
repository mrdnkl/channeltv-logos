import io
import json
from pathlib import Path
import re
import time
import urllib.parse
import zipfile
from bs4 import BeautifulSoup
from reportlab.graphics import renderPM
import requests
from svglib.svglib import svg2rlg

# ---------------- CONFIG ---------------- #
TVLOGOS_ZIP_URL = (
    "https://api.github.com/repos/tv-logo/tv-logos/contents/countries"
)
IPTV_ORG_JSON_URL = "https://iptv-org.github.io/api/channels.json"
REPO_RAW_BASE = "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries"

MULTI_M3U_SOURCES = [
    "https://iptv-org.github.io/iptv/index.m3u",
]

ROOT = Path("v1")
COUNTRIES = ROOT / "countries"
IPTV_DIR = ROOT / "iptv"
M3U_FILE = ROOT / "output_with_logos.m3u"
INDEX_FILE = ROOT / "index.json"
MAPPING_FILE = IPTV_DIR / "m3u-mapping.json"

session = requests.Session()
session.headers.update({
    "User-Agent": (
        "TVLogoCollectorBot/1.0 (https://github.com)"
    )
})

# ---------------- HELPERS ---------------- #


def to_raw_url(local_path: Path) -> str:
  """Convert a local Path (e.g., v1/countries/id/logo.png) to a full raw GitHub URL."""
  rel = local_path.as_posix().lstrip("/")
  encoded = urllib.parse.quote(rel, safe="/")
  return f"{REPO_RAW_BASE}/{encoded}"


def convert_svg(svg_path: Path, png_path: Path):
  try:
    drawing = svg2rlg(str(svg_path))
    if drawing:
      renderPM.drawToFile(drawing, str(png_path), fmt="PNG")
  except Exception as e:
    print(f"Failed to convert {svg_path.name}: {e}")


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


def fetch_wikipedia_logo(channel_name: str):
  """Try to fetch logo from Wikipedia infobox if exists."""
  try:
    search_url = f"https://wikipedia.org{urllib.parse.quote(channel_name)}"
    r = session.get(search_url, timeout=10)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    img = soup.select_one("table.infobox img")
    if img and img.get("src"):
      src = img["src"]
      if src.startswith("//"):
        src = "https:" + src
      return src
  except Exception:
    return None
  return None


# ---------------- FETCH TV LOGOS (1-REQUEST ZIP) ---------------- #


def fetch_tvlogos():
  COUNTRIES.mkdir(parents=True, exist_ok=True)
  index = {}
  logo_lookup = {}

  print("Downloading tv-logos repository archive (1 request)...")
  r = session.get(TVLOGOS_ZIP_URL, timeout=60)
  r.raise_for_status()

  with zipfile.ZipFile(io.BytesIO(r.content)) as z:
    for info in z.infolist():
      if info.is_dir():
        continue

      parts = Path(info.filename).parts
      if len(parts) < 4 or parts[1] != "countries":
        continue

      code = parts[2]
      filename = parts[-1]
      folder = COUNTRIES / code
      folder.mkdir(parents=True, exist_ok=True)

      dest_path = folder / filename
      dest_path.write_bytes(z.read(info.filename))

      index.setdefault(code, []).append(filename)
      key = normalize(dest_path.stem)

      if filename.lower().endswith(".svg"):
        png_path = dest_path.with_suffix(".png")
        if not png_path.exists():
          convert_svg(dest_path, png_path)
        logo_lookup[key] = to_raw_url(png_path)
      elif filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        logo_lookup.setdefault(key, to_raw_url(dest_path))

  with open(INDEX_FILE, "w", encoding="utf-8") as f:
    json.dump(index, f, indent=2)
  return logo_lookup


# ---------------- FETCH IPTV-ORG METADATA ---------------- #


def fetch_iptv_org_metadata(logo_lookup: dict):
  IPTV_DIR.mkdir(parents=True, exist_ok=True)
  r = session.get(IPTV_ORG_JSON_URL, timeout=30)
  r.raise_for_status()
  data = r.json()

  for ch in data:
    ch_id = ch.get("id", "")
    name = ch.get("name", "")
    logo = ch.get("logo")
    if logo:
      if ch_id:
        logo_lookup.setdefault(ch_id.lower(), logo)
      if name:
        logo_lookup.setdefault(normalize(name), logo)

  return logo_lookup


# ---------------- PARSE M3U SOURCES ---------------- #


def fetch_m3u(url: str):
  r = session.get(url, timeout=30)
  r.raise_for_status()
  lines = r.text.splitlines()
  channels = []

  for i, raw_line in enumerate(lines):
    line = raw_line.strip()
    if line.startswith("#EXTINF"):
      stream = ""
      for j in range(i + 1, len(lines)):
        next_line = lines[j].strip()
        if next_line and not next_line.startswith("#"):
          stream = next_line
          break

      id_match = re.search(r'tvg-id="([^"]*)"', line)
      logo_match = re.search(r'tvg-logo="([^"]*)"', line)
      name_match = re.search(r'tvg-name="([^"]*)"', line)

      tvg_id = id_match.group(1) if id_match else ""
      existing_logo = logo_match.group(1) if logo_match else ""
      name = (
          name_match.group(1)
          if name_match and name_match.group(1)
          else line.split(",")[-1].strip()
      )

      if stream:
        channels.append({
            "id": tvg_id,
            "name": name,
            "logo": existing_logo,
            "url": stream,
        })
  return channels


def merge_m3u_sources(sources: list, logo_lookup: dict):
  all_channels = []
  seen = set()
  for url in sources:
    try:
      channels = fetch_m3u(url)
      for ch in channels:
        if ch["logo"]:
          if ch["id"]:
            logo_lookup.setdefault(ch["id"].lower(), ch["logo"])
          logo_lookup.setdefault(normalize(ch["name"]), ch["logo"])

        unique_key = ch["url"]
        if unique_key not in seen:
          all_channels.append(ch)
          seen.add(unique_key)
    except Exception as e:
      print(f"Failed to fetch {url}: {e}")
  return all_channels


# ---------------- WIKIPEDIA FALLBACK ---------------- #


def fetch_missing_logos(logo_lookup: dict, channels: list, max_lookups=100):
  lookups = 0
  for ch in channels:
    if lookups >= max_lookups:
      break
    base_id = ch["id"].split("@")[0].lower()
    key = normalize(ch["name"])

    if base_id not in logo_lookup and key not in logo_lookup:
      wiki_logo = fetch_wikipedia_logo(ch["name"])
      lookups += 1
      if wiki_logo:
        logo_lookup[key] = wiki_logo
        print(f"Fallback Wikipedia logo found for {ch['name']}")
      time.sleep(0.5)
  return logo_lookup


# ---------------- SAVE & GENERATE ---------------- #


def save_mapping(logo_lookup: dict):
  IPTV_DIR.mkdir(parents=True, exist_ok=True)
  with open(MAPPING_FILE, "w", encoding="utf-8") as f:
    json.dump(logo_lookup, f, indent=2)


def generate_m3u(logo_lookup: dict, channels: list):
  m3u_lines = ["#EXTM3U"]
  for ch in channels:
    name = ch.get("name", "Unknown")
    stream_url = ch.get("url")
    tvg_id = ch.get("id") or normalize(name)
    base_id = tvg_id.split("@")[0].lower()
    key = normalize(name)

    logo = (
        logo_lookup.get(tvg_id.lower())
        or logo_lookup.get(base_id)
        or logo_lookup.get(key)
        or ch.get("logo", "")
    )

    extinf = f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{name}"'
    if logo:
      extinf += f' tvg-logo="{logo}"'
    extinf += f",{name}"
    m3u_lines.append(extinf)
    m3u_lines.append(stream_url)

  M3U_FILE.write_text("\n".join(m3u_lines), encoding="utf-8")
  print(f"Generated M3U with logos: {M3U_FILE}")


# ---------------- MAIN ---------------- #


def main():
  print("Step 1: Fetch TV logos from archive and convert SVG -> PNG...")
  logo_lookup = fetch_tvlogos()

  print("Step 2: Fetch iptv-org channel metadata...")
  logo_lookup = fetch_iptv_org_metadata(logo_lookup)

  print("Step 3: Parse and merge M3U sources...")
  all_channels = merge_m3u_sources(MULTI_M3U_SOURCES, logo_lookup)

  print("Step 4: Fetch missing logos from Wikipedia (capped at 100)...")
  logo_lookup = fetch_missing_logos(logo_lookup, all_channels, max_lookups=100)

  print("Step 5: Save logo mapping...")
  save_mapping(logo_lookup)

  print("Step 6: Generate master M3U with logos injected...")
  generate_m3u(logo_lookup, all_channels)

  print("All steps completed successfully.")


if __name__ == "__main__":
  main()
