// A static geometry inspection tool. Film frames are shown separately, never in the 3D scene.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { TOKENS } from './shared/tokens.js';

// Closed list. A text-only install can start with a helpful missing-media message.
const media = import.meta.glob([
  '../studio/atlas/models/atlas.glb', '../studio/atlas/models/skiff.glb',
  '../studio/atlas/frames/atlas.jpg', '../studio/atlas/frames/skiff.jpg',
], { query: '?url', import: 'default', eager:true });

const studies = {
  atlas: {
    title:'Atlas', origin:'Skyfleet / Confluence', focus:'01   /   Flight deck',
    hero:[45,24,67], side:[1,0,0],
    lesson:'Follow the windscreen into the stepped deck. Turn toward the nose and look for daylight between the survey pod and the shoulder.',
    film:'The orange hull stays legible against a moving river valley. Compare the role and outline of each escort with the flagship.',
  },
  skiff: {
    title:'River skiff', origin:'Jade Passage / Timber hull', focus:'02   /   Joinery',
    hero:[-.43,.55,1], side:[0,0,1],
    lesson:'Trace one board from stem to stern. Orbit above the rail and check how the ribs meet the inner surface as the ends rise.',
    film:'See how the load sits below the rail. The waterline, reflections and paddle contact are part of the film scene.',
  },
};

const byId = id => document.getElementById(id);
const canvas = byId('drawing');
const stage = canvas.closest('.stage');
const status = byId('status');
const photo = byId('still');
const models = new Map();
let selection = 'atlas', pass = 'finish', generation = 0;
let renderer, camera, controls, scene, overlay;
let solid, grid, canRender = false, current;
const loader = new GLTFLoader();

function buttons(attr, value) {
  for (const b of document.querySelectorAll('[data-' + attr + ']')) {
    b.setAttribute('aria-pressed', String(b.dataset[attr] === value));
  }
}

function notice(message) {
  status.textContent = message;
  status.hidden = !message;
}

function render() {
  if (!canRender || !current || pass === 'film') return;
  scene.overrideMaterial = pass === 'finish' ? null : solid;
  renderer.clear();
  renderer.render(scene, camera);
  if (pass === 'wire') {
    scene.overrideMaterial = grid;
    renderer.render(scene, camera);
  }
  scene.overrideMaterial = null;
}

function installLights() {
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .04).texture;
  scene.environmentIntensity = .24;
  room.dispose();
  pmrem.dispose();
  for (const [color, strength, direction] of [
    [TOKENS.color.linen, 3.05, [3,4,5]],
    [TOKENS.color.moon, 1.35, [-5,1,-2]],
    [TOKENS.pass.lightSky, .26, [1,-2,2]],
  ]) {
    const lamp = new THREE.DirectionalLight(color, strength);
    lamp.position.set(...direction);
    if (color === TOKENS.color.linen) {
      lamp.castShadow = true;
      lamp.shadow.mapSize.set(2048,2048);
      Object.assign(lamp.shadow.camera,{ left:-1.42, right:1.42, top:1.42, bottom:-1.42, near:4.5, far:9.5 });
      lamp.shadow.camera.updateProjectionMatrix();
      lamp.shadow.normalBias = .001;
      lamp.shadow.bias = -.00015;
      lamp.shadow.radius = 2.5;
    }
    scene.add(lamp);
  }
}

