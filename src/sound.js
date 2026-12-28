import shore from '../art/sound/shore.mp3?url'
import spring from '../art/sound/spring.mp3?url'
import oriole from '../art/sound/oriole.mp3?url'
import market from '../art/sound/market.mp3?url'
import visitors from '../art/sound/visitors.mp3?url'
import bronze from '../art/sound/bronze.mp3?url'

const scenes = {
  map:     { wind: 0.7, water: 0.6, birds: 9 },
  su:      { wind: 0.5, water: 0.5, birds: 6, rain: 0.55 },
  willow:  { wind: 0.6, water: 0.4, birds: 4, rain: 0.68 },
  lotus:   { wind: 0.9, water: 0.7, birds: 11, insects: 0.7 },
  pools:   { wind: 0.4, water: 0.9, insects: 1 },
  leifeng: { wind: 0.8, water: 0.7, birds: 13, insects: 0.4 },
  nanping: { wind: 0.6, water: 0.3, insects: 0.38 },
  moon:    { wind: 0.5, water: 0.85, insects: 0.35 },
  snow:    { wind: 0.38, water: 0.16 },
}

const random = (low, high) => low + Math.random() * (high - low)
let context, noise, active, suspendTimer

// Some MP3 decoders retain encoder padding. Put the loop point inside a blend
// of the last and first 200 ms, clear of either padded edge.
function splice(buffer) {
  const count = Math.round(buffer.sampleRate * 0.2)
  for (let channel = 0; channel < buffer.numberOfChannels; channel++) {
    const data = buffer.getChannelData(channel)
    for (let i = 0; i < count; i++) {
      const index = data.length - count + i
      const mix = Math.max(0, Math.min(1, 2 * i / count - 0.5))
      data[index] += (data[i] - data[index]) * mix
    }
  }
  return count / buffer.sampleRate
}

