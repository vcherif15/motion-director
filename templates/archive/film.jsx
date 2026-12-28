/* ARCHIVE: a short documentary in paper, cut-outs and one red. New world on every sentence, never still. 1080x1920.
   Words enter when they are spoken. Red always means the same thing: sound. */
var C = { ink: '#171513', red: '#e3342b', blue: '#1c8fdf', teal: '#0c4a4a', white: '#f4f1ea' };
var f = MG.film({ name: 'Archive', w: 1080, h: 1920, fps: 30, dur: 29, bg: '#0d0d0e', fonts: { main: 'Archivo-ExtraBold', semi: 'Archivo-SemiBold', serif: 'InstrumentSerif-Italic' } });
f.voice(0.25);
function T(i) { return MG.saidWords(i, i)[0]; }
function sheet(s, img, w) { return s.image(img, { cover: [1500, 2600], parent: w, name: 'paper' }); }
function cut(l) { return l.shadow({ distance: 14, soft: 36, opacity: 0.4, angle: 170 }); }

/* 0 Everyone 1 came for the music. : letters fall on black, hard cut to the dancer, two punches closer */
var a1 = T(1) - 0.06, a2 = T(5) - 0.12;
f.scene('Everyone', 0, a1, function (s) { s.image('black.jpg', { cover: [1080, 1920] }); var t = s.text('EVERYONE', { size: 170, max: 900, track: -30 }); t.reveal({ by: 'char', style: 'drop', t: -0.18, each: 0.035, dur: 0.24, ease: 'drift' }); t.anim('scale', [[0, 94], [a1, 104, 'drift']]); });
f.scene('Dancer', a1, a2, function (s) {
  var w = s.world([[0, { x: 540, y: 960 }], [a2 - a1, { x: 532, y: 980 }, 'drift']]); sheet(s, 'paper.jpg', w);
  var k = s.at(T(4)) - 0.08, d = cut(s.image('dancer.png', { h: 1440, x: 735, y: 1010, parent: w })); MV.hand(d, 0.7, 0, a2 - a1);
  MV.say(s, 'came\nfor the', 1, { font: 'serif', size: 180, align: 'left', x: 110, y: 1120, color: C.ink, parent: w, track: -20, lead: 0.86 }); MV.say(s, 'music.', 4, { font: 'serif', size: 235, align: 'left', x: 110, y: 1500, color: C.red, parent: w, track: -25 });
  MV.punch(s, w, [[0, 1], [k, 1.16]], 46);
});

/* 5 Almost no one asked : pan along the crowd until the one in red shows behind it */
var b1 = T(9) - 0.12;
f.scene('Crowd', a2, b1, function (s) {
  var D = b1 - a2, n1 = s.at(T(6)), w = s.world([[0, { x: 60, y: 960, zoom: 1.04 }], [n1 + 0.1, { x: 300 }, [0.4, 0, 0.6, 1]], [n1 + 0.7, { x: 690 }, 'io'], [D, { x: 720, zoom: 1.07 }, 'drift']]); s.image('paper.jpg', { cover: [2600, 2600], x: 480, parent: w });
  var d = s.image('dancer.png', { h: 760, x: 690, y: 900, parent: w, name: 'the one in red' }); d.fx('tint', { black: '#5c0a08', white: '#ff5a4a', amount: 100 }); d.anim('pos', [[n1 - 0.1, [690, 1240, 0]], [n1 + 0.7, [690, 880, 0], 'back']]); d.life(n1 - 0.1, null); MV.hand(d, 1.6, n1 + 0.7, D);
  var c = s.image('crowd.png', { w: 2300, x: 480, y: 1330, parent: w }); c.fx('tint', { black: '#0c0c0c', white: '#bdbab4', amount: 100 });
  MV.say(s, 'Almost', 5, { font: 'serif', size: 200, x: 220, y: 700, color: C.ink, parent: w, track: -20 }); MV.say(s, 'no one', 6, { font: 'serif', size: 200, x: 480, y: 440, color: C.red, parent: w, track: -20 }); MV.say(s, 'asked', 8, { font: 'serif', size: 200, x: 960, y: 440, color: C.ink, parent: w, track: -20 });
});

