export default ({ data }) => {
  const host = document.querySelector('.stApp'); if (!host) return;
  document.getElementById('orgbg')?.remove();
  const c = document.createElement('canvas'); c.id = 'orgbg'; c.setAttribute('aria-hidden', 'true'); host.prepend(c);
  const g = c.getContext('2d'), still = data.reduced || matchMedia('(prefers-reduced-motion: reduce)').matches;
  c.dataset.still = still; c.style.display = data.animation ? 'block' : 'none';
  const sphere = (n, r) => Array.from({length: n}, (_, i) => { const y = 1 - 2 * (i + .5) / n, q = Math.sqrt(1 - y * y), a = i * 2.39996; return [r * q * Math.cos(a), r * y, r * q * Math.sin(a)]; });
  const N = [...sphere(46, 1), ...sphere(16, .55)], E = [];
  N.forEach((p, i) => N.forEach((q, j) => { if (j > i && Math.hypot(p[0]-q[0], p[1]-q[1], p[2]-q[2]) < .62) E.push([i, j]); }));
  const ring = (r, tx, tz) => Array.from({length: 73}, (_, i) => { const a = i * Math.PI / 36, x = r*Math.cos(a), z = r*Math.sin(a), y = z*Math.sin(tx);
    return [x*Math.cos(tz) - y*Math.sin(tz), x*Math.sin(tz) + y*Math.cos(tz), z*Math.cos(tx)]; });
  const rings = [ring(1.25, .35, .2), ring(1.45, -.5, -.3), ring(1.65, .9, .5)];
  const oct = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
  const solids = [[-2.6,-.9,.4,.22],[-2.1,1.05,-.6,.15],[.2,-1.5,.9,.12],[1.6,1.2,-.4,.18]];
  let t = 0, last = 0, frame = 0, mx = 0, my = 0, ax = 0, ay = 0;
  const draw = () => {
    const W = innerWidth, H = innerHeight, S = Math.max(W, H) * .25; c.width = W/2; c.height = H/2; g.setTransform(.5,0,0,.5,0,0);
    ax += (mx - ax) * .05; ay += (my - ay) * .05;
    const P = ([x, y, z], spin = t) => { const u = x*Math.cos(spin) - z*Math.sin(spin), v = x*Math.sin(spin) + z*Math.cos(spin), tilt = .25 + ay * .15;
      const yy = y*Math.cos(tilt) - v*Math.sin(tilt), d = y*Math.sin(tilt) + v*Math.cos(tilt), k = 3.4 / (3.4 + d);
      return [W*.68 + (u + ax*.12) * S * k, H*.52 + yy * S * k, k]; };
    const col = a => `rgba(${data.node},${a * data.strength})`;
    const path = (pts, a, w = 1) => { g.strokeStyle = col(a); g.lineWidth = w; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); };
    g.clearRect(0, 0, W, H);
    const glow = g.createRadialGradient(W*.68, H*.5, 0, W*.68, H*.5, S*1.8); glow.addColorStop(0, col(.13)); glow.addColorStop(1, col(0)); g.fillStyle = glow; g.fillRect(0, 0, W, H);
    rings.forEach((r, i) => path(r.map(p => P(p, t * (i % 2 ? -.6 : .5))), .16));
    for (const [x, y, z, s] of solids) { const v = oct.map(o => { const a = t * 2.2 + x, q = P([o[0]*s*Math.cos(a) - o[2]*s*Math.sin(a), o[1]*s, o[0]*s*Math.sin(a) + o[2]*s*Math.cos(a)], 0), m = P([x, y + Math.sin(t*3 + x)*.08, z], 0); return [q[0] + m[0] - W*.68, q[1] + m[1] - H*.52]; });
      for (let i = 0; i < 6; i++) for (let j = i + 1; j < 6; j++) if (j !== (i ^ 1)) path([v[i], v[j]], .3); }
    const pts = N.map(p => P(p));
    E.forEach(([i, j], n) => { const a = pts[i], b = pts[j], k = (a[2] + b[2]) / 2; path([a, b], .17 * k * k);
      if (n % 9 === 0) { const f = (t * 9 + n * .13) % 1; g.fillStyle = col(.9); g.beginPath(); g.arc(a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f, 1.8*k, 0, 7); g.fill(); } });
    for (const [x, y, k] of pts) { g.fillStyle = col(.12 * k); g.beginPath(); g.arc(x, y, 9*k*k, 0, 7); g.fill(); g.fillStyle = col(.55 * k * k); g.beginPath(); g.arc(x, y, 2.8*k*k, 0, 7); g.fill(); }
  };
  const tick = now => { frame = requestAnimationFrame(tick); if (document.hidden || now - last < 50) return; last = now; t += .0045; draw(); };
  const move = e => { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; };
  const resize = () => draw();
  draw(); addEventListener('resize', resize);
  if (data.animation && !still) { frame = requestAnimationFrame(tick); addEventListener('pointermove', move); }
  return () => { cancelAnimationFrame(frame); removeEventListener('resize', resize); removeEventListener('pointermove', move); c.remove(); };
};
