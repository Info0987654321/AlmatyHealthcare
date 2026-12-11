if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/assets/almatyhealthcare/sw.js', { scope: '/' }).catch(() => {});
}
