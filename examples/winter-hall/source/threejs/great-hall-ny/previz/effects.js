import * as THREE from 'three';
import { TOKENS } from '../../shared/tokens.js';
import { lighting } from './finishes.js';
import { FPS, phase, TIMELINE, toThree } from './main.js';
import { lightFires } from './hearth.js';
import { winterAir } from './weather.js';
import { travellingSparks } from './sparks.js';

const { color, pass } = TOKENS;
const { breath648, flash672, settle675, treeWave672 } = TIMELINE.beats;
const glimmerVertex = `
  uniform float size;      // projected diameter multiplier
  uniform float pixels;    // drawing buffer scale
  uniform float minPixels; // lower bound for distant bulbs
  uniform float seconds;   // time on the camera track
  uniform float energy;    // brightness on the bell
  uniform float flare;     // peak wave of glints
  uniform float wave;      // height of the wave through the main fir
  varying float flicker;
  varying float rare;
  varying float depth;
  void main() {
    vec4 eye=modelViewMatrix*vec4(position,1.);
    float phase=dot(position,vec3(8.14,7.6,2.86));
    depth=-eye.z;
    flicker=(.89+.073*cos(phase+seconds*3.8)+.054*sin(phase*2.+seconds*16.6))*energy;
    float wavefront=exp(-3.25*pow(abs(position.y-wave),2.))*smoothstep(33.,35.,position.x);
    flicker*=1.+wavefront*3.58;
    rare=pow(max(0.,cos(phase+seconds*1.14)),76.)*(.38+.42*sin(phase*13.7)+.65*flare);
    float diameter=size*projectionMatrix[1][1]/max(.35,depth)*(1.+wavefront*.72);
    gl_PointSize=pixels*clamp(diameter,minPixels,128.);
    eye.z+=min(.02,depth*.012);
    gl_Position=projectionMatrix*eye;
  }`;
const glimmerFragment = `
  uniform vec3 tint;   // linear lamp pigment
  uniform float flux;  // emitted radiance
  varying float flicker;
  varying float rare;
  varying float depth;
  void main() {
    vec2 p=2.*gl_PointCoord-1.;
    float radius=length(p);
    if(radius>1.) discard;
    float haze=pow(1.-radius,3.)*.26;
    float star=rare*exp(-58.*min(abs(p.x),abs(p.y)))*pow(1.-radius,1.8);
    float body;
    #ifdef WAX
      float width=max(.018,.104*(1.+p.y*2.1));
      body=exp(-dot(p/vec2(width,.218),p/vec2(width,.218))*1.55)*mix(1.25,5.2,smoothstep(1.85,6.,depth));
    #else
      body=exp(-dot(p,p)*82.)*3.6;
    #endif
    vec3 light=tint*(haze+body+star)+body*body*tint*tint*.057;
    gl_FragColor=vec4(light*flux*flicker,1.);
    #include <colorspace_fragment>
  }`;

function glimmer(scene, items, size, minPixels, flux, ratio, flame=false) {
  const vertices = new Float32Array(items.length*3);
  items.forEach((point,i) => vertices.set(point.isVector3 ? point.toArray() : toThree(point),i*3));
  const geometry = new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(vertices,3));
  const lights = new THREE.Points(geometry, new THREE.ShaderMaterial({
    defines: flame?{ WAX: 1 }:{},
    uniforms: {
      ...lighting, size:{value:size}, minPixels:{value:minPixels}, pixels:{value:ratio},
      tint:{value:new THREE.Color(color.candle).lerp(new THREE.Color(color.linen),flame?.09:.25)},
      flux:{value:flux},
    },
    vertexShader:glimmerVertex, fragmentShader:glimmerFragment,
    transparent:true, depthWrite:false, blending:THREE.AdditiveBlending,
  }));
  lights.userData.pass='hide';
  lights.renderOrder=5;
  scene.add(lights);
}

export function effects(scene,{ candles,lamps,sconces,tableWicks,ratio }) {
  // The sculpt pass uses neutral light. Beauty shading uses the world-space
  // source clusters shared by the room and the moving camera reflections.
  scene.add(new THREE.HemisphereLight(pass.lightSky,pass.lightGround,1.06));
  const key=new THREE.DirectionalLight(color.linen,1.96);
  key.position.set(-5,7,-6);
  scene.add(key);
  const sources=lightFires(scene,sconces);
  const animateAir=winterAir(scene,sources,ratio);
  const animateSparks=travellingSparks(scene,ratio);
  glimmer(scene,candles,108,10,1.52,ratio,true);
  glimmer(scene,lamps,64,6.5,1.41,ratio);
  glimmer(scene,tableWicks,98,6.4,1.42,ratio,true);
  return time=>{
    const inhale=phase(breath648,time);
    const attack=1-(1-phase(flash672,time+1/FPS))**3;
    const release=1-(1-phase(settle675,time))**4;
    lighting.seconds.value=time;
    lighting.wave.value=.73+8.21*(time-treeWave672[0])/(treeWave672[1]-treeWave672[0]);
    animateAir(time);
    animateSparks(time);
    lighting.energy.value=1-.15*inhale+1.65*attack-1.2*release;
    lighting.flare.value=attack-release;
  };
}
