import { useEffect, useRef, useState } from 'react'
import { diagnose, health } from './api.js'
import Machine from './Machine.jsx'
import { check, FIELDS, partsAtFault, TYPICAL } from './readings.js'
import Readings from './Readings.jsx'
import { Causes, Trust, Verdict } from './Result.jsx'

export default function App() {
  const [readings, setReadings] = useState(TYPICAL)
  const [touched, setTouched] = useState({})
  const [rejected, setRejected] = useState({})
  const [answer, setAnswer] = useState(null)
  const [checking, setChecking] = useState(false)
  const [service, setService] = useState()
  const answerArea = useRef(null)
  const shown = answer?.result ?? answer?.problem
  const current = answer && !answer.outdated && !checking ? answer.result : undefined

  useEffect(() => { health().then(setService) }, [])

  // On a phone the answer is below the form, so bring it into view when it arrives.
  useEffect(() => {
    if (shown && answerArea.current.getBoundingClientRect().top > window.innerHeight / 2) {
      answerArea.current.scrollIntoView()
    }
  }, [shown])

  function change(name, value) {
    setReadings({ ...readings, [name]: value })
    setRejected({ ...rejected, [name]: undefined })
    if (answer) setAnswer({ ...answer, outdated: true })
  }

  function load(example) {
    setReadings(example)
    setTouched({})
    setRejected({})
    setAnswer(null)
  }

  async function submit(event) {
    event.preventDefault()
    setTouched(Object.fromEntries(FIELDS.map((f) => [f.name, true])))
    const wrong = FIELDS.find((f) => check(f, readings[f.name]).error)
    if (wrong) {
      document.getElementById(wrong.name).focus()
      return
    }
    setChecking(true)
    const reply = await diagnose(readings)
    setChecking(false)
    setRejected(reply.fields ?? {})
    setAnswer(reply.fields ? null : reply)
  }

  return (
    <>
      <header>
        <h1>Predictive Maintenance Copilot</h1>
        <p>Demo on synthetic data. Not for real machines.</p>
        {service !== undefined && (
          <p className={service?.model_ready ? 'service' : 'service down'}>
            {service === null ? 'Service offline' : service.model_ready ? 'Model ready' : 'No model yet'}
          </p>
        )}
      </header>
      <main>
        <Readings readings={readings} touched={touched} rejected={rejected} checking={checking} onChange={change}
          onBlur={(name) => setTouched({ ...touched, [name]: true })} onLoad={load} onSubmit={submit} />
        <div className="outcome" ref={answerArea}>
          <div className="stage">
            <Machine readings={readings} faults={partsAtFault(current?.prediction)} worn={Boolean(current?.prediction?.tool_due)} running={checking} />
            <div role="status"><Verdict answer={answer} checking={checking} /></div>
          </div>
          {!checking && answer?.result?.prediction.failure_expected && <Causes result={answer.result} />}
          <Trust scores={service?.test_scores} />
        </div>
      </main>
    </>
  )
}
