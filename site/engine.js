/* Fibre engine after the "Ambrel" design: one fixed stage, scroll plays a story in strands of light.
   scroll -> story units s (0..18, smoothed) -> story time tau -> monotone keyframe tracks. */
(() => {
const film = document.getElementById('film'), stage = document.getElementById('stage'), canvas = document.getElementById('gl'), dash = document.getElementById('dash');
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* monotone cubic (Fritsch-Carlson), flat at both ends */
function track(pts) {
  const n = pts.length, x = pts.map(p => p[0]), y = pts.map(p => p[1]), d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / (x[i + 1] - x[i]));
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (!d[i]) { m[i] = m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
    if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; }
  }
  return v => {
    if (v <= x[0]) return y[0];
    if (v >= x[n - 1]) return y[n - 1];
    let i = 0; while (v > x[i + 1]) i++;
    const h = x[i + 1] - x[i], t = (v - x[i]) / h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * y[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * y[i + 1] + (t3 - t2) * h * m[i + 1];
  };
}
const T = {
  // hero curtain
  zoom: track([[3.2, 1], [3.6, 1.12], [4.0, 1.5], [4.6, 1.75], [5.4, 1.8], [7, 1.35], [8.4, 1]]),
  hLen: track([[3.2, 1]]), hWave: track([[3.2, .07], [4.4, .2], [7, .2], [8.4, .09]]),
  hOy: track([[3.2, 0], [4.6, -.45], [7, -.45], [8.6, -.2]]),
  hSpread: track([[7, 1], [8.4, .42]]), hA: track([[7, 1], [8.4, .55], [9.8, .4], [11.4, 0]]),
  hWall: track([[3.2, -.06], [4.6, -.02], [7, .12], [9, .2]]), beads: track([[3.2, .55], [3.6, 1], [7.2, 1], [8.3, 0]]),
  // brush
  bReveal: track([[4.15, 0], [4.6, .3], [4.85, .45], [5.2, .68], [5.9, 1]]), bX: track([[5, .25], [7, .25], [8.2, .7], [9.6, 1.25]]),
  bY: track([[7, 0], [8.2, .35], [9.6, .7]]), bDroop: track([[7, 1.5], [7.6, .8], [8.2, .2], [9.2, .08]]), bSpread: track([[7, 1.0], [8.2, 1.7], [9.2, 2.1]]),
  bA: track([[4.1, 0], [4.4, 1], [10.6, 1], [11.8, 0]]), bSoft: track([[4.2, 3], [7, 3], [8.2, 1]]),
  w2: track([[8.5, -3], [9.05, -.2], [9.8, .05], [11.5, .5]]), w2b: track([[8.55, 0], [9, 1], [10.4, 1], [11.2, 0]]),
  // bundle: horn -> hourglass -> tube -> flies past
  uReveal: track([[9, 0], [9.6, .45], [10.4, 1]]), uA: track([[8.9, 0], [9.3, 1], [18.2, 1], [18.7, 0]]),
  roll: track([[10.4, 0], [12, -.35], [12.8, -.7], [13.4, -1.8], [14, -3.1], [14.5, -3.14159]]),
  glass: track([[13.2, 0], [14, 1]]), twist: track([[13.4, .6], [15.2, 2.75]]), ring: track([[9, .34], [11, .4], [13.4, .56], [14.5, .46], [15.7, .46], [16.4, .035]]),
  uX: track([[9, .35], [12, .15], [13.5, 0], [16, 0], [18.4, -.5]]), uY: track([[12.5, -.05], [14, .34], [15.7, .34], [16.4, 0]]),
  tube: track([[16, 0], [16.6, 1]]), tScale: track([[16, .7], [16.6, .9], [17.2, 1.1], [17.8, 1.45], [18.4, 2.3]]),
  blur: track([[12.6, 1], [13.35, 5], [14.2, 1]]),
  // iris and dashboard
  iA: track([[18.4, 0], [18.8, 1], [21.5, 1], [22.6, .45]]), iIn: track([[18.6, .03], [19.2, .09], [19.6, .2], [20.2, .42]]),
  iOut: track([[18.6, .08], [19.2, .34], [19.6, .75], [20.2, 1.55]]), iY: track([[19, 0], [20.2, .35]]),
  dIn: track([[19.3, 0], [20.2, .45], [21.4, .85], [22.3, 1]]), bokeh: track([[3.3, 1], [4.6, 0]])
};
const toTau = (() => { const S = [0, 2.5, 3, 10.5, 11.1, 18], V = [3.2, 5.7, 7, 14.5, 15.7, 22.6];
  return s => { if (s >= 18) return 22.6; let i = 0; while (s > S[i + 1]) i++; return V[i] + (V[i + 1] - V[i]) * (s - S[i]) / (S[i + 1] - S[i]); }; })();

/* captions: in from, in to, out from, out to; headings scramble in */
const caps = [...document.querySelectorAll('.cap')].map(el => ({ el, w: el.dataset.w.split(',').map(Number), t0: null,
  lines: [...el.querySelectorAll('.sc')].map(n => ({ n, text: n.textContent })) }));
const AZ = 'abcdefghijklmnopqrstuvwxyz';
function scramble(c, now) {
  if (c.t0 === null) c.t0 = now;
  let busy = false;
  c.lines.forEach((l, li) => {
    const done = reduced ? l.text.length : Math.floor((now - c.t0 - li * 270) / 28);
    if (l.done >= l.text.length && done >= l.text.length) return;
    l.done = done;
    l.n.innerHTML = [...l.text].map((ch, i) => i < done || ch === ' ' ? ch : `<span style="opacity:${i < done + 8 ? .45 : 0}">${AZ[Math.random() * 26 | 0]}</span>`).join('');
    busy = true;
  });
  return busy;
}

/* ---------- WebGL2 ---------- */
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, premultipliedAlpha: false });
const HDR = gl && gl.getExtension('EXT_color_buffer_float');
const COMMON = `#version 300 es
precision highp float;
uniform float uTime,uAsp,uPx,uZoom; uniform vec2 uFocusAt;
float h(float n){return fract(sin(n*91.3458)*47453.5453);}
vec2 toClip(vec2 p){p=uFocusAt+(p-uFocusAt)*uZoom;return vec2(p.x/uAsp,p.y);}`;
/* world: y in [-1,1], x in [-asp,asp]. A fan grows leftwards from uO, strand length is revealed, never scaled. */
const FAN = `
uniform vec2 uO; uniform float uLen,uSpread,uDroop,uStem,uReveal,uWave,uWall,uSoft;
vec2 fanAt(float t,vec4 a,vec4 b){
  float layer=a.x<.55?(floor(a.y*7.)/6.-.5)+(a.z-.5)*.06:(a.y<.5?-.5*pow(1.-a.y*2.,.6):.5*pow(a.y*2.-1.,.6));
  float target=layer*uSpread, L=uLen*(.7+.5*b.x), s=0., d=t*uReveal*L, ds=d/16.; vec2 p=uO;
  for(int i=0;i<16;i++){
    s+=ds; float q=max(s-uStem,0.)/(.35+.5*b.y);
    float bend=mix(1.-exp(-q),1.-exp(-q*q),b.z);
    float th=target*bend + sin(s*(1.6+2.*b.w)+a.w*6.283-uTime*(.5+a.z)*1.4)*uWave*smoothstep(0.,.35*L,s) + uDroop*max(s-uStem,0.)*(.25+.75*b.x)*.62;
    th=min(th,1.62);
    p+=ds*vec2(-cos(th),-sin(th));
  }
  return p;
}`;
const STRAND_V = body => COMMON + `
out float vX,vA,vT; out vec3 vC;` + body + `
uniform float uWidth,uA,uBlur,uRows;
void main(){
  float id=float(gl_InstanceID);
  vec4 a=vec4(h(id+.1),h(id*1.7+.3),h(id*2.3+.7),h(id*3.1+.9)), b=vec4(h(id*4.3+.2),h(id*5.9+.4),h(id*6.7+.6),h(id*7.9+.8));
  float t=float(gl_VertexID/2)/uRows, side=float(gl_VertexID%2)*2.-1.;
  vec3 P=at(t,a,b,id);
  vec3 Q=at(clamp(t+(t<.99?.01:-.01),0.,1.),a,b,id);
  vec2 p0=toClip(P.xy), p1=toClip(Q.xy), d=(p1-p0)*vec2(uAsp,1.)*(t<.99?1.:-1.);
  vec2 n=length(d)>1e-6?normalize(vec2(-d.y,d.x)):vec2(0.,1.);
  float base=uWidth*(.55+.9*a.w), soft=abs(P.z)*uBlur*5.+(a.x>.965?9.:0.), w=base+soft;
  gl_Position=vec4(p0+n*side*w*uPx/vec2(uAsp,1.),0.,1.);
  vX=side; vT=t; vA=uA*(.22+.5*b.w)*base/w;
  vC=mix(mix(vec3(.91,.74,.39),vec3(.65,.43,.21),smoothstep(.35,1.,t)),vec3(.97,.90,.77),step(.82,b.y));
  vC*=vC;
  extra(P.xy,t,id);
}`;
const STRAND_F = `#version 300 es
precision highp float; in float vX,vA,vT; in vec3 vC; out vec4 o;
void main(){float g=exp(-vX*vX*2.4)*.75+exp(-vX*vX*14.)*.6; o=vec4(vC*g*vA*smoothstep(1.,.94,vT),1.);}`;
const fanV = STRAND_V(FAN + `
vec3 at(float t,vec4 a,vec4 b,float id){vec2 p=fanAt(t,a,b); return vec3(p,(a.z-.5)*t*.5+(uSoft-1.)*.25);}
void extra(vec2 p,float t,float id){float edge=uWall+(h(id*9.1)-.5)*.07*uAsp; vA*=mix(.16,1.,smoothstep(edge-.04,edge+.04,p.x));}
`);
const beadV = COMMON + FAN + `
uniform float uA,uDpr; out float vA; out vec3 vC;
void main(){
  float id=float(gl_VertexID), sid=floor(h(id*1.31)*300.);
  vec4 a=vec4(h(sid+.1),h(sid*1.7+.3),h(sid*2.3+.7),h(sid*3.1+.9)), b=vec4(h(sid*4.3+.2),h(sid*5.9+.4),h(sid*6.7+.6),h(sid*7.9+.8));
  float want=uWall+(h(sid*9.1)-.5)*.07*uAsp-.012+(h(id*3.3)-.5)*.03;
  vec2 prev=uO, p=uO; bool hit=false;
  for(int i=1;i<=20;i++){ p=fanAt(float(i)/20.,a,b); if(p.x<=want){p=mix(prev,p,clamp((prev.x-want)/max(prev.x-p.x,1e-4),0.,1.)); hit=true; break;} prev=p; }
  float r=h(id*7.7), big=step(.93,h(id*5.1));
  if(!hit){p=fanAt(h(id*2.9),a,b);}
  gl_Position=vec4(toClip(p),0.,1.);
  gl_PointSize=min(110.,(3.+r*r*10.)*uZoom*(big>.5?5.:1.))*uDpr;
  vA=uA*(.7+1.2*h(id*4.1))*(big>.5?.1:.8)*(.75+.25*sin(uTime*2.+id))*(hit?1.:.4);
  vC=vec3(.95,.82,.55); vC*=vC;
}`;
const bokehV = COMMON + `
uniform float uA,uDpr; out float vA; out vec3 vC;
void main(){float id=float(gl_VertexID), r=h(id*3.7);
  vec2 p=vec2(mod(h(id)*2.4-uTime*(.01+.02*h(id*2.)),2.4)-1.2, h(id*5.)*1.8-.9+sin(uTime*.3+id)*.04);
  gl_Position=vec4(p,0.,1.); gl_PointSize=(10.+r*r*150.)*uDpr; vA=uA*.1; vC=vec3(.8,.55,.22);}`;
