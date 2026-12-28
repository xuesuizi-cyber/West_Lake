import { Group, Mesh, MeshDepthMaterial, PlaneGeometry, Quaternion, RGBADepthPacking, ShaderMaterial, Vector2, Vector3 } from 'three'
import clips from '../art/motion/cast.json' with { type: 'json' }

// CMU displacements (metres) then intrinsic XYZ radians: torso, head,
// upper/forearm L, upper/forearm R, pelvis; gait adds pitch/rise/sweep per ankle.
export function sampleMotion(clipName, seconds, out) {
  const { frames, fps } = clips[clipName]
  const f = seconds * fps, i = Math.floor(f), u = f - i
  const j = (i % frames.length + frames.length) % frames.length
  const a = frames[j], b = frames[(j + 1) % frames.length]
  out ??= new Float64Array(a.length)
  for (let k = 0; k < a.length; k++) out[k] = a[k] + (b[k] - a[k]) * u
  return out
}

// Positive distance is forward in a performer's frame (+Z after glTF conversion).
// Marks are in metres; times are fractions of the 62-second Yingbo sequence.
// [speed, backward clearance, forward clearance, mark, footfall spacing]
const passes = {
  Bay: [1.09, 12, 5.45, .412, .81],
  Fly: [1.72, 13.9, 5.65, .472, .515],
  Chase: [1.75, 13.9, 6.19, .474, .497],
  Peel: [.81, 11, 4.12, .403, .491],
  Herbs: [.83, 11, 5.23, .421, .482],
  Guest: [.79, 7.42, 10.8, .391, .513],
  Errand: [.89, 7.46, 6.12, .416, .57],
  Leaf: [.85, 6.25, 6.47, .456, .483],
  Dana: [.69, 2.82, 3.83, .625, .49],
  Raj: [.68, 2.82, 2.81, .623, .517],
  Guide: [.66, 9.61, 4.08, .619, .484],
  Theo: [.64, 9.61, 4.31, .622, .507],
  Ria: [.62, 9.61, 4.69, .625, .478],
  Jun: [.93, 5.8, 8.68, .622, .568],
  Liz: [.93, 4.25, 9.55, .625, .556],
  Yi: [.9, 4.57, 7.86, .624, .537],
}
const { PI, sin, cos, abs, min, max, atan2, acos } = Math
const tau = PI * 2
const up = new Vector3(0, 1, 0)
const sides = ['L', 'R']
const clamp = (x, a, b) => max(a, min(b, x))
const smooth = x => x * x * (3 - 2 * x)
function deck(y) {
  const d = abs(y), slope = 3.66 / 16.75
  return .009 + (d < 8.5 ? 4.06 - slope * d * d / 17 : .4 + slope * max(0, 21 - d))
}

// Join a constant-speed crossing to its waiting marks with a quadratic roll-off.
function positive(x, radius) {
  return x < -radius ? 0 : x > radius ? x : (x + radius) ** 2 / (4 * radius)
}

const lateral = new Vector3(1, 0, 0)
const front = new Vector3(0, 0, 1)

// The arch ends in a convex crease against the flat causeway. Test the
// entire elliptical outsole against each plane, not just the ankle centre.
function soleSupport(n) {
  return .08 * n.y - .053 * n.z + Math.hypot(.052 * n.x, .133 * n.z)
}

// Stretch only the drawables. The joint frame must remain orthonormal even
// when the adjacent link needs a different extension.
function link(root, drawable) {
  const pivot = new Group()
  pivot.position.copy(drawable.position)
  root.add(pivot)
  pivot.add(drawable)
  drawable.position.set(0, 0, 0)
  return pivot
}

