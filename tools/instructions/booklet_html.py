#!/usr/bin/env python3
"""Self-contained HTML instruction booklet (the MOC Pipeline app's 'HTML instructions' format).

    python3 booklet_html.py LDRAWDIR model.ldr steps.json renders_dir out.html

Pipeline rules: one page per step with the step number large; a callout box of the new parts with
quantity, part ID and colour name; a colour key and full parts inventory at the start; everything
inlined (CSS, images as data URIs), no external links; readable on an iPad propped on the table.
Works with scripts off (the app previews it sandboxed): pages snap, navigation is plain #links.
A tiny optional script adds arrow-key / swipe paging when it is opened on its own.
"""
import sys, os, io, re, json, html, base64
from collections import OrderedDict, Counter
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from compose import compose
from instr_render import Lib, render

LIBDIR, MODEL, STEPS, RD, OUT = sys.argv[1:6]
lib = Lib(LIBDIR)
steps = json.load(open(STEPS))
P = []
for line in open(MODEL):
    t = line.split()
    if len(t) == 15 and t[0] == '1': P.append((t[14][:-4], int(t[1])))
TOTAL = len(P)
CN = {0: 'Black', 2: 'Green', 5: 'Dark Pink', 10: 'Bright Green', 19: 'Tan', 27: 'Lime', 28: 'Dark Tan', 29: 'Bright Pink',
      34: 'Trans-Green', 35: 'Trans-Bright Green', 43: 'Trans-Light Blue', 70: 'Reddish Brown', 71: 'Light Bluish Gray',
      72: 'Dark Bluish Gray', 73: 'Medium Blue', 288: 'Dark Green', 308: 'Dark Brown', 326: 'Yellowish Green', 330: 'Olive Green'}
esc = lambda s: html.escape(str(s), quote=True)

def uri(im, fmt='JPEG', q=62):
    b = io.BytesIO()
    if fmt == 'JPEG': im.convert('RGB').save(b, 'JPEG', quality=q, optimize=True)
    else: im.save(b, 'PNG', optimize=True)
    return f'data:image/{fmt.lower()};base64,' + base64.b64encode(b.getvalue()).decode()

THUMB = {}           # (part, colour) -> css class; each picture is stored once, as a CSS rule
def thumb(part, c):
    if (part, c) not in THUMB:
        im = render(lib, [(c, np.eye(4), part + '.dat')], scale=1.1)
        k = min(1.0, 150 / im.width, 110 / im.height)
        if k < 1: im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        THUMB[(part, c)] = (f't{len(THUMB)}', uri(im, 'PNG'))
    return THUMB[(part, c)][0]

def short_desc(part):
    d = lib.desc(part + '.dat')
    return re.sub(r'\s+', ' ', d.replace('~', '')).strip()

# ------------------------------------------------------------------ front matter
cover = compose(os.path.join(RD, 'view_cover_c.png'), os.path.join(RD, 'view_cover_i.png'), bg=(255, 255, 255), out_w=1400)
inv = Counter(P)
cols = sorted({c for _, c in P}, key=lambda c: CN.get(c, str(c)))
phases = OrderedDict()
for k, s in enumerate(steps):
    if s['title']: phases[s['title']] = k + 1

out = []
out.append(f'''<section class="pg cover" id="top"><div class=in>
<div class=brand><span>CHIEF ARA</span><span>MOC</span></div>
<img class=hero alt="Finished Alien Tree" src="{uri(cover, q=80)}">
<h1>Alien Tree</h1><p class=lede>Braided-trunk tree on a floating rock island</p>
<div class=facts><span><b>{TOTAL:,}</b> pieces</span><span><b>{len(steps)}</b> steps</span><span><b>{len(inv)}</b> part/colour lots</span></div>
<nav class=jump><a href="#colours">Colour key</a><a href="#parts">Parts inventory</a><a href="#contents">Contents</a><a class=go href="#s1">Start building →</a></nav>
</div></section>''')

sw = ''.join(f'<li><i style="background:rgb{lib.rgb(c)}"></i><b>{esc(CN.get(c, c))}</b><span>LDraw {c}</span></li>' for c in cols)
out.append(f'''<section class="pg" id="colours"><div class=in><h2>Colour key</h2>
<p class=muted>Hidden structure is Lime. Everything you see in the finished tree is in its show colour.</p>
<ul class=key>{sw}</ul><nav class=pn><a href="#top">← Cover</a><a href="#parts">Parts inventory →</a></nav></div></section>''')

