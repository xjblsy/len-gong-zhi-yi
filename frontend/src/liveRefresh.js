import { onActivated, onBeforeUnmount, onDeactivated, onMounted } from 'vue'

/**
 * 实时自动刷新：
 * - 页面可见时每 interval 毫秒静默调用一次 fn；
 * - 浏览器回到前台（visibilitychange）或切回该标签页（keep-alive activated）时立即调用。
 * fn 自行静默处理错误与 loading 状态（不弹提示、不显示加载动画）。
 * 离开标签页（deactivated）自动停止轮询，节省 F1 免费层 CPU 配额。
 */
export function useLiveRefresh(fn, interval = 30000) {
  let timer = null
  let running = false

  async function tick() {
    if (running) return
    running = true
    try {
      await fn()
    } catch (e) {
      /* 静默 */
    } finally {
      running = false
    }
  }

  function start() {
    stop()
    timer = setInterval(() => {
      if (document.visibilityState === 'visible') tick()
    }, interval)
  }

  function stop() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  function onVis() {
    if (document.visibilityState === 'visible') tick()
  }

  onMounted(() => {
    start()
    document.addEventListener('visibilitychange', onVis)
  })
  onActivated(() => {
    start()
    tick()
  })
  onDeactivated(stop)
  onBeforeUnmount(() => {
    stop()
    document.removeEventListener('visibilitychange', onVis)
  })
}
