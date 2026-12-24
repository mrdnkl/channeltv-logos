# ChannelTV Logos

Automated TV channel logo repository synced from [tv-logo/tv-logos](https://github.com) with support for custom regional overrides, automatic SVG-to-PNG conversion, and ready-to-use JSON mappings.

## Repository Structure

```text
├── .github/workflows/
│   └── update-logos.yml       # Manual GitHub Actions sync workflow
├── script_channeltv_logos.py  # Logo sync, SVG converter & JSON generator
└── v1/
    ├── countries/             # Upstream logos organized by country
    │   └── {country}/
    │       ├── channel.png
    │       └── channel.svg
    ├── custom/                # Manually uploaded custom logos (preserved across syncs)
    │   └── {country}/
    │       └── custom-channel.png
    ├── index.json             # List of all available logo filenames grouped by country
    ├── logo-mapping.json      # Normalized channel key -> raw image URL lookup
    └── .sha-cache.json        # Upstream Git SHA cache (prevents redundant downloads)
```

---

## Raw JSON Endpoints

### 1. Logo Mapping (`v1/logo-mapping.json`)
Maps normalized channel names (lowercase, spaces/symbols and `tv`/`channel` stripped) directly to their full `https://raw.githubusercontent.com` PNG/image URLs:
```text
https://raw.githubusercontent.com
```

**Example:**
```json
{
  "rctiid": "https://raw githubusercontent.com",
  "sctvid": "https://raw.githubusercontent.com"
}
```

### 2. Country File Index (`v1/index.json`)
Lists all logo filenames available under each country folder (including merged custom logos):
```text
https://raw.githubusercontent.com
```

**Example:**
```json
{
  "indonesia": [
    "rcti-id.png",
    "sctv-id.png"
  ]
}
```

---

## Adding Custom Logos

Custom logos are stored in `v1/custom/{country}/` so they are never overwritten or deleted when syncing upstream updates:

1. Navigate to `v1/custom/{country}/` (for example, `v1/custom/indonesia/`).
2. Upload your `.png`, `.jpg`, `.webp`, or `.svg` logo file (e.g., `garuda-tv-id.png`).
3. Go to the **Actions** tab → **Channeltv Logos & M3U Update** → click **Run workflow**.

The workflow will automatically:
* Convert any `.svg` files in `v1/custom/` to `.png`.
* Add the filename under the matching country in `v1/index.json`.
* Prioritize your custom logo URL in `v1/logo-mapping.json`.

---

## Manual Sync Workflow

This repository uses GitHub Actions (`workflow_dispatch`) to sync upstream changes on demand:
1. Open the **Actions** tab in GitHub.
2. Select **Channeltv Logos & M3U Update**.
3. Click **Run workflow**.

Using `sha-cache.json`, only newly added or modified upstream files are downloaded, keeping runs fast and within GitHub API limits.
