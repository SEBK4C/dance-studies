import { Vector3, Quaternion, MathUtils } from 'three'

const v = (x, y, z) => new Vector3(x, y, z)
const down = v(0, -1, 0)
const smooth = (t) => MathUtils.smoothstep(t, 0, 1)
const side = { L: 1, R: -1 }

// Follow a great circle. For a half turn choose a path outside the torso.
function arc(a, b, t, sign) {
  const angle = a.angleTo(b)
  const axis = a.clone().cross(b)
  if (axis.lengthSq() < 1e-12) {
    if (angle < 1e-6) return a
    axis.copy(a).cross(v(sign, 0, 0))
  }
  return a.clone().applyAxisAngle(axis.normalize(), t * angle)
}

function direction(events, limb, beat) {
  let from = down
  for (const e of events) {
    if (e.limb !== limb || beat < e.start) continue
    const to = new Vector3(...e.vector).normalize()
    if (beat < e.end)
      return arc(from, to, smooth((beat - e.start) / (e.end - e.start)), side[limb[0]])
    from = to
  }
  return from
}

// Triangle with two fixed bone lengths and a pole on the bending side.
function joint(root, end, a, b, pole) {
  const axis = end.clone().sub(root)
  const d = axis.length()
  axis.normalize()
  const x = (d * d + a * a - b * b) / (2 * d)
  const y = Math.sqrt(Math.max(0, a * a - x * x))
  pole.addScaledVector(axis, -pole.dot(axis)).normalize()
  return root.clone().addScaledVector(axis, x).addScaledVector(pole, y)
}

export function pose(score, seconds) {
  const beat = (seconds * score.bpm) / 60
  const p = {}
  for (const id of ['L', 'R']) {
    const leg = direction(score.events, id + '.leg', beat)
    const arm = direction(score.events, id + '.arm', beat)
    p[id] = { leg, arm, lift: smooth(leg.angleTo(down) / 0.56) }
  }
  // Transfer weight over the opposite sole before the gesture reaches full extension.
  const shift = p.R.lift - p.L.lift
  const pelvis = v(0.143 * shift, 0.946 - 0.018 * shift * shift, 0)
  const tilt = new Quaternion().setFromAxisAngle(v(0, 0, 1), -0.085 * shift)
  const above = (x, y, z = 0) => pelvis.clone().add(v(x, y, z).applyQuaternion(tilt))
  p.pelvis = pelvis
  p.tilt = tilt
  p.head = above(0, 0.626, 0.015)
  for (const [id, s] of Object.entries(side)) {
    const part = p[id]
    const { leg, arm, lift } = part
    const hip = pelvis.clone().add(v(s * 0.096, 0, 0))
    const ankle = v(s * 0.113, 0.075, 0)
    // Keep planted ankles in world space. Blend the free leg out of the
    // initial stance offset, then point the toes as the leg rises.
    const tip = hip.clone().addScaledVector(leg, 0.87)
    tip.x += (1 - lift) * s * 0.017
    tip.y = Math.max(0.075, tip.y)
    if (lift > 0) ankle.copy(tip)
    const knee = joint(hip, ankle, 0.445, 0.433, v(s * 0.16, 0.22, 1))
    const shoulder = above(s * 0.192, 0.452 + 0.03 * Math.max(0, arm.y))
    const wrist = shoulder.clone().addScaledVector(arm, 0.557)
    const elbow = joint(shoulder, wrist, 0.3, 0.265, v(s * 0.22, -0.9, -1))
    const finger = wrist.clone().sub(elbow).normalize()
    Object.assign(part, { hip, ankle, knee, shoulder, elbow, wrist, finger })
  }
  return p
}
