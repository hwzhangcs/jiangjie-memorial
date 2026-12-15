import { walk } from './walk.js'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
const scene = new T.Scene(),
  cam = new T.PerspectiveCamera(60, 1, 0.025, 200)
const r = new T.WebGLRenderer({
  antialias: !matchMedia('(pointer: coarse)').matches,
  powerPreference: 'high-performance',
})
const mobile = matchMedia('(pointer: coarse)').matches
const canvas = r.domElement
r.toneMapping = T.ACESFilmicToneMapping
r.shadowMap.enabled = true
r.shadowMap.autoUpdate = false
r.shadowMap.type = T.PCFShadowMap
scene.background = new T.Color(0xe7ebea)
const env = new RoomEnvironment(),
  pm = new T.PMREMGenerator(r)
scene.environment = pm.fromScene(env, 0.065).texture
pm.dispose()
env.dispose()
const sun = new T.DirectionalLight(0xffedd5, 2.3),
  sky = new T.HemisphereLight(0xfffcff, 0xf2e5d8, 2),
  ambient = new T.AmbientLight(0xfff3e1, 0.42),
  lamp = new T.PointLight(0xffe0ad, 0, 7, 1.65)
sun.position.set(20, 39, 19)
sun.target.position.set(-0.56, 1.71, -10.9)
sun.castShadow = true
sun.shadow.mapSize.setScalar(mobile ? 1024 : 2048)
Object.assign(sun.shadow.camera, { left: -28, right: 28, top: 24, bottom: -24, near: 14, far: 89 })
sun.shadow.camera.updateProjectionMatrix()
sun.shadow.bias = -0.00019
sun.shadow.normalBias = 0.019
scene.add(sun, sun.target, sky, ambient, lamp)
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder),
  cache = new Map()
const pos = ([x, y, z]) => new T.Vector3(x, z, -y)
function part(key) {
  if (!cache.has(key))
    cache.set(
      key,
      loader
        .loadAsync('models/' + window.modelFiles[key])
        .then(({ scene: part }) => {
          part.traverse((o) => {
            if (!o.isMesh) return
            const m = o.material
            o.castShadow = !m.transparent && key !== 'green' && !(key === 'grounds' && m.alphaTest > 0)
            if (m.alphaTest > 0 && !mobile) m.alphaToCoverage = true
            o.receiveShadow = true
            if (m.transparent) {
              m.depthWrite = false
              o.renderOrder = 2
            }
            if (m.map) m.map.anisotropy = mobile ? 2 : 4
          })
          part.updateMatrixWorld(true)
          part.traverse((o) => (o.matrixAutoUpdate = false))
          part.visible = false
          scene.add(part)
          return part
        })
        .catch((e) => {
          cache.delete(key)
          throw e
        }),
    )
  return cache.get(key)
}
let clean = () => {},
  seq = 0
