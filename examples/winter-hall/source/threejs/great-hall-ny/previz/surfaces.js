// Coordinates in these shaders follow the shot: +X toward the window,
// +Y across the tables, +Z up. Convert to Three axes only at the boundaries.
export const hallVertex = `
attribute vec3 wearMask;       // FBX wear, cavity and material-specific channels
uniform float seconds;         // continuous clock for the wick and fabric
varying vec3 world, normalHall, local, wear;
varying vec2 pattern;
varying float variation;
void main() {
  mat4 transform = modelMatrix;
  #ifdef USE_INSTANCING
    transform = modelMatrix * instanceMatrix;
  #endif
  vec4 point = transform * vec4(position, 1.);
  #ifdef USE_FLAME
    float azimuth=dot(transform[3].xyz,vec3(7.87,1.96,4.32));
    float motion=sin(azimuth+seconds*12.1)+.46*cos(azimuth*.73+seconds*24.2);
    float bend=pow(max(position.y/.038,0.),1.97);
    point.x+=.005*motion*bend;
    point.z+=.003*cos(azimuth+seconds*7.1)*bend;
    point.y+=.0031*motion*bend;
  #endif
  #ifdef USE_CLOTH
    if (abs(point.z)>6.27 && position.y<-.58) {
      float fall=smoothstep(.58,3.85,-position.y);
      point.z+=.021*fall*sin(position.x*7.6+position.y*2.56+seconds*2.31);
    }
  #endif
  vec3 scaled = normal / vec3(dot(transform[0].xyz, transform[0].xyz),
    dot(transform[1].xyz, transform[1].xyz), dot(transform[2].xyz, transform[2].xyz));
  world = point.xzy;
  normalHall = normalize(mat3(transform) * scaled).xzy;
  local = position.xzy;
  pattern = uv;
  wear = wearMask;
  variation = fract(dot(transform[3].xyz, vec3(.75487,.43863,.94133)));
  gl_Position = projectionMatrix * viewMatrix * point;
}`;

const surfaceTools = `
uniform sampler2D matter;  // periodic noise, coarse to fine
uniform samplerCube roomMap; // linear HDR, captured from the actual room
uniform sampler2D canopyMap; // nearest surface below the suspended candles
uniform mat4 canopyTransform; // world to the canopy depth pass
uniform float probeReady;   // zero during the cube capture
uniform float seconds;      // deterministic sample time
uniform float energy;       // illumination of all practicals
uniform float flare;        // attack of the last bell
uniform float wave;         // travelling highlight in metres above the floor
uniform vec3 warm;          // candle spectrum
uniform vec3 cold;          // moon spectrum
uniform vec3 navy;          // night sky
uniform vec3 fireTone;      // ember spectrum
uniform vec3 glint;         // cream reflection
uniform vec3 gilding;       // oxidised gold
uniform vec3 pigment;       // base albedo in linear space
uniform float roughness;    // brushed to polished
uniform float metalness;    // dielectric to conductor
uniform float glow;         // emissive power
varying vec3 world, normalHall, local, wear;
varying vec2 pattern;
varying float variation;
float sat(float v) {return clamp(v,0.,1.);}
float sq(float x){return x*x;}
float hash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
  p3 += dot(p3,p3.yzx + 33.33);
  return fract((p3.x+p3.y)*p3.z);
}
float grain(vec2 p) {return dot(texture2D(matter,p), vec4(.48,.28,.16,.08));}
float strip(float x,float w) {
  float aa = max(fwidth(x)*.65,.0004);
  return (1. - smoothstep(w-aa, w+aa, abs(x))) * min(1., 2.*w/aa);
}
vec2 planar(vec3 p, vec3 n) {
  vec3 a = abs(n);
  return a.z > max(a.x,a.y) ? p.xy : (a.x>a.y ? p.yz : p.xz);
}
vec3 relief(vec3 base, float height) {
  vec3 dx = dFdx(world), dy = dFdy(world);
  vec3 r1 = cross(dy,base), r2 = cross(base,dx);
  float det = dot(dx,r1);
  vec3 grad = dFdx(height)*r1 + dFdy(height)*r2;
  return normalize(base - sign(det) * grad / max(1.e-9,abs(det)));
}
float pillarDistance(float x) {return abs(mod(x+2.625,5.25)-2.625);}
float rowDistance(float y) {return abs(mod(y,3.) - 1.5);}
float windowShadow(vec3 p) {
  vec2 hit = vec2(p.y+(42.-p.x)*.172,p.z+(42.-p.x)*.61);
  float arch = 13. - 4.55*pow(abs(hit.x)/3.5,1.48);
  float mask = smoothstep(.7,1.2,hit.y)*(1.-smoothstep(arch-.3,arch+.3,hit.y));
  mask *= 1.-smoothstep(3.32,3.62,abs(hit.x));
  float post = abs(mod(hit.x,2.33333)-1.16666);
  float bar = abs(mod(hit.y-1.+1.4,2.8)-1.4);
  return mask*(.22+.78*smoothstep(.04,.22,post)*smoothstep(.03,.18,bar));
}
float flamePulse(float phase) {
  return 1. + .055*sin(13.2*seconds+phase) + .041*sin(22.8*seconds+phase*1.72) + .025*cos(seconds*37.+phase*.4);
}
float contactLight(vec3 worldPosition, vec3 n) {
  if(worldPosition.z>3.86) return 1.;
  vec4 clip=canopyTransform*vec4((worldPosition+n*.004).xzy,1.);
  vec3 projected=clip.xyz*.5+.5;
  if(any(greaterThan(abs(projected.xy-.5),vec2(.49))))return 1.;
  vec2 offset=vec2(.83)/vec2(textureSize(canopyMap,0));
  float occlusion=0.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) {
    float caster=texture2D(canopyMap,projected.xy+vec2(float(x),float(y))*offset).r;
    float gradient=projected.z-caster;
    occlusion+=smoothstep(.0018,.0048,gradient);
  }
  return 1.-occlusion*(1.-smoothstep(2.9,3.86,worldPosition.z))/9.;
}
`;

