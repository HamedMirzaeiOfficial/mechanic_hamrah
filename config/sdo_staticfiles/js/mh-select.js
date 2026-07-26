(function () {
    const OPEN_CLASS = 'is-open';
    const ENHANCED_CLASS = 'mh-select--enhanced';

    function setOpenState(wrap, isOpen) {
        wrap.classList.toggle(OPEN_CLASS, isOpen);
        var trigger = wrap.querySelector('.mh-select-trigger');
        if (trigger) trigger.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        var group = wrap.closest('.mh-form-group');
        if (group) group.classList.toggle('is-select-open', isOpen);
        var form = wrap.closest('.mh-calculator-form, .mh-form');
        if (form) form.classList.toggle('has-select-open', isOpen);
        var cardBody = wrap.closest('.mh-card-body');
        if (cardBody) cardBody.classList.toggle('has-select-open', isOpen);
    }

    function closeAll(except) {
        document.querySelectorAll('.' + ENHANCED_CLASS + '.' + OPEN_CLASS).forEach(function (wrap) {
            if (wrap !== except) {
                setOpenState(wrap, false);
            }
        });
    }

    function getSelectedOption(select) {
        return select.options[select.selectedIndex] || null;
    }

    function syncTrigger(select, trigger) {
        var opt = getSelectedOption(select);
        var label = trigger.querySelector('.mh-select-trigger__label');
        if (label) {
            if (isRatingSelect(select)) {
                label.innerHTML = '';
                if (opt && opt.value) {
                    var stars = document.createElement('span');
                    stars.className = 'mh-rating-option__stars mh-rating-option__stars--trigger';
                    stars.setAttribute('aria-hidden', 'true');
                    stars.innerHTML = renderStarIcons(opt.value);
                    label.appendChild(stars);
                    var txt = document.createElement('span');
                    txt.className = 'mh-rating-option__label';
                    txt.textContent = getRatingLabel(opt);
                    label.appendChild(txt);
                } else {
                    label.textContent = opt ? getRatingLabel(opt) : '';
                }
            } else {
                label.textContent = opt ? opt.textContent : '';
            }
        }
        trigger.disabled = select.disabled;
        trigger.setAttribute('aria-disabled', select.disabled ? 'true' : 'false');
    }

    function renderStarIcons(count, max) {
        max = max || 5;
        var filled = Math.max(0, Math.min(max, parseInt(count, 10) || 0));
        var html = '';
        for (var i = 1; i <= max; i += 1) {
            html += '<i class="fa' + (i <= filled ? 's' : 'r') + ' fa-star"></i>';
        }
        return html;
    }

    function getRatingLabel(opt) {
        if (!opt) return '';
        if (opt.dataset.label) return opt.dataset.label;
        var parts = String(opt.textContent || '').split('—');
        return (parts.length > 1 ? parts[parts.length - 1] : opt.textContent).trim();
    }

    function isRatingSelect(select) {
        var wrap = select.closest('.mh-select');
        return !!(wrap && wrap.classList.contains('mh-select--rating'));
    }

    function buildOptionList(select, menu, trigger) {
        menu.innerHTML = '';
        var ratingMode = isRatingSelect(select);
        if (ratingMode) {
            menu.classList.add('mh-select-menu--rating');
        } else {
            menu.classList.remove('mh-select-menu--rating');
        }

        Array.from(select.options).forEach(function (opt) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'mh-select-option';
            if (ratingMode) btn.classList.add('mh-rating-option');
            btn.dataset.value = opt.value;
            btn.setAttribute('role', 'option');
            btn.setAttribute('aria-selected', opt.selected ? 'true' : 'false');

            var text = document.createElement('span');
            text.className = 'mh-select-option__text';

            if (ratingMode) {
                if (!opt.value) {
                    btn.classList.add('mh-rating-option--placeholder');
                    text.textContent = getRatingLabel(opt);
                } else {
                    btn.dataset.stars = opt.value;
                    var stars = document.createElement('span');
                    stars.className = 'mh-rating-option__stars';
                    stars.setAttribute('aria-hidden', 'true');
                    stars.innerHTML = renderStarIcons(opt.value);
                    btn.appendChild(stars);
                    text.textContent = getRatingLabel(opt);
                }
            } else {
                text.textContent = opt.textContent;
            }

            btn.appendChild(text);

            if (opt.selected) {
                btn.classList.add('is-selected');
                var check = document.createElement('span');
                check.className = 'mh-select-option__check';
                check.setAttribute('aria-hidden', 'true');
                check.innerHTML = '<i class="fas fa-check"></i>';
                btn.appendChild(check);
            }

            if (opt.disabled) {
                btn.disabled = true;
                btn.classList.add('is-disabled');
            }

            menu.appendChild(btn);
        });
        syncTrigger(select, trigger);
    }

    function setValue(select, menu, trigger, wrap, value) {
        select.value = value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        buildOptionList(select, menu, trigger);
        setOpenState(wrap, false);
        trigger.focus();
    }

    function enhanceSelect(select) {
        if (select.tagName !== 'SELECT') return;
        var wrap = select.closest('.mh-select');
        if (!wrap || wrap.classList.contains(ENHANCED_CLASS) || select.dataset.mhSelectSkip !== undefined) {
            return;
        }

        wrap.classList.add(ENHANCED_CLASS);
        select.classList.add('mh-select-native');

        var trigger = document.createElement('button');
        trigger.type = 'button';
        trigger.className = 'mh-select-trigger mh-form-control';
        trigger.setAttribute('aria-haspopup', 'listbox');
        trigger.setAttribute('aria-expanded', 'false');
        if (select.id) {
            trigger.setAttribute('aria-labelledby', select.id + '-label');
        }

        var triggerLabel = document.createElement('span');
        triggerLabel.className = 'mh-select-trigger__label';
        trigger.appendChild(triggerLabel);

        var menu = document.createElement('div');
        menu.className = 'mh-select-menu';
        menu.setAttribute('role', 'listbox');
        if (select.id) menu.setAttribute('aria-labelledby', select.id);

        var chevron = wrap.querySelector('.mh-select__chevron');
        wrap.insertBefore(trigger, chevron);
        wrap.insertBefore(menu, chevron);

        buildOptionList(select, menu, trigger);

        trigger.addEventListener('click', function () {
            if (select.disabled) return;
            var willOpen = !wrap.classList.contains(OPEN_CLASS);
            closeAll(wrap);
            setOpenState(wrap, willOpen);
            if (willOpen) {
                var selected = menu.querySelector('.mh-select-option.is-selected:not(.mh-rating-option--placeholder)');
                (selected || menu.querySelector('.mh-select-option:not(.mh-rating-option--placeholder)'))?.focus();
            }
        });

        menu.addEventListener('click', function (event) {
            var btn = event.target.closest('.mh-select-option');
            if (!btn || btn.disabled) return;
            setValue(select, menu, trigger, wrap, btn.dataset.value);
        });

        menu.addEventListener('keydown', function (event) {
            var options = Array.from(menu.querySelectorAll('.mh-select-option:not(:disabled)'));
            var current = document.activeElement;
            var index = options.indexOf(current);

            if (event.key === 'ArrowDown') {
                event.preventDefault();
                var next = options[Math.min(index + 1, options.length - 1)] || options[0];
                next?.focus();
            } else if (event.key === 'ArrowUp') {
                event.preventDefault();
                var prev = options[Math.max(index - 1, 0)] || options[options.length - 1];
                prev?.focus();
            } else if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                if (current && current.classList.contains('mh-select-option')) {
                    setValue(select, menu, trigger, wrap, current.dataset.value);
                }
            } else if (event.key === 'Escape') {
                event.preventDefault();
                setOpenState(wrap, false);
                trigger.focus();
            }
        });

        select.addEventListener('change', function () {
            buildOptionList(select, menu, trigger);
        });

        var observer = new MutationObserver(function () {
            buildOptionList(select, menu, trigger);
        });
        observer.observe(select, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ['selected', 'disabled'],
        });

        wrap._mhSelectObserver = observer;
    }

    function refreshSelect(select) {
        if (!select || select.tagName !== 'SELECT') return;
        var wrap = select.closest('.' + ENHANCED_CLASS);
        if (!wrap) {
            enhanceSelect(select);
            return;
        }
        var trigger = wrap.querySelector('.mh-select-trigger');
        var menu = wrap.querySelector('.mh-select-menu');
        buildOptionList(select, menu, trigger);
    }

    document.addEventListener('click', function (event) {
        if (!event.target.closest('.' + ENHANCED_CLASS)) {
            closeAll();
        }
    });

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') closeAll();
    });

    function init(root) {
        var scope = root || document;
        scope.querySelectorAll('.mh-select select').forEach(enhanceSelect);
    }

    window.mhEnhanceSelects = init;
    window.mhRefreshSelect = refreshSelect;

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () { init(); });
    } else {
        init();
    }
})();