function contact(root, plane, horse) {
  const patch = new Mesh(plane, new ShaderMaterial({
    transparent: true, depthWrite: false,
    uniforms: { strength: { value: 0 } },
    vertexShader: `
      varying vec2 st;
      #include <common>
      #include <logdepthbuf_pars_vertex>
      void main() {
        st = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader: `
      varying vec2 st;
      uniform float strength;
      #include <logdepthbuf_pars_fragment>
      void main() {
        #include <logdepthbuf_fragment>
        float d = length(st - .5);
        gl_FragColor = vec4(.012, .011, .009, strength * (1. - smoothstep(.04, .5, d)));
      }`
  }))
  patch.scale.set(horse ? .35 : .31, 1, horse ? .42 : .54)
  root.add(patch)
  return patch
}

// Same two lap weights and four signed correctives as garment_motion.Tunic.
// They follow the solved thigh rather than an assumed stride phase.
function fitTunic(body) {
  let folds
  function bind(source) {
    const mat = source.clone(), key = source.customProgramCacheKey()
    mat.customProgramCacheKey = () => `tunic:${key}`
    mat.onBeforeCompile = (shader, renderer) => {
      source.onBeforeCompile(shader, renderer)
      shader.uniforms.knees = folds
      shader.vertexShader = `attribute float _panell, _panelr;
        uniform vec2 knees;
        ` + shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
          vec2 pressure=max(vec2(0.),vec2(_panell,_panelr)*knees);
          float lift=pressure.x+pressure.y;
          transformed+=vec3(.18*position.x,.136,.146*sign(_panell+_panelr))*lift;`)
    }
    return mat
  }
  let depth
  body.traverse(mesh => {
    if (!mesh.isMesh || !mesh.geometry.hasAttribute('_panell')) return
    folds ??= { value: new Vector2() }
    mesh.material = bind(mesh.material)
    if (mesh.castShadow) {
      depth ??= bind(new MeshDepthMaterial({ depthPacking: RGBADepthPacking }))
      mesh.customDepthMaterial = depth
    }
  })
  return folds?.value
}

