import * as THREE from 'three';
import { mulberry32, range } from '../../shared/prng.js';
import { TABLE, TREES } from './layout.js';
import { finishes as m } from './finishes.js';

const up = new THREE.Vector3(0,1,0);
const sphere = new THREE.SphereGeometry(.5,12,7);
const seed = new THREE.IcosahedronGeometry(.5,0);
const saucer = new THREE.LatheGeometry([
  [0,0],[.068,0],[.095,.007],[.136,.016],[.144,.024],[.141,.029],
  [.135,.03],[.126,.024],[.104,.02],[.084,.009],[.03,.006],[0,.006],
].map(pair => new THREE.Vector2(...pair)),32);
const ring = new THREE.TorusGeometry(.492,.008,5,36);
const flat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0),Math.PI/2);
const rotate = angle => new THREE.Quaternion().setFromAxisAngle(up,angle);
const serviceSeed = 31278;
const tau = 2*Math.PI;

// One place setting per side, with a clear strip down the middle for the feast.
// Blender cutlery is modelled along +X; rotate the handles toward the seats.
export function setTables({ put,box,beam,place,cup,sticks,tableWicks }) {
  const random=mulberry32(serviceSeed);
  const run=TABLE.end-TABLE.start;
  const centre=(TABLE.start+TABLE.end)/2;
  const top=TABLE.top;
  const { width }=TABLE;
  const plate = (x,y) => {
    put(saucer,m.meal,[x,y,top],[1,1,1]);
    for(const d of [.211,.275]) put(ring,m.dish,[x,y,top+(d>.22?.03:.019)],[d,d,.249],flat);
  };
  const fold = new THREE.BoxGeometry(1,1,1);
  for(const row of TABLE.rows) {
    box(m.boards,[centre,row,top-.05],[run,width,.1]);
    box(m.runner,[centre,row,top+.001],[run+.008,.326,.003]);
    for (const end of [TABLE.start,TABLE.end]) {
      box(m.velvet,[end+(end===TABLE.start?-.009:.009),row,.499],[.018,.327,.522]);
      for(const h of [.251,.285]) box(m.thread,[end,row,h],[.053,.323,.011]);
      for(let i=-6;i<=6;i++) {
        const y=row+.023*i;
        beam(m.thread,[end,y,.236],[end,y,.17+.018*random()],.006);
      }
    }
    for(const side of [-1,1]) {
      box(m.rail,[centre,row+side*.81,.43],[run,.33,.08]);
      box(m.dark,[centre,row+side*.468,.597],[run,.087,.15]);
      box(m.bronze,[centre,row+side*.551,.716],[run,.006,.011]);
      box(m.rail,[centre,row+side*.54,.666],[run,.032,.031]);
      for(let leg=0;leg<9;leg++) {
        const x=6.5+leg*3.125;
        for (const [offset,height] of [[.38,.66],[.81,.39]]) {
          const y=row+side*offset;
          box(m.dark,[x,y,height/2],[.132,.124,height]);
          box(m.rail,[x,y,.078],[.167,.167,.156]);
          box(m.bronze,[x,y,.159],[.172,.172,.023]);
        }
      }
    }
    for(let index=0;index<28;index++) {
      const x=6.78+index*.91;
      const near=row===1.5 && index<6;
      for(const sign of [-1,1]) {
        const y=row+sign*.346;
        if(near && !index) continue;
        if(near && ((index===2 && sign>0)||(index===3 && sign<0))) continue;
        plate(x,y);
        const yaw=90*sign+range(random,-3,3);
        place('fork','cutlery',[x+sign*.176,y,top+.002],[1,1,1],yaw);
        place('knife','cutlery',[x-sign*.174,y,top+.002],[1,1,1],yaw);
        if(index%2)place('spoon','cutlery',[x-sign*.218,y,top+.002],[1,1,1],yaw);
        if(!near||index>3) {
          const cupX=x+sign*.257;
          put(cup,m.dish,[cupX,y-sign*.067,top],[1,1,1]);
          put(ring,m.edge,[cupX,y-sign*.067,top+.18],[.124,.124,.19],flat);
          put(sphere,m.velvet,[cupX,y-sign*.067,top+.165],[.101,.101,.008]);
        }
        const roll=range(random,-.14,.14);
        if(index%3===0) {
          place('cracker','cracker',[x,y,top+.038],[.78,.78,.78],sign*48+roll*22);
        } else {
          put(fold,index%2?m.velvet:m.cloth,[x,y,top+.029],[.095,.196,.019],rotate(.19+roll));
          put(fold,m.thread,[x,y,top+.041],[.098,.023,.008],rotate(.19+roll));
          put(sphere,m.ruby,[x,y,top+.056],[.032,.032,.028]);
        }
      }
      if(near)continue;
      if(index%3===0 && !(row===1.5 && x<16)) {
        const scale=range(random,.79,1.09);
        place('candlestick','table candle',[x,row,top+.004],[1,1,1]);
        place('candle_mid','table candle',[x,row,top+.209],[1,1,scale]);
        tableWicks.push([x,row,top+.209+.21*scale+.019]);
        for(const sign of [-1,1]) {
          for(let j=0;j<4;j++) {
            const size=range(random,.017,.046);
            put(sphere,m.wax,[x+sign*(.05+.016*j),row+range(random,-.04,.04),top+.006],[size,size*.76,.006]);
          }
        }
      } else if(index%5===0) {
        place('tureen','feast',[x,row,top+.004],[1,1,1],range(random,-5,5));
      } else if(index%4===0) {
        place(index%8===0?'pie':'bread','feast',[x,row,top+.004],[1,1,1],range(random,-12,12));
      } else if(index%7===0) {
        place('roast_bird','feast',[x,row,top+.004],[1,1,1],range(random,-7,7));
      } else {
        put(saucer,m.silver,[x,row,top+.004],[1.73,1.01,1.23]);
        for(let item=0;item<10;item++) {
          const t=tau*item/7;
          const size=range(random,.055,.11);
          const layer=item<7?1:.42;
          put(sphere,[m.apple,m.pear,m.citrus,m.crust,m.grape][(item+index)%5],
            [x+.152*Math.cos(t)*layer,row+.068*Math.sin(t)*layer,top+.052+(item<7?0:.073)],
            [size,size,size*range(random,.83,1.18)]);
        }
      }
      for(const direction of [-1,1]) {
        const u=x+direction*.306;
        for(let j=0;j<3;j++) {
          put(seed,j===2?m.ruby:m.fir,[u+range(random,-.063,.063),row+range(random,-.073,.073),top+.021],
            j===2?[.033,.033,.033]:[.132,.043,.025],rotate(random()*tau));
        }
      }
    }
  }
  for (const [x, y] of sticks) tableWicks.push([x,y,top+.434]);
  box(m.rug,[19.15,0,.006],[36.8,.846,.011]);
}

