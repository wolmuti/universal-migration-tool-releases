// Fotogrammi del video promozionale: node tools/video/render.cjs <cartella schermate> <cartella fotogrammi> [fps] [secondi…]
// Con VERTICALE=1 nell'ambiente: versione 1080×1920 per i social. Con SCALA=2: risoluzione doppia (4K).
// Se la cartella dei fotogrammi finisce con .mp4 i fotogrammi vanno direttamente a ffmpeg (video senza audio).
// Con dei secondi in fondo salva solo quei fotogrammi (prova veloce dell'impaginazione).
// Con PAGINA=pagina.html fotografa un'altra animazione; DATI=nome=file.json,… le passa dei dati
// Con PARTE=0/4 rende solo il primo quarto dei fotogrammi: crea.sh lavora in parallelo e poi unisce.
// (window.DATI.nome), perché una pagina aperta da file non può leggere altri file con fetch. QUERY=&video=02 aggiunge
// parametri all'indirizzo della pagina.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const SHOTS = path.resolve(process.argv[2] || 'tools/video/out/shots');
const OUT = path.resolve(process.argv[3] || 'tools/video/out/frames');
const FPS = +(process.argv[4] || 30);
const ONLY = process.argv.slice(5).map(Number);
const V = !!process.env.VERTICALE;
const SCALE = +(process.env.SCALA || 1);
const PIPE = OUT.endsWith('.mp4');

(async () => {
  let ff = null;
  if (PIPE) {
    ff = require('child_process').spawn('ffmpeg', ['-y', '-hide_banner', '-loglevel', 'error', '-f', 'image2pipe',
      '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
      '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  } else fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: V ? { width: 1080, height: 1920 } : { width: 1920, height: 1080 }, deviceScaleFactor: SCALE });
  page.on('console', (m) => { if (m.type() === 'warning' || m.type() === 'error') console.warn('pagina:', m.text()); });
  page.on('requestfailed', (r) => console.warn('manca il file:', decodeURI(r.url()).slice(7)));
  if (process.env.DATI) {
    const dati = Object.fromEntries(process.env.DATI.split(',').map(d => d.split('='))
      .map(([k, f]) => [k, JSON.parse(fs.readFileSync(f, 'utf8'))]));
    await page.addInitScript(`window.DATI = ${JSON.stringify(dati)};`);
  }
  const url = 'file://' + path.resolve(__dirname, process.env.PAGINA || 'video.html') + '?shots=' + encodeURIComponent('file://' + SHOTS) + (V ? '&v' : '') + (process.env.QUERY || '');
  await page.goto(url);
  await page.evaluate(() => window.ready);
  // le schermate della ricerca si caricano prima, così ogni fotogramma è completo
  await page.evaluate(async (dir) => {
    await Promise.all(dir.map(f => new Promise(r => { const im = new Image(); im.onload = im.onerror = r; im.src = f; })));
  }, [0, 1, 2, 3, 4, 5, 6].map(i => path.join(SHOTS, `cerca-${i}.png`)).filter(f => fs.existsSync(f)).map(f => 'file://' + f));
  const dur = await page.evaluate(() => window.DURATION);
  const times = ONLY.length ? ONLY : [...Array(Math.round(dur * FPS)).keys()].map(i => i / FPS).filter((_, i, tutti) => { const [k, n] = (process.env.PARTE || '0/1').split('/').map(Number); return i >= Math.floor(tutti.length * k / n) && i < Math.floor(tutti.length * (k + 1) / n); });
  let n = 0;
  for (const t of times) {
    await page.evaluate(async (t) => {
      window.seek(t);
      await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    }, t);
    if (ff) {
      const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    } else {
      const name = ONLY.length ? `t${String(t).replace('.', '_')}.png` : `f${String(n).padStart(5, '0')}.jpg`;
      await page.screenshot({ path: path.join(OUT, name), ...(ONLY.length ? {} : { type: 'jpeg', quality: 93 }) });
    }
    n++;
    if (!ONLY.length && n % 150 === 0) console.log(`${n}/${times.length}`);
  }
  await browser.close();
  if (ff) { ff.stdin.end(); await new Promise(r => ff.on('close', r)); }
})();
