import * as THREE from 'three';

// =====================================================================
// Mahasona: first-person night game
// =====================================================================

const $ = id => document.getElementById(id);
const isTouch = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
const rand = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ARENA_R = 38;            // playable radius in metres

// ---------- Renderer, scene, camera ----------
const renderer = new THREE.WebGLRenderer({ antialias: !isTouch, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, isTouch ? 1.25 : 1.75));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = !isTouch;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.prepend(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.05, 400);
camera.rotation.order = 'YXZ';
scene.add(camera);

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// ---------- Lights that stay for every level ----------
const moon = new THREE.DirectionalLight(0x8aa0d8, 0.35);
moon.position.set(-30, 50, -20);
scene.add(moon);
const hemi = new THREE.HemisphereLight(0x3a4870, 0x0c0a08, 0.35);
scene.add(hemi);

// Torch: a spot light held by the player
const torch = new THREE.SpotLight(0xffe6b0, 60, 34, 0.42, 0.45, 1.4);
torch.position.set(-0.3, -0.25, -0.4);
torch.castShadow = !isTouch;
torch.shadow.mapSize.set(512, 512);
torch.shadow.camera.near = 0.3;
camera.add(torch);
const torchTarget = new THREE.Object3D();
torchTarget.position.set(0, -0.6, -8);
camera.add(torchTarget);
torch.target = torchTarget;

// ---------- Shared helpers ----------
function mat(color, opts = {}) { return new THREE.MeshStandardMaterial({ color, roughness: 0.9, ...opts }); }
function mesh(geo, material, x = 0, y = 0, z = 0, shadow = true) {
  const m = new THREE.Mesh(geo, material);
  m.position.set(x, y, z);
  m.castShadow = shadow; m.receiveShadow = true;
  return m;
}
function noiseTexture(base, spots, size = 256, rep = 30) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const g = c.getContext('2d');
  g.fillStyle = base; g.fillRect(0, 0, size, size);
  for (let i = 0; i < size * 6; i++) {
    g.fillStyle = spots[Math.floor(Math.random() * spots.length)];
    g.globalAlpha = Math.random() * 0.5;
    const s = Math.random() * 4 + 1;
    g.fillRect(Math.random() * size, Math.random() * size, s, s);
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// =====================================================================
// LEVELS
// =====================================================================
let level = new THREE.Group();   // everything that belongs to the current level
let obstacles = [];               // {x, z, r} circles for collision
let flickerLights = [];           // small lights that flicker (lamps, windows)
let mistSprites = [];

function clearLevel() {
  scene.remove(level);
  level.traverse(o => { if (o.geometry) o.geometry.dispose(); });
  level = new THREE.Group();
  scene.add(level);
  obstacles = []; flickerLights = []; mistSprites = [];
  scene.background = new THREE.Color(0x05070d);
}

function ground(base, spots, rep = 30) {
  const g = mesh(new THREE.CircleGeometry(ARENA_R + 40, 48), mat(0xffffff, { map: noiseTexture(base, spots, 256, rep) }), 0, 0, 0, false);
  g.rotation.x = -Math.PI / 2;
  level.add(g);
}

function addStars() {
  const n = 600, pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const t = Math.random() * Math.PI * 2, p = Math.random() * 1.3;
    pos[i * 3] = Math.cos(t) * Math.cos(p) * 300;
    pos[i * 3 + 1] = Math.sin(p) * 300 + 10;
    pos[i * 3 + 2] = Math.sin(t) * Math.cos(p) * 300;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  level.add(new THREE.Points(geo, new THREE.PointsMaterial({ color: 0xc8d4ff, size: 1.2, sizeAttenuation: false, fog: false })));
  const moonBall = new THREE.Mesh(new THREE.SphereGeometry(8, 20, 20), new THREE.MeshBasicMaterial({ color: 0xf2ecd0, fog: false }));
  moonBall.position.set(-120, 160, -200);
  level.add(moonBall);
}

function addMist(count, color = 0x9aa6b8, opacity = 0.18) {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
  const tex = new THREE.CanvasTexture(c);
  for (let i = 0; i < count; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color, transparent: true, opacity, depthWrite: false }));
    const a = Math.random() * Math.PI * 2, d = Math.random() * ARENA_R;
    s.position.set(Math.cos(a) * d, rand(0.4, 1.4), Math.sin(a) * d);
    s.scale.set(rand(6, 12), rand(2, 3.5), 1);
    s.userData.v = rand(0.2, 0.6);
    level.add(s); mistSprites.push(s);
  }
}

// ---------- Props ----------
const M = {
  trunk: mat(0x5a4632), palmTrunk: mat(0x6e5a42), leaf: mat(0x1f3a1c, { side: THREE.DoubleSide }),
  darkLeaf: mat(0x142812, { side: THREE.DoubleSide }), wall: mat(0xb8a888), roof: mat(0x7a3b26),
  wood: mat(0x4a3423), stone: mat(0x6b6a66), darkStone: mat(0x4a4a48), rock: mat(0x55524c),
  glow: new THREE.MeshBasicMaterial({ color: 0xffa040 }), deadWood: mat(0x3a332c),
};

function palm(x, z, h = rand(6, 9)) {
  const g = new THREE.Group();
  const lean = rand(-0.25, 0.25), lean2 = rand(-0.25, 0.25);
  const segs = 6;
  let top = new THREE.Vector3();
  for (let i = 0; i < segs; i++) {
    const s = mesh(new THREE.CylinderGeometry(0.17, 0.22, h / segs + 0.05, 7), M.palmTrunk);
    const t = (i + 0.5) / segs;
    s.position.set(lean * t * t * h * 0.5, t * h, lean2 * t * t * h * 0.5);
    s.rotation.set(lean2 * t * 0.6, 0, -lean * t * 0.6);
    g.add(s);
  }
  top.set(lean * h * 0.5, h, lean2 * h * 0.5);
  for (let i = 0; i < 9; i++) {
    const leaf = mesh(new THREE.PlaneGeometry(0.9, 4.2), M.leaf);
    leaf.geometry.translate(0, 2.1, 0);
    leaf.position.copy(top);
    leaf.rotation.set(0, (i / 9) * Math.PI * 2, 0);
    leaf.rotateX(rand(1.0, 1.5));
    g.add(leaf);
  }
  for (let i = 0; i < 4; i++) g.add(mesh(new THREE.SphereGeometry(0.2, 8, 8), M.trunk, top.x + rand(-0.3, 0.3), h - 0.3, top.z + rand(-0.3, 0.3)));
  g.position.set(x, 0, z);
  level.add(g); obstacles.push({ x, z, r: 0.45 });
}

