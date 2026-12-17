// SaveForge: the language menu, drawn by the app instead of the browser's own select list. The <select id="lang">
// stays in the page (hidden) as the one source of truth: i18n.js fills it and listens to it, and this menu only sets
// its value and fires its change event. Português (Brasil) and English come first; the rest follow in i18n.js order.
(function () {
  'use strict';
  const PINNED = ['pt-BR', 'en'];
  const SHORT = {'pt-BR': 'PT', 'en': 'EN', 'zh-CN': '简', 'zh-TW': '繁'};

  function build() {
    const sel = document.getElementById('lang'), wrap = sel?.closest('.lang');
    if (!sel || !wrap || wrap.querySelector('.lm-btn') || !sel.options.length) return false;
    const all = [...sel.options].map(o => ({code: o.value, name: o.textContent}));
    const langs = [...PINNED.map(c => all.find(x => x.code === c)).filter(Boolean), ...all.filter(x => !PINNED.includes(x.code))];

    sel.classList.add('lm-native');
    sel.tabIndex = -1;
    sel.setAttribute('aria-hidden', 'true');

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'lm-btn';
    btn.setAttribute('aria-haspopup', 'listbox');
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'lm-list');
    btn.innerHTML = '<span class="lm-name"></span><span class="lm-code"></span><svg class="lm-caret" viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4"/></svg>';

    const list = document.createElement('ul');
    list.id = 'lm-list';
    list.className = 'lm-list';
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', 'Language');
    list.hidden = true;
    list.setAttribute('data-no-i18n', '');
    list.innerHTML = langs.map((x, i) => (i === PINNED.length ? '<li class="lm-sep" role="presentation"></li>' : '')
      + `<li role="option" id="lm-${x.code}" data-code="${x.code}" lang="${x.code}" tabindex="-1"><span class="lm-opt-name">${x.name}</span>`
      + `<span class="lm-opt-code">${SHORT[x.code] || x.code.slice(0, 2).toUpperCase()}</span>`
      + '<svg class="lm-check" viewBox="0 0 12 10" aria-hidden="true"><path d="M1 5l3.5 3.5L11 1"/></svg></li>').join('');

    wrap.append(btn);
    document.body.append(list);              // above everything: the masthead clips what overflows it
    const opts = () => [...list.querySelectorAll('[role="option"]')];

    function sync() {
      const code = sel.value, cur = langs.find(x => x.code === code) || langs[0];
      btn.querySelector('.lm-name').textContent = cur.name;
      btn.querySelector('.lm-code').textContent = SHORT[cur.code] || cur.code.slice(0, 2).toUpperCase();
      btn.setAttribute('aria-label', `Language: ${cur.name}`);
      for (const o of opts()) o.setAttribute('aria-selected', String(o.dataset.code === code));
    }
    function focusOpt(o) { if (o) { o.focus(); list.setAttribute('aria-activedescendant', o.id); } }
    function open() {
      if (!list.hidden) return;
      list.hidden = false;
      place();
      btn.setAttribute('aria-expanded', 'true');
      addEventListener('resize', place);
      addEventListener('scroll', place, true);
      wrap.classList.add('is-open');
      focusOpt(opts().find(o => o.dataset.code === sel.value) || opts()[0]);
      document.addEventListener('pointerdown', outside, true);
    }
    function close(refocus) {
      if (list.hidden) return;
      list.hidden = true;
      btn.setAttribute('aria-expanded', 'false');
      wrap.classList.remove('is-open');
      document.removeEventListener('pointerdown', outside, true);
      removeEventListener('resize', place);
      removeEventListener('scroll', place, true);
      if (refocus) btn.focus();
    }
    function outside(e) { if (!wrap.contains(e.target) && !list.contains(e.target)) close(false); }
    function place() {                               // under the pill, its end edge lined up with the pill's
      const r = wrap.getBoundingClientRect(), rtl = document.documentElement.dir === 'rtl';
      list.style.top = `${Math.round(r.bottom + 8)}px`;
      list.style.left = rtl ? `${Math.round(r.left)}px` : '';
      list.style.right = rtl ? '' : `${Math.round(innerWidth - r.right)}px`;
      list.style.maxHeight = `${Math.max(160, Math.round(innerHeight - r.bottom - 24))}px`;
    }
    function pick(code) {
      close(true);
      if (code && code !== sel.value) {
        sel.value = code;
        sel.dispatchEvent(new Event('change', {bubbles: true}));
      }
      sync();
    }

    btn.addEventListener('click', () => (list.hidden ? open() : close(true)));
    btn.addEventListener('keydown', e => {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) { e.preventDefault(); open(); }
    });
    list.addEventListener('click', e => { const o = e.target.closest('[role="option"]'); if (o) pick(o.dataset.code); });
    let typed = '', typedAt = 0;
    list.addEventListener('keydown', e => {
      const all = opts(), i = all.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') { e.preventDefault(); focusOpt(all[Math.min(all.length - 1, i + 1)]); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); focusOpt(all[Math.max(0, i - 1)]); }
      else if (e.key === 'Home') { e.preventDefault(); focusOpt(all[0]); }
      else if (e.key === 'End') { e.preventDefault(); focusOpt(all[all.length - 1]); }
      else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (i >= 0) pick(all[i].dataset.code); }
      else if (e.key === 'Escape') { e.preventDefault(); close(true); }
      else if (e.key === 'Tab') close(false);
      else if (e.key.length === 1 && /\S/.test(e.key)) {          // type to jump: "p" goes to Português, then Polski
        const now = Date.now();
        typed = (now - typedAt < 700 ? typed : '') + e.key.toLowerCase();
        typedAt = now;
        const hit = all.find(o => o.textContent.toLowerCase().startsWith(typed) && o !== document.activeElement) || all.find(o => o.textContent.toLowerCase().startsWith(typed));
        focusOpt(hit);
      }
    });
    // i18n.js sets the select's value on its own (the saved language at start): follow it through <html lang>
    new MutationObserver(sync).observe(document.documentElement, {attributes: true, attributeFilter: ['lang']});
    sel.addEventListener('change', sync);
    sync();
    return true;
  }

  function start() {
    if (build()) return;
    let tries = 0;                                   // i18n.js fills the select on DOMContentLoaded too
    const t = setInterval(() => { if (build() || ++tries > 40) clearInterval(t); }, 50);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
