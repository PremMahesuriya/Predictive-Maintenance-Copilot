import { celsius, check, FIELDS, isNumber, place, RISKY, SAFE, TYPES } from './readings.js'

export default function Readings({ readings, touched, rejected, checking, onChange, onBlur, onLoad, onSubmit }) {
  return (
    <form className="readings" onSubmit={onSubmit} noValidate>
      <div className="intro">
        <h2>Readings</h2>
        <p>Typical values are filled in. Enter your own, or load an example:</p>
        <div className="examples">
          <button type="button" disabled={checking} onClick={() => onLoad(RISKY)}>Risky machine</button>
          <button type="button" disabled={checking} onClick={() => onLoad(SAFE)}>Healthy machine</button>
        </div>
      </div>

      <fieldset className="grade" disabled={checking}>
        <legend>Product grade</legend>
        <div>
          {Object.entries(TYPES).map(([value, label]) => (
            <label key={value}>
              <input type="radio" name="type" value={value} checked={readings.type === value}
                onChange={() => onChange('type', value)} />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      {FIELDS.map((field) => (
        <Reading key={field.name} field={field} value={readings[field.name]} disabled={checking}
          rejected={rejected[field.name]} touched={touched[field.name]}
          onChange={(value) => onChange(field.name, value)} onBlur={() => onBlur(field.name)} />
      ))}
      <p className="legend"><span aria-hidden="true" /> The dark part of each slider covers 90% of the training data</p>

      <button className="primary" disabled={checking}>{checking ? 'Checking...' : 'Diagnose'}</button>
    </form>
  )
}

function Reading({ field, value, rejected, touched, disabled, onChange, onBlur }) {
  const { error, warning } = check(field, value)
  const problem = rejected ?? (touched ? error : undefined)
  const valid = isNumber(value)
  const note = problem ?? (valid ? warning : undefined)
  const [from, to] = field.typical.map((v) => `${place(field, v)}%`)
  return (
    <div className="reading">
      <div className="entry">
        <label htmlFor={field.name}>
          {field.label}
          {field.unit === 'K' && valid && <small>{celsius(value)}</small>}
        </label>
        <input id={field.name} type="text" inputMode="decimal" autoComplete="off" value={value} disabled={disabled}
          aria-invalid={Boolean(problem)} aria-describedby={note ? `${field.name}-note` : undefined}
          onChange={(e) => onChange(e.target.value)} onBlur={onBlur} />
        <span className="unit">{field.unit}</span>
      </div>
      <input type="range" aria-label={`${field.label} slider`} disabled={disabled} style={{ '--from': from, '--to': to }}
        min={field.seen[0]} max={field.seen[1]} step={field.step} value={valid ? Number(value) : field.seen[0]}
        onChange={(e) => onChange(e.target.value)} />
      {note && <p id={`${field.name}-note`} className={problem ? 'error' : 'warning'}>{note}</p>}
    </div>
  )
}
