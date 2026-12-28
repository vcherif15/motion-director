/* ST: a lit set. Real 3D space with floor, walls, lamps, shadows, thick type and one camera that glides through it.
   Everything is native After Effects: 3D layers, lights, material options, a two-node camera with depth of field, per-character 3D text.
   Units are px. The floor is y = 0, up is negative, z grows away from the viewer. s = scene (one scene can hold the whole film). */
var ST = (function () {
  var T = {}, opt = MG.opt, PI = Math.PI;
  var MAT = { casts: 'ADBE Casts Shadows', trans: 'ADBE Light Transmission', shadows: 'ADBE Accepts Shadows', lights: 'ADBE Accepts Lights', ambient: 'ADBE Ambient Coefficient', diffuse: 'ADBE Diffuse Coefficient', spec: 'ADBE Specular Coefficient', shine: 'ADBE Shininess Coefficient', metal: 'ADBE Metal Coefficient' };
  /* surface of a 3D layer. casts: 0 no, 1 yes, 2 only the shadow is visible. shadows: receives them. ambient diffuse spec shine metal: 0-100 */
  T.mat = function (w, o) { var g = w.layer.property('ADBE Material Options Group'), k; for (k in o) { if (!MAT[k]) throw new Error('material has no "' + k + '"'); try { g.property(MAT[k]).setValue((MG.ENUM1 && (k === 'casts' || k === 'shadows')) ? o[k] + 1 : o[k]); } catch (e) { MG.log('material ' + k + ': ' + e.message); if (MG.strict) throw e; } } return w; };
  /* one refused value must not stop a whole film: it is noted and the rest goes on */
  function V(g, mn, v) { try { g.property(mn).setValue(v); } catch (e) { MG.log(mn + ': ' + e.message); if (MG.strict) throw e; } }
  function three(w) { w.layer.threeDLayer = true; return w; }
  function life(w, o) { if (o && o.life) w.life(o.life[0], o.life[1]); return w; }

  /* ---------- camera: K = [[t, {pos:[x,y,z], at:[x,y,z], roll, zoom, focus:[x,y,z], blur}, g], ...]  one flowing move, see MG.flow. missing values carry over.
     pos = where the lens is, at = what it looks at, focus = the sharp point (default: at). g: 1 pass, 0.3 linger, 0 stop */
  T.camera = function (s, o) {
    o = o || {}; s.is3d = true; if (!MG.ENUM1) { try { s.comp.renderer = 'ADBE Advanced 3d'; } catch (e) {} }
    var zoom = opt(o, 'zoom', s.W * 1.5), hand = three(s.nul(0, 0, { name: 'CAMERA hand' })), foc = three(s.nul(0, 0, { name: 'FOCUS' })), l = s.comp.layers.addCamera('CAMERA', [s.W / 2, s.H / 2]), co, tr;
    hand.pos(0, 0, 0); l.startTime = 0; l.autoOrient = AutoOrientType.CAMERA_OR_POINT_OF_INTEREST; l.setParentWithJump(hand.layer); co = l.property('ADBE Camera Options Group'); tr = l.property('ADBE Transform Group'); V(co, 'ADBE Camera Zoom', zoom);
    var c = { layer: l, hand: hand, focus: foc, s: s, sh: [] };
    c.fly = function (K, q) {
      q = q || { soft: 34 }; var i, k, cur = { pos: [0, -600, -2000], at: [0, -300, 0], roll: 0, zoom: zoom, focus: null, blur: opt(o, 'blur', 60) }, A = { pos: [], at: [], roll: [], zoom: [], focus: [], blur: [] }, ch = { roll: false, zoom: false, blur: false };
      for (i = 0; i < K.length; i++) { for (k in K[i][1]) { if (cur[k] === undefined) throw new Error('camera has no "' + k + '"'); if (ch[k] === false && i) ch[k] = true; cur[k] = K[i][1][k]; } for (k in A) A[k].push([K[i][0], (k === 'focus' && !cur.focus) ? cur.at : cur[k], K[i][2]]); }
      MG.flow(tr.property('ADBE Position'), A.pos, q); MG.flow(tr.property('ADBE Anchor Point'), A.at, q); MG.flow(foc.tr('pos'), A.focus, { soft: 55 });
      if (ch.roll) MG.flow(tr.property('ADBE Rotate Z'), A.roll, q); else V(tr, 'ADBE Rotate Z', cur.roll);
      if (ch.zoom) MG.flow(co.property('ADBE Camera Zoom'), A.zoom, q);
      V(co, 'ADBE Camera Depth of Field', 1); if (ch.blur) MG.flow(co.property('ADBE Camera Aperture'), A.blur, q); else V(co, 'ADBE Camera Aperture', A.blur[0][1]);
      /* the lens stays sharp on the null FOCUS: move that null to pull focus by hand */
      co.property('ADBE Camera Focus Distance').expression = 'var T=thisLayer.transform,p=T.position,a=T.pointOfInterest,f=thisComp.layer("FOCUS").transform.position; var x=a[0]-p[0],y=a[1]-p[1],z=a[2]-p[2],n=Math.sqrt(x*x+y*y+z*z); Math.max(1,((f[0]-p[0])*x+(f[1]-p[1])*y+(f[2]-p[2])*z)/n);';
      return c; };
    /* breathing of a held camera: slow, a few px */
    c.breathe = function (px, sec) { px = opt(o, 'breathe', px === undefined ? 7 : px); var w = (2 * PI / (sec || 6)).toFixed(4); hand.expr('pos', 'var t=time*' + w + '; [value[0]+(Math.sin(t)+0.5*Math.sin(t*1.7+1))*' + px + ', value[1]+(Math.sin(t*0.8+2)+0.4*Math.sin(t*2.1))*' + px * 0.7 + ', value[2]];'); return c; };
    /* the set shakes when something heavy lands: fast, decaying, over in 0.4 s */
    c.shake = function (t, px) { c.sh.push([t, px]); var K = [[0, [0, 0, 0]]], i, j; c.sh.sort(function (a, b) { return a[0] - b[0]; }); for (i = 0; i < c.sh.length; i++) { var a = c.sh[i][0], q = c.sh[i][1], P = [[0, 0], [0.2, -1], [-0.35, 0.62], [0.2, -0.36], [-0.1, 0.18], [0, 0]]; for (j = 0; j < P.length; j++) K.push([a + j * 0.067, [P[j][0] * q, P[j][1] * q, 0], j ? 'ioSoft' : 'hold']); } var p = hand.tr('pos'); while (p.numKeys) p.removeKey(1); MG.keys(p, K); return c; };
    return c; };

  /* ---------- flat surfaces. A plane is a small solid scaled up: big solids eat memory. o: x y z rx ry w h life mat */
  T.plane = function (s, color, o) { var k = Math.max(o.w, o.h) / 1000, w = Math.max(4, Math.round(o.w / k)), h = Math.max(4, Math.round(o.h / k)), p = three(s.solid(color, { w: w, h: h, name: opt(o, 'name', 'wall') })); p.pos(o.x || 0, o.y || 0, o.z || 0); p.scale([k * 100, k * 100]); if (o.rx) p.set('rx', o.rx); if (o.ry) p.set('ry', o.ry); T.mat(p, MG.merge({ casts: 0, shadows: 1, lights: 1, ambient: 100, diffuse: 80, spec: 0 }, o.mat || {})); p.mb(false); return life(p, o); };
  T.floor = function (s, color, o) { return T.plane(s, color, MG.merge({ name: 'floor', x: 0, y: 0, z: 0, rx: -90, w: 6000, h: 6000 }, o || {})); };
  /* wall with a doorway. o: w h (wall), dw dh (door), arch: true = round top, x z, dx = door centre */
  T.gate = function (s, color, o) { var W = o.w / 2, H = o.h, d = o.dw / 2, x = o.dx || 0, a = o.dh, k = 0.5523 * d, z = [0, 0], P = (o.arch === false) ? MG.mk([[-W, 0], [-W, -H], [W, -H], [W, 0], [x + d, 0], [x + d, -a], [x - d, -a], [x - d, 0]], [z, z, z, z, z, z, z, z], [z, z, z, z, z, z, z, z], true) : MG.mk([[-W, 0], [-W, -H], [W, -H], [W, 0], [x + d, 0], [x + d, -a + d], [x, -a], [x - d, -a + d], [x - d, 0]], [z, z, z, z, z, z, [k, 0], [0, -k], z], [z, z, z, z, z, [0, -k], [-k, 0], z, z], true);
    var g = three(s.path(P, { x: o.x || 0, y: 0, z: o.z || 0, fill: color, name: opt(o, 'name', 'doorway') })); g.pos(o.x || 0, 0, o.z || 0); T.mat(g, MG.merge({ casts: 0, shadows: 1, ambient: 100, diffuse: 80, spec: 0 }, o.mat || {})); g.mb(false); return life(g, o); };

  /* ---------- lamps. kind: spot point parallel ambient. o: from to color power cone feather shadow(0-100) soft life on off how('clunk'|'fade'|'flicker') */
  T.lamp = function (s, kind, o) {
    var l = s.comp.layers.addLight(o.name || (kind + ' light'), [s.W / 2, s.H / 2]), w = new MG.L(l, s), g, tr; l.startTime = 0; l.lightType = LightType[kind.toUpperCase()]; g = l.property('ADBE Light Options Group'); tr = l.property('ADBE Transform Group'); V(g, 'ADBE Light Color', MG.hex(o.color || '#ffffff').concat(1));
    if (kind !== 'ambient') { if (MG.isArr(o.from[0])) MG.flow(tr.property('ADBE Position'), o.from); else V(tr, 'ADBE Position', o.from); }
    if (kind === 'spot' || kind === 'parallel') { if (MG.isArr(o.to[0])) MG.flow(tr.property('ADBE Anchor Point'), o.to); else V(tr, 'ADBE Anchor Point', o.to); }
    if (kind === 'spot') { V(g, 'ADBE Light Cone Angle', opt(o, 'cone', 60)); V(g, 'ADBE Light Cone Feather 2', opt(o, 'feather', 60)); }
    if (o.shadow && kind !== 'ambient') { try { (g.property('ADBE Casts Shadows') || l.lightOption.castsShadows).setValue(1); } catch (e) { MG.log('light shadow: ' + e.message); if (MG.strict) throw e; } V(g, 'ADBE Light Shadow Darkness', o.shadow); V(g, 'ADBE Light Shadow Diffusion', opt(o, 'soft', 30)); }
    var p = o.power, I = g.property('ADBE Light Intensity'), K = [], a = o.on, how = o.how || 'clunk'; w.power = I;
    if (o.keys) MG.keys(I, o.keys);
    else if (a === undefined && o.off === undefined) I.setValue(p);
    else { if (a !== undefined) { K.push([0, 0]); if (how === 'fade') { K.push([a, 0, 'hold']); K.push([a + opt(o, 'dur', 1), p, 'ioSoft']); } else if (how === 'flicker') { K.push([a, p * 0.7, 'hold']); K.push([a + 0.067, p * 0.1, 'hold']); K.push([a + 0.133, p * 0.9, 'hold']); K.push([a + 0.2, p * 0.3, 'hold']); K.push([a + 0.267, p, 'hold']); } else { K.push([a, p * 1.35, 'hold']); K.push([a + 0.22, p, 'ioSoft']); } } else K.push([0, p]);
      if (o.off !== undefined) { K.push([o.off, p, 'drift']); if (how === 'fade') K.push([o.off + opt(o, 'dur', 1), 0, 'ioSoft']); else { K.push([o.off + 0.034, p * 0.25, 'hold']); K.push([o.off + 0.2, 0, 'ioSoft']); } } MG.keys(I, K); }
    return life(w, o); };

  /* ---------- thick type. One word (or letter) with real depth. Stands on y (its baseline). o: font size color side(depth colour) depth n x y z ry life track shadow
     returns {nul: move this, front, parts, w, h}. The shadow comes from one extra layer that is only a shadow, so the render stays fast */
  T.block = function (s, str, o) {
    var big = Math.max(1, o.size / 1000), z = o.size / big, dep = opt(o, 'depth', o.size * 0.12) / big, n = opt(o, 'n', Math.max(5, Math.min(10, Math.round(dep / (z * 0.014))))), nul = three(s.nul(0, 0, { name: str + ' block' })), i, P = [], w, side = o.side || o.color, dark = MG.mix(side, o.dark || '#000000', 0.45), g = { nul: nul, parts: P, s: s, size: z, str: str, depth: dep };
    nul.pos(o.x || 0, o.y || 0, o.z || 0); if (o.ry) nul.set('ry', o.ry); if (o.rot) nul.rot(o.rot); if (o.parent) nul.layer.setParentWithJump(o.parent.layer);
    function face(c, zz, nm) { var t = three(s.text(str, { font: o.font, size: z, color: c, track: opt(o, 'track', 0), x: 0, y: 0, ay: 'base', name: nm })); t.layer.setParentWithJump(nul.layer); t.pos(0, 0, zz); life(t, o); return t; }
    for (i = n; i >= 1; i--) { w = face(MG.mix(side, dark, Math.pow(i / n, 1.4)), i * dep / n, 'side ' + i + ' ' + str); T.mat(w, { casts: 0, shadows: 0, ambient: 100, diffuse: 35, spec: 0 }); P.push(w); }
    g.front = w = face(o.color, 0, str); T.mat(w, MG.merge({ casts: 0, shadows: opt(o, 'receive', 0), ambient: 100, diffuse: 70, spec: opt(o, 'spec', 25), shine: 12, metal: 0 }, o.mat || {})); g.w = w.w * big; g.h = w.h * big;
    if (o.shadow !== false) { g.caster = w = face('#000000', dep / 2, 'shadow of ' + str); T.mat(w, { casts: 2 }); }
    var P2 = P.concat([g.front]); if (g.caster) P2.push(g.caster); g.all = P2; if (big > 1) nul.scale([big * 100, big * 100, big * 100]); /* text size stops at 1296, bigger type is scaled up */
    g.life = function (a, b) { for (var j = 0; j < P2.length; j++) P2[j].life(a, b); return g; };
    /* falls from h px above, hits at t, bounces a little like stone. returns the times of the hits */
    g.drop = function (t, h, q) { q = q || {}; var y = o.y || 0, X = o.x || 0, Z = o.z || 0, b = opt(q, 'bounce', 0.035) * h, d = opt(q, 'dur', 0.42), k = Math.min(0.22, 0.1 + b / 900); g.life(t - d, null); nul.anim('pos', [[t - d, [X, y - h, Z]], [t, [X, y, Z], [0.55, 0, 1, 0.75]], [t + k, [X, y - b, Z], [0, 0.6, 0.4, 1]], [t + 2 * k, [X, y, Z], [0.6, 0, 1, 0.5]]]); if (q.tilt) nul.anim('rot', [[t - d, q.tilt], [t, q.tilt * 0.25, 'in'], [t + 2 * k, 0, 'out']]); return [t, t + 2 * k]; };
    /* tips over its lower edge. to: 88 = falls away from the viewer, -88 = towards him */
    g.topple = function (t, to, q) { q = q || {}; var d = opt(q, 'dur', 0.62), a = to < 0 ? -1 : 1; if (to < 0) { nul.set('anchor', [0, 0, 0]); } else { nul.set('anchor', [0, 0, dep]); nul.pos(o.x || 0, o.y || 0, (o.z || 0) + dep); } nul.anim('rx', [[t, 0], [t + 0.1, -a * 2, 'ioSoft'], [t + d, to, [0.75, 0, 1, 0.7]], [t + d + 0.12, to - a * 5, [0, 0.6, 0.4, 1]], [t + d + 0.24, to, [0.6, 0, 1, 0.5]]]); return t + d; };
    /* the thick letters arrive one by one: flip dive tumble door, see ST.letters */
    g.letters = function (style, q) { for (var j = 0; j < P2.length; j++) T.letters(P2[j], style, q); return g; };
    /* turns in like a heavy door */
    g.swing = function (t, from, dur) { nul.anim('ry', [[t, from], [t + (dur || 1), o.ry || 0, 'out']]); g.life(t, null); return g; };
    return g; };

  /* flat words painted on the floor (readable from the camera side) or on a wall. o: like s.text + z, wall: true */
  T.paint = function (s, str, o) { var t = three(s.text(str, MG.merge(o, { y: 0 }))); if (o.wall) t.pos(o.x || 0, o.y, o.z); else { t.pos(o.x || 0, -2, o.z); t.set('rx', -90); } T.mat(t, { casts: 0, shadows: 1, ambient: 100, diffuse: 80, spec: 0 }); t.mb(false); return life(t, o); };

  /* ---------- letters that move in space (per-character 3D). style: flip dive tumble door. o: t each dur by random */
  T.letters = function (t, style, o) { o = o || {}; three(t); t.layer.threeDPerChar = true; var z = t.size, A = { flip: { 'ADBE Text Rotation X': -100, 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [0, z * 0.15, z * 0.3] }, dive: { 'ADBE Text Position 3D': [0, 0, -z * 5], 'ADBE Text Opacity': 0, 'ADBE Text Blur': [z * 0.2, z * 0.2] }, tumble: { 'ADBE Text Position 3D': [0, -z * 1.1, -z * 1.4], 'ADBE Text Rotation X': 110, 'ADBE Text Rotation': 25, 'ADBE Text Opacity': 0 }, door: { 'ADBE Text Rotation Y': 95, 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [-z * 0.2, 0, 0] } }[style];
    if (!A) throw new Error('letters: unknown style ' + style); var go = o.out ? 'hide' : 'reveal', Q = { by: o.by || 'char', props: A, style: style, t: opt(o, 't', 0), each: opt(o, 'each', 0.05), dur: opt(o, 'dur', 0.7), random: o.random, ease: o.ease }, an = t.layer.property('ADBE Text Properties').property('ADBE Text Animators'), n0 = an.numProperties;
    try { t[go](Q); } catch (e) { /* this After Effects refuses the turning letters: the letters then rise one by one instead, the film goes on */
      if (MG.strict) throw e; if (!T.told) { T.told = true; MG.log('letters in 3D not available, simple entrance used: ' + e.message); }
      while (an.numProperties > n0) an.property(an.numProperties).remove(); Q.props = { 'ADBE Text Opacity': 0, 'ADBE Text Position 3D': [0, z * 0.4, 0] }; Q.style = null; t[go](Q); } return t; };

  /* ---------- objects made of layers at different depths: a phone screen, a ticket, a card. fn(add): add(z, function (parent) {return layer}) */
  T.card = function (s, name, w, h, o, fn) { var nul = three(s.nul(0, 0, { name: name })), c; nul.pos(o.x || 0, o.y || 0, o.z || 0); if (o.rx) nul.set('rx', o.rx); if (o.ry) nul.set('ry', o.ry); if (o.rot) nul.rot(o.rot);
    function hold(l, z, m) { three(l); var p = l.tr('pos').value; l.layer.setParentWithJump(nul.layer); l.pos(p[0], p[1], z); T.mat(l, MG.merge({ casts: 0, shadows: 0, ambient: 100, diffuse: 60, spec: 20, shine: 20, metal: 0 }, m || {})); life(l, o); return l; }
    if (o.shadow !== false) { c = hold(s.rect(w, h, { r: opt(o, 'r', 0), x: 0, y: 0, fill: '#000000', name: 'shadow of ' + name }), 8, { casts: 2 }); }
    var q = { nul: nul, hold: hold, caster: c, w: w, h: h }; if (fn) fn(q); return q; };

  /* ---------- air: light you can see, dust you can focus on, dust thrown up by an impact */
  T.beam = function (s, o) { var L = o.length, a = o.w0, b = o.w1, W = Math.ceil(b * 1.3), k = Math.max(1, Math.max(W, L) / 1000), w = Math.round(W / k), h = Math.round(L / k), p = three(s.solid(o.color || '#fff2d8', { w: w, h: h, name: 'light beam' })), A = a / k / 2, B = b / k / 2, m = w / 2; p.fx('ramp', { a: [m, 0], ca: o.color || '#fff2d8', b: [m, h], cb: '#000000', radial: 1 }); p.set('anchor', [m, 0, 0]); p.pos(o.x, o.y, o.z); p.scale([k * 100, k * 100]); if (o.rot) p.rot(o.rot); p.maskShape(MG.poly([[m - A, -20], [m + A, -20], [m + B, h], [m - B, h]], true, 0), { feather: B * 0.55 }); p.blend('add'); p.op(opt(o, 'op', 16)); T.mat(p, { casts: 0, shadows: 0, lights: 0 }); p.mb(false); if (o.on !== undefined) p.life(o.on, null); return life(p, o); };
  T.motes = function (s, o) { var i, r = [], n = o.n || 18; MG.seed(o.seed || 11); for (i = 0; i < n; i++) { var z = MG.rnd(2.5, 7), d = three(s.oval(z, z, { x: 0, y: 0, fill: o.color || '#ffe9c8', name: 'dust' })); d.pos(o.x + MG.rnd(-o.w / 2, o.w / 2), o.y - MG.rnd(0, o.h), o.z + MG.rnd(-o.d / 2, o.d / 2)); d.float(MG.rnd(20, 60), MG.rnd(20, 50), MG.rnd(6, 11), MG.rnd(0, 6)); d.op(MG.rnd(35, 80)); T.mat(d, { casts: 0, shadows: 0, lights: 0 }); d.mb(false); life(d, o); r.push(d); } return r; };
  T.puff = function (s, o) { var i, r = [], t = o.t, W = o.w || 900, c = o.color || '#ffd9b8'; MG.seed(o.seed || 3); for (i = 0; i < (o.n || 7); i++) { var u = MG.rnd(-0.5, 0.5), q = MG.rnd(120, 260), d = three(s.oval(q, q * 0.6, { x: 0, y: 0, fill: c, name: 'dust cloud' })), X = o.x + u * W, side = u < 0 ? -1 : 1; d.blur(q * 0.45); d.anim('pos', [[t, [X, -20, o.z - 30]], [t + 1.1, [X + side * MG.rnd(60, 260), -MG.rnd(50, 130), o.z - MG.rnd(80, 320)], 'out']]); d.anim('scale', [[t, 30], [t + 1.1, MG.rnd(130, 200), 'out']]); d.anim('op', [[t, 0], [t + 0.07, opt(o, 'op', 34), 'out'], [t + 1.1, 0, 'ioSoft']]); T.mat(d, { casts: 0, shadows: 0, lights: 0 }); d.life(t, t + 1.15); r.push(d); } return r; };

  /* ---------- the last pass over the whole picture, on the top composition: bloom, contrast, dark edges, grain */
  T.finish = function (m, o) { o = o || {}; var a = m.adjust('bloom'); a.fx('glow', { threshold: opt(o, 'threshold', 205), radius: opt(o, 'radius', 70), intensity: opt(o, 'bloom', 0.35) }); a = m.adjust('contrast'); a.fx('levels', { black: opt(o, 'black', 0.02), white: opt(o, 'white', 0.97), gamma: opt(o, 'gamma', 1) }); if (o.lens) a.fx('lens', { fov: o.lens, reverse: 1, center: [m.W / 2, m.H / 2] }); m.vignette('#000000', opt(o, 'vignette', 30)); m.grain(opt(o, 'grain', 3)); };
  return T;
})();
