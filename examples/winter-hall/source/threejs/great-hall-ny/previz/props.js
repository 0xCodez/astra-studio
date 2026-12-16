import * as THREE from 'three';
import { FBXLoader } from 'three/examples/jsm/loaders/FBXLoader.js';
import { finishes as surface } from './finishes.js';
import { toThree } from './main.js';
import { TABLE, TREES } from './layout.js';


const names = [
  'fork', 'knife', 'spoon', 'tureen', 'fallen_needles', 'goblet', 'cracker', 'candlestick', 'candle_mid', 'plate', 'roast_bird',
  'fruit_bowl', 'pie', 'jug', 'bread', 'brazier', 'swag', 'banner', 'wreath', 'crest',
  'tree_9m', 'tree_lights_9m', 'tree_5m', 'tree_lights_5m', 'candle_flame',
];
const resources = typeof window === 'undefined' ? null :
  import.meta.glob('../../../assets/great-hall-ny/fbx/gh_props_*.fbx', { query: '?url', import: 'default', eager: true });

async function bytes(name) {
  const path = '../../../assets/great-hall-ny/fbx/gh_props_' + name + '.fbx';
  if (resources) {
    const response = await fetch(resources[path]);
    if (!response.ok) throw new Error('Missing local asset ' + path);
    return response.arrayBuffer();
  }
  const { readFile } = await import('node:fs/promises');
  const data = await readFile(new URL(path, import.meta.url));
  return data.buffer.slice(data.byteOffset, data.byteOffset + data.length);
}

// Re-index by slot. The 80k-triangle crest alone arrives in 3619 short FBX
// groups. The grouped geometry has identical vertices and just two draws.
function consolidate(geometry, count) {
  if (count < 2) return;
  const slots = Array.from({ length: count }, () => []);
  for (const group of geometry.groups) {
    const slot = slots[group.materialIndex];
    for (let i = group.start; i < group.start + group.count; i++) slot.push(i);
  }
  geometry.clearGroups();
  let start = 0;
  slots.forEach((indices, slot) => {
    if (indices.length) geometry.addGroup(start, indices.length, slot);
    start += indices.length;
  });
  geometry.setIndex(slots.flat());
}

export async function loadProps() {
  const loader = new FBXLoader();
  const models = new Map();
  const files = await Promise.all(names.map(bytes));
  files.forEach((data, index) => {
    const root = loader.parse(data, '');
    root.updateMatrixWorld();
    const mesh = root.children.find(child => child.isMesh);
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    // FBXLoader rotates the Z-up scene root. Apply once, then convert cm to m.
    const geometry = mesh.geometry.applyMatrix4(mesh.matrixWorld).scale(0.01, 0.01, 0.01);
    // B is strand order on the original mesh. Average the actual bulb vertices
    // once per lamp, including the small offsets of the glass from the cable.
    const bulbs = new Map();
    if (names[index].startsWith('tree_lights')) {
      const { color: wear, position } = geometry.attributes;
      for (const group of geometry.groups) {
        if (materials[group.materialIndex].name !== 'Bulb') continue;
        for (let i = group.start; i < group.start + group.count; i++) {
          const key = wear.getZ(i);
          if (!bulbs.has(key)) bulbs.set(key, new THREE.Box3());
          bulbs.get(key).expandByPoint(new THREE.Vector3().fromBufferAttribute(position, i));
        }
      }
    }
    geometry.userData.bulbs = [...bulbs.values()].map(box => box.getCenter(new THREE.Vector3()));
    if (geometry.attributes.color) {
      geometry.setAttribute('wearMask', geometry.attributes.color);
      geometry.deleteAttribute('color');
    }
    consolidate(geometry, materials.length);
    // Rebuild the baubles as round polished glass after scaling the fir.
    // FBX interleaves the triangles, so group them by shared positions.
    const glass = geometry.groups.find(group => materials[group.materialIndex].name === 'Glass');
    if (glass) {
      const vertex = new THREE.Vector3();
      const byPosition = new Map();
      const sets = [];
      function root(index) {
        while (sets[index] !== index) {
          sets[index] = sets[sets[index]];
          index = sets[index];
        }
        return index;
      }
      for (let i = 0; i < glass.count; i += 3) {
        const face = i / 3;
        sets.push(face);
        for (let j = 0; j < 3; j++) {
          vertex.fromBufferAttribute(geometry.attributes.position, geometry.index.getX(glass.start + i + j));
          const key = vertex.toArray().map(component => Math.round(component * 1e5)).join('/');
          if (byPosition.has(key)) sets[root(face)] = root(byPosition.get(key));
          else byPosition.set(key, face);
        }
      }
      const components = new Map();
      for (let i = 0; i < glass.count; i++) {
        const part = root(Math.floor(i / 3));
        if (!components.has(part)) components.set(part, new THREE.Box3());
        const index = geometry.index.getX(glass.start + i);
        components.get(part).expandByPoint(vertex.fromBufferAttribute(geometry.attributes.position, index));
      }
      const balls = [];
      for (const bounds of components.values()) {
        const radius = (bounds.max.y - bounds.min.y) / 2;
        if (radius > 0.2 || radius < 0.012) throw new Error('Invalid ornament size ' + radius);
        balls.push({ centre: bounds.getCenter(new THREE.Vector3()), radius });
      }
      geometry.userData.balls = balls;
      const needles = geometry.groups.find(group => materials[group.materialIndex].name === 'Needles');
      const core = new THREE.BufferGeometry();
      for (const [key, data] of Object.entries(geometry.attributes)) core.setAttribute(key, data);
      core.setIndex(new THREE.BufferAttribute(geometry.index.array.slice(needles.start, needles.start + needles.count), 1));
      core.computeBoundingBox();
      models.set(names[index] + '_boughs', { geometry: core, slots: ['Needles'] });
      geometry.groups = geometry.groups.filter(group => group !== glass);
    }
    geometry.computeBoundingBox();
    models.set(names[index], { geometry, slots: materials.map(material => material.name) });
  });
  return models;
}

