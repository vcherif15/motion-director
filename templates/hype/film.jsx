/* HYPE: one take through nine rooms. Real lamps, real shadows, thick type that falls, tips over and gets flown through.
   Units are px. Every room lies further along z. The camera never stops, it only lingers where there is something to read. 1080x1920. */
var f = MG.film({ name: 'Hype', w: 1080, h: 1920, fps: 30, dur: 18, bg: '#050505', fonts: { tall: 'Anton-Regular' } });
f.voice(0.15);
function T(i) { return MG.saidWords(i, i)[0]; }
var hits = [], k1 = [T(5), T(6) + 0.02, T(7)], R = [0, 3000, 5600, 9400, 13400, 16400, 19400, 22400, 25200], END = 18;
/* moment the camera goes through the door into room i */
var IN = [0, T(5) - 0.1, T(8) - 0.12, T(13) - 0.1, T(19) - 0.12, T(27) - 0.12, T(32) - 0.12, T(38) - 0.12, T(41) - 0.1];

f.scene('One take', 0, END, function (s) {
  var cam = ST.camera(s, { zoom: 1500, blur: 46 });
  function room(i, color, o) { o = o || {}; var a = Math.max(0, IN[i] - 0.9), b = (i < 8) ? IN[i + 1] + 0.12 : END, z = R[i], d = (R[i + 1] || z + 3200) - z, W = o.w || 3600, l = [i ? a : 0, b], c2 = MG.mix(color, '#000000', 0.12);
    ST.floor(s, color, { y: i ? 4 : 0, z: z + d / 2 - 800, w: W, h: d + 1600, life: l, name: 'floor ' + i }); ST.plane(s, c2, { x: -W / 2, y: -1600, z: z + d / 2, w: d, h: 3200, ry: 90, life: l, name: 'wall left ' + i }); ST.plane(s, c2, { x: W / 2, y: -1600, z: z + d / 2, w: d, h: 3200, ry: -90, life: l, name: 'wall right ' + i });
    if (!o.open) ST.gate(s, color, { w: W, h: 3200, dw: o.dw || 1100, dh: o.dh || 2300, dx: o.dx, arch: o.arch, z: z + d, life: l, name: 'doorway ' + i }); return l; }
  function word(i, str, size, x, z, col, side, o) { return ST.block(s, str, MG.merge({ font: 'tall', size: size, x: x, z: R[i] + z, color: col, side: side, life: [Math.max(0, IN[i] - 0.9), IN[i + 1] ? IN[i + 1] + 0.12 : END] }, o || {})); }
  function drop(b, t, h, px, q) { var k = b.drop(t, h, q); hits.push([k[0], b.size]); if (px) cam.shake(k[0], px); return b; }
  var amb = ST.lamp(s, 'ambient', { keys: [[0, 34], [IN[1], 34], [IN[1] + 0.3, 16, 'ioSoft'], [IN[2], 16], [IN[2] + 0.4, 34, 'ioSoft'], [IN[4], 34], [IN[4] + 0.4, 22, 'ioSoft'], [IN[5], 22], [IN[5] + 0.3, 7, 'ioSoft'], [IN[6], 7], [IN[6] + 0.4, 34, 'ioSoft'], [T(36) - 0.3, 34], [T(36) - 0.2, 5, 'out'], [IN[7], 5], [IN[7] + 0.3, 42, 'ioSoft'], [IN[8], 42], [IN[8] + 0.6, 16, 'ioSoft']] });

  /* 0 You can copy our poster. : the poster is on the wall ten times already. The words fall in front of it, then tip over and the camera flies across them */
  var l0 = room(0, '#ee4a22', { dw: 1000 }), i, j;
  var P = s.precomp('Poster', 620, 860, { x: -3000 }, function (c) { c.image('stage.jpg', { cover: [620, 860] }).fx('tint', { black: '#1b0703', white: '#ffb27a', amount: 100 }); c.text('FRIDAY\n22:00', { font: 'tall', size: 210, x: 310, y: 310, color: '#fff1dd', lead: 0.98 }); });
  P.layer.enabled = false; for (i = 0; i < 2; i++) for (j = 0; j < 2; j++) { var q = s.again(P, { x: 0, y: 0, name: 'poster' }); q.three(); q.pos((i ? 1 : -1) * 940, -760 - j * 960, R[1] - 60); q.scale(100); ST.mat(q, { casts: 0, shadows: 1, ambient: 100, diffuse: 80, spec: 0 }); q.life(0, IN[1] + 0.1); q.rot((i + j) % 2 ? 1.2 : -1.5); }
  ST.lamp(s, 'spot', { from: [-1400, -2300, -1700], to: [80, -250, 1000], power: 108, cone: 70, feather: 80, shadow: 62, soft: 46, color: '#fff0dc', life: [0, IN[1] + 0.3] });
  word(0, 'YOU CAN', 370, 0, 1260, '#fff3e2', '#c8664a', { y: -585 }).letters('flip', { t: 0, each: 0.03, dur: 0.32 }); drop(word(0, 'COPY', 610, 0, 1200, '#17100d', '#5a2a1c', { spec: 3 }), T(2) + 0.06, 1500, 20); drop(word(0, 'OUR POSTER', 262, 0, 720, '#fff3e2', '#c8664a'), T(4) + 0.04, 1500, 12);

  /* 1 Copy our colors. : white room. Every word switches on one coloured lamp, the shadows show the colours */
  var l1 = room(1, '#e9e6e1', { dw: 1000 }), k = k1;
  word(1, 'COPY OUR', 324, 0, 1250, '#ffffff', '#cfcac4', { y: -385 }).letters('door', { t: k[0] - 0.12, each: 0.03, dur: 0.5 }); word(1, 'COLORS', 414, 0, 1250, '#ffffff', '#cfcac4');
  ST.lamp(s, 'spot', { from: [-1500, -1500, R[1] - 500], to: [150, -200, R[1] + 1500], power: 92, cone: 80, feather: 70, shadow: 95, soft: 14, color: '#ff2a1f', on: k[0], life: [k[0] - 0.05, IN[2] + 0.25], name: 'red lamp' });
  ST.lamp(s, 'spot', { from: [1500, -1500, R[1] - 500], to: [-150, -200, R[1] + 1500], power: 82, cone: 80, feather: 70, shadow: 95, soft: 14, color: '#1a5cff', on: k[1], life: [k[1] - 0.05, IN[2] + 0.25], name: 'blue lamp' });
  ST.lamp(s, 'spot', { from: [0, -2700, R[1] - 300], to: [0, -200, R[1] + 1500], power: 74, cone: 80, feather: 70, shadow: 95, soft: 14, color: '#19e06a', on: k[2], life: [k[2] - 0.05, IN[2] + 0.25], name: 'green lamp' });

  /* 2 Copy our lineup. Go ahead. : the names stand in line like dominoes. One push and all of them go down */
  var l2 = room(2, '#2347e8', { dw: 1100 }), N = ['COPY OUR', 'LINEUP', 'NOVA K', 'MIRA', 'OTTO B', 'SANA'], Z = [2520, 1860, 1450, 1090, 750, 430], S = [400, 450, 270, 270, 260, 250], D = [], g0 = T(11) - 0.24;
  for (i = 0; i < N.length; i++) { D.push(word(2, N[i], S[i], 0, Z[i], i === 1 ? '#ffe04a' : '#f4f1ea', i === 1 ? '#b98a12' : '#8f97c9', { depth: 46 })); }
  for (i = 0; i < N.length; i++) { D[i].topple(g0 + i * 0.1, -86, { dur: 0.46 }); hits.push([g0 + i * 0.1 + 0.46, 260]); }
  ST.lamp(s, 'spot', { from: [-1300, -2300, R[2] - 1500], to: [120, -60, R[2] + 1250], power: 118, cone: 66, feather: 75, shadow: 66, soft: 40, color: '#fff4e0', on: IN[2] - 0.25, how: 'flicker', life: [IN[2] - 0.3, IN[3] + 0.3] });

  /* 3 You still can't copy the room. : a hall. The camera sails through the O of ROOM */
  var l3 = room(3, '#cfc9be', { w: 5200, dw: 900, dh: 760 });
  word(3, 'YOU STILL CAN\'T', 250, 0, 2560, '#17130f', '#5c564c', { y: -1150, spec: 3 }).letters('flip', { t: T(13) - 0.1, each: 0.035, dur: 0.45 }); word(3, 'COPY THE', 400, 0, 2560, '#17130f', '#5c564c', { y: -790, spec: 3 }).letters('tumble', { t: T(16) - 0.15, each: 0.03, dur: 0.45 });
  var B = word(3, 'ROOM', 900, 0, 2560, '#ff4a1c', '#a32a0c', { depth: 150, n: 9 });
  ST.lamp(s, 'spot', { from: [[IN[3] - 0.6, [-2300, -2700, R[3] + 200]], [IN[4], [1500, -2700, R[3] + 200], 0]], to: [0, -500, R[3] + 2500], power: 115, cone: 88, feather: 80, shadow: 60, soft: 60, color: '#fff2dd', life: [IN[3] - 0.6, IN[4] + 0.2], name: 'moving sun' });

  /* 4 You can't fake the bass in your chest. : speaker stacks left and right, the cones hit you */
  var l4 = room(4, '#8d0f1c', { dw: 1100 }), beat = [T(21), T(23), T(26)];
  function speaker(x, ry) { var u; for (u = 0; u < 2; u++) ST.card(s, 'speaker', 900, 900, { x: x, y: -460 - u * 930, z: R[4] + 1750, ry: ry, life: l4, r: 30 }, function (c) { c.hold(s.rect(900, 900, { r: 30, x: 0, y: 0, fill: '#17151a', name: 'cabinet' }), 0, { diffuse: 90 }); var r = [800, 700, 560, 420, 240], cc = ['#2b2830', '#0c0b0e', '#24212a', '#131116', '#3a3540'], w, m; for (m = 0; m < 5; m++) { w = c.hold(s.oval(r[m], r[m], { x: 0, y: 0, fill: cc[m], name: 'cone' }), -6 - (m > 1 ? (m - 1) * 5 : 0), { diffuse: 90, spec: 60 }); if (m > 1) { var K = [[l4[0], 100]], e; for (e = 0; e < 3; e++) { K.push([beat[e] - 0.03, 100, 'hold']); K.push([beat[e] + 0.04, 112, 'out']); K.push([beat[e] + 0.34, 100, 'back']); } w.anim('scale', K); } } }); }
  speaker(-1080, -24); speaker(1080, 24);
  word(4, 'YOU CAN\'T FAKE', 214, 0, 1330, '#ffe9d6', '#b5604f', { y: -400 }); var bass = word(4, 'THE BASS', 400, 0, 1250, '#ffe9d6', '#c0503c', { depth: 70 }), chest = word(4, 'IN YOUR CHEST', 205, 0, 800, '#ffe9d6', '#b5604f');
  drop(bass, beat[1] + 0.02, 1500, 30); chest.swing(T(24), -100, 0.55); for (i = 0; i < 3; i++) if (i !== 1) cam.shake(beat[i], 16); ST.puff(s, { t: beat[1] + 0.02, x: 0, z: R[4] + 1200, w: 1100, color: '#ffb49a' });
  ST.lamp(s, 'spot', { from: [900, -2200, R[4] - 1200], to: [0, -300, R[4] + 1300], power: 118, cone: 68, feather: 80, shadow: 72, soft: 36, color: '#ffd9c0', on: IN[4] - 0.35, how: 'fade', dur: 0.4, life: [IN[4] - 0.4, IN[5] + 0.2] });

  /* 5 You can't download the lights. : dark. Stage lamps bang on one after the other, you can see the light */
  var l5 = room(5, '#3c3c4a', { dw: 1100 });
  // ok: off-centre by accident
  word(5, 'YOU CAN\'T', 310, 0, 1400, '#f3efe6', '#6a6660', { y: -555 }).letters('flip', { t: T(27) - 0.05, each: 0.03, dur: 0.4 }); word(5, 'DOWNLOAD', 288, 0, 1400, '#f3efe6', '#6a6660', { y: -275 }).letters('dive', { t: T(29) - 0.15, each: 0.03, dur: 0.45 }); word(5, 'THE LIGHTS', 290, 0, 1400, '#ffe2b4', '#8a5a22');
  var bx = [-900, -300, 300, 900], bt = [T(27) + 0.05, T(29), T(30), T(31)], bc = ['#ffb25e', '#fff0d2', '#fff0d2', '#ffb25e'];
  for (i = 0; i < 4; i++) { ST.beam(s, { x: bx[i], y: -3000, z: R[5] + 1850, length: 3000, w0: 50, w1: 900, rot: (i - 1.5) * -7, color: bc[i], op: 62, life: [bt[i], IN[6] + 0.1] }); ST.lamp(s, 'spot', { from: [bx[i], -2900, R[5] + 900], to: [bx[i] * 0.55, 0, R[5] + 1400], power: 130, cone: 46, feather: 70, shadow: i === 1 ? 70 : 0, soft: 30, color: bc[i], on: bt[i], life: [bt[i] - 0.05, IN[6] + 0.2], name: 'stage lamp ' + (i + 1) }); }
  ST.lamp(s, 'point', { from: [0, -900, R[5] - 700], power: 34, color: '#8fa4ff', life: [IN[5] - 0.3, IN[6] + 0.1], name: 'blue fill' }); ST.motes(s, { x: 0, y: -100, z: R[5] + 900, w: 1700, h: 1700, d: 1500, n: 26, life: l5 });

  /* 6 Pictures can be saved. Nights can't. : prints stand on the floor. Then someone switches the light off */
  var l6 = room(6, '#1f8f5f', { dw: 1100 }), off = T(36) - 0.3;
  function print(x, z, ry, k2) { return ST.card(s, 'print', 700, 860, { x: x, y: -430 * k2, z: R[6] + z, ry: ry, life: l6, r: 6 }, function (c) { c.hold(s.rect(700, 860, { x: 0, y: 0, r: 6, fill: '#f7f4ec', name: 'paper' }), 0); c.hold(s.image('stage.jpg', { cover: [620, 660], x: 0, y: -55, name: 'photo' }), -3, { diffuse: 70 }); }); }
  print(-760, 1500, -24, 1); print(760, 1700, 22, 1); print(-1150, 2150, -30, 1); print(1180, 2350, 30, 1);
  var pc = word(6, 'PICTURES', 340, 0, 1200, '#f7f4ec', '#8fb8a2', { y: -225 }), sv = word(6, 'CAN BE SAVED', 226, 0, 1200, '#f7f4ec', '#8fb8a2'); pc.topple(off, 80, { dur: 0.4 }); sv.topple(off + 0.03, 84, { dur: 0.4 });
  ST.lamp(s, 'spot', { from: [-1100, -2000, R[6] - 1400], to: [60, -300, R[6] + 1400], power: 112, cone: 66, feather: 80, shadow: 62, soft: 42, color: '#fff3df', off: off, life: [IN[6] - 0.5, off + 0.3] });
  var nt = s.text('NIGHTS\nCAN\'T', { font: 'tall', size: 430, x: 0, y: 0, ay: 'base', lead: 0.95, color: '#ff3b2a', name: 'neon' }); nt.three(); nt.pos(0, -640, R[6] + 1250); ST.mat(nt, { casts: 0, shadows: 0, lights: 0 }); nt.fx('glow', { threshold: 60, radius: 90, intensity: 1.1 }); nt.life(T(36) - 0.03, IN[7] + 0.1); nt.anim('op', [[T(36) - 0.03, 80], [T(36) + 0.04, 15, 'hold'], [T(36) + 0.1, 100, 'hold'], [T(36) + 0.2, 45, 'hold'], [T(36) + 0.27, 100, 'hold']]);
  ST.lamp(s, 'point', { from: [0, -900, R[6] + 1250], power: 85, color: '#ff2a1c', on: T(36) + 0.1, life: [T(36), IN[7] + 0.1], name: 'light of the neon' });

  /* 7 Let them watch. : three blocks fall on top of each other */
  var l7 = room(7, '#ffc51f', { dw: 1300, dh: 2900 }), w1 = drop(word(7, 'LET', 760, 0, 2300, '#fffaf0', '#b9922a', { depth: 110 }), T(38) + 0.04, 1900, 24, { tilt: 5 }), w2, w3;
  w2 = drop(word(7, 'THEM', 480, 0, 1500, '#e8341c', '#7c1608', { depth: 90 }), T(39) + 0.12, 1900, 24, { tilt: -6 }); w3 = drop(word(7, 'WATCH', 345, 0, 820, '#16120c', '#5e4708', { depth: 70, spec: 3 }), T(40) + 0.1, 1900, 38, { tilt: 7 }); ST.puff(s, { t: T(38) + 0.04, x: 0, z: R[7] + 2250, w: 900, color: '#fff0c0' });
  ST.lamp(s, 'spot', { from: [1300, -2800, R[7] - 100], to: [0, -400, R[7] + 1500], power: 112, cone: 86, feather: 80, shadow: 60, soft: 40, color: '#fff6e4', life: [IN[7] - 0.4, IN[8] + 0.3] });

  /* 8 You will be there. : out onto the stage */
  var z8 = R[8], bk = s.image('stage.jpg', { cover: [4200, 6000], x: 0, y: 0, name: 'the crowd' }); bk.three(); bk.pos(0, -1500, z8 + 4200); ST.mat(bk, { casts: 0, shadows: 0, lights: 0 }); bk.life(IN[8] - 0.9, END); bk.anim('op', [[17.05, 100], [17.5, 12, 'ioSoft']]); ST.floor(s, '#1a120d', { z: z8 + 2000, w: 6000, h: 4400, life: [IN[8] - 0.9, END], name: 'floor 8' });
  word(8, 'YOU WILL', 372, 0, 2300, '#fff4e2', '#a8562a', { y: -765, depth: 90 }).letters('dive', { t: T(41) - 0.25, each: 0.03, dur: 0.45 }); var e2 = word(8, 'BE THERE', 372, 0, 2300, '#fff4e2', '#a8562a', { y: -400, depth: 90 }); drop(e2, T(44) + 0.02, 1500, 30, { dur: 0.32 });
  /* the sign with the date comes on, then the lamps go out one after the other and only the sign is left */
  var sg = s.text('FRIDAY 22:00', { font: 'tall', size: 250, x: 0, y: 0, ay: 'base', color: '#ff4a2a', name: 'sign' }), t9 = 16.05; sg.three(); sg.pos(0, -90, z8 + 2150); ST.mat(sg, { casts: 0, shadows: 0, lights: 0 }); sg.fx('glow', { threshold: 60, radius: 80, intensity: 1.1 }); sg.life(t9, END); sg.anim('op', [[t9, 80], [t9 + 0.07, 15, 'hold'], [t9 + 0.14, 100, 'hold'], [t9 + 0.24, 40, 'hold'], [t9 + 0.3, 100, 'hold']]);
  ST.lamp(s, 'point', { from: [0, -200, z8 + 1900], power: 95, color: '#ff3a1c', on: t9 + 0.14, life: [t9, END], name: 'light of the sign' });
  for (i = 0; i < 4; i++) { var bb = ST.beam(s, { x: [-1100, -420, 420, 1100][i], y: -3300, z: z8 + 3000, length: 3600, w0: 60, w1: 1000, rot: 0, color: i % 3 ? '#fff0d2' : '#ff9a4a', op: 22, life: [IN[8] - 0.4, 17.05 + i * 0.12] }); bb.expr('rot', 'Math.sin(time*' + (0.9 + i * 0.17) + '+' + i * 1.4 + ')*16'); }
  ST.lamp(s, 'spot', { from: [-900, -2300, z8 - 300], to: [0, -500, z8 + 2300], power: 120, cone: 70, feather: 80, shadow: 70, soft: 30, color: '#ffe6c4', off: 17.4, life: [IN[8] - 0.4, 17.7] }); ST.lamp(s, 'point', { from: [0, -1400, z8 + 3000], power: 40, color: '#ff7a2a', life: [IN[8] - 0.4, END], name: 'glow behind' }); ST.motes(s, { x: 0, y: -100, z: z8 + 1300, w: 1500, h: 2000, d: 1700, n: 30, seed: 5, life: [IN[8] - 0.4, END] });

  /* the flight */
  function p(i, x, y, z) { return [x, y, R[i] + z]; }
  cam.fly([
    [0, { pos: p(0, -620, -900, -350), at: p(0, -80, -720, 1200), roll: 5 }], [T(4), { pos: p(0, 160, -1000, -1050), at: p(0, 0, -400, 1150), roll: -1, focus: p(0, 0, -200, 860) }, 0.55],
    [IN[1] - 0.12, { pos: p(0, 60, -1500, 1500), at: p(1, 0, -600, 700), roll: 0, focus: null }], [IN[1] + 0.32, { pos: p(1, 1050, -760, -520), at: p(1, 0, -330, 1250), roll: 3 }, 0.55], [T(7) + 0.4, { pos: p(1, -560, -420, -660), at: p(1, 0, -350, 1250), roll: -2 }, 0.65],
    [IN[2] + 0.02, { pos: p(1, 0, -1300, 1900), at: p(2, 0, -500, 900), roll: 0 }], [T(10) + 0.2, { pos: p(2, 700, -1760, -860), at: p(2, 30, -80, 1250), roll: 3, focus: p(2, 0, -100, 900), blur: 30 }, 0.55], [T(12) + 0.22, { pos: p(2, -760, -1500, -640), at: p(2, 0, -90, 1250), roll: -4 }, 0.65],
    [IN[3] + 0.06, { pos: p(3, 0, -1500, -1100), at: p(3, 0, -600, 1500), roll: 0, focus: null, blur: 46 }], [T(17) + 0.1, { pos: p(3, 200, -900, -620), at: p(3, 0, -640, 2300), roll: 1 }, 0.55],
    [IN[4] - 0.06, { pos: p(3, -210, -420, 2620), at: p(4, 0, -420, 900), roll: 0 }], [T(23) + 0.15, { pos: p(4, -420, -130, -760), at: p(4, 0, -480, 1250), roll: -4 }, 0.55], [T(26) + 0.2, { pos: p(4, 380, -980, -880), at: p(4, 0, -250, 1150), roll: 3, focus: p(4, 0, -200, 930) }, 0.65],
    [IN[5] + 0.06, { pos: p(4, -120, -900, 1750), at: p(5, 0, -520, 1100), roll: 0, focus: null }], [T(31) + 0.16, { pos: p(5, -360, -330, -640), at: p(5, 0, -540, 1400), roll: -2 }, 0.55],
    [IN[6] - 0.08, { pos: p(5, 60, -1250, 2100), at: p(6, 0, -500, 1200), roll: 0 }], [T(33) + 0.08, { pos: p(6, 700, -430, -760), at: p(6, 40, -400, 1250), roll: 3 }, 0.65], [T(35) + 0.35, { pos: p(6, -520, -700, -700), at: p(6, -20, -380, 1250), roll: -2 }, 0.65], [T(37) + 0.3, { pos: p(6, 0, -820, -800), at: p(6, 0, -720, 1300), roll: 0 }, 0.65],
    [IN[7] + 0.02, { pos: p(7, 0, -1500, -1500), at: p(7, 0, -500, 1500) }], [T(40) + 0.3, { pos: p(7, -380, -1800, -1000), at: p(7, 0, -300, 1500), roll: 3 }, 0.55],
    [IN[8] + 0.16, { pos: p(8, 0, -1900, -900), at: p(8, 0, -900, 2300), roll: 0 }], [T(44) + 0.4, { pos: p(8, -280, -480, 60), at: p(8, 0, -720, 2300), roll: -1.5 }, 0.55], [END - 0.1, { pos: p(8, 220, -620, 200), at: p(8, 0, -640, 2300), roll: 0.5 }, 0.2]
  ]);
});
ST.finish(f.main, { bloom: 0.3, grain: 2 });