const pigments = `
void surface(inout vec3 albedo,inout vec3 n,inout float rough,inout float metal,
             inout vec3 emission,inout float ao) {
  vec3 p=world;
  vec2 uvw=planar(p,n);
  vec4 noise=texture2D(matter,uvw*.56);
  vec4 fine=texture2D(matter,uvw*3.35);
  float grit=dot(fine-.5,vec4(.28,.32,.24,.16));
  float cameraRange=length(cameraPosition.xzy-p);
  float closeUp=1.-smoothstep(5.,23.,cameraRange);
  #if defined(USE_STONE) || defined(USE_FLOOR)
    vec2 size=vec2(.82,.40);
    #ifdef USE_FLOOR
      size=vec2(1.05,.75);
    #endif
    vec2 masonry = uvw/size;
    #ifdef USE_STONE
      masonry.x += floor(masonry.y)*.5;
      masonry.x += .18*floor(min(1.,abs(n.x))+.45);
    #endif
    vec2 cell=floor(masonry);
    float id=hash(cell);
    vec2 face=(.5-abs(fract(masonry)-.5))*size;
    float seam=min(face.x,face.y) + (fine.r-.5)*.009 + .003*(fine.b-.5);
    float bevel=smoothstep(.003,.024,seam);
    float joint=strip(seam,.0075);
    float height=.008*bevel+.005*noise.g+.002*fine.g+.001*grit;
    n=relief(n,height*(.33+.67*closeUp));
    albedo*=.52+.31*id+.28*noise.r+.21*noise.g+.28*grit;
    albedo*=1. - .45*joint;
    ao*=.76+.24*bevel;
    rough=clamp(rough+.2*(noise.r-.5)+grit*.17,.23,1.);
    #ifdef USE_STONE
      float rise=p.z-3.17;
      float soot=smoothstep(0.,.32,rise)*(1.-smoothstep(.26,2.4,rise))*
        (1.-smoothstep(.02,.22+.39*max(0.,rise),pillarDistance(p.x)));
      albedo*=1.-soot*(.25+.32*noise.r)*smoothstep(5.7,6.3,abs(p.y));
      ao*=.61+.39*smoothstep(0.,.44,p.z);
      ao*=.83+.17*smoothstep(.24,.63,pillarDistance(p.x));
    #else
      float end=max(6.-p.x,p.x-32.);
      float shade=1.-smoothstep(-.16,.46,max(rowDistance(p.y)-.87,end));
      ao*=1.-.77*shade;
      ao*=1.-.64*smoothstep(5.74,6.71,abs(p.y));
      float moisture=smoothstep(.44,.69,noise.r*.75+noise.g*.25)*(1.-smoothstep(1.,12.,p.x));
      albedo*=1.-moisture*.48;
      metal=.08+moisture*.48;
      rough=.62-.43*moisture;
    #endif
  #elif defined(USE_WOOD) || defined(USE_BOARD)
    vec2 plank=uvw;
    #ifdef USE_WOOD
      if (abs(n.z)<.4 && (abs(p.y)>6. || p.z>6.5 || p.x<.5)) plank=uvw.yx;
    #endif
    vec2 grainUV = plank*vec2(.19,2.8);
    float seed=hash(floor(vec2(plank.y/.215,plank.x/3.5)));
    grainUV.y+=.116*noise.r+.024*noise.g;
    vec4 fibres=texture2D(matter,grainUV);
    float rings=.5+.5*sin(72.*(grainUV.y+.064*fibres.r+.008*fibres.g));
    float gaps=strip(abs(fract(plank.y/.215+.5)-.5)*.215,.00185);
    float streak=dot(fibres,vec4(.44,.34,.14,.08));
    float wearEdge=smoothstep(.45,.5,max(abs(local.y),abs(local.x)))*float(abs(n.z)>.55);
    albedo*=.32+1.04*streak+.17*rings+.14*noise.r;
    albedo*=mix(vec3(.9,.73,.58),glint*1.35,wearEdge);
    float ridge=.003*streak+.0005*rings;
    #ifdef USE_BOARD
      float radial=length(vec2(mod(p.x+.17,.91)-.455,abs(p.y)-floor(abs(p.y)/3.)*3.-1.16));
      float ring=strip(radial-.056,.0035)*smoothstep(.32,.74,noise.r);
      albedo*=(1.-.74*gaps)*(1.-.36*ring)*(.79+.4*seed);
      rough-=.15*noise.r;
      ridge-=.003*gaps;
    #endif
    n=relief(n,ridge*(.18+.82*closeUp));
    rough+=.17*(fibres.g-.5);
  #elif defined(USE_RUG) || defined(USE_RUNNER)
    #ifdef USE_RUG
      float width=.424;
      vec2 textile=vec2(p.x,p.y);
    #else
      float width=.163;
      vec2 textile=vec2(p.x,mod(p.y,3.)-1.5);
    #endif
    vec2 clothUV=textile/width;
    float edge=abs(clothUV.y);
    vec2 motif=vec2(mod(clothUV.x+1.,2.)-1.,clothUV.y);
    float star=length(motif)*(.83+.17*cos(8.*atan(motif.y,motif.x)));
    float lace=strip(star-.34,.016)+strip(dot(abs(motif),vec2(1.))-.65,.017);
    float braid=strip(edge-.773-.067*cos(32.*clothUV.x),.021)+strip(edge-.919,.018)+strip(edge-.66,.019);
    albedo=mix(pigment*(.77+.33*noise.r),gilding,.57*sat(lace+braid));
    rough=.78;
    ao*=.85+.22*fine.g;
  #elif defined(USE_CLOTH)
    vec2 weave=pattern*350.;
    float rib=sin(weave.x)*sin(weave.y);
    albedo*=.72+.25*noise.g+.19*fine.b+.095*rib*closeUp;
    albedo*=1.-wear.g*.38;
    if(abs(world.y)>6.27 && local.z<-.58) {
      float u=abs(local.x);
      float fall=-local.z-.58;
      float hem=3.46-u*.433-fall;
      float edge=min(.593-u,hem);
      float stitch=strip(edge-.047,.006)+strip(edge-.124,.005);
      float knot=strip(abs(mod(fall+.054,.108)-.054)*.43+abs(edge-.085)-.024,.0045);
      float chain=strip(edge-.085-.018*cos(fall*58.),.0045);
      float braid=sat(stitch+chain+knot);
      float brocade=strip(sin(u*24.)*sin(fall*14.)-.73,.084);
      albedo*=1.-.097*brocade;
      albedo=mix(albedo,gilding*.61,braid);
      metal=mix(metal,.62,braid);
      rough=mix(rough,.43,braid);
    }
    n=relief(n,.00028*closeUp*rib);
  #elif defined(USE_NEEDLES)
    float across=abs(pattern.x-.5)*2.;
    float along=pattern.y;
    float tip=.984-.36*along*along;
    float flow=21.*along-4.2*across+.42*wear.x+.08*along*across;
    float width=.39-.18*across;
    float micro=smoothstep(width-.08,width+.04,abs(fract(flow)-.5));
    if(across>tip || (across>.085 && micro>.56+smoothstep(4.,10.,cameraRange)*.46)) discard;
    albedo*=mix(.49,1.85,along)*(.62+wear.r*.84+noise.b*.48);
    albedo=mix(albedo,gilding*.19,wear.b*.71);
    ao*=(1.-.58*wear.g)*(1.-.52*micro);
    n=normalize(n+vec3(.18*(pattern.x-.5),.23*micro,.27*along));
  #elif defined(USE_METAL) || defined(USE_BAUBLE) || defined(USE_LACQUER)
    vec2 brush=vec2(uvw.x*.95,uvw.y*7.5);
    vec4 scuff=texture2D(matter,brush);
    float variationMask=dot(scuff-.5,vec4(.28,.34,.28,.10));
    rough+=variationMask*.12+.115*wear.x+.12*wear.g;
    albedo*=.96+.19*grit+.18*variationMask;
    n=relief(n, (.00017*variationMask+.00038*noise.g)*closeUp);
    if (length(p-vec3(37.,0.,8.66))<.35) {
      emission+=warm*(.29+smoothstep(8.42,8.96,wave)*(2.48+abs(n.x)));
    }
    #ifdef USE_BAUBLE
      vec3 lacquer=mix(pigment*.57,gilding,step(.45,variation));
      lacquer=mix(lacquer,glint,step(.79,variation));
      lacquer=mix(lacquer,navy*3.5,step(.93,variation));
      float angle=atan(local.y,local.x);
      float stripe=strip(local.z-.135*sin(angle*8.),.023)+strip(abs(local.z)-.28,.014);
      float filigree=step(.24,fract(variation*17.))*sat(stripe);
      albedo=mix(lacquer,gilding*1.3,filigree);
      rough=.115+.042*filigree+.1*variationMask;
      metal=.85;
    #endif
    ao*=1.-.48*wear.g;
  #elif defined(USE_CARVING)
    n=relief(n,.0014*grit);
    albedo*=.85+.35*noise.g+grit*.3;
    ao*=1.-.69*wear.g;
    if(world.z>2.26 && local.y>.08) {
      float carving=smoothstep(.151,.168,local.y);
      float field=smoothstep(.134,.147,local.y)*(1.-carving);
      albedo=mix(albedo,navy*2.69,field*.86);
      albedo=mix(albedo,gilding*.93,carving);
      metal=.3*field+.44*carving;
      rough=.59-.31*carving;
      emission+=gilding*carving*.094;
    }
  #elif defined(USE_WAX)
    float end=1.-smoothstep(.003,.077,abs(.21-local.z));
    float runs=.5+.5*sin(17.*atan(local.x,local.y)+noise.y*2.);
    float bead=pow(runs,8.)*smoothstep(.073,.185,local.z);
    emission+=warm*energy*(end*end*.84+.31*wear.r);
    albedo*=(.77+.12*variation+.12*wear.b-.49*wear.g)*(.98+.02*noise.g);
    rough-=.31*wear.b;
    n=relief(n,(.00067*bead+.00011*grit)*closeUp);
  #elif defined(USE_FOOD)
    albedo*=(1.-wear.b*.78)*(.67+.53*noise.b+grit*.44);
    n=relief(n,.00062*grit*closeUp);
  #elif defined(USE_PAINT)
    albedo*=.95+.21*grit+.06*noise.r;
    ao*=1.-.5*wear.g;
  #endif
}
`;
const radiance = `
// Approximate each run of small lamps by its nearest pools. The relevant
// sources follow the masonry bays and place settings in world coordinates.
void pool(in vec3 offset,in vec3 n,in vec3 v,in vec3 flux,in float radius,in float gloss,
          inout vec3 direct,inout vec3 specular) {
  float d2=dot(offset,offset);
  vec3 l=offset*inversesqrt(max(.001,d2));
  vec3 incoming=flux/(d2+radius*radius);
  float nl=dot(n,l);
  direct+=incoming*(.085+.915*max(nl,0.));
  float nh=max(0.,dot(n,normalize(v+l)));
  float shine=pow(nh,gloss);
  specular+=incoming*shine*(gloss*.055+.35)*max(0.,nl);
}
vec3 survey(vec3 n,vec3 v,vec3 albedo,float rough,float metal,float ao,vec3 emission) {
  vec3 p=world;
  float wall=abs(p.y);
  float side=sign(p.y+.0001);
  float edge=6.75-wall;
  float wallBay=clamp(floor(p.x/5.25+.5),1.,7.)*5.25;
  float hearthGap=length(vec2((p.x-24.)*.72,p.y-6.35));
  float nv=max(.001,dot(n,v));
  float gloss=exp2(10.-8.4*clamp(rough,0.,1.));
  vec3 direct=vec3(0.), spec=vec3(0.);
  vec3 fire=mix(warm,fireTone,.34);
  vec3 amber=mix(warm,glint,.09);
  float lampLight=smoothstep(1.,2.,p.x)*(1.-smoothstep(36.,42.,p.x));
  float tabletop=(1.-smoothstep(.34,1.25,rowDistance(p.y)))*smoothstep(5.5,6.4,p.x)*(1.-smoothstep(31.4,32.6,p.x));
  float overhead=exp(-.039*sq(p.z-5.8))*lampLight;
  float vault=smoothstep(8.4,15.8,p.z);
  float waxShadow=1.-.75*tabletop*(1.-smoothstep(.54,.79,p.z));
  float lit=flamePulse(wallBay*.31+side);
  float hearth=flamePulse(3.57);
  float sconce=(p.y>0. && wallBay>14. && wallBay<27.) ? 0. : 1.;
  pool(vec3(wallBay,5.72*side,3.18)-p,n,v,fire*5.4*lit*sconce,.59,gloss,direct,spec);
  pool(vec3(24.,5.72,1.13)-p,n,v,fire*10.5*hearth,.96,gloss,direct,spec);
  pool(vec3(15.75,5.47,3.12)-p,n,v,fire*.71*flamePulse(1.),.72,gloss,direct,spec);
  // Small pools at the two live sockets above the hero bauble.
  if (length(p - vec3(14.,5.36,2.37)) < .83) {
    float treeKey=1.-smoothstep(.35,.81,length(p-vec3(14.,5.36,2.37)));
    pool(vec3(13.79,5.27,2.502)-p,n,v,amber*.077*treeKey,.097,gloss,direct,spec);
    pool(vec3(14.15,5.42,2.49)-p,n,v,amber*.052*treeKey,.09,gloss,direct,spec);
  }
  // The canopy lights the undersides of beams and the upper halves of piers.
  vec3 overheadDir=vec3(1.15,-p.y*.66,6.2-p.z);
  pool(overheadDir,n,v,amber*18.4*energy*lampLight,3.4,gloss,direct,spec);
  vec3 pendant=vec3(wallBay,4.15*side,8.85)-p;
  float reach=1.-smoothstep(1.68,2.63,abs(pendant.x));
  pool(pendant,n,v,amber*4.5*reach*energy,.49,gloss,direct,spec);
  vec3 nearCandle=vec3(6.78+2.73*clamp(floor((p.x-6.78)/2.73+.5),0.,9.),
                       clamp(floor(p.y/3.)*3.+1.5,-4.5,4.5),1.31);
  vec3 delta=nearCandle-p;
  float run=1.-smoothstep(.68,1.39,abs(delta.x));
  pool(delta,n,v,amber*1.24*run*energy,.33,gloss,direct,spec);
  pool(vec3(37.,0.,4.5)-p,n,v,amber*29.*energy,1.95,gloss,direct,spec);
  float mantel=step(5.,p.y)*(1.-smoothstep(1.91,2.76,abs(p.x-24.)));
  pool(vec3(24.+1.32*sign(p.x-24.),5.82,2.56)-p,n,v,amber*1.23*mantel,.47,gloss,direct,spec);
  vec3 moon=normalize(vec3(1.,.172,.61));
  float window=windowShadow(p);
  vec3 sideMoon=normalize(vec3(.18,side,.43));
  float sideWindow=sq(sin(p.x*.5984))*smoothstep(.0,6.65,wall);
  direct+=cold*(.13+.72*window)*(.1+.9*max(0.,dot(n,moon)));
  direct+=cold*sideWindow*.92*max(0.,dot(n,sideMoon))*(.23+.77*smoothstep(2.,7.,p.z));
  float rim=pow(max(0.,dot(n,normalize(v+moon))),gloss);
  spec+=cold*(.32+2.7*window)*rim;
  float treeDistance=min(length(vec2((p.x-37.)*.95,p.y)),length(vec2(p.x-30.,wall-5.78)));
  treeDistance=min(treeDistance,length(vec2(p.x-(p.y>0.?14.:9.),wall-5.78)));
  float treePool=exp(-.4*treeDistance*treeDistance-.065*sq(max(0.,p.z-3.5)));
  float eaves=.63+.37*smoothstep(-.32,.86,edge);
  float beamLight=exp(-.078*sq(p.z-9.7))*(.54+.46*cos(p.x*1.197));
  float low=.64+.36*smoothstep(0.,1.,p.z);
  vec3 sky=cold*(.038+.059*sat(n.z*.5+.5)+.075*vault);
  vec3 bounce=amber*(.114+.19*overhead+.115*beamLight+.36*treePool+.052*tabletop)*energy;
  bounce+=fire*(.085*exp(-.28*sq(hearthGap))+.067*lit);
  vec3 fill=(sky+bounce)*eaves*low;
  float open=contactLight(p,n);
  float contactMix=mix(.29,1.,open);
  float shadowWeight=.36+.64*smoothstep(.19,.76,abs(n.z));
  float darken=mix(1.,contactMix,shadowWeight);
  spec*=darken;
  vec3 incoming=(direct*darken+fill*(.68+.32*open))*waxShadow;
  vec3 diffuse=albedo*incoming;
  float fresnel=pow(1.-nv,5.);
  vec3 reflectance=mix(vec3(.035),albedo,metal);
  reflectance=mix(reflectance,vec3(1.),fresnel*.88);
  vec3 reflection=vec3(0.);
  #if defined(USE_METAL) || defined(USE_BAUBLE) || defined(USE_FLOOR) || defined(USE_BOARD) || defined(USE_LACQUER)
    vec3 refl=reflect(-v,n);
    if(probeReady>.5) {
      reflection=textureCubeLodEXT(roomMap,refl.xzy,clamp(rough*rough*7.8,0.,7.6)).rgb;
    } else {
      reflection=mix(cold*.13,amber*.34,sat(.4-refl.z));
    }
    reflection*=.44+.56*(1.-rough);
    // Fine specular points carry the movement of individual candle rows.
    vec2 dome=vec2(atan(refl.y,refl.x),asin(clamp(refl.z,-.999,.999)));
    vec2 grid=dome*vec2(11.46,8.6);
    vec2 cell=floor(grid);
    vec2 spark=fract(grid)-.5-.27*vec2(sin(cell.y*1.71),cos(cell.x*4.2));
    float size=.013+.24*rough;
    float shape=exp(-dot(spark,spark)/sq(size+.05*min(1.,fwidth(grid.x))));
    float glints=shape*smoothstep(.3,.9,hash(cell))*(1.-smoothstep(.15,.83,rough));
    reflection+=glints*warm*3.7*energy*smoothstep(-.32,.3,refl.z);
    float coldBand=pow(sat(refl.x),18.)*smoothstep(-.3,.0,refl.z);
    reflection+=cold*.77*coldBand;
    #ifdef USE_LACQUER
      vec3 clearCoat=textureCubeLodEXT(roomMap,refl.xzy,0.).rgb;
      float glintsNear=pow(sat(dot(refl,normalize(vec3(-.79,-.55,.89)))),188.)+
                       pow(sat(dot(refl,normalize(vec3(.76,-.51,.914)))),253.);
      float ribbon=pow(sat(dot(refl,normalize(vec3(-.72,-.35,-.15)))),18.);
      vec3 high=warm*glintsNear*8.9+glint*glints*1.36+clearCoat*.83+glint*.028;
      diffuse*=.71;
      reflection=reflection*1.7+warm*(.11+sq(1.-n.z)*.052+.46*ribbon);
      emission+=high*(.46+.45*fresnel)*probeReady+albedo*.084;
    #endif
  #endif
  #ifdef USE_BAUBLE
    reflection+=glint*.158+warm*.106;
    reflection+=glint*(.65*pow(sat(dot(n,normalize(vec3(-.55,-.55,.8)))),47.)
                 +.86*pow(sat(dot(n,normalize(vec3(.25,-.56,.9)))),84.));
    diffuse+=albedo*.34;
  #endif
  #ifdef USE_NEEDLES
    diffuse*=.53;
    diffuse+=albedo*(.13+.75*sq(max(n.z,0.)))*(.36+.55*treePool);
    spec*=.12;
  #endif
  #ifdef USE_WAX
    diffuse+=albedo*warm*.27*energy;
  #endif
  #ifdef USE_CLOTH
    diffuse+=glint*pow(1.-nv,3.)*.12;
  #endif
  float body=1.-.78*metal;
  return ao*(diffuse*body+reflectance*(reflection*(.46+.54*open)+spec*(.29+.32*metal)))+emission;
}
`;

