import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { pose } from './pose.mjs'

const up = new T.Vector3(0, 1, 0)
const material = (color, roughness = 0.47) => new T.MeshStandardMaterial({ color, roughness })
const clay = material(0xe9a779)
const suit = material(0x195795)
const piping = material(0x67dbdf)
const dark = material(0x142c4e)
const hair = material(0x472430)
const sphere = new T.SphereGeometry(1, 32, 20)

function group(parent) {
  const g = new T.Group()
  parent.add(g)
  return g
}

function mesh(parent, geometry, mat) {
  const m = new T.Mesh(geometry, mat)
  parent.add(m)
  return m
}

function oval(parent, mat, x, y, z, a, b, c) {
  const m = mesh(parent, sphere, mat)
  m.position.set(x, y, z)
  m.scale.set(a, b, c)
  return m
}

// Cross sections run along local Y, in metres. Z scale gives the torso,
// palms and face a different depth from their width.
function profile(parent, mat, depth, sections) {
  const path = new T.SplineCurve(sections.map(([y, r]) => new T.Vector2(r, y)))
  const shape = mesh(parent, new T.LatheGeometry(path.getPoints(sections.length * 4), 32), mat)
  shape.scale.z = depth
  return shape
}

function segment(parent, mat, depth, sections) {
  const m = profile(parent, mat, depth, sections)
  return (a, b) => {
    m.position.copy(a)
    m.quaternion.setFromUnitVectors(up, b.clone().sub(a).normalize())
  }
}

function limb(scene, s) {
  const shoulder = oval(scene, suit, 0, 0, 0, 0.062, 0.062, 0.064)
  const upper = segment(scene, clay, 1.08, [
    [0, 0.047],
    [0.07, 0.049],
    [0.16, 0.045],
    [0.26, 0.033],
    [0.3, 0.032],
  ])
  const elbow = oval(scene, clay, 0, 0, 0, 0.033, 0.033, 0.033)
  const fore = segment(scene, clay, 1.06, [
    [0, 0.032],
    [0.052, 0.042],
    [0.116, 0.036],
    [0.226, 0.022],
    [0.265, 0.023],
  ])
  const cuff = segment(scene, piping, 1.04, [
    [0.228, 0.023],
    [0.231, 0.024],
    [0.245, 0.024],
    [0.248, 0.023],
  ])
  const hand = group(scene)
  oval(hand, clay, 0, 0.041, 0, 0.037, 0.061, 0.021)
  for (let i = 0; i < 4; i++) {
    const length = [0.043, 0.048, 0.045, 0.036][i]
    oval(
      hand,
      clay,
      s * (i - 1.5) * 0.016,
      0.071 + length * 0.8,
      0.002,
      0.009,
      length,
      0.011,
    ).rotation.z = s * (1.5 - i) * 0.035
  }
  oval(hand, clay, -s * 0.035, 0.051, 0.011, 0.014, 0.036, 0.014).rotation.z = s * 0.5
  const thigh = segment(scene, suit, 1.09, [
    [-0.065, 0],
    [-0.046, 0.058],
    [0, 0.081],
    [0.072, 0.09],
    [0.19, 0.079],
    [0.37, 0.054],
    [0.445, 0.048],
  ])
  const knee = oval(scene, dark, 0, 0, 0, 0.049, 0.049, 0.051)
  const calf = segment(scene, suit, 1.15, [
    [0, 0.045],
    [0.08, 0.054],
    [0.155, 0.055],
    [0.31, 0.031],
    [0.39, 0.027],
    [0.433, 0.028],
  ])
  const hem = segment(scene, piping, 1.16, [
    [0.371, 0.029],
    [0.374, 0.03],
    [0.389, 0.029],
    [0.392, 0.028],
  ])
  const foot = group(scene)
  oval(foot, dark, 0, -0.024, 0.018, 0.042, 0.05, 0.077)
  oval(foot, dark, 0, -0.047, 0.091, 0.05, 0.028, 0.104)
  oval(foot, suit, 0, -0.019, 0.044, 0.039, 0.037, 0.078).rotation.x = 0.38
  const shadow = shade(scene, 0.23, 0.47)
  return (p) => {
    const { hip, ankle, wrist, finger } = p
    shoulder.position.copy(p.shoulder)
    upper(p.shoulder, p.elbow)
    elbow.position.copy(p.elbow)
    fore(p.elbow, wrist)
    cuff(p.elbow, wrist)
    hand.position.copy(wrist)
    // Set the palm plane from the forearm, so reaching overhead does not
    // cause a sudden roll at the antipode of the rest direction.
    const across = new T.Vector3(0, 0, 1).cross(finger)
    if (across.lengthSq() < 0.001) across.set(1, 0, 0)
    across.normalize()
    hand.quaternion.setFromRotationMatrix(
      new T.Matrix4().makeBasis(across, finger, across.clone().cross(finger)),
    )
    thigh(hip, p.knee)
    knee.position.copy(p.knee)
    calf(p.knee, ankle)
    hem(p.knee, ankle)
    foot.position.copy(ankle)
    const clearance = Math.max(0, ankle.y - 0.075)
    foot.rotation.set(
      Math.min(clearance * 4, 1.16),
      s * 0.13 + Math.atan2(p.leg.x, Math.max(0.22, p.leg.z)) * p.lift,
      0,
      'YXZ',
    )
    shadow.position.set(ankle.x, 0.001, ankle.z + 0.065)
    shadow.material.opacity = 0.68 * Math.exp(-clearance * 18)
  }
}

