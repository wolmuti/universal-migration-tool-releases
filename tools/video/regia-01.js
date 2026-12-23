// Tutorial «Cambiare computer»: copioni/01-cambiare-computer.md, schermate da schermate.py.
// Un lavoro vero dall'inizio alla fine: dal PC Windows «PC-UFFICIO» a un portatile Linux. Una sola posa per scena.
(function () {
  const P = window.PEZZI, X = 900;
  const s = (n, dentro) => `<div class="tsc" id="sc${n}">${dentro}</div>`;
  window.SCENE_HTML = P.apertura(L('Cambiare computer', 'Changing computers'), [['1', L('Raccogli i dati sul PC vecchio', 'Collect the data on the old PC')], ['2', L('Portali su un disco', 'Carry it on a drive')], ['3', L('Importali sul computer nuovo', 'Import it on the new computer')]]) +
    s(2, P.kick('s2k', X + 2, 170, L('Prima di iniziare', 'Before you start')) + P.h2('s2t', X, 204, L('Cosa serve', 'What you need'), 900, 74)
      + P.tile('s2a', X, 330, 'scarica', L('Il programma', 'The program'), L('da wolmuti.com, su tutti e due i computer', 'from wolmuti.com, on both computers'), 440) + P.tile('s2b', X + 470, 330, 'disco', L('Un disco esterno', 'An external drive'), L('con abbastanza spazio libero', 'with enough free space'), 440)
      + P.tile('s2c', X, 590, 'backup', L('Un backup', 'A backup'), L('è ancora una versione beta', 'it’s still a beta version'), 440) + P.tile('s2d', X + 470, 590, 'avviso', L('Un avviso all’avvio', 'A warning at startup'), L('il programma non è ancora firmato', 'the program isn’t signed yet'), 440)) +
    P.chiusura(11, [['✓', L('Controlla che ci sia tutto', 'Check that everything is there')], ['✓', L('Poi cancella il pacchetto dal disco', 'Then delete the package from the drive')]]);

  window.REGIA = {
    1: { tipo: 'prof', posa: 'saluto', azioni: P.aperturaAzioni(L('oggi', 'today'), L(['raccogliamo', 'li mettiamo', 'importiamo'], ['collect', 'put it', 'import'])) },
    2: { tipo: 'prof', posa: 'indica', azioni: [[0.1, 'show', 's2k'], [0.2, 'show', 's2t'], [L('scarica', 'download'), 'show', 's2a'], [L('disco esterno', 'external drive'), 'show', 's2b'], [L('un backup', 'a backup'), 'show', 's2c'], [L('non è firmata', 'it isn\'t signed'), 'show', 's2d']] },
    3: { posa: 'indica', azioni: [[0, 'shot', 'win-inizio'], [L('chiudi', 'close'), 'note', '1', L('Chiudi browser e posta, così i dati si copiano bene', 'Close browser and email, so the data is copied properly')], [L('poi apri', 'then open'), 'unnote'], [L('premi', 'click'), 'cur', 'vecchio'],
      [L('questo è', 'this is'), 'ring', 'vecchio'], [L('vecchio', 'old'), 'click'], ['+0.35', 'unring'], ['+0', 'shot', 'win-analisi', 0.3], ['fine', 'hidecur']] },
    4: { posa: 'indica', azioni: [[0, 'shot', 'win-scelta'], [L('file', 'files'), 'ring', 'file'], [L('browser', 'browsers'), 'ring', 'browser'], [L('posta', 'email'), 'ring', 'posta'], [L('programmi', 'programs'), 'ring', 'programmi'],
      [L('togli', 'untick'), 'unring'], ['+0', 'cur', [[86, 387, 20, 20]]], [L('serve', 'need'), 'click'], ['+0.1', 'shot', 'win-scelta-meno', 0.15], ['+0.1', 'ring', 'musica'],
      [L('se cerchi', 'looking'), 'unring'], ['+0', 'cur', 'cerca'], [L('voce', 'something'), 'click'], [L('scrivila', 'type'), 'type', 'win-cerca', [[36, 119, 400, 34]], 0.4], ['+0.4', 'shot', 'win-cerca', 0.25], ['+0.1', 'ring', 'voce'],
      [L('poi vai', 'then click'), 'unring'], ['+0', 'cur', 'avanti'], [L('avanti', 'next'), 'click'], ['fine', 'hidecur']] },
    5: { posa: 'indica', azioni: [[0, 'shot', 'win-dest-0'], [0.1, 'cam', 1.25, [[0, 40, 870, 320]], 0.9], [L('scegli', 'choose'), 'cur', 'sfoglia'], [L('disco', 'drive'), 'click'], ['+0.2', 'shot', 'win-dest-1', 0.2], ['+0.1', 'ring', 'campo'],
      [L('una password', 'a password'), 'unring'], ['+0', 'cur', 'pw1'], ['+0.5', 'type', 'win-dest-2', 'pw1', 0.6], ['+0.6', 'type', 'win-dest-2', 'pw2', 0.6], [L('conservala', 'keep it'), 'hidecur'], ['+0', 'ring', ['pw1', 'pw2']],
      [L('senza', 'without'), 'note', '!', L('Senza la password i dati non si recuperano', 'Without the password the data can’t be recovered')]] },
    6: { posa: 'indica', azioni: [[0, 'shot', 'win-anteprima'], [L("l'anteprima", 'preview'), 'ring', 'elenco'], [L('e premi', 'and click'), 'unring'], ['+0', 'cur', 'via'], ['+0.6', 'ring', 'via'], [L('esportazione', 'export'), 'click'], ['+0.35', 'unring'],
      ['+0', 'shot', 'win-raccolta', 0.3], [L('bloccato', 'locked'), 'hidecur'], ['+0', 'shot', 'win-errore', 0.2], ['+0.2', 'cam', 1.3, 'finestra', 0.8], [L('riprovi', 'retry'), 'ring', 'riprova'], [L('lo ignori', 'skip'), 'ring', 'ignora'],
      [L('alla fine', 'at the end'), 'unring'], ['+0', 'cam', 1, 'top', 0.6], ['+0', 'shot', 'win-fine', 0.35], [L('pacchetto', 'package'), 'ring', [[30, 108, 830, 82]]]] },
    7: { posa: 'indica', azioni: [[0, 'shot', 'lin-inizio'], [0.3, 'note', '2', L('Adesso siamo sul computer nuovo, con Linux', 'Now we’re on the new computer, with Linux')], [L('e premi', 'and click'), 'unnote'], ['+0', 'cur', 'nuovo'], [L('questo è', 'this is'), 'ring', 'nuovo'], [L('nuovo', 'new'), 'click'],
      ['+0.3', 'unring'], ['+0', 'shot', 'lin-pacchetto', 0.3], [L('il pacchetto', 'the package'), 'ring', 'voce'], [L('scrivi', 'type'), 'unring'], ['+0', 'shot', 'lin-password-0', 0.2], ['+0.1', 'cur', 'campo'], [L('la password', 'the password'), 'type', 'lin-password-1', 'campo', 0.6], ['+0.6', 'cur', 'ok'], ['+0.75', 'click'], ['fine', 'hidecur']] },
    8: { posa: 'indica', azioni: [[0, 'shot', 'lin-scelta'], [L('cosa importare', 'what to import'), 'ring', 'elenco'], [L('controlli', 'check'), 'unring'], ['+0', 'shot', 'lin-anteprima', 0.35], [L('sotto', 'below'), 'cam', 1.4, [[0, 380, 777, 210]], 0.9], [L('programmi', 'programs'), 'ring', [[36, 408, 480, 104]]],
      [L('premi', 'click'), 'unring'], ['+0', 'cam', 1, 'top', 0.6], ['+0', 'cur', 'via'], [L('avvia', 'start'), 'ring', 'via'], [L('importazione', 'import'), 'click'], ['+0.35', 'unring'], ['+0', 'shot', 'lin-importa', 0.3], [L('i file', 'files'), 'hidecur'],
      [L('non vengono', 'are not'), 'note', '✓', L('«Preventivo.docx» c’è già: arriva «Preventivo (migrato).docx»', '“Quote.docx” is already there: the copy is “Quote (migrated).docx”')]] },
    9: { posa: 'pollice', azioni: [[0, 'shot', 'lin-fine'], ['report', 'cur', 'report'], ['+0.3', 'ring', 'report'], [L('per esempio', 'for example'), 'hidecur'], ['+0', 'unring'], [L('password', 'passwords'), 'note', '!', L('Chrome › Gestore delle password › Impostazioni › Esporta', 'Chrome › Password Manager › Settings › Export')]] },
    10: { posa: 'indica', azioni: [[0, 'shot', 'win-inizio'], [L('se il vecchio', 'if the old'), 'note', '1', L('Il vecchio PC non si accende più', 'The old PC won’t turn on')], [L('terza voce', 'third option'), 'ring', 'disco'], [L('e tra', 'and between'), 'unring'], ['+0', 'unnote'], ['+0', 'shot', 'win-scelta', 0.35],
      [L("l'intero profilo", 'whole profile'), 'ring', 'profilo'], ['+0.2', 'note', '2', L('Solo da Windows a Windows', 'Windows to Windows only')], [L('associarlo', 'assign it'), 'unring'], ['+0', 'shot', 'win-dominio', 0.35], ['+0.3', 'note', '!', L('Provalo prima su un PC di prova', 'Try it on a test PC first')]] },
    11: { tipo: 'prof', posa: 'saluto', azioni: P.chiusuraAzioni(11, L(['controllato', 'cancella'], ['checked', 'delete']), L('disco', 'drive')) },
  };
})();
