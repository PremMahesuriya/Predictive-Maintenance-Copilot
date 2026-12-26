export async function diagnose(readings) {
  const body = { type: readings.type }
  for (const [name, text] of Object.entries(readings)) if (name !== 'type') body[name] = Number(text)
  let response
  try {
    response = await fetch('/diagnose', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    return { problem: "Can't reach the service. Check that it is running, then try again." }
  }
  const data = await response.json().catch(() => null)
  if (response.ok && data?.prediction) return { result: data }
  if (response.status === 422 && Array.isArray(data?.detail)) {
    return { fields: Object.fromEntries(data.detail.map((d) => [d.loc.at(-1), d.msg])) }
  }
  if (response.status === 503) {
    return {
      problem: data?.detail?.includes('manuals')
        ? "A failure is expected, but there are no manuals to search. See docs/manuals.md."
        : "The model isn't ready yet. Run: python -m copilot.tune",
    }
  }
  if (response.status === 502 && data) return { problem: "The report couldn't be written. Try again." }
  // Vite's development proxy answers 500 or 502 without JSON when FastAPI is not running.
  if (!data) return { problem: "Can't reach the service. Check that it is running, then try again." }
  return { problem: 'Something went wrong. Try again.' }
}

export async function health() {
  try {
    const response = await fetch('/health')
    return response.ok ? await response.json() : null
  } catch {
    return null
  }
}
