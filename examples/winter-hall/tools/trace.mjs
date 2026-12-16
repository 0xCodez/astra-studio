// Run with Node 24 from anywhere in the example. No npm install is needed.
import { writeFileSync, readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { cameraAt as original } from '../source/threejs/great-hall-ny/previz/main.js';
import { cameraAt as final, FPS, TIMELINE } from '../source/unreal/GreatHallNY/Scripts/flight.mjs';
import { ROOM, TABLE, TREES } from '../source/threejs/great-hall-ny/previz/layout.js';

const path = name => new URL('../'+name,import.meta.url);
const save = (name,data) => writeFileSync(path(name),data);
const data = JSON.parse(readFileSync(path('metrics/motion.json')));
const count=FPS*TIMELINE.duration;
const fixed=(x,n=2)=>+x.toFixed(n);
const dot=(a,b)=>a.reduce((sum,value,i)=>sum+value*b[i],0);
const times=(a,k)=>a.map(value=>value*k);
const diff=(a,b)=>a.map((value,i)=>value-b[i]);
const direction=pose=>{
  const forward=diff(pose.target,pose.position);
  return times(forward,1/Math.hypot(...forward));
};
const sample=fn=>Array.from({length:count},(_,i)=>fn(i/FPS));
const poses=sample(final);
function acceleration(track){
  const aim=track.map(direction);
  return aim.slice(1,-1).map((unit,i)=>{
    const second=times(diff(diff(aim[i+2],unit),diff(unit,aim[i])),FPS*FPS);
    const tangent=diff(second,times(unit,dot(second,unit)));
    return Math.hypot(...tangent)*180/Math.PI;
  });
}
const before=acceleration(sample(original)), after=acceleration(poses);
for (const [values,take] of [[before,'A4'],[after,'B']]){
  assert.equal(fixed(Math.max(...values),4),data[take].angularAccDegSec2.peak);
}
const samples=before.map((v,i)=>[i+1,fixed((i+1)/FPS,6),fixed(v,5),fixed(after[i],5)]);
save('metrics/angular-acceleration.csv','frame,seconds,working_deg_s2,smooth_deg_s2\n'+samples.map(r=>r.join(',')).join('\n')+'\n');

const start=(title,description,h)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 ${h}" width="1120" height="${h}" font-family="system-ui, -apple-system, sans-serif">
<title>${title}</title><desc>${description}</desc>
<rect width="1120" height="${h}" rx="22" fill="#f6f8ff"/>
<text x="42" y="52" fill="#191f38" font-size="27" font-weight="600">${title}</text>`;
const label=(x,y,text,anchor='middle',color='#515a77',size=17)=>`<text x="${x}" y="${y}" font-size="${size}" text-anchor="${anchor}" fill="${color}">${text}</text>`;
const stroke=(points,color,w=3)=>`<polyline points="${points.map(p=>p.map(v=>fixed(v,1)).join(',')).join(' ')}" stroke="${color}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round" fill="none"/>`;
const line=(x,y,x2,y2,color='#d6dcf0',size=1)=>stroke([[x,y],[x2,y2]],color,size);
const ink='#4057e8', muted='#99a3b9';
const graphX=t=>92+t/36*976, graphY=v=>373-v*.86;
let chart=start('Angular acceleration  /  degrees per second²','Both cameras sampled at 48 Hz. The peak falls from 272.90 to 51.63 degrees per second squared.',444);
for(const [left,text,colour] of [[43,'Working take    272.90 peak','#596683'],[394,'Smooth take    51.63 peak',ink]]){
 chart+=line(left,94,left+38,94,colour===ink?ink:muted,4)+label(left+52,100,text,'start',colour,20);
}
for(let strength=0;strength<=250;strength+=50){
 const y=graphY(strength);
 chart+=line(90,y,1070,y)+label(73,y+6,strength,'end');
}
for(let t=0;t<=36;t+=4)chart+=label(fixed(graphX(t)),409,t+'s');
for (const [values,col,width] of [[before,muted,2.1],[after,ink,3.4]]){
 const points=values.map((v,i)=>[graphX((i+1)/FPS),graphY(v)]);
 chart+=stroke(points,col,width);
 const peak=points[values.indexOf(Math.max(...values))];
 chart+=`<circle cx="${peak[0]}" cy="${peak[1]}" r="6" fill="${col}" stroke="white" stroke-width="2"/>`;
}
save('media/acceleration.svg',chart+'</svg>\n');

const scale=23.9,x0=57,y0=254,coord=([x,y])=>[x0+x*scale,y0+y*scale];
const center=(x,y)=>coord([x,y]);
const rect=(x,y,length,width,fill)=>`<rect x="${x}" y="${y}" width="${length}" height="${width}" rx="4" fill="${fill}" />`;
let map=start('The camera route  /  floor plan','The path starts at the short end, arcs along the right wall, rises, turns over the tables and returns down the central aisle.',485);
map+=label(1070,52,'42 × 13.5 m','end');
map+=rect(x0,y0-ROOM.halfWidth*scale,ROOM.length*scale,2*ROOM.halfWidth*scale,'#e3e8f7');
map+=rect(x0+3,y0-ROOM.halfWidth*scale+3,ROOM.length*scale-6,2*ROOM.halfWidth*scale-6,'#fff');
for(let i=1;i<ROOM.bays;i++)map+=line(...center(i*ROOM.bay,-ROOM.halfWidth),...center(i*ROOM.bay,ROOM.halfWidth),'#eef0fa',1.5);
for(const y of TABLE.rows)map+=rect(...center(TABLE.start,y-TABLE.width/2),(TABLE.end-TABLE.start)*scale,TABLE.width*scale,'#ebebf1');
for (const [x,y] of TREES)map+=`<circle cx="${center(x,y)[0]}" cy="${center(x,y)[1]}" fill="#c5dcd8" r="${x===37?44:18}"/>`;
map+=label(941,260,'Tree','middle','#326060',17);
const route=poses.map(row=>coord(row.position));
map+=stroke(route,'#ffffff',9)+stroke(route,ink,4);
for(const [t,dx,dy,text] of [[0,34,-33,'0s'],[8,0,37,'8s'],[14,0,36,'14s'],[18,51,10,'18s'],[21,15,-32,'21s'],[24,0,-26,'24s'],[35.979,-5,-26,'36s']]){
 const [x,y]=route[Math.min(count-1,Math.round(t*FPS))];
 map+=`<circle cx="${x}" cy="${y}" r="6.2" stroke="white" stroke-width="2" fill="${ink}"/>`+label(fixed(x+dx),fixed(y+dy),text,'middle','#243cac',19);
}
map+=label(57,456,'Doors','start')+label(1063,456,'East window','end');
save('media/route.svg',map+'</svg>\n');
console.log('Both measured peaks match. Wrote a floor plan and '+samples.length+' motion samples.');
