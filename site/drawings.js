// The drawings share one oblique projection. Coordinates on a part are measured
// from its back left corner, with positive z moving down the assembly.
const drawing = (() => {
  const X = 267, Y = 70;
  const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("");
  const point = (x, y, z) => [X + x - .78 * y, Y + .32 * x + .46 * y + z];
  const plane = (z, body, x = 0, y = 0) =>
    `<g transform="matrix(1 .32 -.78 .46 ${point(x,y,z).join(" ")})">${body}</g>`;
  const rect = (x,y,w,h,r=0,fill="none",weight=1) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke-width="${weight}"/>`;
  const line = (d, weight=1) => `<path d="${d}" stroke-width="${weight}"/>`;
  const circle = (x,y,r,fill="none",weight=1) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke-width="${weight}"/>`;
  const label = (x,y,txt,size=13) =>
    `<text x="${x}" y="${y}" font-size="${size}" fill="currentColor" stroke="none">${txt}</text>`;
  const blue="url(#enamel)", dark="var(--shadow)", edge="url(#edge)", ink="currentColor";

  // Project the visible edge between the two rounded faces. Tangent points
  // keep the outside silhouette smooth even on the small cylindrical parts.
  function block(x,y,z,w,h,d,r,top=blue,side=edge,weight=1.6) {
    const u = r * (1 - 1 / Math.hypot(1,.78)), v = r * (1 - .78 / Math.hypot(1,.78));
    const [a,b] = point(x+u,y+h-v,z);
    const [c,e] = point(x+w-u,y+v,z);
    return plane(z+d,rect(x,y,w,h,r,side,weight)) +
      `<path d="M${a} ${b}v${d}L${c} ${e+d}v-${d}Z" fill="${side}" stroke="none"/>` +
      line(`M${a} ${b}v${d}M${c} ${e}v${d}`,weight) +
      plane(z,rect(x,y,w,h,r,top,weight));
  }
  function post(x,y,z,r,d) {
    return block(x-r,y-r,z,r*2,r*2,d,r,blue,edge,1.2) +
      plane(z,circle(x,y,r*.54,dark)+circle(x,y,r*.75,"none",.6));
  }
  const corners = [[24,24],[308,24],[24,187],[308,187]];
  function screw(x,y,z) {
    return block(x-5,y-5,z+6,10,10,29,5,dark,dark,1) +
      repeat(9,i => plane(z+9+i*3,circle(x,y,5.5,"none",.8))) +
      block(x-11,y-11,z,22,22,8,11,blue,edge,1.4) +
      plane(z,circle(x,y,9,"none",.8)+line(`M${x-6} ${y}h12m-6 -6v12`,2));
  }
  function display(timer) {
    const face = block(44,36,-6,201,139,6,14,edge) +
      plane(-6,rect(49,41,191,129,10,blue)+rect(56,48,177,115,7,dark,1.5)+
        rect(59,51,171,109,5,"none",.6));
    const sun = circle(95,94,14,"none",3) +
      repeat(12,i=>`<path d="M95 68v5" transform="rotate(${i*30} 95 94)" stroke-width="2.5"/>`) +
      `<path d="M80 115 Q70 115 70 106 Q70 97 80 97 A13 13 0 0 1 105 101 Q117 101 117 108 Q117 115 110 115Z" fill="${dark}" stroke-width="2.7"/>`;
    return face + plane(-6,
      (timer ? label(68,117,"25:00",51) : sun + label(126,115,"23°",56) +
        line("M75 129H212",.8) + label(82,150,"48%   1013 hPa",15)) +
      (timer ? repeat(24,i=>rect(73+i*6,135,2,8,0,ink,.5)) : ""));
  }
  function button(x,y,r) {
    return plane(0,circle(x,y,r+3,dark,1.2)) +
      block(x-r,y-r,-8,2*r,2*r,8,r,blue,edge,1.3) +
      plane(-8,circle(x,y,r-2,"none",.8));
  }
  function lid(type) {
    const timer = type === 1;
    const speaker = type === 2;
    const front = `<g transform="matrix(1 .32 0 1 ${point(0,211,0).join(" ")})">
      ${repeat(12,i=>rect(52+i*9,16,4,20,2,dark,1))}
      ${rect(236,20,37,12,6,dark,1.2)+rect(242,24,25,3,1,blue,.8)}
      ${circle(219,26,2.6,ink)}
    </g>`;
    const side = `<g transform="matrix(-.78 .46 0 1 ${point(332,0,0).join(" ")})">
      ${repeat(15,i=>rect(46+i*8,13,3,25,1.5,dark,.9))}
    </g>`;
    const grille = plane(0, circle(143,106,91,dark,2)+circle(143,106,86)+
      repeat(9,i=>repeat((i+1)*6,j=>{
        const angle=j*Math.PI/((i+1)*3);
        return circle(143+9*(i+1)*Math.cos(angle),106+9*(i+1)*Math.sin(angle),2.8,blue,.85);
      })));
    return block(0,0,0,332,211,55,30,blue) +
      plane(50, line("M0 181 Q0 211 30 211H302Q332 211 332 181V30",.85)) +
      front + side +
      plane(0,rect(5,5,322,201,25,"none",.85) +
        corners.map(([x,y])=>circle(x,y,7,dark)+circle(x,y,4)).join("")) +
      (speaker ? grille : display(timer)) +
      (timer || speaker ? button(283,78,25)+plane(-8,line("M283 56v9",2)) :
        plane(0,repeat(7,i=>rect(265,47+i*9,32,4,2,dark,1)))) +
      button(266,128,10)+button(297,128,10) +
      plane(-8,line("M261 128h10m-5 -5v10M292 128h10",1.5)) +
      corners.map(([x,y])=>screw(x,y,-53)).join("");
  }
  function chip(x,y,w,h,n) {
    const pins = repeat(n,i=>{
      const px=x+4+i*(w-8)/(n-1);
      return rect(px-1.5,y-6,3,8,1,ink,.6)+rect(px-1.5,y+h-2,3,8,1,ink,.6);
    });
    return plane(182,pins) + block(x,y,171,w,h,11,2,dark,edge,1.1) +
      plane(171,rect(x+3,y+3,w-6,h-6,1,"none",.7)+circle(x+7,y+7,2,ink,.6));
  }
  function board() {
    const tracks = repeat(7,i=>line(`M${49+i*6} 54v${49+i*3}l27 27v${31-i*3}l14 14h${70-i*6}`,.75) +
      line(`M${300-i*6} 46v30l-34 34v${42-i*4}l-8 8h-42`,.85)+
      line(`M${96+i*8} 30v29l30 30v40l12 12h32`,.8));
    const pads = repeat(30,i=>circle(50+i*8,188,2.5,dark,.85)+circle(50+i*8,23,2.5,dark,.85))+
      repeat(17,i=>circle(24,41+i*8,2,dark,.8)+circle(308,41+i*8,2,dark,.8));
    const parts = repeat(6,i=>block(114+i*14,156,176,8,10,6,1,blue,edge,.9))+
      repeat(4,i=>block(274,79+i*16,175,15,8,7,1,blue,edge,1));
    const module = block(108,57,165,118,80,17,4,blue,edge,1.3) +
      plane(165,rect(113,62,108,70,2)+
        repeat(5,i=>line(`M${121+6*i} 72v${i%2?32:44}`,1.8))+
        repeat(10,i=>rect(151+i*7,127,4,5,0,dark,.6))) +
      block(149,63,153,66,59,12,3,blue,edge,1.2) +
      plane(153,rect(152,66,60,53,1,"none",.7)+label(158,93,"ESP32",14)+
        repeat(3,i=>line(`M159 ${101+4*i}h${40-i*5}`,.8)));
    return block(12,12,182,308,187,7,13,blue,edge,1.5) +
      plane(182,`<g opacity=".69">${tracks}</g>`+pads+corners.map(([x,y])=>circle(x,y,8)+circle(x,y,5,dark)).join("")) +
      chip(47,63,43,36,7) + chip(214,139,37,29,6) + parts +
      module + post(78,144,156,11,26) + post(56,144,156,9,26) +
      block(253,163,164,37,35,18,2,blue,edge,1.2) +
      `<g transform="matrix(1 .32 0 1 ${point(253,198,164).join(" ")})">
        ${rect(3,3,31,12,4,dark)+rect(8,7,21,3,1,blue)}
      </g>`;
  }
  function base() {
    const floor = rect(13,13,306,185,18,dark,1.4)+rect(18,18,296,175,14,"url(#floor)",.8)+
      rect(28,28,276,155,10,"none",.9) +
      repeat(11,i=>rect(119+i*9,84,4,43,2,dark,.9));
    const walls = `<path d="M12 176V36Q12 12 36 12H296Q320 12 320 36V165L295 143V63H61V146Z" fill="${edge}" stroke="none"/>`;
    return block(0,0,318,332,211,50,30,blue) +
      plane(360,line("M0 181Q0 211 30 211H302Q332 211 332 181V30",.9)) +
      plane(318,rect(5,5,322,201,25)+floor+walls+
        line("M12 176V36Q12 12 36 12H296Q320 12 320 36V177",1.4)+
        line("M12 113L61 63H295L320 81M61 63V38M295 63V38",1)+
        repeat(7,i=>line(`M${95+i*5} 13l-31 40`,.6))+
        repeat(7,i=>line(`M${232+i*5} 13l-31 40`,.6))) +
      [[78,73],[269,73],[78,150],[269,150]].map(([x,y])=>post(x,y,309,10,36)).join("")+
      corners.map(([x,y])=>post(x,y,294,13,28)).join("");
  }
  function guides() {
    const axes = corners.map(([x,y])=>{
      const [a,b] = point(x,y,-65);
      return line(`M${a} ${b}v455`,1);
    }).join("");
    return `<g opacity=".58" stroke-dasharray="6 6">${axes}</g>
      <g opacity=".45">
        ${line("M55 152L307 3M112 20L653 193M48 202L487 343M372 324L651 160M50 387L489 528M369 508L644 346M49 522L489 663M377 669L649 509",.85)}
        ${line("M103 131V578M599 147V569M268 22V495M434 228V666",.7)}
      </g>
      <g opacity=".87">
        <g transform="translate(296 30) rotate(17.74)">
          ${line("M-15 0H358M0 -8V8M349 -8V8",.9)}
          <path d="M0 0l12 -2v4ZM349 0l-12 -2v4Z" fill="currentColor"/>
          ${label(156,-9,"90 mm")}
        </g>
        <g transform="translate(66 144) rotate(-30.52)">
          ${line("M-9 0H206M0 -8V8M191 -8V8",.9)}
          <path d="M0 0l10 -2v4ZM191 0l-10 -2v4Z" fill="currentColor"/>
          ${label(77,-9,"60 mm")}
        </g>
      </g>`;
  }
  function note(x,y,dx,dy,text) {
    const left=dx<0;
    return `<g transform="translate(${x} ${y})">
      ${line(`M0 0l${dx} ${dy}h${left ? -64 : 64}`,1.2)}
      ${circle(0,0,7,dark)+circle(0,0,3,"var(--accent)",0)}
      <g text-anchor="${left ? "start" : "end"}">${label(dx+(left?-64:64),dy-10,text,14)}</g>
    </g>`;
  }
  return type => `<defs>
    <linearGradient id="enamel" x2=".45" y2="1">
      <stop stop-color="#2465da"/><stop offset="1" stop-color="#1249bd"/>
    </linearGradient>
    <linearGradient id="edge" x2="1" y2=".2">
      <stop stop-color="#0e399c"/><stop offset=".08" stop-color="#1d55c8"/>
      <stop offset=".65" stop-color="#1044b0"/><stop offset=".69" stop-color="#1f59cb"/>
      <stop offset=".75" stop-color="#0b369e"/><stop offset="1" stop-color="#0e42b1"/>
    </linearGradient>
    <pattern id="floor" width="5" height="5" patternUnits="userSpaceOnUse">
      <path d="M0 5L5 0" stroke="currentColor" opacity=".3" stroke-width=".6"/>
    </pattern>
  </defs>
  ${guides()}
  <g class="base">${base()}</g>
  <g class="board">${board()}</g>
  <g class="lid">${lid(type)}</g>
  ${note(443,157,112,-84,type===2?"Speaker":"Display")}
  ${note(179,339,-73,57,"Board")}
  ${note(504,543,93,37,"Case")}`;
})();