const slots = {
  Gold: surface.dish, Gold_Rim: surface.edge, Gold_Thread: surface.thread, Brass: surface.bronze,
  Wood: surface.oak, Soil: surface.black, Bark: surface.dark, Wire: surface.iron, Iron: surface.iron,
  Needles: surface.needles, Needles_Fallen: surface.fir, Glass: surface.bauble,
  Bulb: surface.lights, Pewter: surface.silver, Tin: surface.silver, Silver: surface.silver,
  Steel: surface.silver, Linen: surface.cloth, Ribbon: surface.velvet, Cord: surface.bronze,
  Paper: surface.velvet, Paper_Ends: surface.cloth, Food_Apple: surface.apple,
  Food_Orange: surface.citrus, Food_Crust: surface.crust, Food_Pear: surface.pear,
  Food_Nut: surface.rail, Food_Stem: surface.dark, Food_Grape: surface.grape, Food_Kernel: surface.crust,
  Food_Skin: surface.roast, Food_Bread: surface.crust, Food_Potato: surface.crust, Food_Bone: surface.meal,
  Food_Crumb: surface.crust, Wax: surface.wax, Wick: surface.black, Ash: surface.black,
  Stone: surface.carving, Ember: surface.ember, Leaves: surface.fir, Berries: surface.ruby,
  Food_Filling: surface.apple, Flame: surface.flame,
};

