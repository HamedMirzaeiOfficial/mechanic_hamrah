/**
 * Mechanic Hamrah — themed month/year selects for jalaliDatepicker.
 * Native <select> popups ignore CSS on many browsers; this replaces them.
 */
(function () {
  'use strict';

  var WRAP_CLASS = 'mh-jdp-select';
  var OPEN_CLASS = 'is-open';
  var activeMenu = null;

  function closeMenu(wrap) {
    if (!wrap) return;
    wrap.classList.remove(OPEN_CLASS);
    var menu = wrap.querySelector('.mh-jdp-select__menu');
    if (menu) menu.hidden = true;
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
    var menu = wrap.querySelector('.mh-jdp-select__menu');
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
    var menu = wrap.querySelector('.mh-jdp-select__menu');
    var trigger = wrap.querySelector('.mh-jdp-select__trigger');
    var select = wrap.querySelector('select');
    if (!menu || !select) return;
    rebuildMenu(wrap, select);
    menu.hidden = false;
    wrap.classList.add(OPEN_CLASS);
    if (trigger) trigger.setAttribute('aria-expanded', 'true');
    activeMenu = wrap;
    var selected = menu.querySelector('.is-selected');
    if (selected && typeof selected.scrollIntoView === 'function') {
      selected.scrollIntoView({ block: 'nearest' });
    }
  }

  function enhanceSelect(select) {
    if (!select) return;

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
    select.parentNode.insertBefore(wrap, select);
    wrap.appendChild(triggerBtn);
    wrap.appendChild(menu);
    wrap.appendChild(select);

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
    if (!container) return;
    container.querySelectorAll('.jdp-month select, .jdp-year select').forEach(enhanceSelect);
  }

  function enhanceAll() {
    document.querySelectorAll('jdp-container').forEach(enhanceContainer);
  }

  function onDocClick(event) {
    if (!activeMenu) return;
    if (activeMenu.contains(event.target)) return;
    closeMenu(activeMenu);
  }

  function onKeydown(event) {
    if (event.key === 'Escape') closeAll();
  }

  function start() {
    enhanceAll();
    if (window.__mhJdpSelectObserver) return;
    var scheduled = false;
    var observer = new MutationObserver(function () {
      if (scheduled) return;
      scheduled = true;
      window.requestAnimationFrame(function () {
        scheduled = false;
        enhanceAll();
      });
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
    window.__mhJdpSelectObserver = observer;
    document.addEventListener('click', onDocClick, true);
    document.addEventListener('keydown', onKeydown, true);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }

  window.initMhJalaliSelectSkin = start;
})();
