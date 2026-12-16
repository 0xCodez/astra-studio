import * as THREE from 'three';
import { mulberry32, range } from '../../shared/prng.js';
import { lighting } from './finishes.js';
import { TIMELINE } from './main.js';

const { treeWave672, star792, snow672, settle675 } = TIMELINE.beats;
const particleSeed = 312027;
const billow = `
attribute vec4 seed;    // fixed particle phase, speed, radius and scale
attribute vec2 hearth;  // source width and rise height for embers
uniform float seconds;  // global shot time
uniform float energy;   // current illumination
uniform float flare;    // attack of midnight
uniform vec2 snowfall;  // onset and end of the soft entrance of the snow
uniform vec2 ascent;    // interval of the two spiralling trails
uniform vec2 crown;     // star accent and tail
uniform float pixels;   // native to logical drawing buffer scale
varying float shine, soft, angle, ratio;
const float tau=6.283185307;
float sq(float a) { return a*a; }
void main() {
  vec3 p=position;
  float diameter=1.;
  float t=seconds;
  float phase=tau*seed.x;
  soft=0.;
  ratio=1.;
  angle=0.;
  #ifdef ASH
    float age=fract(seed.x+t*(.38+.58*seed.y));
    float swirl=t*3.4+seed.w*167.+age*3.7;
    p.x+=hearth.x*(seed.z-.5)*.78 + sin(swirl)*age*.164;
    p.z+=hearth.x*.14*cos(swirl)-age*(.06+.36*seed.y);
    p.y+=hearth.y*(.12+age*(1.64-.64*age)*(.78+.45*seed.w));
    shine=(1.-age)*smoothstep(0.,.16,age)*(.84+seed.w*4.09);
    diameter=8.3+9.1*seed.z;
    angle=.39*cos(swirl);
    ratio=1.8+seed.y*.85;
  #endif
  #ifdef DUST
    p.y+=.15*sin(t*.79+phase*2.3)+.06*t*seed.y;
    p.x+=.41*sin(.39*t+phase);
    p.z+=.44*cos(.29*t+phase*2.5);
    float pool=exp(-.49*sq(abs(p.z)-5.)-.22*sq(p.y-3.5));
    float blink=pow(max(0.,cos(t*(.72+1.91*seed.z)+phase)),9.);
    float backlight=smoothstep(3.,9.,p.y)*(.32+.68*sin(p.x*.63)*sin(p.x*.63));
    float hush=.26+.25*backlight+.45*pool;
    shine=(.27+blink*1.41)*hush*energy*seed.w;
    diameter=2.05+4.3*seed.z;
    soft=.5;
  #endif
  #ifdef FLAKE
    float age=max(0.,t-snowfall.x);
    float start=smoothstep(snowfall.x+seed.z*.23,snowfall.y+seed.z*.29,t);
    p.y-=age*(.39+.48*seed.y);
    p.x+=sin(phase*2.8+age*(.83+.36*seed.z))*.46+age*.075;
    p.z+=cos(phase*3.4+age*(.78+.73*seed.y))*.34-age*.081;
    float flutter=.68+.26*pow(cos(phase*4.8+age*2.8),2.);
    shine=start*flutter*(1.02+1.19*seed.w)*smoothstep(.05,.81,p.y);
    diameter=(5.3+seed.w*9.53)*flutter;
    angle=age*2.1+phase;
    ratio=1.+.44*seed.y;
  #endif
  #ifdef TRAIL
    float life=(t-ascent.x)/(ascent.y-ascent.x);
    float delay=pow(seed.x,1.68)*.243;
    float head=life-delay;
    float path=clamp(head,0.,1.);
    float end=1.-smoothstep(.957,1.02,head);
    float turn=path*tau*2.65+position.x+seed.w*delay*2.32;
    float r=.28+2.49*pow(1.-path,.89)+.11*sin(4.*turn);
    float scatter=.037+delay*1.15;
    p=vec3(37.+r*cos(turn),.73+path*8.21,r*sin(turn));
    p+=vec3(sin(phase*77.+seed.y*4.),seed.w-.5,cos(phase*49.+seed.z))*scatter;
    shine=(1.-seed.x)*smoothstep(.0,.045,head)*end*(1.6+2.7*seed.w);
    diameter=9.+12.*seed.z;
  #endif
  #ifdef STAR
    float age=(t-crown.x)/(crown.y-crown.x);
    float progress=clamp(age-seed.y*.135,0.,1.);
    float r=(1.-pow(1.-progress,3.))*(.39+2.49*seed.w);
    p=vec3(36.87+r*cos(phase),8.66+r*sin(phase)-progress*progress*2.4,r*(seed.z-.5)*1.77);
    shine=smoothstep(0.,.04,progress)*pow(1.-progress,1.52)*(2.4+seed.w*4.4);
    diameter=27.+22.*seed.z;
  #endif
  #ifdef CROWN
    float age=(t-crown.x)/(crown.y-crown.x);
    float flash=exp(-sq((age-.061)*9.7));
    shine=smoothstep(-.084,.037,age)*(.43+flash*2.8);
    diameter=920.+410.*flash;
    angle=age*.128;
  #endif
  vec4 view=modelViewMatrix*vec4(p,1.);
  float distance=-view.z;
  gl_Position=projectionMatrix*view;
  float size=diameter*projectionMatrix[1][1]/max(.21,distance);
  #ifdef FLAKE
    soft=1.-smoothstep(.1,3.7,distance);
    size+=soft*19.;
    shine*=1.-soft*.77;
  #endif
  #ifdef DUST
    shine*=smoothstep(.1,.7,distance);
  #endif
  shine*=smoothstep(.085,.38,distance);
  gl_PointSize=pixels*clamp(size,2.48,65.);
  #ifdef CROWN
    gl_PointSize=pixels*size;
  #endif
  if(shine<.002) gl_Position=vec4(3.,3.,3.,1.);
}`;

