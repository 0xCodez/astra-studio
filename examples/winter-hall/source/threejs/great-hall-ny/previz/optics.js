import * as THREE from 'three';
import { lighting } from './finishes.js';

const fullScreen = `
varying vec2 tex;
void main() {
  tex=uv;
  gl_Position=vec4(position.xy,0.,1.);
}`;

const depths = `
varying vec2 tex;
uniform sampler2D sceneDepth; // perspective Z buffer of the opaque room
uniform vec2 nearFar;         // camera clipping planes, metres
uniform vec2 stepUV;          // full-resolution pixel dimensions in UV units
uniform mat4 cameraWorld;     // world transform of the current lens
uniform mat4 invProjection;   // transform from clip to camera
uniform vec3 warm;            // candlelight tint
uniform vec3 cold;            // skylight tint
uniform vec3 glint;           // linen highlight tint
uniform vec3 navy;            // lift for deep shadows
uniform sampler2D matter;     // seeded noise shared with the stone
uniform float energy;         // bell envelope
uniform float seconds;        // time on the camera track

float depthAt(vec2 uv) {
  float packedDepth=texture2D(sceneDepth,uv).r;
  return nearFar.x*nearFar.y/(nearFar.y-packedDepth*(nearFar.y-nearFar.x));
}
vec3 eyeRay(vec2 uv) {
  vec4 p=invProjection*vec4(uv*2.-1.,-1.,1.);
  return p.xyz / max(.000001, -p.z);
}
float sat(float a){return clamp(a,0.,1.);}
float sq(float a){return a*a;}
float hash(vec2 point) {
  return fract(52.982*.999*fract(dot(point,vec2(.06711056,.00583715))));
}
`;

// Depth-limited integration. Rays walk through light projected from real
// window coordinates, including the occlusion of the stone ribs.
const volume = depths+`
float sun(vec3 p) {
  vec2 w=vec2(p.y+(42.-p.x)*.18,p.z+(42.-p.x)*.61);
  float arch=13.-4.55*pow(abs(w.x)/3.5,1.53);
  float aperture=smoothstep(.82,1.3,w.y)*(1.-smoothstep(arch-.32,arch+.13,w.y))*
    (1.-smoothstep(3.19,3.64,abs(w.x)));
  float bars=smoothstep(.05,.23,abs(mod(w.x,2.33333)-1.1667));
  bars*=smoothstep(.027,.121,abs(mod(w.x+.389,.778)-.389));
  bars*=smoothstep(.04,.27,abs(mod(w.y+.46,2.8)-1.4));
  return aperture*(.12+.88*bars)*smoothstep(19.,38.,p.x);
}
float flank(vec3 p) {
  float spread=6.75-abs(p.y);
  vec2 w=vec2(p.x+spread*.54,p.z+spread*.72);
  float slot=abs(mod(w.x,5.25)-2.625);
  bool pane=w.x>5.25&&w.x<10.5 || w.x>21.&&w.x<31.5&&p.y<0. || w.x>36.75;
  float opening=(1.-smoothstep(1.29,1.6,slot))*smoothstep(4.73,5.05,w.y)*(1.-smoothstep(8.2,9.5,w.y));
  float rib=smoothstep(.025,.18,abs(mod(slot,1.03)-.515));
  return pane?opening*(.17+.83*rib)*exp(-.31*spread):0.;
}
void main() {
  vec3 origin=cameraWorld[3].xzy;
  vec3 ray=(mat3(cameraWorld)*eyeRay(tex)).xzy;
  float distanceToSurface=min(55.,length(ray)*depthAt(tex));
  ray=normalize(ray);
  float stride=distanceToSurface/32.;
  float jitter=hash(gl_FragCoord.xy);
  vec3 scattered=vec3(0.);
  for(int i=0;i<32;i++) {
    float d=(float(i)+jitter)*stride;
    vec3 p=origin+d*ray;
    float density=.62+.65*texture2D(matter,p.xy*.042+p.z*.022+seconds*.0014).r;
    float falloff=exp(-d*.039);
    float beam=sun(p)*(.41+3.0*pow(max(0.,dot(ray,normalize(vec3(1.,.18,.61)))),8.));
    float ceiling=exp(-.092*sq(p.z-6.));
    float nearWall=exp(-.63*sq(abs(p.y)-5.73)-.36*sq(p.z-3.11));
    float column=abs(mod(p.x+2.625,5.25)-2.625);
    float fire=nearWall*exp(-.7*column*column);
    float dust=(.00044+.0013*ceiling+.014*fire)*energy;
    scattered+=stride*density*falloff*(cold*(.032*beam+.045*flank(p)+.00036)+warm*dust*.80);
  }
  gl_FragColor=vec4(scattered,1.);
}`;