function rig(model, name, parts, bridge, plane) {
  const id = name.split('_')[1], horse = id === 'Bay'
  const running = id === 'Fly' || id === 'Chase'
  const carrying = !!parts.pole
  const root = new Group()
  root.name = name
  root.position.copy(parts.body.position)
  root.scale.copy(parts.body.scale)
  root.quaternion.copy(parts.body.quaternion)
  const scale = root.scale.x
  root.position.y -= scale * (horse ? 1.05 : .9)
  const origin = root.position.clone()
  const y = origin.dot(bridge)
  const forward = new Vector3(0, 0, 1).applyQuaternion(root.quaternion)
  const localBridge = bridge.clone().applyQuaternion(root.quaternion.clone().invert())
  const direction = localBridge.z
  const normal = new Vector3(), pitch = new Quaternion()
  model.add(root)
  for (const obj of Object.values(parts)) root.attach(obj)
  const knees = fitTunic(parts.body)
  const localKnee = new Vector3(), torsoInverse = new Quaternion()
  const upper = parts.rider || parts.body
  if (horse) {
    parts.body.attach(parts.rider)
    parts.body.attach(parts.neck)
    parts.body.attach(parts.tail)
  }
  upper.attach(parts.head)
  const reins = horse && []
  for (const side of sides) {
    const arm = parts['arm' + side], wrist = parts['wrist' + side]
    upper.attach(arm)
    arm.attach(wrist)
    if (horse) {
      reins.push({ arm, wrist, bind: wrist.position.clone().normalize() })
      parts.neck.attach(wrist)
    }
  }
  if (carrying) {
    parts.body.attach(parts.pole)
    parts.pole.attach(parts.loadB)
    parts.pole.attach(parts.loadF)
  }
  const shoulder = carrying && parts.armR.position.clone().sub(parts.pole.position)
  const pass = passes[id]
  const seed = (origin.x * 8.7 + origin.z * 3.43) % tau
  const gait = running ? 'run' : 'walk'
  const clip = clips[gait]
  const pose = id === 'Fan' || id === 'Shade'
  const camera = id === 'Photo' || id === 'Jian' || id === 'Lu'
  const streamer = id === 'Live'
  const talking = streamer || id === 'Photo' || id === 'Guide'
  const fan = id === 'Fan'
  const leadSide = pose ? (fan ? 1 : -1) : sin(seed * 1.71) < 0 ? -1 : 1
  const restWidth = pose ? -.012 : camera ? .065 : .039 + .013 * cos(seed)
  const stagger = pass ? .046 : pose ? .078 : camera ? .115 : .081 + .022 * sin(seed)
  const still = new Float64Array(24), action = new Float64Array(30)
  const gesture = new Float64Array(24)
  const pelvis = new Quaternion(), bank = new Quaternion(), turn = new Quaternion()
  const rocker = new Vector3()
  const legs = (horse ? ['BL', 'FL', 'BR', 'FR'] : sides).map((side, i) => {
    const upper = parts['thigh' + side], lower = parts['shin' + side], foot = parts['foot' + side]
    const thigh = link(root, upper), shin = link(root, lower)
    const { x, z } = thigh.position
    const mark = (x * localBridge.x + z * direction) * scale
    const patch = contact(root, plane, horse)
    const sign = i ? 1 : -1
    return { thigh, shin, upper, lower, foot, patch, mark, x, z, sign, channel: 24 + 3 * i,
      phase: horse ? i / 4 : -i * clip.opposite, bend: side[0] === 'B' ? -1 : 1 }
  })
  const fly = parts.kite && tether(parts)
  const speed = pass?.[0], step = pass?.[4]
  const stride = pass && 2 * step
  const toe = horse ? .098 : .186, heel = horse ? .06 : .08
  const bindLength = horse ? .484 : .41
  const stance = running ? .336 : horse ? .638 : .594
  const hip = horse ? 1.05 : .9
  const length = horse ? .513 : pose ? .414 : .418
  let lastDistance
  return (time, progress) => {
    const t = time + seed
    let exchange, prepare
    let phase = 0, weight = 0, distance = 0, lift = 0, travel = 0, remaining = 0, cycle = 0, lead = 0
    if (pass) {
      const d = (progress - pass[3]) * 62 * speed
      distance = d >= pass[2] + speed * .75 ? pass[2]
        : positive(d + pass[1], speed * .75) - positive(d - pass[2], speed * .75) - pass[1]
      travel = distance + pass[1]
      remaining = pass[2] - distance
      weight = smooth(clamp(min(travel, remaining) / step, 0, 1))
      cycle = travel / stride + .098 * seed
      phase = tau * cycle
      // Compress the first and last footfalls near the waiting marks. Stance
      // centres stay fixed in deck space even as the foot cadence changes.
      // At either stop, even the far anchor of a half-completed swing must
      // clamp to the mark. Confine the extra phase to the slowest steps.
      const power = horse ? 2 : 5
      lead = stride * (horse ? 1 : 1 - stance * .5) *
        (max(0, 1 - remaining / step) ** power - max(0, 1 - travel / step) ** power)
      cycle += lead / stride
      if (horse) lift = weight * (-.017 + .018 * sin(phase * 2))
    }
    if (!horse) {
      sampleMotion('idle', t * (.91 + .098 * cos(seed)), still)
      if (talking || pose) {
        sampleMotion('gesture', (t + 2.7) * (streamer ? 1 : pose ? .64 : .81), gesture)
        for (let i = 0; i < 24; i++) {
          const mix = pose ? .34 : talking && i >= 9 && i < 15 ? .94 : .64
          still[i] += mix * (gesture[i] - still[i])
        }
      }
      if (weight > 0) {
        sampleMotion(gait, cycle * clip.frames.length / clip.fps, action)
        for (let i = 0; i < 24; i++) {
          // Let a walker look around independently of the repeated gait.
          const residual = i >= 6 && i < 9 ? .57 : i >= 3 && i < 6 ? .19 : 0
          still[i] += weight * (action[i] - (1 - residual) * still[i])
        }
      }
      const rest = 1 - weight
      const station = y + direction * distance
      const incline = abs(deck(station + .5) - deck(station - .5))
      lift = pose ? .52 * still[1] + .004 : still[1] - weight * ((running ? .003 : .013) + .083 * incline) - rest * .005
      const shift = still[0] - rest * leadSide * (pose ? .049 : .028)
      parts.body.position.set(shift, hip + lift, still[2])
      if (pose) {
        // Both sitters turn on a common beat, independent of their idle clips.
        const beat = ((time - 34) % 12 + 12) % 12
        exchange = smooth(clamp(beat / 1.22, 0, 1)) * smooth(clamp((3.3 - beat) / 1.16, 0, 1))
        prepare = smooth(clamp(beat / .85, 0, 1)) * smooth(clamp((3.54 - beat) / .91, 0, 1))
        const bodyYaw = fan ? .54 + .61 * exchange : -.164 - .45 * exchange
        parts.body.rotation.set(.35 * still[3], bodyYaw + .29 * still[4], .43 * still[5])
        const yaw = fan ? -.047 + 2.076 * exchange : -.338 - .538 * exchange
        const nod = fan ? .036 - .031 * exchange : .412 - .421 * exchange
        const roll = fan ? -.218 + .155 * exchange : .133 - .063 * exchange
        parts.head.quaternion.copy(parts.body.quaternion).invert()
          .multiply(turn.setFromAxisAngle(up, yaw + .18 * still[7]))
          .multiply(pitch.setFromAxisAngle(lateral, nod + .23 * still[6]))
          .multiply(bank.setFromAxisAngle(front, roll + .42 * still[8]))
      } else {
        const tilt = (running ? .145 : carrying ? .074 : .037) * weight + (camera ? .056 : .009) * rest
        parts.body.rotation.set(tilt + still[3], still[4] + rest * leadSide * .048,
          still[5] - rest * leadSide * .032)
        parts.head.rotation.set(still[6] * (camera ? .32 : .81) - (running ? .33 : 0),
          still[7] * (camera || streamer ? .32 : 1) - rest * leadSide * .028,
          still[8] + rest * leadSide * .019 + (carrying ? .098 : 0))
      }
      pelvis.setFromAxisAngle(up, still[22] + rest * leadSide * .081)
        .multiply(turn.setFromAxisAngle(front, still[23] + rest * leadSide * .039))
    }
    // Hip sway changes the knee solution even when both soles stay planted.
    if (!horse || distance !== lastDistance) {
      if (knees) torsoInverse.copy(parts.body.quaternion).invert()
      lastDistance = distance
      const mark = y + direction * distance
      root.position.copy(origin).addScaledVector(forward, distance)
      root.position.y = deck(mark)
      for (const leg of legs) {
        let swing = 0, offset = 0, planted = 1, span = 0
        const u = cycle + leg.phase - Math.floor(cycle + leg.phase)
        if (pass) {
          const centre = (stance * .5 - u) * stride + lead
          let a = clamp(centre, -travel, remaining)
          let b = clamp(centre + stride, -travel, remaining)
          if (running) {
            // Keep the penultimate contact well clear of the final one,
            // even when the finish line nearly coincides with a footfall.
            if (a < remaining) a -= .23 * step * max(0, 1 - (remaining - a) / step) ** 2
            if (b < remaining) b -= .23 * step * max(0, 1 - (remaining - b) / step) ** 2
          }
          if (b > a) swing = max(0, (u - stance) / (1 - stance))
          const blend = smooth(swing)
          offset = a + (b - a) * blend
          // Blend the stagger into the contact marks, not into time: a planted
          // shoe must not move as the weight shifts or the root accelerates.
          const start = 1 - smooth(clamp(min(a + travel, remaining - a) / step, 0, 1))
          const end = 1 - smooth(clamp(min(b + travel, remaining - b) / step, 0, 1))
          planted = start + (end - start) * blend
          if (!horse) {
            // Shift both marks uphill so the downhill leg needn't telescope.
            // Evaluate the slope at fixed marks, never at the moving pelvis.
            const rear = mark + direction * a, next = mark + direction * b
            const rearSlope = deck(rear + .5) - deck(rear - .5)
            const nextSlope = deck(next + .5) - deck(next - .5)
            offset += .31 * scale * direction * ((1 - blend) * (1 - start) * rearSlope + blend * (1 - end) * nextSlope)
            span = min(1, (b - a) / (.3 * stride))
          }
        }
        const sign = leg.sign, channel = leg.channel
        const arc = sin(PI * swing)
        const air = arc ** 2 * (horse ? weight : span)
        const spread = horse ? 0 : sign * (planted * restWidth - (1 - planted) * .023)
          + air * action[channel + 2] * (running ? .38 : .64)
        if (!horse) offset += sign * leadSide * stagger * planted * scale
        const footY = mark + leg.mark + direction * offset + localBridge.x * spread * scale
        const hill = (deck(footY) - root.position.y) / scale
        const yaw = horse ? 0 : sign * (.068 + planted * (.125 + .055 * cos(seed + sign)))
        const atJoin = !horse && abs(abs(footY) - 21) < .5
        let grade = abs(footY) >= 21 ? 0 : -3.66 / 16.75 * clamp(footY / 8.5, -1, 1)
        if (horse) grade = (deck(footY + .09) - deck(footY - .09)) / .18
        if (atJoin) {
          const along = scale * (direction * cos(yaw) + localBridge.x * sin(yaw))
          if (abs(along) > .001) {
            grade = (deck(footY + toe * along) - deck(footY - heel * along)) / ((toe + heel) * along)
          }
        }
        normal.copy(up).addScaledVector(localBridge, -grade)
        const gradeLength = normal.length()
        const patch = leg.patch
        patch.quaternion.setFromUnitVectors(up, normal.normalize()).multiply(turn.setFromAxisAngle(up, yaw))
        patch.position.set(0, .006 / scale, horse ? .019 : .053).applyQuaternion(patch.quaternion)
        patch.position.x += leg.x + spread
        patch.position.y += hill
        patch.position.z += leg.z + offset / scale
        // At impact and toe-off rotate about the contacting edge, not the ankle.
        const gate = smooth(clamp(max(.137 - u, u - stance + .133) / .127, 0, 1))
        const roll = horse ? weight * sin(tau * swing) * .165
          : weight * gate * action[channel] * (running ? .54 : .59)
        const edge = roll > 0 ? toe : -heel
        const rise = .08 * (cos(roll) - 1) + edge * sin(roll)
        const clearance = horse ? .116 * air : max(.061 * span * arc,
          (weight * action[channel + 1] * (running ? .77 : .93) - rise) * min(1, 3 * air))
        const height = horse ? max(.08 + rise, .08 + clearance) : .08
        leg.foot.position.set(leg.x + spread, hill + height * gradeLength, leg.z + offset / scale)
        if (!horse) {
          rocker.set(0, rise + clearance, edge * (1 - cos(roll)) + .08 * sin(roll))
          leg.foot.position.add(rocker.applyQuaternion(patch.quaternion))
        }
        patch.material.uniforms.strength.value = .66 * (1 - smooth(min(1, max(rise, clearance) / .16)))
        leg.foot.quaternion.copy(patch.quaternion).multiply(pitch.setFromAxisAngle(lateral, roll))
        if (horse) leg.thigh.position.y = hip + lift
        else leg.thigh.position.set(leg.x, 0, leg.z).applyQuaternion(pelvis).add(parts.body.position)
        const ankle = leg.foot.position, start = leg.thigh.position
        if (atJoin) {
          const station = mark + ankle.dot(localBridge) * scale
          const inverse = turn.copy(leg.foot.quaternion).invert()
          const level = soleSupport(normal.copy(up).applyQuaternion(inverse))
          const incline = soleSupport(normal.copy(up).addScaledVector(localBridge,
            Math.sign(station) * 3.66 / 16.75).applyQuaternion(inverse))
          const surface = (.409 - root.position.y) / scale + clearance * gradeLength
          ankle.y = max(ankle.y, surface + level,
            surface + incline + (21 - abs(station)) * 3.66 / (16.75 * scale))
        }
        const dx = ankle.x - start.x, drop = start.y - ankle.y, reach = ankle.z - start.z
        const radius = Math.hypot(drop, reach, dx)
        const angle = atan2(reach, Math.hypot(drop, dx))
        // Ease into extension instead of snapping the knee straight.
        const tension = radius * .5 - length
        const ext = horse ? max(length, radius * .5) : length + .5 * (tension + Math.hypot(tension, .007))
        const flex = leg.bend * acos(min(1, radius / (2 * ext)))
        leg.upper.scale.y = leg.lower.scale.y = ext / bindLength
        bank.setFromAxisAngle(front, atan2(dx, drop))
        turn.setFromAxisAngle(up, yaw * .56)
        leg.thigh.quaternion.copy(bank).multiply(pitch.setFromAxisAngle(lateral, -angle - flex)).multiply(turn)
        leg.shin.position.set(0, -ext, 0).applyQuaternion(leg.thigh.quaternion).add(start)
        if (knees) {
          localKnee.subVectors(leg.shin.position, start).applyQuaternion(torsoInverse)
          const theta = atan2(localKnee.z, -localKnee.y)
          knees.setComponent(sign < 0 ? 0 : 1, Math.sign(theta) * clamp((abs(theta) - .10) / .92, 0, 1))
        }
        leg.shin.quaternion.copy(bank).multiply(pitch.setFromAxisAngle(lateral, -angle + flex)).multiply(turn)
      }
    }
    if (horse) {
      parts.body.position.y = hip + lift + .004 * sin(t * 1.92)
      parts.body.position.x = sin(t * .91) * .005 - weight * .018 * sin(phase - .28)
      parts.body.rotation.y = .46 * (.024 * sin(t * .743) + .061 * weight * sin(phase))
      parts.body.rotation.x = .026 * weight + .004 * cos(t * 1.32)
      parts.head.rotation.y = .124 + .116 * sin(t * .707) + .029 * sin(t * 1.739) - .053 * weight * sin(phase)
      parts.head.rotation.x = .096 + .018 * cos(t * 1.51) - .025 * weight * cos(phase * 2)
      parts.head.rotation.z = -.066
      parts.neck.rotation.x = .043 * sin(phase * 2 + 1.2) * weight + .024 * sin(t * 1.11)
      parts.neck.rotation.y = .036 * sin(t * .84)
      parts.tail.rotation.z = .188 * sin(t * 2.13) + .092 * cos(t * 3.19)
      parts.tail.rotation.x = .041 * sin(t * 2.6)
      parts.rider.rotation.x = -.024 * cos(phase * 2) * weight
      parts.rider.rotation.z = .025 * sin(phase) * weight
      // The forearms share the bridle frame. Reach back to each shoulder
      // while the rider absorbs the gait independently in the saddle.
      torsoInverse.copy(parts.rider.quaternion).invert()
      for (const { arm, wrist, bind } of reins) {
        normal.copy(wrist.position).applyQuaternion(parts.neck.quaternion).add(parts.neck.position)
          .sub(parts.rider.position).applyQuaternion(torsoInverse).sub(arm.position).normalize()
        arm.quaternion.setFromUnitVectors(bind, normal)
      }
      return
    }
    if (carrying) {
      const roll = .039 * sin(phase * 2 - .89) * weight + .011 * cos(t * 1.64)
      parts.pole.rotation.x = roll - .074 * weight - still[3]
      parts.loadF.rotation.x = -roll + .092 * weight * sin(phase * 2 - 1.48) + .022 * sin(t * 2.6)
      parts.loadB.rotation.x = -roll + .072 * weight * sin(phase * 2 - 1.99) - .019 * sin(t * 2.27)
      parts.loadF.rotation.z = .043 * weight * sin(phase)
      parts.loadB.rotation.z = .041 * weight * sin(phase - .64)
      // Rotate the complete gripping chain around the pole pivot. This moves
      // the shoulder a few millimetres but leaves zero slip at the hand.
      parts.armR.rotation.x = parts.pole.rotation.x
      parts.armR.position.copy(shoulder).applyQuaternion(parts.pole.quaternion).add(parts.pole.position)
    }
    for (const side of sides) {
      const sign = side === 'R' ? 1 : -1
      const arm = parts['arm' + side], wrist = parts['wrist' + side]
      if ((carrying || fly) && sign > 0) continue
      const i = sign < 0 ? 9 : 15
      if (pose) {
        if (fan && sign < 0) {
          arm.rotation.set(.28 * prepare + .41 * still[i], .39 * still[i + 1], .48 * prepare)
          wrist.rotation.set(.34 * prepare + .54 * still[i + 3], .096 * sin(t * 1.59), -.31 * prepare + .07 * cos(t * 1.72))
        } else if (fan) {
          arm.rotation.set(.48 * still[i], .28 - .44 * prepare, -.278 - .21 * prepare + .54 * still[i + 2])
          wrist.rotation.set(.57 * still[i + 3], .16, .205 + .095 * sin(t * 1.66) - .34 * prepare)
        } else if (sign < 0) {
          const offer = .5 + .5 * sin(t * 1.58)
          arm.rotation.set(-.148 * offer + .5 * still[i], .095 * prepare, -.116 * offer)
          wrist.rotation.set(-.19 * offer + .56 * still[i + 3], .11 * offer, -.081 * prepare)
        } else {
          arm.rotation.set(.36 * still[i], .036 * sin(t * 1.42), .042 * exchange)
          wrist.rotation.set(-.18 - .35 * still[i] + .026 * cos(t * 1.73), 0, .075 - .042 * exchange)
        }
      } else if ((camera && (sign > 0 || id !== 'Photo')) || (streamer && sign > 0)) {
        // Single correction for a two-handed camera; the free palm of Photo
        // and Live can direct the sitters without tilting the lens.
        const framing = .29 * still[15] + .11 * still[18]
        arm.rotation.set(framing, 0, 0)
        wrist.rotation.set(-.81 * framing, 0, 0)
      } else if (sign < 0 && id === 'Guide') {
        arm.rotation.set(.64 * gesture[9], gesture[10], gesture[11])
        wrist.rotation.set(gesture[12], gesture[13], 1.47 * gesture[14])
      } else {
        arm.rotation.set(still[i], still[i + 1], still[i + 2] + (talking ? 0 : sign * .043))
        wrist.rotation.set(still[i + 3] - (talking ? 0 : .056), still[i + 4], still[i + 5])
      }
    }
    if (fly) {
      parts.armR.rotation.x = .162 * sin(t * 2.14) + .068 * weight * sin(phase)
      parts.wristR.rotation.x = -.137 * cos(t * 2.14)
      fly(time)
    }
  }
}