function jungleTree(x, z) {
  const h = rand(5, 11), g = new THREE.Group();
  g.add(mesh(new THREE.CylinderGeometry(0.25, 0.45, h, 7), M.trunk, 0, h / 2, 0));
  const leafMat = Math.random() < 0.5 ? M.leaf : M.darkLeaf;
  for (let i = 0; i < 3; i++) {
    g.add(mesh(new THREE.IcosahedronGeometry(rand(1.8, 3), 0), leafMat, rand(-1, 1), h - i * 1.2 + rand(0, 1), rand(-1, 1)));
  }
  g.position.set(x, 0, z); g.rotation.y = Math.random() * 6;
  level.add(g); obstacles.push({ x, z, r: 0.6 });
}

function bush(x, z) {
  const g = new THREE.Group();
  for (let i = 0; i < 3; i++) g.add(mesh(new THREE.IcosahedronGeometry(rand(0.5, 0.9), 0), M.darkLeaf, rand(-0.5, 0.5), 0.5, rand(-0.5, 0.5)));
  g.position.set(x, 0, z); level.add(g);
}

function deadTree(x, z) {
  const g = new THREE.Group(), h = rand(4, 7);
  g.add(mesh(new THREE.CylinderGeometry(0.15, 0.35, h, 6), M.deadWood, 0, h / 2, 0));
  for (let i = 0; i < 5; i++) {
    const b = mesh(new THREE.CylinderGeometry(0.04, 0.1, rand(1.5, 3), 5), M.deadWood);
    b.geometry.translate(0, 1, 0);
    b.position.y = rand(h * 0.5, h);
    b.rotation.set(rand(0.6, 1.2), Math.random() * 6, 0, 'YXZ');
    g.add(b);
  }
  g.position.set(x, 0, z); level.add(g); obstacles.push({ x, z, r: 0.4 });
}

function rock(x, z, s = rand(0.4, 1.2)) {
  const r = mesh(new THREE.DodecahedronGeometry(s, 0), M.rock, x, s * 0.4, z);
  r.rotation.set(Math.random() * 3, Math.random() * 3, 0);
  level.add(r); obstacles.push({ x, z, r: s * 0.8 });
}

function lamp(x, y, z, color = 0xff9a40, power = 6) {
  const l = new THREE.PointLight(color, power, 12, 1.6);
  l.position.set(x, y, z); level.add(l);
  flickerLights.push({ l, base: power });
}

function house(x, z) {
  const g = new THREE.Group();
  g.add(mesh(new THREE.BoxGeometry(8, 3, 6), M.wall, 0, 1.5, 0));
  const roof = mesh(new THREE.ConeGeometry(6.3, 2.4, 4), M.roof, 0, 4.2, 0);
  roof.rotation.y = Math.PI / 4; roof.scale.set(1.15, 1, 0.85);
  g.add(roof);
  g.add(mesh(new THREE.BoxGeometry(1.2, 2.1, 0.1), M.wood, 0, 1.05, 3.02));
  for (const wx of [-2.6, 2.6]) g.add(mesh(new THREE.BoxGeometry(1.1, 0.9, 0.08), M.glow, wx, 1.8, 3.02, false));
  // veranda posts and step
  for (const px of [-3.8, 3.8]) g.add(mesh(new THREE.CylinderGeometry(0.12, 0.12, 3), M.wood, px, 1.5, 4));
  g.add(mesh(new THREE.BoxGeometry(8.4, 0.3, 1.6), M.stone, 0, 0.15, 3.8));
  g.position.set(x, 0, z);
  level.add(g);
  lamp(x - 2.6, 1.8, z + 3.8, 0xff9040, 5);
  lamp(x + 2.6, 1.8, z + 3.8, 0xff9040, 5);
  for (let i = -3.5; i <= 3.5; i += 1.75) obstacles.push({ x: x + i, z: z - 2, r: 1.6 }, { x: x + i, z: z + 2, r: 1.6 });
}

function well(x, z) {
  const ring = mesh(new THREE.CylinderGeometry(1, 1, 0.9, 16, 1, true), M.stone, x, 0.45, z);
  ring.material = M.stone.clone(); ring.material.side = THREE.DoubleSide;
  level.add(ring);
  for (const s of [-1, 1]) level.add(mesh(new THREE.BoxGeometry(0.12, 2.2, 0.12), M.wood, x + s * 0.9, 1.1, z));
  level.add(mesh(new THREE.CylinderGeometry(0.06, 0.06, 2, 6), M.wood, x, 2.1, z)).children;
  level.children[level.children.length - 1].rotation.z = Math.PI / 2;
  obstacles.push({ x, z, r: 1.1 });
}

function fenceRing(r, gapAngle = 0.4) {
  const n = Math.floor(r * 2 * Math.PI / 2.2);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    if (Math.abs(Math.atan2(Math.sin(a - Math.PI / 2), Math.cos(a - Math.PI / 2))) < gapAngle) continue;
    level.add(mesh(new THREE.BoxGeometry(0.12, 1.3, 0.12), M.wood, Math.cos(a) * r, 0.65, Math.sin(a) * r));
    const rail = mesh(new THREE.BoxGeometry(2.25, 0.08, 0.06), M.wood, Math.cos(a + Math.PI / n) * r, 0.9, Math.sin(a + Math.PI / n) * r);
    rail.rotation.y = -a - Math.PI / 2 - Math.PI / n;
    level.add(rail);
  }
}

function tomb(x, z) {
  const g = new THREE.Group(), kind = Math.random();
  if (kind < 0.5) {
    g.add(mesh(new THREE.BoxGeometry(0.8, 1, 0.2), M.stone, 0, 0.5, 0));
    const top = mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.2, 12, 1, false, 0, Math.PI), M.stone, 0, 1, 0);
    top.rotation.set(Math.PI / 2, Math.PI / 2, 0); top.rotation.order = 'YXZ'; top.rotation.set(-Math.PI / 2, 0, Math.PI / 2);
    g.add(top);
  } else if (kind < 0.8) {
    g.add(mesh(new THREE.BoxGeometry(0.15, 1.5, 0.15), M.darkStone, 0, 0.75, 0));
    g.add(mesh(new THREE.BoxGeometry(0.8, 0.15, 0.15), M.darkStone, 0, 1.1, 0));
  } else {
    g.add(mesh(new THREE.BoxGeometry(1.2, 0.5, 2.2), M.darkStone, 0, 0.25, 0));
  }
  g.add(mesh(new THREE.BoxGeometry(1, 0.1, 2), mat(0x2a2620), 0, 0.05, 0.9, false));
  g.position.set(x, 0, z);
  g.rotation.set(rand(-0.08, 0.08), rand(-0.3, 0.3), rand(-0.1, 0.1));
  level.add(g); obstacles.push({ x, z, r: 0.6 });
}

