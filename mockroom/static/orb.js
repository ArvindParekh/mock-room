// The interviewer, drawn as a living orb: flowing light inside a soft sphere, rendered by a small WebGL shader.
// Its color says who has the floor (cool blue listening, mint hearing them, violet thinking, amber speaking), its
// motion speeds up with the state, and its edge and brightness follow the real audio level. Every color and speed
// eases toward its target, so a state change reads as the orb changing mood, never as a cut.
//
// One Orb per canvas. Without WebGL it falls back to a CSS gradient on the canvas's parent, so the page still works.

const ORB_STATES = {
  // three colors per state (deep, mid, light) and how fast the light flows
  idle:      { c: ["#2b3cff", "#5d8bff", "#b9e3ff"], speed: 0.35 },
  listening: { c: ["#2b3cff", "#5d8bff", "#b9e3ff"], speed: 0.45 },
  hearing:   { c: ["#00a88a", "#2fe0a8", "#c8ffe9"], speed: 0.8 },
  thinking:  { c: ["#4b2bff", "#a35bff", "#ff9be6"], speed: 1.35 },
  speaking:  { c: ["#ff4d5e", "#ff8a3d", "#ffd98a"], speed: 1.0 },
  off:       { c: ["#3a3a44", "#6b6b78", "#b0b0bc"], speed: 0.2 },
};
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);

const ORB_VERT = `attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }`;
const ORB_FRAG = `
precision highp float;
uniform vec2 uRes; uniform float uTime; uniform float uLevel; uniform vec3 uC1; uniform vec3 uC2; uniform vec3 uC3;
uniform float uGlow;
// Dave Hoskins' hash13: no visible lattice rows, unlike a fract(p * k) hash at large coordinates.
float hash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float noise(vec3 x) {
  // Quintic fade: smooth to the second derivative, so the lattice never shows as seams.
  vec3 i = floor(x), f = fract(x); f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
// Each octave rotates the domain, so no octave's grid lines up with another's (or with the screen).
const mat3 ROT = mat3(0.00, 0.80, 0.60, -0.80, 0.36, -0.48, -0.60, -0.48, 0.64);
float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * noise(p); p = ROT * p * 2.03 + 11.7; a *= 0.5; } return s; }
void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5 * uRes) / min(uRes.x, uRes.y);
  float r = length(uv) * 2.0;
  float a = atan(uv.y, uv.x);
  float t = uTime;
  // A living edge: slow breathing, plus ripples that grow with the voice.
  float edge = 0.74 + 0.025 * sin(t * 0.9)
    + 0.035 * (noise(vec3(cos(a) * 1.6, sin(a) * 1.6, t * 0.5)) - 0.5)
    + uLevel * 0.06 * (noise(vec3(cos(a) * 3.2, sin(a) * 3.2, t * 2.4)) - 0.3);
  // A soft edge: light has no hard surface.
  float inside = smoothstep(edge + 0.03, edge - 0.05, r);
  // Light that flows through the volume: two warped noise fields blend the three colors.
  vec3 q = ROT * vec3(uv * 2.1, t * 0.3);
  vec2 warp = vec2(fbm(q + vec3(1.7, 9.2, 0.0)), fbm(q + vec3(8.3, 2.8, 0.0)));
  float n1 = fbm(q + vec3(warp * 1.6, t * 0.15));
  float n2 = fbm(q * 1.4 + vec3(warp.yx * 1.2, 4.0 + t * 0.2));
  vec3 col = mix(uC1, uC2, smoothstep(0.3, 0.72, n1));
  col = mix(col, uC3, smoothstep(0.52, 0.92, n2) * 0.8);
  // Bright filaments where the second field crosses its middle: light moving through liquid.
  float fil = pow(1.0 - abs(n2 * 2.0 - 1.0), 7.0);
  col += uC3 * fil * (0.35 + uLevel * 0.5);
  // Lit from within, not from outside: brightest at the core, a glowing rim, no glint (an object with a glint
  // reflects light; this one is the light the room takes its color from).
  float core = 1.0 - smoothstep(0.0, edge, r);
  col *= 0.55 + 0.65 * core;
  col += uC3 * pow(core, 3.0) * 0.25;
  col += uC3 * smoothstep(edge - 0.10, edge, r) * 0.18;
  col *= 1.0 + uLevel * 0.4;
  // Film grain, so the light reads as a material and not as a flat vector.
  col += (hash(vec3(gl_FragCoord.xy, floor(t * 30.0))) - 0.5) * 0.06;
  // A halo outside the edge, brighter when it speaks. Output is premultiplied: color already weighted by coverage,
  // so the soft edge between body and halo never darkens.
  float halo = smoothstep(1.0, edge, r) * (1.0 - inside) * uGlow * (0.35 + uLevel * 0.8);
  vec3 haloCol = mix(uC1, uC2, 0.6);
  gl_FragColor = vec4(col * inside + haloCol * halo, inside + halo);
}`;

