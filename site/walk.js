// Same 30 cells/metre clearance grid as the full museum viewer.
const nav = __WALK_GRID__
const rows = nav.rows.split(';').map((s) => (s ? s.split(',').map(Number) : []))
function free(x, y) {
  const row = rows[Math.round((nav.y - y) * nav.r)],
    i = Math.round((x - nav.x) * nav.r)
  return !!row?.some((end, k) => k % 2 && row[k - 1] <= i && i < end)
}
const clamp = (x) => Math.max(0, Math.min(x, 1))
function height(x, y) {
  const into = (a, b, w) => clamp((y - a) / w) * clamp((b - y) / w)
  return (
    1.646 +
    (Math.abs(x) < 4 ? 0.154 * into(-2.78, 1.59, 0.34) : 0) +
    (x > -10.98 && x < 3.3 ? 0.398 * into(-10.5 < x && x < -8.9 ? 9.766 : 10.48, 17.22, 0.79) : 0) +
    (x < -3.89 && x > -18.87 ? 0.381 * into(18.519, 26.78, 0.847) : 0) +
    0.111 * clamp((x - 14.79) / 0.249)
  )
}
function liveMap(box) {
  const button = document.createElement('button')
  button.className = 'walkMap'
  const layer = (path, color) => `<path fill-rule="evenodd" fill="${color}" d="${path}"/>`
  button.innerHTML = `<svg aria-hidden="true" viewBox="-42 -42 ${nav.w + 84} ${nav.h + 84}">
  ${layer(nav.base, '#fff9e9')}${layer(nav.garden, '#99af80')}${layer(nav.objects, '#cbb392')}${layer(nav.wall, '#514c43')}
  <g class="bearing"><path d="M0 0L-125 -187Q0 -250 125 -187Z" fill="#ba352650"/>
  <path d="M0 -90L59 54 0 31 -59 54Z" stroke-linejoin="round" stroke="#fff9ed" stroke-width="17" fill="#ac2618"/></g>
 </svg><span>地图</span>`
  const marker = button.querySelector('.bearing')
  function toggle(open) {
    button.setAttribute('aria-expanded', String(open))
    button.title = open ? '收起位置地图' : '显示位置地图'
    button.setAttribute('aria-label', button.title)
  }
  toggle(!matchMedia('(max-height: 520px)').matches)
  button.onclick = () => toggle(button.getAttribute('aria-expanded') !== 'true')
  box.append(button)
  return {
    button,
    move(x, y, yaw) {
      marker.setAttribute(
        'transform',
        `translate(${(x - nav.x) * nav.r} ${(nav.y - y) * nav.r}) rotate(${(-yaw * 180) / Math.PI})`,
      )
    },
  }
}
export function walk(box, cam, update, info) {
  const plan = liveMap(box)
  const stick = document.createElement('div'),
    dot = document.createElement('i')
  stick.className = 'joystick'
  stick.append(dot)
  box.append(stick)
  const keys = new Set(),
    codes = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']
  let sx = 0,
    sy = 0,
    last = 0,
    frame = 0,
    pointer = null
  const down = (a, b) => Number(keys.has(a) || keys.has(b))
  function step(now) {
    frame = 0
    const dt = Math.min(0.085, (now - last) / 1000)
    last = now
    const right = sx + down('KeyD', 'ArrowRight') - down('KeyA', 'ArrowLeft')
    const forward = sy + down('KeyW', 'ArrowUp') - down('KeyS', 'ArrowDown')
    const rate = (dt * 2.35) / Math.max(1, Math.hypot(right, forward))
    const c = Math.cos(cam.rotation.y),
      s = Math.sin(cam.rotation.y)
    const count = Math.max(1, Math.ceil(rate / 0.024)),
      dx = ((right * c - forward * s) * rate) / count,
      dy = ((forward * c + right * s) * rate) / count
    const p = cam.position
    for (let j = 0; j < count; j++) {
      if (free(p.x + dx, -p.z + dy)) {
        p.x += dx
        p.z -= dy
      } else if (free(p.x + dx, -p.z)) p.x += dx
      else if (free(p.x, -p.z + dy)) p.z -= dy
    }
    const diff = height(p.x, -p.z) - p.y
    p.y += diff * Math.min(1, dt * 11)
    update()
    if (right || forward || Math.abs(diff) > 0.003) frame = requestAnimationFrame(step)
  }
  function begin() {
    if (!frame) {
      last = performance.now()
      frame = requestAnimationFrame(step)
    }
  }
  function key(e) {
    if (!codes.includes(e.code) || e.metaKey || e.altKey || e.ctrlKey) return
    e.preventDefault()
    if (e.type === 'keydown') {
      keys.add(e.code)
      begin()
    } else keys.delete(e.code)
  }
  function steer(e) {
    if (e.pointerId !== pointer) return
    const b = stick.getBoundingClientRect(),
      x = e.clientX - b.left - b.width / 2,
      y = e.clientY - b.top - b.height / 2
    const d = Math.max(b.width * 0.32, Math.hypot(x, y))
    sx = x / d
    sy = -y / d
    dot.style.transform = 'translate(' + sx * b.width * 0.29 + 'px,' + -sy * b.width * 0.29 + 'px)'
    begin()
  }
  stick.onpointerdown = (e) => {
    pointer = e.pointerId
    stick.setPointerCapture(pointer)
    steer(e)
  }
  stick.onpointermove = steer
  function release() {
    pointer = null
    sx = sy = 0
    dot.style.transform = ''
  }
  stick.onlostpointercapture = release
  function stop() {
    keys.clear()
    release()
    cancelAnimationFrame(frame)
    frame = 0
  }
  const events = { keydown: key, keyup: key, blur: stop, pagehide: stop }
  for (const [k, v] of Object.entries(events)) window.addEventListener(k, v)
  document.addEventListener('visibilitychange', stop)
  const touch = matchMedia('(pointer: coarse)').matches
  info.textContent = touch ? '左侧摇杆行走 · 滑动转向' : 'WASD / 方向键行走 · 拖动转向'
  const origin = cam.position.clone()
  function locate() {
    const x = cam.position.x,
      y = -cam.position.z
    plan.move(x, y, cam.rotation.y)
    const hall = y > 19 && y < 26 && x < -4 && x > -19
    const story = y > 10.6 && y < 16.9 && x > -11 && x < 3.3
    const label = story
      ? '江姐纪念展厅'
      : hall
        ? x < -15
          ? '女生寝室'
          : '川大英烈事迹展厅'
        : y < 0.5
          ? '纪念馆门楼'
          : y > 16.9
            ? '后院夹道'
            : x < -11
              ? '西侧院落'
              : x > 12
                ? '东侧木廊'
                : '女生院'
    const name = box.parentElement.querySelector('.modebar strong')
    if (name.textContent !== label) name.textContent = label
    const index =
      Math.hypot(x - 9.906, y - 2.304) < 3
        ? 8
        : x < -12 && y > 6 && y < 17
          ? 5
          : story
            ? 7
            : hall
              ? x < -15
                ? 3
                : 11
              : y < 0.5
                ? 9
                : x > 7 && y < 10
                  ? 10
                  : Math.abs(x) < 5 && y < 11
                    ? 0
                    : 2
    if (box.dataset.archive !== String(index)) box.dataset.archive = index
    return story || hall
  }
  return {
    locate,
    reset() {
      stop()
      cam.position.copy(origin)
    },
    dispose() {
      stop()
      stick.remove()
      plan.button.remove()
      for (const [k, v] of Object.entries(events)) window.removeEventListener(k, v)
      document.removeEventListener('visibilitychange', stop)
    },
  }
}
