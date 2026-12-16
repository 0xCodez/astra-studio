import * as THREE from 'three';
import { mulberry32 } from '../../shared/prng.js';
import { lighting } from './finishes.js';
import { TIMELINE, toThree } from './main.js';

// One departure from the brazier, one from the candle cloud. The two
// trails have fixed positions in the room. Each control point is eight
// frames apart on the edit grid. The camera never parents the particles.
const firePath = [
  [15.67,5.79,2.94],[15.87,5.65,3.22],[16.31,5.52,3.26],
  [16.76,5.89,3.81],[17.42,5.72,4.24],[17.78,5.16,4.65],
  [17.97,5.52,4.89],[18.42,5.98,5.08],[19.05,5.74,5.57],
  [19.26,5.88,6.32],[19.98,6.1,6.6],[20.68,5.89,6.02],[21.71,5.67,5.147],
];
const winterPath = [
  [20.764,-.57,6.36],[19.93,-.26,6.94],[18.46,.02,7.55],
  [16.92,-.93,8.74],[15.47,-2.1,9.35],[14.04,-2.52,10.21],
  [13.26,-3.77,10.38],[11.84,-4.16,9.8],[11.16,-4.84,8.78],
  [11.32,-5.74,7.77],[12.09,-5.94,7.01],[13.59,-5.3,6.11],
  [14.32,-4.42,5.49],[15.52,-4.28,4.05],[17.52,-4.61,3.36],
];
const vertex = `
uniform float seconds;     // continuous time in the shutter
uniform vec2 interval;     // start and end of the flight
uniform float life;        // duration of an ember after release
uniform float pixels;      // scale of actual film buffer
uniform float scale;       // expansion in metres
attribute float stamp;     // emission time on the curve
attribute vec4 randomness; // velocity distribution, size, phase and energy
varying float shine, intensity;
void main(){
  float age=(seconds-stamp)/life;
  if(age<0. || age>1.) {
    gl_Position=vec4(3.,3.,3.,1.);
    gl_PointSize=1.;
    return;
  }
  float seed=randomness.w;
  float phase=seed*6.283185;
  float kick=randomness.x*randomness.x;
  float turn=phase+age*2.;
  float radius=(.006+.45*age)*kick+.0035;
  vec3 p=position+scale*radius*vec3(sin(turn),cos(turn),sin(phase*11.27+age));
  p.y-=age*age*scale*.237;
  vec4 eye=modelViewMatrix*vec4(p,1.);
  gl_Position=projectionMatrix*eye;
  float distance=-eye.z;
  float release=smoothstep(interval.x,interval.x+.16,seconds)*
    (1.-smoothstep(interval.y-.21,interval.y+.41,seconds));
  float twinkle=pow(.5+.5*sin(seconds*(15.+9.*randomness.y)+phase*8.),3.);
  intensity=(.61+twinkle*2.48)*pow(1.-age,1.86)*(.36+.87*randomness.z);
  shine=pow(1.-age,12.);
  float size=(2.2+randomness.y*7.6+shine*8.)*scale;
  if(randomness.x>.89) {
    size*=1.42;
    intensity*=.62;
  }
  intensity*=release*smoothstep(.28,.86,distance);
  gl_PointSize=pixels*clamp(size*projectionMatrix[1][1]/max(.3,distance),1.2,31.);
}`;
const fragment = `
uniform vec3 colour; // gold at the brazier, moonlit ivory in the rafters
uniform vec3 glint;  // bright core shared with the wax flames
varying float shine, intensity;
void main(){
  vec2 p=2.*gl_PointCoord-1.;
  float d=dot(p,p);
  if(d>1.) discard;
  float spark=exp(-9.*d)+.31*exp(-48.*min(abs(p.x),abs(p.y)))*(1.-d);
  gl_FragColor=vec4(mix(colour,glint,.32*shine)*spark*intensity,1.);
  #include <colorspace_fragment>
}`;
export function travellingSparks(scene,ratio) {
  const rng=mulberry32(191111);
  const { emberFlight, crownDust, sparkTail, iceTail }=TIMELINE.beats;
  const trails=[];
  function add(points,interval,life,count,scale,colour) {
    const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...toThree(p))));
    const position=new Float32Array(count*3);
    const stamp=new Float32Array(count);
    const random=new Float32Array(count*4);
    for(let i=0;i<count;i++) {
      const u=(i+rng())/count;
      const point=curve.getPoint(u);
      const coil=u*Math.PI*8.31;
      point.x+=Math.sin(coil)*scale*.031;
      point.y+=Math.cos(coil)*scale*.06;
      point.z+=Math.cos(coil*1.47)*scale*.078;
      position.set(point.toArray(),i*3);
      stamp[i]=interval[0]+u*(interval[1]-interval[0]);
      random.set([rng(),rng(),rng(),rng()],i*4);
    }
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.BufferAttribute(position,3));
    geometry.setAttribute('stamp',new THREE.BufferAttribute(stamp,1));
    geometry.setAttribute('randomness',new THREE.BufferAttribute(random,4));
    const material=new THREE.ShaderMaterial({
      vertexShader:vertex,fragmentShader:fragment,transparent:true,depthWrite:false,
      blending:THREE.AdditiveBlending,uniforms:{ ...lighting,
        colour:{value:colour},pixels:{value:ratio},scale:{value:scale},
        interval:{value:new THREE.Vector2(...interval)},life:{value:life},
      },
    });
    const trace=new THREE.Points(geometry,material);
    trace.name='Trailing sparks';
    trace.userData.pass='hide';
    trace.renderOrder=7;
    trace.frustumCulled=false;
    scene.add(trace);
    trails.push({trace,interval,life});
  }
  add(firePath,emberFlight,sparkTail,1870,.83,lighting.warm.value);
  add(winterPath,crownDust,iceTail,2460,1.87,lighting.cold.value.clone().lerp(lighting.glint.value,.39));
  return time => {
    for (const {trace,interval,life} of trails) {
      trace.visible=time>=interval[0]&&time<=interval[1]+life;
    }
  };
}
