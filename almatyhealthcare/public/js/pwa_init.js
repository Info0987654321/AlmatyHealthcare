(function() {
    let link = document.querySelector('link[rel="manifest"]');
    if (!link) {
        link = document.createElement('link');
        link.rel = 'manifest';
        document.head.appendChild(link);
    }
    link.href = '/assets/almatyhealthcare/manifest.json';

    let appleIcon = document.querySelector('link[rel="apple-touch-icon"]');
    if (!appleIcon) {
        appleIcon = document.createElement('link');
        appleIcon.rel = 'apple-touch-icon';
        document.head.appendChild(appleIcon);
    }
    appleIcon.href = '/assets/almatyhealthcare/images/icon-192.png';

    if (!document.querySelector('meta[name="apple-mobile-web-app-capable"]')) {
        const metaWebApp = document.createElement('meta');
        metaWebApp.name = 'apple-mobile-web-app-capable';
        metaWebApp.content = 'yes';
        document.head.appendChild(metaWebApp);
    }
})();
