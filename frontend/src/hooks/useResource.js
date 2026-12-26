import { useEffect, useState } from 'react'

export default function useResource(load) {
  const [revision, setRevision] = useState(0)
  const [state, setState] = useState(null)

  useEffect(() => {
    let active = true
    load().then(
      (data) => { if (active) setState({ load, revision, data }) },
      (error) => { if (active) setState({ load, revision, error: error.message }) },
    )
    return () => { active = false }
  }, [load, revision])

  const current = state?.load === load && state.revision === revision ? state : null
  return {
    data: current?.data,
    error: current?.error,
    loading: current === null,
    reload: () => setRevision((value) => value + 1),
  }
}