function scatter(fn, count, minR, maxR, avoid = []) {
  let placed = 0, tries = 0;
  while (placed < count && tries < count * 20) {
    tries++;
    const a = Math.random() * Math.PI * 2, d = rand(minR, maxR);
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    if (avoid.some(f => f(x, z))) continue;
    if (obstacles.some(o => Math.hypot(o.x - x, o.z - z) < o.r + 1.4)) continue;
    fn(x, z); placed++;
  }
}

// ---------- Level builders ----------
function buildYard() {
  scene.fog = new THREE.FogExp2(0x0a0e18, 0.045);
  ground('#3a3a24', ['#4a4a2c', '#2a2c1a', '#5a4a32', '#33361f']);
  addStars();
  house(0, -14);
  well(9, -4);
  fenceRing(26);
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * Math.PI * 2 + rand(-0.1, 0.1);
    palm(Math.cos(a) * rand(28, 36), Math.sin(a) * rand(28, 36));
  }
  scatter(palm, 6, 8, 22, [(x, z) => Math.abs(x) < 6 && z < -8]);
  scatter(bush, 30, 6, 25);
  scatter(rock, 6, 6, 24);
  // clothes line
  level.add(mesh(new THREE.BoxGeometry(0.1, 2, 0.1), M.wood, -8, 1, 2));
  level.add(mesh(new THREE.BoxGeometry(0.1, 2, 0.1), M.wood, -14, 1, 2));
  const cloth = mesh(new THREE.PlaneGeometry(1.2, 1), mat(0xd8d0c0, { side: THREE.DoubleSide }), -11, 1.4, 2);
  level.add(cloth);
  addMist(10, 0x8090a8, 0.12);
}

function buildGraveyard() {
  scene.fog = new THREE.FogExp2(0x0c1012, 0.06);
  ground('#262a20', ['#1c2018', '#33382a', '#2a2418']);
  addStars();
  for (let row = -4; row <= 4; row++) for (let col = -5; col <= 5; col++) {
    if (Math.random() < 0.3 || (Math.abs(row) < 1 && Math.abs(col) < 2)) continue;
    tomb(col * 3.2 + rand(-0.5, 0.5), row * 3.6 + rand(-0.5, 0.5));
  }
  scatter(deadTree, 14, 18, 34);
  scatter(rock, 8, 10, 34);
  // a small shrine with oil lamps
  level.add(mesh(new THREE.BoxGeometry(2, 1.2, 1.4), M.stone, 0, 0.6, -24));
  level.add(mesh(new THREE.ConeGeometry(1.4, 1.4, 4), M.darkStone, 0, 1.9, -24));
  obstacles.push({ x: 0, z: -24, r: 1.4 });
  lamp(-0.6, 1.4, -23.2, 0xff8030, 4); lamp(0.6, 1.4, -23.2, 0xff8030, 4);
  addMist(26, 0xa0aab0, 0.2);
}

function buildJungle() {
  scene.fog = new THREE.FogExp2(0x070c08, 0.07);
  ground('#2a2418', ['#3a2e1c', '#1e2a14', '#4a3a24', '#222814']);
  // a winding dirt path along the z axis
  const path = mesh(new THREE.PlaneGeometry(4, ARENA_R * 2 + 20, 1, 40), mat(0xffffff, { map: noiseTexture('#5a4a34', ['#6a5a40', '#4a3a28'], 128, 4) }), 0, 0.02, 0, false);
  path.rotation.x = -Math.PI / 2;
  const p = path.geometry.attributes.position;
  for (let i = 0; i < p.count; i++) p.setX(i, p.getX(i) + Math.sin(p.getY(i) * 0.12) * 4);
  level.add(path);
  const onPath = (x, z) => Math.abs(x - Math.sin(-z * 0.12) * 4) < 4.5;
  scatter(jungleTree, 110, 3, ARENA_R + 8, [onPath]);
  scatter(bush, 60, 2, ARENA_R, [onPath]);
  scatter(rock, 10, 4, ARENA_R, [onPath]);
  for (let i = 0; i < 8; i++) {   // fireflies
    const l = new THREE.PointLight(0xc8ff60, 0.6, 4);
    l.position.set(rand(-20, 20), rand(0.5, 2.5), rand(-30, 30));
    l.add(new THREE.Mesh(new THREE.SphereGeometry(0.04), new THREE.MeshBasicMaterial({ color: 0xe0ff80 })));
    l.userData.firefly = { ox: l.position.x, oz: l.position.z, t: Math.random() * 10 };
    level.add(l); flickerLights.push({ l, base: 0.6, firefly: true });
  }
  addMist(18, 0x7a907a, 0.14);
}

// Custom yard from the player's photos
let customImages = [];   // array of {url, w, h}

function buildCustom() {
  scene.fog = new THREE.FogExp2(0x0a0e18, 0.03);
  ground('#34341f', ['#444428', '#2a2c1a', '#4a3e2a']);
  const loader = new THREE.TextureLoader();
  const pano = customImages.length === 1 && customImages[0].w / customImages[0].h > 1.7;
  if (pano) {
    // 360 photo wrapped on a big sphere around the arena, darkened to look like night
    const tex = loader.load(customImages[0].url);
    tex.colorSpace = THREE.SRGBColorSpace;
    const geo = new THREE.SphereGeometry(120, 48, 32); geo.scale(-1, 1, 1);
    const sky = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex, color: 0x4a5070, fog: false }));
    sky.position.y = 1.6;
    level.add(sky);
  } else if (customImages.length) {
    // normal photos stand around the yard like walls
    const n = customImages.length, r = 24;
    customImages.forEach((img, i) => {
      const tex = loader.load(img.url); tex.colorSpace = THREE.SRGBColorSpace;
      const h = 9, w = Math.min(h * img.w / img.h, 2 * Math.PI * r / n);
      const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tex, color: 0x9098b0, roughness: 1 }));
      const a = (i / n) * Math.PI * 2;
      panel.position.set(Math.sin(a) * r, h / 2, -Math.cos(a) * r);
      panel.lookAt(0, h / 2, 0);
      level.add(panel);
    });
    addStars();
    scatter(bush, 12, 6, 20);
  } else {
    addStars();
  }
  addMist(8, 0x8090a8, 0.1);
}

