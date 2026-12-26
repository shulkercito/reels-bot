// Personaje adulto con anatomía real, acabado de consola de los 90.
// Cuerpo, deformaciones y esqueleto: MakeHuman (dominio público, CC0), preparados en cuerpo.json.
// Uso: await cargar(); const p = crear(cfg) -> { grupo, cabeza, alto, cara(parpadeo, boca), pose(nombre) }
import * as T from './three.js';
export { T };
// Temblor de vértices de PS1: las posiciones encajan en una rejilla gruesa de pantalla
for (const k of ['lambert', 'basic']) T.ShaderLib[k].vertexShader = T.ShaderLib[k].vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nif(gl_Position.w>1.5){vec2 gr=vec2(170.);gl_Position.xy=floor(gl_Position.xy/gl_Position.w*gr+.5)/gr*gl_Position.w;}');

let seed = 7;
const azar = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const mix = (a, b, k) => a + (b - a) * k, cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), gau = (x, s) => Math.exp(-(x * x) / (2 * s * s));
export const mezcla = (c, k) => '#' + new T.Color(c).lerp(new T.Color(k < 0 ? '#120c1c' : '#ffffff'), Math.abs(k)).getHexString();
const V3 = (a) => new T.Vector3(...a);

export function textura(w, h, base, pinta, ruido = 10) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true });
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  pinta && pinta((col, x, y, a = 1, b = 1) => { g.fillStyle = col; g.fillRect(Math.round(x), Math.round(y), Math.round(a), Math.round(b)); }, w, h, g);
  if (ruido) {
    const d = g.getImageData(0, 0, w, h);
    for (let i = 0; i < d.data.length; i += 4) { const n = (azar() - .5) * ruido; for (let k = 0; k < 3; k++) d.data[i + k] += n; }
    g.putImageData(d, 0, 0);
  }
  const t = new T.CanvasTexture(c);
  t.magFilter = t.minFilter = T.NearestFilter; t.generateMipmaps = false; t.colorSpace = T.SRGBColorSpace;
  return t;
}
export const mat = (t, o = {}) => new T.MeshLambertMaterial({ map: t, side: T.DoubleSide, ...o });
export const liso = (c, o) => mat(textura(16, 16, c), o);

// Tela con pliegues pintados
function tela(c, w, h, extra, n = 16, dir = 1) {
  return mat(textura(w, h, c, (p, W, H, g) => {
    for (let i = 0; i < n; i++) {
      const x = azar() * W, y = azar() * H, l = H * (.12 + azar() * .3), a = 1.5 + azar() * 3.5, q = (azar() - .5) * W * .22 * dir;
      g.globalAlpha = .28; g.fillStyle = mezcla(c, i % 3 ? -.42 : .35);
      for (const o of [-W, 0, W]) { g.beginPath(); g.moveTo(x + o, y); g.quadraticCurveTo(x + o + q + a, y + l / 2, x + o + q * .6, y + l); g.quadraticCurveTo(x + o + q - a * .4, y + l / 2, x + o, y); g.fill(); }
    }
    g.globalAlpha = 1; extra && extra(p, W, H, g);
  }, 9));
}

// Interpola anillos clave [y, rx, rz, cx, cz]
function perfil(k) {
  const m = k.map((_, i) => { const a = k[Math.max(0, i - 1)], b = k[Math.min(k.length - 1, i + 1)]; return [1, 2, 3, 4].map(j => ((b[j] || 0) - (a[j] || 0)) / (b[0] - a[0])); });
  return y => {
    let i = 0; while (i < k.length - 2 && y > k[i + 1][0]) i++;
    const a = k[i], b = k[i + 1], h = b[0] - a[0], t = cl((y - a[0]) / h), t2 = t * t, t3 = t2 * t;
    return [y, ...[1, 2, 3, 4].map(j => (2 * t3 - 3 * t2 + 1) * (a[j] || 0) + (t3 - 2 * t2 + t) * h * m[i][j - 1] + (3 * t2 - 2 * t3) * (b[j] || 0) + (t3 - t2) * h * m[i + 1][j - 1])];
  };
}
const serie = (y0, y1, n, f) => Array.from({ length: n + 1 }, (_, i) => f(mix(y0, y1, i / n), i / n));

// Volumen por anillos; u = 0.5 es el frente. def deforma vértices, hueco(u, v) quita caras
export function torno(an, m, seg = 14, { tapa = true, def, hueco, plano = false } = {}) {
  const p = [], uv = [], ix = [], y0 = an[0][0], y1 = an.at(-1)[0], n = seg + 1, R = an.length;
  for (const [y, rx, rz, cx = 0, cz = 0] of an) for (let i = 0; i <= seg; i++) {
    const a = (i / seg - .5) * Math.PI * 2; let q = [cx + Math.sin(a) * rx, y, cz + Math.cos(a) * rz]; if (def) q = def(q, a);
    p.push(...q); uv.push(i / seg, (y - y0) / (y1 - y0));
  }
  for (let r = 0; r < R - 1; r++) for (let i = 0; i < seg; i++) {
    if (hueco && hueco((i + .5) / seg, (r + .5) / (R - 1))) continue;
    const a = r * n + i, c = a + n; ix.push(a, a + 1, c + 1, a, c + 1, c);
  }
  if (tapa) for (const r of [0, R - 1]) {
    const k = p.length / 3, q = [0, 0, 0]; for (let i = 0; i < seg; i++) for (let j = 0; j < 3; j++) q[j] += p[(r * n + i) * 3 + j] / seg;
    p.push(...q); uv.push(.02, r ? .99 : .01);
    for (let i = 0; i < seg; i++) r ? ix.push(k, r * n + i, r * n + i + 1) : ix.push(k, i + 1, i);
  }
  let g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
  if (plano) g = g.toNonIndexed();
  g.computeVertexNormals();
  if (!plano) { const N = g.attributes.normal, a = new T.Vector3(), b = new T.Vector3(); for (let r = 0; r < R; r++) { a.fromBufferAttribute(N, r * n); b.fromBufferAttribute(N, r * n + seg); a.add(b).normalize(); N.setXYZ(r * n, a.x, a.y, a.z); N.setXYZ(r * n + seg, a.x, a.y, a.z); } }
  return new T.Mesh(g, m);
}
export const caja = (w, h, d, m, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const o = new T.Mesh(new T.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); return o; };
const bola = (r, m, x, y, z, sx = 1, sy = 1, sz = 1) => { const o = new T.Mesh(new T.SphereGeometry(r, 9, 7), m); o.position.set(x, y, z); o.scale.set(sx, sy, sz); return o; };

// Tubo por una curva; rs = radios repartidos por la longitud
export function tubo(pts, rs, m, { n = 8, seg = 8, plano = 1, eje } = {}) {
  const c = new T.CatmullRomCurve3(pts.map(V3), false, 'centripetal'), p = [], uv = [], ix = [], rr = t => { const f = t * (rs.length - 1), i = Math.min(rs.length - 2, Math.floor(f)); return mix(rs[i], rs[i + 1], f - i); };
  let lado0 = null;
  for (let j = 0; j <= n; j++) {
    const t = j / n, o = c.getPoint(t), tg = c.getTangent(t), fu = eje ? new T.Vector3(o.x - eje[0], 0, o.z - eje[1]).normalize() : (lado0 ? new T.Vector3().crossVectors(lado0, tg) : new T.Vector3(0, 0, 1));
    const la = new T.Vector3().crossVectors(tg, fu).normalize(); if (la.lengthSq() < .1) la.copy(lado0 || new T.Vector3(1, 0, 0)); const nn = new T.Vector3().crossVectors(la, tg).normalize(); lado0 = la; const r = rr(t);
    for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, q = o.clone().addScaledVector(la, Math.cos(a) * r).addScaledVector(nn, Math.sin(a) * r * plano); p.push(q.x, q.y, q.z); uv.push(i / seg, 1 - t); }
  }
  for (let j = 0; j < n; j++) for (let i = 0; i < seg; i++) { const a = j * (seg + 1) + i, b = a + seg + 1; ix.push(a, b, b + 1, a, b + 1, a + 1); }
  for (const j of [0, n]) for (let i = 1; i < seg - 1; i++) { const a = j * (seg + 1); ix.push(a, a + i, a + i + 1); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(ix); g.computeVertexNormals(); return new T.Mesh(g, m);
}
const hilo = (a, b, r, m) => tubo([a, a.map((q, i) => (q + b[i]) / 2), b], [r, r, r], m, { n: 2, seg: 4 });


/* ---------- datos ---------- */
let D = null;
export async function cargar(url = './cuerpo.json') {
  if (D) return;
  const j = await (await fetch(url)).json(), b = (s, C) => { const x = atob(s), u = new Uint8Array(x.length); for (let i = 0; i < x.length; i++) u[i] = x.charCodeAt(i); return new C(u.buffer); };
  const d = { n: j.n, huesos: j.huesos, H: Object.fromEntries(j.huesos.map((h, i) => [h, i])), pos: b(j.pos, Float32Array), wi: b(j.wi, Uint8Array), wv: b(j.wv, Uint8Array), S: j.S, ojoL: j.ojoL, br: b(j.br, Float32Array), ao: b(j.ao, Uint8Array), morfos: {}, prendas: {} };
  for (const k in j.morfos) d.morfos[k] = [b(j.morfos[k][0], Uint16Array), b(j.morfos[k][1], Int16Array)];
  for (const k of ['cuerpo', 'pestanas', 'dientes', 'lengua']) d[k] = b(j['t_' + k], Uint16Array);
  for (const k in j.prendas) { const p = j.prendas[k], q = d.prendas[k] = { i: b(p.i, Uint16Array), j: b(p.j, Uint16Array), t: b(p.t, Float32Array), tri: b(p.tri, Uint16Array), r: b(p.r, Uint16Array), uv: b(p.uv, Uint16Array), uvb: b(p.uvb, Uint16Array), a: b(p.a, Uint16Array), den: b(p.den, Uint16Array) };
    const N = q.i.length, vec = Array.from({ length: N }, () => new Set()), bor = {}; for (let f = 0; f < q.tri.length; f += 3) for (let e = 0; e < 3; e++) { const x = q.tri[f + e], y = q.tri[f + (e + 1) % 3]; vec[x].add(y); vec[y].add(x); const kk = x < y ? x * 65536 + y : y * 65536 + x; bor[kk] = (bor[kk] || 0) + 1; }
    const orilla = Array.from({ length: N }, () => []); for (const kk in bor) if (bor[kk] === 1) { const x = Math.floor(kk / 65536), y = kk % 65536; orilla[x].push(y); orilla[y].push(x); }
    q.vec = vec.map((s, i) => orilla[i].length ? orilla[i] : [...s]);
  }
  for (const v of j.unas) d.br[v * 2] = 3; // uñas
  for (const v of j.boca) d.br[v * 2] = -4; // interior de la boca
  // zona central de cada pecho: se rehace como una curva continua (siempre va vestida)
  { const N = 13380, c0 = 8451 * 3, cx = Math.abs(d.pos[c0]), cy = d.pos[c0 + 1], cz = d.pos[c0 + 2]; d.busto = [];
    for (const s of [-1, 1]) { const z = []; for (let i = 0; i < N; i++) { const q = Math.hypot(d.pos[i * 3] - s * cx, d.pos[i * 3 + 1] - cy, d.pos[i * 3 + 2] - cz); if (q < .8 && d.pos[i * 3 + 2] > .55) z.push([i, q]); } d.busto.push([s, z]); } }
  D = d;
}
// Borde de cada prenda, calculado por píxel sobre la malla en reposo (r = posición, br = [brazo, avance por el brazo])
const PRE = 'float cue(float d){return max(5.02+d-.42*clamp(r.z,-1.,2.)-r.y,min((abs(r.x)-.66+d*.6)*1.2,5.5-r.y));}float sup(float h,float s,float n){return min(br.x>.5?(s-br.y)*2.2:r.y-h,n);}float inf(float a,float h){return br.x>.5?-9.:min(a-r.y,r.y-h);}';
const CORTE = {
  camiseta: 'sup(.45,.6,cue(0.))', larga: 'sup(.35,1.93,cue(.12))', interior: 'sup(1.75,.12,cue(-.02))',
  chaqueta: 'min(sup(.35,1.93,cue(.12)),(r.z>.1&&br.x<.5)?abs(r.x)-.3-.05*max(0.,r.y-.5):9.)',
  cenida: 'sup(1.1,1.9,min(cue(.05),max(4.25-r.y+(r.z<0.?.3:0.),abs(r.x)-.62)))',
  corto: 'min(cue(0.),min(min(max(4.05-r.y+smoothstep(.3,-.3,r.z)*.25,.17-abs(abs(r.x)-.8)),(.32-br.x)*3.),r.y-2.5))',
  pantalon: 'inf(1.3,-7.87)', baggy: 'inf(.98,-7.94)', larga2: 'min(1.5-r.y,r.y+5.4)', bajolarga: 'inf(1.3,-3.6)',
  tirantes: 'min(cue(0.),min(min(max(3.9-r.y+smoothstep(.3,-.3,r.z)*.2,.075-abs(abs(r.x)-.78)),(.32-br.x)*3.),r.y-1.05))', short: 'inf(1.3,-2.1)', mallas: 'inf(1.45,-7.42)', cinturon: 'inf(1.3,1.02)', calcetin: 'inf(-5.4,-7.8)', falda: 'min(1.5-r.y,r.y+2.3)',
  bajofalda: 'inf(1.3,-.9)', zapa: '(br.x>.5?-9.:-7.42-r.y)', merce: '(br.x>.5?-9.:max(-7.86-r.y,min(-7.55-r.y,r.z-1.75)))', bota: '(br.x>.5?-9.:-6.5-r.y)',
};
// piel: huecos más oscuros y cálidos, clavículas, tendones del cuello, nudillos y yemas rosados
const PIEL = `float so=clamp((1.-vAo)*1.5,0.,1.);float ax=abs(r.x);
 float fr=smoothstep(.1,.45,r.z)*step(br.x,.5);float yc=4.62+.2*smoothstep(.1,1.3,ax);
 float cla=smoothstep(.12,.3,ax)*(1.-smoothstep(1.05,1.4,ax))*fr;so+=cla*(.34*exp(-pow((r.y-yc-.13)/.07,2.))+.16*exp(-pow((r.y-yc+.1)/.09,2.)));
 float ten=.1+.42*clamp((r.y-4.7)/1.2,0.,1.);so+=.2*exp(-pow((ax-ten-.07)/.05,2.))*smoothstep(4.65,4.9,r.y)*(1.-smoothstep(5.4,5.75,r.y))*smoothstep(.15,.4,r.z);
 so+=.3*exp(-(ax*ax/.012+pow(r.y-4.66,2.)/.012))*fr;
 float cl=cla*exp(-pow((r.y-yc)/.05,2.))*.12;
 float ro=smoothstep(2.05,2.75,br.y)*step(.5,br.x)*.16+.1*exp(-pow((br.y-1.)/.12,2.))*step(.5,br.x);
 vec3 cu=mix(vec3(1.),vec3(.52,.36,.33),clamp(so,0.,.85))*mix(vec3(1.),vec3(1.06,.8,.78),ro)+cl;
 diffuseColor.rgb*=cu*vec3(bo,bo*.8,bo*.8);`;