class Orb {
  constructor(canvas, { state = "idle", glow = 1 } = {}) {
    this.canvas = canvas; this.glow = glow;
    this.level = 0; this.target = 0;
    const s = ORB_STATES[state] || ORB_STATES.idle;
    this.cols = s.c.map(hexRgb); this.goal = this.cols.map((c) => c.slice());
    this.speed = s.speed; this.goalSpeed = s.speed; this.clock = Math.random() * 100;
    this.reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const gl = canvas.getContext("webgl", { premultipliedAlpha: true, alpha: true, antialias: true });
    if (!gl || !this.compile(gl)) { this.fallback(state); return; }
    this.gl = gl;
    this.resize();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas);
    this.last = performance.now();
    // Skip drawing while the canvas is hidden (another view) or the tab is in the background; time still advances.
    const loop = (now) => {
      if (this.dead) return;
      if (this.canvas.offsetParent !== null && !document.hidden) this.frame(now); else this.last = now;
      this.raf = requestAnimationFrame(loop);
    };
    // Chrome keeps about 16 live contexts and drops the oldest; a dropped orb becomes the CSS one instead of blank.
    canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (!this.dead) { this.gl = null; cancelAnimationFrame(this.raf); this.fallback(this.state || state); } });
    this.raf = requestAnimationFrame(loop);
  }
  compile(gl) {
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null; };
    const v = sh(gl.VERTEX_SHADER, ORB_VERT), f = sh(gl.FRAGMENT_SHADER, ORB_FRAG);
    if (!v || !f) return false;
    const prog = gl.createProgram(); gl.attachShader(prog, v); gl.attachShader(prog, f); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return false;
    gl.useProgram(prog);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    this.u = Object.fromEntries(["uRes", "uTime", "uLevel", "uC1", "uC2", "uC3", "uGlow"].map((n) => [n, gl.getUniformLocation(prog, n)]));
    return true;
  }
  resize() {
    const dpr = Math.min(2, devicePixelRatio || 1);
    const w = Math.max(1, Math.round(this.canvas.clientWidth * dpr)), h = Math.max(1, Math.round(this.canvas.clientHeight * dpr));
    if (this.canvas.width !== w || this.canvas.height !== h) { this.canvas.width = w; this.canvas.height = h; }
    if (this.gl) this.gl.viewport(0, 0, w, h);
  }
  setState(state) {
    const s = ORB_STATES[state] || ORB_STATES.idle;
    this.goal = s.c.map(hexRgb); this.goalSpeed = s.speed; this.state = state;
    if (this.fallbackEl) this.paintFallback(state);
  }
  // 0..1. Rises fast and falls slowly, like a meter, so speech reads as one lively shape.
  setLevel(l) { this.target = Math.max(0, Math.min(1, l)); }
  frame(now) {
    const dt = Math.min(0.05, (now - this.last) / 1000); this.last = now;
    const k = 1 - Math.exp(-dt * 3.5);  // about 300 ms to settle on a new state's colors
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) this.cols[i][j] += (this.goal[i][j] - this.cols[i][j]) * k;
    this.speed += (this.goalSpeed - this.speed) * k;
    this.level += (this.target - this.level) * (this.target > this.level ? 1 - Math.exp(-dt * 25) : 1 - Math.exp(-dt * 5));
    this.clock += dt * this.speed * (this.reduced ? 0.25 : 1);
    const gl = this.gl, u = this.u;
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(u.uRes, this.canvas.width, this.canvas.height);
    gl.uniform1f(u.uTime, this.clock);
    gl.uniform1f(u.uLevel, this.reduced ? this.level * 0.3 : this.level);
    gl.uniform3fv(u.uC1, this.cols[0]); gl.uniform3fv(u.uC2, this.cols[1]); gl.uniform3fv(u.uC3, this.cols[2]);
    gl.uniform1f(u.uGlow, this.glow);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  fallback(state) {
    this.fallbackEl = this.canvas;
    this.canvas.classList.add("orb-fallback");
    this.paintFallback(state);
  }
  paintFallback(state) {
    const [a, b, c] = (ORB_STATES[state] || ORB_STATES.idle).c;
    this.canvas.style.background = `radial-gradient(circle at 38% 34%, ${c}, ${b} 38%, ${a} 72%, transparent 73%)`;
  }
  // The current state's mid color, for ambient light elsewhere on the page.
  color() { const [r, g, b] = this.cols[1].map((v) => Math.round(v * 255)); return `rgb(${r}, ${g}, ${b})`; }
  // Release the GPU context now rather than whenever garbage collection gets to it.
  destroy() {
    this.dead = true; cancelAnimationFrame(this.raf); this.ro && this.ro.disconnect();
    if (this.gl) { const ext = this.gl.getExtension("WEBGL_lose_context"); ext && ext.loseContext(); this.gl = null; }
  }
}
