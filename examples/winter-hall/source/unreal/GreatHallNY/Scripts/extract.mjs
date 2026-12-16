// Run in the studio root. Transfer the actual triangle buffers and lights. No plates.
import { mkdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import * as THREE from 'three';
import { buildHall } from '../../../threejs/great-hall-ny/previz/hall.js';
import { loadProps } from '../../../threejs/great-hall-ny/previz/props.js';
import { finishes, lighting } from '../../../threejs/great-hall-ny/previz/finishes.js';

const base = 'renders/great-hall-ny/hall/build';
const target = base + '/meshes';
mkdirSync(target, { recursive: true });
const world = new THREE.Scene();
const hall = buildHall(world, await loadProps());
hall.animate(0);
world.updateMatrixWorld(true);
const names = new Map(Object.entries(finishes).map(([key, material]) => [material, key]));
const surfaces = Object.fromEntries([...names].map(([material, key]) => {
  const { pigment, roughness, metalness, glow } = material.uniforms;
  return [key, { label: material.name, group: Object.keys(material.defines)[0].slice(4),
    pigment: pigment.value.toArray(), rough: roughness.value, metal: metalness.value, glow: glow.value }];
}));
const palette = Object.fromEntries(['warm','cold','navy','fireTone','glint','gilding'].map(
  key => [key, lighting[key].value.toArray()]));
const sum = bytes => createHash('sha256').update(bytes).digest('hex');
const meshes = [];
const fires = [];

const batchLimit = 82000;
const particles = {};
const noise = lighting.matter.value.image;
writeFileSync(base + '/weather.rgba', noise.data);

// A glTF right-handed Y-up vector passes into UE's Interchange as (x,z,y)*100.
// UV1 is reserved for Unreal's lightmap generator. Other UVs store authored
// per-vertex data unquantised, including the original Blender wear channels.
function store(name, material, transformList, columns, indices) {
  const accessors = [], bufferViews = [], blobs = [], attributes = {};
  let cursor = 0;
  for (const [column, raw] of [...Object.entries(columns), ['indices', indices]]) {
    const indexed = column === 'indices';
    const values = indexed ? Uint32Array.from(raw) : Float32Array.from(raw);
    const stride = indexed ? 1 : column.startsWith('TEXCOORD') ? 2 : 3;
    const desc = { bufferView: blobs.length, componentType: indexed ? 5125 : 5126,
      count: values.length / stride, type: indexed ? 'SCALAR' : 'VEC' + stride };
    if (column === 'POSITION') {
      desc.min = [Infinity,Infinity,Infinity];
      desc.max = [-Infinity,-Infinity,-Infinity];
      for (let i = 0; i < values.length; i++) {
        desc.min[i%3] = Math.min(desc.min[i%3],values[i]);
        desc.max[i%3] = Math.max(desc.max[i%3],values[i]);
      }
      if (!desc.min.every(Number.isFinite)) throw Error('Non-finite position in ' + name);
    }
    if (!indexed) attributes[column] = blobs.length;
    accessors.push(desc);
    bufferViews.push({buffer:0,byteOffset:cursor,byteLength:values.byteLength,target:indexed?34963:34962});
    cursor += values.byteLength;
    blobs.push(Buffer.from(values.buffer));
  }
  const doc = { asset:{version:'2.0',generator:'Solstice mesh transfer'}, scene:0,
    scenes:[{nodes:[0]}], nodes:[{mesh:0,name}], meshes:[{name,
    primitives:[{attributes,indices:blobs.length-1,mode:4}]}], buffers:[{byteLength:cursor}],bufferViews,accessors };
  const content = JSON.stringify(doc);
  const header = Buffer.from(content + ' '.repeat((4-content.length%4)%4));
  const integers = (...nums) => Buffer.from(new Uint32Array(nums).buffer);
  const bytes=Buffer.concat([integers(0x46546c67,2,28+header.length+cursor,header.length,0x4e4f534a),
    header,integers(cursor,0x004e4942),...blobs]);
  writeFileSync(target+'/'+name+'.glb', bytes);
  meshes.push({name,material,digest:sum(bytes),actors:transformList,triangles:indices.length/3});
}
function buffers() {
  return { POSITION:[], NORMAL:[], TEXCOORD_0:[], TEXCOORD_1:[],
    TEXCOORD_2:[], TEXCOORD_3:[], TEXCOORD_4:[], TEXCOORD_5:[] };
}
function axis(vector) { return [vector.x,vector.z,vector.y]; }
function actor(matrix) {
  const point = new THREE.Vector3(), scale = point.clone(), quaternion = new THREE.Quaternion();
  matrix.decompose(point,quaternion,scale);
  return { pos:axis(point.multiplyScalar(100)), rotation:[-quaternion.x,-quaternion.z,-quaternion.y,quaternion.w], scale:axis(scale) };
}
const identity = new THREE.Matrix4();
const byMaterial = new Map();
const append = (key,record) => {
  if (!byMaterial.has(key)) byMaterial.set(key,[]);
  byMaterial.get(key).push(record);
};
for (const shape of world.children.filter(item=>item.isInstancedMesh)) {
  const geometry = shape.geometry, slots = Array.isArray(shape.material);
  const ranges = slots ? geometry.groups : [
    {start:0,count:geometry.index?.count??geometry.attributes.position.count,materialIndex:0}];
  const matrices = Array.from({length:shape.count},(_,i)=>{
    const matrix = new THREE.Matrix4();
    shape.getMatrixAt(i,matrix);
    return matrix.premultiply(shape.matrixWorld);
  });
  for (const range of ranges) {
    const material = names.get(slots ? shape.material[range.materialIndex] : shape.material);
    if (!material) throw Error(shape.name+' lost slot '+range.materialIndex);
    // Keep the largest repeated props independently editable in the level.
    const shared = range.count/3>1150 && matrices.length>1 && matrices.length<=110;
    if (shared) {
      const key=shape.name.replace(/[^a-zA-Z0-9_]/g,'')+'_'+material+'_'+range.materialIndex;
      append(key,{geometry,range,material,matrix:identity,actors:matrices.map(actor)});
    } else {
      for(const matrix of matrices) append(material,{geometry,range,matrix,material});
    }
  }
}

function solid(batch, columns, indices) {
  const {geometry,range,matrix}=batch;
  const {position,normal,uv,wearMask}=geometry.attributes;
  const rotation = new THREE.Matrix3().getNormalMatrix(matrix);
  const translation = new THREE.Vector3().setFromMatrixPosition(matrix);
  const offset = translation.dot(new THREE.Vector3(.75487,.43863,.94133));
  const variation = offset-Math.floor(offset);
  const reversed = matrix.determinant() < 0;
  const remap = new Map();
  const point = new THREE.Vector3(), direction = new THREE.Vector3();
  for (let j = 0; j < range.count; j++) {
    const offset = range.start + j + (reversed ? [0,1,-1][j%3] : 0);
    const source = geometry.index?.getX(offset)??offset;
    if (!remap.has(source)) {
      remap.set(source,columns.POSITION.length/3);
      point.fromBufferAttribute(position,source);
      direction.fromBufferAttribute(normal,source).applyNormalMatrix(rotation);
      columns.TEXCOORD_0.push(uv?.getX(source)??point.x,uv?.getY(source)??point.z);
      columns.TEXCOORD_1.push(0,0);
      columns.TEXCOORD_2.push(point.x,point.z);
      columns.TEXCOORD_3.push(point.y,variation);
      columns.TEXCOORD_4.push(wearMask?.getX(source)??0,wearMask?.getY(source)??0);
      columns.TEXCOORD_5.push(wearMask?.getZ(source)??0,0);
      point.applyMatrix4(matrix);
      columns.POSITION.push(point.x,point.y,point.z);
      columns.NORMAL.push(direction.x,direction.y,direction.z);
    }
    indices.push(remap.get(source));
  }
}
for (const [label,records] of byMaterial) {
  let part=0, columns=buffers(), indices=[];
  records.sort((a,b)=>a.matrix.elements[12]-b.matrix.elements[12]);
  const flush=()=>{
    if (!indices.length) return;
    store('SM_'+label+'_'+part++, records[0].material, records[0].actors??[actor(identity)], columns,indices);
    columns=buffers(); indices=[];
  };
  for(const record of records) {
    if(indices.length+record.range.count>batchLimit*3) flush();
    solid(record,columns,indices);
  }
  flush();
}
// The second pass adds a hand-modelled chime detail to the wall.
const {chimes}=await import('./chimes.mjs');
const bells=new Map();
chimes(record=>{
  if(!bells.has(record.material)) bells.set(record.material,{columns:buffers(),indices:[]});
  const bucket=bells.get(record.material);
  solid(record,bucket.columns,bucket.indices);
});
for (const [key,{columns,indices}] of bells) {
  store('SM_Chime_'+key,key,[actor(identity)],columns,indices);
}
// Real volume bounds for the ray marcher. Hit point is interpolated in
// unit-cube coordinates while scene depth and occlusion remain in world space.
{
  const columns=buffers(), indices=[];
  for(const mesh of world.children.filter(child=>child.name.startsWith('Fire volume '))) {
    const index=columns.POSITION.length/3;
    const { position, normal, uv }=mesh.geometry.attributes;
    const {sourceID,rows}=mesh.material.uniforms;
    fires.push({origin:axis(mesh.position),extent:axis(mesh.scale),rows:rows.value});
    for(let i=0;i<position.count;i++) {
      const point=new THREE.Vector3().fromBufferAttribute(position,i);
      columns.TEXCOORD_0.push(uv.getX(i),uv.getY(i));
      columns.TEXCOORD_1.push(0,0);
      columns.TEXCOORD_2.push(point.x,point.z);
      columns.TEXCOORD_3.push(point.y,sourceID.value);
      columns.TEXCOORD_4.push(mesh.scale.x,mesh.scale.z);
      columns.TEXCOORD_5.push(mesh.scale.y,rows.value);
      columns.POSITION.push(...point.applyMatrix4(mesh.matrixWorld).toArray());
      columns.NORMAL.push(normal.getX(i),normal.getY(i),normal.getZ(i));
    }
    for(const vert of mesh.geometry.index.array) indices.push(index+vert);
  }
  store('SM_Embers','fireVolume',[actor(identity)],columns,indices);
}
let ribbon=0;
for (const cloud of world.children.filter(child=>child.isPoints)) {
  const columns=buffers(),indices=[];
  const { position,seed,hearth,randomness,stamp }=cloud.geometry.attributes;
  const kind=cloud.name==='Trailing sparks' ? ['EMBERTRAIL','ICETRAIL'][ribbon++] :
    (cloud.name||(['WICK','BULB','TABLE'][Object.keys(particles).filter(k=>['WICK','BULB','TABLE'].includes(k)).length]));
  const random = seed??randomness;
  particles[kind]={ count:position.count };
  if (stamp) {
    const {interval,life,scale,colour}=cloud.material.uniforms;
    Object.assign(particles[kind],{interval:interval.value.toArray(),life:life.value,scale:scale.value,colour:colour.value.toArray()});
  }
  // Small non-degenerate grids keep import stable. The shader rotates
  // and expands each cell in camera space and moves it through the volume.
  const halfSide=.015;
  for(let i=0;i<position.count;i++){
    const centre=new THREE.Vector3().fromBufferAttribute(position,i);
    const home=axis(centre);
    const base=i*4;
    for(const [u,v] of [[0,0],[1,0],[1,1],[0,1]]) {
      columns.POSITION.push(centre.x,centre.y+(2*v-1)*halfSide,centre.z+(2*u-1)*halfSide);
      columns.NORMAL.push(-1,0,0);
      columns.TEXCOORD_0.push(u,v);
      columns.TEXCOORD_1.push(0,0);
      columns.TEXCOORD_2.push(random?.getX(i)??0,random?.getY(i)??0);
      columns.TEXCOORD_3.push(random?.getZ(i)??0,random?.getW(i)??0);
      columns.TEXCOORD_4.push(stamp?.getX(i)??hearth?.getX(i)??0,hearth?.getY(i)??0);
      columns.TEXCOORD_5.push(home[0],home[1]);
      (columns.TEXCOORD_6??=[]).push(home[2],0);
    }
    indices.push(base,base+1,base+2,base,base+2,base+3);
  }
  store('SM_FX_'+kind,kind,[actor(identity)],columns,indices);
}
const total=meshes.filter(m=>!particles[m.material]&&m.material!=='fireVolume').reduce((n,m)=>n+m.triangles*m.actors.length,0);
const additions=meshes.filter(m=>m.name.startsWith('SM_Chime_')).reduce((n,m)=>n+m.triangles,0);
if (total-additions!==hall.metrics.instancedTriangles) throw Error('Incomplete geometry '+total);
const report={metrics:{...hall.metrics,additionalChimes:additions,total},palette,surfaces,meshes,fires,particles};
writeFileSync(base+'/scene.json',JSON.stringify(report,null,2)+'\n');
console.log('Transferred',total,'solid triangles,',meshes.length,'buffers,',meshes.reduce((n,m)=>n+m.actors.length,0),'actors',particles);
