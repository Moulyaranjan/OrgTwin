"""Animated 3D view on a 2D canvas (perspective projection, no WebGL, no CDN). Input is the Plotly figure."""
import json

HTML = """<style>body{margin:0;font:13px Inter,Segoe UI,sans-serif;color:#E2E8F0}
#w{background:radial-gradient(circle at 50% 45%,#172554,#070b18 70%);border:1px solid #312e81;border-radius:18px;overflow:hidden}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:10px;background:rgba(15,23,48,.8)}
button{background:linear-gradient(135deg,#1d4ed8,#6d28d9);color:#fff;border:1px solid #38bdf8;border-radius:9px;padding:6px 13px;cursor:pointer}
input[type=range]{flex:1;min-width:140px;accent-color:#22d3ee}canvas{display:block;width:100%;cursor:grab;touch-action:none}</style>
<div id=w><div class=bar><button id=play>▶ Play</button><button id=pause>❚❚ Pause</button><button id=back>◀ Step</button><button id=next>Step ▶</button>
<button id=names>Labels</button><button id=spin>⟳ Orbit</button><button id=reset>Reset view</button><button id=full>⛶ Full screen</button><input id=frame type=range min=0 value=0><b id=title></b></div>
<canvas id=c></canvas><div class=bar><b id=picked>Click a node to isolate its connections.</b></div><div class=bar id=legend>Drag: rotate · Shift+drag: pan · Wheel: zoom · ● employee ◆ project ⬢ skill</div></div>
<div id=tip style="position:fixed;display:none;background:#0f172a;border:1px solid #38bdf8;padding:7px 10px;border-radius:9px;white-space:pre;pointer-events:none"></div>
<script>
const F=__DATA__, L=__LABELS__, COL=__COLORS__, $=i=>document.getElementById(i), c=$('c'), g=c.getContext('2d');
for(const k in COL) $('legend').insertAdjacentHTML('beforeend',`<span><i style="color:${COL[k]}">●</i> ${k}</span>`);
let sel=null, names=true, ver=0, n=0, prev=0, t0=0, yaw=.6, tilt=.75, zoom=1, px=0, py=0, drag=null, timer=null, orbit=false, dots=[];
$('frame').max=F.length-1;
let R=1; for(const f of F) for(const t of f.traces) t.x.forEach((x,i)=>{if(x!=null) R=Math.max(R,Math.hypot(x,t.y[i]))});
const key=(t,i)=>[t.x[i],t.y[i],t.z[i]].join();
const maps=F.map(f=>{const m={};for(const t of f.traces){ if(t.lines){for(let i=0;i+1<t.x.length;i+=3) m[t.name+key(t,i)+key(t,i+1)]=1}
 else t.x.forEach((_,i)=>m[t.name+key(t,i)]=Array.isArray(t.color)?t.color[i]:t.color)} return m});
function draw(now){
 const dpr=devicePixelRatio||1, W=c.clientWidth, H=c.clientHeight; if(c.width!=W*dpr){c.width=W*dpr;c.height=H*dpr} g.setTransform(dpr,0,0,dpr,0,0); g.clearRect(0,0,W,H);
 const a=Math.max(0,Math.min(1,(now-t0)/500)), f=F[n], old=maps[prev], items=[], S=Math.min(W/(2.15*R),H/(2.05*R))*zoom; dots=[];
 const P=(x,y,z)=>{const u=x*Math.cos(yaw)-y*Math.sin(yaw), v=x*Math.sin(yaw)+y*Math.cos(yaw), zz=z-5;
  const up=zz*Math.cos(tilt)+v*Math.sin(tilt), d=v*Math.cos(tilt)-zz*Math.sin(tilt), k=3.5*R/(3.5*R+d); return [W/2+px+u*S*k, H*.47+py-up*S*k, d, k]};
 const line=(p,q,col,w,al)=>items.push([(p[2]+q[2])/2,()=>{g.strokeStyle=col;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1]);
   g.globalAlpha=al*.16;g.lineWidth=w*4;g.stroke();g.globalAlpha=al;g.lineWidth=w;g.stroke();g.globalAlpha=1}]);
 for(const t of f.traces){
  if(t.lines){for(let i=0;i+1<t.x.length;i+=3){const fresh=!old[t.name+key(t,i)+key(t,i+1)];
    line(P(t.x[i],t.y[i],t.z[i]),P(t.x[i+1],t.y[i+1],t.z[i+1]),t.color,t.name=='Assignments'?1.6:.8,(t.name=='Assignments'?.75:t.name=='Skills'?.55:.45)*(fresh?a:1)*(!sel||key(t,i)==sel||key(t,i+1)==sel?1:.07))}}
  else t.x.forEach((x,i)=>{const p=P(x,t.y[i],t.z[i]), k=key(t,i), col=Array.isArray(t.color)?t.color[i]:t.color, was=old[t.name+k];
    const size=Array.isArray(t.size)?t.size[i]:t.size, r=Math.max(3.5,size*S*R*.0017*p[3])*(was?1:a);
    items.push([p[2],()=>{ g.fillStyle=col;g.globalAlpha=.16;g.beginPath();g.arc(p[0],p[1],r*1.8,0,7);g.fill();g.globalAlpha=1;
     if(t.name=='Employees'){const q=g.createRadialGradient(p[0]-r*.35,p[1]-r*.35,r*.1,p[0],p[1],r);q.addColorStop(0,'#fff');q.addColorStop(.35,col);q.addColorStop(1,'#0b1020');g.fillStyle=q;g.beginPath();g.arc(p[0],p[1],r,0,7);g.fill()}
     else{const m=t.name=='Projects'?4:6; for(let j=0;j<m;j++){const u=j*6.283/m-1.571,v=(j+1)*6.283/m-1.571;g.fillStyle=col;g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(p[0]+r*Math.cos(u),p[1]+r*Math.sin(u));g.lineTo(p[0]+r*Math.cos(v),p[1]+r*Math.sin(v));g.fill();g.fillStyle=`rgba(0,0,0,${j/m*.5})`;g.fill()}}
     if(was&&was!=col&&a<1){g.strokeStyle=col;g.globalAlpha=1-a;g.lineWidth=2;g.beginPath();g.arc(p[0],p[1],r+22*a,0,7);g.stroke();g.globalAlpha=1}
     if(sel==k){g.strokeStyle='#facc15';g.lineWidth=2.5;g.beginPath();g.arc(p[0],p[1],r+6,0,7);g.stroke()} if(t.text&&names){g.font='600 11px Segoe UI';const s=t.text[i];g.fillStyle='rgba(7,11,24,.75)';g.fillRect(p[0]+r+2,p[1]-8,g.measureText(s).width+8,15);g.fillStyle='#e2e8f0';g.fillText(s,p[0]+r+6,p[1]+3)}}]);
    dots.push([p[0],p[1],r+4,t.hover[i],p[2],k])})}
 items.sort((x,y)=>y[0]-x[0]).forEach(i=>i[1]());
 g.font='700 12px Segoe UI';g.textAlign='center';for(const l of L){const p=P(l[1],l[2],l[3]);g.fillStyle='rgba(148,163,184,.85)';g.fillText(l[0].toUpperCase(),p[0],p[1])}g.textAlign='left';
 $('title').textContent=f.title; $('frame').value=n;
}
let last='';
function loop(now){if(orbit&&!drag)yaw+=.0025; const k=[n,ver,yaw,tilt,zoom,px,py,c.clientWidth,c.clientHeight].join(); if(k!=last||now-t0<600){last=k;draw(now)} requestAnimationFrame(loop)}
const go=i=>{i=Math.max(0,Math.min(F.length-1,i)); if(i!=n){prev=n;n=i;t0=performance.now();$('title').textContent=F[n].title;$('frame').value=n}}, stop=()=>{clearInterval(timer);timer=null};
$('play').onclick=()=>{stop(); if(n==F.length-1)go(0); timer=setInterval(()=>{go(n+1); if(n==F.length-1)stop()},__SPEED__)};
$('pause').onclick=stop; $('back').onclick=()=>{stop();go(n-1)}; $('next').onclick=()=>{stop();go(n+1)}; $('spin').onclick=()=>orbit=!orbit;
$('reset').onclick=()=>{yaw=.6;tilt=.75;zoom=1;px=py=0}; $('frame').oninput=e=>{stop();go(+e.target.value)};
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('w').requestFullscreen();
const size=()=>c.style.height=(document.fullscreenElement?innerHeight-110:Math.max(380,Math.min(690,c.clientWidth*.72)))+'px';
addEventListener('resize',size); document.addEventListener('fullscreenchange',size); size();
let down=[0,0];
$('names').onclick=()=>{names=!names;ver++};
c.onclick=e=>{ if(Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return; const r=c.getBoundingClientRect(), h=dots.filter(d=>Math.hypot(e.clientX-r.left-d[0],e.clientY-r.top-d[1])<d[2]).sort((x,y)=>x[4]-y[4])[0]; sel=h?h[5]:null; ver++; $('picked').textContent=h?'Selected: '+h[3].replaceAll('<br>',' · '):'Click a node to isolate its connections.'};
c.onpointerdown=e=>{down=[e.clientX,e.clientY];drag=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId)}; c.onpointerup=()=>drag=null;
c.onpointermove=e=>{ if(drag){const dx=e.clientX-drag[0],dy=e.clientY-drag[1]; drag=[e.clientX,e.clientY];
   if(e.shiftKey){px+=dx;py+=dy}else{yaw+=dx*.008;tilt=Math.max(.05,Math.min(1.5,tilt+dy*.006))}}
 const r=c.getBoundingClientRect(), h=dots.filter(d=>Math.hypot(e.clientX-r.left-d[0],e.clientY-r.top-d[1])<d[2]).sort((x,y)=>x[4]-y[4])[0], t=$('tip');
 t.style.display=h?'block':'none'; if(h){t.textContent=h[3].replaceAll('<br>','\\n');t.style.left=Math.min(e.clientX+12,innerWidth-230)+'px';t.style.top=e.clientY+12+'px'}};
c.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.3,Math.min(6,zoom*(e.deltaY<0?1.1:.9)))},{passive:false});
requestAnimationFrame(loop);
</script>"""

