import * as THREE from 'three';

const TAU = 2 * Math.PI;
const {sin, cos, sqrt} = Math;

// One continuous strip per filament. A projected tangent keeps the narrowest
// strands antialiased at every distance, including along the silhouette.
export function makeThreads(add, random) {
  const coords = [], offsets = [], tangents = [], props = [], indices = [];
  function ribbon(path, width, gain, kind, phase, segments = 224) {
    for(let i=0; i<=segments; i++) {
      const u = i / segments;
      const p = path(u);
      const tangent = path(u+0.0002).sub(path(u-0.0002)).normalize();
      const k = coords.length/3;
      for(const side of [-1,1]){
        coords.push(...p);
        tangents.push(...tangent);
        offsets.push(u,side);
        props.push(width,gain,kind,phase);
      }
      if (i) indices.push(k-2,k,k-1,k,k+1,k-1);
    }
  }

  for (let j=0; j<8; j++){
    const phase = random()*TAU;
    const angle = random()*TAU;
    const inclination = .4+2.28*random();
    const tilt = new THREE.Euler(inclination, angle, phase);
    for(let k=0;k<12;k++){
      const lane = k/11-.5;
      const base = .993+.08*random();
      ribbon(u => {
        const a = TAU*u;
        const b = sin(2*a+phase)*.31 + sin(3*a+angle)*.13 +
          lane*(.23+.21*sin(a+angle)+.12*cos(3*a+phase));
        const r = base + .055*cos(3*a+angle+lane) + .02*sin(a*7+phase);
        return new THREE.Vector3(cos(a)*cos(b),sin(b),sin(a)*cos(b))
          .multiplyScalar(r).applyEuler(tilt);
      }, .5+random()*.55, .09+random()**3*.43, 0, phase+lane*.7);
    }
  }

  // Detached orbital trails share the rotation of the shell.
  for(let j=0;j<3;j++){
    const tilt = new THREE.Euler([1.28,1.15,1.45][j],0,0);
    for(let k=0;k<5;k++){
      const r = [1.86,1.48,2.05][j]+k*.024;
      ribbon(u=>{
        const a = TAU*u;
        return new THREE.Vector3(cos(a)*r,sin(a)*r,k*.009)
          .applyEuler(tilt).applyAxisAngle(new THREE.Vector3(0,0,1),[-.15,.16,-.24][j]);
      }, k === 0 ? 1.3 : .64,k===0 ? .84 : .17,1, j*2.27+k*.06,320);
    }
  }
  const g=new THREE.BufferGeometry();
  for(const [key, array, count] of [['position',coords,3],['along',tangents,3],['wing',offsets,2],['params',props,4]]){
    g.setAttribute(key,new THREE.Float32BufferAttribute(array,count));
  }
  g.setIndex(indices);
  add(g,{
    vertex: `
    attribute vec3 along;
    attribute vec2 wing;
    attribute vec4 params;
    varying vec3 tint;
    varying float side;
    void main(){
      vec4 p=modelViewMatrix*vec4(position,1.);
      vec4 c=projectionMatrix*p;
      vec4 b=projectionMatrix*(p+modelViewMatrix*vec4(along*.01,0.));
      vec2 viewport=vec2(640.,360.);
      vec2 axis=normalize(viewport*(b.xy/b.w-c.xy/c.w));
      side=wing.y;
      float u=wing.x*6.283185 + params.w - t*(.84+.41*params.z);
      float glint=pow(.5+.5*cos(u),52.);
      float w=params.x + params.z*glint*2.;
      vec2 xy=viewport*c.xy/c.w;
      c.xy+=vec2(-axis.y,axis.x)*side*w/viewport*c.w;
      float front=smoothstep(-.07,.24,p.z+cameraPosition.z);
      float vis=max(front,smoothstep(.96,1.04,length(xy)/radius));
      float f=sin(u*3.+.6*sin(4.*u))*.5+.5;
      float energy = mix(.17+.88*f*f, .12+.57*f,params.z)+glint*1.7;
      float s=sin(u+wing.x*6.283185);
      vec3 hue=mix(iris,s>0.?ice:rose,abs(s)*.7);
      tint=mix(hue,pearl,.18+.48*glint)*vis*energy*params.y*ball;
      gl_Position=c;
    }`,
    fragment: `
    varying vec3 tint;
    varying float side;
    void main(){gl_FragColor=vec4(tint*.5*(1.-abs(side)),1.);}`
  },2);
}

