// Both paths sampled at the same rate. Compare finite differences of the actual
// 3D viewing direction, including the cos(tilt) factor, rather than Euler jumps.
import {cameraAt as original} from '../../../threejs/great-hall-ny/previz/main.js';
import {cameraAt, FPS, TIMELINE} from './flight.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
mkdirSync('renders/great-hall-ny/hall/qa',{recursive:true});
const delta = (left, right) => right.map((value,i)=>value-left[i]);
const norm = v => Math.hypot(...v);
const unit = v => v.map(x=>x/norm(v));
const scale = (v,k) => v.map(x=>x*k);
const derivative = samples => samples.slice(1).map((v,i)=>scale(delta(samples[i],v),FPS));
const round = n => Number(n.toFixed(4));
function metrics(array) {
  const values=array.map(norm);
  const sorted=values.slice().sort((a,b)=>a-b);
  const peak=sorted.at(-1);
  return {peak:round(peak),at:round(values.indexOf(peak)/FPS),
    rms:round(Math.sqrt(values.reduce((s,v)=>s+v*v,0)/values.length)),
    p95:round(sorted[Math.floor(sorted.length*.95)])};
}
function evaluate(fn) {
  const samples=Array.from({length:FPS*TIMELINE.duration},(_,i)=>fn(i/FPS));
  const positions=samples.map(item=>item.position);
  const forward=samples.map(item=>unit(delta(item.position,item.target)));
  const rates=derivative(forward).map(v=>scale(v,180/Math.PI));
  const angularAcceleration=derivative(rates).map((rate,i)=>{
    const dir=forward[i+1];
    return delta(scale(dir,rate.reduce((sum,v,j)=>sum+v*dir[j],0)),rate);
  });
  const motion=derivative(positions);
  const acceleration=derivative(motion);
  const focal=derivative(samples.map(item=>[Math.log(item.focal_length_mm)]));
  return {angularDegSec:metrics(rates),angularAccDegSec2:metrics(angularAcceleration),
    moveMetresSec:metrics(motion),accMetresSec2:metrics(acceleration),
    jerkMetresSec3:metrics(derivative(acceleration)),zoomLogSec:metrics(focal)};
}
const data={sampleFrequency:FPS, A4:evaluate(original), B:evaluate(cameraAt)};
for(const key in data.B){
  const before=data.A4[key], after=data.B[key];
  console.log(key, 'peak',before.peak,'→',after.peak,'at',after.at,'RMS',before.rms,'→',after.rms);
}
writeFileSync('renders/great-hall-ny/hall/qa/motion.json',JSON.stringify(data,null,2)+'\n');
