const noise = `
uniform sampler2D field;
float n(vec2 p){
  vec2 f = fract(p);
  return texture2D(field,(floor(p)+f*f*(3.-2.*f)+.5)/256.).r;
}
float fog(vec2 p){
  mat2 m = mat2(1.74,1.12,-1.12,1.74);
  float v = n(p)*.51;
  for(int i=1; i<5; i++){
    p = m*p+3.;
    v += n(p)*(.51/exp2(float(i)));
  }
  return v;
}
float sq(float x){return x*x;}
`;

export const sky = {fragment: noise + `
varying vec2 px;
void main(){
  vec2 p = px/360.;
  vec2 q = mat2(.94,-.342,.342,.94)*p;
  float d = length(p);
  vec2 ray = normalize(p);
  vec2 uv = q*vec2(1.9,3.8)/(1.+zoom*.48) + vec2(-t*.041,.02*t);
  float clouds = fog(uv + 2.8*fog(uv*.83+17.));
  float w = q.y + .19*sin(2.7*q.x + .31*t) + .38*(clouds-.5);
  float veil = (.15+.85*exp(-sq(w/.42)))*sq(clouds);
  vec3 hue = mix(ice,rose,smoothstep(-1.7,1.7,q.x));
  vec3 col = ink + mix(iris,hue,.32) * veil * (.28+.075*power-.18*settle);
  col += iris*(.05+.07*power-.09*settle)*exp(-2.4*d*d);
  col = mix(col,ink,ball*.95*(1.-smoothstep(.82,1.06,length(px)/radius)));
  float edge = abs(length(px)-radius);
  col += ball * mix(iris,hue,.32) * (.22*exp(-edge/22.)+.08*exp(-edge/105.));
  float spokes = flash>0. ? sq(n(ray*34.+.7*t))*n(ray*103.-.74*t) : 0.;
  col += (iris+.12*rose)*flash*(.06+.30*spokes)*exp(-d*d*1.24);
  col = mix(ink, col, 1.-.79*smoothstep(.68,2.08,d));
  gl_FragColor=vec4(.5*col,1.);
}` };

// Domain-warped fibre contours on the sphere. The reflection shifts with the view.
export const glass = {
  vertex: `
  varying vec3 local, viewN, viewV;
  void main(){
    local = position;
    vec4 p = modelViewMatrix*vec4(position,1.);
    viewN = normalMatrix*normal;
    viewV = -p.xyz;
    gl_Position = projectionMatrix*p;
  }`,
  fragment: noise + `
  varying vec3 local, viewN, viewV;
  void main(){
    vec3 N=normalize(viewN), V=normalize(viewV);
    float z=max(dot(N,V),0.);
    vec2 p=vec2(local.x+.54*local.z,local.y-.34*local.z);
    float f=fog(2.2*p+.55*fog(p*3.+t*.12)+.08*t);
    float filaments=.5+.5*cos(84.*f+20.*p.y);
    float rim=pow(1.-z,2.3);
    float side=dot(N.xy,vec2(-.84,.54));
    vec3 tint=mix(iris,side>0.?ice:rose,smoothstep(.12,.96,abs(side))*.83);
    float k = rim*(.34+f) + .20*filaments*filaments*f + sq(f)*.13;
    vec3 col=tint*k + pearl*.5*pow(rim,3.);
    col += tint*(.045+.22*flash)*smoothstep(.28,.78,f);
    gl_FragColor=vec4(.5*col*ball,1.);
  }`
};