const BUILDERS = { yard: buildYard, grave: buildGraveyard, jungle: buildJungle, custom: buildCustom };

// =====================================================================
// PLAYER VIEW MODELS (axe and torch held in front of the camera)
// =====================================================================
const axe = new THREE.Group();
{
  const handle = mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.75, 8), mat(0x6b4a2b), 0, 0.3, 0, false);
  const head = new THREE.Shape();
  head.moveTo(0, 0.07); head.lineTo(0.2, 0.15); head.quadraticCurveTo(0.26, 0, 0.2, -0.15); head.lineTo(0, -0.05); head.lineTo(-0.06, 0); head.closePath();
  const blade = mesh(new THREE.ExtrudeGeometry(head, { depth: 0.025, bevelEnabled: false }), mat(0x9aa0a8, { metalness: 0.7, roughness: 0.35 }), 0.02, 0.6, -0.012, false);
  axe.add(handle, blade);
  axe.scale.setScalar(0.55);
  axe.position.set(0.42, -0.48, -0.7);
  axe.rotation.set(0.2, -0.3, 0.15);
  camera.add(axe);
}
const torchModel = new THREE.Group();
{
  torchModel.add(mesh(new THREE.CylinderGeometry(0.035, 0.03, 0.28, 10), mat(0x2a2a2e, { metalness: 0.5, roughness: 0.4 }), 0, 0, 0, false));
  const lens = new THREE.Mesh(new THREE.CircleGeometry(0.04, 12), new THREE.MeshBasicMaterial({ color: 0xfff2c0 }));
  lens.position.y = 0.141; lens.rotation.x = -Math.PI / 2;
  torchModel.add(lens);
  torchModel.userData.lens = lens;
  torchModel.position.set(-0.26, -0.3, -0.5);
  torchModel.rotation.set(-1.45, 0, 0.1);
  camera.add(torchModel);
}

// =====================================================================
// MAHASONA MODEL
// Red skinned giant, four arms, white sarong, and a bear head fitted backwards.
// The body faces +z; the bear face looks toward -z (behind him).
// =====================================================================
function buildMahasona() {
  const root = new THREE.Group();
  const body = new THREE.Group(); root.add(body);
  const skin = mat(0x5c0f0b, { roughness: 0.6 });
  const fur = mat(0x140d08, { roughness: 1 });
  const cloth = mat(0xcfc6a8);
  const glowEye = new THREE.MeshBasicMaterial({ color: 0xffe060 });
  const bone = mat(0xe8dcc0, { roughness: 0.6 });
  const parts = {};

  // legs
  parts.legs = [-1, 1].map(s => {
    const hip = new THREE.Group(); hip.position.set(s * 0.32, 1.45, 0);
    const up = mesh(new THREE.CylinderGeometry(0.17, 0.14, 0.78, 8), skin, 0, -0.39, 0);
    const knee = new THREE.Group(); knee.position.y = -0.78;
    knee.add(mesh(new THREE.CylinderGeometry(0.13, 0.1, 0.7, 8), skin, 0, -0.35, 0));
    knee.add(mesh(new THREE.BoxGeometry(0.22, 0.1, 0.36), skin, 0, -0.68, 0.08));
    hip.add(up, knee); body.add(hip);
    return { hip, knee };
  });

  // torso, belly, sarong
  body.add(mesh(new THREE.CylinderGeometry(0.6, 0.45, 1.25, 12), skin, 0, 2.15, 0));
  body.add(mesh(new THREE.SphereGeometry(0.48, 12, 10), skin, 0, 1.75, 0.12));
  body.add(mesh(new THREE.CylinderGeometry(0.52, 0.66, 0.65, 12), cloth, 0, 1.38, 0));
  body.add(mesh(new THREE.TorusGeometry(0.53, 0.05, 6, 16), mat(0x8a2a1a), 0, 1.68, 0)).children;
  body.children[body.children.length - 1].rotation.x = Math.PI / 2;
  for (const s of [-1, 1]) {
    body.add(mesh(new THREE.SphereGeometry(0.3, 10, 8), skin, s * 0.6, 2.62, 0));
    body.add(mesh(new THREE.SphereGeometry(0.26, 10, 8), skin, s * 0.24, 2.4, 0.3));
    body.add(mesh(new THREE.SphereGeometry(0.26, 10, 8), skin, s * 0.24, 2.4, -0.3));
  }
  // necklace of small skulls, hanging on the side his face looks at
  for (let i = 0; i < 9; i++) {
    const a = Math.PI + (i - 4) * 0.3;
    body.add(mesh(new THREE.SphereGeometry(0.07, 8, 6), bone, Math.sin(a) * 0.52, 2.55 - Math.abs(i - 4) * -0.03 - 0.12 * Math.cos((i - 4) * 0.35), Math.cos(a) * 0.52));
  }
  // spiky fur on the shoulders and back
  for (let i = 0; i < 14; i++) {
    const sp = mesh(new THREE.ConeGeometry(0.06, rand(0.25, 0.45), 4), fur, rand(-0.5, 0.5), rand(2.5, 2.85), rand(-0.35, 0.35));
    sp.rotation.set(rand(-0.6, 0.6), 0, rand(-0.6, 0.6)); body.add(sp);
  }

  // four arms: two pairs
  parts.arms = [];
  for (const [y, xo, len] of [[2.62, 0.68, 1], [2.25, 0.6, 0.85]]) {
    for (const s of [-1, 1]) {
      const sh = new THREE.Group(); sh.position.set(s * xo, y, 0); sh.rotation.z = s * 0.25;
      sh.add(mesh(new THREE.CylinderGeometry(0.13, 0.11, 0.75 * len, 8), skin, 0, -0.37 * len, 0));
      const el = new THREE.Group(); el.position.y = -0.75 * len;
      el.add(mesh(new THREE.CylinderGeometry(0.1, 0.08, 0.7 * len, 8), skin, 0, -0.35 * len, 0));
      el.add(mesh(new THREE.SphereGeometry(0.12, 8, 8), skin, 0, -0.72 * len, 0));
      for (let c = -1; c <= 1; c++) {
        const claw = mesh(new THREE.ConeGeometry(0.025, 0.14, 5), mat(0xe8e0c8), c * 0.05, -0.85 * len, 0.04, false);
        claw.rotation.x = Math.PI; el.add(claw);
      }
      sh.add(el); body.add(sh);
      parts.arms.push({ sh, el, s });
    }
  }

  // neck and bear head (backwards)
  body.add(mesh(new THREE.CylinderGeometry(0.2, 0.26, 0.3, 8), skin, 0, 2.85, 0));
  const head = new THREE.Group(); head.position.set(0, 3.15, 0);
  head.add(mesh(new THREE.SphereGeometry(0.45, 14, 12), fur));
  const mane = mesh(new THREE.SphereGeometry(0.55, 10, 8), fur, 0, -0.12, 0.05); mane.scale.set(1, 0.7, 0.9); head.add(mane);
  const snout = mesh(new THREE.CylinderGeometry(0.17, 0.24, 0.42, 10), mat(0x3a2a1c), 0, -0.08, -0.45);
  snout.rotation.x = Math.PI / 2; head.add(snout);
  head.add(mesh(new THREE.SphereGeometry(0.08, 8, 8), mat(0x050505, { roughness: 0.3 }), 0, -0.02, -0.68));
  for (const s of [-1, 1]) head.add(mesh(new THREE.SphereGeometry(0.1, 8, 8), fur, s * 0.33, 0.34, 0.05));
  for (let i = 0; i < 16; i++) {      // wild hair on the head
    const sp = mesh(new THREE.ConeGeometry(0.05, rand(0.25, 0.5), 4), fur);
    const a = Math.random() * Math.PI * 2, u = rand(0.1, 1);
    sp.position.set(Math.cos(a) * 0.4 * Math.sqrt(1 - u * u), u * 0.42, Math.sin(a) * 0.4 * Math.sqrt(1 - u * u) + 0.08);
    sp.lookAt(sp.position.clone().multiplyScalar(3)); sp.rotateX(Math.PI / 2); head.add(sp);
  }
  head.add(mesh(new THREE.BoxGeometry(0.3, 0.1, 0.25), mat(0x200000), 0, -0.24, -0.52));   // open mouth
  for (const s of [-1, 1]) {           // big fangs
    const f = mesh(new THREE.ConeGeometry(0.04, 0.2, 5), bone, s * 0.11, -0.3, -0.62, false);
    f.rotation.x = Math.PI; head.add(f);
  }
  // four eyes, on the face that points backwards
  for (const [x, y] of [[-0.17, 0.14], [0.17, 0.14], [-0.12, 0.27], [0.12, 0.27]]) {
    head.add(mesh(new THREE.SphereGeometry(0.06, 8, 8), glowEye, x, y, -0.39, false));
  }
  // teeth
  for (let i = -2; i <= 2; i++) {
    const t = mesh(new THREE.ConeGeometry(0.025, 0.09, 4), mat(0xf0e8d0), i * 0.06, -0.24, -0.58, false);
    t.rotation.x = Math.PI; head.add(t);
  }
  const eyeLight = new THREE.PointLight(0xff5010, 3, 6);
  eyeLight.position.set(0, 0.2, -0.7); head.add(eyeLight);
  head.scale.setScalar(1.3);
  body.add(head);
  parts.head = head;

  root.userData.parts = parts;
  return root;
}

