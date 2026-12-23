// Video promozionale: copioni/promo.md. Wolmuti resta sempre allo stesso posto, a sinistra; a destra si alternano le
// scene disegnate e la finestra vera del programma («affianca»). Una sola posa per scena.
(function () {
  const P = window.PEZZI, X = 800;
  const s = (n, dentro) => `<div class="tsc" id="sc${n}">${dentro}</div>`;
  window.LAYOUT = 'affianca';
  window.SCENE_HTML =
    s(1, P.h2('s1t', X, 230, 'Computer nuovo?', 1080, 104) + P.tile('s1a', X, 430, 'pc', 'Quello vecchio', 'documenti, foto, posta…', 380)
      + P.freccia('s1f', X + 420, 520) + P.tile('s1b', X + 590, 430, 'portatile', 'Quello nuovo', 'ancora vuoto', 380) + P.AI('s1ai')) +
    s(2, P.MARK('s2logo', X, 220, 130) + P.h2('s2n', X + 160, 218, window.TEMA.nome, 920, 72) + P.BY('s2by', X + 164, 308)
      + P.h2('s2t', X, 440, 'Dal vecchio al nuovo computer', 1080, 56)
      + ['Windows', 'macOS', 'Linux'].map((o, i) => `<div class="fx os" id="s2${'abc'[i]}" style="left:${X + 350 * i}px;top:570px">${o}</div>`).join('')
      + P.chip('s2d', X, 740, '⇄', 'In tutte le direzioni')) +
    s(7, P.h2('s7t', X, 230, 'Il vecchio PC non parte?', 1080, 82) + P.tile('s7a', X, 430, 'disco', 'Il suo disco', 'collegato con un adattatore', 380)
      + P.freccia('s7f', X + 420, 520) + P.tile('s7b', X + 590, 430, 'portatile', 'Il computer nuovo', 'legge i dati da lì', 380)) +
    s(8, P.h2('s8a', X, 260, 'Gratis', 1000, 120) + P.h2('s8b', X, 400, 'e open source', 1000, 84)
      + P.chip('s8c', X, 580, '✓', 'Licenza GPL v3') + P.chip('s8d', X, 680, '!', 'Versione beta: prima fai un backup')) +
    s(9, P.MARK('s9logo', X, 250, 150) + P.h2('s9n', X + 184, 262, window.TEMA.nome, 900, 70) + P.BY('s9by', X + 188, 350)
      + `<div class="fx pill" id="s9url" style="left:${X}px;top:490px;font-size:64px;padding:26px 48px">wolmuti.com</div>` + P.chip('s9c', X, 670, '⬇', 'Windows · macOS · Linux') + P.AI('s9ai'));

  window.REGIA = {
    1: { tipo: 'prof', posa: 'domanda', azioni: [[0, 'show', 's1t'], [0.1, 'show', 's1ai'], ['dati', 'show', 's1a'], ['ancora', 'show', 's1f'], ['quello vecchio', 'show', 's1b']] },
    2: { tipo: 'prof', posa: 'saluto', azioni: [[0.1, 'show', 's2logo'], [0.2, 'show', 's2n'], [0.4, 'show', 's2by'], ['porta', 'show', 's2t'],
      ['windows', 'show', 's2a'], ['mac', 'show', 's2b'], ['linux', 'show', 's2c'], ['tutte', 'show', 's2d']] },
    3: { posa: 'indica', titolo: 'Scegli cosa portare', azioni: [[0, 'shot', 'win-scelta'], ['scegli', 'cam', 1.3, [[0, 240, 836, 380]], 1.1],
      ['documenti', 'ring', 'documenti'], ['foto', 'ring', 'foto'], ['preferiti', 'ring', 'browser'], ['posta', 'ring', 'posta'], ['impostazioni', 'ring', 'impostazioni']] },
    4: { posa: 'indica', titolo: 'Un pacchetto cifrato', azioni: [[0, 'shot', 'win-dest-1'], [0.3, 'cam', 1.3, [[0, 60, 836, 260]], 1],
      ['disco', 'ring', 'campo'], ['cifrato', 'unring'], ['+0', 'type', 'win-dest-2', 'pw1', 0.6], ['+0.5', 'type', 'win-dest-2', 'pw2', 0.6], ['password', 'ring', ['pw1', 'pw2']]] },
    5: { posa: 'indica', titolo: 'Prima l’anteprima', azioni: [[0, 'shot', 'lin-pacchetto'], ['lo apri', 'ring', 'voce'], ['controlli', 'unring'], ['+0', 'shot', 'lin-anteprima'],
      ['+0.2', 'cam', 1.3, [[0, 60, 836, 260]], 0.9], ['importi', 'cam', 1, 'top', 0.7], ['+0', 'cur', 'via'], ['+0.7', 'click'], ['i file', 'hidecur'], ['+0', 'shot', 'lin-scelta'],
      ['+0.2', 'cam', 1.3, [[0, 40, 836, 300]], 0.9], ['non vengono', 'ring', [[30, 82, 660, 32]]]] },
    6: { posa: 'indica', titolo: 'E i programmi?', azioni: [[0, 'shot', 'lin-anteprima'], [0, 'cam', 1, 'top', 0], [0.1, 'cam', 1.55, [[0, 380, 700, 180]], 1.2], ['quello adatto', 'ring', [[36, 408, 480, 104]]],
      ['installarlo', 'unring'], ['+0', 'ring', [[38, 410, 26, 100]]]] },
    7: { tipo: 'prof', posa: 'domanda', azioni: [[0.1, 'show', 's7t'], ['collega', 'show', 's7a'], ['quello nuovo', 'show', 's7f'], ['+0.2', 'show', 's7b']] },
    8: { tipo: 'prof', posa: 'pollice', azioni: [['gratis', 'show', 's8a'], ['open', 'show', 's8b'], ['source', 'show', 's8c'], ['beta', 'show', 's8d']] },
    9: { tipo: 'prof', posa: 'saluto', azioni: [[0, 'show', 's9logo'], [0.1, 'show', 's9n'], [0.2, 'show', 's9by'], ['wolmuti.com', 'show', 's9url'], ['+0.4', 'show', 's9c'], ['+0', 'show', 's9ai']] },
  };
})();
