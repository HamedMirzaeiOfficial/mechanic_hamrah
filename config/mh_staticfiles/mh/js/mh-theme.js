(function () {
  var KEY = 'mhTheme';
  var META = 'theme-color';

  function preferred() {
    try {
      if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
        return 'dark';
      }
    } catch (e) {}
    return 'light';
  }

  function getTheme() {
    try {
      var stored = localStorage.getItem(KEY);
      if (stored === 'dark' || stored === 'light') return stored;
    } catch (e) {}
    return preferred();
  }

  function setMeta(theme) {
    var meta = document.querySelector('meta[name="' + META + '"]');
    if (!meta) return;
    meta.setAttribute('content', theme === 'dark' ? '#07111a' : '#0B1F33');
  }

  function applyTheme(theme) {
    var next = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-mh-theme', next);
    try {
      localStorage.setItem(KEY, next);
    } catch (e) {}
    setMeta(next);
    var btn = document.getElementById('mhThemeToggle');
    if (btn) {
      btn.setAttribute('aria-label', next === 'dark' ? 'حالت روشن' : 'حالت تاریک');
      btn.setAttribute('title', next === 'dark' ? 'حالت روشن' : 'حالت تاریک');
      btn.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
    }
  }

  function toggleTheme() {
    var current = document.documentElement.getAttribute('data-mh-theme') || getTheme();
    applyTheme(current === 'dark' ? 'light' : 'dark');
  }

  window.mhApplyTheme = applyTheme;
  window.mhToggleTheme = toggleTheme;

  applyTheme(getTheme());

  document.addEventListener('DOMContentLoaded', function () {
    applyTheme(getTheme());
    var btn = document.getElementById('mhThemeToggle');
    if (btn) btn.addEventListener('click', toggleTheme);
  });
})();
