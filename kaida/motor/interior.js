// Habitáculo completo para coches sin interior (diseño propio, en metros; frente = +z, izquierda = +x)
import {T} from './personaje.js';
import {pulido,mecan,lacado,plast,tela,cuero,goma,brilla,conTex,pon,gr,rep,rb,tor,dis,ani,man,piel,forma,ext,asiento,volante} from './taller.js';
const cuadro=()=>{const m=conTex('cuadro',192,72,'#07080c',(p,w,h,x)=>{const e=(cx,cy,r,n,v,c='#ffb02e')=>{x.strokeStyle='#e9ecf5';x.lineWidth=1.5;x.beginPath();x.arc(cx,cy,r,.75*Math.PI,2.25*Math.PI);x.stroke();for(let i=0;i<=n;i++){const a=(.75+1.5*i/n)*Math.PI;x.beginPath();x.moveTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r);x.lineTo(cx+Math.cos(a)*r*.8,cy+Math.sin(a)*r*.8);x.strokeStyle=i>n*.8?'#ff3b30':'#e9ecf5';x.stroke()}const a=(.75+1.5*v)*Math.PI;x.strokeStyle=c;x.lineWidth=2.5;x.beginPath();x.moveTo(cx,cy);x.lineTo(cx+Math.cos(a)*r*.88,cy+Math.sin(a)*r*.88);x.stroke();x.fillStyle='#2a2c36';x.beginPath();x.arc(cx,cy,3,0,7);x.fill()};e(96,37,31,9,.62);e(38,39,24,8,.5);e(152,39,20,6,.55);e(184,18,9,4,.4);p('#3ddc84',60,60,5,3);p('#ffb02e',127,60,5,3)});m.emissive=new T.Color('#ffffff');m.emissiveMap=m.map;m.emissiveIntensity=.95;return m};
const radio=()=>{const m=conTex('radio',96,40,'#101218',(p,w,h,x)=>{p('#0c2f3a',10,5,76,15);x.fillStyle='#6fe3ff';x.font='bold 11px monospace';x.fillText('21:47',26,17);for(let i=0;i<7;i++){p('#3b3e4a',10+i*11,25,9,5);p('#ffb02e',13+i*11,27,3,1)}p('#23252e',10,33,76,3)});m.emissive=new T.Color('#ffffff');m.emissiveMap=m.map;m.emissiveIntensity=.7;return m};
export function interior({w=.7,cz=.75,cy=.9,ty=1.2,rz=-1.5,fl=.2,sz=-.27,sx=.36,lado=1,as=.135,mc='#31313b',mt='#4a4a58',acc='#c8302a'}={}){
 const G=new T.Group(),os=plast('#25252d'),cl=plast('#3a3a45'),mq=goma('#1d1d23'),cu=cuero(mc),te=tela(mt),L=cz-rz,D=lado*sx,dz=cz-.36;
 // suelo, túnel y pedales
 G.add(rb(w*2,.03,L+.1,.008,goma('#23232a'),0,fl,(cz+rz)/2),rb(.2,.2,cz-sz+.25,.04,os,0,fl+.1,(cz+sz-.3)/2),...[[-.09,.06],[.02,.06],[.12,.05]].map(([x,a])=>rb(a,.075,.012,.005,mecan('#8b909c'),D-x*lado,fl+.13,cz-.12,.6)));
 // salpicadero
 const perf=[[cz+.02,cy-.05],[cz-.12,cy-.012],[dz+.05,cy+.0],[dz+.0,cy-.022],[dz-.012,cy-.06],[dz+.02,cy-.1],[dz+.012,cy-.2],[dz+.055,cy-.23],[dz+.05,cy-.36],[dz+.16,cy-.4],[cz+.02,cy-.4]];
 G.add(ext(forma(perf),w*1.97,os,.006,0,0,0,0,-Math.PI/2),rb(w*1.96,.012,.018,.004,cl,0,cy-.085,dz-.002),rb(w*1.96,.006,.012,.002,lacado(acc),0,cy-.104,dz+.008));
 // visera y cuadro
 const V=rep(15,i=>i).map(i=>{const a=i/14*Math.PI,x=D+Math.cos(a)*.185,y=cy-.045+Math.sin(a)**.7*.082;return[[x,y,dz+.1],[x*1,y+.006,dz-.03],[D+(x-D)*.95,y-.008,dz-.035],[D+(x-D)*.93,y-.012,dz+.09]]});G.add(piel(V,os));
 G.add(pon(new T.Mesh(new T.PlaneGeometry(.33,.112),cuadro()),D,cy-.045,dz-.0215,-.22,Math.PI,0));
 // salidas de aire
 for(const x of[-lado*.09,lado*.09-0,-lado*(w-.13),lado*(w-.09)])G.add(rb(.12,.062,.02,.008,cl,x,cy-.052,dz-.012),...rep(4,k=>rb(.1,.004,.012,.0015,mq,x,cy-.073+k*.014,dz-.022)));
 // consola central
 G.add(rb(.23,.27,.09,.02,cl,0,cy-.24,dz+.015,.12),pon(new T.Mesh(new T.PlaneGeometry(.185,.077),radio()),0,cy-.165,dz-.045,.12,Math.PI,0),...rep(3,k=>gr(tor([[0,0],[.022,0],[.02,.018],[0,.018]],plast('#17171c'),{e:'z',n:18,x:(k-1)*.063,y:cy-.262,z:dz-.05}),rb(.003,.014,.002,.0008,brilla('#ffb02e'),(k-1)*.063,cy-.257,dz-.052))),rb(.18,.05,.14,.018,cl,0,fl+.215,dz-.14));
 // palanca, fuelle, freno de mano, posavasos
 const pz=dz-.17,py=fl+.24;G.add(tor([[.062,0],[.05,.014],[.036,.03],[.018,.06],[.01,.085]],cuero('#1f1f26'),{x:0,y:py,z:pz,n:18,b:0}),ani(.062,.004,pulido('#9aa0ad'),0,py+.002,pz,'y',24,6),dis(.006,.12,pulido(),0,py+.09,pz,'y',10),tor([[0,-.024],[.013,-.022],[.022,-.006],[.024,.008],[.017,.022],[0,.026]],lacado('#1a1a20'),{x:0,y:py+.165,z:pz,n:20,b:.003}),dis(.012,.002,brilla('#e9ecf5'),0,py+.1905,pz,'y',14),pon(gr(man([[0,0,-.12],[0,.03,0],[0,.075,.12]],.014,cuero('#1f1f26'),{n:10,s:10}),dis(.009,.014,pulido(),0,.08,.13,'z',12)),-lado*.045,fl+.21,sz+.05),dis(.038,.02,mq,lado*.03,fl+.205,sz+.12,'y',22,.002,.031));
 // guantera
 G.add(rb(.4,.145,.03,.014,cl,-D,cy-.29,dz+.03,.06),rb(.06,.016,.012,.004,mecan(),-D,cy-.245,dz+.008));
 // volante y columna
 const vo=gr(volante({r:.182}),dis(.04,.24,os,0,0,-.13));const vi=pon(gr(vo),D,cy-.105,dz-.215,-.38,Math.PI,0);G.add(vi,...[1,-1].map(q=>pon(man([[0,0,0],[q*.08,.01,-.01],[q*.13,.02,-.015]],.007,os,{n:6,s:8}),D,cy-.075,dz-.12)));
 // asientos
 for(const q of[1,-1])G.add(pon(asiento({m:te,mc:cu,ms:plast('#1b1b21'),nu:8,nv:20}),q*sx,fl+as,sz),pon(gr(rb(.05,.012,.03,.004,plast('#1a1a20'),0,0,0),rb(.022,.05,.012,.003,lacado(acc),0,.03,0)),q*(sx-.225),fl+.23,sz-.12));
 // puertas
 const z0=sz-.42,z1=cz-.06,zm=(z0+z1)/2,l=z1-z0,yb=cy-.02,al=yb-fl-.06;for(const q of[1,-1]){const x=q*(w-.005);G.add(rb(.035,al,l,.012,os,x,fl+.05+al/2,zm),rb(.03,.17,l*.78,.012,te,x-q*.014,yb-.21,zm-.02),rb(.075,.045,l*.52,.018,cu,x-q*.035,yb-.27,zm-.05),man([[x-q*.02,yb-.1,zm+.17],[x-q*.05,yb-.095,zm+.13],[x-q*.02,yb-.1,zm+.06]],.007,pulido(),{n:10,s:8}),pon(gr(dis(.075,.012,mq,0,0,0,'x',26),ani(.076,.005,cl,0,0,0,'x',26,6)),x-q*.02,fl+.17,z1-.16),...rep(3,k=>rb(.012,.006,.022,.002,plast('#6a6a76'),x-q*.05,yb-.246,zm+.02+k*.032)),rb(.04,.02,l,.008,cl,x-q*.006,yb-.005,zm))}
 // plazas traseras y bandeja
 if(rz<sz-.75){const zb=sz-.62;G.add(...[1,-1].flatMap(q=>[rb(.44,.12,.36,.05,cu,q*.27,fl+.2,zb),rb(.3,.13,.3,.05,te,q*.27,fl+.205,zb+.01),rb(.44,.44,.11,.045,cu,q*.27,fl+.42,zb-.2,-.32),rb(.28,.38,.12,.045,te,q*.27,fl+.42,zb-.193,-.32)]),rb(w*1.8,.02,Math.max(.1,zb-.28-rz),.008,goma('#2a2a32'),0,fl+.62,(zb-.28+rz)/2),...[1,-1].map(q=>dis(.07,.012,mq,q*w*.55,fl+.635,(zb-.28+rz)/2,'y',22)))}
 else G.add(rb(w*1.9,cy-fl,.03,.01,os,0,(cy+fl)/2,rz));
 // retrovisor y parasoles
 G.add(rb(.23,.058,.02,.012,plast('#17171c'),0,ty-.065,cz-.62,.1),pon(new T.Mesh(new T.PlaneGeometry(.21,.044),pulido('#b9cbe0')),0,ty-.065,cz-.6315,.1,Math.PI,0),dis(.006,.06,os,0,ty-.03,cz-.6,'y',8));
 G.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true});G.userData={vol:vi,gira:vo,centro:[D,cy-.105,dz-.215],incl:.38,r:.182,asiento:[D,fl+as,sz]};return G}

