import * as THREE from 'three';
import { ROOM } from './layout.js';
import { finishes as m } from './finishes.js';
import { mulberry32, range } from '../../shared/prng.js';

const up = new THREE.Vector3(0, 1, 0);
const face = new THREE.Quaternion().setFromAxisAngle(up, -Math.PI / 2);
const ring = new THREE.TorusGeometry(0.474, 0.026, 6, 36);
const sphere = new THREE.SphereGeometry(0.5, 10, 6);
const drum = new THREE.CylinderGeometry(0.5, 0.5, 1, 16);
const jewel = new THREE.OctahedronGeometry(0.5);
const trim = new THREE.LatheGeometry([
  [0,0], [.42,0], [.44,.085], [.43,.13], [.32,.19], [.31,.26], [.35,.31],
  [.38,.37], [.37,.44], [.426,.57], [.44,.74], [.49,.8], [.5,.9], [.485,1], [0,1],
].map(pair => new THREE.Vector2(...pair)), 12);
const tau = 2 * Math.PI;
const glass = new THREE.CylinderGeometry(.5,.355,1,8);
const finial = new THREE.CylinderGeometry(.11,.5,1,8);
const knot = new THREE.TorusGeometry(.47,.03,8,28);

// A cage of chased bronze hangs from each hammer beam. Lead mullions and
// diagonal ties cross in front of the amber core, including at ceiling height.
function lantern(rail,put,beam) {
  const centre=rail(4.15,8.85);
  const post=(theta,r,h)=>[centre[0]+Math.sin(theta)*r,centre[1]+Math.cos(theta)*r,centre[2]+h];
  put(glass,m.amber,centre,[.354,.354,.457]);
  put(finial,m.bronze,rail(4.15,9.154),[.438,.438,.151]);
  put(finial,m.bronze,rail(4.15,8.553),[.296,.296,.15],
    new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0),Math.PI));
  put(jewel,m.dish,rail(4.15,8.457),[.074,.074,.148]);
  for(const [h,d] of [[.224,.426],[.261,.402],[-.22,.318],[-.25,.277]]) {
    put(drum,m.dish,rail(4.15,8.85+h),[d,d,.023]);
  }
  for(let i=0;i<8;i++) {
    const angle=tau*i/8;
    beam(m.bronze,post(angle,.132,-.23),post(angle,.186,.23),.019);
    for(const side of [-1,1]){
      beam(m.bronze,post(angle,.159,0),post(angle+side*Math.PI/8,.18,.19),.009);
      beam(m.bronze,post(angle,.159,0),post(angle+side*Math.PI/8,.133,-.18),.009);
    }
    put(sphere,m.dish,post(angle,.19,.248),[.046,.046,.046]);
  }
}

function lancetWindow() {
  const shape = new THREE.Shape();
  shape.moveTo(-.5, 0);
  shape.lineTo(.5, 0);
  shape.lineTo(.5, .68);
  shape.quadraticCurveTo(.5, .875, 0, 1);
  shape.quadraticCurveTo(-.5, .875, -.5, .68);
  shape.closePath();
  return new THREE.ShapeGeometry(shape);
}
const lancet = lancetWindow();

