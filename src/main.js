// 1. imports
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// 2. 初始化: scene / camera / renderer / 两个灯 / OrbitControls
const CANVAS_W = 600;
const CANVAS_H = 400;

const container = document.getElementById('canvas-container');

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x222222);

const camera = new THREE.PerspectiveCamera(50, CANVAS_W / CANVAS_H, 0.001, 100000);
camera.position.set(2, 2, 2);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1); // 8GB 内存 + 核显,不做 retina 倍数渲染
renderer.setSize(CANVAS_W, CANVAS_H);
container.appendChild(renderer.domElement);

const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
scene.add(ambientLight);

const dirLight = new THREE.DirectionalLight(0xffffff, 1.2);
dirLight.position.set(5, 10, 7);
scene.add(dirLight);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

const loader = new GLTFLoader();

let currentModel = null; // 场景里同时只有一个模型
const statusEl = document.getElementById('status');

// 切模型必须销毁旧的,否则 8GB 上切五次就开始换页
function disposeModel(model) {
  scene.remove(model);
  model.traverse((obj) => {
    if (obj.geometry) obj.geometry.dispose();
    if (obj.material) {
      const materials = Array.isArray(obj.material) ? obj.material : [obj.material];
      materials.forEach((m) => {
        Object.values(m).forEach((v) => {
          if (v && v.isTexture) v.dispose();
        });
        m.dispose();
      });
    }
  });
}

// 4. async loadModel(name) → GLTFLoader.loadAsync + autoFit + 销毁旧的
async function loadModel(name) {
  statusEl.textContent = `loading ${name} ...`;
  try {
    const gltf = await loader.loadAsync(`/models/${name}`);
    const model = gltf.scene;

    if (currentModel) disposeModel(currentModel);
    currentModel = model;
    scene.add(model);

    // 相机自动对焦:GLB 尺度可能是 0.001 也可能是 5000
    const box = new THREE.Box3().setFromObject(model);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    console.log('bbox size', size, 'center', center);

    const dist = Math.max(size.x, size.y, size.z, 1e-6) * 2.5;
    camera.position.set(center.x + dist, center.y + dist, center.z + dist);
    camera.near = dist / 1000;
    camera.far = dist * 1000;
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.update();

    statusEl.textContent = '';
  } catch (err) {
    console.error(err);
    statusEl.textContent = `failed to load ${name}: ${err.message}`;
  }
}

// 5. animate() → controls.update() + renderer.render()
function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();

// 3. async loadResults() → fetch('/results.json')
async function loadResults() {
  const res = await fetch('/results.json');
  if (!res.ok) throw new Error(`results.json fetch failed: ${res.status}`);
  return res.json();
}

// 6. buildUI(results) → 顶部按钮 + 右侧表格
function buildTable(entry) {
  const table = document.getElementById('info-table');
  table.innerHTML = '';
  const rows = [
    ['name', entry.name],
    ['group', entry.group],
    ['prompt', entry.prompt],
    ['requested (mm)', entry.requested.join(' x ')],
    ['bbox', entry.bbox.map((v) => v.toFixed(3)).join(' x ')],
    ['aspect_error', entry.aspect_error.toFixed(4)],
    ['abs_scale', entry.abs_scale.toFixed(4)],
    ['watertight', String(entry.watertight)],
    ['faces', entry.faces],
    ['edges_nonmanifold', entry.edges_nonmanifold],
  ];
  for (const [label, value] of rows) {
    const tr = document.createElement('tr');
    const th = document.createElement('th');
    th.textContent = label;
    const td = document.createElement('td');
    td.textContent = value;
    tr.appendChild(th);
    tr.appendChild(td);
    table.appendChild(tr);
  }
}

function buildUI(results) {
  const buttonsEl = document.getElementById('buttons');
  buttonsEl.innerHTML = '';

  const buttons = [];
  results.forEach((entry, i) => {
    const btn = document.createElement('button');
    btn.textContent = entry.name.replace('.glb', '');
    btn.addEventListener('click', () => {
      buttons.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      loadModel(entry.name);
      buildTable(entry);
    });
    buttonsEl.appendChild(btn);
    buttons.push(btn);
  });

  if (results.length > 0) {
    buttons[0].classList.add('active');
    loadModel(results[0].name);
    buildTable(results[0]);
  }
}

async function main() {
  try {
    const results = await loadResults();
    buildUI(results);
  } catch (err) {
    console.error(err);
    statusEl.textContent = `failed to load results.json: ${err.message}. 先跑 python analyze.py`;
  }
}

main();
