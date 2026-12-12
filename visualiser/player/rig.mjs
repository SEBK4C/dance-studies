import { Quaternion, Vector3 } from 'three'
import { pose } from './pose.mjs'

// Solve in the performer's unscaled stage coordinates. Each GLB was bound in a
// T pose, with identity bone rotations. Derive segment lengths from that rig.
const v = (...args) => new Vector3(...args)
const q = () => new Quaternion()
const Z = v(0, 0, 1)

export function rig(root) {
  const bones = {}
  root.traverse((n) => {
    if (n.isBone) bones[n.name] = n
  })
  root.updateMatrixWorld(true)
  const rest = Object.fromEntries(
    Object.entries(bones).map(([name, b]) => [name, b.getWorldPosition(v())]),
  )
  const home = bones.pelvis.position.clone()

  function leg(id, s) {
    const thigh = bones['thigh_' + id],
      shin = bones['calf_' + id],
      foot = bones['foot_' + id]
    const base = rest[thigh.name],
      planted = rest[foot.name]
    const upper = shin.position,
      lower = foot.position
    const a = upper.length(),
      b = lower.length()
    const offset = planted.clone().sub(base)
    return (part, shift) => {
      const hip = base.clone().add(shift)
      const endpoint = planted.clone()
      if (part.lift > 0) {
        const radius = offset.length() * (1 - part.lift) + (a + b - 0.006) * part.lift
        const reach = part.leg.clone().multiplyScalar(radius)
        // Ease the spread stance into the gesture without popping at takeoff.
        const lateral = (1 - part.lift) * offset.x
        reach.x += lateral
        reach.z += (1 - part.lift) * offset.z
        reach.y += (1 - part.lift) * (offset.y + radius)
        reach.normalize().multiplyScalar(radius)
        endpoint.copy(hip).add(reach)
        endpoint.y = Math.max(endpoint.y, planted.y)
      }
      const axis = endpoint.clone().sub(hip)
      const d = axis.length()
      axis.normalize()
      const along = (d * d + a * a - b * b) / (2 * d)
      const pole = v(0.1 * s, 0.24, 1)
      pole
        .addScaledVector(axis, -pole.dot(axis))
        .setLength(Math.sqrt(Math.max(0, a * a - along * along)))
      const knee = hip.clone().addScaledVector(axis, along).add(pole)
      const aim = q().setFromUnitVectors(
        upper.clone().normalize(),
        knee.clone().sub(hip).normalize(),
      )
      const calf = q().setFromUnitVectors(
        lower.clone().normalize(),
        endpoint.clone().sub(knee).normalize(),
      )
      thigh.quaternion.copy(aim)
      shin.quaternion.copy(aim).invert().multiply(calf)
      const pitch = Math.min(0.63, Math.max(0, endpoint.y - planted.y) * 3.1)
      const yaw = Math.atan2(part.leg.x, Math.max(0.32, part.leg.z)) * part.lift
      const toe = q()
        .setFromAxisAngle(v(0, 1, 0), yaw)
        .multiply(q().setFromAxisAngle(v(1, 0, 0), pitch))
      foot.quaternion.copy(calf).invert().multiply(toe)
      return endpoint
    }
  }

  const legs = [leg('l', 1), leg('r', -1)]
  return (track, t) => {
    const p = pose(track, t)
    const transfer = p.R.lift - p.L.lift
    const shift = v(transfer * rest.foot_l.x * 0.88, -0.017 * transfer * transfer, 0)
    bones.pelvis.position.copy(home).add(shift)
    const twist = (p.R.arm.z - p.L.arm.z) * 0.115
    bones.spine_01.quaternion.setFromAxisAngle(Z, -transfer * 0.095)
    bones.spine_03.rotation.y = twist
    bones.neck_01.rotation.y = (p.L.arm.y - p.R.arm.y) * 0.27 - twist
    bones.head.rotation.x = -0.07 * (p.L.arm.y + p.R.arm.y + 1)
    const torso = bones.spine_01.quaternion.clone().multiply(bones.spine_03.quaternion)
    const feet = []
    for (const [i, id] of ['l', 'r'].entries()) {
      const s = i === 0 ? 1 : -1
      const part = i === 0 ? p.L : p.R
      const axis = v(s, 0, 0)
      const clavicle = bones['clavicle_' + id]
      clavicle.rotation.z = s * 0.32 * Math.max(0, part.arm.y)
      const upper = part.elbow.clone().sub(part.shoulder).normalize()
      const fore = part.finger.clone()
      // Keep the relaxed arm just outside the hip and the overhead arm clear of the ear.
      const clearance =
        s * (0.11 * Math.max(0, -part.arm.y) ** 6 + 0.065 * Math.max(0, part.arm.y) ** 6)
      upper.x += clearance
      fore.x += clearance
      const shoulder = q().setFromUnitVectors(axis, upper.normalize())
      const elbow = q().setFromUnitVectors(axis, fore.normalize())
      bones['upperarm_' + id].quaternion
        .copy(torso)
        .multiply(clavicle.quaternion)
        .invert()
        .multiply(shoulder)
      bones['lowerarm_' + id].quaternion.copy(shoulder).invert().multiply(elbow)
      bones['hand_' + id].rotation.z = -s * 0.065
      feet.push(legs[i](part, shift))
    }
    return feet
  }
}
