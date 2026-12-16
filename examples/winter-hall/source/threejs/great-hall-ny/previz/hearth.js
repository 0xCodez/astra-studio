import * as THREE from 'three';
import { lighting } from './finishes.js';
import { toThree } from './main.js';

// Integrate emission and absorption through an advected volume. The camera
// sees the side of the flame when it rounds the bowl. No textured cards.
const flameVertex = `
varying vec3 eyeLocal, hit;
void main(){
  hit=position;
  eyeLocal=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz;
  gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
}`;

const flameFragment = `
uniform sampler2D matter; // band-limited turbulence
uniform float seconds;    // seconds from the start of the flight
uniform float sourceID;   // different phase for each real bowl
uniform vec3 warm;        // hot gas
uniform vec3 glint;       // brightest coals
uniform vec3 fireTone;    // cool end of the flame
uniform float energy;     // light response at midnight
uniform float rows;       // number of burning logs across the source
varying vec3 eyeLocal, hit;
float sat(float v) {return clamp(v,0.,1.);}
float turbulence(vec3 p) {
  vec4 a=textureLod(matter,p.xy*.166+p.z*vec2(.112,.025),.0);
  vec4 b=textureLod(matter,p.zy*.125-p.x*vec2(.29,.017),.0);
  return dot(a,vec4(.42,.221,.046,.013))+dot(b,vec4(.19,.085,.022,.003));
}
void main(){
  vec3 rd=normalize(hit-eyeLocal);
  vec3 ends=(sign(rd)*.5-hit)/rd;
  float span=min(ends.x,min(ends.y,ends.z));
  if(span<=.00001)discard;
  float clock=seconds+sourceID*4.416;
  float pitch=.92+.064*sin(clock*6.7)+.03*cos(clock*11.3);
  float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  const int steps=36;
  float dx=span/float(steps);
  vec3 position=hit+rd*dx*noise;
  vec3 radiance=vec3(0.);
  float transparency=1.;
  for(int i=0;i<steps;i++) {
    vec3 p=position;
    float height=p.y+.5;
    float advect=clock*1.13;
    vec3 loc=vec3(p.x*rows,height,p.z);
    float twist=turbulence(vec3(loc.x*1.07,loc.y-advect*.72,loc.z*.64))-.5;
    float rise=height*height;
    p.x+=(.095+.38*height)*twist+.024*sin(clock*3.74+height*9.3+sourceID);
    p.z+=.071*height*sin(clock*3.32+loc.x*2.)+.054*twist;
    vec3 rolling=vec3(p.x*rows*1.7,height*1.68-advect,p.z*.92);
    float flame=turbulence(rolling+twist*.55);
    float tongues=turbulence(rolling*vec3(2.32,2.32,1.59)-vec3(.1,advect*.26,.33));
    float swerve=6.283185*(p.x*rows*1.29+twist*.39+.046*sin(clock*4.51+sourceID));
    float jets=.195*cos(swerve)+.113*sin(swerve*1.91-advect*3.);
    float radial=length(p.xz*vec2(1.76,3.41));
    float body=.6-.82*radial-height*(1.02+.39*height)/pitch;
    float fuel=body+jets+(flame-.5)*1.62+(tongues-.5)*.95+twist*.29;
    float edge=1.-smoothstep(.375,.5,max(abs(position.x),abs(position.z)));
    float root=smoothstep(.004,.068,height)*(1.-smoothstep(.72,.98,height));
    float temp=sat(1.42*fuel+.38*tongues-.076);
    float sheet=.23+.77*exp(-150.*(fuel-.31)*(fuel-.31));
    float gas=smoothstep(.0,.104,fuel)*edge*root*sheet;
    float smoke=(.1+.22*rise)*smoothstep(.46,.77,flame)*edge*(1.-smoothstep(.12,.39,radial*.5));
    float extinction=1.-exp(-dx*(gas*2.7+smoke*1.61));
    vec3 red=fireTone*vec3(1.,.35,.12);
    vec3 colour=mix(red,warm*vec3(1.,.91,.62),smoothstep(.1,.92,temp));
    colour=mix(colour,glint,.27*smoothstep(.84,1.,temp));
    radiance+=transparency*edge*root*dx*(colour*gas*(6.7+25.*temp*temp)+
               fireTone*.61*smoke*(1.-height));
    transparency*=1.-extinction;
    if(transparency<.018)break;
    position+=rd*dx;
  }
  if(dot(radiance,vec3(1.))<.0001 && transparency>.99)discard;
  gl_FragColor=vec4(radiance*(.86+.14*energy),1.-transparency);
  #include <colorspace_fragment>
}`;

const unitVolume = new THREE.BoxGeometry();
export function lightFires(scene, sconces) {
  const sources = [
    ...sconces.map(([x,y,z])=>({x,y,z,width:.602,depth:.582,height:.973,rows:2.84})),
    {x:15.75,y:5.86,z:2.808,width:.792,depth:.641,height:.81,rows:3.3},
    {x:24,y:6.09,z:.204,width:3.28,depth:.84,height:1.49,rows:6.3},
  ];
  for (const [index,source] of sources.entries()) {
    const { x,y,z,width,depth,height,rows }=source;
    const volume=new THREE.Mesh(unitVolume,new THREE.ShaderMaterial({
      uniforms:{ ...lighting,sourceID:{value:index},rows:{value:rows} },
      vertexShader:flameVertex,fragmentShader:flameFragment,depthWrite:false,transparent:true,
      blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,
    }));
    volume.position.set(...toThree([x,y,z+height*.5]));
    volume.scale.set(...toThree([width,depth,height]));
    volume.userData.pass='hide';
    volume.name='Fire volume '+index;
    volume.renderOrder=2;
    scene.add(volume);
  }
  return sources;
}