function setup() {
  renderer = new THREE.WebGLRenderer({ canvas, antialias:true, alpha:true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = .94;
  // The models and lamps are static. Rebuild shadows on a model change only.
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.autoClear = false;
  scene = new THREE.Scene();
  camera = new THREE.OrthographicCamera(-1, 1, 1, -1, .01, 32);
  solid = new THREE.MeshStandardMaterial({
    color:TOKENS.pass.clay, side:THREE.DoubleSide, roughness:.74, polygonOffset:true,
    polygonOffsetFactor:1, polygonOffsetUnits:1,
  });
  grid = new THREE.MeshBasicMaterial({ color:TOKENS.pass.wire, wireframe:true,
    transparent:true, opacity:.72, depthWrite:false });
  installLights();
  controls = new OrbitControls(camera,canvas);
  controls.enablePan = true;
  controls.minZoom = .25;
  controls.maxZoom = 12;
  controls.addEventListener('change', render);
  canRender = true;
  new ResizeObserver(() => {
    renderer.setSize(stage.clientWidth,stage.clientHeight,false);
    if (current) fit(false);
  }).observe(stage);
  canvas.addEventListener('keydown',event => {
    const delta = { ArrowLeft:[-.08,0],ArrowRight:[.08,0],ArrowDown:[0,.08],ArrowUp:[0,-.08] }[event.key];
    if (!delta) return;
    event.preventDefault();
    const orbit = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    orbit.theta += delta[0]; orbit.phi += delta[1]; orbit.makeSafe();
    camera.position.setFromSpherical(orbit).add(controls.target);
    controls.update();
  });
}

async function load(id) {
  if (models.has(id)) return models.get(id);
  const uri = media['../studio/atlas/models/' + id + '.glb'];
  if (!uri) throw new Error('This is the text edition. Use the full starter to view the models.');
  const gltf = await loader.loadAsync(uri);
  const group = gltf.scene;
  group.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(group,true);
  const size = box.getSize(new THREE.Vector3());
  const scale = 2 / Math.max(...size.toArray());
  group.position.sub(box.getCenter(new THREE.Vector3())).multiplyScalar(scale);
  group.scale.multiplyScalar(scale);
  group.updateMatrixWorld(true);
  const positions = [];
  let triangles = 0;
  group.traverse(node=>{
    if (!node.isMesh) return;
    node.castShadow = node.receiveShadow = true;
    const geo = node.geometry;
    triangles += (geo.index?.count ?? geo.attributes.position.count)/3;
    const p = geo.attributes.position;
    const point = new THREE.Vector3();
    const world = new Float32Array(3 * p.count);
    for (let i=0;i<p.count;i++) point.fromBufferAttribute(p,i).applyMatrix4(node.matrixWorld).toArray(world,3*i);
    positions.push(world);
  });
  const model = { group, positions, triangles, size };
  models.set(id,model);
  return model;
}

// Fit the actual vertex projection. A long boat or a swept wing wastes space if
// framed with a bounding sphere. Preserve the orbit and zoom on ordinary resize.
function fit(reset) {
  camera.updateMatrixWorld(true);
  const matrix = camera.matrixWorldInverse.elements;
  let l = Infinity, r = -Infinity, b = Infinity, t = -Infinity;
  for (const array of current.positions) for (let i=0;i<array.length;i+=3) {
    const x=array[i], y=array[i+1], z=array[i+2];
    const u=x*matrix[0]+y*matrix[4]+z*matrix[8];
    const v=x*matrix[1]+y*matrix[5]+z*matrix[9];
    l=Math.min(l,u); r=Math.max(r,u); b=Math.min(b,v); t=Math.max(t,v);
  }
  const aspect = stage.clientWidth / stage.clientHeight;
  const half = Math.max((t-b)/2,(r-l)/(2*aspect)) * 1.13;
  if (reset) {
    const centre = new THREE.Vector3((l+r)/2,(b+t)/2,0).applyQuaternion(camera.quaternion);
    camera.position.add(centre);
    controls.target.copy(centre);
    camera.zoom = 1;
  }
  camera.left=-half*aspect; camera.right=half*aspect;
  camera.top=half; camera.bottom=-half;
  camera.updateProjectionMatrix();
  controls.update();
  render();
}

function angle(view) {
  if (!canRender || !current) return;
  const study = studies[selection];
  const dir = view === 'top' ? [0,1,.0001] : (view === 'side' ? study.side : study.hero);
  controls.target.set(0,0,0);
  camera.position.set(...dir).normalize().multiplyScalar(5);
  camera.lookAt(controls.target);
  fit(true);
}

function mode(next) {
  pass = next;
  const film = pass === 'film';
  buttons('pass',pass);
  canvas.hidden=film;
  photo.hidden=!film;
  for (const b of document.querySelectorAll('[data-view]')) b.disabled=film||!current;
  byId('lesson').textContent=studies[selection][film?'film':'lesson'];
  byId('tip').textContent=film?'Original frame · Separate lighting':'Drag to orbit · Scroll to zoom';
  if (film) notice(photo.getAttribute('src') ? '' : 'Open the full starter for film frames.');
  else if (current) { notice(''); render(); }
  else notice(canRender ? (overlay || 'Loading local model…') : 'WebGL 2 is unavailable. Choose Film still to see the shot.');
  window.__frameReady = film ? Boolean(photo.complete && photo.naturalWidth) : Boolean(current);
}

async function select(id) {
  if (!studies[id]) return;
  selection = id;
  const serial = ++generation;
  const info = studies[id];
  overlay = '';
  buttons('model', id);
  byId('name').textContent = info.title;
  byId('origin').textContent = info.origin;
  byId('focus').textContent = info.focus;
  byId('span').textContent = byId('count').textContent = '—';
  photo.alt = info.title + ' in the finished shot';
  const image = media['../studio/atlas/frames/' + id + '.jpg'];
  if (image) photo.src=image;
  else photo.removeAttribute('src');
  if (current) scene.remove(current.group);
  current=null;
  if (canRender) renderer.clear();
  mode(pass);
  if (!canRender) return;
  try {
    const data = await load(id);
    if (serial !== generation) return;
    current=data;
    scene.add(data.group);
    renderer.shadowMap.needsUpdate = true;
    byId('count').textContent=data.triangles.toLocaleString('en-US');
    // glTF Y is vertical. Atlas runs along Z and the skiff along X.
    const {x,y,z} = data.size;
    byId('span').textContent=(id === 'atlas' ? [z,x,y] : [x,z,y]).map(n=>n.toFixed(2)).join(' × ');
    angle('reset');
    mode(pass);
  } catch (error) {
    if (serial !== generation) return;
    overlay = error.message;
    if (pass !== 'film') notice(overlay);
    console.error(error);
  }
}

for (const b of document.querySelectorAll('[data-pass]')) b.onclick=()=>mode(b.dataset.pass);
for (const b of document.querySelectorAll('[data-view]')) b.onclick=()=>angle(b.dataset.view);
for (const b of document.querySelectorAll('[data-model]')) b.onclick=()=>select(b.dataset.model);
photo.onload=()=>{ if (pass==='film') window.__frameReady = true; };
try { setup(); } catch (e) { console.warn(e.message); }
select(selection);