const ball = new THREE.SphereGeometry(1, 20, 12);
const up = new THREE.Vector3(0,1,0);
export function placeProps(scene, models, solids, put) {
  const lamps = [], instances = new Map(), firTips = new Map();
  function place(name, group, origin, scale = [1, 1, 1], angle = 0) {
    const { geometry } = models.get(name);
    const matrix = new THREE.Matrix4().compose(
      new THREE.Vector3(...toThree(origin)),
      new THREE.Quaternion().setFromAxisAngle(up, THREE.MathUtils.degToRad(angle)),
      new THREE.Vector3(...toThree(scale)));
    if (!instances.has(name)) instances.set(name, []);
    instances.get(name).push(matrix);
    for (const local of geometry.userData.bulbs ?? []) lamps.push(local.clone().applyMatrix4(matrix));
    if (geometry.userData.balls?.length) {
      const shoots = models.get(name + '_boughs').geometry;
      const tips = [];
      const seen = new Set();
      for (const index of shoots.index.array) {
        if (shoots.attributes.uv.getY(index) < .98) continue;
        const tip = new THREE.Vector3().fromBufferAttribute(shoots.attributes.position, index).applyMatrix4(matrix);
        const distance = Math.hypot(tip.x-origin[0], tip.z-origin[1]);
        const fraction = tip.y / (name==='tree_9m' ? 9 : 4.5);
        if(fraction<.108 || fraction>.936 || distance<(1-fraction)*(name==='tree_9m'?1.5:.48)) continue;
        // A single tip can be shared by two faces in the original model.
        const key = tip.toArray().map(value => Math.round(value*95)).join('/');
        if (!seen.has(key)) tips.push(tip);
        seen.add(key);
      }
      firTips.set(origin.slice(0,2).join('/'),tips);
    }
    for (const { centre, radius } of geometry.userData.balls ?? []) {
      const p = centre.clone().applyMatrix4(matrix);
      const size = radius * Math.min(scale[0],scale[2]);
      p.y += radius * scale[2] - size;
      put(ball, surface.bauble, [p.x,p.z,p.y], [size,size,size]);
    }
    // The clearance exporter uses a capsule for every floating candle.
    if (group !== 'floating' && group !== 'flame') solids.push({ group, geometry, matrix });
  }
  function bake() {
    for (const [name, matrices] of instances) {
      const { geometry, slots: labels } = models.get(name);
      const materials = labels.map(label => slots[label] ?? surface.carving);
      const mesh = new THREE.InstancedMesh(geometry, materials.length === 1 ? materials[0] : materials, matrices.length);
      matrices.forEach((matrix, i) => mesh.setMatrixAt(i, matrix));
      if (name.startsWith('tree_lights')) mesh.userData.pass = 'keep';
      if (name === 'candle_flame') mesh.userData.pass = 'hide';
      mesh.name = name;
      scene.add(mesh);
    }
  }

  // A short run of full-size service pieces for the low pass. Stagger the
  // candles across the camera path rather than lifting them out of shot.
  const onTable = (name, x, y, angle = 0, group = 'feast') =>
    place(name, group, [x, y, TABLE.top], [1, 1, 1], angle);
  onTable('goblet', 6.16, 1.40, 25, 'hero');
  onTable('cracker', 6.41, 1.62, -33, 'cracker');
  onTable('cracker', 7.14, 1.31, 21, 'cracker');
  onTable('plate', 6.36, 1.18);
  onTable('plate', 6.67, 1.84);
  onTable('pie', 6.92, 1.61);
  onTable('fruit_bowl', 7.58, 1.55, 12);
  onTable('bread', 8.01, 1.52);
  onTable('roast_bird', 8.69, 1.57, -7);
  onTable('jug', 9.29, 1.18, 16);
  onTable('cracker', 9.47, 1.67, 32, 'cracker');
  onTable('fruit_bowl', 10.38, 1.53);
  onTable('roast_bird', 11.32, 1.63);
  const sticks = [[7.25, 1.045], [8.42, 1.96], [9.69, 1.06], [10.81, 1.89]];
  for (const [x, y] of sticks) {
    onTable('candlestick', x, y, 0, 'table candle');
    place('candle_mid', 'table candle', [x, y, TABLE.top + 0.205]);
  }

  for (const [x, y, model, width, height] of TREES) {
    const treeGroup = x === 14 ? 'orbit tree' : 'tree';
    // The star in the original mesh faces +Z in Three coordinates.
    const yaw = x === 37 ? -90 : (y > 0 ? 180 : 0);
    for (const prefix of ['tree_', 'tree_lights_']) {
      place(prefix + model, treeGroup, [x, y, 0], [width, width, height], yaw);
    }
    // A second, staggered set of inner boughs closes the gaps between whorls.
    place('tree_' + model + '_boughs', treeGroup, [x,y,0.075], [width * 0.89,width * 0.89,height * 0.954], yaw + 37);
  }
  place('brazier', 'brazier', [15.75, 5.86, 2.02]);
  place('wreath', 'wreath', [24, 6.30, 2.01], [1, 1, 1], 180);
  place('crest', 'crest', [24, 6.16, 2.38], [0.64, 0.64, 0.64], 180);
  for (const sign of [-1, 1]) {
    const angle = sign > 0 ? 180 : 0;
    for (const x of [7.875, 13.125, 18.375, 28.875, 34.125]) {
      place('swag', 'swag', [x, sign * 6.32, 5.44], [1.40, 1, 1], angle);
    }
    for (const x of [13.125, 19.87, 28.875, 34.125]) {
      const near = x === 19.87;
      place('banner', 'banner', [x, sign * 6.49, near ? 8.11 : 9.20], [0.86, 1, near ? 0.65 : 0.84], angle);
    }
  }
  place('fallen_needles', 'hearth', [25.42, 6.07, 1.991]);
  place('fallen_needles', 'hearth', [22.49, 6.12, 1.992], [1, 1, 1], 180);
  return { sticks, lamps, place, bake, firTips };
}
