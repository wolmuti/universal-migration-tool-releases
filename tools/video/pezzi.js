// Pezzi comuni delle scene con Wolmuti in grande: apertura, chiusura, chip, riquadri, icone, computer e disco.
// Ogni funzione restituisce HTML da mettere in window.SCENE_HTML; i testi passano da L('italiano', 'english').
// Il segno di Universal Migration Tool è disegnato qui solo per i video: il programma non ha ancora un logo ufficiale.
(function () {
  const T = window.TEMA;
  const fx = (cls, id, x, y, dentro, extra = '') => `<div class="fx ${cls}" id="${id}" style="left:${x}px;top:${y}px;${extra}">${dentro}</div>`;
  const MARK = (id, left, top, size) => `<svg class="fx mark" id="${id}" viewBox="0 0 64 64" style="left:${left}px;top:${top}px;width:${size}px;height:${size}px">
    <defs><linearGradient id="g${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5C82F7"/><stop offset="1" stop-color="#2447B8"/></linearGradient></defs>
    <rect width="64" height="64" rx="16" fill="url(#g${id})"/><rect x=".5" y=".5" width="63" height="63" rx="15.5" fill="none" stroke="rgba(255,255,255,.3)"/>
    <rect x="9" y="13" width="25" height="18" rx="3" fill="none" stroke="#BCD0FF" stroke-width="3"/><path d="M16 36h11" stroke="#BCD0FF" stroke-width="3" stroke-linecap="round"/>
    <rect x="30" y="31" width="25" height="18" rx="3" fill="#fff"/><path d="M37 54h11" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
    <path d="M36 40h12M43.5 35.5L48 40l-4.5 4.5" fill="none" stroke="#2f5bea" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  const BY = (id, left, top) => fx('by', id, left, top, 'by <img class="wm" src="wolmuti/simbolo.png"><b>Wolmuti</b>');
  const AI = (id) => `<div class="fx ai" id="${id}" style="right:44px;bottom:30px">${L('Presentatore animato e voce generati con l’intelligenza artificiale', 'Animated presenter and voice generated with artificial intelligence')}</div>`;
  const chip = (id, x, y, icona, testo) => fx('chip', id, x, y, `<i>${icona}</i> ${testo}`);
  const kick = (id, x, y, testo) => fx('kick2', id, x, y, testo);
  const h2 = (id, x, y, testo, w = 960, dim = 50) => fx('h2', id, x, y, testo, `width:${w}px;font-size:${dim}px`);
  const ICONE = {
    pc: '<rect x="2.5" y="4" width="19" height="12.5" rx="1.8"/><path d="M8 20.500h8M12 16.500v4"/>',
    portatile: '<rect x="4" y="5" width="16" height="11" rx="1.6"/><path d="M1.5 19.500h21"/>',
    disco: '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M8.5 7h7"/><circle cx="12" cy="16.5" r="1.2"/>',
    scarica: '<path d="M12 3v12M7 10.500l5 5 5-5M4 20.500h16"/>',
    backup: '<path d="M12 3l8 3v6c0 4.5-3.5 7.5-8 9-4.5-1.5-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    avviso: '<path d="M12 3.500l9.5 16.500h-19z"/><path d="M12 10v4.500M12 17.300v.1"/>',
    utente: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    lucchetto: '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.500V7.500a4 4 0 0 1 8 0v3"/>',
  };
  const svg = (icona, colore = 'var(--accento)') => `<svg viewBox="0 0 24 24" fill="none" stroke="${colore}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${ICONE[icona]}</svg>`;
  const tile = (id, x, y, icona, titolo, sotto = '', w = 290) => fx('tile', id, x, y, `${svg(icona)}<b>${titolo}</b><span>${sotto}</span>`, `width:${w}px`);
  const freccia = (id, x, y, w = 130) => `<svg class="fx" id="${id}" viewBox="0 0 ${w} 40" style="left:${x}px;top:${y}px;width:${w}px;height:40px"><path d="M4 20H${w - 6}M${w - 22} 5l16 15-16 15" fill="none" stroke="var(--accento)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

  window.PEZZI = {
    MARK, BY, AI, chip, kick, h2, tile, freccia, ICONE,
    // apertura: segno, nome, «by Wolmuti», titolo del video e gli argomenti
    apertura(titolo, argomenti, n = 1) {
      const p = 's' + n;
      return `<div class="tsc" id="sc${n}">${MARK(p + 'logo', 900, 210, 120)}${AI(p + 'ai')}
        ${fx('big', p + 'name', 1044, 214, T.nome, 'font-size:60px')}${BY(p + 'by', 1048, 290)}
        ${kick(p + 'k', 902, 410, 'Tutorial')}${h2(p + 't', 900, 442, titolo, 960, 74)}
        ${argomenti.map((a, i) => chip(p + 'abcd'[i], 900, 570 + 88 * i, a[0], a[1])).join('')}</div>`;
    },
    aperturaAzioni(quando, argomenti, n = 1) {
      const p = 's' + n;
      return [[0.3, 'show', p + 'logo'], ['+0.15', 'show', p + 'name'], ['+0.15', 'show', p + 'by'], ['+0.2', 'show', p + 'ai'],
        [quando, 'show', p + 'k'], ['+0', 'show', p + 't'], ...argomenti.map((q, i) => [q, 'show', p + 'abcd'[i]])];
    },
    // chiusura: qualche chip, poi il segno, il nome e l'indirizzo (ogni video sta in piedi da solo)
    chiusura(n, voci = []) {
      const p = 's' + n, y = 250 + 88 * voci.length + (voci.length ? 50 : 60);
      return `<div class="tsc" id="sc${n}">
        ${voci.map((v, i) => chip(p + 'abcd'[i], 900, 250 + 88 * i, v[0], v[1])).join('')}
        ${MARK(p + 'logo', 900, y, 120)}${fx('big', p + 'name', 1044, y + 4, T.nome, 'font-size:60px')}
        ${BY(p + 'by', 1048, y + 80)}${fx('pill', p + 'url', 900, y + 170, T.sito)}${AI(p + 'ai')}</div>`;
    },
    chiusuraAzioni(n, cue, firma) {
      const p = 's' + n;
      return [...cue.map((q, i) => [q, 'show', p + 'abcd'[i]]),
        [firma ?? 0.2, 'show', p + 'logo'], ['+0.1', 'show', p + 'name'], ['+0.1', 'show', p + 'by'],
        ['+0.15', 'show', p + 'url'], ['+0.1', 'show', p + 'ai']];
    },
  };
})();
