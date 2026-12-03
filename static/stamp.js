// A two-colour woodcut, drawn locally so the box keeps its illustration offline.
const paperCanvas = document.querySelector('#stamp');
if (paperCanvas) {
  const ink = paperCanvas.getContext('2d');
  ink.scale(paperCanvas.width / 192, paperCanvas.height / 160);
  ink.lineCap = ink.lineJoin = 'round';
  const palette = getComputedStyle(document.documentElement);
  const pigment = name => palette.getPropertyValue('--' + name).trim();
  const red = pigment('accent'), wash = pigment('accent-bg'), paper = pigment('paper');
  function print(path, fill, stroke = red, weight = 1) {
    const shape = new Path2D(path);
    if (fill) { ink.fillStyle = fill; ink.fill(shape); }
    if (stroke) { ink.lineWidth = weight; ink.strokeStyle = stroke; ink.stroke(shape); }
  }
  // Post, rounded metal housing and the folded letter at the door.
  print('M91 82 L105 80 L104 141 L100 145 L90 143 Z', wash);
  print('M100 85 L105 82 L104 141 L100 145 Z', red);
  for (let x = 93; x < 100; x += 2.6) print(`M${x} 95 q-1 17 0 24 t-.6 20`, null, red, .5);
  print('M60 71 L61 88 L84 100 L143 83 L142 76 Z', red);
  print('M55 81 L55 60 Q54 36 73 30 L120 18 Q144 13 149 42 L150 73 L83 93 Z', red);
  print('M56 80 L56 57 Q56 39 69 36 Q83 34 88 57 L88 90 Z', wash, red, 2);
  print('M59 77 L59 57 Q59 42 68 40 Q80 38 84 58 L84 85 Z', null, red, .85);
  print('M62 55 L79 59 L80 64 L62 59 Z', red);
  print('M60 57 L42 50 L23 61 L56 74 L73 62 Z', paper, red, 1.4);
  print('M24 61 L50 63 L42 51 M51 63 L56 73', null, red, .85);
  print('M89 63 L147 47 M90 87 L147 71', null, paper, .85);
  for (let i = 0; i < 9; i++) print(`M${78+i*1.2} ${32+i*2.3} q18 -6 44 -12`, null, wash, .56);
  // Flag, brass pivot and highlights in the ink.
  print('M110 59 L108 29 L122 25 L123 34 L113 37 L116 58 Z', wash, red, 1.2);
  ink.beginPath(); ink.arc(113,60,2.7,0,Math.PI*2); ink.fillStyle=paper; ink.fill();
  for (let i=0;i<13;i++) print(`M${92+i*4} ${84-i*1.05} l2 -3`,null,wash,.55);
  // Fine grasses around the post. Fixed coordinates keep each impression identical.
  const grass = 'M37 145 Q47 137 51 121 M47 137 Q39 131 40 127 Q47 129 47 137 M49 130 Q55 125 56 121 Q51 122 49 130 M143 139 Q153 130 160 105 M152 126 Q145 121 145 117 Q151 119 152 126 M156 116 Q164 113 166 108 Q160 109 156 116';
  print(grass,null,red,1);
  const blades=[[47,143,-9,10],[55,142,5,8],[59,146,-3,6],[78,144,-5,11],[85,145,1,7],[111,143,4,10],[118,142,-2,6],[132,141,6,9],[143,138,-4,10],[155,138,8,8]];
  for(const [x,y,dx,h] of blades) print(`M${x} ${y} q${dx*.2} -3 ${dx} -${h}`,null,red,.8);
  print('M30 147 q20 -2 35 0 m5 -2 q14 -3 24 -1 m12 0 q18 -4 28 -2 m8 -2 l19 -2 m-86 10 l22 -1',null,red,.7);
}
