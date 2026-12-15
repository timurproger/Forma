// Shared by the Expo client and the static Web entry point.
function buildApiUrl(origin, path) {
  const prefix = '/api';
  const pathname = path.split('?', 1)[0];
  if (!pathname.startsWith('/') || pathname.includes('//') ||
      pathname === prefix || pathname.startsWith(prefix + '/') ||
      path.includes('#') || /[\\\s]/.test(pathname) || /\/(?:\.|%2e){1,2}(?=\/|$)/i.test(pathname)) {
    throw new TypeError('Укажи относительный путь к API без префикса.');
  }
  return origin + prefix + path;
}

if (typeof module !== 'undefined' && module.exports) module.exports = buildApiUrl;
