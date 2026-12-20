// WebGL sub-step renderer for the interactive instructions (headless Chromium + three.js r128).
//   node glrender3d.js THREE_MIN_JS model.json substeps.json outdir [W H]
// For each sub-step NNN (1-based, in book order) writes:
//   sub_NNN_c.png  colour: earlier pieces faded pale blue-grey, this sub-step's pieces in full colour
//   sub_NNN_i.png  part ids of everything visible (id+1 = R + 256*G), for edge lines
//   sub_NNN_n.png  part ids of this sub-step's pieces only (unoccluded), for the red box and the
//                  per-piece "Show" outlines
// and for each numbered step S: lvl_SS_c/_i.png, the whole model so far with that step in colour.
// ONLY=a-b renders sub-steps a..b only; ONLY=levels renders just the step overviews and the cover.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [threeJs, modelPath, subsPath, out] = process.argv.slice(2, 6);
const W = +(process.argv[6] || 1800), H = +(process.argv[7] || 1252);
fs.mkdirSync(out, { recursive: true });

function setup({ model, W, H }) {
  const mk = aa => { const c = document.createElement('canvas'); c.width = W; c.height = H; document.body.appendChild(c);
    const r = new THREE.WebGLRenderer({ canvas: c, antialias: aa, alpha: true, preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.setSize(W, H, false); r.setClearColor(0x000000, 0); return r; };
  const rc = mk(true), ri = mk(false);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x555a55, 0.95));
  const sun = new THREE.DirectionalLight(0xffffff, 0.7); scene.add(sun);
  const root = new THREE.Group(); root.rotation.x = Math.PI; scene.add(root);
  const lam = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
  const basic = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
  const b64 = s => { const bin = atob(s), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new Int16Array(u.buffer); };
  const FADE = new THREE.Color(0xc9d0e0);
  const byPart = {};
  model.inst.forEach((it, gi) => (byPart[it[0]] ||= []).push([gi, it]));
  const M = [], slot = [], col = new THREE.Color();
  for (const [part, list] of Object.entries(byPart)) {
    const raw = b64(model.parts[part]); const pos = new Float32Array(raw.length);
    for (let i = 0; i < raw.length; i++) pos[i] = raw[i] / 4;
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.computeVertexNormals();
    const mesh = new THREE.InstancedMesh(geo, lam, list.length); mesh.frustumCulled = false;
    const cA = new Float32Array(list.length * 3), fA = new Float32Array(list.length * 3), iA = new Float32Array(list.length * 3), mats = [];
    list.forEach(([gi, it], k) => {
      const v = it.slice(3), m = new THREE.Matrix4();
      m.set(v[3], v[4], v[5], v[0], v[6], v[7], v[8], v[1], v[9], v[10], v[11], v[2], 0, 0, 0, 1); mats.push(m);
      col.set(model.colours[it[1]] || '#888888'); cA.set([col.r, col.g, col.b], k * 3);
      col.lerp(FADE, 0.8); fA.set([col.r, col.g, col.b], k * 3);
      const id = gi + 1; iA.set([(id & 255) / 255, ((id >> 8) & 255) / 255, 0], k * 3);
      slot[gi] = [M.length, k];
    });
    mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(list.length * 3), 3);
    M.push({ mesh, cA, fA, iA, mats }); root.add(mesh);
  }
  const zero = new THREE.Matrix4().makeScale(0, 0, 0);
  const shown = new Set(); let cur = new Set();
  const setVis = (gi, on) => { const [mn, k] = slot[gi]; M[mn].mesh.setMatrixAt(k, on ? M[mn].mats[k] : zero); M[mn].mesh.instanceMatrix.needsUpdate = true; };
  window.hideAll = () => { M.forEach(o => { for (let k = 0; k < o.mats.length; k++) o.mesh.setMatrixAt(k, zero); o.mesh.instanceMatrix.needsUpdate = true; }); shown.clear(); };
  window.add = idx => { for (const gi of idx) { setVis(gi, true); shown.add(gi); } };
  window.setCurrent = idx => { cur = new Set(idx); };
  const cam = new THREE.PerspectiveCamera(24, W / H, 5, 40000);
  const fill = (which) => {          // which: 'c' colour (faded + current), 'i' ids
    M.forEach(o => { const a = o.mesh.instanceColor.array; a.set(which === 'i' ? o.iA : o.fA); o.mesh.material = which === 'i' ? basic : lam; });
    if (which === 'c') for (const gi of cur) { const [mn, k] = slot[gi]; const o = M[mn]; o.mesh.instanceColor.array.set(o.cA.subarray(k * 3, k * 3 + 3), k * 3); }
    M.forEach(o => o.mesh.instanceColor.needsUpdate = true);
  };
  window.shot = (box, lat, lon, full) => {
    const lo = box[0], hi = box[1];                                    // LDraw -> three.js: (x, -y, -z)
    const c = new THREE.Vector3((lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -(lo[2] + hi[2]) / 2);
    const r = 0.5 * Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
    const a = lat * Math.PI / 180, b = lon * Math.PI / 180;
    const vf = cam.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * cam.aspect);
    const d = r / Math.sin(Math.min(vf, hf) / 2) * 1.0;
    cam.position.set(c.x + d * Math.cos(a) * Math.sin(b), c.y + d * Math.sin(a), c.z + d * Math.cos(a) * Math.cos(b));
    cam.near = Math.max(5, d - r * 1.5); cam.far = d + r * 1.5; cam.updateProjectionMatrix();
    cam.lookAt(c); cam.updateMatrixWorld();
    sun.position.set(cam.position.x - d * .4, cam.position.y + d * .9, cam.position.z + d * .3);
    if (full) { M.forEach(o => { o.mesh.instanceColor.array.set(o.cA); o.mesh.material = lam; o.mesh.instanceColor.needsUpdate = true; }); }
    else fill('c');
    rc.render(scene, cam); const cU = rc.domElement.toDataURL('image/png');
    fill('i'); ri.render(scene, cam); const iU = ri.domElement.toDataURL('image/png');
    let nU = null;
    if (!full && cur.size) {                     // only this sub-step's pieces, unoccluded
      for (const gi of shown) if (!cur.has(gi)) setVis(gi, false);
      ri.render(scene, cam); nU = ri.domElement.toDataURL('image/png');
      for (const gi of shown) if (!cur.has(gi)) setVis(gi, true);
    }
    return [cU, iU, nU];
  };
  window.hideAll();
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 400, height: 300 } });
  page.on('pageerror', e => console.log('page error:', e.message));
  await page.setContent('<html><body style="margin:0"></body></html>');
  await page.addScriptTag({ path: threeJs });
  const model = JSON.parse(fs.readFileSync(modelPath, 'utf8'));
  const D = JSON.parse(fs.readFileSync(subsPath, 'utf8'));
  const subs = D.steps.flatMap(s => s.subs);
  await page.evaluate(`(${setup.toString()})(${JSON.stringify({ model, W, H })})`);
  const save = (fn, url) => url && fs.writeFileSync(path.join(out, fn), Buffer.from(url.split(',')[1], 'base64'));
  const only = process.env.ONLY || '';
  const lo = [0, 1, 2].map(a => Math.min(...model.inst.map(i => i[3 + a]))), hi = [0, 1, 2].map(a => Math.max(...model.inst.map(i => i[3 + a])));
  const whole = [lo.map(v => v - 40), hi.map(v => v + 40)];

  if (!only || only === 'levels') {
    let built = [];
    for (const s of D.steps) {
      const idx = s.subs.flatMap(x => x.idx); built = built.concat(idx);
      await page.evaluate(i => { window.hideAll(); window.add(i); }, built);
      await page.evaluate(i => window.setCurrent(i), idx);
      const [c, i] = await page.evaluate(([b]) => window.shot(b, 26, -35, false), [whole]);
      const n = String(s.n).padStart(2, '0'); save(`lvl_${n}_c.png`, c); save(`lvl_${n}_i.png`, i);
    }
    await page.evaluate(() => window.setCurrent([]));
    const [c, i] = await page.evaluate(([b]) => window.shot(b, 16, -28, true), [whole]);
    save('cover_c.png', c); save('cover_i.png', i); console.log('levels done');
    await page.evaluate(() => window.hideAll());
  }
  if (only !== 'levels') {
    let [a, b] = only.includes('-') ? only.split('-').map(Number) : [1, subs.length];
    b = Math.min(b, subs.length);
    await page.evaluate(i => window.add(i), subs.slice(0, a - 1).flatMap(s => s.idx));
    for (let k = a; k <= b; k++) {
      const s = subs[k - 1];
      await page.evaluate(i => { window.add(i); window.setCurrent(i); }, s.idx);
      const [c, i, nn] = await page.evaluate(([bx, la, lo2]) => window.shot(bx, la, lo2, false), [s.box, s.lat, s.lon]);
      const n = String(k).padStart(3, '0');
      save(`sub_${n}_c.png`, c); save(`sub_${n}_i.png`, i); save(`sub_${n}_n.png`, nn);
      if (k % 10 === 0 || k === b) console.log('sub', k);
    }
  }
  await browser.close();
})();
