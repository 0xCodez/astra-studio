// Supplement the architecture sweep with the two B2 wall bells.
import * as THREE from 'three';
import {chimes} from './chimes.mjs';
import {frames,toThree} from './flight.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
const folder='renders/great-hall-ny/hall/qa/';
const boxes=[];
chimes(({geometry,matrix})=>{
  geometry.computeBoundingBox();
  boxes.push(geometry.boundingBox.clone().applyMatrix4(matrix));
});
const point=new THREE.Vector3(),direction=new THREE.Vector3();
let shortest=Infinity, stamp=-1,stepMax=0;
const samples=frames();
for (let frame=0;frame<samples.length;frame++) {
 const origin=toThree(samples[frame].position);
 const next=toThree(samples[Math.min(frame+1,samples.length-1)].position);
 direction.fromArray(next).sub(point.fromArray(origin));
 stepMax=Math.max(stepMax,direction.length()/4);
 for(let k=0;k<4;k++){
   point.fromArray(origin).addScaledVector(direction,k/4);
   for(const box of boxes) {
     const clearance=box.distanceToPoint(point);
     if (clearance<shortest){shortest=clearance;stamp=frame+k/4;}
   }
 }
}
const prior=JSON.parse(readFileSync(folder+'checks.json'));
const result={parts:boxes.length,frame:stamp,distance:shortest,lowerBound:shortest-stepMax,
              allSolidsAndCandlesMin:Math.min(shortest-stepMax,...Object.values(prior.clear).map(item=>item.lowerBound))};
console.log(result);
writeFileSync(folder+'chimes.json',JSON.stringify(result,null,2)+'\n');
