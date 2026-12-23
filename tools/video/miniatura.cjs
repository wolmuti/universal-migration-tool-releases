// Miniature per YouTube, 1280×720, con i colori di tema.js.
// Uso: node tools/video/miniatura.cjs <file.jpg> <posa> <titolo con <br>> <riga sotto> [TUTORIAL]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [OUT, posa, titolo, riga, kick = ''] = process.argv.slice(2);
(async () => {
  const tmp = path.join(__dirname, 'out', 'miniatura.html');
  fs.mkdirSync(path.dirname(tmp), { recursive: true });
  fs.writeFileSync(tmp, `<!DOCTYPE html><html><head><meta charset="utf-8"><base href="file://${__dirname}/"><script>window.L = (it, en) => ${process.env.LINGUA === 'en'} ? en : it</script><script src="tema.js"></script><script src="pezzi.js"></script><style>
    @font-face{font-family:Inter;src:url(fonti/inter-latin.woff2) format("woff2");font-weight:100 900}
    body{margin:0;width:1280px;height:720px;overflow:hidden;position:relative;font-family:Inter,sans-serif;background:radial-gradient(900px 620px at 70% 22%,var(--sfondo1) 0%,var(--sfondo2) 45%,var(--sfondo3) 100%)}
    .fx{position:absolute}.w{position:absolute;left:-50px;top:78px;width:642px;height:642px;filter:drop-shadow(0 18px 22px rgba(0,0,0,.35))}
    .by{font-size:17px;color:var(--tenue);display:flex;align-items:center;gap:7px;letter-spacing:.04em}.by b{color:#fff;letter-spacing:.08em;text-transform:uppercase}.wm{width:24px;height:24px}
    #t{position:absolute;left:560px;top:190px}.k{color:var(--accento);font-size:26px;font-weight:780;letter-spacing:.16em;margin-bottom:10px}
    h1{margin:0;color:#fff;font-size:98px;line-height:1;font-weight:830;letter-spacing:-.04em;white-space:nowrap}
    .s{display:inline-block;margin-top:34px;background:#fff;color:var(--scuro);font-size:34px;font-weight:760;padding:12px 22px;border-radius:14px;white-space:nowrap}
    </style></head><body><div id="m"></div><img class="w" src="wolmuti/${posa}.png"><div id="t"><div class="k">${kick}</div><h1>${titolo}</h1><div class="s">${riga}</div></div>
    <script>const P=window.PEZZI;document.getElementById('m').innerHTML=P.MARK('l',562,62,84)+'<div class="fx" style="left:664px;top:62px;font-size:42px;font-weight:800;letter-spacing:-.03em;color:#fff;white-space:nowrap">'+TEMA.nome+'</div>'+P.BY('b',667,118)</script></body></html>`);
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await p.goto('file://' + tmp); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: OUT, type: 'jpeg', quality: 92 });
  await b.close(); fs.unlinkSync(tmp);
})();