function corte(m, { unas, campo, tapa = [], mapB, limite, ribete, ancho = .07 }) {
  m.customProgramCacheKey = () => campo + tapa + !!mapB + !!unas + limite + !!ribete + ancho;
  m.onBeforeCompile = q => {
    if (mapB) q.uniforms.mapB = { value: mapB }; if (unas) q.uniforms.una = { value: new T.Color(unas) }; if (ribete) q.uniforms.rib = { value: new T.Color(ribete) };
    q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aRe;attribute vec2 aBr;attribute float aAo;varying float vAo;attribute vec2 aUvB;varying vec3 vRe;varying vec2 vBr;varying vec2 vUvB;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRe=aRe;vBr=aBr;vAo=aAo;vUvB=aUvB;');
    q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vAo;varying vec3 vRe;varying vec2 vBr;varying vec2 vUvB;uniform sampler2D mapB;uniform vec3 rib;uniform vec3 una;vec3 r;vec2 br;' + PRE)
      .replace('#include <map_fragment>', 'r=vRe;br=vBr;' + (campo ? `float fc=${campo};if(fc<0.)discard;` : '') + tapa.map(t => `if(${t[0]}>${t[1].toFixed(3)})discard;`).join('') + (campo ? '' : 'float bo=mix(1.,.1,smoothstep(.5,1.6,-br.x));') + (mapB ? `diffuseColor*=(${limite})?texture2D(mapB,vUvB):texture2D(map,vMapUv);` : '\n#include <map_fragment>\n' + (campo ? '' : PIEL + (unas ? 'if(br.x>1.9){diffuseColor.rgb=una;cu=una;}' : ''))) + (ribete ? `if(fc<${ancho.toFixed(3)})diffuseColor.rgb=rib;` : ''));
    if (!campo) q.fragmentShader = q.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance*=cu*bo;');
  };
  return m;
}
const K = .31; // decímetros de la malla -> unidades de escena
const v3 = (a, i) => new T.Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]);
const suma = (pos, k, w) => { const m = D.morfos[k]; if (!m || !w) return; const q = w / D.S; for (let i = 0; i < m[0].length; i++) { const v = m[0][i] * 3; pos[v] += m[1][i * 3] * q; pos[v + 1] += m[1][i * 3 + 1] * q; pos[v + 2] += m[1][i * 3 + 2] * q; } };

// Reparte cada control entre varias zonas para que el cambio sea armónico
function pesos(c) {
  const w = {}, p = (k, v) => { w[k] = (w[k] || 0) + v; }, s = (k, t, n = 1, m = n) => t < 0 ? p(k + '-', -t * n) : p(k + '+', t * m);
  const q = k => c[k] - 1;
  if (c.hombre) { p('hombre', 1); s('mandibula', .3); s('menton', .2); s('mano', .15); s('ojo', .4); s('narizh', -.2); p('e_cierra', 1); return w; }
  s('peso', q('complexion'), 3.6, 2.1);
  s('pecho', q('pecho'), 1.35, .62); s('busto', q('pecho'), .1, .3); s('firmeza', .15 - (c.caidaPecho - 1) * 1.1); s('palto', -(c.caidaPecho - 1) * .5);
  s('gluteo', q('culo'), 1.2, 1.5); s('cadera', q('culo'), .2, .4); s('muslo', q('culo'), .15, .32); s('caderah', q('culo'), .1, .22);
  s('cintura', q('cintura') - .05, 4, 3.4); s('vientre', -q('cintura'), .5, .8);
  s('cadera', q('cadera'), 2.4, 2.2); s('caderah', q('cadera'), 1.6, 1.4);
  s('muslo', q('muslos'), 2.4, 2.2); s('gemelo', q('pantorrillas'), 2.4, 2); s('hombro', q('hombros'), 2.6, 2.2); s('brazo', q('brazos'), 2.4, 1.6);
  s('femur', q('piernas') + .05, 3, 3); s('tibia', q('piernas') + .05, 3, 3); s('mano', q('manos') - .12, 2, 2); s('hombro', -1.0); s('brazo', -.45); s('deltoide', -.8); s('brazom', -.6); s('ante', -.35); s('torsoh', -.18); s('uve', -.35); s('dorsal', -.4); s('muneca', -.4);
  s('pecho', .12); s('pdist', -.75 - .3 * q('pecho')); s('ppunta', -.6); s('palto', .1 - .25 * q('pecho'));
  s('dedog', -.75); s('dedol', .3); s('dedos', -.6); s('cuelloz', -.35); s('cuelloc', -.45); s('cintura', -.12); s('cuello', -.5); s('cuellol', -.15);
  // cara
  p('c_oval', .35); s('grasa', .12); s('mandibula', q('mandibula') - .32, 2.2, 2.2); s('menton', q('mandibula') - .22, 1.2, 1.4); s('ancho', q('anchoCara'), 3.2, 2.8); s('largo', q('largoCara'), 3.2, 3.2); s('barbilla', q('barbilla'), .7, .6);
  s('pomulo', q('pomulos') + .06, 1.5, 1.4); s('mejilla', .16 - q('pomulos'), .8, .8); s('frente', q('frente'), 4, 4);
  s('ojo', q('tamOjos') + .62, 2.2, 1.7); s('ojoalt', .55); s('ojosep', .12); s('ojosep', q('sepOjos'), 4, 4); s('ojoinc', q('inclOjos') + .06, 1.6, 1.6);
  s('narizh', q('nariz') - .7, 1.1, 1.1); s('narizv', q('nariz') - .7, 1, .8); s('narizp', .4); s('narizd', q('nariz') - .7, .8, .6);
  s('bocah', q('boca') - .14, 2.2, 2.2); for (const l of ['labiosup', 'labioinf']) s(l, q('grosorLabios') + .08, 1.1, 1); for (const l of ['labiosh', 'labioih']) s(l, q('grosorLabios') + .05, 1, .9);
  if (c.formaCara && c.formaCara !== 'media') p('c_' + c.formaCara, .8);
  s('greca', .35);
  s('mentonz', .36 + (c.menton - 1) * 1.6); s('progna', .12 + (c.menton - 1) * .8);
  if (c.acabado === 'pintado') { p('e_cierra', 1); for (const k of ['labiosup', 'labioinf', 'labiosh', 'labioih']) p(k + '-', .1); s('narizd', .15); s('narizh', -.35); s('narizv', -.2); s('bocah', -.3); s('barbilla', -.15); return w; }
  const G = { chula: { e_media: .42, e_entorna: .16, e_subei: .5, e_enfado: .08 }, seria: { e_entorna: .12, e_enfado: .2 }, feliz: { e_sonrie: .62, e_entorna: .12, e_sube: .25 }, enfadada: { e_enfado: 1, e_entorna: .3, e_triste: .35, e_aprieta: .3 }, sorpresa: { e_abre: .8, e_sube: 1, e_boca: .28 } }[c.gesto];
  for (const k in G) p(k, G[k]);
  return w;
}

