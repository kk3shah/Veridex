const CACHE_NAME = 'veridex-v2';
const ASSETS = [
    '/mobile',
    '/mobile-static/index.html',
    '/mobile-static/style.css',
    '/mobile-static/app.js',
    '/mobile-static/forensics.js',
    '/manifest.json',
    '/sw.js',
    '/mobile-static/icon.svg',
    // Remote Dependencies
    'https://docs.opencv.org/4.5.4/opencv.js',
    'https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap',
    'https://fonts.gstatic.com/s/outfit/v11/QGYsz_ueSjh1uDc9SA.woff2', // Cache the actual font file if possible
    'https://esm.sh/react@18.2.0',
    'https://esm.sh/react-dom@18.2.0/client',
    'https://esm.sh/lucide-react@0.294.0',
    'https://esm.sh/framer-motion@10.16.4'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
    );
});

self.addEventListener('fetch', (event) => {
    event.respondWith(
        caches.match(event.request).then((response) => {
            return response || fetch(event.request);
        })
    );
});