function tether(parts) {
  const { kite, line, wristR, tailL, tailR } = parts
  kite.attach(tailL)
  kite.attach(tailR)
  const reel = wristR.worldToLocal(line.getWorldPosition(new Vector3()))
  const rest = kite.position.clone(), vector = new Vector3()
  const cord = line.geometry.getAttribute('position')
  const samples = cord.array.slice()
  line.frustumCulled = false
  return time => {
    // Slow wind envelope with a faster roll response. The ribbon ends lag the wing.
    const gust = sin(time * 1.17) + .36 * sin(time * 2.41 + .27)
    kite.position.copy(rest)
    kite.position.x += .52 * gust
    kite.position.y += .244 * sin(time * 1.64) - .089 * gust ** 2
    kite.position.z += .41 * cos(time * 1.17) + .076 * sin(time * 3.97)
    kite.rotation.set(-.27 + .102 * sin(time * 2.22), .26 * gust, -.236 * cos(time * 1.17))
    tailL.rotation.z = .22 * sin(time * 4.46) + .15 * sin(time * 2.91)
    tailR.rotation.z = .23 * sin(time * 4.46 - .71) + .154 * sin(time * 2.91)
    tailR.rotation.x = .184 * cos(time * 3.87)
    tailL.rotation.x = .231 * cos(time * 3.87 - .79)
    line.position.copy(reel)
    wristR.localToWorld(line.position)
    line.parent.worldToLocal(line.position)
    vector.subVectors(kite.position, line.position)
    line.scale.y = vector.length()
    line.quaternion.setFromUnitVectors(up, vector.normalize())
    const slack = .373 + .171 * sin(time * 1.17 - .62)
    for (let i = 0; i < cord.count; i++) {
      const f = samples[3 * i + 1]
      cord.setX(i, samples[3 * i] + slack * f * (1 - f))
    }
    cord.needsUpdate = true
  }
}