const POINT_F = `#version 300 es
precision highp float; in float vA; in vec3 vC; out vec4 o;
void main(){float d=length(gl_PointCoord-.5)*2.; o=vec4(vC*vA*exp(-d*d*3.5)*step(d,1.),1.);}`;
/* the bundle: a horn, then a ruled hourglass between two twisted rings, then a satin tube on a looping path */
const bundleV = STRAND_V(`
uniform float uReveal,uRoll,uGlass,uTwist,uRing,uTube,uScale; uniform vec2 uC; uniform vec2 uPath[16];
vec2 spline(float t){float f=clamp(t,0.,.9999)*13.; int i=int(f); float u=f-float(i);
  vec2 p0=uPath[i],p1=uPath[i+1],p2=uPath[i+2],p3=uPath[min(i+3,15)];
  return .5*(2.*p1+(p2-p0)*u+(2.*p0-5.*p1+4.*p2-p3)*u*u+(3.*p1-p0-3.*p2+p3)*u*u*u);}
vec3 at(float t,vec4 a,vec4 b,float id){
  float ang=mix(a.x*6.283, floor(a.x*72.)/72.*6.283, uGlass), u=t*2.-1.;
  float x=mix(uAsp*.85*(1.-t*uReveal*1.9), u*uAsp*.52, uGlass);
  float hr=(.06+uRing*sin(min(t*uReveal,1.)*2.6))*(.8+.4*b.x);
  float ph=ang+uTime*.12+t*1.6;
  vec2 horn=vec2(x, hr*sin(ph)); float hz=cos(ph)*hr;
  float a0=ang-uTwist*.5+uTime*.06, a1=ang+uTwist*.5+uTime*.06, R=uRing*1.05;
  vec2 glass=vec2(x, mix(sin(a0),sin(a1),t)*R); float gz=mix(cos(a0),cos(a1),t)*R;
  vec2 p=mix(horn,glass,uGlass); float z=mix(hz,gz,uGlass);
  float c=cos(uRoll), s=sin(uRoll); p=mat2(c,s,-s,c)*p;
  if(uTube>0.){
    vec2 q=spline(t), q2=spline(t+.01), n=normalize(vec2(-(q2.y-q.y),q2.x-q.x)+1e-5);
    vec2 tp=(q+n*sin(ang+t*9.-uTime)*.06*(.4+.6*b.y))*uScale;
    p=mix(p,tp,uTube); z=mix(z,cos(ang+t*9.-uTime)*.06,uTube);
  }
  return vec3(p+uC, z*.45);
}
void extra(vec2 p,float t,float id){ float ang=h(id+.1)*6.283+t*9.-uTime; vA*=mix(1.,.15+1.5*pow(abs(cos(ang)),2.),uTube); vA*=smoothstep(0.,.05,t); }
`);
const irisV = STRAND_V(`
uniform float uIn,uOut; uniform vec2 uC;
vec3 at(float t,vec4 a,vec4 b,float id){float ang=a.x*6.283+uTime*.03, r=mix(uIn,uOut*(.86+.24*b.x),t);
  return vec3(uC+vec2(cos(ang)*r, sin(ang)*r*.62), (b.y-.5)*t*.15);}
void extra(vec2 p,float t,float id){vA*=mix(1.5,.6,t); vC=mix(vec3(1.,.96,.88),vC,smoothstep(0.,.35,t));}
`);
const quadV = `#version 300 es
out vec2 uv; void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=p; gl_Position=vec4(p*2.-1.,0.,1.);}`;
const blurF = `#version 300 es
precision highp float; in vec2 uv; out vec4 o; uniform sampler2D s; uniform vec2 d;
void main(){vec3 c=texture(s,uv).rgb*.227; float w[4]=float[](.194,.121,.054,.016);
  for(int i=0;i<4;i++){vec2 k=d*float(i+1); c+=(texture(s,uv+k).rgb+texture(s,uv-k).rgb)*w[i];} o=vec4(c,1.);}`;