/* 9 who made it loud. : typed on a patent sheet, the camera jumps to the key word, the selection closes around it */
var c1 = T(13) - 0.12;
f.scene('Patent', b1, c1, function (s) {
  var D = c1 - b1, k = s.at(T(12)) - 0.1, z = 200, w = s.world([[0, { x: 520, y: 980, zoom: 1.02 }], [k - 0.12, { x: 545, zoom: 1.08 }, 'drift'], [k + 0.22, { x: 1200, y: 960, zoom: 1.32 }, [0.7, 0, 0.1, 1]], [D - 0.12, { zoom: 1.37 }, 'drift'], [D, { zoom: 3 }, 'in']]);
  s.image('blueprint.jpg', { cover: [2300, 3300], x: 760, parent: w, name: 'patent sheet' }); var a = s.text('WHO MADE IT', { size: z * 0.66, align: 'left', x: 90, y: 960, color: C.ink, track: -20, parent: w }); a.reveal({ by: 'char', style: 'type', times: null, t: 0.06, each: (k - 0.4) / 9 });
  var x = 90 + a.w + 26, l = s.text('LOUD', { size: z * 0.92, align: 'left', x: x + 14, y: 960, color: C.ink, track: -20, parent: w }); MV.select(s, { x: x, y: 960, w: l.w + 28, h: z * 1.12, t: k, dur: 0.4, color: C.blue, parent: w }); l.reveal({ by: 'char', style: 'type', t: k + 0.08, each: 0.07 }); l.above(s_top(s));
});
function s_top(s) { return new MG.L(s.comp.layer(1), s); }

/* 13 Before 1925, records were sung into a horn. */
var d1 = T(15) - 0.1, d2 = T(21) - 0.1;
f.scene('1925', c1, d1, function (s) { s.image('black.jpg', { cover: [1080, 1920] }); var D = d1 - c1, w = s.world([[0, { y: 960, zoom: 1.3 }], [0.7, { zoom: 1 }, 'out'], [D, { zoom: 1.06 }, 'drift']]);
  var g = s.oval(100, 100, { x: 540, y: 1450, fill: C.teal, parent: w, name: 'glow disc' }); g.anim('scale', [[0.05, 0], [0.8, 1500, 'out'], [D, 1650, 'drift']]); g.op(70);
  var r = s.image('gramophone.png', { w: 860, x: 540, y: 1360, parent: w }); r.anim('pos', [[0, [540, 1900, 0]], [0.7, [540, 1330, 0], 'out'], [D, [540, 1315, 0], 'drift']]);
  MV.say(s, 'BEFORE', 13, { size: 130, x: 540, y: 420, parent: w, track: -20 }); MV.digits(s, { from: 1977, to: 1925, t: 0.1, dur: s.at(T(14)) + 0.55, size: 330, color: C.white, x: 540, y: 660, pitch: 0.58, parent: w, turns: 1 });
});
f.scene('Horn', d1, d2, function (s) {
  var D = d2 - d1, h = s.at(T(20)), w = s.world([[0, { x: 330, y: 960, zoom: 1.25 }], [0.7, { x: 480, y: 960, zoom: 1.04 }, 'out'], [h - 0.15, { x: 500 }, 'drift'], [h + 0.45, { x: 545, y: 990, zoom: 1.08 }, 'io'], [D, { zoom: 1.12 }, 'drift']]); sheet(s, 'paper.jpg', w);
  MV.waves(s, { x: 430, y: 1130, a0: -218, a1: -142, r0: 60, r1: 620, n: 7, color: C.red, t: 0.15, end: D, parent: w });
  var m = cut(s.image('megaphone.png', { w: 900, x: 850, y: 1110, scale: 100, parent: w, name: 'horn' })); m.set('scale', [-m.k, m.k]); m.anim('pos', [[0, [1300, 1060, 0]], [0.65, [850, 1110, 0], 'out']]); m.rot(-4); MV.hand(m, 0.5, 0.7, D);
  MV.say(s, 'Records', 15, { font: 'serif', size: 230, align: 'left', x: 120, y: 480, color: C.ink, parent: w, track: -20 }); MV.say(s, 'were sung', 16, { font: 'serif', size: 230, align: 'left', x: 120, y: 670, color: C.ink, parent: w, track: -20 }); MV.say(s, 'into a horn.', 18, { font: 'serif', size: 190, align: 'left', x: 190, y: 1560, color: C.red, parent: w, track: -20 });
});

