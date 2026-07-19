(function () {
  function revealGate(gate) {
    var loading = gate.querySelector('[data-mh-skeleton-loading]');
    var content = gate.querySelector('[data-mh-skeleton-content]');
    if (loading) loading.hidden = true;
    if (content) {
      content.hidden = false;
      content.classList.add('mh-page-enter');
    }
    gate.setAttribute('data-mh-ready', '1');
  }

  function bootSkeletonGates() {
    document.querySelectorAll('[data-mh-skeleton-gate]').forEach(function (gate) {
      if (gate.getAttribute('data-mh-ready') === '1') return;
      var delay = parseInt(gate.getAttribute('data-mh-skeleton-delay') || '160', 10);
      window.setTimeout(function () {
        revealGate(gate);
      }, delay);
    });
  }

  function isTouchUi() {
    try {
      return window.matchMedia('(max-width: 991.98px), (hover: none) and (pointer: coarse)').matches;
    } catch (e) {
      return window.innerWidth < 992;
    }
  }

  function isSkippableField(el) {
    if (!el || el.disabled) return true;
    var type = (el.getAttribute('type') || el.type || '').toLowerCase();
    if (
      type === 'hidden' ||
      type === 'checkbox' ||
      type === 'radio' ||
      type === 'file' ||
      type === 'submit' ||
      type === 'button' ||
      type === 'reset' ||
      type === 'image' ||
      type === 'range' ||
      type === 'color'
    ) {
      return true;
    }
    if (el.tagName === 'SELECT') return true;
    return false;
  }

  function isDateField(el) {
    return el.hasAttribute('data-jdp') || (el.classList && el.classList.contains('mh-jalali-date'));
  }

  function lockForKeyboard(el) {
    if (isSkippableField(el) || el.dataset.mhKbGuard === '1') return;
    el.dataset.mhKbGuard = '1';

    if (isDateField(el)) {
      el.setAttribute('readonly', 'readonly');
      el.setAttribute('inputmode', 'none');
      el.setAttribute('autocomplete', 'off');
      return;
    }

    if (!el.hasAttribute('readonly')) {
      el.setAttribute('readonly', 'readonly');
      el.dataset.mhKbLocked = '1';
    }

    function unlock() {
      if (el.dataset.mhKbLocked === '1') {
        el.removeAttribute('readonly');
        delete el.dataset.mhKbLocked;
      }
    }

    el.addEventListener('touchstart', unlock, { passive: true });
    el.addEventListener('pointerdown', unlock);
    el.addEventListener('mousedown', unlock);
  }

  function guardMobileKeyboards(scope) {
    if (!isTouchUi()) return;
    var root = scope || document;
    root.querySelectorAll('input, textarea').forEach(lockForKeyboard);

    var active = document.activeElement;
    if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA')) {
      active.blur();
    }
  }

  window.initMhMobileKeyboardGuard = guardMobileKeyboards;

  function boot() {
    bootSkeletonGates();
    guardMobileKeyboards();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  document.body.addEventListener('htmx:beforeRequest', function (event) {
    var target = event.detail && event.detail.target;
    if (!target) return;
    var host = target.closest('[data-mh-htmx-skeleton]');
    if (!host) return;
    var skel = host.querySelector('[data-mh-skeleton-loading]');
    var content = host.querySelector('[data-mh-skeleton-content]') || target;
    if (skel) skel.hidden = false;
    if (content && content !== skel) content.setAttribute('aria-busy', 'true');
  });

  document.body.addEventListener('htmx:afterSwap', function (event) {
    var target = event.detail && event.detail.target;
    if (!target) return;
    target.classList.add('mh-page-enter');
    guardMobileKeyboards(target);
    var host = target.closest('[data-mh-htmx-skeleton]');
    if (!host) return;
    var skel = host.querySelector('[data-mh-skeleton-loading]');
    if (skel) skel.hidden = true;
    target.removeAttribute('aria-busy');
  });
})();