lots = sorted(inv.items(), key=lambda kv: (CN.get(kv[0][1], ''), kv[0][0]))
cells = ''.join(f'<li><i class="pt {thumb(p, c)}"></i><b>{q}x</b><span class=id>{esc(p)}</span><span>{esc(CN.get(c, c))}</span></li>' for (p, c), q in lots)
out.append(f'''<section class="pg inv" id="parts"><div class=in><h2>Parts inventory</h2>
<p class=muted>{TOTAL:,} pieces in {len(inv)} lots, by colour. A Rebrickable CSV is in <code>model/alien-tree-rebrickable.csv</code>.</p>
<ul class=grid>{cells}</ul><nav class=pn><a href="#colours">← Colour key</a><a href="#contents">Contents →</a></nav></div></section>''')

toc = ''.join(f'<li><a href="#s{n}"><span>{esc(t)}</span><b>Step {n}</b></a></li>' for t, n in phases.items())
out.append(f'''<section class="pg" id="contents"><div class=in><h2>Contents</h2>
<ol class=toc>{toc}</ol>
<p class=tip><b>Strands:</b> each braided strand is 65473 elbows joined by 32062 axles. Push the axle halfway into the last elbow,
turn the next elbow until it matches the picture, then press it home.</p>
<nav class=pn><a href="#parts">← Parts inventory</a><a class=go href="#s1">Step 1 →</a></nav></div></section>''')

# ------------------------------------------------------------------ steps
cur_title = ''
for k, s in enumerate(steps):
    n = k + 1
    if s['title']: cur_title = s['title']
    im = compose(os.path.join(RD, f'step_{n:03d}_c.png'), os.path.join(RD, f'step_{n:03d}_i.png'), new=s['idx'], bg=(255, 255, 255), out_w=960)
    cnt = OrderedDict()
    for i in s['idx']: cnt[P[i]] = cnt.get(P[i], 0) + 1
    items = ''.join(f'<li><i class="pt {thumb(p, c)}"></i><b>{q}x</b><span class=id>{esc(p)}</span><span>{esc(CN.get(c, c))}</span></li>'
                    for (p, c), q in sorted(cnt.items(), key=lambda kv: (kv[0][0], kv[0][1])))
    turn = k > 0 and steps[k - 1]['lon'] != s['lon']
    prev = f'<a href="#s{n - 1}">← {n - 1}</a>' if n > 1 else '<a href="#contents">← Contents</a>'
    nxt = f'<a class=go href="#s{n + 1}">{n + 1} →</a>' if n < len(steps) else '<a class=go href="#done">Finish →</a>'
    out.append(f'''<section class="pg st" id="s{n}"><div class=in>
<header><span class=num>{n}</span><div class=hd><b>{esc(cur_title)}</b><span>Step {n} of {len(steps)}{" · <em>turn the model</em>" if turn else ""}</span></div>
<span class=bar><i style="width:{n / len(steps) * 100:.1f}%"></i></span></header>
<div class=body><ul class=call>{items}</ul><img class=model alt="Step {n}" src="{uri(im)}"></div>
<nav class=pn>{prev}<a class=toc-l href="#contents">Contents</a>{nxt}</nav></div></section>''')
    if n % 20 == 0: print('step', n, flush=True)

fin = compose(os.path.join(RD, 'view_01-high-3quarter_c.png'), os.path.join(RD, 'view_01-high-3quarter_i.png'), bg=(255, 255, 255), out_w=1300)
out.append(f'''<section class="pg cover" id="done"><div class=in><h2>Finished</h2><img class=hero alt="Finished Alien Tree" src="{uri(fin, q=80)}">
<nav class=pn><a href="#s{len(steps)}">← Step {len(steps)}</a><a href="#top">Back to the cover</a></nav></div></section>''')

