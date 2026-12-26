export default function ResourceStatus({ resource }) {
  if (resource.error) return <p className="error" role="alert">{resource.error}</p>
  if (resource.loading) return <p role="status">Wird geladen …</p>
  return null
}