/* 21 No microphone. 23 No cable. : one word group on paper, crossed out by hand */
var e1 = T(23) - 0.1, e2 = T(25) - 0.1;
function no(name, t0, t1, a, w2, sz) { f.scene(name, t0, t1, function (s) { var D = t1 - t0, w = s.world([[0, { zoom: 1.12 }], [0.35, { zoom: 1 }, 'out'], [D, { zoom: 1.04 }, 'drift']]); sheet(s, 'paper.jpg', w); MV.say(s, 'No', a, { font: 'serif', size: 200, y: 780, color: C.ink, parent: w }); var t = MV.say(s, w2, a + 1, { font: 'serif', size: sz, y: 990, color: C.ink, parent: w, track: -20 }), k = s.at(T(a + 1)) + 0.38, l = s.line([[540 - t.w / 2 - 30, 1030], [540 - t.w * 0.1, 1000], [540 + t.w / 2 + 20, 1012]], { stroke: C.red, sw: 16, smooth: 1, parent: w, name: 'red pen' }); l.draw(k, 0.28, 'io'); l.life(k, null); }); }
no('No microphone', d2, e1, 21, 'microphone.', 215); no('No cable', e1, e2, 23, 'cable.', 330);

/* 25 Just a needle, 28 cutting sound into wax. : one push from the whole machine to the needle, the groove is drawn */
var g1 = T(32) - 0.12;
f.scene('Needle', e2, g1, function (s) {
  var D = g1 - e2, k = s.at(T(28)) - 0.35, w = s.world([[0, { x: 540, y: 960, zoom: 1.02 }], [k, { y: 980, zoom: 1.1 }, 'drift'], [k + 0.8, { x: 690, y: 1185, zoom: 2.35 }, 'io'], [D, { zoom: 2.5 }, 'drift']]); sheet(s, 'paper.jpg', w);
  var g = cut(s.image('gramophone.png', { w: 1000, x: 520, y: 1090, parent: w })); g.enter('rise', 0, 0.5, { d: 240 });
  MV.say(s, 'Just a needle,', 25, { font: 'serif', size: 190, y: 400, color: C.ink, parent: w, track: -20 });
  var p = [], i, n = 40; for (i = 0; i <= n; i++) { var u = i / n, env = Math.sin(u * Math.PI); p.push([i * 1240 / n - 80, (i % 2 ? 1 : -1) * env * (28 + 66 * Math.abs(Math.sin(i * 1.7)))]); }
  var q = s.shape({ x: 0, y: 1010, flat: true, name: 'groove' }).add({ path: MG.poly(p, false, 0.9) }, { stroke: C.red, sw: 12 }); q.draw(s.at(T(28)), D - s.at(T(28)) - 0.15, [0.3, 0.1, 0.6, 1]); q.life(s.at(T(28)), null);
  var L = MV.torn(s, 'cutting sound\ninto wax.', { font: 'serif', size: 150, y: 480, lead: 0.92, tilt: -3, track: -15 }), t0 = s.at(T(28)) - 0.05; L.text.reveal({ times: [t0, s.at(T(29)), s.at(T(30)), s.at(T(31))], style: 'fade', dur: 0.2 }); L.paper.enter('left', t0 - 0.2, 0.4, { d: 900 });
});

