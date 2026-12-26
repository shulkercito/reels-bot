// Taller: materiales y formas de detalle para piezas e interiores (metros)
import {T,textura} from './personaje.js';import {entorno} from './garaje.js';
const V=(x,y,z)=>new T.Vector3(x,y,z),MM=new Map(),memo=(k,f)=>{if(!MM.has(k))MM.set(k,f());return MM.get(k)};
const ruido=(k,c,a,w=48)=>memo('t'+k+c,()=>{const b=new T.Color(c),t=textura(w,w,c,(p)=>{for(let i=0;i<w*w*.35;i++){const q=b.clone().offsetHSL(0,0,(Math.random()-.5)*a);k==='cep'?p('#'+q.getHexString(),Math.random()*w-8,Math.random()*w,6+Math.random()*18,1):p('#'+q.getHexString(),Math.random()*w,Math.random()*w,1+Math.random()*2,1+Math.random()*2)}},0);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(5,5);return t});
const F=(k,o)=>memo(k,()=>new T.MeshPhongMaterial({side:T.DoubleSide,envMap:entorno(),combine:T.MixOperation,...o}));
/* materiales */
export const pulido=(c='#d9dde6')=>F('pu'+c,{color:c,specular:'#ffffff',shininess:90,reflectivity:.42});
export const mecan=(c='#aeb4c0')=>F('me'+c,{map:ruido('cep',c,.1),specular:'#9aa0b0',shininess:45,reflectivity:.2});
export const fundido=(c='#8d929e')=>F('fu'+c,{map:ruido('gra',c,.13),specular:'#3a3d48',shininess:14,reflectivity:.05});
export const lacado=(c)=>F('la'+c,{color:c,specular:'#ffffff',shininess:70,reflectivity:.13});
export const plast=(c='#23232b')=>F('pl'+c,{color:c,specular:'#17171c',shininess:14,reflectivity:.02});
export const goma=(c='#1b1b20')=>F('go'+c,{color:c,specular:'#2c2c34',shininess:8,reflectivity:0});
export const tela=(c='#3a3a47')=>F('te'+c,{map:ruido('gra',c,.09,32),specular:'#000000',shininess:1,reflectivity:0});
export const cuero=(c='#24242c')=>F('cu'+c,{map:ruido('gra',c,.04,32),specular:'#4a4a55',shininess:22,reflectivity:.03});
export const carbono=()=>F('carb',{map:memo('tcarb',()=>{const t=textura(16,16,'#1d1e25',p=>{for(let y=0;y<16;y++)for(let x=0;x<16;x++)if(((x>>1)+(y>>1))%4<2)p('#33353f',x,y,1,1)},0);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(7,7);return t}),specular:'#c9d2e6',shininess:80,reflectivity:.12});
export const brilla=c=>memo('br'+c,()=>new T.MeshBasicMaterial({color:c,side:T.DoubleSide}));
export const conTex=(k,w,h,c,f,o={})=>F('tx'+k,{map:memo('ttx'+k,()=>{const t=textura(w,h,c,f,0);t.wrapS=t.wrapT=T.RepeatWrapping;return t}),specular:'#33343e',shininess:12,reflectivity:.04,...o});
/* formas */
export const pon=(o,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{o.position.set(x,y,z);o.rotation.set(rx,ry,rz);return o};
export const gr=(...o)=>{const q=new T.Group();q.add(...o.flat(9).filter(Boolean));return q};
export const rep=(n,f)=>[...Array(n)].map((_,i)=>f(i)).flat(9);
const eje=(g,e)=>{if(e==='x')g.rotateZ(-Math.PI/2);if(e==='z')g.rotateX(Math.PI/2);return g};
// caja de cantos redondeados
export const rb=(w,h,d,r,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{r=Math.min(r,w*.49,h*.49,d*.49);const P=[],a=w/2-r,b=h/2-r;[[a,b,0],[-a,b,1],[-a,-b,2],[a,-b,3]].forEach(([X,Y,q])=>{for(let i=0;i<=3;i++){const t=(q+i/3)*Math.PI/2;P.push([X+Math.cos(t)*r,Y+Math.sin(t)*r])}});return ext(forma(P),d,m,r*.6,x,y,z,rx,ry,rz)};
// torneado con chaflán en los cantos: P=[[radio,altura],...]
export const tor=(P,m,{e='y',n=28,b=.0022,x=0,y=0,z=0,a=Math.PI*2}={})=>{const Q=[];P.forEach((p,i)=>{const A=P[i-1],B=P[i+1];if(!A||!B||p[2]===0){Q.push(p);return}const f=q=>{const dx=q[0]-p[0],dy=q[1]-p[1],l=Math.hypot(dx,dy)||1,k=Math.min(b,l*.45);return[p[0]+dx/l*k,p[1]+dy/l*k]};Q.push(f(A),f(B))});
 // caras planas: cada tramo con su propia normal
 const pts=[];const g=new T.LatheGeometry(Q.map(q=>new T.Vector2(Math.max(0,q[0]),q[1])),n,0,a);return pon(new T.Mesh(eje(g,e),m),x,y,z)};
export const dis=(r,h,m,x=0,y=0,z=0,e='z',n=28,b=.0025,ri=0)=>tor(ri?[[ri,-h/2],[r,-h/2],[r,h/2],[ri,h/2],[ri,-h/2]]:[[0,-h/2],[r,-h/2],[r,h/2],[0,h/2]],m,{e,n,b,x,y,z});
export const ani=(r,t,m,x=0,y=0,z=0,e='z',n=28,s=10,a=Math.PI*2)=>{const g=new T.TorusGeometry(r,t,s,n,a);if(e==='x')g.rotateY(Math.PI/2);if(e==='y')g.rotateX(Math.PI/2);return pon(new T.Mesh(g,m),x,y,z)};
// tubo suave por puntos con radio variable
export const man=(P,R,m,{n=28,s=12,pl=1,cierra=0}={})=>{const c=new T.CatmullRomCurve3(P.map(p=>V(...p)),!!cierra),f=c.computeFrenetFrames(n,!!cierra),pos=[],uv=[],ix=[],r=u=>{if(!Array.isArray(R))return R;const k=u*(R.length-1),i=Math.min(R.length-2,k|0);return R[i]+(R[i+1]-R[i])*(k-i)};for(let i=0;i<=n;i++){const p=c.getPoint(i/n),q=r(i/n);for(let j=0;j<=s;j++){const a=j/s*Math.PI*2,v=p.clone().addScaledVector(f.normals[i],Math.cos(a)*q).addScaledVector(f.binormals[i],Math.sin(a)*q*pl);pos.push(v.x,v.y,v.z);uv.push(i/n*4,j/s*2)}}for(let i=0;i<n;i++)for(let j=0;j<s;j++){const a=i*(s+1)+j,b=a+s+1;ix.push(a,b,a+1,b,b+1,a+1)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(ix);g.computeVertexNormals();return new T.Mesh(g,m)};
// superficie por secciones; tapa=1 cierra los extremos
export const piel=(S,m,tapa=0,ku=1,kv=1)=>{const n=S.length,k=S[0].length,pos=[],uv=[],ix=[];S.forEach((s,i)=>s.forEach((p,j)=>{pos.push(...p);uv.push(i/(n-1)*ku,j/(k-1)*kv)}));for(let i=0;i<n-1;i++)for(let j=0;j<k-1;j++){const a=i*k+j,b=a+k;ix.push(a,b,a+1,b,b+1,a+1)}if(tapa)for(const i of[0,n-1]){const c=S[i].reduce((a,p)=>a.map((v,q)=>v+p[q]/k),[0,0,0]),o=pos.length/3;pos.push(...c);uv.push(.5,.5);S[i].forEach((p,j)=>{pos.push(...p);uv.push(.1,j/k);if(j)ix.push(o,o+j,o+j+1)})}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(ix);g.computeVertexNormals();return new T.Mesh(g,m)};
export const forma=(P,H=[])=>{const s=new T.Shape(P.map(p=>new T.Vector2(...p)));for(const h of H){const q=new T.Path();if(h.r)q.absarc(h.x||0,h.y||0,h.r,0,Math.PI*2,true);else q.setFromPoints(h.map(p=>new T.Vector2(...p)));s.holes.push(q)}return s};
export const ext=(s,d,m,b=.003,x=0,y=0,z=0,rx=0,ry=0,rz=0,cs=10)=>{const g=new T.ExtrudeGeometry(s,{depth:Math.max(.0001,d-2*b),bevelEnabled:b>0,bevelThickness:b,bevelSize:b,bevelOffset:-b,bevelSegments:2,curveSegments:cs});g.translate(0,0,-(d-2*b)/2);return pon(new T.Mesh(g,m),x,y,z,rx,ry,rz)};
export const polar=(n,f,a0=0,a1=Math.PI*2)=>[...Array(n)].map((_,i)=>{const a=a0+(a1-a0)*i/n,r=f(a,i);return[Math.cos(a)*r,Math.sin(a)*r]});
// tornillo hexagonal con arandela, eje z hacia fuera
export const torn=(x,y,z,r=.007,e='z',m)=>{const M=m||pulido('#c3c8d4'),g=gr(dis(r*1.45,r*.35,M,0,0,r*.17,'z',14,.0004),pon(new T.Mesh(eje(new T.CylinderGeometry(r*.92,r,r*1.1,6),'z'),M),0,0,r*.85));const o=pon(g,x,y,z);if(e==='x')o.rotation.y=Math.PI/2;if(e==='-x')o.rotation.y=-Math.PI/2;if(e==='y')o.rotation.x=-Math.PI/2;if(e==='-y')o.rotation.x=Math.PI/2;if(e==='-z')o.rotation.y=Math.PI;return o};
export const corona=(n,r,h,k=.4)=>{const P=[];for(let i=0;i<n;i++){const s=Math.PI*2/n;for(const[a,R]of[[-.5,r-h*.5],[-.26,r-h*.45],[-.13,r+h*.5],[.13,r+h*.5],[.26,r-h*.45]]){const t=(i+a)*s;P.push([Math.cos(t)*R,Math.sin(t)*R])}}return P};
export const engr=(n,r,h,d,m,ri=.012,x=0,y=0,z=0,al=1)=>{const H=[{r:ri}];if(al&&r>.045)for(let i=0;i<6;i++){const a=i*Math.PI/3;H.push({x:Math.cos(a)*(r*.58),y:Math.sin(a)*(r*.58),r:r*.15})}return gr(pon(ext(forma(corona(n,r,h),H),d,m,.0012),x,y,z),dis(ri*1.7,d*1.25,m,x,y,z,'z',18,.001,ri))};
/* perfil alar cerrado (NACA de 4 cifras); inv=alerón */
export const naca=(c,g=.13,cb=.05,N=16,inv=1)=>{const f=x=>5*g*(.2969*Math.sqrt(x)-.126*x-.3516*x*x+.2843*x**3-.1036*x**4),k=x=>x<.4?cb/.16*(.8*x-x*x):cb/.36*(.2+.8*x-x*x),P=[];for(let i=0;i<=N;i++){const x=(1+Math.cos(i/N*Math.PI))/2;P.push([x,k(x)+f(x)])}for(let i=1;i<=N;i++){const x=(1-Math.cos(i/N*Math.PI))/2;P.push([x,k(x)-f(x)])}return P.map(([x,y])=>[(.5-x)*c,(inv?-y:y)*c])};
export const alar=(env,c,m,o={})=>{const{g=.12,cb=.06,inv=1,caida=0,ang=0,n=14,punta=1}=o,P=naca(c,g,cb,16,inv),S=[];for(let i=0;i<=n;i++){const u=i/n*2-1,k=1-(1-punta)*Math.abs(u)**3,s=Math.sin(ang),q=Math.cos(ang);S.push(P.map(([z,y])=>{z*=k;y*=k;return[u*env/2,y*q+z*s-caida*u*u,z*q-y*s]}))}return piel(S,m,1,env/c,2)};
/* alerón completo: plano principal, flap, derivas, montantes y pies atornillados */
export const alaGT=({env=1.5,c=.28,h=.3,sep=.42,m=carbono(),mt=mecan('#30323c'),md=carbono(),flap=1,ang=-.1}={})=>{const G=gr(alar(env,c,m,{ang,cb:.075,g:.12}),flap&&pon(alar(env*.985,c*.3,m,{ang:-.42,cb:.08,g:.12}),0,c*.13,-c*.6));
 const d=forma([[c*.62,-.05],[c*.66,.02],[c*.5,.075],[-c*.72,.115],[-c*.82,.1],[-c*.82,-.07],[-c*.7,-.105],[c*.35,-.105],[c*.55,-.085]]);
 for(const q of[1,-1]){G.add(ext(d,.009,md,.002,q*(env/2+.004),0,0,0,-Math.PI/2));for(const[z,y]of[[c*.25,0],[-c*.2,0],[-c*.6,c*.13]])G.add(torn(q*(env/2+.009),y,z,.006,q>0?'x':'-x'));
  const x=q*sep*env/2*1.0,M=forma([[c*.22,-.012],[c*.1,-h*.5],[c*.34,-h],[-c*.3,-h],[-c*.2,-h*.5],[-c*.3,-.012]],[[[c*.02,-h*.36],[-c*.12,-h*.36],[-c*.1,-h*.6],[c*.04,-h*.6]],{x:-c*.04,y:-h*.8,r:c*.055},{x:-c*.05,y:-h*.2,r:c*.045}]);
  G.add(ext(M,.012,mt,.002,x,0,0,0,-Math.PI/2),rb(.07,.012,c*.78,.004,mt,x,-h,0),torn(x+.022,-h+.006,c*.27,.007,'y'),torn(x-.022,-h+.006,c*.27,.007,'y'),torn(x+.022,-h+.006,-c*.27,.007,'y'),torn(x-.022,-h+.006,-c*.27,.007,'y'),torn(x+.007,-.028,c*.05,.005,'x'),torn(x-.007,-.028,c*.05,.005,'-x'))}return G};
/* asiento: superficie curva con pétalos; se usa suelto (baquet) y dentro de los coches */
export const asiento=({m=tela(),mc=cuero(),ms=plast('#17171c'),pet=1,cab=1,cinta=0,nu=14,nv=26,base=1}={})=>{
 // línea central: de la rodilla a la cabeza  [z,y], medio ancho, altura del pétalo
 const K=[[.30,.0,.235,.02],[.27,.035,.245,.045],[.14,.035,.245,.075],[0,.012,.24,.085],[-.12,.0,.235,.085],[-.185,.035,.225,.10],[-.215,.12,.225,.13],[-.24,.26,.232,.135],[-.275,.42,.245,.11],[-.305,.52,.235,.08],[-.325,.585,.15,.05],[-.34,.63,.125,.045],[-.36,.73,.125,.05],[-.372,.79,.10,.03],[-.38,.80,.06,.0]];
 const C=new T.CatmullRomCurve3(K.map(k=>V(0,k[1],k[0]))),en=v=>{const x=v*(K.length-1),i=Math.min(K.length-2,x|0),f=x-i,s=f*f*(3-2*f);return[2,3].map(q=>K[i][q]+(K[i+1][q]-K[i][q])*s)};
 const P=(u,v,o=0)=>{const p=C.getPoint(v),t=C.getTangent(v),n=V(0,-t.z,t.y),[w,e]=en(v),a=Math.abs(u),b=e*pet*Math.max(0,(a-.52)/.48)**1.5;return[u*w,p.y+n.y*(b+o),p.z+n.z*(b+o)]};
 const cara=(u0,u1,o,m,n=nu,bom=0)=>piel(rep2(nv+1,i=>rep2(n+1,j=>{const s=j/n;return P(u0+(u1-u0)*s,i/nv,o+bom*Math.sin(s*Math.PI)**.6)})),m,0,6,2);
 const G=gr(cara(-1.03,1.03,-.035,ms),cara(-.56,.56,.012,m,8,.012),cara(-1.02,-.5,.008,mc,6,.026),cara(.5,1.02,.008,mc,6,.026));
 // cantos
 for(const u of[1.02,-1.02])G.add(man(rep2(16,i=>P(u,i/15,-.012)),.02,mc,{n:30,s:7}));
 G.add(man(rep2(7,i=>P(-1+i/3,.0,-.012)),.024,mc,{n:12,s:7}),man(rep2(7,i=>P(-1+i/3,1,-.01)),.02,mc,{n:12,s:7}));
 // costuras transversales
 for(const v of[.1,.17,.24,.44,.5,.56])G.add(man(rep2(6,i=>P(-.52+i*.208,v,.0245)),.0022,ms,{n:8,s:4}));
 if(cinta){const r=lacado('#c8302a');for(const q of[1,-1]){G.add(piel(rep2(16,i=>{const v=.34+i/15*.36;return[P(q*(.26+.08*i/15)-.1,v,.034),P(q*(.26+.08*i/15)+.1,v,.034)]}),r));G.add(piel(rep2(8,i=>{const k=i/7;return[P(q*(1-k*.93),.31-.02*k,.03+.03*(1-k)),P(q*(1-k*.93),.35-.02*k,.03+.03*(1-k))]}),r))}const b=P(0,.335,.045);G.add(pon(gr(dis(.03,.014,pulido(),0,0,0,'z',20),dis(.012,.018,lacado('#c8302a'),0,0,0)),b[0],b[1],b[2],-1.1))}
 if(base)for(const q of[1,-1])G.add(rb(.03,.03,.46,.006,mecan('#4b4e59'),q*.17,-.08,.05),rb(.012,.1,.4,.004,ms,q*.17,-.045,.04));
 return G};
const rep2=(n,f)=>[...Array(n)].map((_,i)=>f(i));
/* volante deportivo, eje z hacia el conductor */
export const volante=({r=.178,m=cuero('#1f1f26'),rad=mecan('#3a3c46'),mar=1}={})=>{const G=gr(ani(r,.0165,m,0,0,0,'z',40,10));for(let i=0;i<34;i++){const a=i/34*Math.PI*2;G.add(pon(ani(.0168,.0011,plast('#6a6a76'),0,0,0,'y',8,3),Math.cos(a)*r,Math.sin(a)*r,0,0,0,a))}
 for(const a of[Math.PI*.985,Math.PI*.015,-Math.PI/2]){const s=forma([[.035,-.024],[r-.012,-.014],[r-.012,.014],[.035,.024]],[{x:.075,y:0,r:.0085},{x:.1,y:0,r:.0075},{x:.123,y:0,r:.0065}]);G.add(ext(s,.006,rad,.0012,0,0,-.012,0,0,a))}
 G.add(dis(.052,.016,rad,0,0,-.012),dis(.036,.022,plast('#1a1a20'),0,0,.004,'z',28,.005),dis(.024,.006,lacado('#c8302a'),0,0,.018,'z',24,.002),...rep(6,i=>torn(Math.cos(i*1.047+.5)*.044,Math.sin(i*1.047+.5)*.044,-.004,.0042)),mar&&rb(.026,.036,.036,.006,lacado('#c8302a'),0,r,0));return G};