const compF = `#version 300 es
precision highp float; in vec2 uv; out vec4 o; uniform sampler2D s,q,e;
void main(){vec3 c=texture(s,uv).rgb+texture(q,uv).rgb*.26+texture(e,uv).rgb*.34;
  c=1.-exp(-c*.95); vec3 bg=vec3(14.,9.,4.)/255.; o=vec4(bg+(1.-bg)*pow(c,vec3(.4545)),1.);}`;

let P, fbo = [], W = 0, H = 0, dpr = 1, portrait = false;
function program(vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const loc = {};
  return { p, u: n => loc[n] ?? (loc[n] = gl.getUniformLocation(p, n)) };
}
function target(w, h) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, HDR ? gl.RGBA16F : gl.RGBA8, w, h, 0, gl.RGBA, HDR ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, null);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  return { t, f, w, h };
}
function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  portrait = w <= 820 || w / h < 1;
  film.style.height = (18 * .22 * innerHeight + h + .6 * innerHeight) + 'px';
  if (!gl) return;
  dpr = Math.min(devicePixelRatio || 1, 1.6);
  W = canvas.width = Math.round(w * dpr); H = canvas.height = Math.round(h * dpr);
  fbo.forEach(f => { gl.deleteTexture(f.t); gl.deleteFramebuffer(f.f); });
  fbo = [target(W, H), target(W >> 2, H >> 2), target(W >> 2, H >> 2), target(W >> 3, H >> 3), target(W >> 3, H >> 3)];
}
if (gl) {
  try {
    P = { fan: program(fanV, STRAND_F), bead: program(beadV, POINT_F), bokeh: program(bokehV, POINT_F), bundle: program(bundleV, STRAND_F),
      iris: program(irisV, STRAND_F), blur: program(quadV, blurF), comp: program(quadV, compF) };
  } catch (e) { console.error(e); P = null; }
}
const PATH = [[-2.2, -1.1], [-1.6, -.8], [-1.05, -.55], [-.55, -.15], [-.2, .35], [.15, .62], [.55, .5], [.62, .1], [.35, -.2], [.05, -.05], [.12, .3], [.55, .22], [1.05, -.2], [1.55, -.35], [2.1, -.3], [2.6, -.2]];