/* 32 Then came electricity. : lights on. Black turns to blue, the horn becomes a source */
var h1 = T(35) - 0.12;
f.scene('Electricity', g1, h1, function (s) {
  var D = h1 - g1, k = s.at(T(34)) - 0.04, w = s.world([[0, { y: 960, zoom: 1.08 }], [k, { zoom: 1 }, 'drift'], [k + 0.35, { zoom: 1.16 }, 'out'], [D, { zoom: 1.22 }, 'drift']]); s.image('black.jpg', { cover: [1400, 2400], parent: w });
  var i, fl = [[0, 100], [0.05, 0], [0.1, 100], [0.17, 30], [0.22, 100]], b = s.solid('#2a97dd', { name: 'light on' }), q = []; for (i = 0; i < 5; i++) q.push([k + fl[i][0], fl[i][1], 'hold']); b.anim('op', q); b.life(k, null);
  var R = MV.waves(s, { x: 700, y: 1010, a0: 150, a1: 210, r0: 160, r1: 1000, n: 6, color: '#ffffff', t: k + 0.2, end: D, parent: w }); var m = s.image('megaphone.png', { w: 760, x: 700, y: 1010, parent: w }); m.set('scale', [-m.k, m.k]); m.enter('fade', 0, 0.25); MV.hand(m, 0.9, k, D, 12);
  MV.say(s, 'THEN CAME', 32, { size: 150, max: 780, y: 470, parent: w, track: -25 }); var e = MV.say(s, 'ELECTRICITY', 34, { size: 200, max: 820, y: 1500, parent: w, track: -30, color: '#ffffff' });
});

/* 35 Suddenly a whisper could fill a hall. : from the smallest word to the largest */
var i1 = T(42) - 0.12;
f.scene('Hall', h1, i1, function (s) {
  var D = i1 - h1, k = s.at(T(41)) - 0.08, w = s.world([[0, { zoom: 1.24, y: 1010 }], [0.8, { zoom: 1.08, y: 980 }, 'out'], [k, { zoom: 1.04 }, 'drift'], [k + 0.5, { zoom: 1.18, y: 940 }, 'out'], [D, { zoom: 1.22 }, 'drift']]); s.image('hall.jpg', { cover: [1080, 1920], parent: w }); s.solid('#0a0806', { name: 'shade', op: 24 });
  MV.say(s, 'Suddenly', 35, { font: 'serif', size: 170, y: 560, parent: w, track: -15 }).leave('fade', s.at(T(38)) - 0.05, 0.2); MV.say(s, 'a whisper', 36, { font: 'serif', size: 110, y: 700, parent: w }).leave('fade', s.at(T(38)) - 0.05, 0.2);
  MV.say(s, 'could fill a', 38, { font: 'serif', size: 190, y: 600, track: -15 }); var t = s.text('hall.', { font: 'serif', size: 620, max: 940, y: 1010, track: -20 }); t.enter('blur', k, 0.5, { amount: 60 }); t.anim('scale', [[k, 60], [k + 0.6, 100, 'out'], [D, 104, 'drift']]);
});

/* 42 The crowd got bigger. 46 The singers got closer. */
var j1 = T(46) - 0.12, j2 = T(50) - 0.12;
f.scene('Bigger', i1, j1, function (s) {
  var D = j1 - i1, k = s.at(T(44)), i, w = s.world([[0, { y: 900, zoom: 1.5 }], [k - 0.1, { zoom: 1.42 }, 'drift'], [k + 0.7, { y: 960, zoom: 0.92 }, 'io'], [D, { zoom: 0.89 }, 'drift']]); s.image('paper.jpg', { cover: [2200, 3400], parent: w });
  for (i = 0; i < 4; i++) { var y = [1000, 1210, 1430, 1660][i], c = s.image('crowd.png', { w: 1700 + i * 260, x: [540, 640, 420, 560][i], y: y, parent: w, name: 'row ' + (i + 1) }); c.fx('tint', { black: ['#3a3937', '#282726', '#181817', '#0a0a0a'][i], white: ['#d4d1ca', '#c2bfb8', '#aaa7a1', '#94918b'][i], amount: 100 }); if (i) c.enter('rise', k - 0.1 + i * 0.09, 0.6, { d: 500 }); }
  MV.say(s, 'The crowd', 42, { font: 'serif', size: 180, y: 470, color: C.ink, track: -20 }); MV.say(s, 'got bigger.', 44, { font: 'serif', size: 230, y: 660, color: C.red, track: -20 });
});
f.scene('Closer', j1, j2, function (s) {
  var D = j2 - j1, k = s.at(T(48)), w = s.world([[0, { x: 540, y: 960 }]]); s.image('paper.jpg', { cover: [1500, 2600] }); var d = cut(s.image('dancer.png', { h: 1200, x: 0, y: 0, parent: w })); w.set('anchor', [0, 0, 0]); d.pos(-10, 330, 0); w.pos(540, 760, 0); MV.hand(d, 0.6, 0, D);
  MV.punch(s, w, [[0, 0.9], [k, 1.5], [s.at(T(49)), 2.5]], 50); MV.say(s, 'The singers', 46, { font: 'serif', size: 180, y: 250, color: C.ink, track: -20 }).leave('fade', k - 0.12, 0.12); MV.torn(s, 'closer.', { font: 'serif', size: 300, y: 1560, tilt: -4, track: -15 }); var a = s.comp.layer('closer.'), b = s.comp.layer('torn paper'), t = s.at(T(49)) - 0.05; new MG.L(a, s).life(t, null); new MG.L(b, s).life(t, null);
});

