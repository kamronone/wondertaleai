// Public application shell only. Never cache accounts, generated stories or API data.
const CACHE = "wondertale-public-v25";
const STORY_OFFLINE_CACHE = "wondertale-offline-stories-v1";
const FILM_OFFLINE_CACHE = "wondertale-offline-films-v1";
const CORE = ["/", "/index.html", "/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png", "/icons/icon-maskable-512.png"];
// Public, bundled artwork only. Each asset is optional so offline installation
// still succeeds when an image is missing or a connection is unreliable.
const OPTIONAL_ART = [
  // First-visit artwork only; feature panels and story covers cache on demand.
  "/images/wondertale-hero.webp",
  "/images/wondertale-welcome.png"
];
const PUBLIC_ASSET = /^\/(?:manifest\.webmanifest$|assets\/|icons\/|images\/classics\/|images\/story-brick\.svg$|images\/interactions\/(?:wooden-latch|story-clock|forest-map)\.svg$|images\/features\/|images\/create-(?:boy|girl|fox|dragon|robot|hero-story|read-story-banner)\.png$|images\/(?:library-(?:magic-castle|story-castle-premium)|profile-(?:castle|story-hero))\.png$|images\/wondertale-(?:hero\.webp|welcome\.(?:png|svg))$)/;
const PRIVATE_PATH = /^\/(?:api|auth|account|admin)(?:\/|$)/;

/** Find only Vite-generated, same-origin JS/CSS from the actual app shell. */
const shellAssets = html => {
  const links = [];
  const pattern = /<(?:script|link)\b[^>]*\b(?:src|href)=["'](\/assets\/[a-zA-Z0-9._/-]+\.(?:js|css))["'][^>]*>/gi;
  let match;
  while ((match = pattern.exec(html)) !== null) links.push(match[1]);
  return [...new Set(links)];
};

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(async cache => {
        await cache.addAll(CORE);
        // Do not activate a new offline shell without its entry JS/CSS:
        // a half-installed update would replace the last working application.
        const shell = await cache.match("/index.html");
        if (!shell) throw new Error("Missing cached application shell");
        const assets = shellAssets(await shell.text());
        if (!assets.some(path => path.endsWith(".js"))) {
          throw new Error("Missing Vite application entry");
        }
        await cache.addAll(assets);
        const scripts = await Promise.all(assets.filter(path => path.endsWith(".js")).map(async path => {
          const entry = await cache.match(path);
          return entry ? entry.text() : "";
        }));
        // Preinstall deferred public activities for the first offline visit.
        // Online account and administrative modules remain on demand.
        const activityAssets = [...new Set(scripts.join("").match(/(?:CartoonStudio|StoryMiniGames)-[a-zA-Z0-9_-]+\.(?:js|css)/g) || [])];
        if (activityAssets.length) await cache.addAll(activityAssets.map(name => "/assets/" + name));
        // Decorative art is optional and cannot block installation.
        await Promise.allSettled(OPTIONAL_ART.map(path => cache.add(path)));
      })
    // Let the browser activate only after old controlled clients close.
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => /^wondertale-public-v\d+(?:-[a-f0-9]{64})?$/.test(key) && key !== CACHE && key !== STORY_OFFLINE_CACHE && key !== FILM_OFFLINE_CACHE).map(key => caches.delete(key))))
  );
});

