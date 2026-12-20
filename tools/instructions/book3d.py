#!/usr/bin/env python3
"""Interactive instructions page in the Mountain Base set-up.

    python3 book3d.py LDRAWDIR model.ldr substeps.json renders_dir outdir

Writes outdir/index.html and outdir/img/*.jpg. Copy viewer.js and model.json next to it.
Layout: intro with a key, then sections (base, trunk, canopy, ground), each numbered step with an
overview picture and its lettered sub-steps. A sub-step card has the picture (earlier pieces
faded, new ones in colour, a red box where they go) and a tick list, one row per piece, with a
Show button that outlines that piece on the picture. Every sub-step has a 3D view button that
opens viewer.js: the build so far in 3D, this sub-step in colour, the active piece glowing.
"""
import sys, os, io, re, json, html, base64, math
from collections import Counter
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from compose3d import compose
from instr_render import Lib, render

LIBDIR, MODEL, SUBS, RD, OUT = sys.argv[1:6]
os.makedirs(os.path.join(OUT, 'img'), exist_ok=True)
lib = Lib(LIBDIR)
D = json.load(open(SUBS))
P = []
for line in open(MODEL):
    t = line.split()
    if len(t) == 15 and t[0] == '1':
        P.append(dict(part=t[14][:-4], c=int(t[1]), pos=np.array(list(map(float, t[2:5]))),
                      m=np.array(list(map(float, t[5:14]))).reshape(3, 3)))
YBOT = max(p['pos'][1] for p in P)
CN = {0: 'Black', 2: 'Green', 5: 'Dark Pink', 10: 'Bright Green', 19: 'Tan', 27: 'Lime', 28: 'Dark Tan', 29: 'Bright Pink',
      34: 'Trans-Green', 35: 'Trans-Bright Green', 43: 'Trans-Light Blue', 70: 'Reddish Brown', 71: 'Light Bluish Gray',
      72: 'Dark Bluish Gray', 73: 'Medium Blue', 288: 'Dark Green', 308: 'Dark Brown', 326: 'Yellowish Green', 330: 'Olive Green'}
esc = lambda s: html.escape(str(s), quote=True)

def desc(part, depth=0):
    d = re.sub(r'\s+', ' ', lib.desc(part + '.dat').replace('~', '')).strip()
    m = re.match(r'Moved to (\S+)', d)
    return desc(m.group(1), depth + 1) if m and depth < 3 else d