// =====================================================================
// AUDIO (made in code, no files needed)
// =====================================================================
let actx = null;
function audio() {
  if (!actx) { try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { actx = null; } }
  if (actx && actx.state === 'suspended') actx.resume();
  return actx;
}
function tone({ freq = 100, end = 50, dur = 0.3, type = 'sawtooth', vol = 0.2, noise = false }) {
  const a = actx; if (!a) return;
  const t = a.currentTime, g = a.createGain();
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  let src;
  if (noise) {
    const buf = a.createBuffer(1, a.sampleRate * dur, a.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    src = a.createBufferSource(); src.buffer = buf;
    const f = a.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = freq;
    src.connect(f); f.connect(g);
  } else {
    src = a.createOscillator(); src.type = type;
    src.frequency.setValueAtTime(freq, t); src.frequency.exponentialRampToValueAtTime(end, t + dur);
    src.connect(g);
  }
  g.connect(a.destination); src.start(t); src.stop(t + dur);
}
const sfx = {
  swing: () => tone({ freq: 1800, dur: 0.18, vol: 0.12, noise: true }),
  hit: () => { tone({ freq: 140, end: 40, dur: 0.25, type: 'square', vol: 0.25 }); tone({ freq: 600, dur: 0.15, vol: 0.2, noise: true }); },
  hurt: () => tone({ freq: 300, dur: 0.4, vol: 0.35, noise: true }),
  growl: () => { tone({ freq: 70, end: 45, dur: 1.2, vol: 0.28 }); tone({ freq: 95, end: 55, dur: 1.1, vol: 0.18, type: 'square' }); },
  roar: () => { tone({ freq: 120, end: 40, dur: 1.8, vol: 0.32 }); tone({ freq: 500, dur: 1.2, vol: 0.15, noise: true }); },
  beat: v => { tone({ freq: 60, end: 40, dur: 0.12, type: 'sine', vol: v }); setTimeout(() => tone({ freq: 55, end: 38, dur: 0.12, type: 'sine', vol: v * 0.8 }), 180); },
  click: () => tone({ freq: 2000, end: 1800, dur: 0.04, type: 'square', vol: 0.08 }),
};

// =====================================================================
// GAME STATE
// =====================================================================
const player = { pos: new THREE.Vector3(0, 1.6, 8), yaw: 0, pitch: 0, hp: 100, battery: 100, torchOn: true, swingT: 0, swingCd: 0, hitDone: true, lastHurt: 0, bob: 0 };
let boss = null;      // { obj, hp, maxHp, state, t, ... }
let night = 1, running = false, paused = true, sceneName = 'yard', shake = 0, msgTimer = 0, beatTimer = 0, clock = 0;

function showMsg(text, time = 2.5) { $('msg').textContent = text; $('msg').style.opacity = 1; msgTimer = time; }

function spawnBoss() {
  if (boss) scene.remove(boss.obj);
  const obj = buildMahasona();
  const scale = 1.2 + (night - 1) * 0.05;
  obj.scale.setScalar(scale);
  const a = Math.random() * Math.PI * 2;
  obj.position.set(player.pos.x + Math.cos(a) * 24, -4, player.pos.z + Math.sin(a) * 24);
  clampToArena(obj.position, 1);
  scene.add(obj);
  const nf = 1 + (night - 1) * 0.22;
  boss = { obj, hp: 100 * nf, maxHp: 100 * nf, nf, state: 'rise', t: 0, vel: new THREE.Vector3(), chargeCd: 3, vanishCd: 8, walk: 0, hitFlash: 0 };
  sfx.roar();
}

function startGame() {
  audio();
  clearLevel();
  BUILDERS[sceneName]();
  player.pos.set(0, 1.6, sceneName === 'jungle' ? 30 : 8);
  player.yaw = 0; player.pitch = 0; player.hp = 100; player.battery = 100; player.torchOn = true;
  night = 1;
  $('menu').classList.add('hide'); $('endBox').classList.add('hide');
  $('hud').classList.remove('hide');
  if (isTouch) $('touch').classList.remove('hide');
  running = true; paused = false;
  spawnBoss();
  showMsg('He is coming...', 3);
  if (!isTouch) lockPointer();
}

function endGame(won) {
  running = false;
  $('endTitle').textContent = 'YOU FELL';
  $('endText').textContent = `Mahasona crushed your shoulders on night ${night}.`;
  $('endBox').classList.remove('hide');
  if (document.pointerLockElement) document.exitPointerLock();
}

// =====================================================================
// INPUT
// =====================================================================
const keys = {};
window.addEventListener('keydown', e => {
  keys[e.code] = true;
  if (e.code === 'KeyF' && running) toggleTorch();
});
window.addEventListener('keyup', e => { keys[e.code] = false; });

function lockPointer() {
  try { const p = renderer.domElement.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* drag to look instead */ }
}
let mouseDrag = false;
renderer.domElement.addEventListener('mousedown', e => {
  if (!running || isTouch) return;
  if (!document.pointerLockElement) { lockPointer(); mouseDrag = true; }
  if (e.button === 0) swing();
});
window.addEventListener('mouseup', () => { mouseDrag = false; });
window.addEventListener('mousemove', e => {
  if (!running || isTouch) return;
  if (document.pointerLockElement || mouseDrag) look(e.movementX, e.movementY, 0.0022);
});
function look(dx, dy, s) {
  player.yaw -= dx * s;
  player.pitch = clamp(player.pitch - dy * s, -1.3, 1.3);
}

// touch: stick on the left, look by dragging anywhere else
const stick = $('stick'), knob = $('knob');
let stickId = null, stickV = { x: 0, y: 0 }, lookId = null, lookLast = null;
stick.addEventListener('pointerdown', e => { e.preventDefault(); stickId = e.pointerId; stick.setPointerCapture(e.pointerId); moveStick(e); });
stick.addEventListener('pointermove', e => { if (e.pointerId === stickId) moveStick(e); });
const endStick = e => { if (e.pointerId === stickId) { stickId = null; stickV = { x: 0, y: 0 }; knob.style.left = knob.style.top = '40px'; } };
stick.addEventListener('pointerup', endStick); stick.addEventListener('pointercancel', endStick);
function moveStick(e) {
  const r = stick.getBoundingClientRect();
  let dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
  const d = Math.hypot(dx, dy), max = 50;
  if (d > max) { dx *= max / d; dy *= max / d; }
  stickV = { x: dx / max, y: dy / max };
  knob.style.left = (40 + dx) + 'px'; knob.style.top = (40 + dy) + 'px';
}
renderer.domElement.addEventListener('pointerdown', e => {
  if (e.pointerType === 'mouse' || lookId !== null) return;
  lookId = e.pointerId; lookLast = { x: e.clientX, y: e.clientY };
});
window.addEventListener('pointermove', e => {
  if (e.pointerId !== lookId) return;
  look(e.clientX - lookLast.x, e.clientY - lookLast.y, 0.005);
  lookLast = { x: e.clientX, y: e.clientY };
});
const endLook = e => { if (e.pointerId === lookId) lookId = null; };
window.addEventListener('pointerup', endLook); window.addEventListener('pointercancel', endLook);
$('tAtk').addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); swing(); });
$('tTorch').addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); toggleTorch(); });