CSS = '''
:root{color-scheme:light;--ink:#111;--mute:#555;--line:#d4d4d4;--call:#d7ecf7;--callb:#7fb8d8;--red:#c8102e;--bg:#fff}
*{box-sizing:border-box;min-width:0}
html{scroll-snap-type:y mandatory;scroll-behavior:smooth}
body{margin:0;background:#e9e9e9;color:var(--ink);font:17px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
.pg{min-height:100vh;min-height:100dvh;scroll-snap-align:start;background:var(--bg);border-bottom:6px solid #e9e9e9;display:flex}
.in{width:100%;max-width:1400px;margin:0 auto;padding:18px max(16px,3vw) 14px;display:flex;flex-direction:column;gap:12px}
h1{font-size:clamp(40px,7vw,72px);line-height:1;margin:0;font-weight:900;letter-spacing:-.02em}
h2{font-size:clamp(28px,4vw,40px);margin:0;font-weight:900}
.brand{display:flex;justify-content:space-between;background:var(--red);color:#fff;font-weight:900;letter-spacing:.14em;padding:10px 18px;border-radius:6px}
.hero{width:100%;max-height:58vh;object-fit:contain}
.lede{font-size:22px;color:var(--mute);margin:0}
.facts{display:flex;flex-wrap:wrap;gap:10px}.facts span{border:2px solid var(--ink);border-radius:10px;padding:6px 14px;font-size:18px}.facts b{font-size:24px}
nav{display:flex;flex-wrap:wrap;gap:10px}
nav a{display:inline-flex;align-items:center;min-height:48px;padding:0 18px;border-radius:24px;border:2px solid var(--ink);color:var(--ink);text-decoration:none;font-weight:700;font-size:18px}
nav a.go{background:var(--ink);color:#fff}
.pn{margin-top:auto;justify-content:space-between}
.muted{color:var(--mute);margin:0}
code{font-size:.9em}
.key{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.key li{display:grid;grid-template-columns:52px 1fr;grid-template-rows:auto auto;column-gap:12px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:8px}
.key i{grid-row:span 2;width:52px;height:40px;border-radius:7px;border:1.5px solid #0004}
.key span{color:var(--mute);font-size:14px}
.grid,.call{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.grid{grid-template-columns:repeat(auto-fill,minmax(120px,1fr))}
.grid li,.call li{display:flex;flex-direction:column;align-items:center;text-align:center;font-size:13px;line-height:1.2;padding:6px 4px;border-radius:8px}
.grid li{border:1px solid var(--line)}
.pt{display:block;height:64px;width:100%;background:center/contain no-repeat;margin-bottom:4px}
.grid b,.call b{font-size:20px}
.id{font-weight:700}
.toc{margin:0;padding:0;list-style:none;columns:2 320px;column-gap:24px}
.toc a{display:flex;justify-content:space-between;gap:12px;padding:12px 4px;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none;font-size:19px;break-inside:avoid}
.toc b{color:var(--mute);font-weight:600;white-space:nowrap}
.tip{background:var(--call);border:2px solid var(--callb);border-radius:12px;padding:12px 16px;margin:0}
.st header{display:grid;grid-template-columns:auto 1fr;align-items:center;column-gap:16px}
.num{font-size:clamp(64px,9vw,110px);font-weight:900;line-height:.9;letter-spacing:-.03em}
.hd{display:flex;flex-direction:column}.hd b{font-size:22px}.hd span{color:var(--mute)}.hd em{color:var(--red);font-style:normal;font-weight:700}
.bar{grid-column:1/-1;height:6px;background:#eee;border-radius:3px;margin-top:10px;overflow:hidden}.bar i{display:block;height:100%;background:var(--red)}
.body{flex:1;display:grid;grid-template-columns:minmax(220px,30%) 1fr;gap:16px;align-items:start}
.call{background:var(--call);border:2px solid var(--callb);border-radius:14px;padding:10px;grid-template-columns:repeat(auto-fill,minmax(96px,1fr));align-self:start}
.model{width:100%;max-height:calc(100dvh - 230px);object-fit:contain}
@media (max-width:760px),(orientation:portrait) and (max-width:1100px){
 .body{grid-template-columns:1fr}.model{max-height:52vh}.call{grid-template-columns:repeat(auto-fill,minmax(86px,1fr))}}
'''
JS = '''<script>{const ids=[...document.querySelectorAll('.pg')].map(s=>s.id);
const at=()=>{const y=scrollY+innerHeight/3;let i=0;document.querySelectorAll('.pg').forEach((s,k)=>{if(s.offsetTop<=y)i=k});return i};
addEventListener('keydown',e=>{if(['ArrowRight','ArrowDown','PageDown',' '].includes(e.key)){e.preventDefault();location.hash=ids[Math.min(ids.length-1,at()+1)]}
 if(['ArrowLeft','ArrowUp','PageUp'].includes(e.key)){e.preventDefault();location.hash=ids[Math.max(0,at()-1)]}});}</script>'''
THUMBCSS = ''.join(f'.{k}{{background-image:url({u})}}' for k, u in THUMB.values())
doc = (f'<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
       f'<title>Alien Tree instructions</title><style>{CSS}{THUMBCSS}</style></head><body>{"".join(out)}{JS}</body></html>')
open(OUT, 'w').write(doc)
print(f'{len(steps)} steps, {len(out)} pages, {os.path.getsize(OUT) / 1e6:.1f} MB -> {OUT}')
