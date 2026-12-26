import { useState } from 'react'

export default function ActionForm({ label, submitLabel, onSubmit, children }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form))
    setError('')
    setBusy(true)
    try {
      await onSubmit(data)
      form.reset()
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="prototype-form" aria-label={label} onSubmit={submit}>
      <fieldset disabled={busy}>
        {children}
        <button type="submit">{busy ? 'Bitte warten …' : submitLabel}</button>
      </fieldset>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  )
}
