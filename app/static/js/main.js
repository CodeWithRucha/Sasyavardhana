/* Sasyavardhana: shared behaviour for every page */
(function () {
    'use strict';

    // Header shadow and back-to-top button
    const header = document.getElementById('svHeader');
    const toTop = document.getElementById('svToTop');
    function onScroll() {
        const y = window.scrollY;
        if (header) header.classList.toggle('is-scrolled', y > 8);
        if (toTop) toTop.classList.toggle('is-visible', y > 600);
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    if (toTop) toTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));

    // Flash messages fade out after 6 seconds
    document.querySelectorAll('.sv-flash-stack .alert').forEach((el, i) => {
        setTimeout(() => {
            if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(el).close();
        }, 6000 + i * 600);
    });

    // Reveal elements with class .sv-reveal as they scroll into view
    const reveal = document.querySelectorAll('.sv-reveal');
    if ('IntersectionObserver' in window && reveal.length) {
        const io = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    io.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });
        reveal.forEach((el) => io.observe(el));
    } else {
        reveal.forEach((el) => el.classList.add('is-visible'));
    }

    // Close the mobile menu after a link is chosen
    document.querySelectorAll('#svNav .nav-link:not(.dropdown-toggle), #svNav .dropdown-item').forEach((link) => {
        link.addEventListener('click', () => {
            const nav = document.getElementById('svNav');
            if (nav && nav.classList.contains('show') && window.bootstrap) bootstrap.Collapse.getOrCreateInstance(nav).hide();
        });
    });
})();