const glazing = `
vec3 moonGlass(vec3 p, vec3 v) {
  bool side=abs(p.y)>6.;
  vec2 pane=side?vec2(p.x,p.z):vec2(p.y,p.z);
  vec2 wind=side?v.xz:v.yz;
  vec2 sky=pane-2.4*wind;
  vec2 diagonal=mat2(.866,.866,-.5,.5)*pane*3.2;
  float id=hash(floor(diagonal));
  vec2 seam=abs(fract(diagonal+.5)-.5);
  float lead=max(strip(seam.x,.027),strip(seam.y,.027));
  float shade=.26+.41*id+.28*grain(.32*pane);
  float winter=smoothstep(-1.,14.,sky.y+.75*grain(sky*.13));
  vec3 background=mix(cold*.79,navy*.65,winter);
  float mist=grain(sky*.058+vec2(.0007*seconds,0.));
  background+=cold*(.09+.34*mist);
  float snow=0.;
  for(int i=1;i<=3;i++){
    float layer=float(i);
    vec2 lattice=(pane-wind*layer*1.82)*(5.2+layer*1.29)+vec2(seconds*.48,seconds*(1.48+.26*layer));
    vec2 drift=floor(lattice);
    vec2 distance=fract(lattice)-.5-.73*(vec2(hash(drift),hash(drift+8.))-.5);
    float size=.043+min(.18,length(fwidth(lattice))*.21);
    snow+=exp(-dot(distance,distance)/sq(size))*step(.81,hash(drift+4.73))*.072/size;
  }
  float jewel=step(.926,id);
  vec3 frost=background*shade+glint*snow;
  frost=mix(frost,cold*vec3(.58,.5,.89),jewel*.52);
  return (frost*(1.-.76*lead)+.018*glint)*(.72+.28*energy)*(side?.48:1.);
}
`;

