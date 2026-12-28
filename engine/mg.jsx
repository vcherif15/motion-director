/* MG: motion kit for After Effects (ExtendScript, ES3). Every call ends in a native, editable
   After Effects feature: keyframes with real speed curves, text animators, trim paths, track mattes,
   shape morphs, 3D camera rigs, effects. All lookups use match names, so it runs in every language. */
var MG = (function () {
  var G = {}, FILM = null, LOG = [], PI = Math.PI;
  function isArr(v) { return v !== null && typeof v === 'object' && !(v instanceof Shape) && !(v instanceof TextDocument) && typeof v.length === 'number'; } G.isArr = isArr;
  G.log = function (m) { LOG.push(String(m)); $.writeln('MG: ' + m); };
  G.indexOf = function (a, x) { for (var i = 0; i < a.length; i++) if (a[i] === x) return i; return -1; };
  G.hex = function (h) { if (typeof h !== 'string') return [h[0], h[1], h[2]]; h = h.replace('#', ''); if (h.length === 3) h = h.charAt(0) + h.charAt(0) + h.charAt(1) + h.charAt(1) + h.charAt(2) + h.charAt(2); return [parseInt(h.substr(0, 2), 16) / 255, parseInt(h.substr(2, 2), 16) / 255, parseInt(h.substr(4, 2), 16) / 255]; };
  G.mix = function (a, b, t) { a = G.hex(a); b = G.hex(b); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; };
  var SEED = 7; G.seed = function (n) { SEED = n; }; G.rnd = function (a, b) { SEED = (SEED * 16807) % 2147483647; var u = SEED / 2147483647; return a === undefined ? u : a + (b - a) * u; };
  function opt(o, k, d) { return (o && o[k] !== undefined) ? o[k] : d; }
  G.opt = opt;

  /* ---------- speed curves: [x1,y1,x2,y2] as in cubic-bezier ---------- */
  var EASE = {
    out: [0.16, 1, 0.3, 1],        /* arrives fast, settles long: entrances */
    outSoft: [0.22, 0.7, 0.25, 1], /* softer entrance */
    io: [0.76, 0, 0.18, 1],        /* camera and big moves */
    ioSoft: [0.6, 0, 0.3, 1],      /* gentle A to B */
    whip: [0.9, 0, 0.1, 1],        /* very fast middle: whip pans, zoom-through */
    'in': [0.7, 0, 0.84, 0.25],    /* leaving */
    back: [0.3, 1.5, 0.45, 1],     /* passes the target a little and returns */
    drift: [0.3, 0.3, 0.7, 0.7],   /* near-constant: slow camera creep and loops only */
    hold: null
  };
  G.EASE = EASE;
  function KE(s, i) { return new KeyframeEase(s, Math.max(0.1, Math.min(100, i))); }
  function isSpatial(p) { var v = p.propertyValueType; return v === PropertyValueType.ThreeD_SPATIAL || v === PropertyValueType.TwoD_SPATIAL; }
  function dist(a, b) { var s = 0; for (var i = 0; i < a.length; i++) s += Math.pow(((b[i] === undefined) ? 0 : b[i]) - a[i], 2); return Math.sqrt(s); }
  /* keys: [[time, value, ease], ...]   ease = how the move INTO this key behaves. default "io" */
  G.keys = function (p, K, o) {
    var fps = FILM ? FILM.fps : 30, q = [], i, j, d;
    /* an interval of zero or a speed that is not finite makes AE throw "KeyframeEase speed is not a
       number" - it happens whenever an entrance and an anim() share a time, so clamp both. */
    function sp2(v) { return (typeof v === 'number' && isFinite(v)) ? v : 0; }
    for (i = 0; i < K.length; i++) { var t = Math.round(K[i][0] * fps) / fps; if (q.length && t < q[q.length - 1][0] + 0.5 / fps) { if (Math.abs(t - q[q.length - 1][0]) < 0.5 / fps && i === K.length - 1) { q[q.length - 1][1] = K[i][1]; continue; } t = Math.round((q[q.length - 1][0] + 1 / fps) * fps) / fps; } q.push([t, K[i][1], K[i][2] || 'io']); }
    if (q.length === 1) { p.setValue(q[0][1]); return p; }
    var sp = isSpatial(p);
    if (sp) for (i = q.length - 1; i > 0; i--) if (q[i][2] === 'back') { /* a path cannot pass its end: add the overshoot as a real key */
      var a = q[i - 1], b = q[i], m = []; for (j = 0; j < b[1].length; j++) m.push(b[1][j] + (b[1][j] - (a[1][j] || 0)) * 0.05); var tm = Math.round((a[0] + (b[0] - a[0]) * 0.58) * fps) / fps; b[2] = 'ioSoft'; if (tm > a[0] && tm < b[0]) q.splice(i, 0, [tm, m, 'out']); }
    var T = [], V = []; for (i = 0; i < q.length; i++) { T.push(q[i][0]); V.push(q[i][1]); }
    p.setValuesAtTimes(T, V);
    var vt = p.propertyValueType, flat = (vt === PropertyValueType.SHAPE || vt === PropertyValueType.COLOR);
    if (vt === PropertyValueType.TEXT_DOCUMENT) { for (i = 1; i <= q.length; i++) p.setInterpolationTypeAtKey(i, KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD); return p; }
    /* a creep takes over the speed of the move before it: no stop and restart. joint(i, d) = common speed at key i, null = leave */
    function vel(j, d) { var x = q[j][1], y = q[j + 1][1], T1 = q[j + 1][0] - q[j][0]; return sp ? dist(x, y) / T1 : (((isArr(x)) ? y[d] - x[d] : y - x) / T1); }
    function joint(i, d) { if (flat || i < 1 || i >= q.length - 1) return null; var A = q[i][2], B = q[i + 1][2]; if ((A !== 'drift' && B !== 'drift') || A === 'hold' || B === 'hold') return null; if (A === 'back') return 0; var u = vel(i - 1, d), w = vel(i, d), m = Math.min(Math.abs(u), Math.abs(w)); if (sp) { if (!u || !w) return 0; var c = 0, e; for (e = 0; e < q[i][1].length; e++) c += (q[i][1][e] - q[i - 1][1][e]) * (q[i + 1][1][e] - q[i][1][e]); c = c / (u * w * (q[i][0] - q[i - 1][0]) * (q[i + 1][0] - q[i][0])); return (c < 0.5) ? 0 : m * c; } return (u * w <= 0) ? 0 : ((u < 0) ? -m : m); }
    for (i = 0; i < q.length; i++) {
      var k = i + 1, n = p.keyInTemporalEase(k).length, inn = [], out = [], v = q[i][1], c, dt, dv, hIn = false, hOut = false;
      for (d = 0; d < n; d++) {
        if (i > 0) { c = EASE[q[i][2]] || q[i][2]; if (q[i][2] === 'hold') { hIn = true; c = null; } if (c && c.length === 4) { dt = Math.max(1 / fps, q[i][0] - q[i - 1][0]); dv = sp ? dist(q[i - 1][1], v) : ((isArr(v)) ? v[d] - q[i - 1][1][d] : (flat ? 0 : v - q[i - 1][1])); if (flat) dv = 0; inn.push(KE(((1 - c[3]) / Math.max(0.001, 1 - c[2])) * dv / dt, (1 - c[2]) * 100)); } else inn.push(KE(0, 33)); } else inn.push(KE(0, 33));
        if (i < q.length - 1) { c = EASE[q[i + 1][2]] || q[i + 1][2]; if (q[i + 1][2] === 'hold') { hOut = true; c = null; } if (c && c.length === 4) { dt = Math.max(1 / fps, q[i + 1][0] - q[i][0]); dv = sp ? dist(v, q[i + 1][1]) : ((isArr(v)) ? q[i + 1][1][d] - v[d] : (flat ? 0 : q[i + 1][1] - v)); if (flat) { dv = 0; out.push(KE(0, (c[1] > c[0]) ? 1 : c[0] * 100)); } else out.push(KE((c[1] / Math.max(0.001, c[0])) * dv / dt, c[0] * 100)); } else out.push(KE(0, 33)); } else out.push(KE(0, 33));
      }
      for (d = 0; d < n; d++) { var js = sp2(joint(i, d)); if (js !== null) { inn[d] = KE(js, inn[d].influence); out[d] = KE(js, Math.max(33, out[d].influence)); } }
      p.setTemporalEaseAtKey(k, inn, out);
      if (hOut || hIn) p.setInterpolationTypeAtKey(k, KeyframeInterpolationType.BEZIER, hOut ? KeyframeInterpolationType.HOLD : KeyframeInterpolationType.BEZIER);
      if (sp) { var N = (vt === PropertyValueType.TwoD_SPATIAL) ? 2 : 3;
        if (o && o.curve && i > 0 && i < q.length - 1) { var ti = [], to = []; for (d = 0; d < N; d++) { var g = ((q[i + 1][1][d] || 0) - (q[i - 1][1][d] || 0)) / 6 * o.curve; to.push(g); ti.push(-g); } p.setSpatialTangentsAtKey(k, ti, to); }
        else { p.setSpatialAutoBezierAtKey(k, false); p.setSpatialTangentsAtKey(k, (N === 2) ? [0, 0] : [0, 0, 0], (N === 2) ? [0, 0] : [0, 0, 0]); } }
    }
    return p;
  };
  /* flow: one continuous move through all points. The speed never jumps and never drops to zero on the way, the path has no corners.
     K = [[t, value, g], ...]  g = how fast it passes this point: 1 normal, 0 comes to rest, 0.4 lingers. First point: already moving, last point: comes to rest. */
  G.flow = function (p, K, o) {
    var fps = FILM ? FILM.fps : 30, n = K.length, D, i, d, T = [], V = [], S = [], inf = opt(o, 'soft', 45), sp = isSpatial(p), one = !isArr(K[0][1]);
    for (i = 0; i < n; i++) { T.push(Math.round(K[i][0] * fps) / fps); var kv = one ? [K[i][1]] : K[i][1]; if (sp && kv.length === 2 && p.propertyValueType !== PropertyValueType.TwoD_SPATIAL) kv = kv.concat([0]); V.push(kv); if (i && T[i] <= T[i - 1]) throw new Error('flow: times must increase (' + K[i][0] + ')'); } D = V[0].length;
    if (n === 1) { p.setValue(K[0][1]); return p; }
    for (i = 0; i < n; i++) { var v = [], g = (K[i][2] === undefined) ? ((i === n - 1) ? 0 : 1) : K[i][2]; for (d = 0; d < D; d++) { var a = i ? (V[i][d] - V[i - 1][d]) / (T[i] - T[i - 1]) : null, b = (i < n - 1) ? (V[i + 1][d] - V[i][d]) / (T[i + 1] - T[i]) : null, m; if (a === null) m = b * 0.8; else if (b === null) m = a * 0.8; else if (a * b <= 0) m = 0; else { var h0 = T[i] - T[i - 1], h1 = T[i + 1] - T[i], w1 = 2 * h1 + h0, w2 = h1 + 2 * h0; m = (w1 + w2) / (w1 / a + w2 / b); } v.push(m * g); } S.push(v); }
    p.setValuesAtTimes(T, one ? (function () { var r = [], j; for (j = 0; j < n; j++) r.push(V[j][0]); return r; })() : V);
    for (i = 0; i < n; i++) { var L = 0, e = []; for (d = 0; d < D; d++) L += S[i][d] * S[i][d]; L = Math.sqrt(L);
      if (sp) { e.push(KE(L, inf)); p.setTemporalEaseAtKey(i + 1, e, e); p.setSpatialAutoBezierAtKey(i + 1, false); var ti = [], to = [], ci = i ? dist(V[i - 1], V[i]) : 0, co = (i < n - 1) ? dist(V[i], V[i + 1]) : 0; for (d = 0; d < D; d++) { ti.push(L ? -S[i][d] / L * ci * 0.33 : 0); to.push(L ? S[i][d] / L * co * 0.33 : 0); } p.setSpatialTangentsAtKey(i + 1, ti, to); }
      else { for (d = 0; d < D; d++) e.push(KE(S[i][d], inf)); p.setTemporalEaseAtKey(i + 1, e, e); } }
    return p; };
  /* arc between two points: spatial tangents bent sideways */
  G.arc = function (p, t0, a, t1, b, bend, ease) { G.keys(p, [[t0, a], [t1, b, ease || 'io']]); var dx = b[0] - a[0], dy = b[1] - a[1], z = (p.propertyValueType === PropertyValueType.TwoD_SPATIAL), px = -dy * bend, py = dx * bend; function v(x, y) { return z ? [x, y] : [x, y, 0]; } p.setSpatialTangentsAtKey(1, v(0, 0), v(dx / 3 + px, dy / 3 + py)); p.setSpatialTangentsAtKey(2, v(-dx / 3 + px, -dy / 3 + py), v(0, 0)); return p; };

  function get(o, path) { var i, q = o; for (i = 0; i < path.length; i++) { q = q.property(path[i]); if (!q) throw new Error('missing property ' + path[i]); } return q; }
  G.get = get;
  function sub(g, mn, idx) { var q = null; try { q = g.property(mn); } catch (e) {} return q || g.property(idx); }
  var TR = { pos: 'ADBE Position', scale: 'ADBE Scale', rot: 'ADBE Rotate Z', rx: 'ADBE Rotate X', ry: 'ADBE Rotate Y', rz: 'ADBE Rotate Z', op: 'ADBE Opacity', anchor: 'ADBE Anchor Point' };
  var BM = { normal: 'NORMAL', multiply: 'MULTIPLY', add: 'ADD', screen: 'SCREEN', overlay: 'OVERLAY', softlight: 'SOFT_LIGHT', hardlight: 'HARD_LIGHT', darken: 'DARKEN', lighten: 'LIGHTEN', difference: 'DIFFERENCE', dodge: 'COLOR_DODGE', luminosity: 'LUMINOSITY' };
  /* friendly effect names -> [match name, {param: index}] */
  var FX = {
    blur: ['ADBE Gaussian Blur 2', { amount: 1, dir: 2, edge: 3 }], dirblur: ['ADBE Motion Blur', { angle: 1, amount: 2 }], lensblur: ['ADBE Camera Lens Blur', { amount: 1 }],
    zoomblur: ['CC Radial Fast Blur', { center: 1, amount: 2, mode: 3 }], radialblur: ['ADBE Radial Blur', { amount: 1, center: 2, type: 3 }],
    shadow: ['ADBE Drop Shadow', { color: 1, opacity: 2, angle: 3, distance: 4, soft: 5, only: 6 }], fill: ['ADBE Fill', { color: 3 }],
    ramp: ['ADBE Ramp', { a: 1, ca: 2, b: 3, cb: 4, radial: 5, scatter: 6, blend: 7 }], tint: ['ADBE Tint', { black: 1, white: 2, amount: 3 }],
    choke: ['ADBE Simple Choker', { amount: 2 }], glow: ['ADBE Glo2', { threshold: 2, radius: 3, intensity: 4 }], noise: [['ADBE Noise2', 'ADBE Noise'], { amount: 1, rgb: 2, clip: 3 }],
    sweep: ['CC Light Sweep', { center: 1, angle: 2, shape: 3, width: 4, amount: 5, edge: 6, thick: 7, tone: 8 }], bevel: ['ADBE Bevel Alpha', { thick: 1, angle: 2, tone: 3, amount: 4 }],
    lens: ['ADBE Optics Compensation', { fov: 1, reverse: 2, center: 4 }], tile: ['ADBE Tile', { center: 1, w: 2, h: 3, outw: 4, outh: 5, mirror: 6 }],
    move: ['ADBE Geometry2', { anchor: 1, pos: 2, uniform: 3, scale: 4, rot: 8, op: 9 }], levels: ['ADBE Easy Levels2', { black: 3, white: 4, gamma: 5 }],
    fractal: ['ADBE Fractal Noise', { kind: 1, type: 2, contrast: 4, bright: 5, scale: 10, sx: 11, sy: 12, uniform: 9, offset: 13, detail: 16, evolution: 24 }],
    turbulent: ['ADBE Turbulent Displace', { kind: 1, amount: 2, size: 3, offset: 4, complexity: 5, evolution: 6 }], rough: ['ADBE Roughen Edges', { kind: 1, color: 2, border: 3, sharp: 4 }],
    slider: ['ADBE Slider Control', { value: 1 }]
  };
  var FXCOL = { shadow: { color: 1 }, fill: { color: 1 }, ramp: { ca: 1, cb: 1 }, tint: { black: 1, white: 1 }, sweep: { tone: 1 }, bevel: { tone: 1 }, rough: { color: 1 } };
  function isCol(name, k) { return !!(FXCOL[name] && FXCOL[name][k]); }

  /* ================= layer wrapper ================= */
  function L(layer, scene) { this.layer = layer; this.s = scene; this.nfx = {}; }
  var P = L.prototype;
  P.tr = function (k) { return this.layer.property('ADBE Transform Group').property(TR[k]); };
  P.name = function (n) { this.layer.name = n; return this; };
  function vec(k, v) { return (k === 'scale' && !(isArr(v))) ? [v, v, 100] : ((k === 'scale' && v.length === 2) ? [v[0], v[1], 100] : v); }
  /* set or animate: l.set('pos',[x,y]) ; l.anim('scale',[[0,80],[0.6,100,'out']]) ; keys of pos may be relative with {by:true} */
  P.set = function (k, v) { this.tr(k).setValue(vec(k, v)); return this; };
  P.anim = function (k, K, o) { var q = [], i, b = null; if (o && o.by) b = this.at0(k); for (i = 0; i < K.length; i++) { var v = vec(k, K[i][1]); if (b !== null) v = (isArr(v)) ? [v[0] + b[0], v[1] + b[1], (v[2] || 0) + (b[2] || 0)] : v + b; q.push([K[i][0], v, K[i][2]]); } var p = this.tr(k); if (p.numKeys) { var old = this['_k_' + k] || []; q = old.concat(q); q.sort(function (x, y) { return x[0] - y[0]; }); while (p.numKeys) p.removeKey(1); } this['_k_' + k] = q; G.keys(p, q, o); return this; };
  P.at0 = function (k) { var K = this['_k_' + k]; return K ? K[K.length - 1][1] : this.tr(k).value; };
  P.pos = function (x, y, z) { this.tr('pos').setValue([x, y, z || 0]); return this; };
  P.op = function (v) { return this.set('op', v); };
  P.rot = function (v) { return this.set('rot', v); };
  P.scale = function (v) { return this.set('scale', v); };
  P.life = function (a, b) { if (this.face) this.face.life(a, b); if (a !== null && a !== undefined) { if (this.layer.outPoint <= a) this.layer.outPoint = a + 1; this.layer.inPoint = a; } if (b) this.layer.outPoint = b; return this; };
  P.parent = function (p) { this.layer.setParentWithJump(p ? p.layer : null); return this; };
  P.three = function (on) { this.layer.threeDLayer = (on !== false); return this; };
  P.mb = function (on) { this.layer.motionBlur = (on !== false); return this; };
  P.blend = function (m) { (this.face || this).layer.blendingMode = BlendingMode[BM[m]]; return this; };
  P.above = function (o) { this.layer.moveBefore(o.layer); return this; };
  P.below = function (o) { this.layer.moveAfter(o.layer); return this; };
  P.adjust = function () { this.layer.adjustmentLayer = true; return this; };
  P.along = function () { this.layer.autoOrient = AutoOrientType.ALONG_PATH; return this; };
  P.expr = function (k, e) { var p = this.tr(k); if (p.canSetExpression) p.expression = e; return this; };
  /* slow organic movement, no random jitter: two sine waves */
  P.float = function (ax, ay, period, phase) { period = period || 5; phase = phase || 0; return this.expr('pos', 'var t=time*' + (2 * PI / period).toFixed(4) + '+' + phase + '; var x=Math.sin(t)*' + ax + '+Math.sin(t*0.53+1.3)*' + (ax * 0.4) + '; var y=Math.cos(t*0.81)*' + ay + '; [value[0]+x, value[1]+y, value.length>2?value[2]:0];'.replace(', value.length>2?value[2]:0', this.layer.threeDLayer ? ',value[2]' : ',0')); };
  P.spin = function (degPerSec) { return this.expr('rot', 'value+time*' + degPerSec); };
  /* matte: show this layer only inside m */
  P.matte = function (m, inv) { var ty = inv ? TrackMatteType.ALPHA_INVERTED : TrackMatteType.ALPHA; if (typeof this.layer.setTrackMatte === 'function') this.layer.setTrackMatte(m.layer, ty); else { m.layer.moveBefore(this.layer); this.layer.trackMatteType = ty; } m.layer.enabled = false; return this; };
  /* effects. value may be a number/colour or keys [[t,v,ease],..]. A missing effect is logged, never fatal */
  P.fx = function (name, o) {
    if (this.face) { this.face.fx(name, o); return this; } /* a gradient-filled layer is only a matte: effects go on the visible part */
    var d = FX[name]; if (!d) throw new Error('unknown effect "' + name + '"');
    try { var par = this.layer.property('ADBE Effect Parade'), mn = isArr(d[0]) ? d[0] : [d[0]], mi; for (mi = 0; mi < mn.length; mi++) if (par.canAddProperty(mn[mi])) break; if (mi === mn.length) { G.log('effect not installed: ' + mn[0]); return this; } par.addProperty(mn[mi]);
      var ix = par.numProperties; if (!this.nfx[name]) this.nfx[name] = []; this.nfx[name].push(ix);
      for (var k in o) { if (d[1][k] === undefined) throw new Error('effect ' + name + ' has no "' + k + '"'); this.fxkeys(name, k, o[k]); }
    } catch (e) { G.log(name + ': ' + e.message); if (MG.strict) throw e; }
    return this;
  };
  P.fxkeys = function (name, k, v) { var a = this.nfx[name], p = this.layer.property('ADBE Effect Parade').property(a[a.length - 1]).property(FX[name][1][k]), i, col = isCol(name, k); if (G.ALT) { var alt = G.ALT(this.layer.property('ADBE Effect Parade').property(a[a.length - 1]), name, k, v); p = alt[0] || p; v = alt[1]; } if (isArr(v) && isArr(v[0])) { var q = []; for (i = 0; i < v.length; i++) q.push([v[i][0], col ? G.hex(v[i][1]) : v[i][1], v[i][2]]); G.keys(p, q); } else p.setValue(col ? G.hex(v) : v); return this; };
  /* one blur per layer. Entrance and exit keys are joined on the same effect, as you would do by hand */
  P.blur = function (v) { var t = this.face || this, i, K; if (!t.nfx.blur) { t._bk = (isArr(v) && isArr(v[0])) ? v.slice(0) : null; return this.fx('blur', { amount: v }); }
    if (isArr(v) && isArr(v[0]) && t._bk && v[0][0] >= t._bk[t._bk.length - 1][0] - 0.0001) { K = t._bk; for (i = 0; i < v.length; i++) K.push(v[i]); var a = t.nfx.blur, p = t.layer.property('ADBE Effect Parade').property(a[a.length - 1]).property(FX.blur[1].amount); while (p.numKeys > 0) p.removeKey(p.numKeys); t.fxkeys('blur', 'amount', K); return this; }
    t.fxkeys('blur', 'amount', v); return this; };
  P.glow = function (r, i, th) { return this.fx('glow', { radius: r, intensity: i || 1, threshold: (th === undefined) ? 128 : th }); };
  P.shadow = function (o) { o = o || {}; return this.fx('shadow', { color: opt(o, 'color', '#000000'), opacity: opt(o, 'opacity', 0.35) * 255, angle: opt(o, 'angle', 180), distance: opt(o, 'distance', 20), soft: opt(o, 'soft', 60) }); };
  /* gradient fill for text and shapes: a solid with Gradient Ramp, child of this layer, that uses this layer as its matte.
     Works the same in every version because the ramp lives in the solid's own space. angle 90 = top to bottom. pad = extra px (use half the stroke width) */
  P.ramp = function (a, b, angle, o) { var r = this.box(), pad = opt(o, 'pad', this.size ? this.size * 0.9 : 2), w = Math.ceil(r[2] + pad * 2), h = Math.ceil(r[3] + pad * 2), g = (angle === undefined ? 90 : angle) * PI / 180, d = Math.abs(Math.cos(g)) * r[2] / 2 + Math.abs(Math.sin(g)) * r[3] / 2, me = this.layer, sol = this.s.comp.layers.addSolid(G.hex(a), me.name + ' gradient', w, h, 1), f = new L(sol, this.s); sol.startTime = 0; sol.motionBlur = true; if (me.threeDLayer) sol.threeDLayer = true; sol.moveBefore(me); sol.setParentWithJump(me); f.pos(r[0] + r[2] / 2, r[1] + r[3] / 2, 0);
    f.fx('ramp', { a: [w / 2 - Math.cos(g) * d, h / 2 - Math.sin(g) * d], ca: a, b: [w / 2 + Math.cos(g) * d, h / 2 + Math.sin(g) * d], cb: b, radial: opt(o, 'radial', false) ? 2 : 1 }); sol.inPoint = me.inPoint; sol.outPoint = me.outPoint; f.matte(this); this.face = f; return this; };
  P.box = function (t) { var r = this.layer.sourceRectAtTime(t || 0, false); return [r.left, r.top, r.width, r.height]; };
  /* put the anchor in the middle (or at fx,fy of the box) without moving the layer */
  P.center = function (fx, fy) { var r = this.box(), a = [r[0] + r[2] * (fx === undefined ? 0.5 : fx), r[1] + r[3] * (fy === undefined ? 0.5 : fy), 0]; this.tr('anchor').setValue(a); return this; };
  /* ---- masks ---- */
  P.mask = function (x, y, w, h, o) { var r = opt(o, 'r', 0); return this.maskShape(G.rrect(x, y, w, h, r), o); };
  P.maskShape = function (sh, o) { var m = this.layer.property('ADBE Mask Parade').addProperty('ADBE Mask Atom'); m.maskMode = (o && o.none) ? MaskMode.NONE : MaskMode.ADD; m.property('ADBE Mask Shape').setValue(sh); if (o && o.feather) m.property('ADBE Mask Feather').setValue([o.feather, o.feather]); if (o && o.keys) G.keys(m.property('ADBE Mask Shape'), o.keys); return this; };

  /* ---- shape layers ---- */
  P.root = function () { return this.layer.property('ADBE Root Vectors Group'); };
  /* geo: {rect:[w,h,r]} {ellipse:[w,h]} {path:Shape} {star:[points,outer,inner,roundOut,roundIn]} ; style: {fill, stroke, sw, cap, x, y, rot, op, trim:[s,e], dash:[d,g]} */
  P.add = function (geo, st) {
    st = st || {}; var root = this.root(), g = root.addProperty('ADBE Vector Group'), gi = root.numProperties; if (st.name) root.property(gi).name = st.name;
    var self = this; function vg() { return self.root().property(gi).property('ADBE Vectors Group'); } function addv(mn) { vg().addProperty(mn); return vg().property(vg().numProperties); }
    var list = (isArr(geo)) ? geo : [geo], i, p, q;
    for (i = 0; i < list.length; i++) { q = list[i];
      if (q.rect) { p = addv('ADBE Vector Shape - Rect'); p.property('ADBE Vector Rect Size').setValue([q.rect[0], q.rect[1]]); p.property('ADBE Vector Rect Roundness').setValue(q.rect[2] || 0); if (q.at) p.property('ADBE Vector Rect Position').setValue(q.at); }
      else if (q.ellipse) { p = addv('ADBE Vector Shape - Ellipse'); p.property('ADBE Vector Ellipse Size').setValue([q.ellipse[0], q.ellipse[1] || q.ellipse[0]]); if (q.at) p.property('ADBE Vector Ellipse Position').setValue(q.at); }
      else if (q.star) { p = addv('ADBE Vector Shape - Star'); p.property('ADBE Vector Star Points').setValue(q.star[0]); p.property('ADBE Vector Star Outer Radius').setValue(q.star[1]); p.property('ADBE Vector Star Inner Radius').setValue(q.star[2]); p.property('ADBE Vector Star Outer Roundess').setValue(q.star[3] || 0); p.property('ADBE Vector Star Inner Roundess').setValue(q.star[4] || 0); }
      else if (q.path) { p = addv('ADBE Vector Shape - Group'); p.property('ADBE Vector Shape').setValue(q.path); } }
    if (st.trim) { p = addv('ADBE Vector Filter - Trim'); if (st.trim[0] !== 0) p.property('ADBE Vector Trim Start').setValue(st.trim[0]); p.property('ADBE Vector Trim End').setValue(st.trim[1]); }
    if (st.stroke) { p = addv('ADBE Vector Graphic - Stroke'); p.property('ADBE Vector Stroke Color').setValue(G.hex(st.stroke)); p.property('ADBE Vector Stroke Width').setValue(st.sw || 4); p.property('ADBE Vector Stroke Line Cap').setValue(st.cap === 'butt' ? 1 : 2); p.property('ADBE Vector Stroke Line Join').setValue(2); if (st.sop !== undefined) p.property('ADBE Vector Stroke Opacity').setValue(st.sop); if (st.dash) { var ds = p.property('ADBE Vector Stroke Dashes'); ds.addProperty('ADBE Vector Stroke Dash 1').setValue(st.dash[0]); ds.addProperty('ADBE Vector Stroke Gap 1').setValue(st.dash[1]); } }
    if (st.fill) { p = addv('ADBE Vector Graphic - Fill'); p.property('ADBE Vector Fill Color').setValue(G.hex(st.fill)); if (st.fop !== undefined) p.property('ADBE Vector Fill Opacity').setValue(st.fop); if (st.evenodd) p.property('ADBE Vector Fill Rule').setValue(2); }
    var T = this.root().property(gi).property('ADBE Vector Transform Group'); if (st.x || st.y) T.property('ADBE Vector Position').setValue([st.x || 0, st.y || 0]); if (st.rot) T.property('ADBE Vector Rotation').setValue(st.rot); if (st.op !== undefined) T.property('ADBE Vector Group Opacity').setValue(st.op); if (st.sc !== undefined) T.property('ADBE Vector Scale').setValue([st.sc, st.sc]);
    this.ng = gi; return this;
  };
  /* property inside shape group n (1 = first added). what: size round path start end offset color fill width opacity gpos gscale grot gop */
  var SP = { size: ['ADBE Vector Shape - Rect', 'ADBE Vector Rect Size'], round: ['ADBE Vector Shape - Rect', 'ADBE Vector Rect Roundness'], rpos: ['ADBE Vector Shape - Rect', 'ADBE Vector Rect Position'], esize: ['ADBE Vector Shape - Ellipse', 'ADBE Vector Ellipse Size'], path: ['ADBE Vector Shape - Group', 'ADBE Vector Shape'], start: ['ADBE Vector Filter - Trim', 'ADBE Vector Trim Start'], end: ['ADBE Vector Filter - Trim', 'ADBE Vector Trim End'], offset: ['ADBE Vector Filter - Trim', 'ADBE Vector Trim Offset'], stroke: ['ADBE Vector Graphic - Stroke', 'ADBE Vector Stroke Color'], width: ['ADBE Vector Graphic - Stroke', 'ADBE Vector Stroke Width'], fill: ['ADBE Vector Graphic - Fill', 'ADBE Vector Fill Color'], fop: ['ADBE Vector Graphic - Fill', 'ADBE Vector Fill Opacity'] };
  var SG = { gpos: 'ADBE Vector Position', gscale: 'ADBE Vector Scale', grot: 'ADBE Vector Rotation', gop: 'ADBE Vector Group Opacity', ganchor: 'ADBE Vector Anchor' };
  P.sp = function (what, n) { var g = this.root().property(n || 1); if (!g) throw new Error('no shape group ' + n); if (SG[what]) return g.property('ADBE Vector Transform Group').property(SG[what]); var d = SP[what], q; if (!d) throw new Error('unknown shape property ' + what); if ((what === 'start' || what === 'end' || what === 'offset') && !g.property('ADBE Vectors Group').property(d[0])) { g.property('ADBE Vectors Group').addProperty(d[0]); g = this.root().property(n || 1); var c = g.property('ADBE Vectors Group'), i, at = 1; for (i = 1; i <= c.numProperties; i++) if (/Shape - /.test(c.property(i).matchName)) at = i + 1; if (at < c.numProperties) c.property(c.numProperties).moveTo(at); g = this.root().property(n || 1); } q = g.property('ADBE Vectors Group').property(d[0]); if (!q) throw new Error('shape group ' + (n || 1) + ' has no ' + d[0]); return q.property(d[1]); };
  P.shape = function (what, K, n) { var i, q = []; if (!(isArr(K)) || !(isArr(K[0]))) { this.sp(what, n).setValue((what === 'fill' || what === 'stroke') ? G.hex(K) : K); return this; } for (i = 0; i < K.length; i++) { var v = K[i][1]; if (what === 'fill' || what === 'stroke') v = G.hex(v).concat(1); if (what === 'gscale' && !(isArr(v))) v = [v, v]; q.push([K[i][0], v, K[i][2]]); } G.keys(this.sp(what, n), q); return this; };
  /* draw a line on: trim paths 0 to 100 */
  P.draw = function (t, dur, ease, n) { return this.shape('end', [[t, 0], [t + dur, 100, ease || 'io']], n); };
  P.undraw = function (t, dur, ease, n) { return this.shape('start', [[t, 0], [t + dur, 100, ease || 'io']], n); };
  P.morph = function (K, n) { return this.shape('path', K, n); };

  /* ---- entrances and exits for any layer ---- */
  P.enter = function (kind, t, dur, o) {
    o = o || {}; dur = dur || 0.7; var d = opt(o, 'd', 80), e = o.ease || 'out', p = this.at0('pos'), z = p[2] || 0, s = this.at0('scale'), op = this.at0('op');
    if (kind !== 'none') this.life(t, null);
    if (kind === 'fade') this.anim('op', [[t, 0], [t + dur, op, 'outSoft']]);
    if (kind === 'rise' || kind === 'drop' || kind === 'left' || kind === 'right') { var v = { rise: [0, d], drop: [0, -d], left: [d, 0], right: [-d, 0] }[kind]; this.anim('pos', [[t, [p[0] + v[0], p[1] + v[1], z]], [t + dur, [p[0], p[1], z], e]]); this.anim('op', [[t, 0], [t + dur * 0.55, op, 'outSoft']]); }
    if (kind === 'pop') { var f = opt(o, 'from', 0); this.anim('scale', [[t, [s[0] * f / 100, s[1] * f / 100, 100]], [t + dur, s, 'back']]); }
    if (kind === 'zoom') { var g = opt(o, 'from', 130); this.anim('scale', [[t, [s[0] * g / 100, s[1] * g / 100, 100]], [t + dur, s, e]]); this.anim('op', [[t, 0], [t + dur * 0.5, op, 'outSoft']]); }
    if (kind === 'blur') { this.anim('op', [[t, 0], [t + dur * 0.7, op, 'outSoft']]); this.blur([[t, opt(o, 'amount', 40)], [t + dur, 0, 'out']]); this.anim('scale', [[t, [s[0] * 1.06, s[1] * 1.06, 100]], [t + dur, s, 'out']]); }
if (kind === 'wipe') { var bx = this.box(), sd = opt(o, 'side', 'left'), pd = opt(o, 'pad', this.size ? this.size * 0.2 : 4), X = bx[0] - pd, Y = bx[1] - pd, WW = bx[2] + pd * 2, HH = bx[3] + pd * 2, r0 = { left: [X, Y, 1, HH], right: [X + WW, Y, 1, HH], top: [X, Y, WW, 1], bottom: [X, Y + HH, WW, 1], middle: [X + WW / 2, Y, 1, HH] }[sd], rr = opt(o, 'r', 0); this.maskShape(G.rrect(r0[0], r0[1], r0[2], r0[3], Math.min(rr, 0.4)), { feather: opt(o, 'feather', 0), keys: [[t, G.rrect(r0[0], r0[1], r0[2], r0[3], rr ? 0.4 : 0)], [t + dur, G.rrect(X, Y, WW, HH, rr), e]] }); }
    return this;
  };
  P.leave = function (kind, t, dur, o) {
    o = o || {}; dur = dur || 0.4; var d = opt(o, 'd', 80), e = o.ease || 'in', p = this.at0('pos'), z = p[2] || 0, s = this.at0('scale'), op = this.at0('op');
    if (kind === 'fade' || kind === 'rise' || kind === 'drop' || kind === 'left' || kind === 'right' || kind === 'blur') this.anim('op', [[t, op], [t + dur, 0, 'ioSoft']]);
    if (kind === 'rise' || kind === 'drop' || kind === 'left' || kind === 'right') { var v = { rise: [0, -d], drop: [0, d], left: [-d, 0], right: [d, 0] }[kind]; this.anim('pos', [[t, [p[0], p[1], z]], [t + dur, [p[0] + v[0], p[1] + v[1], z], e]]); }
    if (kind === 'pop') this.anim('scale', [[t, s], [t + dur, [0, 0, 100], 'in']]);
    if (kind === 'blur') this.blur([[t, 0], [t + dur, opt(o, 'amount', 40), 'in']]);
    if (kind === 'zoom') { this.anim('scale', [[t, s], [t + dur, [s[0] * opt(o, 'to', 160) / 100, s[1] * opt(o, 'to', 160) / 100, 100], 'in']]); this.anim('op', [[t, op], [t + dur, 0, 'ioSoft']]); }
    if (this.layer.outPoint > t + dur + 0.05) this.layer.outPoint = t + dur + 1 / FILM.fps;
    return this;
  };

  /* ================= text ================= */
  P.doc = function () { return this.layer.property('ADBE Text Properties').property('ADBE Text Document'); };
  /* selector value recipe: "Ramp Up" with the offset travelling -W..100, or word index keys tied to a voice */
  var BY = { 'char': 1, glyph: 2, word: 3, line: 4 };
  function animator(self, name, props) {
    var an = self.layer.property('ADBE Text Properties').property('ADBE Text Animators'); an.addProperty('ADBE Text Animator'); var ai = an.numProperties; an.property(ai).name = name;
    function A() { return self.layer.property('ADBE Text Properties').property('ADBE Text Animators').property(ai); }
    A().property('ADBE Text Selectors').addProperty('ADBE Text Selector');
    for (var k in props) { A().property('ADBE Text Animator Properties').addProperty(k); var q = A().property('ADBE Text Animator Properties'); q.property(q.numProperties).setValue(props[k]); }
    return A;
  }
  P.count = function (by) { var s = this.str.replace(/[\r\n]+/g, ' '), a; if (by === 'line') return this.str.split('\r').length; if (by === 'word') { a = s.split(' '); var n = 0; for (var i = 0; i < a.length; i++) if (a[i].length) n++; return n; } return s.replace(/ /g, '').length; };
  var STYLE = {
    fade: function (z) { return { 'ADBE Text Opacity': 0 }; },
    blur: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Blur': [z * 0.28, z * 0.28] }; },
    rise: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [0, z * 0.55, 0] }; },
    riseblur: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [0, z * 0.4, 0], 'ADBE Text Blur': [z * 0.16, z * 0.16] }; },
    drop: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [0, -z * 0.55, 0] }; },
    up: function (z) { return { 'ADBE Text Position 3D': [0, z * 1.25, 0] }; }, /* use with clip:true */
    scale: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Scale 3D': [0, 0, 100] }; },
    side: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [z * 0.6, 0, 0], 'ADBE Text Blur': [z * 0.3, 0] }; },
    wide: function (z) { return { 'ADBE Text Opacity': 0, 'ADBE Text Tracking Amount': 40 }; },
    type: function (z) { return { 'ADBE Text Opacity': 0 }; }
  };
  /* reveal: {by:'word', style:'blur', t:0, each:0.08, dur:0.5}  or {times:[t0,t1,...]} one time per word, from the voice */
  P.reveal = function (o) { return this.sel(o, false); };
  P.hide = function (o) { return this.sel(o, true); };
  P.sel = function (o, out) {
    var by = o.by || 'word', n = this.count(by), t = o.t || 0, dur = o.dur || 0.55, each = opt(o, 'each', by === 'word' ? 0.09 : 0.03), z = this.size, i, A, st = o.style || 'blur';
    A = animator(this, (out ? 'out ' : 'in ') + st, o.props || STYLE[st](z)); if (st === 'type') { dur = 0.001; }
    function S() { return A().property('ADBE Text Selectors').property(1); }
    var adv = S().property('ADBE Text Range Advanced');
    if (o.times || st === 'type') {
      var T = o.times ? o.times.slice(0) : []; if (!o.times) for (i = 0; i < n; i++) T.push(t + i * each);
      if (T.length !== n) throw new Error('"' + this.str + '" has ' + n + ' ' + by + 's but ' + T.length + ' times');
      sub(adv, 'ADBE Text Range Units', 1).setValue(2); sub(adv, 'ADBE Text Range Type2', 2).setValue(BY[by === 'char' ? 'glyph' : by]);
      var K = [[T[0], 0]], fr = 1 / FILM.fps; for (i = 0; i < n; i++) { var next = (i < n - 1) ? T[i + 1] : 1e9, d = (st === 'type') ? fr : Math.max(2 * fr, Math.min(dur, next - T[i] - fr)); if (i > 0 && T[i] > K[K.length - 1][0] + fr) K.push([T[i], i, 'hold']); K.push([K[K.length - 1][0] + d, i + 1, (st === 'type') ? 'hold' : 'out']); }
      if (st === 'type') { K = [[Math.max(0, T[0] - fr), 0]]; for (i = 0; i < n; i++) { var tk = Math.max(Math.round(T[i] * FILM.fps), Math.round(K[0][0] * FILM.fps) + 1) / FILM.fps, lk = K[K.length - 1]; if (K.length > 1 && Math.abs(lk[0] - tk) < 0.5 * fr) lk[1] = i + 1; else K.push([tk, i + 1, 'hold']); } }
      G.keys(S().property(out ? 'ADBE Text Index End' : 'ADBE Text Index Start'), K); if (out) S().property('ADBE Text Index Start').setValue(0); this.life(out ? null : (this.lifeSet ? null : T[0]), null);
    } else {
      sub(adv, 'ADBE Text Range Type2', 2).setValue(BY[by === 'char' ? 'glyph' : by]);
      var total = (n - 1) * each + dur, W = Math.max(8, Math.min(100, 100 * dur / Math.max(0.001, total - dur + each)));
      sub(adv, 'ADBE Text Range Shape', 5).setValue(out ? 3 : 2);
      sub(adv, 'ADBE Text Levels Min Ease', 8).setValue(out ? 0 : 80); sub(adv, 'ADBE Text Levels Max Ease', 7).setValue(out ? 80 : 0);
      if (o.random) { sub(adv, 'ADBE Text Randomize Order', 9).setValue(1); }
      S().property('ADBE Text Percent Start').setValue(0); S().property('ADBE Text Percent End').setValue(W);
      G.keys(S().property('ADBE Text Percent Offset'), [[t, -W], [t + total, 100, o.ease || 'drift']]);
      if (!out) this.life(t, null);
    }
    if (o.clip) { var r = this.box(), pad = z * 0.08; this.mask(r[0] - z, r[1] - pad, r[2] + 2 * z, r[3] + pad * 2.2); }
    if (out && o.end !== false && this.layer.outPoint > t + 5) this.life(null, t + (n - 1) * each + dur + 0.1);
    return this;
  };
  /* recolour words while they are spoken / a wave of colour through the letters */
  P.tone = function (color, words, t, dur) { var A = animator(this, 'colour', { 'ADBE Text Fill Color': G.hex(color).concat(1) }), S = A().property('ADBE Text Selectors').property(1), adv = S.property('ADBE Text Range Advanced'); sub(adv, 'ADBE Text Range Units', 1).setValue(2); sub(adv, 'ADBE Text Range Type2', 2).setValue(3); S.property('ADBE Text Index Start').setValue(words[0]); if (t === undefined) S.property('ADBE Text Index End').setValue(words[1]); else G.keys(S.property('ADBE Text Index End'), [[t, words[0]], [t + (dur || 0.3), words[1], 'out']]); return this; };
  P.tracking = function (K) { var A = animator(this, 'tracking', { 'ADBE Text Tracking Amount': 0 }); G.keys(A().property('ADBE Text Animator Properties').property(1), K); return this; };
  /* text on a curve. shape = MG.arcShape(...) or any open Shape; margin animates along it */
  P.onPath = function (sh, margin) { this.maskShape(sh, { none: true }); var g = this.layer.property('ADBE Text Properties').property('ADBE Text Path Options'); g.property('ADBE Text Path').setValue(1); g = this.layer.property('ADBE Text Properties').property('ADBE Text Path Options'); if (isArr(margin)) G.keys(g.property('ADBE Text First Margin'), margin); else if (margin) g.property('ADBE Text First Margin').setValue(margin); return this; };
  /* change the words at given times (hold keys) */
  P.words = function (K) { var i, q = [], p = this.doc(); for (i = 0; i < K.length; i++) { var d = p.value; d.text = String(K[i][1]).replace(/\n/g, '\r'); q.push([K[i][0], d]); } G.keys(p, q); return this; };

  /* ================= scenes ================= */
  function Scene(comp, t0, dur, name) { this.comp = comp; this.t0 = t0; this.dur = dur; this.name = name; this.W = comp.width; this.H = comp.height; this.w = comp.width; this.h = comp.height; this.is3d = false; this.wl = null; }
  var Q = Scene.prototype;
  /* turn film time (voice, music) into this scene's time */
  Q.at = function (filmTime) { return filmTime - this.t0; };
  Q.fin = function (l, o, flat) { l.startTime = 0; var w = new L(l, this); if (this.is3d && !flat && !(o && o.flat)) l.threeDLayer = true; l.motionBlur = true; if (o) { if (o.name) l.name = o.name; if (o.x !== undefined || o.y !== undefined) w.pos(opt(o, 'x', 0), opt(o, 'y', 0), opt(o, 'z', 0)); if (o.parent) l.setParentWithJump(o.parent.layer); if (o.op !== undefined) w.op(o.op); if (o.rot) w.rot(o.rot); if (o.scale !== undefined) w.scale(o.scale); if (o.blend) w.blend(o.blend); if (o['in'] !== undefined) w.life(o['in'], null); if (o.out) w.life(null, o.out); } return w; };
  Q.solid = function (c, o) { return this.fin(this.comp.layers.addSolid(G.hex(c), opt(o, 'name', 'fill'), Math.round(opt(o, 'w', this.W)), Math.round(opt(o, 'h', this.H)), 1), o || {}, true); };
  /* background: colour, or gradient {a,b,angle} / {a,b,radial:true,x,y,size} */
  Q.bg = function (c, o) { var s = this.solid((typeof c === 'string') ? c : c.a, { name: 'background' }), W = this.W, H = this.H; if (typeof c !== 'string') { if (c.radial) { var x = opt(c, 'x', W / 2), y = opt(c, 'y', H / 2); s.fx('ramp', { a: [x, y], ca: c.a, b: [x + opt(c, 'size', Math.max(W, H) * 0.75), y], cb: c.b, radial: 2, scatter: 20 }); } else { var g = opt(c, 'angle', 90) * PI / 180, h = Math.abs(Math.cos(g)) * W / 2 + Math.abs(Math.sin(g)) * H / 2; s.fx('ramp', { a: [W / 2 - Math.cos(g) * h, H / 2 - Math.sin(g) * h], ca: c.a, b: [W / 2 + Math.cos(g) * h, H / 2 + Math.sin(g) * h], cb: c.b, radial: 1, scatter: 20 }); } } s.layer.motionBlur = false; return s; };
  Q.nul = function (x, y, o) { var l = this.comp.layers.addNull(this.comp.duration); l.name = opt(o, 'name', 'control'); o = o || {}; o.x = x; o.y = y; var w = this.fin(l, o); l.motionBlur = false; return w; };
  Q.shape = function (o) { var l = this.comp.layers.addShape(); l.name = opt(o, 'name', 'shape'); var w = this.fin(l, { x: opt(o, 'x', this.W / 2), y: opt(o, 'y', this.H / 2), z: opt(o, 'z', 0), parent: o && o.parent, op: o && o.op, rot: o && o.rot, scale: o && o.scale, blend: o && o.blend, flat: o && o.flat }); w.isVec = true; return w; };
  Q.rect = function (w, h, o) { return this.shape(o).add({ rect: [w, h, opt(o, 'r', 0)] }, o2(o)); };
  Q.oval = function (w, h, o) { return this.shape(o).add({ ellipse: [w, h] }, o2(o)); };
  Q.path = function (sh, o) { return this.shape(o).add({ path: sh }, o2(o)); };
  Q.line = function (pts, o) { return this.shape(merge({ x: 0, y: 0 }, o)).add({ path: G.poly(pts, false, opt(o, 'smooth', 0)) }, o2(o)); };
  function o2(o) { var r = {}, k, a = ['fill', 'stroke', 'sw', 'cap', 'fop', 'sop', 'trim', 'dash', 'evenodd']; for (k = 0; k < a.length; k++) if (o && o[a[k]] !== undefined) r[a[k]] = o[a[k]]; return r; }
  function merge(a, b) { var r = {}, k; for (k in a) r[k] = a[k]; for (k in b) r[k] = b[k]; return r; }
  G.merge = merge;
  /* vector art from svg.py: MG.ART[name] = {w,h,items:[{d:[[v,i,o,closed],..],fill,stroke,sw,...}]}. size = width in px */
  Q.svg = function (name, o) { var a = G.ART[name]; if (!a) throw new Error('no vector art "' + name + '": run svg.py first'); var w = this.shape(merge({ name: name }, o)), k = opt(o, 'w', a.w) / a.w, i, j; for (i = a.items.length - 1; i >= 0; i--) { var it = a.items[i], g = []; for (j = 0; j < it.d.length; j++) { var s = new Shape(), q = it.d[j]; s.vertices = scl(q[0], k, a.w / 2, a.h / 2); s.inTangents = scl(q[1], k, 0, 0); s.outTangents = scl(q[2], k, 0, 0); s.closed = q[3]; g.push({ path: s }); } var st = { evenodd: it.evenodd }; if (it.fill) st.fill = (o && o.fill) ? o.fill : it.fill; if (it.stroke) { st.stroke = (o && o.stroke) ? o.stroke : it.stroke; st.sw = opt(o, 'sw', it.sw * k); } if (it.fop !== undefined) st.fop = it.fop; w.add(g, st); } return w; };
  function scl(a, k, cx, cy) { var r = [], i; for (i = 0; i < a.length; i++) r.push([(a[i][0] - cx) * k, (a[i][1] - cy) * k]); return r; }
  G.ART = {};
  /* text. o: font (PostScript name or role), size, color, x, y, align left|center|right, track, lead, upper, max (shrinks to this width), wrap (breaks lines), ay ('mid' | 'base') */
  Q.text = function (str, o) {
    o = o || {}; str = String(str).replace(/\n/g, '\r'); var l = this.comp.layers.addText(str), w = this.fin(l, null); w.isVec = true; if (o.flat) l.threeDLayer = false; w.str = str; w.size = o.size || 80; w.isText = true;
    var p = w.doc(), d = p.value, font = FILM.fonts[o.font || 'main'] || o.font; if (!font) throw new Error('no font role "' + (o.font || 'main') + '"');
    d.font = font; d.fontSize = w.size; d.applyFill = !o.outline; d.applyStroke = !!o.outline; if (o.outline) { d.strokeColor = G.hex(o.color || '#ffffff'); d.strokeWidth = o.outline; } else d.fillColor = G.hex(o.color || '#ffffff'); d.tracking = opt(o, 'track', 0); d.leading = Math.round(w.size * opt(o, 'lead', 1.05) * 10) / 10; var al = o.align || 'center'; d.justification = (al === 'left') ? ParagraphJustification.LEFT_JUSTIFY : ((al === 'right') ? ParagraphJustification.RIGHT_JUSTIFY : ParagraphJustification.CENTER_JUSTIFY); d.text = str; p.setValue(d);
    var r = l.sourceRectAtTime(0, false), i;
    if (o.wrap && r.width > o.wrap) { var ws = str.replace(/\r/g, ' ').split(' '), cur = '', out = ''; for (i = 0; i < ws.length; i++) { var test = cur ? cur + ' ' + ws[i] : ws[i]; d.text = test; p.setValue(d); if (cur && l.sourceRectAtTime(0, false).width > o.wrap) { out += (out ? '\r' : '') + cur; cur = ws[i]; } else cur = test; } out += (out ? '\r' : '') + cur; d.text = out; w.str = out; p.setValue(d); r = l.sourceRectAtTime(0, false); }
    if (o.max && r.width > o.max) { w.size = Math.floor(w.size * o.max / r.width); d.fontSize = w.size; d.leading = Math.round(w.size * opt(o, 'lead', 1.05) * 10) / 10; p.setValue(d); r = l.sourceRectAtTime(0, false); }
    l.name = o.name || str.replace(/\r/g, ' ').substr(0, 40); FILM.widths.push([font, str, w.size, r.width]);
    if (o.ay !== 'base') { var nl = w.str.split('\r').length, cap = w.size * 0.72, top = -cap, bot = (nl - 1) * d.leading; w.tr('anchor').setValue([0, (top + bot) / 2, 0]); }
    w.pos(opt(o, 'x', this.W / 2), opt(o, 'y', this.H / 2), opt(o, 'z', 0)); if (o.parent) l.setParentWithJump(o.parent.layer); if (o.op !== undefined) w.op(o.op); if (o.rot) w.rot(o.rot); if (o.blend) w.blend(o.blend); if (o['in'] !== undefined) { w.life(o['in'], null); w.lifeSet = true; } if (o.out) w.life(null, o.out);
    w.w = r.width; w.h = r.height; w.left = r.left; return w;
  };
  Q.image = function (file, o) { o = o || {}; var it = G.asset(file, o.seq), l = this.comp.layers.add(it); l.name = o.name || file.replace(/^.*\//, '').replace(/\.\w+$/, ''); var w = this.fin(l, merge({ x: this.W / 2, y: this.H / 2 }, o)), k = 100; if (o.cover) k = 100 * Math.max(o.cover[0] / it.width, o.cover[1] / it.height); else if (o.w) k = 100 * o.w / it.width; else if (o.h) k = 100 * o.h / it.height; k = k * opt(o, 'scale', 100) / 100; w.scale(k); w.w = it.width * k / 100; w.h = it.height * k / 100; w.k = k; return w; };
  /* a composition inside this one: s.comp2('card',800,600,3,function(c){...}) */
  Q.precomp = function (name, w, h, o, fn) { var c = app.project.items.addComp(name, Math.round(w), Math.round(h), 1, opt(o, 'dur', this.comp.duration), FILM.fps); setupComp(c); c.parentFolder = FILM.folder; var s = new Scene(c, this.t0 + opt(o, 't', 0), c.duration, name); if (fn) fn(s); var l = this.comp.layers.add(c); l.name = name; var W = this.fin(l, merge({ x: this.W / 2, y: this.H / 2 }, o)); if (o && o.t) { l.startTime = o.t; } if (o && o.collapse) l.collapseTransformation = true; W.inner = s; W.w = w; W.h = h; return W; };
  Q.again = function (pre, o) { var l = this.comp.layers.add(pre.inner.comp); return this.fin(l, merge({ x: this.W / 2, y: this.H / 2, name: pre.layer.name + ' copy' }, o)); };
  /* adjustment layer */
  Q.adjust = function (name) { var w = this.solid('#808080', { name: name || 'adjust' }); w.layer.adjustmentLayer = true; w.layer.motionBlur = false; return w; };
  Q.grain = function (amt) { var a = this.adjust('grain'); a.fx('noise', { amount: amt || 4, rgb: 0, clip: 1 }); return a; };
  Q.vignette = function (color, strength, o) { var W = this.W, H = this.H, s = this.solid(color || '#000000', { name: 'vignette' }); s.layer.motionBlur = false; s.maskShape(G.ellipseShape(W / 2, H / 2, W * opt(o, 'rx', 0.62), H * opt(o, 'ry', 0.6)), { feather: Math.min(W, H) * 0.7 }); s.layer.property('ADBE Mask Parade').property(1).inverted = true; s.op(strength || 40); return s; };

  /* ---- camera. All layers added after this are 3D. Rig: null "CAMERA" holds the moves, the camera is its child ---- */
  Q.camera = function (o) {
    o = o || {}; this.is3d = true; var W = this.W, H = this.H, zoom = opt(o, 'zoom', Math.max(W, H) * 1.1), c = this.comp.layers.addCamera('Camera', [W / 2, H / 2]); c.startTime = 0; c.autoOrient = AutoOrientType.NO_AUTO_ORIENT;
    var n = this.comp.layers.addNull(this.comp.duration); n.name = 'CAMERA'; n.startTime = 0; n.threeDLayer = true; n.property('ADBE Transform Group').property('ADBE Position').setValue([W / 2, H / 2, 0]);
    var sh = this.comp.layers.addNull(this.comp.duration); sh.name = 'CAMERA hand'; sh.startTime = 0; sh.threeDLayer = true; sh.setParentWithJump(n); sh.property('ADBE Transform Group').property('ADBE Position').setValue([0, 0, 0]); c.setParentWithJump(sh);
    c.property('ADBE Transform Group').property('ADBE Position').setValue([0, 0, -zoom]); var co = c.property('ADBE Camera Options Group'); co.property('ADBE Camera Zoom').setValue(zoom);
    var cam = { layer: c, rig: new L(n, this), hand: new L(sh, this), zoom: zoom, s: this, K: [] };
    /* states: x,y,z = the point the camera looks at and turns around, push = closer to that point (px, 0 = 1:1), rx, ry, rz = tilt. [[t,{..},ease],..]; missing values carry over */
    cam.move = function (K) { var i, k, a = ['pos', 'rx', 'ry', 'rz'], cur = { x: W / 2, y: H / 2, z: 0, push: 0, rx: 0, ry: 0, rz: 0 }, out = { pos: [], rx: [], ry: [], rz: [] }, D = [], use = { push: false, rx: false, ry: false, rz: false }; for (i = 0; i < K.length; i++) { var v = K[i][1]; for (k in v) { if (cur[k] === undefined) throw new Error('camera has no "' + k + '"'); cur[k] = v[k]; } out.pos.push([K[i][0], [cur.x, cur.y, cur.z], K[i][2]]); D.push([K[i][0], [0, 0, cur.push - zoom], K[i][2]]); if (cur.push) use.push = true; for (k = 1; k < 4; k++) { out[a[k]].push([K[i][0], cur[a[k]], K[i][2]]); if (cur[a[k]] !== 0) use[a[k]] = true; } } this.rig.anim('pos', out.pos); if (use.push) G.keys(c.property('ADBE Transform Group').property('ADBE Position'), D); if (use.rx) this.rig.anim('rx', out.rx); if (use.ry) this.rig.anim('ry', out.ry); if (use.rz) this.rig.anim('rz', out.rz); this.K = K; return this; };
    /* framing: distance the camera must push so that a thing of width w fills f of the frame */
    cam.fit = function (w, f) { return zoom - zoom * w / (W * (f || 0.8)); };
    cam.handheld = function (amt) { amt = amt || 6; this.hand.expr('pos', 'var t=time; [value[0]+Math.sin(t*1.7)*' + amt + '+Math.sin(t*2.9+1)*' + (amt * 0.4) + ', value[1]+Math.cos(t*1.3+0.5)*' + (amt * 0.8) + ', value[2]]'); this.hand.expr('rz', 'value+Math.sin(time*1.1)*' + (amt * 0.03)); return this; };
    /* depth of field. K: [[t, distance in front of the focus plane z=0], ..] */
    cam.focus = function (K, aperture) { var q = [], i, op2 = c.property('ADBE Camera Options Group'); op2.property('ADBE Camera Depth of Field').setValue(1); op2.property('ADBE Camera Aperture').setValue(aperture || 60); for (i = 0; i < K.length; i++) q.push([K[i][0], zoom + K[i][1], K[i][2]]); G.keys(op2.property('ADBE Camera Focus Distance'), q); return this; };
    this.cam = cam; return cam;
  };

  /* flat camera: a null that everything else is parented to. states {x,y,zoom,rot}: the point (x,y) sits in the middle of the frame at that zoom.
     Make it first, then create layers with {parent: world}. */
  Q.world = function (K, o) { var n = this.nul(this.W / 2, this.H / 2, { name: 'WORLD' }), i, k, cur = { x: this.W / 2, y: this.H / 2, zoom: 1, rot: 0 }, A = [], S = [], R = []; for (i = 0; i < K.length; i++) { for (k in K[i][1]) { if (cur[k] === undefined) throw new Error('world has no "' + k + '"'); cur[k] = K[i][1][k]; } A.push([K[i][0], [cur.x, cur.y, 0], K[i][2]]); S.push([K[i][0], cur.zoom * 100, K[i][2]]); R.push([K[i][0], cur.rot, K[i][2]]); } n.anim('anchor', A, o); n.anim('scale', S); n.anim('rot', R); return n; };

  /* ================= geometry ================= */
  /* length of a Shape, and the point + angle at a length */
  G.walk = function (sh, at) { var n = sh.vertices.length, i, k, L = 0, m = sh.closed ? n : n - 1, last = sh.vertices[0], p, ang = 0; for (i = 0; i < m; i++) { var a = sh.vertices[i], b = sh.vertices[(i + 1) % n], o = sh.outTangents[i], q = sh.inTangents[(i + 1) % n]; for (k = 1; k <= 24; k++) { var u = k / 24, c = 1 - u; p = [c * c * c * a[0] + 3 * c * c * u * (a[0] + o[0]) + 3 * c * u * u * (b[0] + q[0]) + u * u * u * b[0], c * c * c * a[1] + 3 * c * c * u * (a[1] + o[1]) + 3 * c * u * u * (b[1] + q[1]) + u * u * u * b[1]]; var d = dist(last, p); if (d > 1e-6) ang = Math.atan2(p[1] - last[1], p[0] - last[0]) * 180 / PI; if (at !== undefined && L + d >= at) { var f = (at - L) / Math.max(1e-6, d); return { x: last[0] + (p[0] - last[0]) * f, y: last[1] + (p[1] - last[1]) * f, angle: ang, length: L }; } L += d; last = p; } } return { x: last[0], y: last[1], angle: ang, length: L }; };
  G.len = function (sh) { return G.walk(sh).length; };
  /* the same curve scaled around c so that it has length L */
  G.fitLen = function (sh, L, c) { var k = L / G.len(sh), f = function (a, z) { var r = [], i; for (i = 0; i < a.length; i++) r.push([(a[i][0] - (z ? 0 : c[0])) * k + (z ? 0 : c[0]), (a[i][1] - (z ? 0 : c[1])) * k + (z ? 0 : c[1])]); return r; }; return G.mk(f(sh.vertices), f(sh.inTangents, 1), f(sh.outTangents, 1), sh.closed); };
  G.mk = function (v, i, o, closed) { var s = new Shape(); s.vertices = v; s.inTangents = i; s.outTangents = o; s.closed = !!closed; return s; };
  /* polyline; smooth 0..1 rounds it into a flowing curve */
  G.poly = function (pts, closed, smooth) { var n = pts.length, i, I = [], O = [], k = (smooth || 0) / 3; for (i = 0; i < n; i++) { var a = pts[closed ? (i - 1 + n) % n : Math.max(0, i - 1)], b = pts[closed ? (i + 1) % n : Math.min(n - 1, i + 1)], dx = (b[0] - a[0]) * k * 0.5 * 2 / 2, dy = (b[1] - a[1]) * k * 0.5 * 2 / 2; I.push([-dx, -dy]); O.push([dx, dy]); } return G.mk(pts, I, O, closed); };
  G.ellipseShape = function (cx, cy, rx, ry) { var k = 0.5523; ry = ry || rx; return G.mk([[cx, cy - ry], [cx + rx, cy], [cx, cy + ry], [cx - rx, cy]], [[-rx * k, 0], [0, -ry * k], [rx * k, 0], [0, ry * k]], [[rx * k, 0], [0, ry * k], [-rx * k, 0], [0, -ry * k]], true); };
  G.rrect = function (x, y, w, h, r) { r = Math.min(r || 0, w / 2, h / 2); var k = r * 0.5523, z = [0, 0]; if (!r) return G.mk([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], [z, z, z, z], [z, z, z, z], true); return G.mk([[x + r, y], [x + w - r, y], [x + w, y + r], [x + w, y + h - r], [x + w - r, y + h], [x + r, y + h], [x, y + h - r], [x, y + r]], [[-k, 0], z, [0, -k], z, [k, 0], z, [0, k], z], [z, [k, 0], z, [0, k], z, [-k, 0], z, [0, -k]], true); };
  /* open arc, angles in degrees, 0 = right, clockwise */
  G.arcShape = function (cx, cy, r, a0, a1) { var n = Math.max(2, Math.ceil(Math.abs(a1 - a0) / 45) + 1), st = (a1 - a0) / (n - 1) * PI / 180, k = 4 / 3 * Math.tan(st / 4) * r, v = [], I = [], O = [], i; for (i = 0; i < n; i++) { var a = a0 * PI / 180 + st * i, c = Math.cos(a), s = Math.sin(a); v.push([cx + c * r, cy + s * r]); I.push([s * k, -c * k]); O.push([-s * k, c * k]); } I[0] = [0, 0]; O[n - 1] = [0, 0]; return G.mk(v, I, O, false); };
  /* morph family: all have the same number of points, so any one turns cleanly into any other */
  G.form = function (kind, r, o) {
    var N = 48, v = [], I = [], O = [], i, a, q, pt = [], w = opt(o, 'w', r), h = opt(o, 'h', r), sd = opt(o, 'seed', 1), pet = opt(o, 'petals', 8);
    for (i = 0; i < N; i++) { a = i / N * 2 * PI - PI / 2; var c = Math.cos(a), s = Math.sin(a);
      if (kind === 'circle') pt.push([c * w, s * h]);
      else if (kind === 'flower') { q = r * (0.86 + 0.14 * Math.cos(pet * (a + PI / 2))); pt.push([c * q, s * q]); }
      else if (kind === 'blob') { q = r * (1 + 0.16 * Math.sin(2 * a + sd) + 0.1 * Math.sin(3 * a + sd * 2.1) + 0.05 * Math.cos(5 * a + sd)); pt.push([c * q, s * q]); }
      else if (kind === 'star') { q = Math.pow(Math.pow(Math.abs(c), 0.55) + Math.pow(Math.abs(s), 0.55), -1 / 0.55) * r; pt.push([c * q, s * q]); }
      else { /* superellipse: square (rounded), capsule w x h */ var rr = opt(o, 'r', (kind === 'capsule') ? Math.min(w, h) : r * 0.24), ax = w - rr, ay = h - rr, L4 = 4 * (ax + ay) + 2 * PI * rr, d = ((i / N) * L4 + ax * 0) % L4, seg = [[ax, 0], [0, 1], [2 * ay, 0], [0, 2], [2 * ax, 0], [0, 3], [2 * ay, 0], [0, 4], [ax, 0]], x = 0, y = -h, dir = 0, j;
        for (j = 0; j < 9; j++) { if (j % 2 === 0) { var len = seg[j][0], u = Math.min(d, len), D = [[1, 0], [0, 1], [-1, 0], [0, -1], [1, 0]][j / 2]; x += D[0] * u; y += D[1] * u; d -= u; if (d <= 1e-9) break; } else { var ql = PI / 2 * rr, u2 = Math.min(d, ql), f = u2 / Math.max(1e-9, rr), b0 = (seg[j][1] - 2) * PI / 2, cx = x - Math.cos(b0) * rr, cy = y - Math.sin(b0) * rr; x = cx + Math.cos(b0 + f) * rr; y = cy + Math.sin(b0 + f) * rr; d -= u2; if (d <= 1e-9) break; } } pt.push([x, y]); } }
    var ro = opt(o, 'turn', 0) * PI / 180; for (i = 0; i < N; i++) if (ro) pt[i] = [pt[i][0] * Math.cos(ro) - pt[i][1] * Math.sin(ro), pt[i][0] * Math.sin(ro) + pt[i][1] * Math.cos(ro)];
    for (i = 0; i < N; i++) { var A = pt[(i - 1 + N) % N], B = pt[(i + 1) % N], tx = (B[0] - A[0]) / 6, ty = (B[1] - A[1]) / 6; I.push([-tx, -ty]); O.push([tx, ty]); } return G.mk(pt, I, O, true); };

  /* ================= film ================= */
  function setupComp(c) { c.motionBlur = true; c.shutterAngle = 200; c.shutterPhase = -100; }
  G.asset = function (file, seq) {
    var A = FILM.assets; if (A[file]) return A[file]; var f = new File(FILM.root + '/assets/' + file); if (!f.exists) throw new Error('missing file: assets/' + file);
    var io = new ImportOptions(f); if (seq) { io.sequence = true; io.forceAlphabetical = false; } var it = app.project.importFile(io); if (seq) { it.mainSource.conformFrameRate = (seq === true) ? 30 : seq; it.mainSource.loop = 60; } try { if (/\.png$/i.test(file) && it.mainSource.hasAlpha) it.mainSource.alphaMode = AlphaMode.STRAIGHT; } catch (e) {} it.parentFolder = FILM.afolder; A[file] = it; return it; };
  function Film(o) { var k; this.o = o; this.fps = o.fps || 30; this.w = o.w; this.h = o.h; this.dur = o.dur; this.fonts = o.fonts || {}; this.assets = {}; this.widths = []; this.root = o.root || (new File($.fileName)).parent.fsName; this.scenes = []; }
  G.film = function (o) {
    var f = new Film(o); FILM = f; app.newProject(); f.folder = app.project.items.addFolder('Scenes'); f.afolder = app.project.items.addFolder('Assets'); try { app.project.expressionEngine = 'javascript-1.0'; } catch (e) {}
    f.comp = app.project.items.addComp(o.name, o.w, o.h, 1, o.dur, f.fps); setupComp(f.comp); f.comp.bgColor = G.hex(o.bg || '#000000'); f.main = new Scene(f.comp, 0, o.dur, o.name); return f; };
  var F = Film.prototype;
  /* scene from t0 to t1 of the film. Later scenes lie on top, so a scene can overlap the one before for a transition */
  F.scene = function (name, t0, t1, fn) {
    var c = app.project.items.addComp(name, this.w, this.h, 1, t1 - t0, this.fps); setupComp(c); c.parentFolder = this.folder; var s = new Scene(c, t0, t1 - t0, name), l;
    if (MG.strict) fn(s); else try { fn(s); } catch (e) { G.log('scene "' + name + '" line ' + e.line + ': ' + e.message); }
    l = this.comp.layers.add(c); l.startTime = t0; l.name = name; var w = new L(l, this.main); w.scene = s; this.scenes.push(w); return w; };
  F.sound = function (file, t, db, o) { var it = G.asset('sound/' + file), l = this.comp.layers.add(it); l.startTime = t; l.name = file.replace(/\.\w+$/, ''); l.moveToEnd(); if (db) l.property('ADBE Audio Group').property('ADBE Audio Levels').setValue([db, db]); if (o && o.fade) { var p = l.property('ADBE Audio Group').property('ADBE Audio Levels'), e = Math.min(this.dur, l.outPoint); G.keys(p, [[e - o.fade, [db || 0, db || 0]], [e, [-48, -48], 'ioSoft']]); } if (o && o.fadeIn) { p = l.property('ADBE Audio Group').property('ADBE Audio Levels'); p.setValueAtTime(t, [-48, -48]); p.setValueAtTime(t + o.fadeIn, [db || 0, db || 0]); } return this; };
  /* sound effect: its loudest moment lands exactly on t (the frame where the move is fastest or the thing lands) */
  F.sfx = function (name, t, db) { var f = name + '.wav', p = (G.PEAK && G.PEAK[f]) || 0; return this.sound(f, Math.max(0, t - p), (db === undefined) ? -8 : db); };
  F.music = function (file, db) { return this.sound(file, 0, (db === undefined) ? -14 : db); };
  F.voice = function (t, db) { this.vt = t || 0; return this.sound('voice.wav', this.vt, db || 0); };
  /* time of a spoken word in the film. n = which occurrence (1 = first) */
  G.said = function (w, n) { var i, c = 0, k = String(w).toLowerCase().replace(/[^\w\u00c0-\uffff']/g, ''); for (i = 0; i < G.VOICE.length; i++) if (G.VOICE[i].w.toLowerCase().replace(/[^\w\u00c0-\uffff']/g, '') === k) { c++; if (c === (n || 1)) return G.VOICE[i].t + (FILM.vt || 0); } throw new Error('the voice does not say "' + w + '"' + (n ? ' ' + n + ' times' : '')); };
  /* times of words a..b (0-based positions in the script): for reveal({times:..}) */
  G.saidWords = function (a, b, shift) { var r = [], i; for (i = a; i <= b; i++) { if (!G.VOICE[i]) throw new Error('the voice has only ' + G.VOICE.length + ' words'); r.push(G.VOICE[i].t + (FILM.vt || 0) + (shift || 0)); } return r; };
  F.done = function () {
    var c = this.comp, i, bad = [], w = G.FONTW || {}; c.openInViewer();
    for (i = 0; i < this.scenes.length; i++) this.scenes[i].layer.label = (i % 2) ? 9 : 11;
    /* did After Effects really use our fonts? compare the measured width with the width computed from the font file */
var hit = {}, all = {}; for (i = 0; i < this.widths.length; i++) { var q = this.widths[i], e = w[q[0] + '|' + q[1]]; if (!e || q[1].length < 3) continue; all[q[0]] = (all[q[0]] || 0) + 1; if (Math.abs(q[3] / q[2] - e) / e > 0.09) hit[q[0]] = (hit[q[0]] || 0) + 1; } for (i in hit) if (hit[i] / all[i] > 0.6) bad.push(i);
    try { var rq = app.project.renderQueue.items.add(c), om = rq.outputModule(1), T = om.templates, j, mp4 = false, ex; for (j = 0; j < T.length; j++) if (/H\.?264/i.test(T[j]) && /15|High|Match/i.test(T[j])) { om.applyTemplate(T[j]); mp4 = true; break; } ex = '.mp4'; if (!mp4) { ex = '.mov'; try { if (om.file && /\.\w+$/.test(om.file.name)) ex = /\.\w+$/.exec(om.file.name)[0]; } catch (e3) {} } om.file = new File(this.root + '/' + this.o.name.replace(/[^A-Za-z0-9 _-]/g, '') + ex); } catch (e2) { G.log('render queue: ' + e2.message); }
    this.badFonts = bad; return this; };
  G.logs = function () { return LOG; };
  G.current = function () { return FILM; };
  G.L = L; G.Scene = Scene;
  return G;
})();
