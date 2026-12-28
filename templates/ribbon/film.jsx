/* RIBBON: identity / announcement. Flat colour, one word at a time on a thick band, camera pulls back, the band becomes a bar graph. 1920x1080, beat = 0.5 s */
var C = {
  words: ['Come', 'see', 'what', 'we', 'made'],
  colors: ['#000000', '#ff1a00', '#f0b4ff', '#00f562', '#8450ff'], inks: ['#ffffff', '#000000', '#000000', '#000000', '#000000'],
  big: ['Open', 'Studio'], left: 'Open Studio', right: 'Friday 14 March', paper: '#e6e6e6'
};
var f = MG.film({ name: 'Ribbon', w: 1920, h: 1080, fps: 30, dur: 9.5, bg: '#000000', fonts: { main: 'HostGrotesk-Medium', bold: 'HostGrotesk-Bold' } });

f.scene('Ribbon', 0, 5.5, function (s) {
  var bg = s.bg('#ffffff'); bg.fx('fill', { color: [[2.35, '#ffffff'], [2.7, C.paper, 'ioSoft']] });
  var r = V_ribbon(s);
  /* 4.0: the strip becomes blocks. Colours step on 1/8 beats, heights follow */
  var i; for (i = 0; i < r.bands.length; i++) { r.bands[i].life(null, 4.0); r.texts[i].life(null, 4.0); }
  MV.blocks(s, { x: r.x, w: r.w, y: r.y, h: r.h, colors: C.colors, t: 4.0, steps: 5, each: 0.125, heights: [[4.25, [r.h * 1.5, r.h * 1.4, r.h * 1.3, r.h * 1.2, r.h * 1.1], 'out'], [4.6, [r.h * 1.3, r.h * 1.3, r.h * 1.3, r.h * 1.3, r.h * 1.3], 'io'], [5.2, [r.h * 0.5, r.h * 1.1, r.h * 2, r.h * 2.6, r.h * 3], 'io']] });
});
function V_ribbon(s) { return MV.ribbon(s, { words: C.words, colors: C.colors, inks: C.inks, h: 150, size: 80, times: [0, 0.5, 1, 1.5, 2], pull: 2.45, pullDur: 1.05 }); }

f.scene('Big', 5.5, 7.5, function (s) {
  s.bg(C.paper); var i;
  for (i = 0; i < 2; i++) { var t = s.text(C.big[i], { font: 'bold', size: 900, max: s.W * 0.88, color: '#000000', track: -40, 'in': i, out: i + 1 }); t.anim('scale', [[i, 104], [i + 1, 100, 'out']]); }
});
f.scene('Lockup', 7.5, 9.5, function (s) {
  s.bg('#000000'); var w = s.world([[0, { zoom: 1.05 }], [2, { zoom: 1 }, 'outSoft']]);
  var a = s.text(C.left, { font: 'bold', size: 190, y: 465, track: -30, parent: w }), b = s.text(C.right, { size: 104, y: 645, track: -15, parent: w });
  a.reveal({ by: 'char', style: 'rise', t: 0.05, each: 0.025, dur: 0.4 }); b.reveal({ by: 'char', style: 'rise', t: 0.3, each: 0.02, dur: 0.4 });
  /* the date takes the colours of the ribbon, one on each 1/8 beat */
  b.fx('fill', { color: [[0, C.colors[1]], [0.75, C.colors[2], 'hold'], [1, C.colors[3], 'hold'], [1.25, '#ffffff', 'hold']] });
});
f.music('music.wav', -5); f.sfx('whip', 2.95, -7); f.sfx('swipe', 0.45, -13); f.sfx('swipe', 0.95, -13); f.sfx('swipe', 1.45, -13); f.sfx('swipe', 1.95, -13); f.sfx('hit', 5.5, -5); f.sfx('hit', 6.5, -7); f.sfx('boom', 7.5, -7);
for (var k = 0; k < 5; k++) f.sfx('click', 4.125 + k * 0.125, -11);
f.done();
