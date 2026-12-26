// Acabado de consola de los 90: menos polígonos, caras planas, poco color y tramado
import {T} from './personaje.js';import {MeshoptSimplifier as S} from './simplifica.js';await S.ready;
const GC=new Map(),MC=new Map();
const lam=(m,plano)=>{if(!m||!(m.isMeshLambertMaterial||m.isMeshPhongMaterial))return m;const k=m.uuid+plano;if(MC.has(k))return MC.get(k);const l=new T.MeshLambertMaterial({color:m.color,map:m.map,emissive:m.emissive,emissiveMap:m.emissiveMap,emissiveIntensity:m.emissiveIntensity,side:m.side,transparent:m.transparent,opacity:m.opacity,alphaTest:m.alphaTest,depthWrite:m.depthWrite,flatShading:!!plano,envMap:m.envMap,reflectivity:Math.min(.12,m.reflectivity||0),combine:m.combine});MC.set(k,l);return l};
export function retro(o,{k:k0=.4,err=.03,min=60,plano=1,pelo=0,cara=0}={}){o.traverse(q=>{if(!q.isMesh||q.isInstancedMesh||q.userData.retro)return;q.userData.retro=1;
 const g=q.geometry,sk=q.isSkinnedMesh,P=g.attributes.position,k=pelo&&!sk?pelo:cara&&sk&&P.count>9000?cara:k0,I=g.index&&new Uint32Array(g.index.array);
 if(I&&!g.groups.length&&k<1&&I.length/3>min){const key=g.uuid+k;if(!GC.has(key)){const[r]=S.simplify(I,new Float32Array(P.array),3,Math.max(12,Math.floor(I.length*k/3)*3),err,[]);const h=g.clone();h.setIndex(new T.BufferAttribute(r,1));GC.set(key,h)}q.geometry=GC.get(key)}
 if(!sk)q.material=Array.isArray(q.material)?q.material.map(m=>lam(m,plano&&!pelo)):lam(q.material,plano&&!pelo)})}
// postproceso: pocos niveles de color con tramado de Bayer
export function consola(ren,W,H){const rt=new T.WebGLRenderTarget(W,H,{magFilter:T.NearestFilter,minFilter:T.NearestFilter,type:T.HalfFloatType}),e=new T.Scene(),c=new T.OrthographicCamera(-1,1,1,-1,0,1);
 e.add(new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:{t:{value:rt.texture}},depthTest:false,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`uniform sampler2D t;varying vec2 v;
float b2(vec2 a){a=floor(a);return fract(a.x/2.+a.y*a.y*.75);}float b4(vec2 a){return b2(.5*a)*.25+b2(a);}
void main(){vec3 c=texture2D(t,v).rgb;c=mix(c*12.92,1.055*pow(max(c,0.),vec3(1./2.4))-.055,step(.0031308,c));c=(c-.5)*1.06+.5;c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.12);gl_FragColor=vec4(floor(clamp(c,0.,1.)*21.+b4(gl_FragCoord.xy))/21.,1.);}`})));
 return(s,cam)=>{ren.setRenderTarget(rt);ren.render(s,cam);ren.setRenderTarget(null);ren.render(e,c)}}