// Festoon bulbs stay attached to the draped cord, including on the side pass.
// The less regular lights on real branches are additional to the FBX strands.
export function dressFestoon({ put,beam,lamps,firTips }) {
  const random=mulberry32(124859);
  const bead=new THREE.SphereGeometry(.5,8,6);
  function bulb(x,y,z,size,tint=m.lights) {
    put(bead,tint,[x,y,z],[size,size,size]);
    if (tint===m.lights) lamps.push(new THREE.Vector3(x,z,y));
  }
  for (const sign of [-1,1]) {
    for(const center of [7.875,13.125,18.375,28.875,34.125]) {
      let previous;
      for(let i=0;i<=48;i++) {
        const phase=i/48;
        const x=center+4.56*(phase-.5);
        const z=5.4-.68*Math.sin(phase*Math.PI)+.038*Math.sin(phase*53);
        const y=sign*(6.102+.071*Math.cos(phase*55));
        const point=[x,y,z];
        if(previous)beam(m.bronze,previous,point,.011);
        previous=point;
        if(i%2===0)bulb(x,y,z,.027);
        if(i%6===3){
          const length=range(random,.056,.183);
          beam(m.thread,point,[x,y,z-length],.006);
          put(sphere,i%4===3?m.ruby:m.dish,[x,y,z-length],[.109,.109,.109]);
        }
      }
    }
  }
  for(const [x,y,label,width,height] of TREES){
    const tall=label==='9m';
    const lights=tall?1060:188;
    const altitude=tall?9:5*height;
    const tips=firTips.get([x,y].join('/'));
    if(!tips || tips.length<lights) throw new Error('Too few fir tips at '+x+'/'+y);
    for(let i=0;i<lights;i++) {
      const pick=i+Math.floor(random()*(tips.length-i));
      [tips[i],tips[pick]]=[tips[pick],tips[i]];
      const point=tips[i];
      const angle=Math.atan2(point.z-y,point.x-x);
      const bulbSize=range(random,.008,.015);
      const socket=[point.x,point.z,point.y];
      const end=[point.x+.012*Math.cos(angle),point.z+.012*Math.sin(angle),point.y+.004];
      if(x===14) beam(m.bronze,socket,end,.004);
      bulb(...end,bulbSize);
    }
    bulb(x,y,altitude-.27*(tall?1:.65),.089);
  }
}

