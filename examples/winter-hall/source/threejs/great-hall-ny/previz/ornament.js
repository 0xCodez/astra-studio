import * as THREE from 'three';
import { mulberry32, range } from '../../shared/prng.js';
import { finishes as m } from './finishes.js';

const tau = 2 * Math.PI;
const up = new THREE.Vector3(0,1,0);
const flat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0),Math.PI/2);
const bead = new THREE.SphereGeometry(1,10,7);
const drum = new THREE.CylinderGeometry(1,1,1,32);
const band = new THREE.TorusGeometry(1,.015,7,80);
const ball = new THREE.SphereGeometry(1,80,56);
const loop = new THREE.TorusGeometry(1,.073,7,30);
const seed = 21923;

// A curved spray with a woody centre and several hundred individual
// tapered needles. Build one master in local metres and rotate the copies.
function firSpray() {
  const rng=mulberry32(seed);
  const positions=[];
  function fan(base,direction,width,normal) {
    const lateral=direction.clone().cross(normal).normalize().multiplyScalar(width);
    const root=base.clone().add(lateral);
    const other=base.clone().sub(lateral);
    const tip=base.clone().add(direction);
    const ridge=base.clone().addScaledVector(direction,.45).addScaledVector(normal,width*.61);
    positions.push(...root.toArray(),...other.toArray(),...ridge.toArray(),
      ...root.toArray(),...ridge.toArray(),...tip.toArray(),
      ...ridge.toArray(),...other.toArray(),...tip.toArray());
  }
  function sprig(origin,heading,span,count) {
    const right=heading.clone().cross(up).normalize();
    const top=right.clone().cross(heading);
    const boss=t=>origin.clone().addScaledVector(heading,t*span).addScaledVector(top,span*t*t*.18);
    for (let i=0;i<count;i++) {
      const t=i/count;
      const inclination=range(rng,.18,1.32);
      const direction=heading.clone().multiplyScalar(.28+.57*t+range(rng,-.13,.16))
        .addScaledVector(right,Math.cos(inclination)*(i%2?-1:1))
        .addScaledVector(top,Math.sin(inclination)*.56+range(rng,-.4,.4));
      const needleLength=range(rng,.026,.056)*(1.-.34*t*t);
      const base=boss(t);
      fan(base,direction.normalize().multiplyScalar(needleLength),range(rng,.0011,.00255),top);
      if(i%4===0){
        const segment=boss((i+5)/count).sub(base);
        fan(base,segment,.0029,top);
      }
    }
    return boss;
  }
  const centre=new THREE.Vector3();
  const axis=new THREE.Vector3(0,-.13,-1).normalize();
  const spine=sprig(centre,axis,.285,139);
  for(let i=0;i<11;i++){
    const ratio=.12+i*.074;
    const heading=new THREE.Vector3((i%2?1:-1)*(.95-ratio*.51),range(rng,-.19,.32),-.59).normalize();
    sprig(spine(ratio),heading,.161-.093*ratio,63);
  }
  const result=new THREE.BufferGeometry();
  result.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  result.computeVertexNormals();
  return result;
}
const spray=firSpray();
const centre=[13.952,5.334,2.347];
const scale=.093;