function createScene(id) {
  const ctx = context
  const { wind, water, birds, rain, insects } = scenes[id]
  const start = ctx.currentTime
  const output = ctx.createGain()
  output.gain.setValueAtTime(0, start)
  output.gain.linearRampToValueAtTime(0.85, start + 0.55)
  output.connect(ctx.destination)
  const sources = new Set()
  const controller = new AbortController()
  const { signal } = controller

  function play(source, dest, at, offset = 0, duration = 0) {
    source.connect(dest)
    sources.add(source)
    source.onended = () => sources.delete(source)
    if (source.buffer) source.start(at, offset)
    else source.start(at)
    if (duration) source.stop(at + duration)
  }

  function pan(position) {
    const node = ctx.createStereoPanner()
    node.pan.value = position
    node.connect(output)
    return node
  }

  function volume(level, dest = output) {
    const node = ctx.createGain()
    node.gain.value = level
    node.connect(dest)
    return node
  }

  // Fetch full responses (not byte ranges) for the offline worker. URL imports
  // are hashed by Vite, but not fetched until the listener enables this scene.
  async function load(url, ready) {
    try {
      const response = await fetch(url, { signal })
      if (!response.ok) throw new Error(`${response.status} ${url}`)
      const buffer = await ctx.decodeAudioData(await response.arrayBuffer())
      if (!signal.aborted) ready(buffer)
    } catch (error) {
      if (!signal.aborted) console.warn('Sound layer unavailable:', error)
    }
  }

  function loop(url, level, dest = output) {
    load(url, buffer => {
      const source = ctx.createBufferSource()
      source.buffer = buffer
      source.loop = true
      source.loopStart = splice(buffer)
      const now = ctx.currentTime
      const fade = volume(0, dest)
      fade.gain.setValueAtTime(0, now)
      fade.gain.linearRampToValueAtTime(level, now + 0.65)
      play(source, fade, now, source.loopStart + (now - start) % (buffer.duration - source.loopStart))
    })
  }

  function modulate(param, rate, depth) {
    const wave = ctx.createOscillator()
    wave.frequency.value = rate
    play(wave, volume(depth, param), start)
  }

  // Independent gusts on either shore, low and muffled over snow.
  for (const side of [-0.75, 0.75]) {
    const air = volume(0.105 * wind, pan(side))
    const center = id === 'snow' ? 200 : random(320, 470)
    const filter = ctx.createBiquadFilter()
    filter.type = 'bandpass'
    filter.frequency.value = center
    filter.Q.value = 0.85
    filter.connect(air)
    const source = ctx.createBufferSource()
    source.buffer = noise
    source.loop = true
    source.playbackRate.value = random(0.85, 1.15)
    play(source, filter, start, random(0, noise.duration))
    modulate(filter.frequency, random(0.04, 0.09), center * 0.35)
    modulate(air.gain, random(0.09, 0.16), 0.045 * wind)
    modulate(air.gain, random(0.21, 0.32), 0.018 * wind)
  }

  loop(shore, water)
  if (rain) loop(spring, rain)

  let sync
  if (id === 'su') {
    const left = pan(-0.65), right = pan(0)
    const old = volume(0.35, right), current = volume(0, left)
    loop(market, 0.83, old)
    loop(visitors, 0.83, current)
    let lastMix = 0, lastDistance = .35
    sync = (progress, mix) => {
      // Fade the chatter as the camera leaves Yingbo and clears the trees.
      const near = Math.max(0, Math.min(1, (progress - 0.18) / 0.09, (0.83 - progress) / 0.08))
      const distance = (0.35 + 0.65 * near) * Math.max(0,Math.min(1,(.95-progress)/.13))
      if(mix===lastMix && distance===lastDistance)return
      lastDistance=distance
      const at = ctx.currentTime
      // Equal power through the wipe. Today's visitors enter from the left;
      // the remaining market narrows to the right before disappearing.
      old.gain.setTargetAtTime(distance * Math.cos(mix * Math.PI / 2), at, 0.055)
      current.gain.setTargetAtTime(distance * Math.sin(mix * Math.PI / 2), at, 0.055)
      if (mix !== lastMix) {
        lastMix = mix
        left.pan.setTargetAtTime(-0.65 * (1 - mix), at, 0.055)
        right.pan.setTargetAtTime(0.65 * mix, at, 0.055)
      }
    }
  } else if (id === 'nanping') {
    let bell, previous
    load(bronze, buffer => { bell = buffer })
    sync = (progress, _, elapsed) => {
      // Same contact clock as JingciStriker. On a seek or resume, do not
      // replay a missed sequence of strikes or invent a hit when unmuting.
      const impact = Math.floor((elapsed - 4.5) / 12)
      if (impact === previous) return
      const lag = elapsed - (4.5 + impact * 12)
      if (bell && impact >= 0 && (previous !== undefined || lag < 0.15) && lag < 0.5) {
        const source = ctx.createBufferSource()
        source.buffer = bell
        play(source, volume(0.73 + 0.25 * Math.sin(Math.PI * progress)), ctx.currentTime)
      }
      previous = impact
    }
  }

  let calls, previousCall = -1
  if (birds) load(oriole, buffer => { calls = buffer })
  function song(at, side, level) {
    const index = (previousCall + 1 + Math.floor(Math.random() * 5)) % 6
    previousCall = index
    const source = ctx.createBufferSource()
    source.buffer = calls
    const rate = random(0.96, 1.05)
    source.playbackRate.value = rate
    play(source, volume(level, pan(side)), at, index * 2, 2 / rate)
  }

  function cricket(at) {
    const side = Math.random() < 0.5 ? -0.65 : 0.65
    const dest = pan(side)
    const pitch = (side < 0 ? 3540 : 4230) * random(0.98, 1.02)
    const rate = random(0.047, 0.072)
    const level = insects * random(0.002, 0.006)
    const end = at + random(0.5, 1.5)
    for (let t = at; t < end; t += rate * 7) {
      for (let i = 0; i < 4; i++) {
        const onset = t + i * rate
        const pulse = ctx.createOscillator()
        pulse.frequency.setValueAtTime(pitch, onset)
        pulse.frequency.linearRampToValueAtTime(pitch * 1.035, onset + 0.04)
        const note = volume(0, dest)
        note.gain.setValueAtTime(0, onset)
        note.gain.linearRampToValueAtTime(level, onset + 0.01)
        note.gain.exponentialRampToValueAtTime(level * 0.001, onset + 0.04)
        play(pulse, note, onset, 0, 0.04)
      }
    }
  }

  let nextSong = start + 0.6, nextCricket = start + 0.5
  function schedule() {
    const now = ctx.currentTime
    if (calls && nextSong <= now + 0.35) {
      const at = Math.max(now, nextSong)
      const side = random(0.25, 0.8) * (Math.random() < 0.5 ? -1 : 1)
      song(at, side, id === 'willow' ? 0.9 : 0.62)
      if (Math.random() < (id === 'willow' ? 0.67 : 0.2)) {
        song(at + random(1.45, 2), -side, 0.34)
      }
      nextSong = at + birds * random(0.81, 1.52)
    }
    if (insects && nextCricket <= now + 0.35) {
      const at = Math.max(now, nextCricket)
      cricket(at)
      nextCricket = at + random(1.4, 3.5)
    }
  }
  const timer = birds || insects ? setInterval(schedule, 180) : null
  return {
    id, sync,
    stop() {
      controller.abort()
      clearInterval(timer)
      const now = ctx.currentTime
      const level = output.gain.value
      output.gain.cancelScheduledValues(now)
      output.gain.setValueAtTime(level, now)
      output.gain.linearRampToValueAtTime(0, now + 0.12)
      for (const source of sources) source.stop(now + 0.13)
    },
  }
}

export function syncSound(progress, eraMix, elapsed) {
  active?.sync?.(progress, eraMix, elapsed)
}

export function setSound(enabled, id) {
  if (!enabled) {
    if (!active) return
    active.stop()
    active = null
    suspendTimer = setTimeout(() => context.suspend(), 160)
    return
  }
  clearTimeout(suspendTimer)
  if (!context) {
    context = new AudioContext()
    noise = context.createBuffer(1, context.sampleRate * 6, context.sampleRate)
    const samples = noise.getChannelData(0)
    for (let i = 0; i < samples.length; i++) samples[i] = random(-1, 1)
    document.addEventListener('visibilitychange', () => {
      if (!active) return
      if (document.hidden) context.suspend()
      else context.resume()
    })
  }
  if (document.hidden) context.suspend()
  else context.resume()
  if (active?.id === id) return
  active?.stop()
  active = createScene(id)
}
