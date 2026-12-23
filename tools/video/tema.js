// Il tema: l'unica parte che cambia da un prodotto all'altro. I colori sono quelli del programma (umt/gui.py).
// Voce, Wolmuti, impaginazione, caratteri e regole restano uguali per tutti: vedi docs/video/LINEE-GUIDA-VIDEO-WOLMUTI.md.
window.TEMA = {
  nome: 'Universal Migration Tool',
  sito: 'wolmuti.com',
  colori: {
    '--sfondo1': '#3560EA', '--sfondo2': '#2144B4', '--sfondo3': '#0E1838',   // sfumatura dello sfondo, dal chiaro allo scuro
    '--principale': '#2f5bea',                                                // il colore del programma: riquadri, clic, pulsanti
    '--accento': '#BCD0FF',                                                   // lo stesso colore, chiaro: parole in risalto e icone
    '--scuro': '#0E1838', '--testo': '#EDF2FF', '--tenue': '#AFC0EC',
  },
  finestra: 1088,   // larghezza in punti delle schermate (schermate.py)
};
for (const [k, v] of Object.entries(window.TEMA.colori)) document.documentElement.style.setProperty(k, v);