function toggleTorch() {
  if (!player.torchOn && player.battery < 5) { showMsg('Torch battery is empty', 1.2); return; }
  player.torchOn = !player.torchOn; sfx.click();
}

// =====================================================================
// COMBAT
// =====================================================================
const SWING_TIME = 0.42, SWING_CD = 0.7;
function swing() {
  if (!running || player.swingCd > 0) return;
  player.swingT = SWING_TIME; player.swingCd = SWING_CD; player.hitDone = false;
  sfx.swing();
}

function forwardVec() { return new THREE.Vector3(-Math.sin(player.yaw), 0, -Math.cos(player.yaw)); }

function tryHit() {
  if (!boss || boss.state === 'rise' || boss.state === 'vanish' || boss.state === 'flee' || boss.state === 'hidden') return;
  const to = new THREE.Vector3().subVectors(boss.obj.position, player.pos); to.y = 0;
  const dist = to.length();
  if (dist > 3.4 * boss.obj.scale.x) return;
  to.normalize();
  if (to.dot(forwardVec()) < 0.5) return;
  let dmg = rand(9, 13);
  if (boss.state === 'windup') { dmg *= 1.6; showMsg('Counter!', 0.8); }
  boss.hp -= dmg; boss.hitFlash = 0.15;
  boss.vel.addScaledVector(to, 7);
  boss.state = 'flinch'; boss.t = 0;
  shake = Math.max(shake, 0.15);
  sfx.hit();
  if (boss.hp <= 0) { boss.state = 'flee'; boss.t = 0; sfx.roar(); showMsg('He fled... for now', 3); }
}

function hurtPlayer(dmg) {
  player.hp -= dmg; player.lastHurt = clock;
  shake = 0.5; sfx.hurt();
  $('hurt').style.opacity = 0.9;
  if (player.hp <= 0) { player.hp = 0; endGame(false); }
}

// is the boss inside the torch beam?
function bossLit() {
  if (!player.torchOn || !boss) return false;
  const chest = boss.obj.position.clone(); chest.y += 2.2 * boss.obj.scale.y;
  const to = chest.sub(camera.getWorldPosition(new THREE.Vector3()));
  const d = to.length(); if (d > 20) return false;
  const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
  return to.normalize().dot(fwd) > Math.cos(0.36);
}

// =====================================================================
// MOVEMENT AND COLLISION
// =====================================================================
function clampToArena(p, r) {
  const d = Math.hypot(p.x, p.z), max = ARENA_R - r;
  if (d > max) { p.x *= max / d; p.z *= max / d; }
}
function collide(p, r) {
  for (const o of obstacles) {
    const dx = p.x - o.x, dz = p.z - o.z, d = Math.hypot(dx, dz), min = o.r + r;
    if (d < min && d > 0.0001) { p.x = o.x + dx / d * min; p.z = o.z + dz / d * min; }
  }
  clampToArena(p, r);
}

