/* Antive service worker: caches the app shell only. Money data (API calls) always goes to the network. */
const CACHE = "antive-shell-v30";
const SHELL = [
  "./",
  "antive.css",
  "cloud.js",
  "shell.js",
  "socratic-context.js",
  "context-followups.js",
  "prefs.js",
  "antive-wordmark.webp",
  "manifest.webmanifest",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/apple-touch-icon.png",
  "icons/favicon-32.png",
  "akun.html",
  "bantuan.html",
  "bareng.html",
  "beranda.html",
  "cek.html",
  "ditunda.html",
  "hasil.html",
  "index.html",
  "onboarding.html",
  "pengaturan-aplikasi.html",
  "pengaturan.html",
  "privasi.html",
  "profil.html",
  "riwayat.html",
  "sumber.html",
  "akun.js",
  "bareng.js",
  "beranda.js",
  "inbox.js",
  "cek.js",
  "ditunda.js",
  "hasil.js",
  "onboarding.js",
  "pengaturan-aplikasi.js",
  "pengaturan.js",
  "profil.js",
  "riwayat.js"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((key) => key.startsWith("antive-shell-") && key !== CACHE).map((key) => caches.delete(key))))
    .then(() => self.clients.claim()));
});

const isShell = (url) => url.origin === self.location.origin &&
  /\.(html|css|js|png|webp|webmanifest)$|\/$/.test(url.pathname);

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || !isShell(url)) return; // API, fonts and everything else: network
  if (url.searchParams.has("code")) return; // never keep a sign-in address in the cache
  // Network first, so updates show at once; the cached copy is only used offline.
  event.respondWith(fetch(event.request).then((response) => {
    const copy = response.clone();
    if (response.ok) caches.open(CACHE).then((cache) => cache.put(event.request, copy));
    return response;
  }).catch(() => caches.match(event.request, { ignoreSearch: true })));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
    const open = windows.find((client) => "focus" in client);
    return open ? open.focus() : self.clients.openWindow("beranda.html");
  }));
});