/* ---------- cara pintada (coordenadas de la malla en reposo) ---------- */
const CW = 520, CH = 660;
function pintaCara(g, c) {
  const P = c.piel, X = c.extras, S = mezcla(P, -.4), L = mezcla(P, .4), osc = '#2b1a1d', rojo = '#' + new T.Color(P).lerp(new T.Color('#d8344a'), .5).getHexString(), som = c.sombra;
  const x = v => (v + 1.3) * 200, y = v => (8.6 - v) * 200;
  const difu = (a, b, r, col, al, sy = 1, rot = 0) => { g.save(); g.translate(x(a), y(b)); g.rotate(rot); g.scale(1, sy); r *= 200; const q = g.createRadialGradient(0, 0, 0, 0, 0, r); q.addColorStop(0, col); q.addColorStop(.45, col + '99'); q.addColorStop(1, col + '00'); g.globalAlpha = al; g.fillStyle = q; g.fillRect(-r, -r, r * 2, r * 2); g.restore(); };
  g.globalAlpha = 1; g.fillStyle = P; g.fillRect(0, 0, CW, CH);
  difu(0, 7.45, .7, S, .26, .35); difu(0, 6.55, .05, L, .25, 4); difu(0, 6.4, .12, rojo, .3); difu(0, 6.38, .05, L, .3); difu(0, 5.8, .16, rojo, .14, .7); difu(0, 5.95, .13, S, .3, .3); difu(0, 5.83, .12, L, .25, .6); difu(0, 6.25, .05, S, .25, 1.2);
  for (const s of [-1, 1]) {
    difu(s * .56, 6.3, .3, S, .2, .55, s * -.9); difu(s * .42, 6.42, .24, rojo, X.includes('rubor') ? .7 : .34, .62); difu(s * .42, 6.55, .15, L, .22, .45, s * -.4); difu(s * .085, 6.6, .06, S, .2, 2.6); difu(s * .12, 6.86, .08, S, .2, .8); difu(s * .72, 6.55, .16, rojo, .4, 1.2);
    difu(s * .06, 6.325, .035, '#3a1518', .5, .6);
    if (c.acabado === 'pintado') { difu(s * .3, 6.62, .2, L, .3, .45); if (X.includes('pecas')) { g.fillStyle = S; for (let i = 0; i < 14; i++) { g.globalAlpha = .8; g.fillRect(x(s * (.08 + (i * .073) % .38)), y(6.38 + (i * .057) % .16), 4, 4); } g.globalAlpha = 1; } continue; }
    // sombra de ojos
    if (som === 'no') { difu(s * .29, 6.82, .19, S, .4, .5); } else { difu(s * .3, 6.81, .24, som, 1, .52, s * -.12); difu(s * .31, 6.8, .19, som, .9, .5); difu(s * .32, 6.65, .17, som, .7, .32); }
    difu(s * .3, 6.9, .1, L, .3, .3);
    g.strokeStyle = osc; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = som === 'no' ? 6 : 8; g.beginPath(); g.moveTo(x(s * .15), y(6.695)); g.bezierCurveTo(x(s * .2), y(6.79), x(s * .34), y(6.815), x(s * .43), y(6.725)); g.lineTo(x(s * (.462 + .012 * c.inclOjos)), y(6.735 + .016 * c.inclOjos)); g.stroke();
    g.globalAlpha = som === 'no' ? .4 : .65; g.lineWidth = 3; g.beginPath(); g.moveTo(x(s * .43), y(6.72)); g.bezierCurveTo(x(s * .38), y(6.655), x(s * .26), y(6.645), x(s * .17), y(6.68)); g.stroke(); g.globalAlpha = 1;
    // cejas pelo a pelo
    const cj = mezcla(mezcla(c.colorPelo, -.38), 0), gr = 10 * c.cejas; g.fillStyle = cj; g.globalAlpha = .34; g.beginPath(); g.moveTo(x(s * .1), y(6.905)); g.quadraticCurveTo(x(s * .3), y(6.995) - gr * .3, x(s * .5), y(6.915)); g.quadraticCurveTo(x(s * .3), y(6.965) + gr * .55, x(s * .1), y(6.905) + gr); g.fill();
    g.strokeStyle = cj; g.globalAlpha = .62; g.lineWidth = 1.5; for (let i = 0; i < 26; i++) { const t = i / 25, u = .1 + t * .39, h = 6.905 + Math.sin(Math.min(1, t * 1.25) * 1.75) * .058 - t * .02, e = gr * (1 - t * .72); g.beginPath(); g.moveTo(x(s * u), y(h) + e); g.lineTo(x(s * (u + .025 + t * .03)), y(h) + e * .1); g.stroke(); } g.globalAlpha = 1;
    if (X.includes('pecas')) { g.fillStyle = S; for (let i = 0; i < 24; i++) { g.globalAlpha = .65; g.beginPath(); g.arc(x(s * (.06 + (i * .073) % .4)), y(6.36 + (i * .057) % .2), 1.8 + i % 2, 0, 7); g.fill(); } g.globalAlpha = 1; }
  }
  for (const [a, b, q] of [[-.37, 6.18, 2], [.5, 6.33, 1.6], [.12, 5.86, 1.5]]) { g.fillStyle = S; g.globalAlpha = .55; g.beginPath(); g.arc(x(a), y(b), q, 0, 7); g.fill(); } g.globalAlpha = 1;
  if (c.acabado === 'pintado') { if (X.includes('tirita')) { g.save(); g.translate(x(.42), y(6.42)); g.rotate(-.35); g.fillStyle = '#f0c398'; g.fillRect(-26, -9, 52, 18); g.fillStyle = '#d79a68'; g.fillRect(-9, -9, 18, 18); g.restore(); } return; }
  // labios
  const l = c.labios, lo = mezcla(l, -.5); g.fillStyle = '#' + new T.Color(P).lerp(new T.Color(l), .72).getHexString(); g.beginPath(); g.moveTo(x(-.225), y(6.092)); g.quadraticCurveTo(x(-.11), y(6.165), x(-.045), y(6.188)); g.quadraticCurveTo(x(0), y(6.165), x(.045), y(6.188)); g.quadraticCurveTo(x(.11), y(6.165), x(.225), y(6.092)); g.quadraticCurveTo(x(.13), y(5.985), x(0), y(5.985)); g.quadraticCurveTo(x(-.13), y(5.985), x(-.225), y(6.092)); g.fill();
  g.strokeStyle = lo; g.lineWidth = 3; g.globalAlpha = .7; g.beginPath(); g.moveTo(x(-.225), y(6.092)); g.quadraticCurveTo(x(0), y(6.105), x(.225), y(6.092)); g.stroke(); g.globalAlpha = 1;
  difu(0, 6.07, .19, l, .55, .5); difu(0, 6.045, .09, mezcla(l, .6), .35, .3); difu(0, 6.09, .2, lo, .45, .14);
  if (X.includes('lunar')) { g.fillStyle = '#3a1d18'; g.beginPath(); g.arc(x(.29), y(6.2), 3.4, 0, 7); g.fill(); }
  if (X.includes('tirita')) { g.save(); g.translate(x(.42), y(6.45)); g.rotate(-.35); g.fillStyle = '#f0c398'; g.fillRect(-26, -9, 52, 18); g.fillStyle = '#d79a68'; g.fillRect(-9, -9, 18, 18); g.restore(); }
}
// Cara pintada a mano: ojos, cejas y boca son dibujo sobre la piel, como en los juegos de la época
function calca(g, c, parp, boca, EX, EY, MY) {
  const P = c.piel, G = c.gesto, X = c.extras, osc = '#1b1119', cx = 160, S = mezcla(P, -.38), L = mezcla(P, .4);
  const el = (x, y, a, b, col, al = 1) => { g.globalAlpha = al; g.fillStyle = col; g.beginPath(); g.ellipse(x, y, a, b, 0, 0, 7); g.fill(); g.globalAlpha = 1; };
  const difu = (x, y, r, col, al, sy = 1) => { if (col === S || col === L) return; g.save(); g.translate(x, y); g.scale(1, sy); g.globalAlpha = Math.min(1, al + .1); g.fillStyle = col; g.beginPath(); g.arc(0, 0, r * .8, 0, 7); g.fill(); g.restore(); };
  g.clearRect(0, 0, 320, 160);
  // ojos
  const abre = { chula: .5, seria: .6, feliz: .68, enfadada: .52, sorpresa: .98 }[G];
  for (const s of [-1, 1]) {
    const a = 15.5 * c.tamOjos, b = 9.6 * c.tamOjos, ex = cx + s * EX, ey = EY;
    g.save(); g.translate(ex, ey); g.scale(s, 1); g.rotate(-.12 - (c.inclOjos - 1) * .9);
    const som = c.sombra === 'no' ? S : c.sombra; difu(1, -4, a * 1.45, som, c.sombra === 'no' ? .4 : .95, .6); if (c.sombra !== 'no') difu(2, 5, a, som, .55, .4);
    const sup = parp ? b * .5 : -b * 1.75 * abre, inf = b * (G === 'feliz' ? .62 : .95);
    const forma = () => { g.beginPath(); g.moveTo(-a, 2); g.bezierCurveTo(-a * .5, sup, a * .45, sup, a, -.5); g.bezierCurveTo(a * .5, inf, -a * .4, inf, -a, 2); g.closePath(); };
    if (!parp) {
      g.save(); forma(); g.clip(); g.fillStyle = '#f6efea'; g.fillRect(-a, -b * 2, a * 2, b * 4);
      const r = 8.2 * c.tamOjos, iy = -1.2; el(0, iy, r, r, mezcla(c.ojos, -.6)); el(0, iy, r - 1.1, r - 1.1, c.ojos); el(0, iy + r * .42, r * .62, r * .42, mezcla(c.ojos, .45), .75); el(0, iy, r * .42, r * .46, '#0d0810');
      g.globalAlpha = .42; g.fillStyle = '#2a1520'; g.beginPath(); g.moveTo(-a, 2); g.bezierCurveTo(-a * .5, sup + 5, a * .45, sup + 5, a, -.5); g.lineTo(a, -b * 2); g.lineTo(-a, -b * 2); g.fill(); g.globalAlpha = 1;
      el(-r * .36 * s, iy - r * .3, 1.7, 1.7, '#fff'); g.restore();
    }
    g.lineCap = 'round'; g.strokeStyle = osc; g.lineWidth = c.sombra === 'no' ? 3.4 : 4.2; g.beginPath(); g.moveTo(-a, 2); g.bezierCurveTo(-a * .5, sup, a * .45, sup, a, -.5); g.lineTo(a + 5.5, -5); g.stroke();
    g.lineWidth = 1; for (const [x, y, k] of [[.35, .8, 3.4], [.6, .62, 4], [.85, .3, 4.4]]) { g.beginPath(); g.moveTo(a * x, sup * .72 * y); g.lineTo(a * x + k * .7, sup * .72 * y - k * (parp ? -.7 : .9)); g.stroke(); }
    g.globalAlpha = .55; g.beginPath(); g.moveTo(a, -.5); g.bezierCurveTo(a * .5, inf, -a * .4, inf, -a, 2); g.stroke();
    if (!parp) { g.strokeStyle = S; g.beginPath(); g.moveTo(-a * .8, -2.5); g.bezierCurveTo(-a * .4, sup - 4, a * .5, sup - 4, a, -4); g.stroke(); } g.globalAlpha = 1;
    // cejas
    const sube = G === 'sorpresa' ? -5 : G === 'chula' ? (s > 0 ? -4 : 1) : G === 'feliz' ? -3 : 0, inc = G === 'enfadada' ? .04 : G === 'chula' ? (s > 0 ? -.1 : .07) : G === 'seria' ? .02 : .04, gr = 2.7 * c.cejas;
    g.translate(0, -b - 8.5 + sube); g.rotate(inc); if (G === 'enfadada') g.translate(0, 3); g.fillStyle = '#4a3222'; g.globalAlpha = 1; g.beginPath(); g.moveTo(-a - 1, gr * .6); g.quadraticCurveTo(a * .3, -4.2 - gr * .5, a + 5, 1); g.quadraticCurveTo(a * .3, -4 + gr, -a - 1, gr * .6 + gr * .9); g.fill(); g.restore(); g.globalAlpha = 1;
  }
  // boca
  const bw = 14.5 * c.boca, bl = 4.3 * c.grosorLabios, my = MY, l = c.labios, lo = mezcla(l, -.55), ab = [0, 3.5, 8, 6][boca] || (G === 'sorpresa' ? 5 : 0), an = boca === 3 ? .55 : boca === 2 ? .85 : G === 'sorpresa' && !boca ? .6 : 1, W = bw * an;
  const ci = G === 'feliz' ? -3.4 : G === 'chula' ? -.3 : G === 'enfadada' ? 2 : G === 'seria' ? .5 : 0, cd = G === 'chula' ? -3.6 : ci;
  g.fillStyle = l; g.beginPath(); g.moveTo(cx - W, my + ci); g.quadraticCurveTo(cx - W * .45, my - bl * 1.05 - ab / 2, cx - 2.5, my - bl - ab / 2); g.lineTo(cx, my - bl * .7 - ab / 2); g.lineTo(cx + 2.5, my - bl - ab / 2); g.quadraticCurveTo(cx + W * .45, my - bl * 1.05 - ab / 2, cx + W, my + cd); g.quadraticCurveTo(cx, my + bl * 2.9 + ab * 1.3, cx - W, my + ci); g.fill();
  const W2 = W * .88; if (ab) { g.fillStyle = '#4a1020'; g.beginPath(); g.moveTo(cx - W2, my + ci); g.quadraticCurveTo(cx, my - ab, cx + W2, my + cd); g.quadraticCurveTo(cx, my + ab * 1.9, cx - W2, my + ci); g.fill(); g.save(); g.clip(); g.fillStyle = '#fbf4ee'; g.fillRect(cx - W2, my - ab, W2 * 2, ab * .78); g.restore(); }
  else { g.strokeStyle = lo; g.lineWidth = 1.5; g.beginPath(); g.moveTo(cx - W - 1, my + ci - .3); g.quadraticCurveTo(cx - W * .4, my + 1.6, cx, my + .8); g.quadraticCurveTo(cx + W * .4, my + 1.6, cx + W + 1, my + cd - .3); g.stroke(); }
  el(cx - 1, my + bl * .95 + ab * .85, W * .32, .9, mezcla(l, .6), .6); difu(cx, my + bl * 2.2 + ab + 4, 11, S, .45, .35);
}
function ojo(c, r) {
  const t = textura(64, 128, '#e9dcd6', (p, w, h) => {
    p(mezcla('#e9dcd6', -.1), 0, 34, w, 104); const I = 21; p(mezcla(c.ojos, -.45), 0, 0, w, I); p(c.ojos, 0, 0, w, I - 3); for (let x = 0; x < w; x += 2) p(mezcla(c.ojos, azar() > .5 ? .35 : -.3), x, 9 + azar() * 3, 1, 7); p(mezcla(c.ojos, .3), 0, 9, w, 2); p('#120c12', 0, 0, w, 8);
  }, 0); t.flipY = false;
  const g = new T.SphereGeometry(r, 20, 24), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i)); g.rotateX(Math.PI / 2);
  const o = new T.Mesh(g, new T.MeshLambertMaterial({ map: t, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: .2 }));
  const b = new T.Mesh(new T.CircleGeometry(r * .13, 8), new T.MeshBasicMaterial({ color: '#ffffff' })); b.position.set(-r * .2, r * .24, r * .99); const b2 = new T.Mesh(new T.CircleGeometry(r * .07, 6), new T.MeshBasicMaterial({ color: '#dfeaf5', transparent: true, opacity: .7 })); b2.position.set(r * .2, -r * .2, r * .985); o.add(b, b2); return o;
}

/* ---------- poses ---------- */
// mano: desplazamiento desde el hombro (fracción del brazo; x hacia fuera), codo, tipo, dirección de la mano, palma
const CAD = { cadera: 1, polo: [1, .15, -.75], tipo: 'cadera', dir: [-.55, -.6, .5], palma: [-1, .1, -.35] };
const SU = { mano: [.13, -.96, .1], polo: [.35, 0, -1], tipo: 'suelta', dir: [-.04, -1, .12], palma: [-1, 0, -.1] };
export const POSES = {
  tarjeta: [{ mano: [.36, .16, .42], polo: [1, -1, -.2], tipo: 'tarjeta', dir: [-.06, 1, .08], palma: [0, -.05, 1] }, CAD],
  cruzada: [{ pecho: [-.42, -.36, .16], polo: [1, -.9, .1], tipo: 'suelta', dir: [-1, .16, .05], palma: [0, -.1, -1] }, { pecho: [-.36, -.42, .02], polo: [1, -.9, .1], tipo: 'suelta', dir: [-1, .1, .1], palma: [0, -.1, -1] }],
  senalar: [{ mano: [.2, .16, .4], polo: [.8, -1, 0], tipo: 'dedo', dir: [-.04, 1, .1], palma: [0, -.1, 1] }, CAD],
  hombros: [{ mano: [.36, -.38, .42], polo: [.15, -1, -.5], tipo: 'palma', dir: [.72, .12, .6], palma: [-.1, 1, .1] }, { mano: [.36, -.38, .42], polo: [.15, -1, -.5], tipo: 'palma', dir: [.72, .12, .6], palma: [-.1, 1, .1] }],
  caderas: [CAD, CAD],
  normal: [SU, SU],
  presenta: [{ mano: [.2, -.5, .5], polo: [.7, -1, -.3], tipo: 'suelta', dir: [-.35, .55, .75], palma: [-.6, .5, .2] }, { mano: [.52, .02, .42], polo: [.5, -1, -.3], tipo: 'muestra', dir: [.62, .7, .25], palma: [-.35, .45, .8] }],
  niega: [{ mano: [.16, .12, .44], polo: [.8, -1, 0], tipo: 'dedo', dir: [-.04, 1, .1], palma: [0, -.1, 1] }, CAD],
};
// por dedo (pulgar, índice, corazón, anular, meñique): flexión de cada falange y cuánto se junta con el resto
// pulgar: [giro hacia la palma, cierre base, media, punta]
const DEDOS = {
  tarjeta: [[.75, .35, .3, .35], [.6, .7, .3, .9], [.68, .78, .35, .95], [.75, .85, .4, .95], [.8, .9, .4, .9]],
  dedo: [[1.05, .34, .3, .55], [-.12, .02, .04, 1], [1.38, 1.72, .85, 1], [1.45, 1.75, .85, 1.05], [1.45, 1.7, .85, 1.1]],
  suelta: [[.15, .3, .15, .2], [.2, .34, .18, .9], [.3, .44, .24, 1], [.38, .52, .28, 1], [.46, .56, .3, .9]],
  cadera: [[-.2, .05, .1, .1], [.16, .32, .16, .8], [.24, .4, .2, .95], [.32, .46, .22, .95], [.38, .48, .24, .8]],
  palma: [[-.35, .05, .1, .05], [.04, .14, .08, .7], [.12, .2, .1, .9], [.18, .26, .14, .85], [.2, .28, .14, .6]],
  muestra: [[-.25, .15, .15, .1], [-.02, .12, .06, .75], [.14, .24, .12, .95], [.26, .36, .18, .95], [.34, .42, .2, .75]],
  apoya: [[-.55, .05, .05, .0], [-.12, .16, .1, .6], [-.1, .18, .1, .8], [-.08, .2, .1, .7], [-.06, .2, .1, .4]],
  volante: [[.8, .2, .2, .4], [.95, 1.1, .55, .9], [1.0, 1.2, .6, 1], [1.05, 1.25, .6, 1], [1.05, 1.25, .6, 1]],
};
const base3 = (a, b) => { const x = a.clone().normalize(), z = new T.Vector3().crossVectors(x, b).normalize(), y = new T.Vector3().crossVectors(z, x); return new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, z)); };
const lleva = (a, b, a2, b2) => base3(a2, b2).multiply(base3(a, b).invert());
const giroZ = (a) => new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 0, 1), a), giroX = (a) => new T.Quaternion().setFromAxisAngle(new T.Vector3(1, 0, 0), a);

