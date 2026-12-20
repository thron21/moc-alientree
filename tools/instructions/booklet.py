#!/usr/bin/env python3
"""Lay out the Alien Tree building instructions as HTML pages (printed to PDF by make_pdf.js).

    python3 booklet.py LDRAWDIR model.ldr steps.json renders_dir outdir

renders_dir holds glrender.js output (step_NNN_c/_i.png, view_*). Writes outdir/instructions.html
and outdir/img/*. Style follows the White Rabbit booklet: grey parts box with Nx counts, oval size
labels on big bricks/plates, large step numbers, new parts outlined in red, a turn-the-model icon
when the view changes.
"""
import sys, os, re, json, html
from collections import OrderedDict, Counter
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from compose import compose
from instr_render import Lib, render

LIBDIR, MODEL, STEPS, RD, OUT = sys.argv[1:6]
os.makedirs(os.path.join(OUT, 'img'), exist_ok=True)
lib = Lib(LIBDIR)
steps = json.load(open(STEPS))
P = []
for line in open(MODEL):
    t = line.split()
    if len(t) == 15 and t[0] == '1': P.append((t[14], int(t[1])))
TOTAL = len(P)

COLOUR_NAMES = {0: 'Black', 2: 'Green', 5: 'Dark Pink', 10: 'Bright Green', 19: 'Tan', 27: 'Lime', 28: 'Dark Tan', 29: 'Bright Pink',
                34: 'Trans-Green', 35: 'Trans-Bright Green', 43: 'Trans-Light Blue', 70: 'Reddish Brown', 71: 'Light Bluish Gray',
                72: 'Dark Bluish Gray', 73: 'Medium Blue', 288: 'Dark Green', 308: 'Dark Brown', 326: 'Yellowish Green', 330: 'Olive Green'}

def part_img(part, colour):
    fn = f'img/part_{part[:-4]}_{colour}.png'; path = os.path.join(OUT, fn)
    if not os.path.exists(path):
        im = render(lib, [(colour, np.eye(4), part)], scale=1.4)
        k = min(1.0, 220 / im.width, 160 / im.height)
        if k < 1: im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))))
        im.save(path)
    return fn

def size_label(part):
    d = lib.desc(part)
    m = re.match(r'(Brick|Plate|Tile)\s+(\d+)\s*x\s*(\d+)\s*$', d.strip())
    if not m: return None
    a, b = sorted((int(m.group(2)), int(m.group(3))))
    if b >= 5 or (a >= 2 and b >= 3): return f'{a}x{b}'
    return None

TURN = ('<div class=turn title="Turn the model"><svg viewBox="0 0 60 60" width="40" height="40">'
        '<path d="M14 30a16 16 0 0 1 28-10" fill="none" stroke="#111" stroke-width="3.5"/><path d="M44 12l-1 11-10-3z" fill="#111"/>'
        '<path d="M46 30a16 16 0 0 1-28 10" fill="none" stroke="#111" stroke-width="3.5"/><path d="M16 48l1-11 10 3z" fill="#111"/></svg></div>')