async function serveSavedFilm(request) {
  const url = new URL(request.url);
  // Conditional ranges need the network's current validator. Never synthesize
  // a partial response for a subtitle, an explicit refresh, or a query variant.
  if (url.search || request.headers.has("If-Range") || request.cache === "reload" || request.cache === "no-store") return fetch(request);
  const video = url.pathname.endsWith(".mp4");
  const expected = video ? "video/mp4" : "text/vtt";
  const range = request.headers.get("Range");
  if (range && !video) return fetch(request);
  let saved;
  try {
    const cache = await caches.open(FILM_OFFLINE_CACHE);
    saved = await cache.match(request);
  } catch { return fetch(request); }
  const type = (saved?.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
  const policy = saved?.headers.get("Cache-Control") || "";
  if (!saved || saved.status !== 200 || saved.redirected || saved.headers.has("Content-Range") || type !== expected || /(?:^|,)\s*(?:private|no-store)(?:\s|=|,|$)/i.test(policy)) return fetch(request);
  if (!range) return saved;
  const match = /^bytes=(\d*)-(\d*)$/.exec(range);
  let body;
  try { body = await saved.blob(); } catch { return fetch(request); }
  const size = body.size;
  const invalid = () => new Response(null, {status: 416, headers: {"Content-Range": `bytes */${size}`}});
  if (!match || (!match[1] && !match[2])) return invalid();
  const first = match[1] ? Number(match[1]) : null;
  const last = match[2] ? Number(match[2]) : null;
  if ([first, last].some(n => n !== null && !Number.isSafeInteger(n))) return invalid();
  const start = first === null ? Math.max(0, size - last) : first;
  const end = first === null || last === null ? size - 1 : Math.min(size - 1, last);
  if (!(start <= end && start < size)) return invalid();
  return new Response(body.slice(start, end + 1, "video/mp4"), {
    status: 206,
    headers: {
      "Content-Type": "video/mp4",
      "Content-Length": String(end - start + 1),
      "Content-Range": `bytes ${start}-${end}/${size}`,
      "Accept-Ranges": "bytes"
    }
  });
}

// Explicitly downloaded art may require revalidation online, but must still
// be a complete public image before it is served offline.
function validDownloadedArt(response, expected) {
  if (!response || response.status !== 200 || response.redirected || response.headers.has("Content-Range")) return false;
  const type = (response.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
  const policy = response.headers.get("Cache-Control") || "";
  return type === expected && !/(?:^|,)\s*(?:private|no-store)(?:\s|=|,|$)/i.test(policy);
}
async function readArtCache(name, request, validate, options) {
  try {
    const saved = await (await caches.open(name)).match(request, options);
    return validate(saved) ? saved : undefined;
  } catch { return undefined; }
}
async function serveClassicPage(request, pathname) {
  const expected = pathname.endsWith(".gif") ? "image/gif" : "image/png";
  const response = await fetch(request).catch(() => Response.error());
  if (cacheablePublicAsset(response, pathname)) {
    try { await (await caches.open(CACHE)).put(request, response.clone()); } catch {}
    return response;
  }
  // A valid network image with no-cache is still usable online, but not stored.
  if (validDownloadedArt(response, expected) && response.type === "basic") return response;
  // Never substitute cached bytes for a private/no-store or redirected response.
  if (response.redirected || /(?:^|,)\s*(?:private|no-store)(?:\s|=|,|$)/i.test(response.headers.get("Cache-Control") || "")) return response;
  const saved = await readArtCache(CACHE, request, value => !!value && cacheablePublicAsset(value, pathname))
    || await readArtCache(STORY_OFFLINE_CACHE, request, value => validDownloadedArt(value, expected));
  if (saved) return saved;
  if (/^\/images\/classics\/(three-pigs|red-hood)\/pages\/page-1\.png$/.test(pathname)) {
    const cover = await readArtCache(FILM_OFFLINE_CACHE, request, value => validDownloadedArt(value, expected), {ignoreVary: true});
    if (cover) return cover;
  }
  return response;
}

// Account-dependent variants must never enter or leave the shared public cache.
function publicAssetVary(headers) {
  const vary = (headers.get("Vary") || "").split(",").map(value => value.trim().toLowerCase());
  return !vary.some(value => value === "*" || value === "cookie" || value === "authorization" || value === "proxy-authorization");
}

// Only complete, correctly typed public assets may enter the runtime shell cache.
function cacheablePublicAsset(response, pathname, installedBuildAsset = false) {
  if (!response.ok || response.status !== 200 || response.type !== "basic" || response.redirected || response.headers.has("Content-Range")) return false;
  const headers = response.headers;
  if (!publicAssetVary(headers)) return false;
  const policy = headers.get("Cache-Control") || "";
  if (/(?:^|,)\s*(?:private|no-store)(?:\s|=|,|$)/i.test(policy)) return false;
  // Exact hashed build files are explicitly installed into a versioned cache.
  // Vite preview and some hosts send no-cache for these public assets.
  // Allow revalidation-only headers on installed reads, not runtime writes.
  if (!installedBuildAsset && /(?:^|,)\s*no-cache(?:\s|=|,|$)/i.test(policy)) return false;
  const type = (headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
  const ext = pathname.split(".").pop().toLowerCase();
  const types = {
    js: ["text/javascript", "application/javascript", "application/x-javascript"],
    webmanifest: ["application/manifest+json", "application/json"],
    css: ["text/css"], png: ["image/png"], webp: ["image/webp"],
    jpg: ["image/jpeg"], jpeg: ["image/jpeg"], gif: ["image/gif"],
    svg: ["image/svg+xml"], ico: ["image/x-icon", "image/vnd.microsoft.icon"],
    woff: ["font/woff", "application/font-woff"], woff2: ["font/woff2"]
  };
  return Object.hasOwn(types, ext) && types[ext].includes(type);
}

const isBuildAsset = pathname => /^\/assets\/[a-zA-Z0-9_-]+-[a-zA-Z0-9_-]{6,}\.(?:js|css)$/.test(pathname);

async function servePublicAsset(request, pathname) {
  let cache;
  try {
    cache = await caches.open(CACHE);
    const installedBuildAsset = isBuildAsset(pathname);
    let saved = await cache.match(request);
    if (!saved && installedBuildAsset) {
      // Module requests can send Origin, while install's cache.addAll does
      // not. A Vary: Origin response can therefore miss despite identical
      // public bytes. Restrict the canonical lookup to exact hashed JS/CSS
      // and reject any other Vary dimension (including cookies/auth).
      const canonical = await cache.match(pathname, {ignoreVary: true});
      const vary = (canonical?.headers.get("Vary") || "").split(",").map(v => v.trim().toLowerCase()).filter(Boolean);
      if (canonical && vary.every(v => v === "origin" || v === "accept-encoding")) saved = canonical;
    }
    if (saved && cacheablePublicAsset(saved, pathname, installedBuildAsset)) return saved;
  } catch { /* Storage failure must not block a network response. */ }
  const response = await fetch(request);
  if (cache && cacheablePublicAsset(response, pathname)) {
    try { await cache.put(request, response.clone()); }
    catch { /* Cache quota and eviction are not network failures. */ }
  }
  return response;
}

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || request.headers.has("Authorization")) return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || PRIVATE_PATH.test(url.pathname)) return;

  // The installed public app must start even when the browser marks a
  // navigation as reload. Always try the network first; use only the
  // versioned, preinstalled shell after a network failure. A deliberate
  // no-store request, query-bearing URL, or non-shell route never falls back.
  if (request.mode === "navigate") {
    if (request.cache === "no-store" || url.search || !["/", "/index.html"].includes(url.pathname)) return;
    event.respondWith(
      fetch(request).catch(async () => {
        try {
          const cache = await caches.open(CACHE);
          return (await cache.match("/index.html")) || Response.error();
        } catch { return Response.error(); }
      })
    );
    return;
  }

  // Content-addressed public scripts and styles cannot change under the
  // same URL. Browser reloads must still be able to read the installed shell.
  // Explicit no-store, range, query, and authenticated requests stay excluded.
  if (isBuildAsset(url.pathname) && !url.search && !request.headers.has("Range") && request.cache !== "no-store") {
    event.respondWith(servePublicAsset(request, url.pathname));
    return;
  }

  // Explicit asset refreshes bypass cached content; the film handler also
  // handles these flags without synthesizing a cached range.
  if ((request.cache === "no-store" || request.cache === "reload") && !/^\/cartoons\/(three-pigs|red-hood)\/(film-(ru|uz|en)\.mp4|(ru|uz|en)\.vtt)$/.test(url.pathname)) return;

  if (/^\/cartoons\/(three-pigs|red-hood)\/(film-(ru|uz|en)\.mp4|(ru|uz|en)\.vtt)$/.test(url.pathname)) {
    event.respondWith(serveSavedFilm(request));
    return;
  }

  // Animated character GIFs are public book art, cached only on first use.
  // Fetch the latest version; allow offline playback only from a valid cached GIF.
  if (/^\/(?:images\/classics\/[a-z0-9-]+\/animations|images\/interactions\/reactions)\/[a-z0-9-]+\.gif$/.test(url.pathname)) {
    if (url.search || request.headers.has("Range")) return;
    event.respondWith(serveClassicPage(request, url.pathname));
    return;
  }

  // Classic reader images can be updated after an initial deployment.
  // Prefer current server bytes. Keep only successful PNGs offline and never
  // cache missing-image responses (404/HTML SPA rewrites) as illustrations.
  if (/^\/images\/classics\/[a-z0-9-]+\/pages\/page-[1-8]\.png$/.test(url.pathname)) {
    if (url.search || request.headers.has("Range")) return;
    event.respondWith(serveClassicPage(request, url.pathname));
    return;
  }

  // Only immutable build assets and public story illustrations are cached.
  // Dynamic responses and personalized book content always bypass the cache.
  if (PUBLIC_ASSET.test(url.pathname)) {
    if (url.search || request.headers.has("Range")) return;
    event.respondWith(servePublicAsset(request, url.pathname));
  }
});