export const flare = {fragment: noise + `
varying vec2 px;
float band(float x, float width){return exp(-abs(x)/width);}
vec3 wave(vec2 p) {
  float r = length(p*vec2(.93,1.12));
  vec2 ray = normalize(p);
  float a = atan(ray.y,ray.x);
  float ripple = n(6.*p/360.+.44*t)+.28*n(15.*p/360.-.23*t);
  float dist = r-565.*swell + (ripple-.65)*13.;
  float light = .36+.64*sq(sin(a*2.-.8));
  vec3 hue = mix(iris, p.x>0.?rose:ice, .65*abs(cos(a)));
  float echo = band(dist+24.+14.*sin(a*3.+t),2.6);
  float front = band(dist,1.8)+.34*band(dist,12.);
  float wake = smoothstep(-138.,0.,dist)*(1.-smoothstep(-6.,2.,dist));
  return (hue*(front + echo*.27 + wake*.48*ripple) + pearl*.45*band(dist,1.))
    * light * smoothstep(.18,.45,swell)*(1.-smoothstep(.78,.969,swell));
}
void main(){
  vec2 p=px-vec2(0.,logoY);
  float d=length(p);
  float charge = .035+.79*power+.7*flash-.795*settle;
  bool activeWave = swell>.18 && swell<.969;
  if (!activeWave && d>395. && (power<.12 || settle>.99)) discard;
  vec3 col = activeWave ? wave(px) : vec3(0.);
  col += mix(iris,rose,.25)*charge*(.17*band(d,92.)+.62*band(d,32.));
  col += iris*settle*(.34*band(d,44.)+.10*band(d,160.));
  col += flash*(.29*iris+.085*pearl)*exp(-sq(d/209.));
  col += pearl*charge*(1.1*band(d,17.)+flash*1.25*band(d,55.));
  float beam = band(p.x,156.+flash*222.) * (band(p.y,1.35)+.24*band(p.y,9.));
  col += (iris+.32*ice)*beam*(.18*power+flash*1.25)*(1.-settle);

  // Four concave facets tighten into the studio mark as the shell evaporates.
  float size = mix(5.+power*54.+flash*58.,57.,settle);
  vec2 v=abs(p)/vec2(.82,1.)/size;
  float contour = length(max(1.-v,0.))-1.;
  float shape = smoothstep(-.8,.8,contour*size)*(1.-smoothstep(.82,1.,max(v.x,v.y)));
  float facets = smoothstep(-.016,.016,v.x-v.y);
  if(p.x*p.y<0.) facets=1.-facets;
  vec3 gem = mix(mix(iris,ice,.36),pearl,.02+.88*facets+.25*v.y);
  col += mix(pearl,.54*gem,settle)*shape*(.22+power);
  col += pearl*(band(p.x,.9)*band(p.y,38.)+band(p.y,.76)*band(p.x,80.))
          *charge*(1.-settle);
  // Dither before quantisation to preserve the gentle falloff around the mark.
  float rounding = fract(dot(gl_FragCoord.xy,vec2(.75487767,.56984029)));
  gl_FragColor=vec4(max(.5*col+(rounding-.5)/255.,0.),1.);
}` };

// Reuse the scene's mip chain as a low-cost, multi-scale diffusion filter.
export const finish = {fragment: `
uniform sampler2D bufferTex, letters;
varying vec2 px;
void main(){
  vec2 uv=gl_FragCoord.xy/vec2(1280.,720.);
  vec3 color=texture2D(bufferTex,uv).rgb*2.;
  vec3 haze=vec3(0.);
  for (int i=1;i<=5;i+=2){
    vec3 tap = textureLod(bufferTex,uv,float(i)).rgb*2.;
    haze += max(tap-ink-.035,0.)*(.29-.020*float(i));
  }
  color += haze*vec3(.76,.71,1.);
  vec3 high=max(color-.48,0.);
  color=min(color,vec3(.48)) + .52*(1.-exp(-high/.52));
  if (fade>0. && abs(px.y+63.)<60.) {
    vec2 origin = px+vec2(0.,63.+8.*(1.-fade));
    vec2 coord = origin/(vec2(900.,110.)*(1.+.085*(1.-fade)))+.5;
    float mask = textureLod(letters,coord,1.).a;
    float soft = textureLod(letters,coord,4.6).a;
    color += soft*fade*(1.-.86*fade)*iris;
    color = mix(color,pearl,mask*fade);
  }
  float grain = fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  gl_FragColor=vec4(color+(grain-.5)*.013,1.);
}` };