export function setup(model) {
  model.updateMatrixWorld(true)
  const actors = new Map()
  for (const node of model.children) {
    const match = /^((?:Song|Today)_[A-Za-z]+)_([A-Za-z]+)$/.exec(node.name)
    if (!match) continue
    if (!actors.has(match[1])) actors.set(match[1], {})
    actors.get(match[1])[match[2]] = node
  }
  const bridge = new Vector3(0, 0, -1).applyQuaternion(actors.get('Song_Bay').body.quaternion)
  const plane = new PlaneGeometry(1, 1).rotateX(-PI / 2)
  const song = [], today = []
  for (const [name, parts] of actors) {
    if (!parts.body || !parts.head) continue
    const cast = name.startsWith('Song_') ? song : today
    cast.push(rig(model, name, parts, bridge, plane))
  }
  // Viewpoint clocks advance both ensembles even during a dissolve. Do not
  // wrap a visible pass: after arrival the feet plant and gestures continue.
  let songTime, todayTime
  return (elapsed, dt, progress, preset) => {
    if (preset === true) {
      songTime = songTime === undefined ? .435 * 62 : songTime + dt
      todayTime = todayTime === undefined ? .625 * 62 : todayTime + dt
      for (const animate of song) animate(songTime, songTime / 62)
      for (const animate of today) animate(todayTime, todayTime / 62)
    } else {
      songTime = todayTime = undefined
      for (const animate of song) animate(progress * 62, progress)
      for (const animate of today) animate(progress * 62, progress)
    }
  }
}