def step_html(k):
    s = steps[k]; n = f'{k + 1:03d}'
    fn = f'img/step_{n}.jpg'
    if not os.path.exists(os.path.join(OUT, fn)):
        compose(os.path.join(RD, f'step_{n}_c.png'), os.path.join(RD, f'step_{n}_i.png'), new=s['idx'], out_w=1300).convert('RGB') \
            .save(os.path.join(OUT, fn), quality=82)
    cnt = OrderedDict()
    for i in s['idx']:
        cnt[P[i]] = cnt.get(P[i], 0) + 1
    items = []
    for (part, c), q in sorted(cnt.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        lab = size_label(part)
        tag = f'<span class=oval>{lab}</span>' if lab else ''
        items.append(f'<div class=pi><div class=pimg><img src="{part_img(part, c)}">{tag}</div><b>{q}x</b></div>')
    turn = k > 0 and steps[k - 1]['lon'] != s['lon']
    head = f'<div class=sec>{html.escape(s["title"])}</div>' if s['title'] else ''
    return (f'<section class=step>{head}<div class=left><div class=callout>{"".join(items)}</div><div class=num>{k + 1}</div>'
            + (TURN if turn else '') + f'</div><img class=model src="{fn}"></section>')

# ---- cover + overview
cover = compose(os.path.join(RD, 'view_cover_c.png'), os.path.join(RD, 'view_cover_i.png'), out_w=1800)
cover.convert('RGB').save(os.path.join(OUT, 'img/cover.jpg'), quality=88)
views = []
for v in ('01-high-3quarter', '02-opposite-3quarter', '03-front-3quarter', '04-side-3quarter'):
    im = compose(os.path.join(RD, f'view_{v}_c.png'), os.path.join(RD, f'view_{v}_i.png'), out_w=900)
    im.convert('RGB').save(os.path.join(OUT, f'img/{v}.jpg'), quality=85); views.append(f'img/{v}.jpg')

pages = [f'''<div class="page cover"><div class=brandbar><span>CHIEF ARA</span><span>MOC</span></div>
<img class=hero src="img/cover.jpg"><div class=title><h1>Alien Tree</h1><p>Braided-trunk tree on a floating rock island</p></div>
<div class=meta><b>{TOTAL:,}</b> pieces</div></div>''']
phases = OrderedDict()
for k, s in enumerate(steps):
    if s['title']: phases[s['title']] = k + 1
toc = ''.join(f'<li><span>{html.escape(t)}</span><b>{n}</b></li>' for t, n in phases.items())
pages.append(f'''<div class="page overview"><h2>Build overview</h2><div class=ov><ol class=toc>{toc}</ol>
<div class=views>{''.join(f'<img src="{v}">' for v in views)}</div></div>
<p class=note>Hidden structure is Lime. Strands are 65473 elbows joined with 32062 axles: push each axle halfway into the
last elbow, then turn the next elbow to match the picture before pressing it home.</p><div class=pno>002</div></div>''')

# ---- steps, two per page
pno = 3
for k in range(0, len(steps), 2):
    body = step_html(k) + ('<hr>' + step_html(k + 1) if k + 1 < len(steps) else '')
    pages.append(f'<div class="page steps">{body}<div class=pno>{pno:03d}</div></div>'); pno += 1

# ---- parts inventory
inv = Counter(P)
lots = sorted(inv.items(), key=lambda kv: (kv[0][1], kv[0][0]))
PER = 42
for i in range(0, len(lots), PER):
    cells = ''.join(f'<div class=ii><img src="{part_img(p, c)}"><b>{q}x</b><span>{p[:-4]}<br>{COLOUR_NAMES.get(c, c)}</span></div>' for (p, c), q in lots[i:i + PER])
    pages.append(f'<div class="page inv"><h2>Parts list{"" if i == 0 else " (continued)"}</h2><div class=grid>{cells}</div><div class=pno>{pno:03d}</div></div>'); pno += 1

CSS = '''
@page{size:824.9pt 612.3pt;margin:0}
*{box-sizing:border-box}
html,body{margin:0;background:#888}
body{font-family:"Liberation Sans",Arial,Helvetica,sans-serif;color:#111}
.page{width:824.9pt;height:612.3pt;background:#e4e4e4;position:relative;overflow:hidden;page-break-after:always;margin:0 auto 12px}
.brandbar{position:absolute;left:0;top:0;right:0;height:46pt;background:#c8102e;color:#fff;display:flex;justify-content:space-between;align-items:center;padding:0 28pt;font:800 20pt "Liberation Sans",Arial;letter-spacing:.12em}
.hero{position:absolute;left:40pt;top:56pt;width:calc(100% - 80pt);height:calc(100% - 170pt);object-fit:contain}
.title{position:absolute;left:36pt;bottom:30pt}
.title h1{font:800 46pt "Liberation Sans",Arial;margin:0;letter-spacing:-.02em}
.title p{margin:2pt 0 0;font-size:16pt;color:#444}
.meta{position:absolute;right:36pt;bottom:36pt;font-size:16pt;background:#fff;border:2pt solid #222;border-radius:10pt;padding:8pt 16pt}
.meta b{font-size:22pt}
h2{font:800 24pt "Liberation Sans",Arial;margin:0;position:absolute;left:36pt;top:24pt}
.ov{position:absolute;left:36pt;right:36pt;top:70pt;bottom:80pt;display:flex;gap:24pt}
.toc{margin:0;padding:0;list-style:none;width:34%;font-size:11pt;columns:1}
.toc li{display:flex;justify-content:space-between;border-bottom:1pt solid #bbb;padding:3.2pt 0}
.views{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:10pt}
.views img{width:100%;height:100%;object-fit:contain;background:#fff;border:1pt solid #222;border-radius:6pt}
.note{position:absolute;left:36pt;right:36pt;bottom:30pt;font-size:11pt;margin:0;background:#fff;border:1.2pt solid #222;border-radius:8pt;padding:8pt 12pt}
.steps .step{position:absolute;left:30pt;right:30pt;height:268pt}
.steps .step:first-child{top:16pt}
.steps hr{position:absolute;left:30pt;right:30pt;top:292pt;margin:0;border:0;border-top:1.2pt solid #222}
.steps hr+.step{top:302pt}
.sec{position:absolute;right:0;top:0;font:700 12pt "Liberation Sans",Arial;background:#222;color:#fff;padding:3pt 10pt;border-radius:4pt;z-index:3}
.left{position:absolute;left:0;top:0;width:44%;z-index:2}
.callout{display:inline-flex;flex-wrap:wrap;align-items:flex-end;gap:10pt 14pt;background:#e4e4e4;border:1.2pt solid #222;border-radius:9pt;padding:9pt 12pt 7pt;max-width:100%}
.pi{display:flex;flex-direction:column;align-items:flex-start;font-size:9.5pt}
.pi b{font-weight:400;margin-top:2pt}
.pimg{position:relative}
.pimg img{zoom:.42;display:block}
.oval{position:absolute;right:-4pt;bottom:-6pt;font-size:7pt;background:#e4e4e4;border:1.1pt solid #222;border-radius:50%;padding:1.5pt 6pt}
.num{font:400 32pt "Liberation Sans",Arial;margin:4pt 0 0 2pt}
.turn{display:inline-flex;background:#fff;border:1.2pt solid #222;border-radius:8pt;padding:3pt 5pt;margin-top:4pt}
.model{position:absolute;right:0;top:0;width:62%;height:100%;object-fit:contain;object-position:right center}
.pno{position:absolute;right:30pt;bottom:12pt;font-size:11pt}
.inv .grid{position:absolute;left:30pt;right:30pt;top:64pt;bottom:36pt;display:grid;grid-template-columns:repeat(7,1fr);grid-auto-rows:1fr;gap:6pt}
.ii{background:#fff;border:1pt solid #bbb;border-radius:5pt;padding:4pt;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;font-size:8pt;text-align:center}
.ii img{zoom:.36;flex:1;object-fit:contain}
.ii b{font-size:10pt}
.ii span{color:#444;line-height:1.15}
'''
open(os.path.join(OUT, 'instructions.html'), 'w').write(
    f'<!doctype html><html><head><meta charset=utf-8><title>Alien Tree instructions</title><style>{CSS}</style></head><body>{"".join(pages)}</body></html>')
print(len(pages), 'pages')