// Block contacts and undercuts are derived from neighbours in eye space.
// Reject depth steps larger than the sample radius, including the frame edge.
const occlusion = depths+`
vec3 positionAt(vec2 uv){
  vec2 centre=(floor(uv/stepUV+.25)+.5)*stepUV;
  return eyeRay(centre)*depthAt(centre);
}
vec3 shortTangent(vec3 p,vec2 offset) {
  vec3 a=positionAt(tex+offset)-p;
  vec3 b=p-positionAt(tex-offset);
  return abs(a.z)<abs(b.z)?a:b;
}
void main() {
  vec3 centre=positionAt(tex);
  vec3 ex=shortTangent(centre,vec2(stepUV.x,0.));
  vec3 ey=shortTangent(centre,vec2(0.,stepUV.y));
  vec3 n=normalize(cross(ex,ey));
  float turn=6.283185*hash(floor(gl_FragCoord.xy));
  vec2 along=vec2(cos(turn),sin(turn));
  float pixelSize=max(.00001,-2.*centre.z*stepUV.x*invProjection[0][0]);
  float radius=clamp(-centre.z*.093,.056,.67);
  float reach=clamp(radius/pixelSize,4.,96.);
  float ao=0.;
  for(int i=0;i<20;i++) {
    along=mat2(-.73737,.67549,-.67549,-.73737)*along;
    float stepSize=(float(i)+.52)/20.;
    vec2 sampleUV=tex+along*stepUV*(2.+reach*stepSize*stepSize);
    vec3 delta=positionAt(sampleUV)-centre;
    float distance=length(delta);
    float forward=max(0.,dot(n,delta)/max(.0001,distance)-.115);
    float term=forward*(1.-smoothstep(.0,radius,distance));
    ao+=term*float(all(greaterThan(sampleUV,vec2(0.)))&&all(lessThan(sampleUV,vec2(1.))));
  }
  gl_FragColor=vec4(vec3(clamp(1.-ao*.158,.24,1.)),1.);
}`;

