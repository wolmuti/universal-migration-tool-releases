// Tutorial «Cambiare computer»: copioni/01-cambiare-computer.md, schermate da schermate.py.
// Un lavoro vero dall'inizio alla fine: dal PC Windows «PC-UFFICIO» a un portatile Linux. Una sola posa per scena.
(function () {
  const P = window.PEZZI, X = 900;
  const s = (n, dentro) => `<div class="tsc" id="sc${n}">${dentro}</div>`;
  window.SCENE_HTML = P.apertura('Cambiare computer', [['1', 'Raccogli i dati sul PC vecchio'], ['2', 'Portali su un disco'], ['3', 'Importali sul computer nuovo']]) +
    s(2, P.kick('s2k', X + 2, 170, 'Prima di iniziare') + P.h2('s2t', X, 204, 'Cosa serve', 900, 74)
      + P.tile('s2a', X, 330, 'scarica', 'Il programma', 'da wolmuti.com, su tutti e due i computer', 440) + P.tile('s2b', X + 470, 330, 'disco', 'Un disco esterno', 'con abbastanza spazio libero', 440)
      + P.tile('s2c', X, 590, 'backup', 'Un backup', 'è ancora una versione beta', 440) + P.tile('s2d', X + 470, 590, 'avviso', 'Un avviso all’avvio', 'il programma non è ancora firmato', 440)) +
    P.chiusura(11, [['✓', 'Controlla che ci sia tutto'], ['✓', 'Poi cancella il pacchetto dal disco']]);

  window.REGIA = {
    1: { tipo: 'prof', posa: 'saluto', azioni: P.aperturaAzioni('oggi', ['raccogliamo', 'li mettiamo', 'importiamo']) },
    2: { tipo: 'prof', posa: 'indica', azioni: [[0.1, 'show', 's2k'], [0.2, 'show', 's2t'], ['scarica', 'show', 's2a'], ['disco esterno', 'show', 's2b'], ['un backup', 'show', 's2c'], ['non è firmata', 'show', 's2d']] },
    3: { posa: 'indica', azioni: [[0, 'shot', 'win-inizio'], ['chiudi', 'note', '1', 'Chiudi browser e posta, così i dati si copiano bene'], ['poi apri', 'unnote'], ['premi', 'cur', 'vecchio'],
      ['questo è', 'ring', 'vecchio'], ['vecchio', 'click'], ['+0.35', 'unring'], ['+0', 'shot', 'win-analisi', 0.3], ['fine', 'hidecur']] },
    4: { posa: 'indica', azioni: [[0, 'shot', 'win-scelta'], ['file', 'ring', 'file'], ['browser', 'ring', 'browser'], ['posta', 'ring', 'posta'], ['programmi', 'ring', 'programmi'],
      ['togli', 'unring'], ['+0', 'cur', [[86, 387, 20, 20]]], ['serve', 'click'], ['+0.1', 'shot', 'win-scelta-meno', 0.15], ['+0.1', 'ring', 'musica'],
      ['se cerchi', 'unring'], ['+0', 'cur', 'cerca'], ['voce', 'click'], ['scrivila', 'type', 'win-cerca', [[36, 119, 400, 34]], 0.4], ['+0.4', 'shot', 'win-cerca', 0.25], ['+0.1', 'ring', 'voce'],
      ['poi vai', 'unring'], ['+0', 'cur', 'avanti'], ['avanti', 'click'], ['fine', 'hidecur']] },
    5: { posa: 'indica', azioni: [[0, 'shot', 'win-dest-0'], [0.1, 'cam', 1.25, [[0, 40, 870, 320]], 0.9], ['scegli', 'cur', 'sfoglia'], ['disco', 'click'], ['+0.2', 'shot', 'win-dest-1', 0.2], ['+0.1', 'ring', 'campo'],
      ['una password', 'unring'], ['+0', 'cur', 'pw1'], ['+0.5', 'type', 'win-dest-2', 'pw1', 0.6], ['+0.6', 'type', 'win-dest-2', 'pw2', 0.6], ['conservala', 'hidecur'], ['+0', 'ring', ['pw1', 'pw2']],
      ['senza', 'note', '!', 'Senza la password i dati non si recuperano']] },
    6: { posa: 'indica', azioni: [[0, 'shot', 'win-anteprima'], ["l'anteprima", 'ring', 'elenco'], ['e premi', 'unring'], ['+0', 'cur', 'via'], ['+0.6', 'ring', 'via'], ['esportazione', 'click'], ['+0.35', 'unring'],
      ['+0', 'shot', 'win-raccolta', 0.3], ['bloccato', 'hidecur'], ['+0', 'shot', 'win-errore', 0.2], ['+0.2', 'cam', 1.3, 'finestra', 0.8], ['riprovi', 'ring', 'riprova'], ['lo ignori', 'ring', 'ignora'],
      ['alla fine', 'unring'], ['+0', 'cam', 1, 'top', 0.6], ['+0', 'shot', 'win-fine', 0.35], ['pacchetto', 'ring', [[30, 108, 830, 82]]]] },
    7: { posa: 'indica', azioni: [[0, 'shot', 'lin-inizio'], [0.3, 'note', '2', 'Adesso siamo sul computer nuovo, con Linux'], ['e premi', 'unnote'], ['+0', 'cur', 'nuovo'], ['questo è', 'ring', 'nuovo'], ['nuovo', 'click'],
      ['+0.3', 'unring'], ['+0', 'shot', 'lin-pacchetto', 0.3], ['il pacchetto', 'ring', 'voce'], ['scrivi', 'unring'], ['+0', 'shot', 'lin-password-0', 0.2], ['+0.1', 'cur', 'campo'], ['la password', 'type', 'lin-password-1', 'campo', 0.6], ['+0.6', 'cur', 'ok'], ['+0.75', 'click'], ['fine', 'hidecur']] },
    8: { posa: 'indica', azioni: [[0, 'shot', 'lin-scelta'], ['cosa importare', 'ring', 'elenco'], ['controlli', 'unring'], ['+0', 'shot', 'lin-anteprima', 0.35], ['sotto', 'cam', 1.4, [[0, 380, 777, 210]], 0.9], ['programmi', 'ring', [[36, 408, 480, 104]]],
      ['premi', 'unring'], ['+0', 'cam', 1, 'top', 0.6], ['+0', 'cur', 'via'], ['avvia', 'ring', 'via'], ['importazione', 'click'], ['+0.35', 'unring'], ['+0', 'shot', 'lin-importa', 0.3], ['i file', 'hidecur'],
      ['non vengono', 'note', '✓', '«Preventivo.docx» c’è già: arriva «Preventivo (migrato).docx»']] },
    9: { posa: 'pollice', azioni: [[0, 'shot', 'lin-fine'], ['report', 'cur', 'report'], ['+0.3', 'ring', 'report'], ['per esempio', 'hidecur'], ['+0', 'unring'], ['password', 'note', '!', 'Chrome › Gestore delle password › Impostazioni › Esporta']] },
    10: { posa: 'indica', azioni: [[0, 'shot', 'win-inizio'], ['se il vecchio', 'note', '1', 'Il vecchio PC non si accende più'], ['terza voce', 'ring', 'disco'], ['e tra', 'unring'], ['+0', 'unnote'], ['+0', 'shot', 'win-scelta', 0.35],
      ["l'intero profilo", 'ring', 'profilo'], ['+0.2', 'note', '2', 'Solo da Windows a Windows'], ['associarlo', 'unring'], ['+0', 'shot', 'win-dominio', 0.35], ['+0.3', 'note', '!', 'Provalo prima su un PC di prova']] },
    11: { tipo: 'prof', posa: 'saluto', azioni: P.chiusuraAzioni(11, ['controllato', 'cancella'], 'disco') },
  };
})();
