// Twin bells in the narrow sightline between the tree and the fire.
// Profile units in metres, facing down, pivoted at each upper suspension ring.
import * as T from 'three';
import { mulberry32 } from '../../../threejs/shared/prng.js';
const X=14.795, Y=6.064, Z=2.924;
const TAU=Math.PI*2;
const vector=([x,y,z])=>new T.Vector3(x,z,y);
const place=new T.Matrix4().makeTranslation(X,Z,Y);
const random=mulberry32(302024);
export function chimes(emit) {
  function put(key,geometry,parent=place) {
    if(!geometry.attributes.normal) geometry.computeVertexNormals();
    emit({material:key,geometry,matrix:parent,range:{start:0,count:geometry.index?.count??geometry.attributes.position.count}});
  }
  function ellipse(key,p,r,base=place){
    const sphere=new T.SphereGeometry(1,16,10);
    sphere.scale(r[0],r[2],r[1]).translate(...vector(p).toArray());
    put(key,sphere,base);
  }
  function cord(key,points,radius,base=place,taps=24) {
    put(key,new T.TubeGeometry(new T.CatmullRomCurve3(points.map(vector)),taps,radius,7,false),base);
  }
  function rim(parent,key,radius,z,thickness) {
    put(key,new T.TorusGeometry(radius,thickness,7,76).rotateX(Math.PI/2).translate(0,z,0),parent);
  }
  const profile=[[.002,-.013],[.035,-.015],[.049,-.021],[.054,-.03],[.052,-.042],
    [.067,-.048],[.079,-.059],[.085,-.076],[.086,-.10],[.091,-.14],[.097,-.164],
    [.113,-.194],[.126,-.208],[.14,-.216],[.144,-.222],[.144,-.228],[.14,-.232],
    [.129,-.231],[.12,-.221],[.101,-.201],[.087,-.181],[.075,-.149],[.071,-.087],
    [.062,-.066],[.038,-.044],[.002,-.037]];
  for (const side of [-1,1]) {
    const base=place.clone().multiply(new T.Matrix4().makeTranslation(.09*side,-.077+(side>0?.021:-.029),side>0?.04:-.024))
      .multiply(new T.Matrix4().makeRotationZ(side*(side>0?.41:.315)))
      .multiply(new T.Matrix4().makeRotationX(.25+side*.084));
    put('dish',new T.LatheGeometry(profile.map(([r,h])=>new T.Vector2(r,h)),84),base);
    for(const [r,h,w] of [[.086,-.086,.003],[.087,-.094,.00145],[.096,-.159,.0027],[.106,-.18,.0032],[.142,-.228,.0045]])
      rim(base,'edge',r,h,w);
    for(let j=0;j<24;j++){
      const a=j*TAU/24;
      const radial=(r,z,u)=>[r*Math.cos(a+u),r*Math.sin(a+u),z];
      cord('bronze',[radial(.087,-.099,0),radial(.091,-.125,.105),radial(.095,-.153,0),
        radial(.091,-.125,-.105),radial(.087,-.099,0)],.00164,base,12);
      ellipse(j%2?'edge':'ruby',radial(.091,-.125,0),[.0038,.0038,.0065],base);
    }
    put('bronze',new T.TorusGeometry(.024,.006,8,24).translate(0,.003,0),base);
    cord('bronze',[[0,0,-.026],[0,0,-.226]],.0063,base,4);
    ellipse('bronze',[0,0,-.231],[.027,.027,.033],base);
    cord('dish',[[0,0,.04],[.07*side,0,-.02],[.09*side,0,-.09]],.006);
  }
  // Double folded satin ribbon with continuous piped edges.
  function ribbon(path,halfWidth) {
    const curve=new T.CatmullRomCurve3(path.map(vector));
    const pos=[],uv=[],idx=[],edges=[[],[]];
    const steps=42,folds=10;
    for(let i=0;i<=steps;i++){
      const t=i/steps, centre=curve.getPoint(t);
      const axis=new T.Vector3().crossVectors(curve.getTangent(t),new T.Vector3(0,0,1)).normalize();
      const width=halfWidth*(.67+.33*Math.sin(t*Math.PI));
      for(let j=0;j<=folds;j++){
        const u=2*j/folds-1;
        const point=centre.clone().addScaledVector(axis,u*width);
        point.z+=.012*Math.sin(4.7*u+.43)*Math.cos(t*4.2);
        if(j===0||j===folds) edges[j===0?0:1].push([point.x,point.z,point.y]);
        pos.push(...point.toArray());uv.push(t,j/folds);
        if(i&&j){
          const k=i*(folds+1)+j;
          idx.push(k-folds-2,k-1,k,k,k-folds-1,k-folds-2);
        }
      }
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
    g.setIndex(idx);
    put('velvet',g);
    for(const points of edges)cord('thread',points,.0021,place,52);
  }
  for(const s of [-1,1]){
    ribbon([[0,0,0],[s*.121,-.05,.072],[s*.215,-.026,.091],[s*.254,.003,.043],
            [s*.202,.026,-.015],[s*.111,.016,-.017],[0,0,0]],.045);
    ribbon([[0,.01,.01],[s*.118,.048,-.035],[s*.265,.061,-.176],[s*.326,.042,-.27],
            [s*.335,.012,-.354-(s+1)*.045]],.051);
    for(let j=0;j<4;j++) {
      const pts=[[0,.107,.043],[s*.17,.147,.059],[s*.312,.092,.027+j*.045],[s*(.52+j*.033),.09,-.061+j*.098]];
      cord('dark',pts,.006);
      const stem=new T.CatmullRomCurve3(pts.map(vector));
      for(let i=0;i<105;i++){
        const q=.19+.81*random(),p=stem.getPoint(q);
        const theta=TAU*random();
        const reach=(.018+.073*random())*(1.-q*.34);
        const end=[p.x+s*reach,p.z+reach*Math.sin(theta),p.y+reach*Math.cos(theta)];
        cord(i%3?'fir':'spruce',[[p.x,p.z,p.y],end],.0025,place,2);
      }
      for(let k=0;k<6;k++) {
        const p=stem.getPoint(.38+.57*random());
        const radius=.009+.009*random();
        ellipse(k%3?'ruby':'edge',[p.x,.021,p.y],[radius,radius,radius]);
      }
    }
  }
  ellipse('velvet',[0,-.054,.012],[.055,.042,.045]);
  ellipse('edge',[0,-.096,.01],[.022,.008,.022]);
  cord('bronze',[[0,0,0],[0,.046,.37],[0,.231,.58],[0,.66,.58]],.006);
  for(let i=0;i<14;i++)
    ellipse('edge',[0,.046*i/14,.027*(i+1)],[.008,.008,.011]);
  const cable=[];
  for(let i=0;i<=38;i++){
    const x=-.88+i*.063;
    const point=[x,.059+.05*Math.cos(x*7),.04+.21*Math.sin(x*3.71-.26)];
    cable.push(point);
    if(i%2===0)ellipse('lights',point,[.009,.009,.012]);
  }
  cord('bronze',cable,.0021,place,72);
}