export const hallFragment = [surfaceTools, pigments, radiance, glazing, `
void main() {
  vec3 n=normalize(normalHall)*(gl_FrontFacing?1.:-1.);
  vec3 v=normalize(cameraPosition.xzy-world);
  vec3 result;
  #if defined(USE_WINDOW)
    result=moonGlass(world,v);
  #elif defined(USE_FLAME)
    float height=local.z/.038;
    vec3 gas=mix(fireTone,warm,smoothstep(.04,.55,height));
    gas=mix(gas,glint,smoothstep(.37,.88,height)*.49);
    result=gas*glow*energy*flamePulse(variation*77.)*(.64+.36*abs(dot(v,n)));
  #elif defined(USE_LIGHT)
    result=pigment*glow*energy*(.89+.11*cos(3.5*seconds+dot(world,vec3(7.,4.,9.))));
  #elif defined(USE_LANTERN)
    float feet=abs(local.z);
    float angle=atan(local.x,local.y);
    float fluting=.78+.22*sin(angle*32.);
    float wick=fluting*(.08+1.1*exp(-19.*feet*feet));
    result=mix(pigment,glint,.17*wick)*glow*wick*flamePulse(world.x)*energy;
  #else
    vec3 albedo=pigment, emission=vec3(0.);
    float rough=roughness, metal=metalness, occlusion=1.;
    surface(albedo,n,rough,metal,emission,occlusion);
    result=survey(n,v,albedo,rough,metal,occlusion,emission);
  #endif
  gl_FragColor=vec4(max(result,vec3(0.)),1.);
  #include <colorspace_fragment>
}
`].join('\n');