// A series of narrow ribs carries the eye from the door to the end window.
// All mouldings, metal studs, capitals and tracery are modelled in the shot.
export function dressArchitecture({ put, box, beam, arch }) {
  const { halfWidth, bay, length, bays } = ROOM;
  const wallSkin = halfWidth - .09;
  for (const sign of [-1,1]) {
    const y = sign * wallSkin;
    const inward = shift => y - sign * shift;
    for (const z of [.1, .26, 1.76, 1.91, 2.055, 6.54, 6.76, 10.48, 10.67, 10.95]) {
      const size = z === 1.91 || z === 10.67 ? .044 : .127;
      const material = size < .1 ? m.bronze : z < 2.1 ? m.rail : m.pier;
      box(material, [length/2, inward(.07), z], [length,.19,size]);
    }
    for (let station = 1; station <= bays; station++) {
      const x = station * bay;
      const middle = x - bay/2;
      const hearth = sign > 0 && (station === 5 || station === 6);
      if (!hearth) {
        // Framed oak panels below the gallery, with a recessed field.
        for (let division = 0; division < 7; division++) {
          const u = x - bay + (division + .5)*bay/7;
          box(m.dark, [u, inward(.057), 1.01], [.657,.043,1.36]);
          box(m.oak, [u, inward(.091), 1.01], [.543,.03,1.24]);
          for (const edge of [-1,1]) {
            box(m.rail, [u+edge*.313, inward(.116), 1.01], [.033,.064,1.41]);
          }
          put(jewel, m.bronze, [u, inward(.13), 1.44], [.094,.061,.142]);
        }
        // Alternating side lancets. Tall panes sit behind brass mullions.
        const highWindow = station === 2 || station === 5 || station === 6 || station === 8;
        const paneZ = highWindow ? 4.68 : 2.52;
        const paneHeight = highWindow ? 4.98 : 2.36;
        const count = highWindow ? 3 : 4;
        for (let pane=0; pane<count; pane++) {
          const paneX=middle+(pane-(count-1)*.5)*(highWindow?1.03:.85);
          const span=highWindow?.93:.74;
          const rise=paneHeight*.32;
          const spring=paneZ+paneHeight-rise;
          const place=(u,h)=>[paneX+u,inward(.114),h];
          if (highWindow) put(lancet, m.glass, [paneX,inward(.066),paneZ], [span,.03,paneHeight]);
          else put(lancet, m.dark, [paneX,inward(.046),paneZ], [span,.035,paneHeight]);
          arch(m.pier, place, span*.51, spring, rise, .085);
          arch(m.bronze, (u,h)=>[paneX+u,inward(.148),h], span*.45, spring, rise*.928, .029);
          for (const edge of [-1,1]) {
            box(m.pier, place(edge*span*.51, (spring+paneZ)/2), [.093,.21,spring-paneZ]);
            box(m.rail, [paneX+edge*span*.41,inward(.135),(spring+paneZ)/2], [.032,.048,spring-paneZ]);
          }
          for (let p=0;p<3;p++) {
            const height = paneZ+(spring-paneZ)*(p+.4)/3;
            box(m.bronze,[paneX,inward(.145),height],[span,.054,.046]);
          }
          box(m.iron,[paneX,inward(.131),paneZ+paneHeight*.41],[.027,.083,paneHeight*.82]);
          put(ring,m.bronze,[paneX,inward(.13),spring+rise*.33],[span*.52,.93,span*.52]);
        }
        box(m.pier,[middle,inward(.14),paneZ-.06],[4.18,.29,.15]);
        box(m.bronze,[middle,inward(.24),paneZ-.165],[4.27,.099,.054]);
      }
      // Stepped arches, shaft bundles, capitals and carved imposts.
      for (const level of [0,1,2]) {
        const setback=.3+.072*level;
        arch([m.pier,m.oak,m.bronze][level], (u,h)=>[middle+u,inward(setback),h],
          2.31-level*.093,6.77,3.52-level*.127,[.17,.09,.038][level]);
      }
      for (const side of [-1,1]) {
        const column=x+side*.2;
        put(drum,m.pier,[column,inward(.343),3.59],[.221,.221,5.95]);
        put(trim,m.pier,[column,inward(.343),6.08],[.369,.369,.52]);
        put(trim,m.pier,[column,inward(.343),.62],[.312,.312,.33]);
        for (const band of [1.97,3.64,5.96,6.33]) {
          put(drum,m.bronze,[column,inward(.343),band],[.248,.248,.061]);
        }
      }
      for (const height of [.13,.53,.75,6.14,6.46,6.7,6.84,10.31]) {
        const broad = height>6.4 || height<.52;
        box(m.pier,[x,inward(.207),height],[broad?.91:.73,broad?.74:.61,.096]);
      }
      for (let i=-3;i<=3;i++) {
        put(jewel,m.dish,[x+i*.108,inward(.55),6.59],[.078,.091,.165]);
      }
      // Curved braces sit inside the square hammer beams. Turned drops and
      // gilded bosses stay legible against the roof on the high pass.
      const rail=(v,z)=>[x,sign*v,z];
      for (const dx of [-.195,.195]) {
        let previous=[x+dx,sign*6.26,7.02];
        for (let i=1;i<=12;i++) {
          const t=i/12;
          const next=[x+dx,sign*(6.26-2.51*t*t),7.02+3.04*(2*t-t*t)];
          beam(m.rail,previous,next,.11,.085);
          previous=next;
        }
        beam(m.rail,[x+dx,sign*6.53,10.52],[x+dx,0,17.39],.14,.12);
        beam(m.bronze,[x+dx,sign*6.5,10.41],[x+dx,0,17.31],.035,.035);
        for (let j=0;j<8;j++) {
          const h=10.6 + j*.73;
          put(sphere,m.bronze,[x+dx,sign*(6.57-j*.695),h],[.098,.098,.098]);
        }
      }
      for (let i=0;i<5;i++) {
        const lateral=4.46+i*.411;
        const drop=3.05-(lateral-4.46)*1.02;
        box(m.rail,rail(lateral,10.51+drop*.5),[.165,.143,drop]);
        box(m.bronze,rail(lateral,10.69),[.183,.173,.054]);
      }
      for (const layer of [0,1]) {
        const height=13.38+layer*.45;
        box(m.rail,rail(1.8,height),[.37,3.6,.082]);
      }
      for (const z of [10.15,10.38,12.95]) box(m.bronze,rail(4.2,z),[.42,.48,.089]);
      put(trim,m.rail,rail(4.15,9.31),[.46,.46,.64]);
      put(jewel,m.dish,rail(4.15,9.18),[.24,.24,.39]);
      if(station < bays) lantern(rail,put,beam);
      for (const side of [-1,1]) {
        const faceX=x+side*.249;
        for (let i=0;i<7;i++) {
          const y=sign*(4.06+i*.369);
          put(knot,m.bronze,[faceX,y,10.302],[.268,.268,.268],face);
          put(jewel,m.dish,[faceX+side*.011,y,10.302],[.073,.199,.228]);
        }
        for(const h of [10.13,10.47]) box(m.bronze,[faceX,sign*5.15,h],[.022,2.86,.026]);
      }
      for (const v of [2.89,1.72]) {
        const height=17.56-v*1.04;
        box(m.dark,rail(v,(13.78+height)/2),[.18,.16,height-13.78]);
        put(jewel,m.bronze,rail(v,13.56),[.443,.18,.38]);
      }
      beam(m.rail,rail(3.45,13.8),rail(.21,17.26),.17);
      put(ring,m.rail,rail(1.25,14.77),[1.53,1.53,1.53],face);
      put(ring,m.bronze,rail(1.25,14.77),[1.35,1.35,1.35],face);
    }
  }
  // A round tracery rose with a gold inner rim. The central star is original.
  for (const x of [41.5,.19]) {
    const height=x>20?11.64:8.52;
    const size=x>20?1.52:4.14;
    for (const scale of [1,.913,.794,.432]) {
      put(ring,scale===.913?m.bronze:m.pier,[x,0,height],[size*scale,size*scale,size*scale],face);
    }
    for(let i=0;i<12;i++) {
      const angle=tau*i/12;
      const at=r=>[x,Math.sin(angle)*size*r,height+Math.cos(angle)*size*r];
      put(ring,m.bronze,at(.324),[size*.172,size*.172,size*.172],face);
      beam(m.pier,at(.12),at(.45),size*.021);
      put(sphere,m.edge,at(.421),[size*.042,size*.042,size*.042]);
    }
  }
  for(const layer of [0,1,2]) {
    const width=3.62+layer*.197;
    const x=41.58+layer*.063;
    arch(layer===1?m.bronze:m.pier,(y,z)=>[x,y,z],width,8.45,4.67+layer*.19,layer===1?.095:.19);
    for(const sign of [-1,1]) put(drum,m.pier,[x,sign*width,4.64],[.176,.176,7.63]);
  }
  for(const sign of [-1,1]) {
    for (let i=0;i<3;i++) {
      const centre=sign*(1.75+i*.596);
      arch(m.bronze,(y,z)=>[41.61,centre+y,z],.295,8.39,.982,.046);
    }
    for (let i=0;i<4;i++) {
      const h=1.15+i*1.85;
      box(m.oak,[.106,sign*1.04,h],[.112,1.95,.179]);
      for(let j=0;j<9;j++) put(sphere,m.bronze,[.173,sign*(.22+j*.2),h],[.081,.081,.081]);
    }
  }
  arch(m.pier,(y,z)=>[.12,y,z],2.15,3.8,2.23,.21);
}

