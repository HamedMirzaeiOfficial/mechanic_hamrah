(function () {
  'use strict';

  var FA = '۰۱۲۳۴۵۶۷۸۹';
  var EN = '0123456789';
  var ARABIC = '٠١٢٣٤٥٦٧٨٩';
  var SKIP_SELECTOR = [
    'script',
    'style',
    'noscript',
    'code',
    'pre',
    'kbd',
    'samp',
    'textarea',
    'input',
    'select',
    'option',
    'svg',
    '[data-mh-keep-latin]',
    '.mh-keep-latin',
  ].join(',');

  function toPersianDigits(value) {
    return String(value == null ? '' : value).replace(/[0-9]/g, function (d) {
      return FA[d];
    });
  }

  function toEnglishDigits(value) {
    return String(value == null ? '' : value).replace(/[۰-۹٠-٩]/g, function (ch) {
      var i = FA.indexOf(ch);
      if (i >= 0) return String(i);
      var j = ARABIC.indexOf(ch);
      return j >= 0 ? String(j) : ch;
    });
  }

  function isUsernameField(el) {
    if (!el || !el.getAttribute) return false;
    var name = String(el.getAttribute('name') || '').toLowerCase();
    var id = String(el.id || '').toLowerCase();
    var ac = String(el.getAttribute('autocomplete') || '').toLowerCase();
    if (ac === 'username' || ac.indexOf('username') !== -1) return true;
    if (name === 'username' || name === 'user_name' || name === 'user' || name === 'login') return true;
    if (id === 'username' || id.indexOf('username') !== -1) return true;
    if (el.closest && el.closest('[data-mh-keep-latin], .mh-keep-latin')) return true;
    return false;
  }

  function shouldSkipElement(el) {
    if (!el || el.nodeType !== 1) return true;
    if (el.closest && el.closest(SKIP_SELECTOR)) return true;
    if (el.isContentEditable) return true;
    return false;
  }

  function convertTextNode(node) {
    var text = node.nodeValue;
    if (!text || !/[0-9]/.test(text)) return;
    var parent = node.parentElement;
    if (shouldSkipElement(parent)) return;
    node.nodeValue = toPersianDigits(text);
  }

  function convertTree(root) {
    if (!root) return;
    if (root.nodeType === 3) {
      convertTextNode(root);
      return;
    }
    if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
    if (root.nodeType === 1 && shouldSkipElement(root)) return;

    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        if (!node.nodeValue || !/[0-9]/.test(node.nodeValue)) {
          return NodeFilter.FILTER_REJECT;
        }
        var parent = node.parentElement;
        if (shouldSkipElement(parent)) {
          return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      },
    });

    var current = walker.nextNode();
    while (current) {
      current.nodeValue = toPersianDigits(current.nodeValue);
      current = walker.nextNode();
    }
  }

  function convertPlaceholders(root) {
    (root || document).querySelectorAll('input[placeholder], textarea[placeholder]').forEach(function (el) {
      if (isUsernameField(el) || el.type === 'password' || el.type === 'email') return;
      if (el.closest && el.closest('[data-mh-keep-latin], .mh-keep-latin')) return;
      var ph = el.getAttribute('placeholder');
      if (ph && /[0-9]/.test(ph)) {
        el.setAttribute('placeholder', toPersianDigits(ph));
      }
    });
  }

  function normalizeFormForSubmit(form) {
    if (!form || !form.querySelectorAll) return;
    form.querySelectorAll('input, textarea').forEach(function (el) {
      if (!el || el.disabled) return;
      var type = String(el.type || '').toLowerCase();
      if (type === 'password' || type === 'file' || type === 'hidden' && el.name === 'csrfmiddlewaretoken') {
        if (type === 'password') return;
      }
      if (isUsernameField(el)) return;
      if (type === 'password' || type === 'email') return;
      if (!el.value || !/[۰-۹٠-٩]/.test(el.value)) return;
      el.value = toEnglishDigits(el.value);
    });
  }

  function boot() {
    convertTree(document.body);
    convertPlaceholders(document);

    if (window.MutationObserver) {
      var scheduled = false;
      var observer = new MutationObserver(function (mutations) {
        if (scheduled) return;
        scheduled = true;
        window.requestAnimationFrame(function () {
          scheduled = false;
          mutations.forEach(function (mutation) {
            mutation.addedNodes.forEach(function (node) {
              convertTree(node);
              if (node.nodeType === 1) convertPlaceholders(node);
            });
          });
        });
      });
      observer.observe(document.body, { childList: true, subtree: true });
    }

    document.addEventListener(
      'submit',
      function (event) {
        normalizeFormForSubmit(event.target);
      },
      true
    );
  }

  window.mhPersianDigits = {
    toPersian: toPersianDigits,
    toEnglish: toEnglishDigits,
    convertTree: convertTree,
    isUsernameField: isUsernameField,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