THUMB = {}
def thumb(part, c):
    k = f'p{re.sub(r"[^A-Za-z0-9]", "_", part)}_{c}'
    if k not in THUMB:
        im = render(lib, [(c, np.eye(4), part + '.dat')], scale=1.1)
        bgim = Image.new('RGB', im.size, (255, 255, 255)); bgim.paste(im, mask=im.split()[3] if im.mode == 'RGBA' else None)
        s = 112 / max(im.size); bgim = bgim.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        sq = Image.new('RGB', (112, 112), (255, 255, 255)); sq.paste(bgim, ((112 - bgim.width) // 2, (112 - bgim.height) // 2))
        b = io.BytesIO(); sq.save(b, 'JPEG', quality=80)
        THUMB[k] = 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    return k

DIRS = ['front', 'front-right', 'right', 'back-right', 'back', 'back-left', 'left', 'front-left']
def where(p):
    x, y, z = p['pos']
    up = (YBOT - y) / 8
    r = math.hypot(x, z) / 20
    s = f'{up:.0f} plates up'
    if r < 1: return 'centre · ' + s
    ang = math.degrees(math.atan2(x, -z)) % 360               # front = -Z in LDraw
    return f'{DIRS[int((ang + 22.5) // 45) % 8]} · {r:.0f} studs out · {s}'

def hint(p):
    if p['part'] == '65473': return ' · turn it to match the picture'
    if p['part'] == '32062': return ' · inside the elbow joint'
    return ''

def jpg(im, name, q=74):
    im.convert('RGB').save(os.path.join(OUT, 'img', name), 'JPEG', quality=q, optimize=True)
    return 'img/' + name

# ------------------------------------------------------------------ pictures
cover, _ = compose(os.path.join(RD, 'cover_c.png'), os.path.join(RD, 'cover_i.png'), out_w=1100, bg=(236, 232, 222), fit=True)
jpg(cover, 'cover.jpg', 80)

sub_no = 0
body = []
for gkey, gname, glead in D['groups']:
    steps = [s for s in D['steps'] if s['group'] == gkey]
    nsub = sum(len(s['subs']) for s in steps); npc = sum(len(x['idx']) for s in steps for x in s['subs'])
    body.append(f'<section class="sec" id="g-{gkey}"><header class="sechead"><div><p class="eyebrow">Steps {steps[0]["n"]}–{steps[-1]["n"]}</p>'
                f'<h2>{esc(gname)}</h2></div><p class="count">{len(steps)} steps · {nsub} sub-steps · {npc} pieces</p></header>'
                f'<p class="lead">{esc(glead)}</p>')
    for s in steps:
        n = s['n']
        ov, _ = compose(os.path.join(RD, f'lvl_{n:02d}_c.png'), os.path.join(RD, f'lvl_{n:02d}_i.png'), out_w=640, bg=(236, 232, 222), fit=True)
        ovs = jpg(ov, f'L{n:02d}.jpg', 72)
        cnt = sum(len(x['idx']) for x in s['subs'])
        body.append(f'<div class="big" id="s{n}"><div class="bighead"><span class="bnum">{n}</span><div><h3>{esc(s["title"])}</h3>'
                    f'<p>{cnt} pieces in {len(s["subs"])} sub-step{"s" if len(s["subs"]) > 1 else ""}</p></div></div>'
                    f'<img class="ov" src="{ovs}" alt="The tree after step {n}, this step in colour" loading="lazy" width="{ov.width}" height="{ov.height}">')
        for x in s['subs']:
            sub_no += 1
            nn = f'{sub_no:03d}'
            im, polys = compose(os.path.join(RD, f'sub_{nn}_c.png'), os.path.join(RD, f'sub_{nn}_i.png'),
                                os.path.join(RD, f'sub_{nn}_n.png'), x['idx'], out_w=900, bg=(236, 232, 222))
            src = jpg(im, f's{nn}.jpg')
            have = [i for i in x['idx'] if polys.get(i)]
            rows = []
            # tick order: as built (generator order within the sub-step)
            for k, gi in enumerate(x['idx']):
                p = P[gi]
                poly = polys.get(gi)
                if not poly and have:                                 # hidden (e.g. an axle inside an elbow): nearest piece
                    j = min(have, key=lambda h: np.linalg.norm(P[h]['pos'] - p['pos'])); poly = polys[j]
                pts = ' '.join(f'{a},{b}' for a, b in (poly or []))
                cid = f'{x["label"]}-{k}'
                col = lib.rgb(p['c'])
                rows.append(f'<li data-poly="{pts}"><input type="checkbox" id="{cid}" data-k="{cid}"><label for="{cid}">'
                            f'<span class="pp {thumb(p["part"], p["c"])}" aria-hidden="true"></span>'
                            f'<span class="pn">{esc(desc(p["part"]))} <span class="pid">{esc(p["part"])}</span></span>'
                            f'<span class="pc"><span class="sw" style="background:rgb{col}"></span>{esc(CN.get(p["c"], p["c"]))}</span>'
                            f'<span class="wh">{esc(where(p) + hint(p))}</span></label>'
                            f'<button class="eye" type="button" aria-label="Show this piece in the picture">Show</button></li>')
            body.append(f'<article class="step" id="s{x["label"]}" data-i="{",".join(map(str, x["idx"]))}" data-t="{json.dumps(x["t"])}" '
                        f'data-v="[{x["lon"]},{x["lat"]}]" data-r="{x["r"]}"><div class="shot"><img src="{src}" alt="Sub-step {x["label"]}" '
                        f'loading="lazy" width="{im.width}" height="{im.height}"><svg class="hl" viewBox="0 0 {im.width} {im.height}" aria-hidden="true">'
                        f'<polygon class="o" points=""/><polygon class="i" points=""/></svg></div>'
                        f'<div class="side"><div class="shead"><div class="snum">{x["label"]}</div><button class="b3d" type="button">3D view</button></div>'
                        f'<ul class="ticks">{"".join(rows)}</ul><p class="tot">{len(x["idx"])} piece{"s" if len(x["idx"]) > 1 else ""}</p></div></article>')
            if sub_no % 25 == 0: print('sub', sub_no, flush=True)
        body.append('</div>')
    body.append('</section>')

# ------------------------------------------------------------------ parts list
inv = Counter((p['part'], p['c']) for p in P)
lots = sorted(inv.items(), key=lambda kv: (CN.get(kv[0][1], ''), kv[0][0]))
cells = ''.join(f'<li><span class="pp {thumb(pt, c)}" aria-hidden="true"></span><b>{q}x</b><span class="pid">{esc(pt)}</span>'
                f'<span class="pc"><span class="sw" style="background:rgb{lib.rgb(c)}"></span>{esc(CN.get(c, c))}</span></li>' for (pt, c), q in lots)
body.append(f'<section class="after" id="parts"><h2>Full parts list</h2><p class="lead">{len(P):,} pieces in {len(inv)} lots. '
            f'Rebrickable CSV: <code>model/alien-tree-rebrickable.csv</code> in the repository.</p><ul class="inv">{cells}</ul></section>')

nsubs = sub_no
nav = ''.join(f'<a href="#g-{k}">{esc(n)}</a>' for k, n, _ in D['groups']) + '<a href="#parts">Parts list</a>'
intro = f'''<header class="intro"><p class="eyebrow">Chief Ara MOC · version 0.2</p><h1>Alien Tree</h1>
<p>A braided-trunk tree on a floating rock island: six strands of 65473 elbows wind up a hollow core and out to ten leaf platforms with hanging gem lanterns.
{len(P):,} pieces. Each numbered step is one stage of the build, split into sub-steps of up to 14 pieces; {nsubs} sub-steps in all.</p>
<img class="hero" src="img/cover.jpg" alt="The finished Alien Tree" width="{cover.width}" height="{cover.height}">
<div class="key">
<div class="k"><b><span class="redbox"></span>Red box</b><span>Where this sub-step's pieces go. New pieces are in full colour; everything built earlier is pale blue-grey.</span></div>
<div class="k"><b>3D view</b><span>Opens the build so far in 3D. Drag to turn it, pinch to zoom. The piece to place next glows yellow; Tick piece moves to the next one.</span></div>
<div class="k"><b><span class="sw" style="background:#a5ca18"></span>Lime = any colour</b><span>Hidden inside the island and the core. Use any spare pieces of that size.</span></div>
<div class="k"><b>Placement</b><span>Seen from the front: direction from the trunk's centre line, studs out from it, and height in plates above the table.</span></div>
<div class="k"><b>Strands</b><span>Each strand is 65473 elbows joined by 32062 axles. Push the axle halfway in, turn the next elbow to match the picture or the 3D view, then press it home.</span></div>
<div class="k"><b>Tick lists</b><span>Tap a row when the piece is on. Show outlines it on the picture. Ticks are saved in this browser.</span></div></div>
<nav aria-label="Sections">{nav}</nav></header>'''

V3D = '''<div id="v3d" hidden><canvas id="v3d-canvas"></canvas>
<div class="v3d-top"><span id="v3d-label"></span><button id="v3d-close" type="button">Close</button></div>
<div id="v3d-msg" hidden></div>
<div class="v3d-bar"><button id="v3d-prev" type="button">&#9664; Prev</button><button id="v3d-reset" type="button">Reset view</button><button id="v3d-tick" type="button">Tick piece</button><button id="v3d-next" type="button">Next &#9654;</button></div>
<p class="v3d-hint">Drag to turn · pinch to zoom · two fingers to slide</p></div>'''

CSS = open(os.path.join(HERE, 'book3d.css')).read()
PP = ''.join(f'.pp.{k}{{background-image:url({u})}}' for k, u in THUMB.items())
JS = '''<script>
(function(){ let st={}; try{ st=JSON.parse(localStorage.getItem('alientree-ticks')||'{}'); }catch(e){}
document.querySelectorAll('.ticks input').forEach(function(cb){ if(st[cb.dataset.k]) cb.checked=true;
  cb.addEventListener('change',function(){ if(cb.checked) st[cb.dataset.k]=1; else delete st[cb.dataset.k];
    try{ localStorage.setItem('alientree-ticks',JSON.stringify(st)); }catch(e){} }); }); })();
(function(){ document.querySelectorAll('article.step').forEach(function(art){
  var lis=[].slice.call(art.querySelectorAll('.ticks li')), ps=art.querySelectorAll('svg.hl polygon');
  function show(li){ lis.forEach(function(x){ x.classList.toggle('on', x===li); });
    var pts=li?li.getAttribute('data-poly')||'':''; ps.forEach(function(p){ p.setAttribute('points',pts); }); }
  function cur(){ for(var i=0;i<lis.length;i++){ if(!lis[i].querySelector('input').checked) return lis[i]; } return null; }
  function upd(){ show(cur()); }
  lis.forEach(function(li){ li.querySelector('input').addEventListener('change',upd);
    li.addEventListener('mouseenter',function(){ show(li); }); li.addEventListener('mouseleave',upd);
    var eye=li.querySelector('.eye'); if(eye) eye.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); show(li); }); });
  upd(); }); })();
</script>'''
doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
       '<title>Alien Tree instructions</title>'
       '<meta name="claude:search" content="Step-by-step LEGO building instructions for the Alien Tree MOC, a braided-trunk tree on a floating rock island. Each sub-step has a picture with the new pieces in colour, a tick list of pieces with a Show outline, and a 3D view of the build so far that you can turn and zoom. Like a LEGO instruction booklet with an interactive 3D model.">'
       '<meta name="claude:viewport-fit-sides" content="cover">'
       '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
       '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=Inter:wght@400;500;600&display=swap">'
       f'<style>{CSS}{PP}</style></head><body><main class="wrap">{intro}{"".join(body)}</main>{V3D}'
       '<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",'
       '"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>'
       f'<script type="module" src="viewer.js"></script>{JS}</body></html>')
open(os.path.join(OUT, 'index.html'), 'w').write(doc)
print(f'{len(D["steps"])} steps, {nsubs} sub-steps, {len(THUMB)} thumbnails, index.html {len(doc) / 1e6:.2f} MB')
