(() => {
    const toggle = document.querySelector('.studio-toggle');
    const dialog = document.getElementById('studio-sites');
    if (!toggle || !dialog?.showModal) return;
    document.body.append(dialog);
    toggle.hidden = false;

    const position = () => {
        const {left, bottom} = toggle.getBoundingClientRect();
        dialog.style.setProperty('--studio-x', Math.max(12, Math.min(left - 36, innerWidth - 344)) + 'px');
        dialog.style.setProperty('--studio-y', Math.max(8, bottom + 10) + 'px');
    };
    toggle.addEventListener('click', () => {
        position();
        dialog.showModal();
        toggle.setAttribute('aria-expanded', 'true');
        dialog.querySelector('a:not([aria-current])')?.focus();
    });
    window.addEventListener('resize', () => { if (dialog.open) position(); });
    dialog.addEventListener('close', () => {
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus({preventScroll: true});
    });

    // Only site switches need this guard. Keep the original tab and its uploads alive.
    let edited = false;
    const markEdited = event => {
        const field = event.target;
        if (field.isContentEditable || field.form?.method === 'post' ||
            field.closest('#koala-editor, .portal-canvas-editor')) edited = true;
    };
    document.addEventListener('input', markEdited, true);
    document.addEventListener('change', markEdited, true);
    dialog.addEventListener('click', event => {
        const link = event.target.closest('a');
        if (event.target.closest('[data-studio-close]') || event.target === dialog && outside(event)) {
            event.preventDefault();
            dialog.close();
        } else if (link && !event.metaKey && !event.ctrlKey && !event.shiftKey &&
                   (edited || document.querySelector('.is-dirty, #koala-editor [data-uploading]'))) {
            if (!window.confirm('編集中の内容は保存されません。この画面を残して、別のタブで開きますか？')) {
                event.preventDefault();
                return;
            }
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            dialog.close();
        }
    });
    function outside(event) {
        const rect = dialog.getBoundingClientRect();
        return event.clientX < rect.left || event.clientX > rect.right ||
            event.clientY < rect.top || event.clientY > rect.bottom;
    }
    for (const logo of document.querySelectorAll('.studio-mark img')) {
        const ready = () => logo.classList.add('studio-loaded');
        logo.addEventListener('load', ready, {once: true});
        if (logo.complete && logo.naturalWidth) ready();
        logo.addEventListener('error', () => logo.remove(), {once: true});
        if (logo.complete && !logo.naturalWidth) logo.remove();
    }
})();
