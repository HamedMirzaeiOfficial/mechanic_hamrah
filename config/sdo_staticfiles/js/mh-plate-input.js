(function () {
    const PERSIAN_DIGITS = '۰۱۲۳۴۵۶۷۸۹';
    const ARABIC_DIGITS = '٠١٢٣٤٥٦٧٨٩';

    function toAsciiDigits(value) {
        return String(value || '')
            .split('')
            .map((ch) => {
                const p = PERSIAN_DIGITS.indexOf(ch);
                if (p >= 0) return String(p);
                const a = ARABIC_DIGITS.indexOf(ch);
                if (a >= 0) return String(a);
                return ch;
            })
            .join('')
            .replace(/[^\d]/g, '');
    }

    function syncHidden(root) {
        const hidden = root.querySelector('.mh-plate-input__hidden');
        const series = toAsciiDigits(root.querySelector('[data-part="series"]')?.value);
        const letter = (root.querySelector('[data-part="letter"]')?.value || '').trim();
        const mid = toAsciiDigits(root.querySelector('[data-part="mid"]')?.value);
        const iran = toAsciiDigits(root.querySelector('[data-part="iran"]')?.value);

        if (series.length === 2 && letter && mid.length === 3 && iran.length === 2) {
            hidden.value = `${series}${letter}${mid}-${iran}`;
        } else {
            hidden.value = '';
        }
    }

    function fillParts(root, value) {
        const match = String(value || '').match(/^(\d{2})(.)(\d{3})-?(\d{2})$/);
        if (!match) return;

        const series = root.querySelector('[data-part="series"]');
        const letter = root.querySelector('[data-part="letter"]');
        const mid = root.querySelector('[data-part="mid"]');
        const iran = root.querySelector('[data-part="iran"]');

        if (series) series.value = match[1];
        if (letter) letter.value = match[2];
        if (mid) mid.value = match[3];
        if (iran) iran.value = match[4];
    }

    function focusNext(root, current) {
        const order = ['series', 'letter', 'mid', 'iran'];
        const idx = order.indexOf(current.dataset.part);
        if (idx < 0 || idx >= order.length - 1) return;
        const next = root.querySelector(`[data-part="${order[idx + 1]}"]`);
        next?.focus();
        if (next?.select) next.select();
    }

    function focusPrev(root, current) {
        const order = ['series', 'letter', 'mid', 'iran'];
        const idx = order.indexOf(current.dataset.part);
        if (idx <= 0) return;
        const prev = root.querySelector(`[data-part="${order[idx - 1]}"]`);
        prev?.focus();
        if (prev?.select) prev.select();
    }

    function bindNumericInput(root, input) {
        input.addEventListener('input', () => {
            const max = Number(input.maxLength) || 0;
            const digits = toAsciiDigits(input.value).slice(0, max);
            input.value = digits;
            syncHidden(root);
            if (digits.length >= max) {
                focusNext(root, input);
            }
        });

        input.addEventListener('keydown', (event) => {
            if (event.key === 'Backspace' && !input.value) {
                event.preventDefault();
                focusPrev(root, input);
            }
        });
    }

    function initPlateInput(root) {
        if (!root || root.dataset.mhPlateReady === '1') return;
        root.dataset.mhPlateReady = '1';

        const hidden = root.querySelector('.mh-plate-input__hidden');
        fillParts(root, hidden?.value);

        root.querySelectorAll('[data-part="series"], [data-part="mid"], [data-part="iran"]').forEach((input) => {
            bindNumericInput(root, input);
        });

        const letter = root.querySelector('[data-part="letter"]');
        letter?.addEventListener('change', () => {
            syncHidden(root);
            if (letter.value) focusNext(root, letter);
        });

        syncHidden(root);
    }

    function initAllPlateInputs(scope) {
        (scope || document).querySelectorAll('[data-mh-plate-input]').forEach(initPlateInput);
    }

    window.initMhPlateInputs = initAllPlateInputs;
    document.addEventListener('DOMContentLoaded', () => initAllPlateInputs());
})();
