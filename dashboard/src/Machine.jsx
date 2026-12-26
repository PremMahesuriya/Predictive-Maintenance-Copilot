import { isNumber, spindlePower } from './readings.js'

// Side view of a knee-type milling machine. The labels show the current readings.
export default function Machine({ readings, faults, worn, running }) {
  const show = (name, unit, digits = 0) =>
    isNumber(readings[name]) ? `${Number(readings[name]).toLocaleString('en', { maximumFractionDigits: digits })} ${unit}` : 'No reading'
  const power = isNumber(readings.torque) && isNumber(readings.rotational_speed)
    ? `${spindlePower(readings).toFixed(1)} kW` : 'No reading'
  const mark = (name) => faults.has(name) ? 'fault' : name === 'cutter' && worn ? 'worn' : ''
  const part = (name) => `part ${mark(name)}`
  const labels = [
    { part: 'motor', name: 'Spindle power', value: power, y: 44, to: [318, 58] },
    { part: 'spindle', name: 'Rotational speed', value: show('rotational_speed', 'rpm'), y: 112, to: [307, 180] },
    { part: 'chuck', name: 'Torque', value: show('torque', 'Nm', 1), y: 180, to: [303, 215] },
    { part: 'cutter', name: 'Tool wear', value: show('tool_wear', 'min'), y: 248, to: [294, 252] },
    { part: 'work', name: 'Process temperature', value: show('process_temperature', 'K', 1), y: 316, to: [342, 288] },
  ]
  return (
    <svg className={running ? 'machine running' : 'machine'} viewBox="0 0 620 400" role="img"
      aria-label={faults.size ? 'Milling machine, with the parts linked to the predicted failure marked in red'
        : worn ? 'Milling machine, with the cutter marked in amber because it is due for replacement'
          : 'Milling machine with the current readings'}>
      <defs>
        <clipPath id="flutes"><path d="M275 230h22v38l-4 6h-14l-4-6z" /></clipPath>
      </defs>
      <g className="drawing">
      <path className="floor" d="M40 380H400" />

      <g className="part">
        <path d="M72 356h284v24H72z" />
        <path d="M92 92q0-12 12-12h62q12 0 12 12v264H92z" />
        <path className="detail" d="M108 112h54M108 122h54M108 132h54M108 300h54v36h-54z" />
        <path d="M178 316h132v24l-46 16h-86z" />
        <path className="detail" d="M178 328h132M236 356v-16" />
        <path d="M206 300h140v16H206z" />
      </g>
      <g className="part">
        <path d="M84 60h252q10 0 10 10v66q0 10-10 10H226l-18-22H84z" />
        <path className="detail" d="M100 76h110M236 92h94M236 104h94" />
      </g>

      <g className={part('motor')}>
        <path d="M258 16q0-6 6-6h44q6 0 6 6v44h-56z" />
        <path className="detail" d="M268 20v32M277 20v32M286 20v32M295 20v32M304 20v32" />
      </g>
      <g className={part('spindle')}>
        <path d="M262 146h48v52h-48z" />
        <path className="detail" d="M262 160h48M262 184h48" />
      </g>
      <g className={part('chuck')}>
        <path d="M266 198h40l-6 32h-28z" />
        <path className="detail" d="M270 214h32" />
      </g>
      <g className={part('cutter')}>
        <path d="M275 230h22v38l-4 6h-14l-4-6z" />
        <g clipPath="url(#flutes)">
          <path className="detail flutes" d="M270 226l32 14M270 240l32 14M270 254l32 14M270 268l32 14M270 282l32 14" />
        </g>
      </g>

      <g className="part">
        <path className="pipe" d="M226 146v46q0 14 12 20l18 12" />
        <path className="coolant" d="M259 227l12 24" />
        <path d="M176 292h200v10H176z" />
        <path className="detail" d="M192 297h168" />
      </g>
      <g className={part('work')}>
        <path d="M222 274h124v18H222z" />
        <path className="detail" d="M234 292l12-18M250 292l12-18M306 292l12-18M322 292l12-18" />
      </g>

      </g>

      <g className={`label ${faults.has('air') ? 'fault' : ''}`}>
        <text x="8" y="22">Air temperature</text>
        <text className="value" x="8" y="44">{show('air_temperature', 'K', 1)}</text>
      </g>
      {labels.map((l) => (
        <g key={l.name} className={`label ${mark(l.part)}`}>
          <path d={`M446 ${l.y - 6}H424L${l.to[0]} ${l.to[1]}`} />
          <circle cx={l.to[0]} cy={l.to[1]} r="3" />
          <text x="456" y={l.y - 12}>{l.name}</text>
          <text className="value" x="456" y={l.y + 10}>{l.value}</text>
        </g>
      ))}
    </svg>
  )
}
