import { useState } from 'react'
import { describeDriver, percent, splitCitations, tidy } from './readings.js'

export function Verdict({ answer, checking }) {
  const prediction = answer?.result?.prediction
  if (checking) {
    return <div className="verdict idle"><h2>Checking...</h2><p>Running the model and searching the manuals.</p></div>
  }
  if (answer?.problem) {
    return <div className="verdict idle problem"><h2>No result</h2><p>{answer.problem}</p></div>
  }
  if (!prediction) {
    return <div className="verdict idle"><h2>Not checked yet</h2><p>Set the readings, then select Diagnose.</p></div>
  }
  const { probability, threshold, failure_expected: failing, tool_due: toolDue, tool_limit: toolLimit } = prediction
  const state = answer.outdated ? 'outdated' : failing ? 'failing' : toolDue ? 'worn' : 'healthy'
  return (
    <div className={`verdict ${state}`}>
      <h2>{failing ? 'Failure expected' : toolDue ? 'Replace the tool soon' : 'No failure expected'}</h2>
      {toolDue && (
        <p className="tool">
          {failing ? 'The tool is also due for replacement: it' : 'No failure is expected yet, but the tool'} has {toolLimit} minutes of wear or more.
        </p>
      )}
      <p className={probability < 0.001 || probability > 0.999 ? 'chance words' : 'chance'}><strong>{percent(probability)}</strong> estimated chance of failure</p>
      <div className="scale" aria-hidden="true">
        <div style={{ width: `${probability * 100}%` }} />
        <i style={{ left: `${threshold * 100}%` }} />
      </div>
      <p className="alarm">Alarm level: {percent(threshold)}</p>
      {answer.outdated
        ? <p className="note">The readings have changed. Select Diagnose to update this result.</p>
        : !failing && <p className="note">The model misses some failures. Follow your normal checks.</p>}
    </div>
  )
}

export function Causes({ result }) {
  const { prediction, sources, report, written_by: writtenBy, report_problem: reportProblem } = result
  const largest = Math.max(...prediction.drivers.map((d) => d.impact))
  const general = sources.filter((s) => !s.causes.length)
  return (
    <section className="causes" aria-labelledby="causes-title">
      {writtenBy === 'llm' && (
        <div className="report">
          <h2>Report</h2>
          <p className="hint">An AI model picked these checks from the passages below. Read the passages before acting.</p>
          <p>
            {splitCitations(report, sources.length).map((part, i) =>
              typeof part === 'number' ? <a key={i} href={`#source-${part}`}>[{part}]</a> : part)}
          </p>
        </div>
      )}
      {reportProblem && (
        <p className="missing">{reportProblem} The prediction and the manual passages below are not affected.</p>
      )}
      <h2 id="causes-title">What raised the risk, and what the manuals say</h2>
      <p className="hint">
        Strongest effect first. These readings influenced the prediction; they are not proven causes. Passages are
        found by automatic search, so some may not fit.
      </p>
      {prediction.drivers.map((driver) => {
        const { label, reading } = describeDriver(driver)
        const source = sources.find((s) => s.causes.includes(driver.feature))
        const shared = source && source.causes[0] !== driver.feature
        return (
          <article key={driver.feature}>
            <div className="cause">
              <h3>{label}</h3>
              <p>{reading}</p>
              <div className="effect" aria-hidden="true"><div style={{ width: `${(driver.impact / largest) * 100}%` }} /></div>
            </div>
            <div>
              {source && !shared && <Passage source={source} />}
              {shared && (
                <p className="hint">
                  Same passage as for {describeDriver({ feature: source.causes[0], value: 0 }).label.toLowerCase()}:{' '}
                  <a href={`#source-${source.id}`}>[{source.id}]</a>
                </p>
              )}
              {!source && (
                <p className="hint">
                  {driver.feature === 'type' ? 'The manuals do not cover product grades.' : 'No passage was found for this reading.'}
                </p>
              )}
            </div>
          </article>
        )
      })}
      {general.length > 0 && (
        <article>
          <div className="cause"><h3>General care</h3></div>
          <div>{general.map((s) => <Passage key={s.id} source={s} />)}</div>
        </article>
      )}
    </section>
  )
}

function Passage({ source }) {
  const [open, setOpen] = useState(false)
  const name = `${source.title}, ${source.section}`
  return (
    <div className="passage" id={`source-${source.id}`} tabIndex={-1}>
      <p>{open ? tidy(source.text) : source.excerpt}</p>
      <footer>
        <span>[{source.id}]</span>
        {source.url ? <a href={source.url} target="_blank" rel="noreferrer">{name}</a> : <span>{name}</span>}
        <button type="button" aria-expanded={open} aria-label={`${open ? 'Show less' : 'Show more'} of source ${source.id}`}
          onClick={() => setOpen(!open)}>{open ? 'Show less' : 'Show more'}</button>
      </footer>
    </div>
  )
}

export function Trust({ scores }) {
  if (!scores) return null
  const whole = (n) => `${Math.round(n * 100)}%`
  return (
    <section className="trust" aria-labelledby="trust-title">
      <h2 id="trust-title">How far to trust this</h2>
      <dl>
        <div><dt>{whole(scores.recall)}</dt><dd>of failures were caught on test data the model had never seen</dd></div>
        <div><dt>{whole(scores.precision)}</dt><dd>of its alarms were real failures</dd></div>
        <div>
          <dt>Synthetic</dt>
          <dd>{scores.dataset === 'demo' ? 'made-up demo data, for testing only' : 'training data (AI4I 2020), so results on real machines are unknown'}</dd>
        </div>
      </dl>
    </section>
  )
}
