(function () {
    const SIDEBAR_SCROLL_KEY = 'mh_sidebar_nav_scroll';

    function getScrollOffset() {
        const topbar = document.querySelector('.mh-topbar');
        const header = document.getElementById('mhHeader');
        const base = topbar?.offsetHeight || header?.offsetHeight || 72;
        return base + 20;
    }

    function scrollSidebarActiveIntoView() {
        const nav = document.getElementById('mhSidebarNav');
        const active = nav?.querySelector('a.active');
        if (!nav || !active) return;

        const navRect = nav.getBoundingClientRect();
        const activeRect = active.getBoundingClientRect();
        if (activeRect.top < navRect.top + 8 || activeRect.bottom > navRect.bottom - 8) {
            active.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        }
    }

    function bindSidebarScrollMemory() {
        const nav = document.getElementById('mhSidebarNav');
        if (!nav || nav.dataset.mhScrollMemory === '1') return;
        nav.dataset.mhScrollMemory = '1';

        try {
            const saved = sessionStorage.getItem(SIDEBAR_SCROLL_KEY);
            if (saved) {
                nav.scrollTop = parseInt(saved, 10) || 0;
            }
        } catch (e) {}

        nav.addEventListener('scroll', () => {
            try {
                sessionStorage.setItem(SIDEBAR_SCROLL_KEY, String(nav.scrollTop));
            } catch (e) {}
        }, { passive: true });

        nav.querySelectorAll('a[href]').forEach((link) => {
            link.addEventListener('click', () => {
                try {
                    sessionStorage.setItem(SIDEBAR_SCROLL_KEY, String(nav.scrollTop));
                } catch (e) {}
            });
        });
    }

    function initScrollSpy(config) {
        const links = Array.from(document.querySelectorAll(config.linksSelector));
        const sections = Array.from(document.querySelectorAll(config.sectionsSelector));
        if (!links.length || !sections.length) return null;

        const sectionKeys = sections.map((section) => (
            section.dataset.mhScrollSection || section.id
        ));

        function setActive(key) {
            links.forEach((link) => {
                const linkKey = link.dataset.mhScrollSpy || link.dataset.mhSectionNav;
                link.classList.toggle('active', linkKey === key);
            });
            if (config.onActive) config.onActive(key);
        }

        function pickActiveFromScroll() {
            const offset = getScrollOffset();
            let current = config.defaultKey || sectionKeys[0];
            let bestTop = -Infinity;

            sections.forEach((section, index) => {
                const rect = section.getBoundingClientRect();
                const key = sectionKeys[index];
                if (rect.top - offset <= 1 && rect.top > bestTop) {
                    bestTop = rect.top;
                    current = key;
                }
            });

            if (window.scrollY < 80) {
                current = config.defaultKey || sectionKeys[0];
            }

            setActive(current);
        }

        const observer = new IntersectionObserver((entries) => {
            if (window.scrollY < 80 && config.defaultKey) {
                setActive(config.defaultKey);
                return;
            }

            const visible = entries
                .filter((entry) => entry.isIntersecting)
                .sort((a, b) => b.intersectionRatio - a.intersectionRatio);

            if (visible.length) {
                const key = visible[0].target.dataset.mhScrollSection || visible[0].target.id;
                setActive(key);
                return;
            }

            pickActiveFromScroll();
        }, {
            root: null,
            rootMargin: `-${getScrollOffset()}px 0px -62% 0px`,
            threshold: [0, 0.15, 0.35, 0.55],
        });

        sections.forEach((section) => observer.observe(section));

        links.forEach((link) => {
            link.addEventListener('click', (event) => {
                const href = link.getAttribute('href') || '';
                if (!href.startsWith('#')) return;
                const target = document.querySelector(href);
                if (!target) return;
                event.preventDefault();
                const top = target.getBoundingClientRect().top + window.scrollY - getScrollOffset() + 4;
                window.scrollTo({ top, behavior: 'smooth' });
                const key = link.dataset.mhScrollSpy || link.dataset.mhSectionNav;
                if (key) setActive(key);
            });
        });

        const hash = window.location.hash.replace('#', '');
        if (hash && sectionKeys.includes(hash)) {
            setActive(hash);
        } else {
            pickActiveFromScroll();
        }

        window.addEventListener('scroll', pickActiveFromScroll, { passive: true });
        window.addEventListener('hashchange', pickActiveFromScroll);

        return { setActive, pickActiveFromScroll };
    }

    function initLandingScrollSpy() {
        const isHomePage = window.location.pathname === '/' || window.location.pathname === '';
        if (!isHomePage) return;

        initScrollSpy({
            linksSelector: '[data-mh-section-nav]',
            sectionsSelector: '[data-mh-scroll-section]',
            defaultKey: 'home',
        });
    }

    function initPageScrollSpy() {
        const chips = document.querySelector('[data-mh-scroll-chips]');
        if (!chips) return;

        initScrollSpy({
            linksSelector: '[data-mh-scroll-chips] [data-mh-scroll-spy]',
            sectionsSelector: '[data-mh-scroll-section]',
            defaultKey: chips.dataset.mhScrollDefault || null,
        });
    }

    window.initMhScrollNav = function () {
        bindSidebarScrollMemory();
        scrollSidebarActiveIntoView();
        initLandingScrollSpy();
        initPageScrollSpy();
    };

    function boot() {
        window.initMhScrollNav();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', boot);
    } else {
        boot();
    }
})();