/* sound: only what you see. Falls land, lamps clunk, dominoes knock, the air moves when the camera flies */
f.music('music.wav', -15);
f.sfx('drop', T(2) + 0.06, -7); f.sfx('thud', T(4) + 0.04, -9); f.sfx('whoosh_long', IN[1], -13);
f.sfx('clunk', k1[0], -8); f.sfx('clunk', k1[1], -8); f.sfx('clunk', k1[2], -7); f.sfx('whoosh', IN[2], -13); f.sfx('switch', IN[2] - 0.24, -10);
for (var n = 0; n < 6; n++) f.sfx('domino', T(11) - 0.24 + n * 0.1 + 0.46, -9 + n * 0.5);
f.sfx('whoosh_long', IN[3], -14); f.sfx('swish', T(13) + 0.15, -17); f.sfx('swish', T(16) + 0.1, -16); f.sfx('whip', IN[4] - 0.06, -8);
f.sfx('boom', T(21), -9); f.sfx('slam', T(23) + 0.02, -5); f.sfx('boom', T(26), -8); f.sfx('whoosh', IN[5], -13);
f.sfx('clunk', T(27) + 0.05, -8); f.sfx('clunk', T(29), -8); f.sfx('clunk', T(30), -8); f.sfx('clunk', T(31), -6); f.sfx('whoosh_long', IN[6], -13);
f.sfx('switch', T(36) - 0.3, -5); f.sfx('drop', T(36) + 0.1, -11); f.sfx('whoosh', IN[7], -12);
f.sfx('thud', T(38) + 0.04, -5); f.sfx('thud', T(39) + 0.12, -5); f.sfx('slam', T(40) + 0.1, -5); f.sfx('riser', IN[8], -12);
f.sfx('slam', T(44) + 0.02, -5); f.sfx('switch', 16.19, -9); f.sfx('clunk', 17.05, -10); f.sfx('clunk', 17.17, -10); f.sfx('clunk', 17.29, -9); f.sfx('clunk', 17.41, -6);
f.done();
