// 3D step viewer for the Alien Tree instructions (the Mountain Base set-up).
// Opens a full-screen, touch-rotatable view of the build at any sub-step,
// with earlier steps faded, the current step in colour and the active piece glowing.
// Geometry comes from model.json (viewer/pack_viewer.py): per-part triangles + one row per piece.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const ov = document.getElementById('v3d');
const cv = document.getElementById('v3d-canvas');
const lbl = document.getElementById('v3d-label');
const msg = document.getElementById('v3d-msg');
const steps = [...document.querySelectorAll('article.step')];
const stepIdx = steps.map(a => a.dataset.i.split(',').map(Number));

let renderer, scene, cam, controls, cur = null, raf = 0, t0 = performance.now();
let pieces = null, loading = null, stepOf = null, glow = [];
const FADE = new THREE.Color(0xc9d0e0);
const TRANS = new Set(['33', '34', '35', '36', '41', '42', '43', '46', '47']);

function init() {
  if (renderer) return;
  renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.8;
  scene = new THREE.Scene(); scene.background = new THREE.Color(0xe9e4d8);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(-600, 1400, 900); scene.add(sun);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x887766, 0.9));
  cam = new THREE.PerspectiveCamera(32, 1, 5, 20000);
  controls = new OrbitControls(cam, cv);
  controls.enableDamping = true; controls.dampingFactor = 0.12;
  controls.maxPolarAngle = Math.PI * 0.92; controls.minDistance = 60; controls.maxDistance = 6000;
  window.addEventListener('resize', size);
}
function size() {
  const w = cv.clientWidth, h = cv.clientHeight;
  renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
}
function b64i16(s) { const bin = atob(s), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new Int16Array(u.buffer); }
function loadModel() {
  if (pieces) return Promise.resolve();
  if (loading) return loading;
  loading = fetch('model.json').then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(M => {
    const geo = {}, orig = {}, fade = {};
    const mat = c => orig[c] || (orig[c] = new THREE.MeshStandardMaterial({ color: M.colours[c] || '#888888', roughness: 0.45, metalness: 0,
      side: THREE.DoubleSide, flatShading: true, transparent: TRANS.has(c), opacity: TRANS.has(c) ? 0.7 : 1 }));
    const fmat = c => fade[c] || (fade[c] = (() => { const m = mat(c).clone(); m.color = m.color.clone().lerp(FADE, 0.8); return m; })());
    const root = new THREE.Group(); root.rotation.x = Math.PI;          // LDraw -Y up -> three.js +Y up
    let ymax = -1e9;
    pieces = M.inst.map(it => {
      const [part, col] = it; const v = it.slice(3);
      if (!geo[part]) {
        const raw = b64i16(M.parts[part]), pos = new Float32Array(raw.length);
        for (let i = 0; i < raw.length; i++) pos[i] = raw[i] / 4;
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.computeVertexNormals(); geo[part] = g;
      }
      const c = String(col), o = new THREE.Mesh(geo[part], mat(c));
      o.matrixAutoUpdate = false;
      o.matrix.set(v[3], v[4], v[5], v[0], v[6], v[7], v[8], v[1], v[9], v[10], v[11], v[2], 0, 0, 0, 1);
      o.userData = { orig: mat(c), fade: fmat(c) }; o.visible = false; root.add(o);
      ymax = Math.max(ymax, v[1]);
      return o;
    });
    scene.add(root);
    const table = new THREE.Mesh(new THREE.CircleGeometry(2400, 48), new THREE.MeshStandardMaterial({ color: 0xd6c7a9, roughness: 0.95 }));
    table.rotation.x = -Math.PI / 2; table.position.y = -ymax - 30; scene.add(table);
    stepOf = new Int32Array(pieces.length).fill(1 << 30);
    stepIdx.forEach((idx, s) => idx.forEach(gi => { stepOf[gi] = s; }));
  });
  return loading;
}
function apply() {
  const i = cur.i, art = steps[i], idx = stepIdx[i];
  const rows = [...art.querySelectorAll('.ticks li')];
  let active = rows.findIndex(li => !li.querySelector('input').checked);
  if (cur.pick != null) active = cur.pick;
  glow.forEach(m => m.dispose()); glow = [];
  pieces.forEach((o, gi) => {
    const s = stepOf[gi];
    o.visible = s <= i;
    if (s < i) o.material = o.userData.fade;
    else if (s === i) o.material = o.userData.orig;
  });
  if (active >= 0 && idx[active] != null) {
    const o = pieces[idx[active]];
    const m = o.userData.orig.clone();
    m.color = m.color.clone().lerp(new THREE.Color(0xffd400), 0.55); m.emissive = new THREE.Color(0xffb000); m.emissiveIntensity = 0.5;
    m.transparent = false; m.opacity = 1; o.material = m; glow.push(m);
  }
  const lab = art.querySelector('.snum').textContent;
  const r = rows[active];
  lbl.textContent = `${lab} · ` + (r ? `${r.querySelector('.pn').firstChild.textContent.trim()} ${r.querySelector('.pid').textContent} – ${r.querySelector('.wh').textContent}` : 'all ticked');
  document.getElementById('v3d-prev').disabled = i <= 0;
  document.getElementById('v3d-next').disabled = i >= steps.length - 1;
}
function aim(reset) {
  const art = steps[cur.i];
  const t = JSON.parse(art.dataset.t), [lon, lat] = JSON.parse(art.dataset.v), r = +art.dataset.r;
  const tgt = new THREE.Vector3(t[0], t[1], t[2]);
  if (reset || !cur.aimed) {
    const a = lat * Math.PI / 180, b = lon * Math.PI / 180, d = Math.max(350, r * 2.3) / Math.sqrt(Math.min(1, cam.aspect));
    cam.position.set(tgt.x + d * Math.cos(a) * Math.sin(b), tgt.y + d * Math.sin(a), tgt.z + d * Math.cos(a) * Math.cos(b));
    controls.target.copy(tgt); cur.aimed = true;
  } else {
    const off = cam.position.clone().sub(controls.target);
    controls.target.copy(tgt); cam.position.copy(tgt).add(off);
  }
  controls.update();
}
function loop() {
  raf = requestAnimationFrame(loop);
  const p = 0.45 + 0.4 * Math.sin((performance.now() - t0) / 220);
  glow.forEach(m => m.emissiveIntensity = p);
  controls.update(); renderer.render(scene, cam);
}
async function open(i) {
  init(); ov.hidden = false; document.documentElement.style.overflow = 'hidden'; size();
  cur = { i, pick: null, aimed: false };
  msg.hidden = false; msg.textContent = 'Loading 3D model…';
  try { await loadModel(); } catch (e) { msg.textContent = 'The 3D model could not load here. The pictures still work.'; return; }
  msg.hidden = true; apply(); aim(true);
  cancelAnimationFrame(raf); loop();
}
function go(d) {
  const i = cur.i + d;
  if (i < 0 || i >= steps.length) return;
  const sameView = steps[i].dataset.v === steps[cur.i].dataset.v;
  cur = { i, pick: null, aimed: sameView };
  apply(); aim(!sameView);
  steps[i].scrollIntoView({ block: 'start' });
}
function close() {
  ov.hidden = true; document.documentElement.style.overflow = ''; cancelAnimationFrame(raf);
  if (cur) steps[cur.i].scrollIntoView({ block: 'start' });
}
document.getElementById('v3d-close').addEventListener('click', close);
document.getElementById('v3d-prev').addEventListener('click', () => go(-1));
document.getElementById('v3d-next').addEventListener('click', () => go(1));
document.getElementById('v3d-reset').addEventListener('click', () => aim(true));
document.addEventListener('keydown', e => { if (ov.hidden) return; if (e.key === 'Escape') close(); if (e.key === 'ArrowRight') go(1); if (e.key === 'ArrowLeft') go(-1); });
steps.forEach((art, i) => {
  art.querySelector('.b3d').addEventListener('click', () => open(i));
  art.querySelectorAll('.ticks li').forEach((li, k) => {
    li.querySelector('input').addEventListener('change', () => { if (cur && !ov.hidden && cur.i === i) { cur.pick = null; apply(); } });
    li.querySelector('.eye').addEventListener('click', () => { if (cur && !ov.hidden && cur.i === i) { cur.pick = k; apply(); } });
  });
});
// Tick piece: ticks the glowing piece, then moves to the next one (or the next sub-step when all are ticked)
document.getElementById('v3d-tick').addEventListener('click', () => {
  const rows = [...steps[cur.i].querySelectorAll('.ticks li')];
  const k = cur.pick != null ? cur.pick : rows.findIndex(li => !li.querySelector('input').checked);
  if (k < 0) { go(1); return; }
  const cb = rows[k].querySelector('input'); cb.checked = true; cb.dispatchEvent(new Event('change'));
  cur.pick = null; apply();
});
