import * as THREE from 'three';
import { finishes as material } from './finishes.js';
import { dressArchitecture, dressHearth } from './masonry.js';
import { setTables, dressFestoon, mantle } from './feast.js';
import { dressNearFir } from './ornament.js';
import { CANDLE, hangCandles, ROOM } from './layout.js';
import { toThree } from './main.js';
import { placeProps } from './props.js';
import { effects } from './effects.js';

const up = new THREE.Vector3(0, 1, 0);
const vector = coords => new THREE.Vector3(...toThree(coords));
const unitBox = new THREE.BoxGeometry();
const drum = new THREE.CylinderGeometry(0.5, 0.5, 1, 12);
// Goblet profile in metres, including its hollow bowl and rim.
const cup = new THREE.LatheGeometry([
  [0, 0], [0.043, 0], [0.044, 0.006], [0.017, 0.014], [0.008, 0.024],
  [0.008, 0.066], [0.016, 0.074], [0.011, 0.083], [0.037, 0.092],
  [0.052, 0.113], [0.058, 0.171], [0.061, 0.183], [0.062, 0.19],
  [0.057, 0.19], [0.048, 0.119], [0, 0.1],
].map(pair => new THREE.Vector2(...pair)), 20);
const torus = new THREE.TorusGeometry(0.44, 0.06, 6, 28);
const starShape = new THREE.Shape();
for (let i = 0; i < 16; i++) {
  const angle = Math.PI * i / 8;
  const radius = i % 2 ? 0.21 : i % 4 ? 0.37 : 0.5;
  const point = [Math.sin(angle) * radius, Math.cos(angle) * radius];
  if (i === 0) starShape.moveTo(...point);
  else starShape.lineTo(...point);
}
starShape.closePath();
const star = new THREE.ShapeGeometry(starShape);
const faceDoor = new THREE.Quaternion().setFromAxisAngle(up, -Math.PI / 2);

const plain = new THREE.Quaternion();