function posar(nombre, J, B, info, t = null) {
  const o1 = t === null ? 0 : Math.sin(t * 1.65), o2 = t === null ? 0 : Math.sin(t * .61 + 1.1), o3 = t === null ? 0 : Math.sin(t * .83 + 2.4);
  const H = D.H, j = n => J[H[n]], P = {}, Q = {}, I = new T.Quaternion();
  const pon = (n, padre, q) => { Q[n] = q.clone(); P[n] = padre ? j(n).clone().sub(j(padre)).applyQuaternion(Q[padre]).add(P[padre]) : j(n).clone(); };
  const F = typeof nombre === 'object' ? nombre : null, eu = a => new T.Quaternion().setFromEuler(new T.Euler(a[0], a[1], a[2], 'YXZ')), LL = j('musloR').y - j('pieR').y;
  if (F) { pon('cuerpo', null, eu(F.c)); P.cuerpo.add(new T.Vector3(...F.p).multiplyScalar(LL)); pon('pecho', 'cuerpo', Q.cuerpo.clone().multiply(eu([F.t[0] - o1 * .012, F.t[1], F.t[2]]))); pon('cuello', 'pecho', Q.pecho.clone().slerp(eu(F.h), .5)); pon('cabeza', 'cuello', eu(F.h)); }
  else {
  pon('cuerpo', null, giroZ(.05 + o2 * .014)); pon('pecho', 'cuerpo', giroZ(-.035 - o2 * .012).multiply(giroX(-.02 - o1 * .012 + o3 * .006))); pon('cuello', 'pecho', giroZ(.015).multiply(giroX(.04))); pon('cabeza', 'cuello', I); }
  const QP = F ? Q.pecho : I;
  (F ? F.brazos ? POSES[F.brazos] : [F.R, F.L] : POSES[nombre]).forEach((o, i) => {
    const s = i ? 1 : -1, z = i ? 'L' : 'R', V = a => new T.Vector3(a[0] * s, a[1], a[2]).applyQuaternion(QP);
    const h0 = j('brazo' + z), c0 = j('ante' + z), m0 = j('mano' + z), U = c0.clone().sub(h0), F = m0.clone().sub(c0), L1 = U.length(), L2 = F.length(), L = L1 + L2;
    const sube = o.mano && o.mano[1] > .3 ? .3 : nombre === 'hombros' ? .12 : 0; pon('clav' + z, 'pecho', QP.clone().multiply(giroZ(s * (sube - .1 + o1 * .016))));
    pon('brazo' + z, 'clav' + z, I); const S = P['brazo' + z];
    const M = o.abs ? new T.Vector3(...o.abs) : o.cadera ? new T.Vector3(s * (info.cadera + .3), info.yCadera, .15) : o.pecho ? new T.Vector3(S.x + s * o.pecho[0] * L, S.y + o.pecho[1] * L, info.pecho + .5 + o.pecho[2] * 2) : S.clone().add(V(o.mano).multiplyScalar(L));
    const d = M.clone().sub(S), n = Math.min(d.length(), L * .985); d.normalize(); const x = (L1 * L1 - L2 * L2 + n * n) / (2 * n), po = V(o.polo); po.addScaledVector(d, -po.dot(d)).normalize();
    const C = S.clone().addScaledVector(d, x).addScaledVector(po, Math.sqrt(Math.max(.001, L1 * L1 - x * x))), W = S.clone().addScaledVector(d, n), U2 = C.clone().sub(S), F2 = W.clone().sub(C);
    Q['brazo' + z] = lleva(U, F, U2, F2); pon('ante' + z, 'brazo' + z, lleva(F, U, F2, U2)); // misma bisagra del codo
    const tip = J[D.huesos.length + (i ? 2 : 3)], dm = tip.clone().sub(m0).normalize(), tr = j('d21' + z).clone().sub(j('d51' + z)), pa = new T.Vector3().crossVectors(dm, tr).multiplyScalar(s).normalize();
    const qm = lleva(dm, pa, V(o.dir), V(o.palma));
    // la mitad del giro de la muñeca se reparte en el antebrazo
    const rel = qm.clone().multiply(Q['ante' + z].clone().invert()), eje = F2.clone().normalize(), pr = rel.x * eje.x + rel.y * eje.y + rel.z * eje.z, tw = new T.Quaternion(eje.x * pr, eje.y * pr, eje.z * pr, rel.w).normalize(); if (tw.w < 0) tw.set(-tw.x, -tw.y, -tw.z, -tw.w);
    pon('ante2' + z, 'ante' + z, new T.Quaternion().slerp(tw, .6).multiply(Q['ante' + z])); pon('mano' + z, 'ante2' + z, qm);
    const ec = new T.Vector3().crossVectors(dm, pa).normalize();
    const trn = tr.clone().normalize(), ejC = new T.Vector3().crossVectors(trn, dm).normalize(), ejO = new T.Vector3().crossVectors(trn, pa).normalize();
    for (let f = 1; f <= 5; f++) { let a = 0, pd = 'mano' + z; const cu = (DEDOS[o.tipo] || DEDOS.suelta)[f - 1], dd = j('d' + f + '3' + z).clone().sub(j('d' + f + '1' + z)); dd.addScaledVector(pa, -dd.dot(pa)).normalize(); const ab = Math.atan2(new T.Vector3().crossVectors(dd, dm).dot(pa), dd.dot(dm));
      for (let k = 1; k <= 3; k++) { const n2 = 'd' + f + k + z, q = qm.clone();
        if (f === 1) { a += cu[k]; q.multiply(new T.Quaternion().setFromAxisAngle(ejO, cu[0] * (k === 1 ? .8 : 1))).multiply(new T.Quaternion().setFromAxisAngle(ejC, a)); }
        else { a += cu[k - 1] + (t === null ? 0 : .025 * Math.sin(t * 1.1 + f * .9)); q.multiply(new T.Quaternion().setFromAxisAngle(ec, a)).multiply(new T.Quaternion().setFromAxisAngle(pa, ab * cu[3])); }
        pon(n2, pd, q); pd = n2; } }
  });
  if (F) for (const [s, z] of [[-1, 'R'], [1, 'L']]) { // piernas por posición del tobillo
    pon('muslo' + z, 'cuerpo', Q.cuerpo); const h = P['muslo' + z], a0 = j('pie' + z), k0 = j('pierna' + z), h0 = j('muslo' + z), f = F['p' + z], U = k0.clone().sub(h0), W = a0.clone().sub(k0), L1 = U.length(), L2 = W.length();
    const v = new T.Vector3(f[0] * LL * s, f[1] * LL, f[2] * LL), A = a0.clone().add(v).lerp(a0.clone().sub(j('cuerpo')).add(v).applyQuaternion(Q.cuerpo).add(P.cuerpo), F.fl || 0);
    const d = A.clone().sub(h), n = Math.min(d.length(), (L1 + L2) * .995); d.normalize(); const x = (L1 * L1 - L2 * L2 + n * n) / (2 * n), po = (F.po ? new T.Vector3(F.po[0] * s, F.po[1], F.po[2]) : new T.Vector3(s * (F.ro ?? .2), 0, 1)).applyQuaternion(Q.cuerpo); po.addScaledVector(d, -po.dot(d)).normalize();
    const C = h.clone().addScaledVector(d, x).addScaledVector(po, Math.sqrt(Math.max(.001, L1 * L1 - x * x))), T2 = h.clone().addScaledVector(d, n), bi = new T.Vector3().crossVectors(po, d), X = new T.Vector3(1, 0, 0);
    Q['muslo' + z] = lleva(U, X, C.clone().sub(h), bi); pon('pierna' + z, 'muslo' + z, lleva(W, X, T2.clone().sub(C), bi)); const g = F['g' + z]; pon('pie' + z, 'pierna' + z, Q['pierna' + z].clone().slerp(new T.Quaternion().setFromEuler(new T.Euler(0, Math.atan2(po.x, po.z) || 0, 0)).multiply(eu([g[0], g[1] * s, g[2] * s])), F.fl ? 1 - F.fl : 1)); }
  else for (const [s, z] of [[-1, 'R'], [1, 'L']]) { const relax = s < 0 ? 1 : 0; pon('muslo' + z, 'cuerpo', giroZ(-s * (.105 - relax * .025)).multiply(giroX(-.05 - relax * .07))); pon('pierna' + z, 'muslo' + z, giroZ(-s * .05).multiply(giroX(.02 + relax * .1))); pon('pie' + z, 'pierna' + z, new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), s * (.02 + relax * .12))); }
  const baja = F ? 0 : Math.max(j('pieR').y - P.pieR.y, j('pieL').y - P.pieL.y);
  for (const n of D.huesos) { const b = B[H[n]]; b.position.copy(P[n]); b.position.y += baja; if (F || t === null || n !== 'cabeza') b.quaternion.copy(Q[n]); }
  B[H.pecho].scale.set(1 + o1 * .004, 1, 1 + o1 * .014);
}

function pelo(hd, c, rad) {
  const lum = k => { const q = new T.Color(k); return .35 + .65 * Math.sqrt(q.r * .3 + q.g * .6 + q.b * .1); }, col = (k, an = 24) => mat(textura(an, 48, k, (p, w, h) => { for (let x = 0; x < w; x++) { const q = azar(); p(mezcla(k, q > .75 ? .09 * lum(k) : q < .45 ? -.08 - q * .4 : 0), x, 0, 1, h); } p(mezcla(k, .3), 0, h * .2, w, 0); for (let x = 0; x < w; x += 2) p(mezcla(k, .12 * lum(k)), x, h * .22 + azar() * 5, 1, 5); }, 8), { emissive: k, emissiveIntensity: .1 });
  const m = col(c.colorPelo), mc = col(c.colorPelo, 140), x = col(c.mechon), v = c.volumen, L = c.largo, E = c.peinado, F = c.flequillo, corto = E === 'corto', rec = ['coleta', 'monos', 'trenzas'].includes(E);
  const R = (a, y, e = .04) => { const t = cl((y - .56) / .245), q = (y > .56 ? Math.max(rad(a, .56) * Math.sqrt(1 - t * t), 0) : rad(a, y)) + e * Math.sqrt(1 - t * t * .98); return [Math.sin(a) * q, y + e * t, Math.cos(a) * q]; };
  const eje = [0, -.03], M = (pts, rs, mt, pl = .3, n = 9) => hd.add(tubo(pts, rs, mt, { n, seg: 6, plano: pl, eje }));
  // casquete
  const e = .03 + .025 * (v - .5);
  const b0 = corto ? .2 : .14;
  hd.add(torno([...serie(b0, .8, 30, y => [y, 1, 1]), [.806, 0, 0]], mc, 40, { tapa: false, def: ([, y], a) => y > .803 ? [0, .806 + e, 0] : R(a, y, e), hueco: (u, w) => { const a = Math.abs(u - .5) * 2 * Math.PI, y = mix(b0, .8, w); return a < 1.5 && y < .615 - Math.max(0, a - .8) * .4; } }));
  // flequillo
  const top = (a, k = 0) => [Math.sin(a) * .1 + k, .835, .03];
  if (F === 'recto') for (let i = 0; i < 27; i++) { const a = -1.16 + i * .0892, q = azar(); M([top(a), R(a, .7, .05 + q * .015), R(a * .99, .58, .058 + q * .012), R(a * 1.02 + (q - .5) * .07, .49 - q * .035 - Math.abs(a) * .03, .045)], [.02, .032, .028, .005], i === 4 || i === 5 ? x : m); }
  if (F === 'lado') for (let i = 0; i < 22; i++) { const s = i < 8 ? -1 : 1, k = (i < 8 ? i / 7 : (i - 8) / 13), q = azar(), a = s < 0 ? -.3 - k * .9 : -.08 + k * 1.15, b = s < 0 ? -1.0 - k * .5 : .8 + k * .55; M([[-.06, .84, .02], R(mix(-.22, a, .6), .72, .05 + q * .015), R(a, .62, .058 + q * .012), R(b + (q - .5) * .08, .47 - k * .1 - q * .03, .045)], [.018, .036, .034, .005], i === 3 || i === 4 || i === 17 ? x : m, .35); }
  if (F === 'cortina') for (const s of [-1, 1]) for (let k = 0; k < 10; k++) { const t = k / 9, q = azar(); M([[s * .01, .845, .03], R(s * (.1 + t * .4), .7, .05 + q * .015), R(s * (.5 + t * .55), .56, .068 + q * .012), R(s * (1.0 + t * .35) + (q - .5) * .06, .42 - t * .14 - q * .03, .05)], [.018, .034, .032, .005], s < 0 && (k === 2 || k === 3) ? x : m, .35); }
  if (F === 'no') for (let i = 0; i < 13; i++) { const a = -1.3 + i * .217; M([R(a, .62 - Math.max(0, Math.abs(a) - .75) * .4, .02), R(a * .9, .74, .035), [Math.sin(a) * .08, .835, -.1]], [.03, .05, .04], i === 3 || i === 9 ? x : m, .35, 6); }
  // mechones junto a la cara
  if (!corto) for (const s of [-1, 1]) { const lf = rec ? .42 * L : .5 * L; M([R(s * 1.2, .66, .03), R(s * 1.3, .45, .055), R(s * 1.22, .22, .06), [s * .24, .2 - lf, .1]], [.03, .045, .04, .006], s < 0 ? x : m); if (F !== 'no') M([R(s * 1.45, .66, .03), R(s * 1.5, .4, .06), [s * .27, .14, .04], [s * .26, .1 - lf * .6, .05]], [.04, .06, .05, .01], m); }
  const goma = liso(c.top2);
  if (E === 'coleta') {
    hd.add(torno([[.74, .075, .075, 0, -.27], [.8, .08, .08, 0, -.29]], goma, 10));
    for (let i = 0; i < 30; i++) { const a = i * 2.4, rr = Math.sqrt((i + .5) / 30), r = .1 * rr * v, d = [Math.cos(a) * r, Math.sin(a) * r], az = azar(), lar = L * (1.2 + az * .22); M([[d[0] * .3, .76, -.26], [d[0] * .8 + .03, .92 + d[1] * .6, -.4 + d[1] * .3], [d[0] * 1.4 + .1, .78 + d[1] * .7, -.54 + d[1] * .5], [d[0] * 1.5 + .15, .74 - lar * .55, -.52 + d[1] * .9], [d[0] * .9 + .12, .78 - lar, -.44 + d[1] * .6]], [.02, .036, .042, .038, .004], i % 10 === 7 ? x : m, .6, 12); }
  } else if (['melena', 'ondas', 'bob'].includes(E)) {
    const on = E === 'ondas', lar = E === 'bob' ? .12 : 1.0 * L, N = 34;
    for (let cap = 0; cap < 2; cap++) for (let i = 0; i < N; i++) {
      const t = i / (N - 1) - .5, a = Math.PI + t * 3.5, az = azar(), ep = (.05 + cap * .032 + az * .018) * v, w = (y, k) => { const q = R(a, Math.max(y, .2), ep + (y < .2 ? .035 * v : 0)); q[1] = y; if (y < .1) q[2] = Math.min(q[2], .06) - (Math.abs(Math.sin(a)) < .75 ? .06 : 0); if (on) { q[0] += Math.sin(k * 6.5 + i * .35) * .035; q[2] += Math.cos(k * 6.5 + i * .35) * .03; } return q; };
      const y1 = .1 - lar + az * .13, pts = [[Math.sin(a) * .05, .845, -.03 + Math.cos(a) * .05], w(.68, 0), w(.42, .5)]; for (let k = 1; k <= 4; k++) pts.push(w(mix(.42, y1, k / 4), .5 + k * .5));
      if (E === 'bob') { const u = pts.at(-1); u[0] *= .82; u[2] = u[2] * .85; }
      M(pts, [.02, .042, .046, .046, .042, .032, .005], cap && (i === 3 || i === 4 || i === 28) ? x : m, .35, 14);
    }
  } else if (E === 'monos') for (const s of [-1, 1]) {
    hd.add(bola(.135 * v, m, s * .19, .86, -.08, 1, .92, 1)); for (let i = 0; i < 5; i++) { const a = i * 1.25; M([[s * .19 + Math.cos(a) * .13 * v, .84, -.08 + Math.sin(a) * .13 * v], [s * .19 + Math.cos(a + 1) * .1 * v, .97, -.08 + Math.sin(a + 1) * .1 * v], [s * .19, .99, -.08]], [.035, .045, .01], i === 1 ? x : m, .5, 5); }
    hd.add(torno([[.74, .075, .075, s * .165, -.08], [.775, .078, .078, s * .17, -.08]], goma, 9));
  } else if (E === 'trenzas') for (const s of [-1, 1]) { const lar = .95 * L, ce = t => [s * (rad(s * 1.7, .25) + .02 + .05 * Math.min(1, t * 3)), .22 - t * lar, -.03 + .16 * Math.min(1, t * 2.2)]; for (let k = 0; k < 3; k++) { const pts = []; for (let i = 0; i <= 44; i++) { const t = i / 44, o = ce(t), f = t * lar * 34 + k * 2.094, am = .036 * v * (1 - t * .35); pts.push([o[0] + Math.sin(f) * am, o[1], o[2] + Math.sin(f * 2) * am * .55]); } hd.add(tubo(pts, [.036 * v, .034 * v, .024 * v], k === 1 ? x : m, { n: 90, seg: 6 })); } const o = ce(1); hd.add(torno([[o[1] - .02, .032, .032, o[0], o[2]], [o[1] + .03, .034, .034, o[0], o[2]]], goma, 8), tubo([[o[0], o[1], o[2]], [o[0], o[1] - .07, o[2]], [o[0], o[1] - .15, o[2]]], [.024, .036, .004], m, { n: 5, seg: 7 })); }
  else for (let i = 0; i < 90; i++) { const a = i * 2.4, f = i / 90, y = .78 - f * .5; if (Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < 1.25 && y < .68) continue; const q = R(a, y, .02), z = R(a + .25, y - .16 * L, .07 * v), md = R(a + .1, y - .03, .085 * v); M([q, md, z], [.032, .036, .004], i % 11 === 4 ? x : m, .4, 5); }
}