const sparkle = `
uniform vec3 warm;      // illuminated gold
uniform vec3 cold;      // cool window light
uniform vec3 glint;     // neutral core
uniform vec3 fireTone;  // glowing ember
varying float shine, soft, angle, ratio;
void main(){
  vec2 uv=gl_PointCoord*2.-1.;
  vec2 p=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*uv;
  p.x*=ratio;
  float d=length(p);
  if(d>1.)discard;
  vec3 tint=warm;
  float brightness=exp(-5.*d*d);
  #ifdef ASH
    tint=mix(fireTone,warm,shine*.5);
    brightness=1.-smoothstep(.0,1.,d);
  #endif
  #ifdef FLAKE
    tint=mix(cold,glint,.38+.35*shine);
    brightness=mix(exp(-4.*d*d),.69*(1.-smoothstep(.68,1.,d)),soft);
    brightness+=soft*.17*exp(-180.*(d-.72)*(d-.72));
  #endif
  #if defined(TRAIL) || defined(STAR)
    tint=mix(warm,glint,.31);
    brightness=exp(-10.*d*d)+.34*exp(-30.*min(abs(p.x),abs(p.y)))*(1.-d);
  #endif
  #ifdef CROWN
    float axis=exp(-95.*min(abs(p.x),abs(p.y)));
    float diagonal=exp(-83.*abs(abs(p.x)-abs(p.y)));
    tint=mix(warm,glint,.23);
    brightness=.28*exp(-9.*d*d)+1.69*exp(-186.*d*d);
    brightness+=(axis*.62+diagonal*.39)*(1.-d)*(1.-d);
  #endif
  gl_FragColor=vec4(tint*brightness*shine,1.);
  #include <colorspace_fragment>
}`;

export function winterAir(scene,sources,ratio) {
  const random=mulberry32(particleSeed);
  const fields={};
  function field(family,items) {
    const geometry=new THREE.BufferGeometry();
    const seeds=new Float32Array(items.length*4);
    const position=new Float32Array(items.length*3);
    const radii=new Float32Array(items.length*2);
    items.forEach(([x,y,z,width=0,height=0],i)=>{
      position.set([x,z,y],i*3);
      seeds.set([random(),random(),random(),random()],i*4);
      radii.set([width,height],i*2);
    });
    geometry.setAttribute('position',new THREE.BufferAttribute(position,3));
    geometry.setAttribute('seed',new THREE.BufferAttribute(seeds,4));
    geometry.setAttribute('hearth',new THREE.BufferAttribute(radii,2));
    const shader=new THREE.ShaderMaterial({
      defines:{[family]:1},vertexShader:billow,fragmentShader:sparkle,transparent:true,
      depthWrite:false,blending:THREE.AdditiveBlending,
      uniforms:{...lighting,pixels:{value:ratio},
        snowfall:{value:new THREE.Vector2(snow672[0],settle675[1])},
        ascent:{value:new THREE.Vector2(...treeWave672)},crown:{value:new THREE.Vector2(...star792)}},
    });
    const points=new THREE.Points(geometry,shader);
    points.frustumCulled=false;
    points.userData.pass='hide';
    points.name=family;
    points.renderOrder=6;
    scene.add(points);
    fields[family]=points;
  }
  const embers=[];
  for(const {x,y,z,width,height} of sources) {
    const count=width>2?248:width>.74?145:37;
    for(let i=0;i<count;i++) embers.push([x,y,z,width,height*1.63]);
  }
  field('ASH',embers);
  field('DUST',Array.from({length:9400},()=>[range(random,1,41),range(random,-6.2,6.2),range(random,.28,11.8)]));
  field('FLAKE',Array.from({length:7800},()=>[range(random,13,41),range(random,-6.6,6.6),range(random,.9,15.9)]));
  field('TRAIL',Array.from({length:720},(_,i)=>[Math.PI*(i%2),0,0]));
  field('STAR',Array.from({length:267},()=>[37,0,8.75]));
  field('CROWN',[[36.86,0,8.62]]);
  return time=>{
    fields.FLAKE.visible=time>=snow672[0];
    fields.TRAIL.visible=time>=treeWave672[0]&&time<=star792[1];
    fields.STAR.visible=time>=star792[0]&&time<=star792[1]+.35;
    fields.CROWN.visible=time>=star792[0]-.2;
  };
}
