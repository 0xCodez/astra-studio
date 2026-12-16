// Continuous camera in hall metres. One revolution of yaw is unwrapped so the
// last quarter turn cannot cross an Euler discontinuity in Sequencer.
import { TIMELINE as source, LENS, AXES, toThree } from '../../../threejs/great-hall-ny/previz/main.js';
export { LENS, AXES, toThree };
export const FPS = 48;
export const TIMELINE = {
  ...source,
  keys: [
    // seconds, X,Y,Z, continuous pan, tilt, focal length, focus plane, f-stop.
    [ 0,   .47,  0,    2.60,   0,   7.9,  11.35,36.32,5.6],
    [ .5,  .98,  0,    2.60,   0,   7.9,  11.35,36,   5.6],
    [ 1,  1.80,  0,    2.59,   0,   7.8,  11.35,35.2, 5.6],
    [ 1.5,3.04,  .05,  2.54,  -.2,  7.3,  11.47,30,   5.5],
    [ 2,  4.50,  .26,  2.37,  -.5,  4.6,  12.1, 17,   4.9],
    [ 2.5,6.01,  .85,  2.00,  -.5, -4.4,  14.6,  7,   4.0],
    [ 3,  7.46, 1.33,  1.54,   4, -16.7,  17.8,  2.65,3.2],
    [ 4,  9.86, 1.69,  1.44,  23,  -9.2,  19.5,  2.14,2.8],
    [ 5, 11.36, 3.45,  1.75,  33,   5,    19.3,  3.10,2.8],
    [ 6, 12.24, 4.89,  1.92,  31,   9,    21.7,  1.44,2.8],
    [ 7, 12.93, 4.45,  2.16,  48,   3,    25.1,  1.22,2.5],
    [ 8, 14.00, 4.30,  2.39,  96,  -4,    28.4,   .84,2.5],
    [ 8.8,14.90,4.36,  2.60, 115,  -1,    23.1,  1.13,2.8],
    [10, 15.29, 4.67,  2.94,  67,  -7.5,  19.2,  1.20,2.8],
    [11, 15.91, 4.74,  3.40,  28,  25,    17.6,  1.75,3.2],
    [12, 17.15, 4.71,  4.46,  35,  36,    16.5,  2.40,3.2],
    [13, 18.88, 4.56,  5.44,  54,  19,    16.5,  2.15,3.2],
    [14, 20.62, 3.91,  5.36,  40, -20,    17.3,  3.80,3.2],
    [15, 21.97, 2.83,  4.01,  51, -27,    18.2,  3.4, 2.8],
    [16, 23.14, 1.94,  2.82,  76, -12,    17,    4.2, 2.8],
    [17, 24.31, 2.54,  2.36,  95,  -6,    16.5,  3.8, 2.8],
    [18, 25.41, 3.85,  2.90, 122,   1,    23.2,  2.36,2.8],
    [19, 25.74, 3.12,  4.19, 158,  18,    18.3,  3.8, 2.8],
    [20, 24.34, 1.34,  5.40, 178,  14,    16.6,  3.5, 2.8],
    [21, 22.00,  .15,  5.97, 178,   4,    14.8,  1.45,2.8],
    [22, 19.20, -.83,  7.91, 192,  23,    15.5,  3.5, 3.2],
    [23, 16.25,-1.64,  9.49, 217,  10,    15.6,  5.5, 4.0],
    [24, 13.02,-1.89, 10.45, 262, -27,    15.8,  5.5, 4.0],
    [25, 10.62,-1.56,  9.24, 313, -46,    16,    7.5, 4.0],
    [26, 10.17,-1.12,  6.48, 347, -17,    17,   12.0, 4.0],
    [27, 11.94, -.17,  4.07, 359,   0,    19,   19.0, 4.0],
    [28, 13.64, 0,     2.8,  360,   5.6,  22,   23.36,4.0],
    [30, 15.90, 0,     2.30, 360,   7.3,  22,   21.10,4.0],
    [32, 17.84, 0,     2.00, 360,   8.8,  21,   19.16,3.5],
    [34, 19.38, 0,     1.83, 360,   9.7,  20,   17.62,3.5],
    [35.5,20.1, 0,     1.78, 360,  10.0,  19.5, 16.9, 3.5],
    [36, 20.10, 0,     1.78, 360,  10.0,  19.5, 16.9, 3.5],
  ],
};
// Integrate a compact symmetric (1-u²)^4 kernel twice to make a C5 ramp.
// A bend changes velocity gradually over ±radius, with zero jerk at joins.
// Radius is in seconds. Pan/tilt need a wider window than translation.
const radius = [1.19,1.12,1.17,1.94,1.83,1.55,1.12,1.5];
function ramp(time, support) {
  if (time <= -support) return 0;
  if (time >= support) return time;
  const u = time / support;
  const q = u*u;
  const integral = u * (1 + q * (-4/3 + q * (6/5 + q * (-4/7 + q/9))));
  const normalise = 315/256;
  return time*(.5+normalise*integral)+support*normalise*(1-q)**5/10;
}
function channel(index) {
  const keys = TIMELINE.keys;
  // Interpolate focus in dioptres, producing an even circle of confusion.
  const distance = index === 6;
  const value = row => distance ? 1/row[index+1] : row[index+1];
  const slopes = keys.slice(1).map((row,i)=>(value(row)-value(keys[i]))/(row[0]-keys[i][0]));
  const jumps = keys.map(([t],i)=>[t,(slopes[i]??0)-(slopes[i-1]??0)]);
  return time => {
    let result = value(keys[0]);
    for (const [key,jump] of jumps) result += jump*ramp(time-key,radius[index]);
    return distance ? 1/result : result;
  };
}
const channels = radius.map((_,index)=>channel(index));
// Keep the lens on the ornament, centre the flame as it crosses the dish,
// then land on the aisle for the chimes. These small framing corrections
// use flat-ended sixth powers, preserving the first five derivatives.
const holds = [
  [0,1.9,[.68,0,2.6,0,7.9,11.35,36.32,5.6]],
  [8,1.74,[14,4.33,2.39,92.8,-2.5,27.0,.92,2.55]],
  [10,1.54,[15.28,4.67,2.95,68,1.7,19.5,1.25,2.85]],
  [18,1.7,[25.32,3.62,2.96,123,2,21.4,2.59,2.9]],
  [21,1.76,[22,.15,6.13,180,8,15.55,1.69,3.0]],
  [28,1.92,[13.64,0,2.91,360,5.2,21.8,23.36,4.0]],
].map(([stamp,width,point])=>[stamp,width,point.map((v,i)=>v-channels[i](stamp))]);
export function pose(time) {
  const values=channels.map(fn=>fn(time));
  for (const [stamp,width,delta] of holds) {
    const q = ((time-stamp)/width)**2;
    if(q<1) for(let i=0;i<values.length;i++) values[i]+=delta[i]*(1-q)**6;
  }
  return values;
}
export function cameraAt(time) {
  const [x,y,z,yaw,pitch,focal,focus,aperture]=pose(time);
  const radians=Math.PI/180;
  const horizontal=focus*Math.cos(pitch*radians);
  return {position:[x,y,z],target:[x+horizontal*Math.cos(yaw*radians),y+horizontal*Math.sin(yaw*radians),z+focus*Math.sin(pitch*radians)],
    yaw,pitch,focal_length_mm:focal,focus_distance_m:focus,aperture};
}
export const frames=()=>Array.from({length:TIMELINE.duration*FPS},(_,frame)=>({frame,...cameraAt(frame/FPS)}));