export function crear(c) {
  seed = 7;
  const N = D.n, nh = D.huesos.length, pos = D.pos.slice(), w = pesos(c); for (const k in w) suma(pos, k, w[k]);
  { // perfil de la frente: retrocede desde las cejas hacia el pelo
    const f = c.hombre ? 0 : .05 + (1 - c.frenteZ) * .3, pa = x => { x = cl(x); return x * x * (3 - 2 * x); };
    for (let i = 0; i < 13380; i++) { const y = D.pos[i * 3 + 1], z = D.pos[i * 3 + 2]; if (y < 6.74 || z < .45) continue; pos[i * 3 + 2] -= f * pa((y - 6.74) / .3) * pa((z - .45) / .7) * (1 + .35 * cl((y - 7) / .6)); }
  }
  { // caída del glúteo: el peso baja, la parte alta se aplana y la baja se llena
    const f = c.hombre ? 0 : .42 + (c.caidaCulo - 1) * .85, G = (v, q) => Math.exp(-(v * v) / (q * q));
    for (let i = 0; i < 13380; i++) { const x = D.pos[i * 3], y = D.pos[i * 3 + 1], z = D.pos[i * 3 + 2]; if (y > 1.7 || y < -2.4 || z > .25 || Math.abs(x) > 2.1) continue; const b = cl((.25 - z) / .7), l = G(Math.abs(x) - .78, .72);
      pos[i * 3 + 1] -= f * .42 * b * l * G(y + .3, .62); pos[i * 3 + 2] += f * b * l * (.26 * G(y - .5, .42) - .1 * G(y + .62, .34)); }
  }
  for (const [s, z] of c.hombre ? [] : D.busto) { // superficie cuadrática ajustada al contorno: curva continua, sin picos
    const n = new T.Vector3(s * .3, -.05, 1).normalize(), eu = new T.Vector3(0, 1, 0).cross(n).normalize(), ev = new T.Vector3().crossVectors(n, eu), m = new T.Vector3(); for (const [i] of z) m.add(v3(pos, i)); m.divideScalar(z.length);
    const M = Array.from({ length: 6 }, () => new Float64Array(7)), pt = z.map(([i, q]) => { const a = v3(pos, i).sub(m), u = a.dot(eu), v = a.dot(ev); return [i, q, a.dot(n), [1, u, v, u * u, u * v, v * v]]; });
    for (const [, q, h, f] of pt) { const k = q < .24 ? 0 : 1; for (let a = 0; a < 6; a++) { for (let b = 0; b < 6; b++) M[a][b] += k * f[a] * f[b]; M[a][6] += k * f[a] * h; } }
    for (let a = 0; a < 6; a++) { let p = a; for (let b = a + 1; b < 6; b++) if (Math.abs(M[b][a]) > Math.abs(M[p][a])) p = b; [M[a], M[p]] = [M[p], M[a]]; for (let b = 0; b < 6; b++) if (b !== a) { const k = M[b][a] / M[a][a]; for (let e = a; e < 7; e++) M[b][e] -= k * M[a][e]; } }
    for (const [i, q, h, f] of pt) { let y = 0; for (let a = 0; a < 6; a++) y += M[a][6] / M[a][a] * f[a]; let k = cl((.76 - q) / .4); k = k * k * (3 - 2 * k); const e = (y - h) * k; pos[i * 3] += n.x * e; pos[i * 3 + 1] += n.y * e; pos[i * 3 + 2] += n.z * e; }
  }
  const J = []; for (let i = N; i < pos.length / 3; i++) J.push(v3(pos, i));
  const raiz = new T.Group(), g0 = new T.Group(); raiz.add(g0); const suelo = J.at(-1).y; g0.scale.setScalar(K); g0.position.y = (-suelo + (c.calzado === 'merceditas' ? .46 : 0)) * K;
  const huesos = D.huesos.map((h, i) => { const b = new T.Bone(); b.name = h; b.position.copy(J[i]); g0.add(b); return b; });
  const esq = new T.Skeleton(huesos, J.slice(0, nh).map(q => new T.Matrix4().makeTranslation(-q.x, -q.y, -q.z)));
  huesos[D.H.cabeza].scale.setScalar(c.tamCabeza * 1.06);
  // normales
  const nor = new Float32Array(N * 3), tr = D.cuerpo; { const a = new T.Vector3(), b = new T.Vector3(), e = new T.Vector3(); for (let f = 0; f < tr.length; f += 3) { a.fromArray(pos, tr[f] * 3); b.fromArray(pos, tr[f + 1] * 3).sub(a); e.fromArray(pos, tr[f + 2] * 3).sub(a); b.cross(e); for (let k = 0; k < 3; k++) { const v = tr[f + k] * 3; nor[v] += b.x; nor[v + 1] += b.y; nor[v + 2] += b.z; } } for (let i = 0; i < N; i++) { const l = Math.hypot(nor[i * 3], nor[i * 3 + 1], nor[i * 3 + 2]) || 1; for (let k = 0; k < 3; k++) nor[i * 3 + k] /= l; } }
  const X = c.extras, A = c.top1, Bc = c.top2, T0 = c.top, BJ = c.bajo, tapas = [], dentro = new Set(), bota = c.calzado === 'botas', merce = c.calzado === 'merceditas';
  const une = (m) => { m.frustumCulled = false; m.bind(esq, new T.Matrix4()); g0.add(m); return m; };

  /* piel, pestañas, dientes: comparten vértices */
  const AP = new T.Float32BufferAttribute(pos.slice(0, N * 3), 3), AN = new T.Float32BufferAttribute(nor, 3), AI = new T.Uint8BufferAttribute(D.wi, 4), AW = new T.Uint8BufferAttribute(D.wv, 4, true), uv = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) { uv[i * 2] = cl((D.pos[i * 3] + 1.3) / 2.6, .004, .996); uv[i * 2 + 1] = cl((D.pos[i * 3 + 1] - 5.3) / 3.3, .004, .996); }
  const AU = new T.Float32BufferAttribute(uv, 2), ARe = new T.BufferAttribute(D.pos.slice(0, N * 3), 3), ABr = new T.BufferAttribute(D.br, 2), AAo = new T.BufferAttribute(D.ao.slice(), 1, true), geo = (ix) => { const g = new T.BufferGeometry(); g.setAttribute('position', AP); g.setAttribute('normal', AN); g.setAttribute('uv', AU); g.setAttribute('aRe', ARe); g.setAttribute('aBr', ABr); g.setAttribute('aAo', AAo); g.setAttribute('skinIndex', AI); g.setAttribute('skinWeight', AW); g.setIndex(ix); return g; };

  /* prendas: se cortan sobre el cuerpo ya deformado, se suavizan y se separan de la piel */
  const eje = (s, y) => { const h = J[D.H['muslo' + s]], k = J[D.H['pierna' + s]], a = J[D.H['pie' + s]]; return y > k.y ? h.clone().lerp(k, cl((h.y - y) / (h.y - k.y))) : k.clone().lerp(a, (k.y - y) / (k.y - a.y)); };
  const prenda = (n, mats, { sep = .05, suave = 0, redondo = 0, forma, limite, ribete, ancho, margen = .1 } = {}) => {
    const esFalda = n === 'falda' || n === 'larga2', q = D.prendas[n], m = q.i.length, p = new Float32Array(m * 3), no = new Float32Array(m * 3), re = new Float32Array(m * 3);
    for (let v = 0; v < m; v++) for (let k = 0; k < 3; k++) { const a = q.i[v] * 3 + k, b = q.j[v] * 3 + k, t = q.t[v]; p[v * 3 + k] = mix(pos[a], pos[b], t); no[v * 3 + k] = mix(nor[a], nor[b], t); re[v * 3 + k] = mix(D.pos[a], D.pos[b], t); }
    const lap = (arr, it, f = .5) => { let a = arr; for (let r = 0; r < it; r++) { const o = a.slice(); for (let v = 0; v < m; v++) { const ve = q.vec[v]; if (!ve.length) continue; for (let k = 0; k < 3; k++) { let s = 0; for (const u of ve) s += o[u * 3 + k]; a[v * 3 + k] = mix(o[v * 3 + k], s / ve.length, f); } } } return a; };
    // el suavizado solo mueve en la dirección de la piel, para que cortes y dibujos no se tuerzan
    const pule = it => { const o = p.slice(); lap(p, it); for (let v = 0; v < m; v++) { const l = Math.hypot(no[v * 3], no[v * 3 + 1], no[v * 3 + 2]) || 1; let d = 0; for (let k = 0; k < 3; k++) d += (p[v * 3 + k] - o[v * 3 + k]) * no[v * 3 + k] / l; for (let k = 0; k < 3; k++) p[v * 3 + k] = o[v * 3 + k] + no[v * 3 + k] / l * d; } };
    const fino = p.slice(); if (!esFalda) { lap(no, 6 + redondo / 2); pule(7 + redondo); } else { no.fill(0); }
    if (esFalda) { for (let f = 0; f < q.tri.length; f += 3) { const a = v3(p, q.tri[f]), b = v3(p, q.tri[f + 1]).sub(a), e = v3(p, q.tri[f + 2]).sub(a); b.cross(e); for (let k = 0; k < 3; k++) { const v = q.tri[f + k] * 3; no[v] += b.x; no[v + 1] += b.y; no[v + 2] += b.z; } } }
    if (suave) { lap(no, 8); pule(suave); }
    for (let v = 0; v < m; v++) { const l = Math.hypot(no[v * 3], no[v * 3 + 1], no[v * 3 + 2]) || 1; let d = 0; for (let k = 0; k < 3; k++) { no[v * 3 + k] /= l; d += (fino[v * 3 + k] - p[v * 3 + k]) * no[v * 3 + k]; } const e = Math.max(0, d) + (typeof sep === 'function' ? sep(re[v * 3], re[v * 3 + 1], re[v * 3 + 2]) : sep); for (let k = 0; k < 3; k++) p[v * 3 + k] += no[v * 3 + k] * e; }
    if (forma) for (let v = 0; v < m; v++) { const o = forma([p[v * 3], p[v * 3 + 1], p[v * 3 + 2]], [re[v * 3], re[v * 3 + 1], re[v * 3 + 2]]); for (let k = 0; k < 3; k++) p[v * 3 + k] = o[k]; }
    if (forma) lap(p, 1, .4);
    const nn = new Float32Array(m * 3), a = new T.Vector3(), b = new T.Vector3(), e = new T.Vector3(); for (let f = 0; f < q.tri.length; f += 3) { a.fromArray(p, q.tri[f] * 3); b.fromArray(p, q.tri[f + 1] * 3).sub(a); e.fromArray(p, q.tri[f + 2] * 3).sub(a); b.cross(e); for (let k = 0; k < 3; k++) { const v = q.tri[f + k] * 3; nn[v] += b.x; nn[v + 1] += b.y; nn[v + 2] += b.z; } }
    const R = q.r.length, gp = new Float32Array(R * 3), gn = new Float32Array(R * 3), gr = new Float32Array(R * 3), gb = new Float32Array(R * 2), gao = new Uint8Array(R).fill(255), gu = new Float32Array(R * 2), gu2 = new Float32Array(R * 2), gi = new Uint8Array(R * 4), gw = new Uint8Array(R * 4);
    for (let o = 0; o < R; o++) { const v = q.r[o], vv = q.i[v], l = Math.hypot(nn[v * 3], nn[v * 3 + 1], nn[v * 3 + 2]) || 1; for (let k = 0; k < 3; k++) { gp[o * 3 + k] = p[v * 3 + k]; gn[o * 3 + k] = nn[v * 3 + k] / l; gr[o * 3 + k] = re[v * 3 + k]; } for (let k = 0; k < 2; k++) { gb[o * 2 + k] = D.br[vv * 2 + k]; gu[o * 2 + k] = q.uv[o * 2 + k] / 16000; gu2[o * 2 + k] = q.uvb[o * 2 + k] / 16000; } for (let k = 0; k < 4; k++) { gi[o * 4 + k] = D.wi[vv * 4 + k]; gw[o * 4 + k] = D.wv[vv * 4 + k]; } }
    const g = new T.BufferGeometry(), at = (n2, a2, k, nz) => g.setAttribute(n2, new T.BufferAttribute(a2, k, nz)); at('position', gp, 3); at('normal', gn, 3); at('uv', gu, 2); at('aUvB', gu2, 2); at('aRe', gr, 3); at('aBr', gb, 2); at('aAo', gao, 1, true); at('skinIndex', gi, 4); at('skinWeight', gw, 4, true); g.setIndex([...q.a]);
    for (const mt of mats) { mt.map.wrapS = T.RepeatWrapping; mt.map.needsUpdate = true; }
    const tz = n === 'calcetin' || n === 'mallas' ? [[CORTE[bota ? 'bota' : merce ? 'merce' : 'zapa'], .05]] : [];
    corte(mats[0], { campo: CORTE[n], mapB: mats[1]?.map, limite: esFalda ? 'false' : limite || 'br.x>.5', ribete, ancho, tapa: tz });
    if (n !== 'cinturon') tapas.push([CORTE[{ falda: 'bajofalda', larga2: 'bajolarga' }[n] || n], margen]); if (!esFalda) for (const v of q.den) dentro.add(v);
    const ms = new T.SkinnedMesh(g, mats[0]); ms.userData.extra = mats[1]?.map; une(ms); return p;
  };

  /* abajo */
  const b = c.bajo1, tb = (n = 14) => tela(b, 64, 128, (p, w, h, g) => {
    if (BJ === 'chandal') for (const x of [15, 47]) { p(Bc, x, 0, 3, h); p(mezcla(Bc, .5), x + 1, 0, 1, h); }
    else if (BJ !== 'mallas') { g.globalAlpha = .16; g.fillStyle = mezcla(b, .6); for (const y of [30, 66]) { const q = g.createRadialGradient(32, y, 0, 32, y, 20); q.addColorStop(0, mezcla(b, .6)); q.addColorStop(1, mezcla(b, .6) + '00'); g.fillStyle = q; g.globalAlpha = .12 + .34 * new T.Color(b).getHSL({}).l; g.fillRect(8, y - 24, 48, 48); } g.globalAlpha = 1; for (const x of [16, 48]) p(mezcla(b, -.4), x, 0, 1, h); p(mezcla(b, -.45), 0, h - 3, w, 1); }
  }, n), tc = () => tela(b, 128, 48, (p, w, h) => { if (BJ === 'mallas') return; if (BJ === 'chandal') { p(Bc, 0, 0, w, 6); return; } const q = mezcla(b, -.42); p(q, 64, 6, 1, h); p(q, 46, 10, 9, 1); p(q, 74, 10, 9, 1); for (const x of [6, 100]) { p(q, x, 20, 20, 1); p(q, x, 20, 1, 18); p(q, x + 20, 20, 1, 18); } }, 8);
  const pierna = (fn) => (p, r) => { if (r[1] > -.6) return p; const s = p[0] < 0 ? 'R' : 'L', e = eje(s, p[1]), dx = p[0] - e.x, dz = p[2] - e.z, l = Math.hypot(dx, dz) || 1, y = r[1], n = fn(l, y, Math.atan2(dx, dz)); const m = mix(l, n, cl((-.6 - y) / .9)); return [e.x + dx / l * m, p[1], e.z + dz / l * m]; };
  const FO = {
    ancho: pierna((l, y) => { const t = cl((-2.7 - y) / 4.8); return Math.max(l, .3) + t ** 1.35 * .78 * c.campana; }),
    cargo: pierna((l, y, a) => Math.max(l + .06, .78 + .05 * Math.sin(y * 3.4 + a))),
    chandal: pierna((l, y, a) => y < -7.1 ? .44 : Math.max(l + .08, mix(.8, .5, cl((-1.5 - y) / 5.5)) + .045 * Math.sin(y * 4 + a))),
  };
  if (BJ === 'corto') prenda('short', [tc(), tb(10)], { limite: 'r.y<-.35', suave: 14, margen: .3, sep: (x, y) => .06 + cl((-.5 - y) / 1.6) * .14 });
  else if (BJ === 'mallas') prenda('mallas', [tc(), tb(5)], { limite: 'r.y<-.35', suave: 3, sep: .025, margen: .3 });
  else if (BJ === 'falda') { const u = new Set(); prenda('falda', [mat(textura(160, 64, b, (p, w, h) => { for (let x = 0; x < w; x += 8) { p(mezcla(b, -.32), x, 7, 3, h); p(mezcla(b, .12), x + 3, 7, 2, h); } p(mezcla(b, -.3), 0, 6, w, 1); p(Bc, 0, h - 6, w, 2); }))], { suave: 6, sep: .05, forma: (p, r) => { const t = cl((.9 - r[1]) / 3), a = Math.atan2(p[0], p[2]), f = 1 + t * .16 + .035 * t * Math.sin(a * 18); return [p[0] * f, p[1], p[2] * f]; } }); }
  else if (BJ === 'larga') prenda('larga2', [mat(textura(160, 128, b, (p, w, h) => { for (let x = 0; x < w; x += 10) { p(mezcla(b, -.24), x + azar() * 4, 10, 2, h); p(mezcla(b, .035), x + 5 + azar() * 3, 14, 2, h); } p(mezcla(b, -.3), 0, 5, w, 1); }))], { suave: 8, sep: .05, forma: (p, r) => { const t = cl((.4 - r[1]) / 5.8), a = Math.atan2(p[0], p[2]), f = 1 + t * .1 + .05 * t * Math.sin(a * 11); return [p[0] * f, p[1], p[2] * f]; } });
  else if (BJ === 'baggy') prenda('baggy', [tc(), tb(26)], { limite: 'r.y<-.35', suave: 18, sep: .09, margen: .3, forma: pierna((l, y, a) => Math.max(l + .1, .9 + .16 * cl((-3 - y) / 4) + .06 * Math.sin(y * 3.1 + a * 2))) });
  else prenda('pantalon', [tc(), tb()], { limite: 'r.y<-.35', suave: BJ === 'ancho' ? 8 : 16, sep: BJ === 'ancho' ? .045 : .07, forma: FO[BJ] });
  if (!bota && !merce && (BJ === 'corto' || BJ === 'falda')) prenda('calcetin', [mat(textura(16, 48, '#f4f0e6', p => { p(Bc, 0, 3, 16, 3); p(Bc, 0, 9, 16, 2); }))], { sep: .04, margen: .05 });
  const cinto = ['ancho', 'cargo', 'corto'].includes(BJ) && ['chaqueta', 'cenida', 'corto'].includes(T0); if (cinto) prenda('cinturon', [liso('#1c1720')], { suave: 10, sep: .1 });

  /* arriba */
  const ab = mezcla(A, -.3), tm = (raya) => tela(A, 48, 96, (p, w, h) => { if (raya) { p('#f3eee2', 20, 0, 9, h); p(Bc, 21, 0, 7, h); } if (raya || T0 === 'sudadera') p(raya ? Bc : ab, 0, h - 10, w, 10); }, 12);
  const puno = (x, y, z, a) => a; let zP = null;
  // separación de la piel: más holgada en el tronco y recogida en puños y bajo
  const holg = (t, br, ho) => (x, y) => { const ax = Math.abs(x); if (ax > 1.75 && y < 4.2) { const k = cl((ax - 1.75) / 2.3); return k > .93 ? .06 : br * (1 - .25 * k); } return y < .75 ? ho : t; };
  if (T0 === 'chaqueta') {
    prenda('interior', [tela(c.camiseta, 96, 48, null, 8), liso(c.camiseta)], { sep: .035, suave: 2 });
    zP = prenda('chaqueta', [tela(A, 160, 80, (p, w, h) => { p(Bc, 0, 10, w, 20); p('#f3eee2', 0, 30, w, 2); p(ab, 0, h - 8, w, 8); for (let x = 0; x < w; x += 2) p(mezcla(A, -.45), x, h - 8, 1, 8); p('#f3eee2', 100, 36, 10, 6); p(Bc, 101, 37, 8, 4); p(ab, 48, 54, 13, 1); p(ab, 100, 54, 13, 1); }, 22), tm(1)], { suave: 22, margen: .3, sep: holg(.17, .12, .1) });
  } else if (T0 === 'sudadera') zP = prenda('larga', [tela(A, 128, 80, (p, w, h) => { p(ab, 0, h - 8, w, 8); p(ab, 48, 48, 32, 22); p(mezcla(A, -.45), 48, 48, 32, 1); p(Bc, 54, 24, 20, 12); p(A, 57, 27, 14, 1); p(A, 57, 30, 9, 1); p(A, 57, 33, 12, 1); }, 20), tm(0)], { suave: 26, margen: .25, sep: holg(.18, .13, .1) });
  else if (T0 === 'cenida') zP = prenda('cenida', [tela(A, 128, 64, null, 8), tela(A, 32, 64, null, 6)], { suave: 2, redondo: 16, sep: .035, ribete: Bc, ancho: .045, margen: .3 });
  else if (T0 === 'tirantes') zP = prenda('tirantes', [tela(A, 128, 72, null, 16), liso(A)], { suave: 3, redondo: 16, sep: .04, ribete: mezcla(A, -.25), ancho: .03, margen: .3 });
  else if (T0 === 'corto') zP = prenda('corto', [tela(A, 128, 48, null, 6), liso(A)], { suave: 2, redondo: 16, sep: .04, ribete: Bc, ancho: .05, margen: .3 });
  else { const arb = T0 === 'arbitra', cu = arb ? '#1d1b2a' : Bc; zP = prenda('camiseta', [tela(A, 128, 80, (p, w, h) => {
      if (arb) { p(cu, 72, 24, 10, 10); p('#ff3346', 75, 27, 5, 5); p(cu, 46, 26, 9, 1); } else { for (let x = 8; x < w; x += 16) p(Bc, x, 0, 8, h); p(A, 54, 24, 20, 22); const n = '#f6f1e4'; p(n, 58, 27, 2, 15); p(n, 56, 28, 2, 2); p(n, 64, 27, 7, 2); p(n, 64, 40, 7, 2); p(n, 64, 27, 2, 15); p(n, 69, 27, 2, 15); }
      p(cu, 0, h - 2, w, 2); }, 18), tela(A, 48, 32, (p, w, h) => p(cu, 0, h - 4, w, 4), 6)], { suave: 16, ribete: cu, ancho: .09, margen: .3, sep: (x, y) => .1 + (Math.abs(x) > 1.8 ? .1 : 0) }); }

  /* piel visible */
  for (const v of new Set([...D.dientes, ...D.lengua])) { AP.array[v * 3] *= .8; AP.array[v * 3 + 2] -= .07; }
  tapas.push([CORTE[bota ? 'bota' : merce ? 'merce' : 'zapa'], .05]); for (const v of dentro) for (let k = 0; k < 3; k++) AP.array[v * 3 + k] -= nor[v * 3 + k] * .07;
  const gde = document.createElement('canvas'); gde.width = CW; gde.height = CH; pintaCara(gde.getContext('2d'), c);
  const tx = textura(156, 198, c.piel, (p, W, H, g) => { g.imageSmoothingQuality = 'high'; g.drawImage(gde, 0, 0, W, H); }, 7), piel = mat(tx, { emissive: '#ffffff', emissiveMap: tx, emissiveIntensity: c.acabado === 'pintado' ? .3 : .17 }); corte(piel, { tapa: tapas, unas: c.unas === 'no' ? null : c.unas }); const oscuro = new T.MeshLambertMaterial({ color: '#2a1a1c', side: T.DoubleSide });
  une(new T.SkinnedMesh(geo([...tr]), piel)); const pin = c.acabado === 'pintado'; if (!pin) une(new T.SkinnedMesh(geo([...D.pestanas].filter((_, i, l) => { const f = i - i % 3; return (D.pos[l[f] * 3 + 1] + D.pos[l[f + 1] * 3 + 1] + D.pos[l[f + 2] * 3 + 1]) / 3 > 6.715; })), oscuro)); if (!pin) une(new T.SkinnedMesh(geo([...D.dientes.slice(0, 288)]), new T.MeshLambertMaterial({ color: '#f5eee6', side: T.DoubleSide }))); if (!pin) une(new T.SkinnedMesh(geo([...D.lengua]), new T.MeshLambertMaterial({ color: '#b0485a', side: T.DoubleSide })));
  const en = (n, o, p) => { const h = huesos[D.H[n]]; o.position.copy(p).sub(J[D.H[n]]); h.add(o); return o; };
  { let a = 9, z = -9; for (const v of D.ojoL) { a = Math.min(a, pos[v * 3 + 1]); z = Math.max(z, pos[v * 3 + 1]); } const r = (z - a) / 2; if (!pin) for (const k of [0, 1]) { const o = ojo(c, r * 1.0); en('cabeza', o, J[nh + k]); } }

  if (X.includes('guantes')) { const ix = []; for (let f = 0; f < tr.length; f += 3) if (D.br[tr[f] * 2] > .5 && D.br[tr[f] * 2 + 1] > 1.86) ix.push(tr[f], tr[f + 1], tr[f + 2]); const g = geo(ix), q = AP.array.slice(); for (let i = 0; i < N * 3; i++) q[i] += nor[i] * .11; g.setAttribute('position', new T.BufferAttribute(q, 3)); const m = liso('#f6f1e4'), m2 = liso('#ff5c39'); m.side = T.DoubleSide; une(new T.SkinnedMesh(g, m)); for (const z of 'RL') { const a = J[D.H['ante2' + z]], b2 = J[D.H['mano' + z]]; const o = caja(.95, .62, .95, m2); o.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), b2.clone().sub(a).normalize()); en('ante2' + z, o, b2.clone().lerp(a, .25)); } }
  let calcas = null; if (pin) {
    const X0 = -.72, X1 = .72, Y0 = 5.75, Y1 = 7.2, nx = 40, ny = 40, ve = []; for (let i = 0; i < 13380; i++) if (D.pos[i * 3 + 2] > .75 && D.pos[i * 3 + 1] > 5.6 && D.pos[i * 3 + 1] < 7.4 && Math.abs(D.pos[i * 3]) < .85 && D.br[i * 2] > -1 && nor[i * 3 + 2] > .1) ve.push(i);
    let my = 0, mn = 0; for (const i of ve) if (Math.abs(D.pos[i * 3]) < .1 && Math.abs(D.pos[i * 3 + 1] - 6.09) < .05) { my += pos[i * 3 + 1]; mn++; } my /= mn || 1;
    // relieve suavizado bajo el dibujo: sin cuencas ni labios, con la nariz intacta
    const ce = new Map(), cv2 = (a, b) => a * 100 + b, B1 = .1; for (const i of ve) { const k = cv2(Math.floor(pos[i * 3] / B1) + 20, Math.floor(pos[i * 3 + 1] / B1)); (ce.get(k) || ce.set(k, []).get(k)).push(i); }
    const cerca = (x, y, n) => { const o = [], a0 = Math.floor(x / B1) + 20, b0 = Math.floor(y / B1); for (let a = -n; a <= n; a++) for (let b = -n; b <= n; b++) { const q = ce.get(cv2(a0 + a, b0 + b)); if (q) for (const i of q) o.push(i); } return o; };
    const zs = (x, y) => { let z = 0, w0 = 0; for (const i of cerca(x, y, 3)) { const q = (pos[i * 3] - x) ** 2 + (pos[i * 3 + 1] - y) ** 2; if (q > .09) continue; const k = Math.exp(-q / .012) + 1e-8; z += pos[i * 3 + 2] * k; w0 += k; } return w0 ? z / w0 : NaN; };
    const ox = J[nh].x, oy = J[nh].y, liso2 = (x, y) => { const ax = Math.abs(x), e = Math.exp(-(((ax - ox) / .27) ** 4) - ((y - oy - .03) / .24) ** 4), b = Math.exp(-((x / .34) ** 4) - ((y - my) / .15) ** 4); return cl(e * (1 - Math.exp(-((ax / .12) ** 4))) * .9 + b * .12); };
    const mov = []; for (const i of ve) { const x = pos[i * 3], y = pos[i * 3 + 1], k = liso2(x, y); if (k > .02) mov.push([i, mix(pos[i * 3 + 2], zs(x, y) - (Math.abs(y - oy) < .3 ? 1.9 * Math.max(0, Math.abs(x) - ox + .06) ** 2 : 0) + (Math.abs(y - oy) < .3 ? .05 * Math.exp(-(((Math.abs(x) - ox) / .16) ** 2) - ((y - oy) / .14) ** 2) : 0), k)]); } const nue = pos.slice(); for (const [i, z] of mov) { AP.array[i * 3 + 2] += z - pos[i * 3 + 2]; nue[i * 3 + 2] = z; }
    { const den = new Set(ve); for (let i = 0; i < 13380; i++) { if (den.has(i) || D.pos[i * 3 + 2] < .5 || D.wi[i * 4] !== D.H.cabeza) continue; const x = pos[i * 3], y = pos[i * 3 + 1], ax = Math.abs(x); if (Math.hypot((ax - ox) / .3, (y - oy) / .24) < 1 || (ax < .36 && Math.abs(y - my) < .2 && D.br[i * 2] < -1)) { const z = zs(x, y) - .2; if (AP.array[i * 3 + 2] > z) AP.array[i * 3 + 2] = z; } } }
    // sin sombra de cuenca: luz y normales de una superficie lisa alrededor de los ojos (evita ojeras)
    { const h = .05; for (const i of ve) { const x = pos[i * 3], y = pos[i * 3 + 1], ax = Math.abs(x), k = cl(1.5 * Math.exp(-(((ax - ox) / .36) ** 4) - ((y - oy + .05) / .34) ** 4)) * (1 - Math.exp(-((ax / .1) ** 4))); if (k < .03) continue;
      AAo.array[i] = mix(AAo.array[i], 255, k); const n = new T.Vector3(zs(x - h, y) - zs(x + h, y), zs(x, y - h) - zs(x, y + h), 2 * h).normalize(); n.y = Math.max(-.05, n.y * .5); for (let e = 0; e < 3; e++) AN.array[i * 3 + e] = mix(AN.array[i * 3 + e], n.getComponent(e), k); } }
    const dy = J[nh].y - 6.72, gp = [], gu = [], gi = []; for (let b = 0; b <= ny; b++) for (let a = 0; a <= nx; a++) { const x = mix(X0, X1, a / nx), y = mix(Y0, Y1, b / ny) + dy; let z = 0, w0 = 0; for (const i of cerca(x, y, 2)) { const q = (pos[i * 3] - x) ** 2 + (pos[i * 3 + 1] - y) ** 2; if (q > .05) continue; const k = Math.exp(-q / .0012) + 1e-9; z += nue[i * 3 + 2] * k; w0 += k; } gp.push(x, y, w0 ? z / w0 + .045 : NaN); gu.push(a / nx, b / ny); }
    for (let i = 2; i < gp.length; i += 3) if (!(gp[i] === gp[i])) gp[i] = .5; for (let b = 0; b < ny; b++) for (let a = 0; a < nx; a++) { const i = b * (nx + 1) + a; gi.push(i, i + 1, i + nx + 2, i, i + nx + 2, i + nx + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(gp, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(gu, 2)); g.setIndex(gi); g.computeVertexNormals();
    // dibujo a 91 px por decímetro y reducido con bordes duros
    const k = 91, ex = J[nh].x * k * mix(1, c.sepOjos, .3), cen = 81, base = J[nh].y, A = document.createElement('canvas'); A.width = 320 * 3; A.height = 160 * 3; const ga = A.getContext('2d'); ga.scale(3, 3); const tw = 118, th = Math.round(tw * (Y1 - Y0) / (X1 - X0));
    const hoja = (pa, bo) => { calca(ga, c, pa, bo, ex, cen, cen + (base - my) * k); const o = document.createElement('canvas'); o.width = tw; o.height = th; const q = o.getContext('2d', { willReadFrequently: true }); q.imageSmoothingQuality = 'high'; const sx = (160 + X0 * k) * 3, sy = (cen - (Y1 + dy - base) * k) * 3; q.drawImage(A, sx, sy, (X1 - X0) * k * 3, (Y1 - Y0) * k * 3, 0, 0, tw, th); const d = q.getImageData(0, 0, tw, th); for (let i = 0; i < d.data.length; i += 4) { d.data[i + 3] = d.data[i + 3] > 110 ? 255 : 0; for (let e = 0; e < 3; e++) d.data[i + e] = Math.round(d.data[i + e] / 17) * 17; } q.putImageData(d, 0, 0); const t = new T.CanvasTexture(o); t.magFilter = t.minFilter = T.LinearFilter; t.generateMipmaps = false; t.colorSpace = T.SRGBColorSpace; return t; };
    calcas = {}; const mt = new T.MeshLambertMaterial({ alphaTest: .5, transparent: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -300, emissive: '#ffffff', emissiveIntensity: .32 }), ob = new T.Mesh(g, mt); ob.userData.sinSombra = 1; en('cabeza', ob, new T.Vector3());
    calcas.pon = (pa, bo) => { const n2 = pa + '|' + bo; const t = calcas[n2] ||= hoja(pa, bo); mt.map = mt.emissiveMap = t; mt.needsUpdate = true; }; calcas.pon(false, 0);
  }
  /* medidas para accesorios */
  let ch = 9, cr = -9, zm = -9; for (let i = 0; i < N; i++) if (D.wi[i * 4] === D.H.cabeza && i < 13380) { const y0 = D.pos[i * 3 + 1], y = pos[i * 3 + 1]; if (y0 > 5.66 && D.pos[i * 3 + 2] > .9) ch = Math.min(ch, y); cr = Math.max(cr, y); }
  const s0 = (cr - ch) / .8, zc = J[D.H.cabeza].z + .02, NA = 36, NY = 21, tab = new Float32Array(NA * NY).fill(-1);
  for (let i = 0; i < 13380; i++) { const x0 = D.pos[i * 3], y0 = D.pos[i * 3 + 1]; if (y0 < 5.5 || Math.abs(x0) > .72) continue; const x = pos[i * 3] / s0, y = (pos[i * 3 + 1] - ch) / s0, z = (pos[i * 3 + 2] - zc) / s0, r = Math.hypot(x, z), a = Math.round(Math.atan2(x, z) / 6.2832 * NA + NA) % NA, k = Math.round(y / .04); if (k < 0 || k >= NY) continue; tab[k * NA + a] = Math.max(tab[k * NA + a], r); }
  for (let v = 0; v < 8; v++) { const o = tab.slice(); for (let k = 0; k < NY; k++) for (let a = 0; a < NA; a++) if (o[k * NA + a] < 0) { let s = 0, n = 0; for (const [dk, da] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) { const kk = k + dk; if (kk < 0 || kk >= NY) continue; const q = o[kk * NA + (a + da + NA) % NA]; if (q >= 0) { s += q; n++; } } if (n) tab[k * NA + a] = s / n; } }
  for (let v = 0; v < 2; v++) { const o = tab.slice(); for (let k = 0; k < NY; k++) for (let a = 0; a < NA; a++) tab[k * NA + a] = (o[k * NA + a] * 2 + o[k * NA + (a + 1) % NA] + o[k * NA + (a + NA - 1) % NA]) / 4; }
  const rad = (a, y) => { const f = (a / 6.283185 + 4) * NA % NA, g = cl(y / .04, 0, NY - 1.001), i = Math.floor(f), k = Math.floor(g), q = (kk, ii) => tab[kk * NA + ii % NA]; return mix(mix(q(k, i), q(k, i + 1), f - i), mix(q(k + 1, i), q(k + 1, i + 1), f - i), g - k); };
  const hd = new T.Group(); hd.scale.setScalar(s0); en('cabeza', hd, new T.Vector3(0, ch, zc)); pelo(hd, c, rad);

  /* complementos de cabeza (0 = barbilla, 0.8 = coronilla) */
  const met = liso('#e8c25a'), neg = liso('#1d1922'), aro = (r, t, m, x, y, z, ry) => { const o = new T.Mesh(new T.TorusGeometry(r, t, 6, 16), m); o.position.set(x, y, z); o.rotation.y = ry; hd.add(o); }, yo = (J[nh].y - ch) / s0, xo = J[nh].x / s0, zf = rad(0, yo);
  if (X.includes('pendientes')) for (const s of [-1, 1]) aro(.05, .008, met, s * (rad(s * 1.55, .3) + .035), yo - .235, .0, .9);
  if (X.includes('gafas')) { for (const s of [-1, 1]) { aro(.078, .009, neg, s * (xo + .005), yo - .01, zf + .015, s * .2); hd.add(hilo([s * (xo + .075), yo, zf - .01], [s * (rad(1.5, yo) + .02), yo, .0], .008, neg)); } hd.add(hilo([-xo + .07, yo, zf + .03], [xo - .07, yo, zf + .03], .008, neg)); }
  if (X.includes('gorra')) { hd.add(torno([...serie(.6, .79, 7, y => [y, 1, 1]), [.8, 0, 0]], liso(Bc), 28, { tapa: false, def: ([, y], a) => y > .795 ? [0, .875, 0] : [Math.sin(a) * (rad(a, y) + .07), y + .07 * cl((y - .55) / .25), Math.cos(a) * (rad(a, y) + .07)] })); const v = torno([[0, .19, .25, 0, .27], [.018, .18, .24, 0, .27]], liso(A), 18, { def: ([x, y, z]) => [x, y - x * x * 1.2, z] }); v.position.y = .615; v.rotation.x = .16; hd.add(v, caja(.12, .08, .02, liso('#f3eee2'), 0, .72, rad(0, .7) + .075, -.35)); }
  if (X.includes('auriculares')) { const R1 = rad(1.57, .4) + .05, o = new T.Mesh(new T.TorusGeometry(R1, .024, 6, 20, Math.PI), neg); o.position.set(0, .4, 0); o.scale.y = (.8 + .07 - .4) / R1; hd.add(o); for (const s of [-1, 1]) { const q = torno([[0, .085, .1], [.05, .095, .11], [.085, .07, .085]], neg, 14), w2 = torno([[0, .05, .05], [.015, .045, .045]], liso(Bc, { emissive: Bc, emissiveIntensity: .7 }), 12); q.rotation.z = w2.rotation.z = -s * Math.PI / 2; q.position.set(s * (R1 - .04), .38, 0); w2.position.set(s * (R1 + .045), .38, 0); hd.add(q, w2); } }

  /* cuello, silbato, bolsillos, calzado */
  const frente = (x, y) => { let z = -9; const a = zP; for (let i = 0; i < a.length; i += 3) if (Math.abs(a[i] - x) < .28 && Math.abs(a[i + 1] - y) < .28) z = Math.max(z, a[i + 2]); if (T0 === 'chaqueta' || z < -5) for (let i = 0; i < 13380; i++) if (Math.abs(pos[i * 3] - x) < .22 && Math.abs(pos[i * 3 + 1] - y) < .22) z = Math.max(z, pos[i * 3 + 2] + .06); return z; };
  const CU = J[D.H.cuello], tor = (o) => { o.scale.setScalar(1); return en('pecho', o, new T.Vector3()); };
  const anillo = (y, e, inc) => { let rx = 0, z0 = 9, z1 = -9; for (let i = 0; i < 13380; i++) if (Math.abs(pos[i * 3 + 1] - y - inc * (pos[i * 3 + 2] - .1)) < .1 && Math.abs(pos[i * 3]) < 1.1 && D.pos[i * 3 + 1] > 4.6) { rx = Math.max(rx, Math.abs(pos[i * 3])); z0 = Math.min(z0, pos[i * 3 + 2]); z1 = Math.max(z1, pos[i * 3 + 2]); } return [y, rx + e, (z1 - z0) / 2 + e, 0, (z0 + z1) / 2]; }, incl = (k) => ({ def: ([x, y, z]) => [x, y + k * (z - .1), z], tapa: false });
  const nk = CU.y;
  if (T0 === 'chaqueta') tor(torno([[nk - .42, 1.02, .82, 0, .02], [nk - .1, .76, .72, 0, .1], [nk + .2, .68, .68, 0, .14]], liso(Bc), 28, { ...incl(-.42), hueco: q => Math.abs(q - .5) < .1 }));
  if (T0 === 'sudadera') { tor(torno([[nk - .5, 1.05, .8, 0, 0], [nk - .15, 1.0, .95, 0, -.18], [nk + .22, .86, .86, 0, -.2], [nk + .34, .66, .68, 0, -.08]], liso(ab), 26, incl(-.42))); for (const s of [-1, 1]) tor(tubo([[s * .22, nk - .5, frente(.22, nk - .8) - .05], [s * .25, nk - 1, frente(.25, nk - 1) + .04], [s * .27, nk - 1.6, frente(.27, nk - 1.6) + .05]], [.035, .035, .035], liso(Bc), { n: 6, seg: 5 })); }
  if (X.includes('gargantilla')) { const a = anillo(nk + .22, .03, -.35), q = anillo(nk + .34, .03, -.35); q[0] = nk + .34; tor(torno([a, q], neg, 22, incl(-.35))); tor(bola(.05, met, 0, a[0] - .35 * (a[4] + a[2] - .1), a[4] + a[2] + .03)); }
  if (X.includes('silbato')) { const co = liso('#ff4d5a'), si = liso('#eef1f8'), yb = nk - 2.0; for (const s of [-1, 1]) { const pts = [[s * .5, nk - .12, .35]]; for (let i = 1; i <= 5; i++) { const t = i / 5, y = mix(nk - .5, yb, t), x = s * mix(.4, .0, t * t); pts.push([x, y, frente(x, y) + .06]); } tor(tubo(pts, [.03, .03, .03], co, { n: 14, seg: 5 })); } const z = frente(0, yb) + .12; tor(caja(.32, .16, .16, si, -.05, yb - .1, z)); tor(bola(.13, si, .09, yb - .14, z)); }
  if (X.includes('colgante')) { // cadena fina con estrella
    const pl = liso('#e6e9f2', { emissive: '#e6e9f2', emissiveIntensity: .25 }), yb = nk - 1.25; for (const s of [-1, 1]) { const pts = [[s * .52, nk - .1, .3]]; for (let i = 1; i <= 5; i++) { const t = i / 5, y = mix(nk - .42, yb, t), x = s * mix(.42, 0, t * t); pts.push([x, y, frente(x, y) + .04]); } tor(tubo(pts, [.018, .018, .018], pl, { n: 14, seg: 4 })); }
    const z = frente(0, yb) + .08, f = new T.Shape(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5, q = i % 2 ? .06 : .14; f[i ? 'lineTo' : 'moveTo'](Math.sin(a) * q, Math.cos(a) * q); }
    const g2 = q => { const o = new T.Mesh(new T.ExtrudeGeometry(q, { depth: .03, bevelEnabled: false, curveSegments: 8 }), pl); return o; }; en('pecho', g2(f), new T.Vector3(0, yb - .13, z));
  }
  if (cinto) { let z = -9; for (let i = 0; i < 13380; i++) if (Math.abs(pos[i * 3]) < .2 && Math.abs(D.pos[i * 3 + 1] - 1.16) < .15) z = Math.max(z, pos[i * 3 + 2]); en('cuerpo', caja(.3, .24, .06, liso('#dfe3ec')), new T.Vector3(0, 1.16, z + .14)); }
  if (BJ === 'cargo') for (const [s, z] of [[-1, 'R'], [1, 'L']]) { const e = eje(z, -2.6); en('muslo' + z, caja(.16, 1.0, .72, liso(mezcla(b, -.12))), new T.Vector3(e.x + s * .84, -2.6, e.z)); en('muslo' + z, caja(.2, .3, .78, liso(mezcla(b, -.3))), new T.Vector3(e.x + s * .84, -2.15, e.z)); }
  for (const [s, z] of [[-1, 'R'], [1, 'L']]) {
    if (merce) { // plataforma, puntera y correa sobre el pie real
      const o = new T.Group(), zs = liso(c.zapa1), zq = liso(mezcla(c.zapa1, -.3)), an2 = ([x, y, q]) => [x * (1 + .22 * cl((q - .1) / .3) * (1 - cl((q - .3) / .3))), y, q], me = liso('#dfe3ec');
      o.add(torno([[-.13, .1, .32, 0, .13], [-.02, .105, .33, 0, .13], [.01, .102, .325, 0, .13]], zq, 18, { def: an2 }), torno([[.0, .106, .33, 0, .13], [.06, .106, .325, 0, .13], [.115, .098, .3, 0, .115], [.15, .092, .27, 0, .1]], zs, 20, { tapa: false, def: an2, hueco: (u, v) => v > .62 && Math.abs(u - .5) < .3 && false }), torno([[.09, .1, .12, 0, .32], [.14, .085, .105, 0, .315], [.165, .04, .05, 0, .31]], zs, 14, { def: an2 }), torno([[.235, .082, .1, 0, -.045], [.275, .08, .098, 0, -.045]], zs, 16, { tapa: false }), caja(.012, .05, .04, me, s * .085, .255, -.03));
      const p = J[D.H['pie' + z]], t = J[nh + (s > 0 ? 4 : 5)], h = new T.Group(); o.scale.setScalar(1.1 / K); o.rotation.y = Math.atan2(t.x - p.x, t.z - p.z) * .8; h.add(o); en('pie' + z, h, new T.Vector3(p.x, suelo, p.z + .1)); continue;
    }
    const o = new T.Group(), zs = liso(c.zapa1), zq = liso(c.zapa2), h0 = bota ? .13 : .07, g = bota ? 1.08 : 1;
    o.add(torno([[0, .1 * g, .33 * g, 0, .13], [h0 * .6, .115 * g, .345 * g, 0, .13], [h0, .11 * g, .335 * g, 0, .13]], zq, 18, { def: ([x, y, q]) => [x * (1 + .25 * cl((q - .1) / .3) * (1 - cl((q - .3) / .3))), y, q] }), torno([[h0, .102 * g, .315 * g, 0, .13], [h0 + .07, .104 * g, .295 * g, 0, .11], [h0 + .13, .096, .23, 0, .06], [h0 + .19, .088, .16, 0, .0], [h0 + .27, .084, .115, 0, -.04], [bota ? .7 : .34, bota ? .115 : .088, bota ? .125 : .11, 0, -.05]], zs, 18, { def: ([x, y, q]) => [x * (1 + .22 * cl((q - .1) / .3) * (1 - cl((q - .3) / .3))), y, q] }));
    for (let i = 0; i < 4; i++) o.add(caja(.1, .013, .022, zq, 0, h0 + .115 + i * .035, .27 - i * .05, .7)); if (!bota) o.add(caja(.214, .03, .13, zq, 0, h0 + .07, .06));
    const p = J[D.H['pie' + z]], t = J[nh + (s > 0 ? 4 : 5)], h = new T.Group(); o.scale.setScalar(1.1 / K); o.rotation.y = Math.atan2(t.x - p.x, t.z - p.z) * .8; h.add(o); en('pie' + z, h, new T.Vector3(p.x, suelo, p.z + .1));
  }
  /* pose y tarjeta */
  let xh = 0, yh = 0; for (let i = 0; i < 13380; i++) if (Math.abs(D.pos[i * 3 + 1] - 1.0) < .15 && Math.abs(D.pos[i * 3]) < 1.8) { if (pos[i * 3] > xh) { xh = pos[i * 3]; yh = pos[i * 3 + 1]; } } let zp = 0; for (let i = 0; i < 13380; i++) if (D.pos[i * 3 + 1] > 2.2 && D.pos[i * 3 + 1] < 3.4 && Math.abs(D.pos[i * 3]) < 1.2) zp = Math.max(zp, pos[i * 3 + 2]);
  let actual = c.pose; const fl = { chaqueta: .3, sudadera: .3 }[T0] || .05, info = { cadera: xh + fl, yCadera: yh + .15, pecho: zp + fl }, vivo = t => posar(actual, J, huesos, info, t), pose = n => { actual = n; posar(n, J, huesos, info); tarjeta.visible = n === 'tarjeta'; };
  const tarjeta = caja(1.05, 1.5, .05, mat(textura(30, 42, '#ff2f45', p => { p('#ff7a86', 0, 0, 30, 1); p('#c0152b', 0, 41, 30, 1); for (let q = 0; q < 14; q++) { p('#fff', 7 + q, 14 + q, 3, 3); p('#fff', 20 - q, 14 + q, 3, 3); } }, 4), { emissive: '#ff2f45', emissiveIntensity: .4 }));
  pose(c.pose);
  { const h = huesos[D.H.manoR]; h.updateMatrix(); const q = h.quaternion.clone().invert(); tarjeta.quaternion.copy(q); tarjeta.position.copy(new T.Vector3(.05, 1.62, .26).applyQuaternion(q)); h.add(tarjeta); }

  raiz.scale.setScalar(c.altura); raiz.traverse(o => { if (o.isMesh) { o.receiveShadow = true; o.castShadow = !o.userData.sinSombra; } });
  /* gestos en vivo: solo se tocan los vértices de la cara */
  const fijo = AP.array.slice(), viva = {}; const cara = (parp, boca) => { if (calcas) return calcas.pon(!!parp, boca);
    const a = AP.array; for (const k in viva) { const m = D.morfos[k][0]; for (const i of m) if (i < N) { a[i * 3] = fijo[i * 3]; a[i * 3 + 1] = fijo[i * 3 + 1]; a[i * 3 + 2] = fijo[i * 3 + 2]; } delete viva[k]; }
    const pon = (k, v) => { viva[k] = 1; const m = D.morfos[k], q = v / D.S; for (let i = 0; i < m[0].length; i++) { const n = m[0][i]; if (n >= N) continue; for (let e = 0; e < 3; e++) a[n * 3 + e] += m[1][i * 3 + e] * q; } };
    if (parp) pon('e_cierra', cl(1 - (w.e_entorna || 0) * .5)); if (boca && w.e_media) pon('e_media', -w.e_media * .85); if (boca === 1) pon('e_boca', .22); if (boca === 2) pon('e_boca', .5); if (boca === 3) { pon('e_boca', .3); pon('e_o', .6); } AP.needsUpdate = true;
  };
  return { grupo: raiz, cabeza: huesos[D.H.cabeza], alto: (ch - suelo) * K * c.altura, cara, pose, vivo, libre: (p, t = 0) => posar(p, J, huesos, info, t), LL: (J[D.H.musloR].y - J[D.H.pieR].y) * K * c.altura };
}

export function escenario(tipo, luz) {
  seed = 11;
  const s = new T.Scene(), cielo = { estadio: ['#141a3c', '#6a3a6e'], cuarto: ['#2b2148', '#3a2c5e'], calle: ['#101a33', '#8a4260'] }[tipo];
  s.background = textura(8, 64, cielo[0], (p, w, h) => { for (let y = 0; y < h; y++) p('#' + new T.Color(cielo[0]).lerp(new T.Color(cielo[1]), Math.floor(y / h * 9) / 8).getHexString(), 0, y, w, 1); }, 0);
  const brillo = c => new T.MeshBasicMaterial({ color: c });
  const suelo = (t) => { const o = new T.Mesh(new T.PlaneGeometry(40, 40), mat(t)); o.rotation.x = -Math.PI / 2; s.add(o); };
  if (tipo === 'estadio') {
    suelo(textura(128, 128, '#1f6b4a', p => { for (let i = 0; i < 8; i += 2) p('#26794f', 0, i * 16, 128, 16); for (let i = 0; i < 500; i++) p(azar() > .5 ? '#1a5d40' : '#2f8a5b', azar() * 128, azar() * 128, 1, 2); }));
    const bl = liso('#dfe9dc'); s.add(caja(40, .02, .14, bl, 0, .01, -2.4), caja(.14, .02, 8, bl, -3, .01, -6));
    s.add(caja(36, 5, .3, mat(textura(160, 40, '#1b2038', p => { const c = ['#ffd23c', '#ff5c49', '#36e0c8', '#c9d0ea', '#6b739b', '#39415e']; for (let y = 2; y < 38; y += 4) for (let x = 0; x < 160; x += 3) if (azar() > .25) p(c[azar() * 6 | 0], x + (y % 8 ? 1 : 0), y, 2, 2); })), 0, 3.2, -13, -.35));
    s.add(caja(36, .9, .2, mat(textura(160, 8, '#11152a', p => { for (let i = 0; i < 10; i++) p(luz, i * 16 + 3, 3, 10, 2); })), 0, .45, -10.5), caja(36, .5, 2, liso('#2b3154'), 0, 6.6, -13));
    for (const x of [-4.6, 4.6]) { s.add(caja(.2, 9, .2, liso('#4b5480'), x, 4.5, -14)); for (let i = 0; i < 6; i++) s.add(caja(.48, .42, .1, brillo('#fff6cf'), x - .55 + (i % 3) * .55, 8.1 + (i > 2) * .5, -13.8)); }
  } else if (tipo === 'cuarto') {
    suelo(textura(64, 64, '#4a3350', (p) => { for (let y = 0; y < 64; y += 4) { p('#3a2742', 0, y, 64, 1); p('#3a2742', azar() * 64, y, 1, 4); } }));
    s.add(caja(20, 9, .2, mat(textura(64, 32, '#4b3a78', p => { for (let x = 0; x < 64; x += 8) p('#43336c', x, 0, 4, 32); })), 0, 4.5, -4));
    s.add(caja(3.4, .16, 1.2, liso('#8a5a48'), 2.2, 1.7, -3.1), caja(.16, 1.7, 1, liso('#6b4236'), .7, .85, -3.1), caja(.16, 1.7, 1, liso('#6b4236'), 3.7, .85, -3.1));
    s.add(caja(1.7, 1.05, .1, liso('#17142a'), 2.1, 2.55, -3.3), new T.Mesh(new T.PlaneGeometry(1.54, .9), new T.MeshBasicMaterial({ map: textura(48, 28, '#1f8f86', (p) => { p('#7fe3ff', 0, 0, 48, 13); p('#fff', 6, 3, 9, 3); p('#2fa35c', 0, 17, 48, 11); p('#ffd23c', 34, 10, 5, 7); p('#ff4d5a', 14, 11, 5, 6); }, 0) })).translateX(2.1).translateY(2.55).translateZ(-3.24));
    s.add(caja(2.6, .1, .5, liso('#8a5a48'), -2.1, 3.5, -3.7)); ['#ff5c49', '#36e0c8', '#ffd23c', '#f4f0e6', '#ff8fb0', '#5f8bff'].forEach((c, i) => s.add(caja(.2, .5 + (i % 3) * .1, .3, liso(c), -3.1 + i * .27, 3.8 + (i % 3) * .05, -3.7)));
    s.add(caja(1.3, 1.7, .05, mat(textura(26, 34, '#f4f0e6', p => { p(luz, 2, 2, 22, 30); p('#fff', 9, 9, 8, 8); p('#241c38', 11, 11, 4, 4); p('#241c38', 5, 24, 16, 2); p('#241c38', 8, 28, 10, 2); })), -2.2, 2.1, -3.85), caja(20, .08, .08, brillo(luz), 0, 5.2, -3.85));
  } else {
    suelo(textura(64, 64, '#30304a', p => { for (let i = 0; i < 260; i++) p(azar() > .5 ? '#29293f' : '#393957', azar() * 64, azar() * 64, 2, 1); }));
    for (let i = 0; i < 11; i++) { const h = 4 + azar() * 6; s.add(caja(2.2, h, 2, mat(textura(22, 48, ['#26284a', '#322a50', '#1f2544'][i % 3], p => { for (let y = 2; y < 46; y += 5) for (let x = 2; x < 20; x += 5) if (azar() > .45) p(azar() > .3 ? '#ffd98a' : '#8fc7ff', x, y, 3, 3); })), -11 + i * 2.25, h / 2, -11 - (i % 2) * 2)); }
    s.add(caja(9, 3, .4, liso('#4a3a5c'), 0, 1.5, -6), caja(2.8, 1.5, .1, brillo('#ffdf9e'), -2, 1.4, -5.75), caja(3.2, .5, .15, brillo(luz), -2, 2.6, -5.7), caja(1.1, 2, .7, liso('#e34b5f'), 2.4, 1, -5.3), caja(.8, 1.2, .1, brillo('#bff3ff'), 2.4, 1.3, -4.93), caja(40, .16, .5, liso('#8f8aa8'), 0, .08, -4.2));
  }
  const so = new T.Mesh(new T.CircleGeometry(1, 12), new T.MeshBasicMaterial({ color: '#0c1420', transparent: true, opacity: .28 })); so.rotation.x = -Math.PI / 2; so.position.y = .03; s.add(so);
  // principal cálida con sombra, relleno suave y contraluz de color
  s.add(new T.HemisphereLight('#d6dcff', '#6a5f6a', 1.45));
  const k = new T.DirectionalLight('#fff0da', 2.6); k.position.set(-3, 7, 7.5); k.castShadow = true; k.shadow.mapSize.set(1024, 1024); Object.assign(k.shadow.camera, { left: -3.2, right: 3.2, top: 4.2, bottom: -4, near: 1, far: 24 }); k.shadow.bias = -.0005; k.shadow.normalBias = .035; k.shadow.radius = 3; k.target.position.set(0, 2.6, 0); s.add(k, k.target);
  const f = new T.DirectionalLight('#cfd8ff', .55); f.position.set(5, 3, 6); s.add(f);
  const r = new T.DirectionalLight(luz, 2.6); r.position.set(4.5, 5, -5); s.add(r);
  s.traverse(o => { if (o.isMesh && o.geometry.type === 'PlaneGeometry') o.receiveShadow = true; });
  return s;
}
export function limpiar(o) { o.traverse(q => { if (q.userData.fijo) return; q.geometry?.dispose(); for (const m of [q.material].flat()) if (m) { m.map?.dispose(); m.dispose(); } }); }