// The mantle is visible twice: from the table and straight on at the first
// bell. The positions also drive the luminous points above the wax.
export function mantle({ put, beam, place, lamps, tableWicks }) {
  const random = mulberry32(3418);
  const ironBelt = new THREE.TorusGeometry(.391,.012,8,56);
  for (const z of [2.754,2.818]) {
    put(ironBelt,m.bronze,[15.75,5.86,z],[1,1,1],flat);
  }
  for (let i=0;i<32;i++) {
    const a=i*tau/32;
    put(sphere,m.edge,[15.75+.391*Math.cos(a),5.86+.391*Math.sin(a),2.777],[.026,.026,.026]);
  }
  for(let i=0;i<54;i++) {
    const a=i*2.39996;
    const radius=.333*Math.sqrt(i/54);
    const diameter=range(random,.041,.094);
    put(seed,i%3?m.black:m.ember,[15.75+radius*Math.cos(a),5.86+radius*Math.sin(a),2.838+random()*.035],
      [diameter,diameter,.071]);
  }
  for (const sign of [-1,1]) {
    for (let i=0;i<6;i++) {
      const x=24+sign*(.916+i*.237), y=6.024+.11*sign*(i%2);
      const height=[1.2,.81,1.64,.94,1.73,.76][i];
      const foot=2.024;
      place('candlestick','mantle',[x,y,foot],[1,1,height]);
      place('candle_mid','mantle',[x,y,foot+.205*height],[1.37,1.37,1.22]);
      tableWicks.push([x,y,foot+.205*height+.21*1.22+.019]);
      for(let j=0;j<6;j++) {
        const a=tau*j/6;
        put(sphere,j%3?m.ruby:m.fir,[x+.082*Math.cos(a),y+.074*Math.sin(a),foot+.011],
          j%3?[.027,.027,.027]:[.078,.044,.021]);
      }
    }
  }
  let previous;
  for(let i=0;i<=144;i++) {
    const theta=tau*i/144;
    const radius=.761+.041*Math.cos(12*theta);
    const p=[24+radius*Math.cos(theta),6.025+.043*Math.sin(13*theta),2.93+radius*1.025*Math.sin(theta)];
    if(previous) beam(m.bronze,previous,p,.006);
    if(i%3===1) {
      put(sphere,m.lights,p,[.016,.016,.016]);
      lamps.push(new THREE.Vector3(p[0],p[2],p[1]));
    } else if(i%4===0) {
      put(sphere,i%8?m.ruby:m.dish,p,[.056,.056,.056]);
    }
    previous=p;
  }
}