/* 50 And one small signal 54 changed the night forever. : a red dot becomes the whole frame */
var k1 = T(54) - 0.1;
f.scene('Signal', j2, 29, function (s) {
  var D = 29 - j2, k = s.at(T(54)) - 0.12, x = s.at(T(53)); sheet(s, 'paper.jpg', null);
  MV.say(s, 'And one small', 50, { font: 'serif', size: 190, y: 640, color: C.ink, track: -20 }); MV.say(s, 'signal', 53, { font: 'serif', size: 190, y: 1280, color: C.ink, track: -20 });
  var o = s.oval(100, 100, { x: 540, y: 960, fill: C.red, name: 'signal' }); o.anim('scale', [[0.25, 0], [0.7, 62, 'back'], [k - 0.12, 70, 'drift'], [k + 0.4, 2700, 'whip']]); o.life(0.25, null); MV.echo(s, { x: 540, y: 960, r: 32, to: 330, t: x, n: 3, each: 0.12, color: C.red, sw: 9 }); o.above(s_top(s));
  var c = s.image('crowd.png', { w: 2100, x: 540, y: 1700, name: 'crowd' }); c.fx('tint', { black: '#1a0302', white: '#c0271f', amount: 100 }); c.enter('rise', k + 0.35, 0.8, { d: 600 }); var d = s.image('dancer.png', { h: 1240, x: 560, y: 1330 }); d.enter('rise', k + 0.25, 0.8, { d: 1100 }); MV.hand(d, 1, k + 1.05, D); c.above(d);
  MV.say(s, 'changed the\nnight forever.', 54, { font: 'serif', size: 210, y: 400, color: C.white, track: -20, lead: 0.9, shift: 0.02 });
});
f.main.image('scan.png', { blend: 'multiply', name: 'print lines' }).mb(false); f.main.grain(5);

f.music('music.wav', -15); f.sfx('type', 0.1, -16); f.sfx('shutter', a1, -9); f.sfx('shutter', T(4) - 0.08, -10); f.sfx('whoosh', T(6) + 0.4, -13); f.sfx('type', b1 + 0.25, -11); f.sfx('whip', T(12), -11); f.sfx('hit', c1, -10); f.sfx('paper', d1, -10); f.sfx('paper', d2, -11); f.sfx('pen', T(22) + 0.45, -9); f.sfx('paper', e1, -11); f.sfx('pen', T(24) + 0.45, -9); f.sfx('whoosh', T(28), -13); f.sfx('glitch', T(34), -9); f.sfx('boom', T(41), -9); f.sfx('paper', i1, -12); f.sfx('whoosh', T(44) + 0.2, -13); f.sfx('shutter', T(48), -10); f.sfx('shutter', T(49), -9); f.sfx('pop', T(51), -11); f.sfx('boom', T(54) + 0.05, -7);
f.done();
// ok: too short to read: "asked"
// ok: too short to read: "a whisper"
/* both are the end of a sentence the voice says at that moment; the next words follow at once */