function dancer(scene) {
  const body = group(scene)
  profile(body, suit, 0.71, [
    [-0.079, 0],
    [-0.057, 0.115],
    [0.008, 0.164],
    [0.07, 0.153],
    [0.168, 0.116],
    [0.23, 0.121],
    [0.34, 0.161],
    [0.414, 0.171],
    [0.453, 0.186],
    [0.48, 0.14],
    [0.506, 0.06],
    [0.507, 0],
  ])
  profile(body, dark, 0.72, [
    [0.103, 0.145],
    [0.135, 0.133],
    [0.15, 0.127],
  ])
  profile(body, piping, 0.73, [
    [0.147, 0.129],
    [0.156, 0.125],
  ])
  profile(body, clay, 0.94, [
    [0.48, 0.059],
    [0.539, 0.045],
    [0.608, 0.052],
  ])
  profile(body, piping, 0.83, [
    [0.488, 0.105],
    [0.502, 0.076],
    [0.507, 0.059],
  ])
  const head = group(scene)
  profile(head, clay, 1.14, [
    [-0.101, 0],
    [-0.096, 0.036],
    [-0.056, 0.067],
    [0.015, 0.084],
    [0.083, 0.076],
    [0.117, 0.04],
    [0.124, 0],
  ])
  oval(head, clay, 0, -0.019, 0.084, 0.011, 0.021, 0.015)
  for (const s of [-1, 1]) {
    oval(head, hair, s * 0.033, 0.003, 0.086, 0.0055, 0.009, 0.005)
    oval(head, hair, s * 0.033, 0.023, 0.088, 0.017, 0.003, 0.004).rotation.y = s * 0.47
  }
  oval(head, material(0x9c463e), 0, -0.05, 0.081, 0.017, 0.003, 0.004)
  oval(head, hair, 0, 0.042, -0.031, 0.094, 0.108, 0.096).rotation.x = 0.33
  oval(head, hair, 0, 0.092, 0.008, 0.087, 0.059, 0.089).rotation.x = -0.3
  oval(head, hair, 0, 0.116, -0.113, 0.065, 0.063, 0.065)
  oval(head, piping, 0, 0.097, -0.086, 0.058, 0.045, 0.055)
  for (const s of [-1, 1]) oval(head, clay, s * 0.082, -0.006, -0.007, 0.014, 0.024, 0.016)
  const left = limb(scene, 1),
    right = limb(scene, -1)
  return (p) => {
    body.position.copy(p.pelvis)
    body.quaternion.copy(p.tilt)
    head.position.copy(p.head)
    head.quaternion.copy(p.tilt)
    head.rotateY(0.24 * (p.L.arm.y - p.R.arm.y))
    head.rotateX(-0.09 * (p.L.arm.y + p.R.arm.y + 1))
    left(p.L)
    right(p.R)
  }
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
  const m = mesh(
    scene,
    new T.PlaneGeometry(w, h),
    new T.MeshBasicMaterial({
      map: new T.CanvasTexture(canvas),
      transparent: true,
      depthWrite: false,
    }),
  )
  m.rotation.x = -Math.PI / 2
  return m
}

export function stage(canvas, score, movie) {
  const renderer = new T.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: movie,
  })
  const scene = new T.Scene()
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 50)
  camera.position.set(-2.8, 2.38, 6.6)
  const controls = new OrbitControls(camera, canvas)
  controls.target.set(0, 1.07, 0)
  controls.enablePan = false
  controls.minZoom = 0.65
  controls.maxZoom = 3
  controls.maxPolarAngle = Math.PI * 0.495
  controls.enabled = !movie
  controls.update()
  controls.saveState()
  scene.add(new T.HemisphereLight(0xfffaff, 0xb5c8ef, 1.58))
  for (const [x, y, z, c, i] of [
    [-4, 7, 3, 0xffe6ca, 2.25],
    [3, 4, -3, 0xe3fbff, 3.7],
    [2, 1, 4, 0xfff4de, 0.42],
  ]) {
    const light = new T.DirectionalLight(c, i)
    light.position.set(x, y, z)
    scene.add(light)
  }
  const shadeBody = shade(scene, 2.4, 1)
  shadeBody.position.set(0.13, 0, -0.05)
  shadeBody.material.opacity = 0.23
  for (const r of [0.93, 1.05]) {
    const ring = mesh(
      scene,
      new T.RingGeometry(r, r + 0.003, 160),
      new T.MeshBasicMaterial({ color: 0x80999e, transparent: true, opacity: 0.48 }),
    )
    ring.rotation.x = -Math.PI / 2
  }
  for (let i = 0; i < 64; i++) {
    const a = (i * Math.PI) / 32,
      len = i % 8 ? 0.022 : 0.078
    const tick = mesh(
      scene,
      new T.PlaneGeometry(0.004, len),
      new T.MeshBasicMaterial({ color: 0x92a6ac }),
    )
    tick.position.set(Math.sin(a) * 0.99, 0, Math.cos(a) * 0.99)
    tick.rotation.set(-Math.PI / 2, a, 0, 'YXZ')
  }
  const move = dancer(scene)
  const draw = () => renderer.render(scene, camera)
  function resize() {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    const size = Math.max(2.51, (2.26 * h) / w)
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
      move(pose(score, seconds))
      draw()
    },
    reset() {
      controls.reset()
    },
  }
}