function uni(pr, o) {
  for (const k in o) {
    const v = o[k], l = pr.u(k);
    if (l === null) continue;
    if (Array.isArray(v)) gl.uniform2f(l, v[0], v[1]); else gl.uniform1f(l, v);
  }
}
function strands(pr, n, o, rows = 64) {
  gl.useProgram(pr.p); uni(pr, { uRows: rows, ...o });
  gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, (rows + 1) * 2, n);
}
function pass(pr, to, textures, o) {
  gl.bindFramebuffer(gl.FRAMEBUFFER, to ? to.f : null); gl.viewport(0, 0, to ? to.w : W, to ? to.h : H); gl.useProgram(pr.p);
  textures.forEach(([name, t], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.uniform1i(pr.u(name), i); });
  if (o) uni(pr, o);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}

function render(tau, time, intro) {
  const asp = W / H, px = 2 / H * dpr, mob = portrait;
  const base = { uTime: time, uAsp: asp, uPx: px, uZoom: 1, uFocusAt: [asp * .1, 0], uBlur: 1, uDpr: dpr };
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo[0].f); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  const lenK = mob ? 1.35 : 1, up = mob ? .34 : 0;

  const bk = T.bokeh(tau) * Math.min(1, Math.max(0, (intro - .9) / .9));
  if (bk > .001) { gl.useProgram(P.bokeh.p); uni(P.bokeh, { ...base, uA: bk }); gl.drawArrays(gl.POINTS, 0, 30); }

  const hA = T.hA(tau) * (mob ? .8 : 1);
  if (hA > .002) {
    const grow = track([[.2, 0], [.4, .26], [.6, .43], [1, .72], [1.5, .9], [2.1, 1]])(intro);
    const settle = Math.min(1, Math.max(0, (intro - 1.9) / 1.1));
    const fan = { ...base, uZoom: T.zoom(tau), uFocusAt: [asp * .05, 0], uO: [asp * 1.02, -.1 + T.hOy(tau) + up], uLen: asp * 1.55 * lenK, uSpread: 2.05 * T.hSpread(tau) * (mob ? .8 : 1),
      uDroop: 0, uStem: 0, uReveal: grow, uWave: T.hWave(tau), uWall: -3 + (3 + asp * T.hWall(tau)) * settle, uSoft: 1 };
    strands(P.fan, Math.round(300 * (.3 + .7 * Math.min(1, intro / 2))), { ...fan, uWidth: 1.7, uA: hA });
    const bd = T.beads(tau) * settle;
    if (bd > .002) { gl.useProgram(P.bead.p); uni(P.bead, { ...fan, uA: bd * hA }); gl.drawArrays(gl.POINTS, 0, 300); }
  }
  const bA = T.bA(tau) * (mob ? .85 : 1);
  if (bA > .002) {
    const nodeX = asp * T.bX(tau), stem = Math.max(0, asp * 1.02 - nodeX);
    const fan = { ...base, uO: [asp * 1.02, -.05 + T.bY(tau) + up], uLen: (stem + asp * 1.15) * lenK, uSpread: T.bSpread(tau) * (mob ? .8 : 1), uDroop: T.bDroop(tau),
      uStem: stem, uReveal: T.bReveal(tau), uWave: .05, uWall: T.w2(tau) > -2.9 ? asp * T.w2(tau) : -3 - asp, uSoft: T.bSoft(tau) };
    strands(P.fan, 420, { ...fan, uWidth: 1.4 * T.bSoft(tau) ** .4, uA: bA * .8 });
    const bd = T.w2b(tau);
    if (bd > .002) { gl.useProgram(P.bead.p); uni(P.bead, { ...fan, uA: bd * bA }); gl.drawArrays(gl.POINTS, 0, 300); }
  }
  const uA = T.uA(tau);
  if (uA > .002) {
    gl.useProgram(P.bundle.p); gl.uniform2fv(P.bundle.u('uPath'), PATH.flat());
    const k = mob ? .66 : 1;
    strands(P.bundle, 300, { ...base, uReveal: T.uReveal(tau), uRoll: T.roll(tau), uGlass: T.glass(tau), uTwist: T.twist(tau), uRing: T.ring(tau) * k,
      uTube: T.tube(tau), uScale: T.tScale(tau) * k, uC: [asp * T.uX(tau) * .4, T.uY(tau) + up * .6], uBlur: T.blur(tau), uWidth: 1.5 + 1.2 * T.glass(tau) * (1 - T.tube(tau)), uA: uA * (mob ? .7 : .85) }, 80);
  }
  const iA = T.iA(tau);
  if (iA > .002) {
    const k = mob ? .7 : 1;
    strands(P.iris, 720, { ...base, uIn: T.iIn(tau) * k, uOut: T.iOut(tau) * k, uC: [0, T.iY(tau)], uWidth: 1.2, uA: iA * .75 }, 16);
  }
  gl.disable(gl.BLEND);
  const [sharp, q1, q2, e1, e2] = fbo;
  pass(P.blur, q1, [['s', sharp]], { d: [1 / q1.w, 0] });
  pass(P.blur, q2, [['s', q1]], { d: [0, 1 / q1.h] });
  pass(P.blur, e1, [['s', q2]], { d: [1 / e1.w, 0] });
  pass(P.blur, e2, [['s', e1]], { d: [0, 1 / e1.h] });
  pass(P.comp, null, [['s', sharp], ['q', q2], ['e', e2]]);
}