const glowBlur = `
varying vec2 tex;
uniform sampler2D source; // previous level of the optical spread
uniform vec2 stride;      // separable filter in texture pixels
uniform float threshold;  // isolate HDR lights on the first downsample
void main(){
  vec3 light=texture2D(source,tex).rgb*.227027;
  light+=.316216*(texture2D(source,tex+1.384615*stride).rgb+texture2D(source,tex-1.384615*stride).rgb);
  light+=.070270*(texture2D(source,tex+3.230769*stride).rgb+texture2D(source,tex-3.230769*stride).rgb);
  float level=max(light.r,max(light.g,light.b));
  float lobe=max(0.,level-threshold)/max(.0001,level);
  gl_FragColor=vec4(min(light*lobe,vec3(13.)),1.);
}`;
const film = depths+`
uniform sampler2D exposed;  // full linear HDR frame
uniform sampler2D shafts;   // depth-clipped in-scattering
uniform sampler2D contact;  // contact shadow
uniform sampler2D core;     // near highlight diffusion
uniform sampler2D halo;     // middle-radius diffusion
uniform sampler2D scatter;  // wide optical spread
uniform sampler2D veil;     // very broad haze
uniform float flare;        // impulse on the last strike
uniform float exposure;     // manual exposure shared by the whole flight
uniform float weight;       // contribution of the incoming subframe
vec3 curve(vec3 value) {
  vec3 a=(value*(2.51*value+.03))/(value*(2.43*value+.59)+.14);
  return min(a,vec3(.99));
}
void main(){
  float z=depthAt(tex);
  vec3 hdr=texture2D(exposed,tex).rgb;
  vec3 glow=texture2D(core,tex).rgb*.22+texture2D(halo,tex).rgb*.21+
            texture2D(scatter,tex).rgb*.18+texture2D(veil,tex).rgb*.16;
  float ao=.27*texture2D(contact,tex).r;
  vec2 blur=stepUV*1.65;
  ao+=.1825*(texture2D(contact,tex+blur).r+texture2D(contact,tex-blur).r+
             texture2D(contact,tex+vec2(-blur.x,blur.y)).r+texture2D(contact,tex+vec2(blur.x,-blur.y)).r);
  vec3 light=texture2D(shafts,tex).rgb;
  float level=max(hdr.r,max(hdr.g,hdr.b));
  float transmit=exp(-.012*max(z-2.,0.));
  vec3 radiance=hdr*mix(ao,1.,smoothstep(.8,3.,level))*transmit;
  radiance+=glow*(.91+flare*.16)+light;
  vec2 offset=(tex-.5)*vec2(1.12,.92);
  float vignette=1.-.52*smoothstep(.023,.69,dot(offset,offset));
  vec3 result=curve(radiance*exposure*vignette*vec3(.972,1.06,1.13)*(1.-.2*flare));
  float intensity=dot(result,vec3(.2126,.7152,.0722));
  result=mix(vec3(intensity),result,.88);
  result+=navy*.058*(1.-smoothstep(0.,.29,intensity));
  result*=vec3(1.,1.024,1.055);
  result=mix(result,vec3(intensity),.28*smoothstep(.68,.99,intensity));
  result=clamp(result,vec3(.002),vec3(.979));
  gl_FragColor=vec4(result,weight);
}`;

const develop = depths+`
uniform sampler2D integrated;  // running average, linear display values
uniform float frameNumber;    // one grain pattern per finished frame
void main(){
  gl_FragColor=vec4(texture2D(integrated,tex).rgb,1.);
  #include <colorspace_fragment>
  float grain=(hash(gl_FragCoord.xy+mod(frameNumber,31.))-.5)*.008;
  gl_FragColor.rgb+=grain;
}`;

// The oak, silverware and the floor share the same shadow map. The source
// is below the floating lights so the roof cannot block the indoor light.
function candleShadows(renderer,scene) {
  const shadow=new THREE.WebGLRenderTarget(4096,1792,{
    depthTexture:new THREE.DepthTexture(4096,1792,THREE.UnsignedIntType),
  });
  const light=new THREE.OrthographicCamera(-22,22,9.625,-9.625,.025,7.9);
  light.up.set(0,0,1);
  light.position.set(20.64,4.16,-.918);
  light.lookAt(21,0,0);
  light.updateMatrixWorld();
  const depth=new THREE.MeshDepthMaterial({side:THREE.DoubleSide,colorWrite:false});
  const restore=[];
  scene.traverse(object=>{
    if(object.userData.pass==='hide' && object.visible) {
      object.visible=false;
      restore.push(object);
    }
  });
  scene.overrideMaterial=depth;
  renderer.setRenderTarget(shadow);
  renderer.render(scene,light);
  renderer.setRenderTarget(null);
  scene.overrideMaterial=null;
  restore.forEach(object=>{object.visible=true;});
  depth.dispose();
  lighting.canopyTransform.value.multiplyMatrices(light.projectionMatrix,light.matrixWorldInverse);
  lighting.canopyMap.value=shadow.depthTexture;
}