def _trace(t):
    line = t.mode == "lines"
    out = {"name": t.name, "lines": line, "x": list(t.x), "y": list(t.y), "z": list(t.z)}
    if line: out.update(color=t.line.color)
    else:
        many = lambda v: v if isinstance(v, (str, int, float)) else list(v)
        out.update(color=many(t.marker.color), size=many(t.marker.size), hover=list(t.hovertext),
                   text=list(t.text) if t.text is not None else None)
    return out

def html(fig, speed=900, labels=(), colors=None, light=False):
    frames = [{"title": f.layout.title.text, "traces": [_trace(t) for t in f.data]} for f in fig.frames]
    safe = lambda v: json.dumps(v).replace("</", "<\\/")
    page = HTML
    if light:
        for dark, pale in [("#172554,#070b18","#ffffff,#eef2fb"), ("#E2E8F0","#172033"), ("#e2e8f0","#172033"), ("rgba(7,11,24,.75)","rgba(255,255,255,.85)"), ("rgba(15,23,48,.8)","#ffffff"), ("#312e81","#E5E7EB")]:
            page = page.replace(dark, pale)
    return (page.replace("__LABELS__", safe(list(labels))).replace("__COLORS__", safe(colors or {}))
            .replace("__SPEED__", str(int(speed))).replace("__DATA__", safe(frames)))