// manos al volante: devuelve las poses de los brazos en coordenadas del personaje (giro en radianes)
const M4=new T.Matrix4();
export function alVolante(I,p,giro=0,U=2.79){const u=I.userData,h=[];u.gira.rotation.z=-giro;I.updateWorldMatrix(true,true);p.grupo.updateWorldMatrix(true,true);const g0=p.cabeza.parent;U/=new T.Vector3().setFromMatrixScale(g0.matrixWorld).x;M4.copy(g0.matrixWorld).invert();const base=u.vol.matrixWorld;
 for(const s of[-1,1]){const a=.2-giro*s*.9,q=new T.Vector3(-s*Math.cos(a)*u.r,Math.sin(a)*u.r,0).applyMatrix4(base).applyMatrix4(M4),n=new T.Vector3(0,0,1).transformDirection(base).transformDirection(M4);
  const di=new T.Vector3(-.3,.32,.9).normalize(),pa=new T.Vector3(-.9,-.25,-.2).normalize();const k=.082*U,w=q.clone().addScaledVector(new T.Vector3(di.x*s,di.y,di.z),-k).addScaledVector(new T.Vector3(pa.x*s,pa.y,pa.z),-.012*U);
  h.push({abs:w.toArray(),mano:[0,0,0],polo:[.75,-1,-.25],tipo:'volante',dir:di.toArray(),palma:pa.toArray()})}return{R:h[0],L:h[1]}}
