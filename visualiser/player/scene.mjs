import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { rig } from './rig.mjs'

async function decode(encoded) {
  const packed = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0))
  const stream = new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))
  const { scene } = await new GLTFLoader().parseAsync(await new Response(stream).arrayBuffer(), '')
  scene.traverse((n) => {
    if (!n.isSkinnedMesh) return
    n.frustumCulled = false
    n.castShadow = true
    const mat = n.material
    if (mat.name === 'male_casualsuit06') mat.color.set(0x51babc)
    if (mat.name === 'short02' || mat.name === 'ponytail01') mat.color.set(0x49332a)
  })
  return scene
}

function shade(scene, w, h) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 128
  const ctx = canvas.getContext('2d')
  const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  g.addColorStop(0, '#102038')
  g.addColorStop(0.4, '#10203880')
  g.addColorStop(1, '#10203800')
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 128, 128)
  const m = new T.Mesh(
    new T.PlaneGeometry(w, h),
    new T.MeshBasicMaterial({
      map: new T.CanvasTexture(canvas),
      transparent: true,
      depthWrite: false,
    }),
  )
  m.rotation.x = -Math.PI / 2
  scene.add(m)
  return m
}

export async function stage(canvas, score, assets, movie) {
  const renderer = new T.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: movie,
  })
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  const scene = new T.Scene()
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 100)
  const controls = new OrbitControls(camera, canvas)
  controls.enablePan = false
  controls.minZoom = 0.65
  controls.maxZoom = 3
  controls.maxPolarAngle = Math.PI * 0.495
  controls.enabled = !movie
  const models = new Map(
    await Promise.all(Object.entries(assets).map(async ([id, data]) => [id, await decode(data)])),
  )
  const bounds = new T.Box3()
  const performers = score.cast.map((track) => {
    const group = new T.Group()
    const model = clone(models.get(track.model))
    const move = rig(model)
    group.add(model)
    const feet = [shade(group, 0.23, 0.49), shade(group, 0.23, 0.49)]
    const ambient = shade(group, 1.8, 0.85)
    ambient.material.opacity = 0.24
    group.scale.setScalar(track.model === 'mei' ? 1.09 : 0.98)
    group.rotation.y = T.MathUtils.degToRad(track.facing)
    group.position.set(track.x, 0, track.z)
    bounds.expandByPoint(group.position)
    scene.add(group)
    return {
      group,
      seek(t) {
        move(track, t).forEach((pos, i) => {
          feet[i].position.set(pos.x, 0.002, pos.z + 0.065)
          feet[i].material.opacity = 0.8 * Math.exp(-Math.max(0, pos.y - 0.095) * 18)
        })
      },
    }
  })
  const center = bounds.getCenter(new T.Vector3())
  const span = bounds.getSize(new T.Vector3())
  const spread = Math.hypot(span.x, span.z)
  const radius = spread / 2 + 2.6
  controls.target.copy(center).y = 1.05
  camera.position
    .copy(controls.target)
    .add(new T.Vector3(score.cast.length === 1 ? -2.4 : 0, 1.04, 7).setLength(radius + 6))
  camera.far = radius * 3 + 12
  controls.update()
  controls.saveState()
  scene.add(new T.HemisphereLight(0xfffaf3, 0xe8edff, 1.68))
  const key = new T.DirectionalLight(0xfff1de, 2.1)
  key.position.copy(center).add(new T.Vector3(-3, 6, 3).setLength(radius + 6))
  key.target.position.copy(center)
  key.castShadow = true
  key.shadow.mapSize.set(1024, 1024)
  Object.assign(key.shadow.camera, {
    left: -radius,
    right: radius,
    bottom: -radius,
    top: radius,
    far: 2 * radius + 12,
  })
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.normalBias = 0.005
  scene.add(key, key.target)
  const fill = new T.DirectionalLight(0xffefe8, 0.34)
  fill.position.set(1, 1, 4)
  scene.add(fill)
  const rim = new T.DirectionalLight(0xe4efff, 2.5)
  rim.position.set(3, 3, -4)
  scene.add(rim)
  const floor = new T.Mesh(
    new T.PlaneGeometry(radius * 3, radius * 3),
    new T.ShadowMaterial({ opacity: 0.16, color: 0x273b4d }),
  )
  floor.rotation.x = -Math.PI / 2
  floor.position.copy(center)
  floor.receiveShadow = true
  scene.add(floor)
  const draw = () => renderer.render(scene, camera)
  function resize() {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    const size = Math.max(2.35 + span.z * 0.16, ((spread + 2.25) * h) / w)
    camera.top = size / 2
    camera.bottom = -size / 2
    camera.right = (size * w) / (2 * h)
    camera.left = -camera.right
    camera.updateProjectionMatrix()
    renderer.setPixelRatio(movie ? 1 : Math.min(devicePixelRatio, 1.5))
    renderer.setSize(w, h, false)
    draw()
  }
  resize()
  if (!movie) {
    new ResizeObserver(resize).observe(canvas)
    controls.addEventListener('change', draw)
  }
  return {
    seek(seconds) {
      for (const p of performers) p.seek(seconds)
      draw()
    },
    show(index, visible) {
      performers[index].group.visible = visible
      draw()
    },
    reset() {
      controls.reset()
    },
  }
}
