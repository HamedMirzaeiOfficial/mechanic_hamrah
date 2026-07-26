/**
 * Mechanic Hamrah — themed month/year selects for jalaliDatepicker.
 * Native <select> popups ignore CSS on many browsers; this replaces them.
 * Also normalizes Persian digits before parse (plugin parseInt fails on ۰-۹).
 */
(function () {
  'use strict';

  var WRAP_CLASS = 'mh-jdp-select';
  var OPEN_CLASS = 'is-open';
  var MENU_PORTAL_CLASS = 'is-portaled';
  var CONTAINER_OPEN_CLASS = 'mh-jdp-picker-open';
  var activeMenu = null;
  var enhanceTimer = null;

  function getJdpContainer(wrap) {
    return wrap ? wrap.closest('jdp-container') : null;
  }

  function getWrapMenu(wrap) {
    return wrap ? (wrap._mhJdpMenu || wrap.querySelector('.mh-jdp-select__menu')) : null;
  }

  function clearMenuPortalStyles(menu) {
    if (!menu) return;
    menu.classList.remove(MENU_PORTAL_CLASS);
    menu.style.position = '';
    menu.style.left = '';
    menu.style.top = '';
    menu.style.right = '';
    menu.style.transform = '';
    menu.style.minWidth = '';
    menu.style.width = '';
    menu.style.zIndex = '';
  }

  function positionPortaledMenu(wrap, menu, container) {
    var trigger = wrap.querySelector('.mh-jdp-select__trigger');
    if (!trigger || !menu || !container) return;
    var cRect = container.getBoundingClientRect();
    var tRect = trigger.getBoundingClientRect();
    menu.classList.add(MENU_PORTAL_CLASS);
    menu.style.position = 'absolute';
    menu.style.left = (tRect.left - cRect.left + tRect.width / 2) + 'px';
    menu.style.top = (tRect.bottom - cRect.top + 6) + 'px';
    menu.style.transform = 'translateX(-50%)';
    menu.style.minWidth = Math.max(tRect.width, wrap.dataset.mhJdpKind === 'year' ? 104 : 136) + 'px';
    menu.style.zIndex = '120';
  }

  function mountMenuPortal(wrap, menu) {
    var container = getJdpContainer(wrap);
    if (!container || !menu) return;
    container.appendChild(menu);
    container.classList.add(CONTAINER_OPEN_CLASS);
    positionPortaledMenu(wrap, menu, container);
  }

  function unmountMenuPortal(wrap, menu) {
    var container = getJdpContainer(wrap);
    if (!menu || !wrap) return;
    if (menu.parentNode !== wrap) {
      wrap.appendChild(menu);
    }
    clearMenuPortalStyles(menu);
    if (container && !container.querySelector('.' + WRAP_CLASS + '.' + OPEN_CLASS)) {
      container.classList.remove(CONTAINER_OPEN_CLASS);
    }
  }

  function syncOpenMenuPosition() {
    if (!activeMenu) return;
    var menu = getWrapMenu(activeMenu);
    var container = getJdpContainer(activeMenu);
    if (menu && container && menu.classList.contains(MENU_PORTAL_CLASS)) {
      positionPortaledMenu(activeMenu, menu, container);
    }
  }

  function toAsciiDigits(value) {
    if (value == null || value === '') return value;
    return String(value).replace(/[۰-۹]/g, function (ch) {
      return String('۰۱۲۳۴۵۶۷۸۹'.indexOf(ch));
    });
  }

  function toPersianDigits(value) {
    if (value == null || value === '') return value;
    return String(value).replace(/[0-9]/g, function (d) {
      return '۰۱۲۳۴۵۶۷۸۹'[Number(d)];
    });
  }

  function usesPersianDigits() {
    if (window.__mhJdpPersianDigits === false) return false;
    return true;
  }

  var inputValueDescriptor = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value');
  var activeJdpInput = null;
  var MOBILE_JDP_MAX = 481;

  function isMobileJdpViewport() {
    return window.innerWidth <= MOBILE_JDP_MAX;
  }

  function mhJdpSetValue(input, value, options) {
    if (!input) return;
    options = options || {};
    if (options.persian && usesPersianDigits() && value != null && value !== '') {
      value = toPersianDigits(toAsciiDigits(String(value)));
    }
    setInputValueRaw(input, value);
  }

  function setInputValueRaw(input, value) {
    if (!input || !inputValueDescriptor || typeof inputValueDescriptor.set !== 'function') return;
    input.__mhJdpBypassPersianGuard = true;
    inputValueDescriptor.set.call(input, value);
    input.__mhJdpBypassPersianGuard = false;
  }

  function guardPersianInputValue(input) {
    if (!input || input.__mhJdpPersianGuard) return;
    if (!inputValueDescriptor || typeof inputValueDescriptor.set !== 'function') return;
    input.__mhJdpPersianGuard = true;
    Object.defineProperty(input, 'value', {
      configurable: true,
      enumerable: inputValueDescriptor.enumerable,
      get: function () {
        return inputValueDescriptor.get.call(this);
      },
      set: function (next) {
        if (this.__mhJdpBypassPersianGuard) {
          inputValueDescriptor.set.call(this, next);
          return;
        }
        if (usesPersianDigits() && next != null && next !== '' && /[0-9]/.test(String(next))) {
          next = toPersianDigits(String(next));
        }
        inputValueDescriptor.set.call(this, next);
      },
    });
  }

  function bindPersianInputGuards(root) {
    var scope = root && root.querySelectorAll ? root : document;
    scope.querySelectorAll('[data-jdp]').forEach(guardPersianInputValue);
  }

  function ensurePersianInputDisplay(input) {
    if (!input || !input.value || !usesPersianDigits()) return;
    var persian = toPersianDigits(toAsciiDigits(input.value));
    if (persian !== input.value) {
      mhJdpSetValue(input, persian);
    }
  }

  function withAsciiForPlugin(input, fn) {
    if (!input) return fn();
    var original = input.value;
    var ascii = toAsciiDigits(original);
    var changed = ascii !== original;
    if (changed) mhJdpSetValue(input, ascii);
    try {
      return fn();
    } finally {
      if (changed) mhJdpSetValue(input, original);
    }
  }

  function patchJalaliShow() {
    if (!window.jalaliDatepicker) return;
    var show = window.jalaliDatepicker.show;
    if (typeof show !== 'function' || show.__mhAsciiWrapped) return;

    window.jalaliDatepicker.show = function (input) {
      var result;
      activeJdpInput = input || null;
      withAsciiForPlugin(input, function () {
        result = show.call(this, input);
        enhanceAllNow();
        scheduleReposition(input);
      });
      ensurePersianInputDisplay(input);
      return result;
    };
    window.jalaliDatepicker.show.__mhAsciiWrapped = true;

    var hide = window.jalaliDatepicker.hide;
    if (typeof hide === 'function' && !hide.__mhPersianWrapped) {
      window.jalaliDatepicker.hide = function () {
        var input = activeJdpInput;
        var result = hide.call(this);
        if (input) ensurePersianInputDisplay(input);
        activeJdpInput = null;
        resetJdpContainerStyles();
        resetJdpOverlayStyles();
        return result;
      };
      window.jalaliDatepicker.hide.__mhPersianWrapped = true;
    }
  }

  function isJdpOpenTarget(target) {
    if (!target || target.nodeType !== 1) return false;
    if (target.matches && target.matches('[data-jdp]')) return true;
    if (target.closest && target.closest('.mh-input-icon--calendar')) return true;
    if (target.closest && target.closest('jdp-container')) return true;
    if (target.closest && target.closest('.mh-jdp-select')) return true;
    return false;
  }

  function resolveJdpInput(target) {
    if (!target || target.nodeType !== 1) return null;
    if (target.matches && target.matches('[data-jdp]')) return target;
    var wrap = target.closest && target.closest('.mh-input-icon--calendar');
    if (wrap) return wrap.querySelector('[data-jdp]');
    return null;
  }

  function resetJdpContainerStyles() {
    var container = document.querySelector('jdp-container');
    if (!container) return;
    container.style.visibility = '';
    container.style.display = '';
    container.style.opacity = '';
    container.style.position = '';
    container.style.left = '';
    container.style.right = '';
    container.style.top = '';
    container.style.bottom = '';
    container.style.width = '';
    container.style.maxWidth = '';
    container.style.transform = '';
    container.style.zIndex = '';
    container.classList.remove('mh-jdp-picker-open');
  }

  function resetJdpOverlayStyles() {
    var overlay = document.querySelector('jdp-overlay');
    if (!overlay) return;
    overlay.style.display = '';
    overlay.style.visibility = '';
    overlay.style.zIndex = '';
  }

  function forceHideJdp() {
    if (window.jalaliDatepicker && typeof window.jalaliDatepicker.hide === 'function') {
      window.jalaliDatepicker.hide();
    }
    resetJdpContainerStyles();
    resetJdpOverlayStyles();
    activeJdpInput = null;
  }

  function isConnectedJdpInput(input) {
    return !!(input && input.isConnected && input.matches && input.matches('[data-jdp]'));
  }

  function syncJdpOverlay() {
    var overlay = document.querySelector('jdp-overlay');
    if (!overlay) return;
    if (isMobileJdpViewport()) {
      overlay.style.display = 'block';
      overlay.style.visibility = 'visible';
      overlay.style.zIndex = '2590';
    }
  }

  function repositionJdpContainer(input) {
    var container = document.querySelector('jdp-container');
    if (!container) return;
    if (!isConnectedJdpInput(input)) {
      forceHideJdp();
      return;
    }

    container.style.visibility = 'visible';
    container.style.display = 'grid';
    container.style.opacity = '1';
    container.style.zIndex = '2600';

    if (isMobileJdpViewport()) {
      container.style.position = 'fixed';
      container.style.left = '0';
      container.style.right = '0';
      container.style.bottom = '0';
      container.style.top = 'auto';
      container.style.width = '100%';
      container.style.maxWidth = '100%';
      container.style.transform = 'none';
      syncJdpOverlay();
      return;
    }

    var rect = input.getBoundingClientRect();
    var gap = 8;
    var width = container.offsetWidth || 320;
    var height = container.offsetHeight || 360;
    var left = rect.left;
    var top = rect.bottom + gap;
    if (left + width > window.innerWidth - gap) {
      left = Math.max(gap, window.innerWidth - width - gap);
    }
    if (top + height > window.innerHeight - gap) {
      top = Math.max(gap, rect.top - height - gap);
    }
    container.style.position = 'fixed';
    container.style.left = left + 'px';
    container.style.right = 'auto';
    container.style.bottom = 'auto';
    container.style.top = top + 'px';
    container.style.width = '';
    container.style.maxWidth = '';
    container.style.transform = 'none';
  }

  function scheduleReposition(input) {
    if (!isConnectedJdpInput(input)) return;
    window.requestAnimationFrame(function () {
      if (!isConnectedJdpInput(input)) {
        forceHideJdp();
        return;
      }
      repositionJdpContainer(input);
    });
    window.setTimeout(function () {
      if (!isConnectedJdpInput(input)) {
        forceHideJdp();
        return;
      }
      repositionJdpContainer(input);
      ensurePersianInputDisplay(input);
    }, 320);
  }

  function openJdpForInput(input) {
    if (!input || !window.jalaliDatepicker || typeof window.jalaliDatepicker.show !== 'function') return;
    if (typeof input.scrollIntoView === 'function') {
      input.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    }
    window.jalaliDatepicker.show(input);
  }

  function patchJalaliBodyClick() {
    var previousHandler = document.body.onclick;
    if (previousHandler && previousHandler.__mhJdpWrapper) {
      previousHandler = previousHandler.__mhJdpPrevious;
    }

    function wrapper(event) {
      if (isJdpOpenTarget(event.target)) return;
      var inner = wrapper.__mhJdpPrevious;
      if (typeof inner === 'function') {
        return inner.call(this, event);
      }
    }

    wrapper.__mhJdpWrapper = true;
    wrapper.__mhJdpPrevious = previousHandler;
    document.body.onclick = wrapper;
  }

  function onJdpPointerDown(event) {
    var input = resolveJdpInput(event.target);
    if (!input) return;
    event.preventDefault();
    event.stopPropagation();
    if (document.activeElement !== input) {
      input.focus({ preventScroll: true });
    }
    openJdpForInput(input);
  }

  function onJdpClick(event) {
    var input = resolveJdpInput(event.target);
    if (!input) return;
    event.preventDefault();
    event.stopPropagation();
    openJdpForInput(input);
  }

  function onJdpKeydown(event) {
    var target = event.target;
    if (!target || !target.matches || !target.matches('[data-jdp]')) return;
    if (event.key !== 'Enter' && event.key !== ' ' && event.key !== 'ArrowDown') return;
    event.preventDefault();
    openJdpForInput(target);
  }

  function onJdpInputChange(event) {
    var target = event.target;
    if (!target || !target.matches || !target.matches('[data-jdp]')) return;
    ensurePersianInputDisplay(target);
  }

  function onJdpInputInput(event) {
    onJdpInputChange(event);
  }

  function onJdpCalendarPick(event) {
    var target = event.target;
    if (!target || !target.closest || !target.closest('jdp-container')) return;
    if (!target.closest('.jdp-day, .jdp-btn-today, .jdp-btn-empty')) return;
    window.setTimeout(function () {
      document.querySelectorAll('[data-jdp]').forEach(ensurePersianInputDisplay);
    }, 0);
  }

  function bindJdpOpenHandlers() {
    if (window.__mhJdpOpenHandlersBound) return;
    document.addEventListener('mousedown', onJdpPointerDown, true);
    document.addEventListener('click', onJdpClick, true);
    document.addEventListener('touchstart', onJdpPointerDown, { capture: true, passive: false });
    window.__mhJdpOpenHandlersBound = true;
  }

  function closeMenu(wrap) {
    if (!wrap) return;
    wrap.classList.remove(OPEN_CLASS);
    var menu = getWrapMenu(wrap);
    if (menu) {
      menu.hidden = true;
      unmountMenuPortal(wrap, menu);
    }
    var trigger = wrap.querySelector('.mh-jdp-select__trigger');
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
    if (activeMenu === wrap) activeMenu = null;
  }

  function closeAll() {
    document.querySelectorAll('.' + WRAP_CLASS + '.' + OPEN_CLASS).forEach(closeMenu);
  }

  function selectedLabel(select) {
    var opt = select.options[select.selectedIndex];
    return opt ? opt.textContent : '';
  }

  function rebuildMenu(wrap, select) {
    var menu = getWrapMenu(wrap);
    if (!menu) return;
    menu.innerHTML = '';
    Array.prototype.forEach.call(select.options, function (opt) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'mh-jdp-select__option';
      btn.setAttribute('role', 'option');
      btn.dataset.value = opt.value;
      btn.textContent = opt.textContent;
      if (opt.selected) {
        btn.classList.add('is-selected');
        btn.setAttribute('aria-selected', 'true');
      } else {
        btn.setAttribute('aria-selected', 'false');
      }
      btn.addEventListener('click', function (event) {
        event.preventDefault();
        event.stopPropagation();
        if (select.value !== opt.value) {
          select.value = opt.value;
          select.dispatchEvent(new Event('change', { bubbles: true }));
        }
        closeMenu(wrap);
      });
      menu.appendChild(btn);
    });
  }

  function openMenu(wrap) {
    closeAll();
    var menu = getWrapMenu(wrap);
    var trigger = wrap.querySelector('.mh-jdp-select__trigger');
    var select = wrap.querySelector('select');
    if (!menu || !select) return;
    rebuildMenu(wrap, select);
    menu.hidden = false;
    wrap.classList.add(OPEN_CLASS);
    if (trigger) trigger.setAttribute('aria-expanded', 'true');
    activeMenu = wrap;
    mountMenuPortal(wrap, menu);
    var selected = menu.querySelector('.is-selected');
    if (selected && typeof selected.scrollIntoView === 'function') {
      selected.scrollIntoView({ block: 'nearest' });
    }
  }

  function tagNativeSelect(select) {
    if (!select || select.tagName !== 'SELECT') return;
    var kind = select.closest('.jdp-year') ? 'year' : 'month';
    if (!select.id) {
      select.id = 'mh-jdp-' + kind + '-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    }
    if (!select.name) {
      select.name = select.id;
    }
    select.setAttribute('autocomplete', 'off');
  }

  function enhanceSelect(select) {
    if (!select || select.tagName !== 'SELECT') return;
    tagNativeSelect(select);

    var existing = select.closest('.' + WRAP_CLASS);
    if (existing) {
      var trigger = existing.querySelector('.mh-jdp-select__trigger');
      if (trigger) trigger.textContent = selectedLabel(select);
      return;
    }

    var wrap = document.createElement('div');
    wrap.className = WRAP_CLASS;
    wrap.dataset.mhJdpKind = select.closest('.jdp-year') ? 'year' : 'month';

    var triggerBtn = document.createElement('button');
    triggerBtn.type = 'button';
    triggerBtn.className = 'mh-jdp-select__trigger';
    triggerBtn.setAttribute('aria-haspopup', 'listbox');
    triggerBtn.setAttribute('aria-expanded', 'false');
    triggerBtn.textContent = selectedLabel(select);

    var menu = document.createElement('div');
    menu.className = 'mh-jdp-select__menu';
    menu.setAttribute('role', 'listbox');
    menu.hidden = true;

    select.classList.add('mh-jdp-select__native');
    select.setAttribute('aria-hidden', 'true');
    select.tabIndex = -1;
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(triggerBtn);
    wrap.appendChild(menu);
    wrap.appendChild(select);
    wrap._mhJdpMenu = menu;

    triggerBtn.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      if (wrap.classList.contains(OPEN_CLASS)) {
        closeMenu(wrap);
      } else {
        openMenu(wrap);
      }
    });

    select.addEventListener('change', function () {
      triggerBtn.textContent = selectedLabel(select);
    });
  }

  function enhanceContainer(container) {
    if (!container || container.tagName !== 'JDP-CONTAINER') return;
    container.querySelectorAll('.jdp-month select, .jdp-year select').forEach(enhanceSelect);
  }

  function enhanceAll() {
    document.querySelectorAll('jdp-container').forEach(enhanceContainer);
  }

  function enhanceAllNow() {
    if (enhanceTimer) {
      window.clearTimeout(enhanceTimer);
      enhanceTimer = null;
    }
    enhanceAll();
  }

  function scheduleEnhance() {
    if (enhanceTimer) window.clearTimeout(enhanceTimer);
    enhanceTimer = window.setTimeout(function () {
      enhanceTimer = null;
      window.requestAnimationFrame(function () {
        enhanceAll();
      });
    }, 0);
  }

  function shouldWatchMutation(mutation) {
    var nodes = mutation.addedNodes;
    for (var i = 0; i < nodes.length; i++) {
      var node = nodes[i];
      if (node.nodeType !== 1) continue;
      if (node.tagName === 'JDP-CONTAINER') return true;
      if (node.querySelector && node.querySelector('jdp-container')) return true;
      if (node.matches && (node.matches('.jdp-year select') || node.matches('.jdp-month select'))) {
        return true;
      }
    }
    return false;
  }

  function onDocClick(event) {
    if (!activeMenu) return;
    if (activeMenu.contains(event.target)) return;
    var menu = getWrapMenu(activeMenu);
    if (menu && menu.contains(event.target)) return;
    closeMenu(activeMenu);
  }

  function onKeydown(event) {
    if (event.key === 'Escape') closeAll();
  }

  function bootJalaliPicker() {
    window.__mhJdpPersianDigits = true;
    patchJalaliShow();
    patchJalaliBodyClick();
    bindJdpOpenHandlers();
    bindPersianInputGuards(document);
    scheduleEnhance();
  }

  window.patchMhJalaliBodyClick = patchJalaliBodyClick;
  window.bootMhJalaliPicker = bootJalaliPicker;

  function start() {
    window.__mhJdpPersianDigits = true;
    bindJdpOpenHandlers();
    bindPersianInputGuards(document);
    scheduleEnhance();

    if (window.__mhJdpSelectObserver) return;

    var observer = new MutationObserver(function (mutations) {
      var watch = false;
      for (var i = 0; i < mutations.length; i++) {
        var mutation = mutations[i];
        if (shouldWatchMutation(mutation)) {
          watch = true;
        }
        var removed = mutation.removedNodes;
        for (var r = 0; r < removed.length; r++) {
          var removedNode = removed[r];
          if (removedNode.nodeType !== 1) continue;
          if (
            (activeJdpInput && (removedNode === activeJdpInput || (removedNode.contains && removedNode.contains(activeJdpInput))))
            || (removedNode.matches && removedNode.matches('[data-jdp]'))
            || (removedNode.querySelector && removedNode.querySelector('[data-jdp]'))
          ) {
            forceHideJdp();
            break;
          }
        }
        var nodes = mutation.addedNodes;
        for (var j = 0; j < nodes.length; j++) {
          var node = nodes[j];
          if (node.nodeType !== 1) continue;
          if (node.matches && node.matches('[data-jdp]')) {
            guardPersianInputValue(node);
          } else if (node.querySelectorAll) {
            bindPersianInputGuards(node);
          }
        }
      }
      if (watch) scheduleEnhance();
    });

    observer.observe(document.body, { childList: true, subtree: true });
    window.__mhJdpSelectObserver = observer;
    document.addEventListener('click', onDocClick, true);
    document.addEventListener('keydown', onKeydown, true);
    document.addEventListener('keydown', onJdpKeydown, true);
    document.addEventListener('change', onJdpInputChange, true);
    document.addEventListener('input', onJdpInputInput, true);
    document.addEventListener('click', onJdpCalendarPick, true);
    window.addEventListener('resize', function () {
      syncOpenMenuPosition();
      var input = activeJdpInput || document.activeElement;
      if (!isConnectedJdpInput(input)) {
        forceHideJdp();
        return;
      }
      repositionJdpContainer(input);
    }, true);
    window.addEventListener('scroll', function () {
      syncOpenMenuPosition();
      var input = activeJdpInput || document.activeElement;
      if (!isConnectedJdpInput(input)) {
        forceHideJdp();
        return;
      }
      repositionJdpContainer(input);
    }, true);
  }

  window.mhHideJalaliPicker = forceHideJdp;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }

  window.initMhJalaliSelectSkin = function () {
    bootJalaliPicker();
  };
})();
