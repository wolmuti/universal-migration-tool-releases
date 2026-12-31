// Pubblicazione di una versione su wolmuti.com: si esegue nella Bacheca (Snippet), già collegati.
// Salva solo dopo il sì di Alex. I dati stanno in pubblicazione.json; le immagini della demo si caricano prima.
// wmPubblica(false) prova e mostra le differenze; wmPubblica(true) salva. Parte SEMPRE dai dati online.
window.wmPubblica = async function (salva) {
  const RAMO = window.wmRamo || 'main';
  const D = await fetch('https://raw.githubusercontent.com/wolmuti/wolmuti-migration-tool-releases/' + RAMO + '/sorgente/docs/sito/pubblicazione.json', {cache: 'no-store'}).then(r => r.json());
  const n = (await fetch('/wp-admin/admin-ajax.php?action=rest-nonce').then(r => r.text())).trim();
  const H = {'X-WP-Nonce': n, 'Content-Type': 'application/json'}, S = '/wp-json/code-snippets/v1/snippets';
  const leggi = id => fetch(S + '/' + id, {headers: H}).then(r => r.json());
  const una = (s, a, b) => { if (s.split(a).length !== 2) throw 'testo non trovato una volta sola: ' + a.slice(0, 80); return s.split(a).join(b); };
  const demo = await leggi(30), diz = await leggi(16), esito = {};
  // demo
  let c = demo.code;
  const m = c.match(/<<<'DATI'\n([\s\S]*?)\nDATI;/), dati = JSON.parse(m[1]);
  c = una(c, JSON.stringify(dati.umt), JSON.stringify(D.demo));
  const dopo = JSON.parse(c.match(/<<<'DATI'\n([\s\S]*?)\nDATI;/)[1]);
  for (const k of Object.keys(dati)) if (k !== 'umt' && JSON.stringify(dati[k]) !== JSON.stringify(dopo[k])) throw 'demo cambiata: ' + k;
  // dizionario
  const dz = JSON.parse(diz.code.match(/<<<'JSON'\n([\s\S]*?)\nJSON;/)[1]);
  const nuove = Object.entries(D.dizionario).filter(([k]) => !(k in dz));
  const z = nuove.length ? una(diz.code, '\n}\nJSON;', ',\n' + nuove.map(([k, v]) => JSON.stringify(k) + ': ' + JSON.stringify(v)).join(',\n') + '\n}\nJSON;') : diz.code;
  JSON.parse(z.match(/<<<'JSON'\n([\s\S]*?)\nJSON;/)[1]);
  // configurazione
  const U = '/wp-admin/admin.php?page=wolmuti-software&tab=impostazioni';
  const doc = new DOMParser().parseFromString(await fetch(U).then(r => r.text()), 'text/html');
  const ta = doc.querySelector('textarea[name=wolmuti_config]'), conf = JSON.parse(ta.value), prima = JSON.parse(ta.value);
  const oggi = new Date().toLocaleDateString('sv-SE', {timeZone: 'Europe/Rome'});
  Object.assign(conf['universal-migration-tool'], D.config, {data: oggi});
  for (const k of Object.keys(prima)) if (k !== 'universal-migration-tool' && JSON.stringify(prima[k]) !== JSON.stringify(conf[k])) throw 'config cambiata: ' + k;
  esito.demo = [demo.modified, demo.code.length, c.length]; esito.dizionario = [diz.modified, nuove.length]; esito.config = conf['universal-migration-tool'];
  if (!salva) return esito;
  // file davvero presenti nella cartella della versione
  for (const f of D.config.file) {
    const r = await fetch('https://raw.githubusercontent.com/wolmuti/wolmuti-migration-tool-releases/main/' + D.config.tag + '/' + f.nome, {method: 'HEAD', cache: 'no-store'});
    if (!r.ok) throw 'manca il file ' + f.nome;
  }
  const giorno = oggi.split('-').reverse().join('-');
  for (const s of [demo, diz]) {
    const r = await fetch(S, {method: 'POST', headers: H, body: JSON.stringify({name: 'COPIA ' + giorno + ' prima di Wolmuti Migration Tool – ' + s.name, desc: 'Copia di sicurezza non attiva.', code: s.code, scope: s.scope, active: false, tags: ['copia']})});
    if (!r.ok) throw 'copia non riuscita: ' + r.status;
  }
  localStorage.setItem('wm_config_prima_wmt', ta.value);
  for (const [s, code] of [[diz, z], [demo, c]]) {
    const r = await fetch(S + '/' + s.id, {method: 'PUT', headers: H, body: JSON.stringify({code: code, active: true})}), j = await r.json();
    if (!r.ok || !j.active || j.code !== code) throw 'snippet ' + s.id + ' non salvato bene: ' + r.status + ' ' + (j.code_error || '');
  }
  const b = new URLSearchParams();
  ta.form.querySelectorAll('input[type=hidden]').forEach(e => b.set(e.name, e.value));
  b.set('wolmuti_config', JSON.stringify(conf, null, 2));
  const sub = [...ta.form.elements].find(e => e.type === 'submit' && e.name !== 'wolmuti_test_mail');
  if (sub && sub.name) b.set(sub.name, sub.value);
  esito.salvata = (await fetch(U, {method: 'POST', body: b})).status;
  const v = new DOMParser().parseFromString(await fetch(U).then(r => r.text()), 'text/html').querySelector('textarea[name=wolmuti_config]').value;
  esito.online = JSON.parse(v)['universal-migration-tool'].versione;
  return esito;
};