// Pixel-sized, velocity-aligned quads. The shutter samples the same analytic
// path at two instants so frozen and realtime frames have identical trails.
export function makeCloud(add, random) {
  const origins=[], destinations=[], traits=[];
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,1,-1,0,-1,1,0,1,1,0],3));
  g.setIndex([0,1,2,2,1,3]);
  // The permanent dust comes first, so the draw can omit the expired burst.
  g.instanceCount=14900;
  for(let i=0;i<g.instanceCount;i++){
    const dust = i < 2400;
    const near = i < 78;
    const a = random()*TAU;
    const y = random()*2-1;
    const r = (dust ? 1 : .9 + .27*random()**2) * sqrt(1-y*y);
    destinations.push(r*cos(a),y,r*sin(a));
    let x = (random()-.5)*15;
    let h = (random()-.5)*10;
    if (!dust && random()<.76){
      const group = (i%5)*1.2566;
      h = .35*x+1.2*sin(x*.8+group)+.37*sin(x*1.3+group)+(random()+random()-1)*2.6;
    }
    origins.push(x,h,near ? 3.7+random()*2 : random()*7-4);
    traits.push(random(), random(), random(), near ? 2 : dust ? 1 : 0);
  }
  for (const [key, array, size] of [['origin',origins,3],['dest',destinations,3],['trait',traits,4]]){
    g.setAttribute(key,new THREE.InstancedBufferAttribute(new Float32Array(array),size));
  }
  add(g,{
    vertex: `
    attribute vec3 origin,dest;
    attribute vec4 trait;
    varying vec2 uvp;
    varying vec3 tint;
    varying float blurred, tail, star;
    float convergence(float time){
      float s=clamp((time-1.42-.32*trait.x)/(1.40+.22*trait.y-.21*trait.x),0.,1.);
      return s*s*s*(10.+s*(-15.+6.*s));
    }
    vec3 path(float time, float amount){
      float phase = trait.z*6.283185;
      vec3 p=origin+vec3(sin(phase+time*.66),cos(phase-time*.45),sin(phase+time*.5))*.19;
      if(trait.w>0.) return p;
      float a=amount*(1.45+trait.y*1.8)+time*.046;
      p.xy=mat2(cos(a),sin(a),-sin(a),cos(a))*p.xy;
      float release = max(0.,time-3.04-trait.x*.52);
      float explosion=release*release/(.29+release*release);
      float r=1.21-.14*smoothstep(2.78,3.09,time)+explosion*(1.5+trait.y*6.);
      vec3 q=dest*r;
      float b=.2*time+.6*amount+.17*explosion;
      q.xz=mat2(cos(b),sin(b),-sin(b),cos(b))*q.xz;
      return mix(p,q,amount);
    }
    void main(){
      float amount=convergence(t);
      vec3 p=path(t,amount), old=path(t-.026,convergence(t-.026));
      vec4 c=projectionMatrix*modelViewMatrix*vec4(p,1.);
      vec4 b=projectionMatrix*modelViewMatrix*vec4(old,1.);
      vec2 viewport=vec2(640.,360.);
      vec2 delta=viewport*(c.xy/c.w-b.xy/b.w);
      vec2 axis=normalize(delta+vec2(.001,0.));
      float intensity=pow(trait.z,5.);
      float w=(.95+1.45*intensity)*clamp(8./max(1.,c.w),.74,1.8);
      float speed=min(58.,length(delta));
      blurred=smoothstep(2.7,5.2,p.z);
      star=step(.997,trait.z)*(1.-blurred);
      w+=blurred*8.+star*5.;
      tail=speed/(w+speed);
      uvp=position.xy;
      vec2 offset=axis*(uvp.x*(w+speed*.5)-speed*.5)+vec2(-axis.y,axis.x)*w*uvp.y;
      float side=dest.x+.27*sin(trait.x*20.);
      vec3 hue=mix(iris,side>0.?rose:ice, .93*smoothstep(.1,.82,abs(side)));
      tint=mix(hue,pearl,.54*intensity);
      float flicker=.71+.29*sin(2.1*t+trait.x*42.);
      float lum=(.28+.87*intensity)*flicker;
      if(trait.w<.5){
        float front=max(smoothstep(-.5,.3,p.z),smoothstep(.92,1.12,length(viewport*c.xy/c.w)/radius));
        lum*=mix(.79+.75*tail,.09+.22*front+.17*flash,amount);
        lum*=1.-smoothstep(3.53+trait.y*.3,4.17+trait.y*.42,t);
      }else{
        lum*=.72-.33*settle;
      }
      tint*=lum*(1.-.75*blurred)*(1.-.34*tail);
      c.xy+=offset/viewport*c.w;
      gl_Position=c;
    }`,
    fragment: `
    varying vec2 uvp;
    varying vec3 tint;
    varying float blurred, tail, star;
    void main(){
      float d=dot(uvp,uvp);
      float spot=exp(-d*(4.4+star*17.));
      float sparkle=exp(-abs(uvp.x*uvp.y)*88.)*max(0.,1.-d);
      float k=mix(spot+star*sparkle, (1.-smoothstep(.23,1.,d))*.54,blurred);
      gl_FragColor=vec4(tint*.5*k*(1.+tail*.77*uvp.x),1.);
    }`
  },3);
  return g;
}