function updatePlayer(dt) {
  let mx = 0, mz = 0;
  if (keys.KeyW || keys.ArrowUp) mz -= 1;
  if (keys.KeyS || keys.ArrowDown) mz += 1;
  if (keys.KeyA || keys.ArrowLeft) mx -= 1;
  if (keys.KeyD || keys.ArrowRight) mx += 1;
  if (stickId !== null) { mx = stickV.x; mz = stickV.y; }
  const len = Math.hypot(mx, mz); if (len > 1) { mx /= len; mz /= len; }
  const run = keys.ShiftLeft || keys.ShiftRight || (isTouch && len > 0.95);
  const speed = run ? 6.2 : 3.8;
  const f = forwardVec(), right = new THREE.Vector3(-f.z, 0, f.x);
  player.pos.addScaledVector(f, -mz * speed * dt).addScaledVector(right, mx * speed * dt);
  collide(player.pos, 0.4);

  const moving = len > 0.1;
  player.bob += dt * (moving ? (run ? 13 : 9) : 0);
  camera.position.set(player.pos.x, 1.6 + (moving ? Math.sin(player.bob) * 0.05 : 0), player.pos.z);

  // shake
  let sx = 0, sy = 0;
  if (shake > 0) { shake -= dt; sx = rand(-1, 1) * shake * 0.06; sy = rand(-1, 1) * shake * 0.06; }
  camera.rotation.set(player.pitch + sy, player.yaw + sx, 0);

  // torch battery
  if (player.torchOn) { player.battery -= dt * 4.5; if (player.battery <= 0) { player.battery = 0; player.torchOn = false; showMsg('Torch battery is empty', 1.5); } }
  else player.battery = Math.min(100, player.battery + dt * 7);
  const flick = player.battery < 20 && Math.random() < 0.08 ? 0.2 : 1;
  torch.intensity = player.torchOn ? 60 * flick : 0;
  torchModel.userData.lens.material.color.set(player.torchOn ? 0xfff2c0 : 0x333333);

  // slow life regen when not hurt for a while
  if (clock - player.lastHurt > 5) player.hp = Math.min(100, player.hp + dt * 2);

  // axe swing animation
  player.swingCd -= dt;
  if (player.swingT > 0) {
    player.swingT -= dt;
    const t = 1 - player.swingT / SWING_TIME;
    const k = t < 0.3 ? -t / 0.3 : (t - 0.3) / 0.7;   // wind up back, then chop down
    const arc = t < 0.3 ? k * 0.9 : -0.9 + k * 2.6;
    axe.rotation.set(0.2 - arc, -0.3 + Math.sin(t * Math.PI) * 0.5, 0.15 + Math.sin(t * Math.PI) * 0.4);
    axe.position.set(0.42 - Math.sin(t * Math.PI) * 0.2, -0.48 + (t < 0.3 ? t : 0.3 - (t - 0.3) * 0.6), -0.7);
    if (!player.hitDone && t > 0.5) { player.hitDone = true; tryHit(); }
  } else {
    axe.rotation.set(0.2, -0.3, 0.15);
    axe.position.set(0.42, -0.48 + Math.sin(player.bob * 0.5) * 0.01, -0.7);
  }
  torchModel.position.y = -0.3 + Math.sin(player.bob * 0.5 + 1) * 0.012;
}

