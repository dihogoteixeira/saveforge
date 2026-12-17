// SaveForge site: Portuguese (the page as written) and English, and one moment of motion: the "after" values of the
// save panel count up once when the page loads.
(function () {
  'use strict';
  const EN = {
    skip: 'Skip to content', navLabel: 'Sections', navEdit: 'What changes', navNew: 'New', navHow: 'How it works', navRun: 'Download', langLabel: 'Language',
    heroTitle: 'Your GTA VI save, the way you want it.',
    heroLead: 'SaveForge takes your story save off the PS5 with the console’s own Data Transfer, lets you edit it on your computer and sends it back. No jailbreak, and nothing installed on the PS5.',
    ctaRun: 'Download SaveForge', ctaCode: 'See the code on GitHub', heroFine: 'Free and open source. Windows, macOS and Linux.',
    diffFile: 'SAVEGAME · Lucia and Jason', diffWhat: 'In the save', diffBefore: 'Before', diffAfter: 'After',
    rowMoney: 'Family Savings', rowMuscle: 'Jason’s muscle', rowBuild: 'Body type', rowHouse: 'Jason’s house (ch. 1)', rowGarage: 'Cars in the garage', rowDone: 'Completion',
    valOwn: 'his own', valBB: 'bodybuilder', valNo: 'not his', valYes: 'his',
    diffCap: 'An example of what you can change in a save. Every edit can be undone.',
    editTitle: 'What you can change',
    cMoney: 'Money', cMoneyD: 'Cash, Family Savings and the BuckMe bank, within the limits the game accepts.',
    cGuns: 'Guns and ammo', cGunsD: 'Full ammo, consumables at their maximum and new guns for Lucia and Jason.',
    cDone: 'Towards 100%', cDoneD: 'Challenges, collectibles, shops, gyms and more, with the completion worked out before you save.',
    cCars: 'Garage and cars', cCarsD: 'Up to 40 of 334 cars, plates, trunks and a 3D car editor.',
    cLook: 'Clothes and looks', cLookD: 'About 4,800 items, a 3D outfit editor, body sliders and other characters’ looks.',
    cWorld: 'World and stats', cWorldD: 'Time of day, health and armour, the map revealed, skills and 90 stats.',
    newTitle: 'Only in SaveForge', newSub: 'Two new features, still experimental: nobody has tested them on a PS5. Back up your save first.',
    bbTitle: 'Bodybuilder physique',
    bbText: 'One button puts every muscle control at its maximum, with a lean belly and broader shoulders, chest and arms. For Jason, another swaps his body type for the one the game’s muscular men have, like Manny Muscles and Big Mike, and you can go back to his own whenever you like.',
    houseTitle: 'Houses',
    houseText: 'The game doesn’t sell houses: missions give them. Here you pick any of the game’s homes to own, Jason’s first house from chapter 1 included. The property goes back into the save, but the house in the world follows the story, so the game may not show it.',
    howTitle: 'How it works',
    s1: 'Connect', s1d: 'The PS5 and the computer on the same home network.',
    s2: 'Sign in', s2d: 'To your GarlicSaves account, the service that decrypts the save. No PSN password is asked for.',
    s3: 'Pair', s3d: 'Once, through the PS5’s Data Transfer.',
    s4: 'Download', s4d: 'The save comes to the computer. A copy is kept as a backup.',
    s5: 'Edit', s5d: 'Change what you like. Nothing is written until you save.',
    s6: 'Send back', s6d: 'The edited save goes back to the PS5 the same way.',
    runTitle: 'Download and run', runSub: 'For now SaveForge runs from source. You need Python 3.10 or newer and curl.',
    runAfter: 'The editor opens in your browser at http://127.0.0.1:7283. It runs only on your computer.', runReleases: 'See releases on GitHub',
    noticeTitle: 'Unofficial version',
    notice1: 'SaveForge is a modified, unofficial version of Save Garage. It is not the official Save Garage and is not made, checked or supported by NotHGM. Report SaveForge problems here, not to the original project.',
    notice2: 'Like the original project? Support it at <a href="https://savegarage.dev/support">savegarage.dev/support</a>.',
    notice3: 'Edited saves can lead Sony to act on an account under the PSN terms, and trophy sites may flag them. Use at your own risk.',
    foot1: 'SaveForge is free software under the GNU GPL v3, with the additional terms in the NOTICE file, and no warranty.',
    foot2: 'GTA VI © Rockstar Games. A fan-made tool, not affiliated with Rockstar Games, Take-Two Interactive or Sony.',
    title: 'SaveForge: GTA VI save editor for PS5',
  };
  const PT = {};                                   // the page as written, read once
  document.querySelectorAll('[data-i18n]').forEach(el => { PT[el.dataset.i18n] = el.textContent; });
  document.querySelectorAll('[data-i18n-html]').forEach(el => { PT[el.dataset.i18nHtml] = el.innerHTML; });
  document.querySelectorAll('[data-i18n-attr]').forEach(el => { const [a, k] = el.dataset.i18nAttr.split(':'); PT[k] = el.getAttribute(a); });
  PT.title = document.title;

  function setLang(code, save) {
    const d = code === 'en' ? EN : PT;
    document.documentElement.lang = code;
    document.querySelectorAll('[data-i18n]').forEach(el => { if (d[el.dataset.i18n]) el.textContent = d[el.dataset.i18n]; });
    document.querySelectorAll('[data-i18n-html]').forEach(el => { if (d[el.dataset.i18nHtml]) el.innerHTML = d[el.dataset.i18nHtml]; });
    document.querySelectorAll('[data-i18n-attr]').forEach(el => { const [a, k] = el.dataset.i18nAttr.split(':'); if (d[k]) el.setAttribute(a, d[k]); });
    document.title = d.title;
    document.querySelectorAll('.lang button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lang === code)));
    if (save) try { localStorage.setItem('saveforge-lang', code); } catch { /* private mode */ }
    document.querySelectorAll('[data-v]').forEach(el => { el.textContent = fmt(el, +el.dataset.v); });
    numbers(false);
  }
  document.querySelectorAll('.lang button').forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang, true)));

  // the hot values, written in the page's language
  function fmt(el, v) {
    const loc = document.documentElement.lang === 'en' ? 'en-US' : 'pt-BR', f = el.dataset.fmt;
    if (f === 'money') return '$' + Math.round(v).toLocaleString(loc);
    if (f === 'dec') return v.toLocaleString(loc, {minimumFractionDigits: 1, maximumFractionDigits: 1});
    if (f === 'pct') return Math.round(v) + '%';
    return String(Math.round(v));
  }
  function numbers(animate) {
    const els = [...document.querySelectorAll('.hotv[data-to]')];
    if (!animate || matchMedia('(prefers-reduced-motion: reduce)').matches) { els.forEach(el => { el.textContent = fmt(el, +el.dataset.to); }); return; }
    const t0 = performance.now(), dur = 1400;
    const tick = now => {
      const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      els.forEach(el => { el.textContent = fmt(el, +el.dataset.to * e); });
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  let saved = null;
  try { saved = localStorage.getItem('saveforge-lang'); } catch { /* private mode */ }
  const start = saved || (/^pt\b/i.test(navigator.language || '') ? 'pt-BR' : 'en');
  if (start === 'en') setLang('en', false);
  numbers(true);
})();
