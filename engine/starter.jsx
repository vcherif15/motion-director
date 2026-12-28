/* NAME: what the film is. One line: what the viewer must feel at the end. Size, beat length. */
var C = { bg: '#101014', ink: '#ffffff', hit: '#ff4b1f' };          /* 2 or 3 colours and one accent */
var f = MG.film({ name: 'My film', w: 1080, h: 1920, fps: 30, dur: 6, bg: C.bg, fonts: { main: 'POSTSCRIPT-NAME' } });   /* names: mo.py font <film> "Family:700" */

/* 0.0 first scene: what is said, what moves, how it leaves */
f.scene('Opening', 0, 3.15, function (s) {
  s.bg(C.bg);
  var w = s.world([[0, { zoom: 1.12 }], [0.9, { zoom: 1 }, 'out'], [3, { zoom: 1.04 }, 'drift'], [3.15, { zoom: 2.2 }, 'in']]);
  var a = s.text('Say one\nthing', { size: 230, max: 960, y: 900, color: C.ink, track: -30, lead: 0.98, parent: w });
  a.reveal({ by: 'word', style: 'riseblur', t: -0.3, each: 0.12, dur: 0.6 });   /* starts before 0: the first frame already shows something */
});

/* 3.0 the next scene continues the movement: it starts large and settles */
f.scene('Ending', 3.05, 6, function (s) {
  s.bg(C.hit);
  var w = s.world([[0, { zoom: 0.72 }], [0.7, { zoom: 1 }, 'out'], [2.95, { zoom: 1.05 }, 'drift']]);
  s.text('then stop.', { size: 210, max: 960, color: C.bg, track: -30, parent: w }).reveal({ by: 'char', style: 'rise', t: 0, each: 0.025, dur: 0.5 });
});

/* sound: python3 tools/sound.py fx <film>/assets/sound whoosh hit   and   music <film>/assets/sound/music.wav --style drive --bpm 120 --dur 6 --end 5
   f.music('music.wav', -12); f.sfx('whoosh', 3.08, -10); */
f.done();
