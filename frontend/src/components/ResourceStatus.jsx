import { Alert, LinearProgress } from '@mui/material'

export default function ResourceStatus({ resource }) {
  if (resource.error) return <Alert severity="error">{resource.error}</Alert>
  if (resource.loading) return <LinearProgress aria-label="Wird geladen" />
  return null
}
