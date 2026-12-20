// WebGL step renderer (headless Chromium + three.js r128).
//   node glrender.js THREE_MIN_JS model.json steps.json outdir [W H]
// Writes, for each booklet step, step_NNN_c.png (colour, transparent background) and
// step_NNN_i.png (part ids: id+1 = R + 256*G, no antialiasing), plus view_*_c/_i.png hero views.
// ONLY=views renders just the views; ONLY=a-b renders steps a..b (1-based) only.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [threeJs, modelPath, stepsPath, out] = process.argv.slice(2, 6);
const W = +(process.argv[6] || 1600), H = +(process.argv[7] || 1000);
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
  const byPart = {};
  model.inst.forEach((it, gi) => (byPart[it[0]] ||= []).push([gi, it]));
  const M = [], slot = [], col = new THREE.Color();
  for (const [part, list] of Object.entries(byPart)) {
    const raw = b64(model.parts[part]); const pos = new Float32Array(raw.length);
    for (let i = 0; i < raw.length; i++) pos[i] = raw[i] / 4;
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.computeVertexNormals();
    const mesh = new THREE.InstancedMesh(geo, lam, list.length); mesh.frustumCulled = false;
    const cA = new Float32Array(list.length * 3), iA = new Float32Array(list.length * 3), mats = [];
    list.forEach(([gi, it], k) => {
      const v = it.slice(3), m = new THREE.Matrix4();
      m.set(v[3], v[4], v[5], v[0], v[6], v[7], v[8], v[1], v[9], v[10], v[11], v[2], 0, 0, 0, 1); mats.push(m);
      col.set(model.colours[it[1]] || '#888888'); cA.set([col.r, col.g, col.b], k * 3);
      const id = gi + 1; iA.set([(id & 255) / 255, ((id >> 8) & 255) / 255, 0], k * 3);
      slot[gi] = [M.length, k];
    });
    mesh.instanceColor = new THREE.InstancedBufferAttribute(cA.slice(), 3);
    M.push({ mesh, cA, iA, mats }); root.add(mesh);
  }
  const zero = new THREE.Matrix4().makeScale(0, 0, 0);
  window.hideAll = () => M.forEach(o => { for (let k = 0; k < o.mats.length; k++) o.mesh.setMatrixAt(k, zero); o.mesh.instanceMatrix.needsUpdate = true; });
  window.show = idx => { const t = new Set(); for (const gi of idx) { const [mn, k] = slot[gi]; M[mn].mesh.setMatrixAt(k, M[mn].mats[k]); t.add(mn); }
    t.forEach(mn => M[mn].mesh.instanceMatrix.needsUpdate = true); };
  const cam = new THREE.PerspectiveCamera(24, W / H, 5, 40000);
  window.shot = (box, lat, lon) => {
    const lo = box[0], hi = box[1];                                    // LDraw -> three.js: (x, -y, -z)
    const c = new THREE.Vector3((lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -(lo[2] + hi[2]) / 2);
    const r = 0.5 * Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
    const a = lat * Math.PI / 180, b = lon * Math.PI / 180;
    const vf = cam.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * cam.aspect);
    const d = r / Math.sin(Math.min(vf, hf) / 2) * 1.02;
    cam.position.set(c.x + d * Math.cos(a) * Math.sin(b), c.y + d * Math.sin(a), c.z + d * Math.cos(a) * Math.cos(b));
    cam.near = Math.max(5, d - r * 1.5); cam.far = d + r * 1.5; cam.updateProjectionMatrix();
    cam.lookAt(c); cam.updateMatrixWorld();
    sun.position.set(cam.position.x - d * .4, cam.position.y + d * .9, cam.position.z + d * .3);
    M.forEach(o => { o.mesh.material = lam; o.mesh.instanceColor.array.set(o.cA); o.mesh.instanceColor.needsUpdate = true; });
    rc.render(scene, cam); const cU = rc.domElement.toDataURL('image/png');
    M.forEach(o => { o.mesh.material = basic; o.mesh.instanceColor.array.set(o.iA); o.mesh.instanceColor.needsUpdate = true; });
    ri.render(scene, cam); const iU = ri.domElement.toDataURL('image/png');
    return [cU, iU];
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
  const steps = JSON.parse(fs.readFileSync(stepsPath, 'utf8'));
  await page.evaluate(`(${setup.toString()})(${JSON.stringify({ model, W, H })})`);
  const save = (fn, url) => fs.writeFileSync(path.join(out, fn), Buffer.from(url.split(',')[1], 'base64'));
  const only = process.env.ONLY || '';

  if (!only || only === 'views') {
    const all = model.inst.map((_, i) => i);
    await page.evaluate(idx => window.show(idx), all);
    const lo = [0, 1, 2].map(a => Math.min(...model.inst.map(i => i[3 + a]))), hi = [0, 1, 2].map(a => Math.max(...model.inst.map(i => i[3 + a])));
    for (const [name, lat, lon] of [['01-high-3quarter', 30, -35], ['02-opposite-3quarter', 18, 145], ['03-front-3quarter', 12, -20], ['04-side-3quarter', 14, 70], ['cover', 16, -28]]) {
      const [c, i] = await page.evaluate(([b, la, lo2]) => window.shot(b, la, lo2), [[lo, hi], lat, lon]);
      save(`view_${name}_c.png`, c); save(`view_${name}_i.png`, i); console.log('view', name);
    }
    await page.evaluate(() => window.hideAll());
  }
  if (only !== 'views') {
    let [a, b] = only.includes('-') ? only.split('-').map(Number) : [1, steps.length];
    const before = steps.slice(0, a - 1).flatMap(s => s.idx);
    await page.evaluate(idx => window.show(idx), before);
    for (let k = a; k <= b; k++) {
      const s = steps[k - 1];
      await page.evaluate(idx => window.show(idx), s.idx);
      const [c, i] = await page.evaluate(([bx, la, lo2]) => window.shot(bx, la, lo2), [s.box, s.lat, s.lon]);
      const n = String(k).padStart(3, '0');
      save(`step_${n}_c.png`, c); save(`step_${n}_i.png`, i);
      if (k % 10 === 0 || k === b) console.log('step', k);
    }
  }
  await browser.close();
})();