// All primitives are in hall coordinates. Batch by geometry and material so
// the camera and the clearance test share the same instance transforms.
export function buildHall(scene, models, ratio = 1) {
  const batches = new Map();
  const solids = [];
  let group = 'architecture';
  function put(geometry, material, centre, size, rotation = plain) {
    const key = geometry.id + '/' + material.id;
    if (!batches.has(key)) batches.set(key, { geometry, material, matrices: [] });
    const matrix = new THREE.Matrix4().compose(vector(centre), rotation, vector(size));
    batches.get(key).matrices.push(matrix);
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    solids.push({ group, geometry, matrix });
  }
  const box = (material, centre, size) => put(unitBox, material, centre, size);
  function beam(material, start, end, width, thickness = width) {
    const delta = vector(end).sub(vector(start));
    const size = [width, thickness, delta.length()];
    const centre = start.map((value, i) => (value + end[i]) / 2);
    put(unitBox, material, centre, size, new THREE.Quaternion().setFromUnitVectors(up, delta.normalize()));
  }
  function arch(material, place, half, spring, rise, width) {
    // Two flanks with a pointed meeting, in either a side wall or the gable.
    const segments = 7;
    for (const sign of [-1, 1]) {
      const sample = t => place(sign * half * (1 - t * t), spring + rise * t * (1.43 - 0.43 * t));
      for (let i = 0; i < segments; i++) beam(material, sample(i / segments), sample((i + 1) / segments), width);
    }
  }

  const { length, halfWidth, wall, ridge, bays, bay } = ROOM;
  const sconces = [];
  const tableWicks = [];
  box(material.floor, [length / 2, 0, -0.1], [length, halfWidth * 2, 0.2]);
  box(material.stone, [-0.2, 0, ridge / 2], [0.4, halfWidth * 2, ridge]);
  box(material.dark, [0.03, 0, 2.5], [0.1, 4, 5]);
  for (const sign of [-1, 1]) {
    const side = sign * halfWidth;
    // Longitudinal purlins establish direction during the upper turn.
    for (const offset of [1.5, 3, 4.5, 6]) {
      const z = ridge - (ridge - wall) * offset / halfWidth;
      box(material.dark, [length / 2, sign * offset, z - 0.27], [length, 0.19, 0.22]);
    }
    box(material.stone, [length / 2, side + sign * 0.2, wall / 2], [length, 0.4, wall]);
    beam(material.oak, [length / 2, side, wall], [length / 2, 0, ridge], length, 0.18);
    box(material.oak, [length / 2, side * 0.99, 1], [length, 0.1, 2]);
    for (let i = 1; i <= bays; i++) {
      const x = i * bay;
      const rim = side - sign * 0.21;
      box(material.pier, [x, rim, 5.25], [0.52, 0.44, 10.5]);
      box(material.pier, [x, rim, 0.37], [0.78, 0.67, 0.74]);
      box(material.pier, [x, rim, 6.64], [0.72, 0.65, 0.32]);
      arch(material.pier, (along, z) => [x - bay / 2 + along, rim, z], 2.38, 6.75, 3.53, 0.24);
      const besideHearth = sign > 0 && (i === 4 || i === 5);
      if (!besideHearth && i < bays && !(sign === 1 && i === 3)) {
        const flameY = side * .86;
        beam(material.iron,[x,rim,2.12],[x,flameY,2.66],.083);
        beam(material.iron,[x,rim,2.55],[x,flameY,2.72],.096);
        put(drum, material.iron, [x, flameY, 2.74], [.52, .52, .2]);
        put(drum, material.bronze, [x, flameY, 2.82], [.541, .541, .042]);
        put(drum, material.ember, [x, flameY, 2.848], [.484, .484, .031]);
        sconces.push([x,flameY,2.86]);
      }
      group = 'truss';
      const rail = (y, z) => [x, sign * y, z];
      beam(material.dark, rail(6.57, 10.7), rail(0, 17.61), 0.32, 0.4);
      beam(material.dark, rail(6.51, 7.2), rail(4.28, 10.36), 0.27);
      beam(material.oak, rail(6.65, 10.3), rail(3.73, 10.3), 0.48);
      beam(material.dark, rail(4.21, 9.77), rail(4.21, 13.13), 0.33);
      beam(material.oak, rail(4.2, 10.5), rail(2.4, 13.43), 0.29);
      beam(material.dark, rail(3.65, 13.6), rail(0, 13.6), 0.27, 0.36);
      group = 'architecture';
    }
  }

  // The glass occupies a real opening, with transoms and three lancets.
  const gable = length - 0.14;
  const sill = 1.0, apex = sill + 12, spring = 8.45;
  for (const sign of [-1, 1]) {
    box(material.stone, [length, sign * 5.125, 9], [0.32, 3.25, 18]);
    box(material.pier, [gable, sign * 3.5, (sill + spring) / 2], [0.45, 0.32, spring - sill]);
  }
  box(material.stone, [length, 0, sill / 2], [0.32, 7, sill]);
  box(material.stone, [length, 0, (apex + ridge) / 2], [0.32, 7, ridge - apex]);
  box(material.glass, [length + 0.1, 0, (sill + apex) / 2], [0.04, 7, 12]);
  for (const z of [sill, 3.85, 6.62, spring]) box(material.oak, [gable, 0, z], [0.24, 7, 0.14]);
  for (const sign of [-1, 1]) {
    for (const y of [1.76, 2.92]) {
      const half = 0.47;
      for (const z of [2.46, 5.21, 7.53]) {
        const rise = z < 7 ? 1.35 : 0.9;
        for (const edge of [-1, 1]) {
          const midpoint = [gable + 0.04, sign * y + half * edge, z];
          for (const end of [-1, 1]) beam(material.oak, midpoint, [gable + 0.04, sign * y, z + rise * end], 0.039);
        }
      }
    }
  }
  const gablePoint = (y, z) => [gable, y, z];
  arch(material.pier, gablePoint, 3.5, spring, apex - spring, 0.36);
  for (const sign of [-1, 1]) {
    const corner = new THREE.Shape();
    corner.moveTo(sign * 3.5, spring);
    corner.lineTo(sign * 3.5, apex);
    for (let i = 7; i >= 0; i--) {
      const t = i / 7;
      corner.lineTo(sign * 3.5 * (1 - t * t), spring + (apex - spring) * t * (1.43 - 0.43 * t));
    }
    put(new THREE.ShapeGeometry(corner), material.stone, [length, 0, 0], [1, 1, 1], faceDoor);
  }
  for (let i = -4; i <= 4; i++) {
    if (i % 3 !== 0) box(material.oak, [gable, i * 7 / 9, (spring + sill) / 2], [0.21, 0.086, spring - sill]);
  }
  for (const i of [-1, 0, 1]) {
    const y = i * 7 / 3;
    const crown = i === 0 ? 11.05 : 10.1;
    arch(material.pier, (dy, z) => gablePoint(y + dy, z), 7 / 6, spring, crown - spring, 0.15);
    if (i) box(material.pier, [gable, y / 2, (spring + sill) / 2], [0.29, 0.19, spring - sill]);
  }
  put(torus, material.pier, [gable, 0, 11.64], [1.22, 1.22, 1.22], faceDoor);
  put(star, material.oak, [gable - 0.02, 0, 11.64], [1, 1, 1], faceDoor);

  group = 'hearth';
  box(material.black, [24, 6.55, 1], [5, 0.25, 2]);
  box(material.stone, [24, 6.52, 4.35], [4.7, 0.42, 4.7]);
  for (const side of [-1, 1]) {
    box(material.pier, [24 + side * 2.04, 6.34, 0.97], [0.69, 0.82, 1.94]);
    box(material.oak, [24 + side * 2.04, 6.31, 1.78], [0.83, 0.95, 0.18]);
  }
  box(material.pier, [24, 6.25, 1.86], [5, 1, 0.26]);
  box(material.stone, [24, 6.2, 0.08], [5, 1.1, 0.16]);
  const construction = { put, box, beam, arch };
  dressHearth(construction);
  group = 'tracery';
  dressArchitecture(construction);
  group = 'ornaments';
  const { sticks, lamps, place, bake, firTips } = placeProps(scene, models, solids, put);
  dressNearFir({ put,beam,lamps });
  group = 'festoon';
  dressFestoon({ put, beam, lamps, firTips });
  group = 'mantle';
  mantle({ put, beam, place, lamps, tableWicks });
  group = 'table';
  setTables({ ...construction, place, cup, sticks, tableWicks });
  const candles = hangCandles();
  for (const [x,y,z] of candles) {
    place('candle_mid','floating',[x,y,z-CANDLE.height]);
  }
  for (const [x,y,z] of [...candles,...tableWicks]) {
    place('candle_flame','flame',[x,y,z-.021]);
  }
  bake();
  for (const { geometry, material: finish, matrices } of batches.values()) {
    const mesh = new THREE.InstancedMesh(geometry, finish, matrices.length);
    matrices.forEach((matrix, i) => mesh.setMatrixAt(i, matrix));
    if (finish === material.lights || finish === material.glass || finish === material.ember) {
      mesh.userData.pass = 'keep';
    }
    mesh.name = finish.name;
    scene.add(mesh);
  }
  const animate = effects(scene, { candles, lamps, sconces, tableWicks, ratio });
  const metrics = { solidInstances: solids.length, floatingCandles: candles.length,
    treeAndFestoonBulbs: lamps.length, tableAndMantelCandles: tableWicks.length, hearths: sconces.length + 2,
    upperLanterns: 2*(bays-1), candleFlames: candles.length+tableWicks.length,
    instancedTriangles: scene.children.reduce((total, item)=>{
      if (!item.isInstancedMesh) return total;
      const { groups, index, attributes }=item.geometry;
      const count=groups.length ? groups.reduce((sum, group)=>sum+group.count,0) : index?.count??attributes.position.count;
      return total+item.count*count/3;
    },0) };
  return { solids, candles, animate, metrics };
}