export function dressNearFir({put, beam, lamps}) {
  const rng=mulberry32(seed+1);
  const [cx,cy,cz]=centre;
  const at=(dx,dy,dz)=>[cx+dx,cy+dy,cz+dz];
  const beadAt=(material,point,size)=>put(bead,material,point,[size,size,size]);
  // Recessed behind the bauble. Each secondary branch begins at the main
  // trunk and opens into hooked tips at slightly different heights.
  for(let row=0;row<6;row++){
    const height=1.72+.207*row;
    const radius=.605-(height-1.72)*.199;
    for(let j=0;j<15;j++) {
      const angle=-1.82+3.64*(j+rng()*.63)/15;
      const end=radius*range(rng,.73,1.02);
      const length=Math.max(.027,end-.224);
      const lateral=Math.sin(angle)*length;
      const depth=-Math.cos(angle)*length;
      const z=height+range(rng,-.063,.072);
      const branch=[14+lateral,5.78+depth,z];
      const rotation=new THREE.Quaternion().setFromEuler(
        new THREE.Euler(range(rng,-.39,.17),-angle,range(rng,-.53,.53),'YXZ'));
      beam(m.dark,[14,5.78,z+.072],branch,.009);
      put(spray,j%3?m.fir:m.spruce,branch,[1,1,1],rotation);
    }
  }
  const hook=at(0,0,.194);
  beam(m.dark,[14,5.78,cz+.24],hook,.014);
  for(let i=-2;i<=2;i++){
    const rotation=new THREE.Quaternion().setFromEuler(new THREE.Euler(.08,i*.48,.15*i,'YXZ'));
    put(spray,m.spruce,at(0,.151,.193),[.83,.83,.83],rotation);
  }
  beam(m.thread,hook,at(0,0,.127),.002);
  put(loop,m.edge,at(0,0,.121),[.012,.012,.012]);
  put(drum,m.dish,at(0,0,.099),[.0205,.0205,.021]);
  for(let i=0;i<22;i++){
    const bearing=tau*i/22;
    const dx=.0207*Math.cos(bearing),dy=.0207*Math.sin(bearing);
    beam(m.edge,at(dx,dy,.087),at(dx,dy,.109),.00165);
  }
  for(const h of [.09,.106,.11]) put(band,m.edge,at(0,0,h),[.0217,.0217,.03],flat);
  put(ball,m.lacquer,centre,[scale,scale,scale]);
  // Project raised gilded wires onto the glass sphere. Six medallions with
  // six-fold snowflakes and two scalloped bands turn in the reflections.
  const skin=(angle,latitude,offset=.00064)=>{
    const r=scale+offset;
    return at(r*Math.sin(angle)*Math.cos(latitude),-r*Math.cos(angle)*Math.cos(latitude),r*Math.sin(latitude));
  };
  for(const side of [-1,1]){
    for(const turn of [.55,.63,1.07]){
      const r=Math.cos(turn)*(scale+.00048);
      put(band,m.edge,at(0,0,side*scale*Math.sin(turn)),[r,r,r],flat);
    }
    let previous;
    for(let i=0;i<=144;i++){
      const u=tau*i/144;
      const latitude=side*(.833+.181*Math.cos(u*12));
      const point=skin(u,latitude);
      if(previous)beam(m.dish,previous,point,.00114);
      if(i%12===6)beadAt(m.edge,skin(u,side*.835),.0032);
      previous=point;
    }
  }
  for(let i=0;i<6;i++){
    const turn=tau*i/6+.098;
    beadAt(m.edge,skin(turn,0),.0059);
    for(let j=0;j<6;j++){
      const angle=tau*j/6;
      const radial=(d,curl=0)=>skin(turn+Math.sin(angle)*d+Math.cos(angle)*curl,
        Math.cos(angle)*d-Math.sin(angle)*curl);
      let previous=skin(turn,0);
      for(const d of [.107,.195,.326,.457]){
        const next=radial(d);
        beam(m.edge,previous,next,.00266);
        previous=next;
      }
      for(const sign of [-1,1]) {
        beam(m.dish,radial(.201),radial(.295,.109*sign),.00213);
        beam(m.edge,radial(.321),radial(.394,.071*sign),.00193);
      }
      beadAt(m.edge,radial(.452),.00273);
    }
    const middle=turn+Math.PI/6;
    for(const lat of [-.29,-.12,0,.12,.29]) beadAt(m.dish,skin(middle,lat),lat===0?.0038:.00184);
  }
  for(const side of [-1,1]) {
    let previous=at(0,.019,.182);
    for(let i=1;i<=32;i++) {
      const ratio=i/32;
      const offset=side*ratio*.37;
      const next=at(offset,.029+.136*ratio*ratio,.192-.022*ratio-.104*Math.sin(ratio*Math.PI));
      beam(m.bronze,previous,next,.0022);
      if(i%8===4) {
        const light=[next[0],next[1]-.009,next[2]-.014];
        beam(m.edge,next,light,.0048);
        beadAt(m.lights,light,.00461);
        lamps.push(new THREE.Vector3(light[0],light[2],light[1]));
      }
      previous=next;
    }
  }
}
