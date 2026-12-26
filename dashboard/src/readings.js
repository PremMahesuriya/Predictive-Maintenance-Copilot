// Limits match the Reading model in src/copilot/api.py. "seen" is the full range in the training data
// and "typical" holds the middle 90% of it.
export const FIELDS = [
  { name: 'air_temperature', label: 'Air temperature', unit: 'K', step: 0.1, above: 250, below: 350, seen: [295.3, 304.5], typical: [297.1, 303.5] },
  { name: 'process_temperature', label: 'Process temperature', unit: 'K', step: 0.1, above: 250, below: 400, seen: [305.7, 313.8], typical: [307.7, 312.5] },
  { name: 'rotational_speed', label: 'Rotational speed', unit: 'rpm', step: 1, above: 0, below: 5000, seen: [1168, 2886], typical: [1332, 1868] },
  { name: 'torque', label: 'Torque', unit: 'Nm', step: 0.1, from: 0, below: 200, seen: [3.8, 76.6], typical: [23.5, 56.1] },
  { name: 'tool_wear', label: 'Tool wear', unit: 'min', step: 1, from: 0, below: 500, seen: [0, 253], typical: [10, 206] },
]

export const TYPES = { L: 'Low', M: 'Medium', H: 'High' }

// The middle value of each reading in the training data
export const TYPICAL = {
  type: 'L', air_temperature: '300.1', process_temperature: '310.1', rotational_speed: '1503', torque: '40.1', tool_wear: '108',
}
export const RISKY = {
  type: 'L', air_temperature: '302', process_temperature: '310', rotational_speed: '1300', torque: '65', tool_wear: '230',
}
export const SAFE = {
  type: 'M', air_temperature: '300', process_temperature: '310', rotational_speed: '1540', torque: '40', tool_wear: '50',
}

const NAMES = {
  type: ['Product grade', ''],
  air_temperature: ['Air temperature', 'K'],
  process_temperature: ['Process temperature', 'K'],
  temp_diff: ['Temperature gap', 'K'],
  rotational_speed: ['Rotational speed', 'rpm'],
  torque: ['Torque', 'Nm'],
  power_w: ['Spindle power', 'W'],
  tool_wear: ['Tool wear', 'min'],
  strain: ['Tool strain', 'min·Nm'],
}

export function isNumber(text) {
  return String(text).trim() !== '' && Number.isFinite(Number(text))
}

export function check(field, text) {
  if (!isNumber(text)) return { error: 'Enter a number.' }
  const value = Number(text)
  const tooLow = field.from === undefined ? value <= field.above : value < field.from
  if (tooLow || value >= field.below) {
    const low = field.from === undefined ? `above ${field.above}` : `${field.from} or more`
    return { error: `Must be ${low} and below ${field.below} ${field.unit}.` }
  }
  const [min, max] = field.seen
  if (value < min || value > max) {
    return { warning: `Outside the training data (${min} to ${max}), so the result is less reliable.` }
  }
  return {}
}

export function celsius(kelvin) {
  return `${(Number(kelvin) - 273.15).toFixed(1)} °C`
}

// Never show 0% or 100%: the model is not that certain.
export function percent(p) {
  if (p < 0.001) return 'under 0.1%'
  if (p > 0.999) return 'over 99.9%'
  return `${(p * 100).toFixed(1)}%`
}

export function describeDriver({ feature, value, side }) {
  const [label, unit] = NAMES[feature] ?? [feature, '']
  if (feature === 'type') return { label, reading: Object.values(TYPES)[value] ?? String(value) }
  const reading = `${value.toLocaleString('en', { maximumFractionDigits: 1 })} ${unit}`
  return { label, reading: side ? `${reading}, on the ${side} side` : reading }
}

// Passages are cut by length, so they can start or end in the middle of a sentence.
export function tidy(text) {
  const start = /^[a-z]/.test(text) ? `… ${text.replace(/^\S+\s+/, '')}` : text
  return /[.!?]$/.test(start) ? start : `${start} …`
}

// Position on the slider, in percent, kept inside the track
export function place(field, value) {
  const [min, max] = field.seen
  return Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100))
}

export function spindlePower(readings) {
  return (Number(readings.torque) * Number(readings.rotational_speed) * 2 * Math.PI) / 60 / 1000
}

// Which parts of the drawing each driver belongs to. Strain is wear times torque, and the
// temperature gap uses both temperatures, so they mark two parts. Product grade marks none.
const PARTS = {
  air_temperature: ['air'], process_temperature: ['work'], temp_diff: ['air', 'work'],
  rotational_speed: ['spindle'], torque: ['chuck'], power_w: ['motor'],
  tool_wear: ['cutter'], strain: ['cutter', 'chuck'],
}
export function partsAtFault(prediction) {
  return new Set(prediction?.failure_expected ? prediction.drivers.flatMap((d) => PARTS[d.feature] ?? []) : [])
}

// "Check the cutter [1]." becomes ["Check the cutter ", 1, "."]
export function splitCitations(text, count) {
  return text.split(/\[(\d+)\]/).map((part, i) => {
    if (i % 2 === 0) return part
    const n = Number(part)
    return n >= 1 && n <= count ? n : `[${part}]`
  })
}