export function makeOptics(renderer,scene,camera,samples) {
  candleShadows(renderer,scene);
  const size=renderer.getDrawingBufferSize(new THREE.Vector2());
  const frame=(division=1,depth=false)=>new THREE.WebGLRenderTarget(
    Math.round(size.x/division), Math.round(size.y/division), {
      type: THREE.HalfFloatType, minFilter:THREE.LinearFilter, magFilter:THREE.LinearFilter,
      depthBuffer:depth,
    });
  const main=frame(1,true);
  main.samples=4;
  main.depthTexture=new THREE.DepthTexture(size.x,size.y,THREE.UnsignedIntType);
  const fog=frame(3), ao=frame(2), integrated=frame();
  const levels=[2,4,8,16].map(factor=>[frame(factor),frame(factor)]);
  const uniforms={
    ...lighting, nearFar:{value:new THREE.Vector2(camera.near,camera.far)},
    stepUV:{value:new THREE.Vector2(1/size.x,1/size.y)},
    cameraWorld:{value:camera.matrixWorld},invProjection:{value:camera.projectionMatrixInverse},
    sceneDepth:{value:main.depthTexture},exposed:{value:main.texture},shafts:{value:fog.texture},
    contact:{value:ao.texture},core:{value:levels[0][1].texture},halo:{value:levels[1][1].texture},
    scatter:{value:levels[2][1].texture},veil:{value:levels[3][1].texture},
    source:{value:null},stride:{value:new THREE.Vector2()},threshold:{value:0},exposure:{value:.43},
    integrated:{value:integrated.texture},weight:{value:1},frameNumber:{value:0},
  };
  const pass=fragmentShader=>new THREE.ShaderMaterial({ vertexShader:fullScreen,fragmentShader,
    uniforms,toneMapped:false,depthWrite:false,depthTest:false });
  const diffuse=pass(glowBlur), atmosphere=pass(volume), shadows=pass(occlusion), grade=pass(film);
  const output=pass(develop);
  grade.transparent=true;
  const screen=new THREE.Mesh(new THREE.PlaneGeometry(2,2),grade);
  screen.frustumCulled=false;
  const ortho=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  function draw(target,material){
    screen.material=material;
    renderer.setRenderTarget(target);
    renderer.render(screen,ortho);
  }
  // A single scene-derived HDR environment. Captured at a fixed time to
  // keep an isolated ?t seek exactly consistent with the animated capture.
  const cube=new THREE.WebGLCubeRenderTarget(384,{type:THREE.HalfFloatType,
    generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});
  const probe=new THREE.CubeCamera(.06,62,cube);
  probe.position.set(12.71,2.57,1.58);
  lighting.probeReady.value=0;
  probe.update(renderer,scene);
  lighting.roomMap.value=cube.texture;
  lighting.probeReady.value=1;
  return (sample, frameNumber)=>{
    renderer.setRenderTarget(main);
    renderer.render(scene,camera);
    draw(fog,atmosphere);
    draw(ao,shadows);
    let prev=main;
    for(const [left,right] of levels) {
      uniforms.threshold.value=prev===main?.86:0;
      uniforms.source.value=prev.texture;
      uniforms.stride.value.set(1.27/left.width,0);
      draw(left,diffuse);
      uniforms.threshold.value=0;
      uniforms.source.value=left.texture;
      uniforms.stride.value.set(0,1.27/right.height);
      draw(right,diffuse);
      prev=right;
    }
    // First tap completely replaces the previous frame. Repeatable seeks do
    // not require pre-roll and no foreground edge is smeared by depth filters.
    uniforms.weight.value=1/(sample+1);
    renderer.autoClear=sample===0;
    draw(integrated,grade);
    renderer.autoClear=true;
    if (sample===samples-1) {
      uniforms.frameNumber.value=frameNumber;
      draw(null,output);
    }
  };
}
