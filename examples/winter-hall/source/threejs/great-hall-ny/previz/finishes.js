import * as THREE from 'three';
import { TOKENS } from '../../shared/tokens.js';
import { mulberry32 } from '../../shared/prng.js';
import { hallVertex, hallFragment } from './surfaces.js';

const { color, pass } = TOKENS;
const mapResolution = 512;
const fieldSeed = 142124;
const tint = (name, strength = 1) => new THREE.Color(name).multiplyScalar(strength);
const blend = (base, addition, fraction) => tint(base).lerp(tint(addition), fraction);

// Four continuous, repeatable noise fields. The first three octaves describe
// the block, streak and pore scales. Alpha is an independent grain sample.
function weathering() {
  const random = mulberry32(fieldSeed);
  const side = mapResolution;
  const pixels = new Uint8Array(side * side * 4);
  const cells = new Float32Array(side * side);
  const smooth = value => value * value * (3 - 2 * value);
  for (const [channel, period] of [8, 32, 128, side].entries()) {
    for (let i = 0; i < period ** 2; i++) cells[i] = random();
    const get = (x, y) => cells[(y % period) * period + x % period];
    for (let y = 0; y < side; y++) {
      const fy = y * period / side;
      const iy = Math.floor(fy), ty = smooth(fy - iy);
      for (let x = 0; x < side; x++) {
        const fx = x * period / side;
        const ix = Math.floor(fx), tx = smooth(fx - ix);
        const first = (1 - tx) * get(ix, iy) + tx * get(ix + 1, iy);
        const next = (1 - tx) * get(ix, iy + 1) + tx * get(ix + 1, iy + 1);
        pixels[(y * side + x) * 4 + channel] = Math.round(255 * (first * (1 - ty) + next * ty));
      }
    }
  }
  const map = new THREE.DataTexture(pixels, side, side);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.magFilter = THREE.LinearFilter;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

export const lighting = {
  matter: { value: weathering() },
  roomMap: { value: null },
  probeReady: { value: 0 },
  canopyMap: { value: null },
  canopyTransform: { value: new THREE.Matrix4() },
  seconds: { value: 0 },
  energy: { value: 1 },
  wave: { value: -10 },
  flare: { value: 0 },
  warm: { value: tint(color.candle) },
  cold: { value: tint(color.moon) },
  navy: { value: tint(color.night) },
  fireTone: { value: tint(color.ember) },
  glint: { value: tint(color.linen) },
  gilding: { value: tint(color.gold) },
};

// Burgundy is the red part of ember with a small blue component from night.
// Material pigments stay in linear space until the film pass.
const wine = tint(color.ember).multiply(tint(color.ember)).lerp(tint(color.night), 0.15);
const chestnut = tint(color.stone).multiply(tint(color.candle).lerp(tint(color.linen),.36));
const pine = blend(color.pine, color.stone, 0.028);
function finish(label, family, base, roughness, metallic = 0, output = 0) {
  const result = new THREE.ShaderMaterial({
    name: label, defines: { ['USE_' + family]: 1 },
    uniforms: {
      ...lighting, pigment: { value: base }, roughness: { value: roughness },
      metalness: { value: metallic }, glow: { value: output },
    },
    vertexShader: hallVertex, fragmentShader: hallFragment,
    side: THREE.DoubleSide, toneMapped: false,
  });
  result.defaultAttributeValues.wearMask = [0, 0, 0];
  return result;
}

const wood = (label, factor) => finish(label, 'WOOD', chestnut.clone().multiplyScalar(factor), 0.55);
const stone = (label, factor) => finish(label, 'STONE', tint(color.stone, factor), 0.88);
const metal = (label, base, roughness, metallic = 0.96) => finish(label, 'METAL', base, roughness, metallic);
const paint = (label, base, roughness = 0.56) => finish(label, 'PAINT', base, roughness);
const fabric = (label, base) => finish(label, 'CLOTH', base, 0.81);
const luminous = (label, base, output) => finish(label, 'LIGHT', base, 0.46, 0.02, output);
export const finishes = {
  stone: stone('Hand-cut limestone', 1.52),
  pier: stone('Dressed limestone', 2.12),
  carving: finish('Fireplace relief', 'CARVING', tint(color.stone, 2.35), 0.71),
  oak: wood('English oak', 0.75), dark: wood('Ebonised oak', 0.28), rail: wood('Oiled oak trim', 1.44),
  floor: finish('Flagstones', 'FLOOR', tint(color.stone, 1.1), 0.53),
  boards: finish('Waxed tabletop', 'BOARD', chestnut.clone().multiplyScalar(1.39), 0.4),
  runner: finish('Damask runner', 'RUNNER', wine.clone().multiplyScalar(0.175), 0.78),
  rug: finish('Knotted aisle rug', 'RUG', wine.clone().multiplyScalar(0.097), 0.87),
  bronze: metal('Recessed bronze', tint(color.gold, 0.45), 0.35, 0.8),
  dish: metal('Gilt service', tint(color.gold, 1.08), 0.21),
  edge: metal('Polished high spots', blend(color.gold, color.linen, 0.27), 0.15),
  silver: metal('Burnished pewter', tint(color.linen, 0.63), 0.32, 0.88),
  iron: metal('Wrought iron', tint(pass.clay, 0.12), 0.46, 0.72),
  black: paint('Charcoal', tint(color.stone, 0.13), 0.91),
  meal: paint('Creamware', tint(color.linen, 0.78), 0.28),
  cloth: fabric('Undyed embroidered linen', tint(color.linen, 0.81)),
  velvet: fabric('Garnet velvet', wine.clone().multiplyScalar(0.38)),
  teal: fabric('Spruce velvet', pine.clone().multiplyScalar(1.8)),
  thread: finish('Gold embroidery', 'CLOTH', tint(color.gold, 0.8), 0.31, 0.63),
  needles: finish('Nordmann fir', 'NEEDLES', pine.clone().multiplyScalar(2.12), 0.68),
  fir: paint('Holly', pine.clone().multiplyScalar(1.4), 0.48),
  spruce: paint('Young spruce tips', blend(color.pine,color.gold,.027).multiplyScalar(2.16),.51),
  glass: finish('Snow beyond leaded glass', 'WINDOW', tint(color.moon), 0.35),
  bauble: finish('Mercury glass', 'BAUBLE', wine, 0.13, 0.85),
  lacquer: finish('Cranberry lacquer','LACQUER',wine.clone().multiplyScalar(.51),.082,.86),
  amber: finish('Ribbed amber glass','LANTERN',blend(color.candle,color.ember,.27),.48,.21,2.9),
  ruby: metal('Ruby glass', wine.clone().multiplyScalar(0.6), 0.16, 0.75),
  wax: finish('Beeswax', 'WAX', tint(color.linen), 0.62),
  lights: luminous('Fairy light filament', blend(color.candle, color.linen, 0.39), 7.3),
  flame: finish('Wax flame','FLAME',tint(color.candle),.29,0,5.2),
  ember: luminous('Coal', tint(color.ember), 2.6),
  crust: finish('Crust', 'FOOD', blend(color.gold, color.ember, 0.29).multiplyScalar(0.62), 0.58),
  roast: finish('Roast', 'FOOD', chestnut.clone().multiplyScalar(2), 0.34),
  apple: paint('Winter apples', wine.clone().multiplyScalar(0.52), 0.32),
  pear: paint('Pears', blend(color.gold, color.pine, 0.55), 0.39),
  grape: paint('Grapes', blend(color.night, wine, 0.085), 0.32),
  citrus: paint('Citrus', tint(color.ember, 0.94), 0.48),
};
