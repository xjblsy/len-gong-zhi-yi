/** 轻量全屏撒花：无依赖 canvas 实现，发布成功时调用 */
export function burstConfetti() {
  if (typeof document === 'undefined') return
  const canvas = document.createElement('canvas')
  canvas.style.cssText =
    'position:fixed;inset:0;pointer-events:none;z-index:3000;width:100vw;height:100vh'
  document.body.appendChild(canvas)
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  canvas.width = window.innerWidth * dpr
  canvas.height = window.innerHeight * dpr
  const ctx = canvas.getContext('2d')
  ctx.scale(dpr, dpr)

  const colors = ['#f77062', '#fe5196', '#eb5a77', '#ffd700', '#7ed321', '#5ac8fa']
  const W = window.innerWidth
  const H = window.innerHeight
  const parts = []
  for (let i = 0; i < 120; i++) {
    parts.push({
      x: W / 2 + (Math.random() - 0.5) * W * 0.5,
      y: H * 0.35,
      vx: (Math.random() - 0.5) * 9,
      vy: Math.random() * -11 - 4,
      size: 4 + Math.random() * 5,
      color: colors[Math.floor(Math.random() * colors.length)],
      rot: Math.random() * Math.PI * 2,
      vr: (Math.random() - 0.5) * 0.3,
      shape: Math.random() > 0.5 ? 'rect' : 'circle'
    })
  }
  const start = performance.now()
  const DURATION = 2600

  function frame(now) {
    const t = now - start
    ctx.clearRect(0, 0, W, H)
    for (const p of parts) {
      p.vy += 0.25
      p.x += p.vx
      p.y += p.vy
      p.rot += p.vr
      const fade = t > DURATION - 600 ? Math.max(0, (DURATION - t) / 600) : 1
      ctx.globalAlpha = fade
      ctx.fillStyle = p.color
      ctx.save()
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      if (p.shape === 'rect') {
        ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2)
      } else {
        ctx.beginPath()
        ctx.arc(0, 0, p.size / 2, 0, Math.PI * 2)
        ctx.fill()
      }
      ctx.restore()
    }
    if (t < DURATION) {
      requestAnimationFrame(frame)
    } else {
      canvas.remove()
    }
  }
  requestAnimationFrame(frame)
}