// =====================================================================
// MAHASONA AI
// =====================================================================
function updateBoss(dt) {
  const b = boss; if (!b) return;
  const o = b.obj, P = o.userData.parts;
  b.t += dt;
  const to = new THREE.Vector3(player.pos.x - o.position.x, 0, player.pos.z - o.position.z);
  const dist = to.length(); to.normalize();
  const lit = bossLit();
  let speed = 0;
  const S = o.scale.x;

  switch (b.state) {
    case 'rise':
      o.position.y = Math.min(0, -4 + b.t * 3);
      if (o.position.y >= 0) { b.state = 'stalk'; b.t = 0; }
      break;
    case 'stalk':
      speed = (lit ? 1.3 : 2.6) * b.nf;
      b.chargeCd -= dt; b.vanishCd -= dt;
      if (dist < 2.5 * S) { b.state = 'windup'; b.t = 0; sfx.growl(); }
      else if (!lit && b.chargeCd <= 0 && dist > 6 && dist < 20) { b.state = 'charge'; b.t = 0; sfx.growl(); }
      else if (b.hp < b.maxHp * 0.6 && b.vanishCd <= 0 && Math.random() < dt * 0.5) { b.state = 'vanish'; b.t = 0; }
      break;
    case 'charge':
      speed = (lit ? 4 : 9.5) * Math.min(b.nf, 1.5);
      if (dist < 2.6 * S) { b.state = 'windup'; b.t = 0; }
      else if (b.t > 1.8) { b.state = 'stalk'; b.t = 0; b.chargeCd = rand(3, 6) / b.nf; }
      break;
    case 'windup':
      speed = 0.5;
      if (b.t > 0.6 / Math.min(b.nf, 1.4)) {
        if (dist < 3.2 * S) hurtPlayer(16 * b.nf);
        b.state = 'recover'; b.t = 0;
      }
      break;
    case 'recover':
      if (b.t > 0.9) { b.state = 'stalk'; b.t = 0; b.chargeCd = Math.max(b.chargeCd, 1.5); }
      break;
    case 'flinch':
      if (b.t > 0.35) { b.state = 'stalk'; b.t = 0; }
      break;
    case 'vanish':
      o.position.y = -b.t * 6;
      if (b.t > 0.7) {
        // come up behind the player
        const back = forwardVec().multiplyScalar(-6.5);
        o.position.set(player.pos.x + back.x, -4, player.pos.z + back.z);
        collide(o.position, 0.9);
        b.state = 'hidden'; b.t = 0;
      }
      break;
    case 'hidden':
      if (b.t > 1.2) { b.state = 'rise'; b.t = 1.0; b.vanishCd = rand(7, 12); sfx.growl(); }
      break;
    case 'flee':
      o.position.y -= dt * 2.5;
      if (b.t > 2.5) {
        night++;
        $('night').textContent = 'Night ' + night;
        showMsg('Night ' + night, 2.5);
        spawnBoss();
        return;
      }
      break;
  }

  // movement
  if (speed > 0 && b.state !== 'vanish' && b.state !== 'hidden') {
    o.position.addScaledVector(to, speed * dt);
  }
  o.position.addScaledVector(b.vel, dt);
  b.vel.multiplyScalar(Math.pow(0.03, dt));
  if (o.position.y >= 0 || b.state === 'stalk' || b.state === 'charge') { const y = o.position.y; collide(o.position, 0.9 * S); o.position.y = y; }
  if (b.state !== 'flee' && b.state !== 'vanish' && b.state !== 'hidden') {
    // his head is on backwards, so he walks to you back first and his bear face stares at you
    o.lookAt(player.pos.x, o.position.y, player.pos.z);
    o.rotateY(Math.PI);
  }

  // he is solid: push the player out of his body
  if (o.position.y > -1 && dist < 1.3 * S) {
    player.pos.x = o.position.x + to.x * 1.3 * S;
    player.pos.z = o.position.z + to.z * 1.3 * S;
    collide(player.pos, 0.4);
  }

  // animation
  b.walk -= dt * speed * 2.2;   // negative: legs move backwards
  const sw = Math.sin(b.walk) * Math.min(speed / 3, 1);
  P.legs[0].hip.rotation.x = sw * 0.6; P.legs[1].hip.rotation.x = -sw * 0.6;
  P.legs[0].knee.rotation.x = Math.max(0, -sw) * 0.8; P.legs[1].knee.rotation.x = Math.max(0, sw) * 0.8;
  P.arms.forEach((a, i) => {
    let target = (i % 2 ? -sw : sw) * 0.5 * (i < 2 ? 1 : -1);
    let elbow = 0.3;
    if (b.state === 'windup') { target = 2.7 + Math.sin(clock * 30) * 0.05; elbow = 0.5; }
    else if (b.state === 'recover') { target = 0.7; elbow = 0.2; }
    else if (b.state === 'charge') { target = 1.4 + sw * 0.3; elbow = 0.6; }
    a.sh.rotation.x += (target - a.sh.rotation.x) * Math.min(1, dt * 12);
    a.el.rotation.x += (elbow - a.el.rotation.x) * Math.min(1, dt * 12);
  });
  P.head.rotation.y = Math.sin(clock * 0.9) * 0.4;     // the backward head sweeps side to side
  P.head.rotation.z = Math.sin(clock * 1.7) * 0.12;
  o.children[0].position.y = Math.abs(Math.sin(b.walk)) * 0.08;

  // hit flash
  if (b.hitFlash > 0) b.hitFlash -= dt;
  const flash = b.hitFlash > 0;
  o.traverse(m => { if (m.isMesh && m.material.emissive) m.material.emissive.setHex(flash ? 0x661100 : 0x000000); });

  // heartbeat gets faster when he is near
  beatTimer -= dt;
  if (dist < 18 && beatTimer <= 0 && o.position.y > -1) {
    sfx.beat(0.35 * (1 - dist / 18) + 0.08);
    beatTimer = 0.45 + dist / 18 * 1.1;
  }
}

// =====================================================================
// LOOP
// =====================================================================
let last = performance.now();
function loop(now) {
  const dt = Math.min((now - last) / 1000, 0.05); last = now;
  clock += dt;
  if (running && !paused) {
    updatePlayer(dt);
    updateBoss(dt);
    // HUD
    $('hp').firstElementChild.style.width = player.hp + '%';
    $('bat').firstElementChild.style.width = player.battery + '%';
    if (boss) $('boss').querySelector('i').style.width = Math.max(0, boss.hp / boss.maxHp * 100) + '%';
    const h = $('hurt'); h.style.opacity = Math.max(0, parseFloat(h.style.opacity || 0) - dt * 1.5);
    if (msgTimer > 0) { msgTimer -= dt; if (msgTimer <= 0) $('msg').style.opacity = 0; }
  } else if (!running) {
    // slow look-around behind the menu
    camera.position.set(0, 1.6, 8);
    camera.rotation.set(0, clock * 0.05, 0);
  }
  for (const f of flickerLights) {
    if (f.firefly) {
      const u = f.l.userData.firefly; u.t += dt;
      f.l.position.x = u.ox + Math.sin(u.t * 0.7) * 2; f.l.position.z = u.oz + Math.cos(u.t * 0.5) * 2;
      f.l.position.y = 1.5 + Math.sin(u.t * 1.3) * 0.8;
      f.l.intensity = f.base * (0.5 + 0.5 * Math.sin(u.t * 3));
    } else f.l.intensity = f.base * (0.85 + Math.random() * 0.3);
  }
  for (const s of mistSprites) { s.position.x += s.userData.v * dt; if (s.position.x > ARENA_R) s.position.x = -ARENA_R; }
  renderer.render(scene, camera);
  requestAnimationFrame(loop);
}

// =====================================================================
// MENU
// =====================================================================
document.querySelectorAll('.scene').forEach(btn => btn.addEventListener('click', () => {
  document.querySelectorAll('.scene').forEach(b => b.classList.remove('on'));
  btn.classList.add('on');
  sceneName = btn.dataset.s;
  $('photoBox').classList.toggle('hide', sceneName !== 'custom');
  clearLevel(); BUILDERS[sceneName]();
}));

$('photos').addEventListener('change', async e => {
  customImages.forEach(i => URL.revokeObjectURL(i.url));
  customImages = [];
  for (const file of [...e.target.files].slice(0, 12)) {
    const url = URL.createObjectURL(file);
    const img = await new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = url; });
    if (img) customImages.push({ url, w: img.naturalWidth, h: img.naturalHeight });
  }
  const pano = customImages.length === 1 && customImages[0].w / customImages[0].h > 1.7;
  $('photoInfo').textContent = customImages.length
    ? (pano ? 'Panorama loaded. You will stand inside it.' : customImages.length + ' photo(s) loaded. They will stand around the yard.')
    : 'Could not read those files.';
  clearLevel(); buildCustom();
});

$('play').addEventListener('click', startGame);
$('again').addEventListener('click', startGame);
$('toMenu').addEventListener('click', () => {
  $('endBox').classList.add('hide'); $('hud').classList.add('hide'); $('touch').classList.add('hide');
  $('menu').classList.remove('hide');
  if (boss) { scene.remove(boss.obj); boss = null; }
});

window.__dbg = { player, get boss() { return boss; } };   // handy for testing in the console

// first build behind the menu
clearLevel(); buildYard();
$('loading').classList.add('hide');
requestAnimationFrame(loop);