// Hearth, andirons, a bed of hot coals, and a scatter of wrapped presents.
export function dressHearth({ put, box, beam }) {
  const random=mulberry32(22911);
  for(const sign of [-1,1]) {
    const x=24+sign*1.76;
    put(drum,m.pier,[x,5.85,.985],[.194,.194,1.57]);
    put(trim,m.carving,[x,5.85,1.42],[.384,.384,.31]);
    for(const z of [.29,.43,1.26,1.51]) put(drum,m.bronze,[x,5.85,z],[.234,.234,.043]);
    for(let layer=0;layer<6;layer++) {
      box(layer%2?m.carving:m.pier,[24+sign*2.101,5.91,.303+layer*.25],[.47,.156,.228]);
    }
    const post=24+sign*.96;
    put(drum,m.iron,[post,5.88,.39],[.074,.074,.47]);
    put(sphere,m.bronze,[post,5.88,.633],[.133,.133,.133]);
    beam(m.iron,[post,5.88,.242],[post,6.39,.29],.058);
  }
  for(const h of [1.675,1.79,1.917,2.004]) box(h>1.9?m.bronze:m.carving,[24,5.744,h],[5.08,.188,.054]);
  for(let i=0;i<32;i++) box(m.carving,[21.61+i*.154,5.817,1.744],[.081,.16,.127]);
  for(let i=0;i<9;i++) {
    const x=range(random,23.38,24.62);
    const end=.42+.077*(i%3);
    beam(m.black,[x-end,6.09,.23+i*.024],[x+end,6.29,.39-i*.013],.176);
  }
  for(let i=0;i<120;i++) {
    const scale=range(random,.028,.106);
    put(jewel,random()>.6?m.ember:m.black,[range(random,22.52,25.48),range(random,5.88,6.4),range(random,.166,.286)],
      [scale*1.83,scale,scale*.63]);
  }
  const papers=[m.velvet,m.teal,m.rail,m.cloth,m.ruby];
  for(const sign of [-1,1]) {
    for(let stack=0;stack<6;stack++) {
      const x=34.28+stack*.735;
      const y=sign*(1.07+Math.sin(Math.PI*stack/6)*1.06);
      let bottom=.03;
      for(let tier=0;tier<1+stack%3;tier++) {
        const w=.6-tier*.132, h=range(random,.224,.492), d=.51-.077*tier;
        const paper=papers[Math.floor(random()*papers.length)];
        box(paper,[x,y,bottom+h/2],[w,d,h]);
        box(paper,[x,y,bottom+h],[w+.019,d+.017,h*.163]);
        box(m.dish,[x,y,bottom+h*.54],[w+.026,.055,h*1.105]);
        box(m.dish,[x,y,bottom+h*.54],[.064,d+.026,h*1.105]);
        put(ring,m.dish,[x,y,bottom+h*1.15],[.179,.073,.076]);
        bottom+=h*1.1;
      }
    }
  }
}
