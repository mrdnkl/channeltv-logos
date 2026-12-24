"use strict";
(function () {
  const INDEX_URL = "./v2/index.json";
  const MAPPING_URL = "./v2/logo-mapping.json";
  const RAW_LOGO_BASE = "https://raw.githubusercontent.com/mrdnkl/channeltv-logos/main/v2/countries";
  const IMAGE_FILE = /\.(?:png|jpe?g|gif|svg|webp|avif)$/i;
  const ACRONYMS = new Set([
    "abc","bbc","bein","cbs","cnn","dvb","espn","fox","hd","hbo","hq","itv","mtv","nbc","sd","tv","uhd","usa","4k",
  ]);

  const countriesElement = document.getElementById("countries");
  const statsElement = document.getElementById("stats");
  const searchInput = document.getElementById("search");
  const toast = document.getElementById("toast");

  let countrySections = [];
  let logoMapping = {
    byCountryCompact: new Map(),
    byCompact: new Map(),
    byCountryFile: new Map(),
    byFile: new Map(),
    keyByCountryFile: new Map(),
    keyByCompact: new Map(),
  };
  let toastTimer;

  function normalizeKey(value) {
    return String(value || "")
      .trim()
      .toLowerCase()
      .replace(/\\/g, "/");
  }

  function normalizeCompact(value) {
    return String(value || "")
      .trim()
      .toLowerCase()
      .replace(/\.[^.]+$/, "")
      .replace(/[^a-z0-9]+/g, "");
  }

  function stripExtension(filename) {
    return String(filename || "").replace(/\.[^.]+$/, "");
  }

  function formatWords(raw) {
    return String(raw || "")
      .split(/[-_]+/)
      .filter(Boolean)
      .map((part) => {
        const word = part.toLowerCase();
        return ACRONYMS.has(word) ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1);
      })
      .join(" ");
  }

  function countryName(slug) {
    return formatWords(slug);
  }

  function buildMappingLookup(rawMapping) {
    const lookup = {
      byCountryCompact: new Map(),
      byCompact: new Map(),
      byCountryFile: new Map(),
      byFile: new Map(),
      keyByCountryFile: new Map(),
      keyByCompact: new Map(),
    };

    if (!rawMapping || typeof rawMapping !== "object") return lookup;

    const addEntry = (key, rawUrl) => {
      if (typeof rawUrl !== "string" || !rawUrl.trim()) return;
      const url = rawUrl.trim();
      const cleanKey = normalizeKey(key);
      const compactKey = normalizeCompact(key);

      if (cleanKey && !lookup.byFile.has(cleanKey)) {
        lookup.byFile.set(cleanKey, url);
      }
      if (compactKey && !lookup.byCompact.has(compactKey)) {
        lookup.byCompact.set(compactKey, url);
        lookup.keyByCompact.set(compactKey, key.trim());
      }

      const match = url.match(/\/v2\/countries\/([^/]+)\/([^/?#]+)/i);
      if (match) {
        const countrySlug = normalizeKey(decodeURIComponent(match[1]));
        const fileName = normalizeKey(decodeURIComponent(match[2]));
        const countryCompact = normalizeCompact(countrySlug);
        const fileCompact = normalizeCompact(fileName);

        lookup.byCountryFile.set(`${countrySlug}/${fileName}`, url);
        lookup.byCountryCompact.set(`${countrySlug}/${fileCompact}`, url);
        lookup.keyByCountryFile.set(`${countrySlug}/${fileName}`, key.trim());
        if (compactKey) {
          lookup.byCountryCompact.set(`${countrySlug}/${compactKey}`, url);
        }
        if (countryCompact && fileCompact) {
          lookup.byCountryCompact.set(`${countryCompact}/${fileCompact}`, url);
        }
      }
    };

    if (Array.isArray(rawMapping)) {
      for (const item of rawMapping) {
        if (!item || typeof item !== "object") continue;
        const key = item.key || item.id || item.slug || item.filename || item.file;
        const url = item.url || item.logo || item.src;
        if (key && url) addEntry(key, url);
      }
      return lookup;
    }

    for (const [key, value] of Object.entries(rawMapping)) {
      if (typeof value === "string") {
        addEntry(key, value);
      } else if (value && typeof value === "object") {
        for (const [innerKey, innerVal] of Object.entries(value)) {
          if (typeof innerVal === "string") {
            addEntry(`${key}/${innerKey}`, innerVal);
          }
        }
      }
    }

    return lookup;
  }

  function resolveLogoEntry(country, filename) {
    const normCountry = normalizeKey(country);
    const compactCountry = normalizeCompact(country);
    const normFile = normalizeKey(filename);
    const compactFile = normalizeCompact(filename);

    const url =
      logoMapping.byCountryFile.get(`${normCountry}/${normFile}`) ||
      logoMapping.byCountryCompact.get(`${normCountry}/${compactFile}`) ||
      logoMapping.byCountryCompact.get(`${compactCountry}/${compactFile}`) ||
      logoMapping.byFile.get(normFile) ||
      logoMapping.byCompact.get(compactFile) ||
      `${RAW_LOGO_BASE}/${encodeURIComponent(country)}/${encodeURIComponent(filename)}`;

    const mappingKey =
      logoMapping.keyByCountryFile.get(`${normCountry}/${normFile}`) || logoMapping.keyByCompact.get(compactFile) || "";

    return { url, mappingKey };
  }

  function sourceUrl(country, filename) {
    return resolveLogoEntry(country, filename).url;
  }

  function channelName(filename, country = "") {
    return formatWords(stripExtension(filename));
  }

  function filterSectionFiles(section, query) {
    if (!query) return section.files;
    const countryMatches =
      section.name.toLocaleLowerCase().includes(query) || section.slug.toLocaleLowerCase().includes(query);
    if (countryMatches) return section.files;

    return section.files.filter((filename) => {
      const entry = resolveLogoEntry(section.slug, filename);
      return (
        filename.toLocaleLowerCase().includes(query) ||
        channelName(filename, section.slug).toLocaleLowerCase().includes(query) ||
        entry.mappingKey.toLocaleLowerCase().includes(query)
      );
    });
  }

  function createLogoCard(country, filename) {
    const name = channelName(filename, country);
    const { url, mappingKey } = resolveLogoEntry(country, filename);

    const card = document.createElement("article");
    card.className =
      "min-w-0 overflow-hidden rounded-xl border border-gray-200 dark:border-slate-700/80 bg-white/90 dark:bg-[#111823] flex flex-col";

    const preview = document.createElement("a");
    preview.className = "logo-checkerboard grid place-items-center h-[118px] p-3 group";
    preview.href = url;
    preview.target = "_blank";
    preview.rel = "noopener noreferrer";
    preview.setAttribute("aria-label", `Open source logo for ${name}`);

    const image = document.createElement("img");
    image.src = url;
    image.alt = name;
    image.loading = "lazy";
    image.decoding = "async";
    image.className = "max-w-full max-h-[94px] object-contain transition-transform duration-150 group-hover:scale-105";
    image.addEventListener(
      "error",
      () => {
        image.remove();
        const fallback = document.createElement("span");
        fallback.className = "text-xs text-gray-500 dark:text-slate-400";
        fallback.textContent = "Preview unavailable";
        preview.append(fallback);
      },
      { once: true }
    );
    preview.append(image);

    const title = document.createElement("h3");
    title.className =
      "overflow-hidden text-ellipsis whitespace-nowrap px-3 pt-3 pb-1 text-sm font-semibold text-gray-900 dark:text-gray-100";
    title.textContent = name;
    title.title = mappingKey ? `${name} (${mappingKey})` : name;

    const filenameLabel = document.createElement("p");
    filenameLabel.className =
      "overflow-hidden text-ellipsis whitespace-nowrap px-3 text-xs text-gray-500 dark:text-slate-400";
    filenameLabel.textContent = mappingKey ? `${filename} · ${mappingKey}` : filename;
    filenameLabel.title = filenameLabel.textContent;

    const copyButton = document.createElement("button");
    copyButton.className =
      "mt-2.5 mx-3 mb-3 min-h-[34px] rounded-lg border border-gray-300 dark:border-slate-700 bg-gray-100 dark:bg-[#1b2533] text-gray-800 dark:text-gray-100 text-xs font-medium hover:border-cyan-400/70 hover:bg-gray-200 dark:hover:bg-[#253247] transition cursor-pointer";
    copyButton.type = "button";
    copyButton.textContent = "Copy source URL";
    copyButton.setAttribute("aria-label", `Copy source URL for ${name}`);
    copyButton.addEventListener("click", async () => {
      try {
        await copyText(url);
        showToast(`Source URL copied (${name})`);
      } catch (error) {
        console.error("Could not copy the logo URL:", error);
        showToast("Copy failed. Open the logo and copy its address.");
      }
    });

    card.append(preview, title, filenameLabel, copyButton);
    return card;
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const field = document.createElement("textarea");
    field.value = text;
    field.setAttribute("readonly", "");
    field.className = "fixed opacity-0 pointer-events-none";
    document.body.append(field);
    field.select();
    const copied = document.execCommand("copy");
    field.remove();
    if (!copied) throw new Error("Clipboard copy was denied");
  }

  function showToast(message) {
    toast.textContent = message;
    toast.classList.remove("opacity-0", "translate-y-2");
    toast.classList.add("opacity-100", "translate-y-0");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("opacity-100", "translate-y-0");
      toast.classList.add("opacity-0", "translate-y-2");
    }, 2200);
  }

  function renderSection(section, files) {
    section.grid.replaceChildren(...files.map((filename) => createLogoCard(section.slug, filename)));
    section.count.textContent =
      files.length === section.files.length
        ? `${files.length} ${files.length === 1 ? "logo" : "logos"}`
        : `${files.length} of ${section.files.length} logos`;
  }

  function applySearch() {
    const query = searchInput.value.trim().toLocaleLowerCase();
    let visibleCountries = 0;
    let visibleLogos = 0;

    for (const section of countrySections) {
      const files = filterSectionFiles(section, query);
      section.details.hidden = files.length === 0;

      if (files.length) {
        visibleCountries += 1;
        visibleLogos += files.length;
        if (query && !section.details.open) {
          section.openedBySearch = true;
          section.details.open = true;
        }
        if (section.details.open) renderSection(section, files);
      } else {
        section.grid.replaceChildren();
      }

      if (!query && section.openedBySearch) {
        section.openedBySearch = false;
        section.details.open = false;
        section.grid.replaceChildren();
        section.count.textContent = `${section.files.length} ${section.files.length === 1 ? "logo" : "logos"}`;
      }
    }

    statsElement.textContent = query
      ? `${visibleLogos.toLocaleString()} matching logos in ${visibleCountries.toLocaleString()} countries`
      : `${countrySections.length.toLocaleString()} countries · ${visibleLogos.toLocaleString()} logos`;

    countriesElement.querySelector("#empty-state")?.remove();
    if (visibleCountries === 0) {
      const empty = document.createElement("p");
      empty.id = "empty-state";
      empty.className =
        "p-6 rounded-xl border border-gray-200 dark:border-slate-700 text-center text-gray-600 dark:text-slate-400";
      empty.textContent = "No countries or channels match that search.";
      countriesElement.append(empty);
    }
  }

  function createCountrySection(slug, files) {
    const details = document.createElement("details");
    details.className =
      "country-panel overflow-hidden rounded-xl border border-gray-200 dark:border-slate-700/80 bg-white/85 dark:bg-[#171f2b] backdrop-blur-sm";

    const summary = document.createElement("summary");
    summary.className =
      "flex min-h-[60px] items-center gap-3 px-4 sm:px-5 cursor-pointer select-none hover:bg-black/5 dark:hover:bg-white/5 transition";

    const chevron = document.createElement("i");
    chevron.className =
      "country-chevron fa-solid fa-chevron-right text-xs text-indigo-600 dark:text-cyan-400 transition-transform duration-150";

    const name = document.createElement("span");
    name.className = "flex-1 font-bold text-gray-900 dark:text-gray-100";
    name.textContent = countryName(slug);

    const count = document.createElement("span");
    count.className = "text-xs sm:text-sm text-gray-500 dark:text-slate-400";
    count.textContent = `${files.length} ${files.length === 1 ? "logo" : "logos"}`;

    summary.append(chevron, name, count);

    const grid = document.createElement("div");
    grid.className =
      "grid grid-cols-[repeat(auto-fill,minmax(145px,1fr))] sm:grid-cols-[repeat(auto-fill,minmax(175px,1fr))] gap-3 px-3 sm:px-4 pb-4";

    details.append(summary, grid);

    const section = { slug, name: countryName(slug), files, details, count, grid, openedBySearch: false };
    details.addEventListener("toggle", () => {
      if (details.open) {
        const query = searchInput.value.trim().toLocaleLowerCase();
        renderSection(section, filterSectionFiles(section, query));
      } else {
        grid.replaceChildren();
      }
    });
    return section;
  }

  async function fetchJson(url) {
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(`Could not load ${url} (${response.status})`);
    return response.json();
  }

  async function loadIndex() {
    try {
      const [indexResult, mappingResult] = await Promise.allSettled([fetchJson(INDEX_URL), fetchJson(MAPPING_URL)]);

      if (indexResult.status !== "fulfilled") {
        throw indexResult.reason;
      }

      if (mappingResult.status === "fulfilled") {
        logoMapping = buildMappingLookup(mappingResult.value);
      } else {
        console.warn("Optional logo mapping not loaded:", mappingResult.reason);
      }

      const index = indexResult.value;
      if (!index || typeof index !== "object" || Array.isArray(index)) {
        throw new Error("The logo index must be an object of country names and file lists.");
      }

      countrySections = Object.entries(index)
        .filter(([, files]) => Array.isArray(files))
        .map(([slug, files]) =>
          createCountrySection(
            slug,
            [...new Set(files.filter((filename) => typeof filename === "string" && IMAGE_FILE.test(filename)))].sort(
              (a, b) => a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" })
            )
          )
        )
        .filter((section) => section.files.length > 0)
        .sort((a, b) => a.name.localeCompare(b.name));

      countriesElement.replaceChildren(...countrySections.map((section) => section.details));
      if (!countrySections.length) throw new Error("The logo index contains no supported image files.");
      applySearch();
    } catch (error) {
      console.error("Failed to load the logo index:", error);
      statsElement.textContent = "Logo index unavailable";
      const message = document.createElement("p");
      message.className = "p-6 rounded-xl border border-rose-500/50 bg-rose-950/20 text-rose-300 text-center";
      message.textContent = `${error.message} Make sure this page is served from the repository root, not opened as a local file.`;
      countriesElement.replaceChildren(message);
    }
  }

  searchInput.addEventListener("input", applySearch);
  document.getElementById("expand-all").addEventListener("click", () => {
    for (const section of countrySections) {
      section.openedBySearch = false;
      section.details.open = true;
      renderSection(section, section.files);
    }
  });
  document.getElementById("collapse-all").addEventListener("click", () => {
    for (const section of countrySections) {
      section.openedBySearch = false;
      section.details.open = false;
      section.grid.replaceChildren();
    }
  });

  loadIndex();
})();
