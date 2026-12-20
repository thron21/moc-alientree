// Print instructions.html to a PDF (and optional page PNGs).
//   node make_pdf.js outdir [pdfname] [pngPages e.g. "1,3,40"]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const dir = path.resolve(process.argv[2]);
  const name = process.argv[3] || 'instructions.pdf';
  const shots = (process.argv[4] || '').split(',').filter(Boolean).map(Number);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1100, height: 816 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.join(dir, 'instructions.html'), { waitUntil: 'load' });
  await p.pdf({ path: path.join(dir, name), width: '11.457in', height: '8.504in', printBackground: true, preferCSSPageSize: true });
  const pages = await p.$$('.page');
  for (const n of shots) if (pages[n - 1]) await pages[n - 1].screenshot({ path: path.join(dir, `page-${n}.png`) });
  console.log('pages', pages.length);
  await b.close();
})();