/* ---------- one loop ---------- */
let sm = null, last = performance.now(), start = last;
const clamp = v => Math.min(1, Math.max(0, v)), ease = v => v * v * (3 - 2 * v);
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(64, now - last); last = now;
  const top = -film.getBoundingClientRect().top, goal = Math.max(0, Math.min(18, top / (.22 * innerHeight)));
  sm = sm === null || reduced ? goal : goal + (sm - goal) * Math.exp(-dt / 150);
  const tau = toTau(sm);
  for (const c of caps) {
    const [a, b, o, z] = c.w;
    const inn = a === b ? 1 : clamp((tau - a) / (b - a)), out = clamp((tau - o) / (z - o));
    const op = ease(inn) * (1 - ease(out));
    c.el.style.opacity = op; c.el.style.visibility = op < .01 ? 'hidden' : 'visible';
    c.el.style.transform = `translateY(${-out * (a === 0 ? innerHeight * .6 : 70)}px)`;
    if (op > .01) scramble(c, now); else { c.t0 = null; c.lines.forEach(l => l.done = -99); }
  }
  const d = T.dIn(tau);
  dash.style.opacity = clamp(d * 3); dash.style.visibility = d < .01 ? 'hidden' : 'visible';
  const h = stage.clientHeight, dh = dash.offsetHeight, rest = Math.max(84, (h - dh) / 2 + 30);
  dash.style.top = rest + 'px';
  dash.style.transform = `translateX(-50%) perspective(1400px) translateY(${(1 - d) * .62 * h}px) rotateX(${(1 - d) * 48}deg)`;
  // draw only while the stage is on screen
  if (P && film.getBoundingClientRect().bottom > 0) render(tau, (now - start) / 1000, reduced ? 10 : (now - start) / 1000);
}
addEventListener('resize', resize);
resize();
window.__story = { toTau, ok: () => !!P };
requestAnimationFrame(frame);
})();