export function detach() {
  seq++
  clean()
  clean = () => {}
}
export function snapshot() {
  return { position: cam.position.clone(), angle: cam.rotation.clone() }
}
export async function mount(box, shot, info, walking = false, resume) {
  detach()
  const ticket = seq
  const id = shot.id
  const indoor = [7, 8, 9, 10, 11, 22].includes(id)
    ? 'story'
    : [13, 14].includes(id)
      ? 'heroes'
      : [15, 16].includes(id)
        ? 'dorm'
        : null
  const overview = id === 1 || id === 21
  const required = walking
    ? Object.keys(window.modelFiles)
    : indoor
      ? ['walls', 'ceiling', indoor, ...(indoor === 'dorm' ? ['grounds'] : [])]
      : [
          'court',
          'walls',
          'grounds',
          'green',
          ...(id === 21 ? ['story', 'heroes', 'dorm'] : ['roof', 'forest']),
          ...({ 34: ['story'], 35: ['dorm'], 36: ['heroes'] }[id] || []),
        ]
  let loaded = 0
  const enabled = await Promise.all(
    required.map(async (key) => {
      const group = await part(key)
      if (walking && ticket === seq) {
        info.style.setProperty('--done', (++loaded / required.length) * 100 + '%')
        if (loaded === required.length) info.textContent = '正在绘制场景…'
      }
      return group
    }),
  )
  if (ticket !== seq || !box.isConnected) return
  for (const o of scene.children) if (o.isGroup) o.visible = enabled.includes(o)
  // The cutaway already omits the roof and tree layer. Avoid the campus canopy and shadow pass too.
  const grounds = required.indexOf('grounds')
  if (grounds >= 0)
    for (const node of enabled[grounds].children)
      if (node.name.startsWith('12')) node.visible = !overview
  r.shadowMap.enabled = !overview
  const dim = indoor && !walking
  scene.environmentIntensity = dim ? 0.15 : 0.21
  sun.intensity = dim ? 0.15 : 2.32
  sky.color.set(dim ? 0xffe5c4 : 0xfffcff)
  ambient.intensity = dim ? 0.69 : 0.42
  lamp.intensity = dim ? 2.1 : 0
  r.toneMappingExposure = dim ? 1.12 : 1.01
  cam.position.copy(pos(shot.eye))
  cam.rotation.order = 'YXZ'
  cam.lookAt(pos(shot.target))
  lamp.position.copy(cam.position)
  lamp.position.y += 0.6
  const target = pos(shot.target),
    origin = cam.rotation.clone(),
    distance = target.distanceTo(cam.position)
  let walker,
    zoom = 1,
    frame = 0,
    drag = null
  function draw() {
    frame = 0
    if (ticket !== seq || !box.clientWidth) return
    if (walker) {
      const inside = walker.locate()
      lamp.position.copy(cam.position)
      lamp.position.y += 0.5
      lamp.intensity = inside ? 2 : 0
      r.toneMappingExposure = inside ? 1.08 : 1.01
    }
    cam.aspect = box.clientWidth / box.clientHeight
    cam.fov =
      (2 *
        Math.atan(
          Math.tan(((walking ? 90 : shot.fov) * Math.PI) / 360) /
            Math.max(1, Math.min(2.1, cam.aspect)) /
            zoom,
        ) *
        180) /
      Math.PI
    if (overview)
      cam.position.copy(target).add(new T.Vector3(0, 0, distance).applyQuaternion(cam.quaternion))
    cam.updateProjectionMatrix()
    r.render(scene, cam)
  }
  function update() {
    if (!frame) frame = requestAnimationFrame(draw)
  }
  function size() {
    const w = box.clientWidth,
      h = box.clientHeight
    if (!w || !h) return
    r.setPixelRatio(
      Math.min(
        devicePixelRatio,
        mobile ? 1.25 : 1.6,
        Math.sqrt(
          (walking ? (mobile ? 640000 : 1450000) : overview ? 950000 : mobile ? 900000 : 2100000) /
            (w * h),
        ),
      ),
    )
    r.setSize(w, h, false)
    update()
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId)
    drag = e
  }
  canvas.onpointermove = (e) => {
    if (!drag || e.pointerId !== drag.pointerId) return
    cam.rotation.y += ((e.clientX - drag.clientX) * 0.003) / zoom
    cam.rotation.x = T.MathUtils.clamp(
      cam.rotation.x + ((e.clientY - drag.clientY) * 0.003) / zoom,
      -1.48,
      overview ? -0.15 : 1.48,
    )
    drag = e
    update()
  }
  canvas.onlostpointercapture = () => (drag = null)
  const scale = (d) => {
    zoom = T.MathUtils.clamp(zoom + d, 0.75, 3)
    update()
  }
  canvas.onwheel = (e) => {
    e.preventDefault()
    scale(-Math.sign(e.deltaY) * 0.1)
  }
  if (!walking && indoor === 'dorm' && !mobile && !navigator.connection?.saveData)
    part('forest')
      .then((o) => {
        if (ticket === seq) {
          o.visible = true
          update()
        }
      })
      .catch(() => {})
  const controls = document.createElement('div')
  controls.className = 'controls'
  for (const [name, fn] of [
    ['−', () => scale(-0.2)],
    [
      '复位',
      () => {
        walker?.reset()
        cam.rotation.copy(origin)
        zoom = 1
        update()
      },
    ],
    ['＋', () => scale(0.2)],
  ]) {
    const btn = document.createElement('button')
    btn.textContent = name
    btn.onclick = fn
    controls.append(btn)
  }
  box.append(canvas, controls)
  const observer = new ResizeObserver(size)
  observer.observe(box)
  r.shadowMap.needsUpdate = true
  size()
  clean = () => {
    walker?.dispose()
    observer.disconnect()
    cancelAnimationFrame(frame)
    canvas.remove()
    controls.remove()
  }
  info.textContent = '拖动环视 · 按 ＋ 放大'
  if (walking) {
    info.classList.remove('loading')
    walker = walk(box, cam, update, info)
    if (resume) {
      cam.position.copy(resume.position)
      cam.rotation.copy(resume.angle)
    }
  } else if (required.includes('green')) {
    const tree = document.createElement('button')
    const grass = enabled[required.indexOf('green')]
    tree.textContent = '隐藏草地'
    tree.onclick = () => {
      grass.visible = !grass.visible
      tree.textContent = grass.visible ? '隐藏草地' : '显示草地'
      update()
    }
    controls.prepend(tree)
  }
}
