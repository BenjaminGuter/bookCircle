import { useCallback } from 'react'
import { getCircle, leaveCircle, setReadingPlan } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import DiscussionPanel from './DiscussionPanel'
import ResourceStatus from './ResourceStatus'

export default function CircleDetails({ id, books, userId, onLeave }) {
  const load = useCallback(() => getCircle(id), [id])
  const resource = useResource(load)
  const circle = resource.data

  if (!circle) return <ResourceStatus resource={resource} />

  return (
    <section className="prototype-panel">
      <h3>{circle.name}</h3>
      <p>{books.find((book) => book.id === circle.book_id)?.title ?? circle.book_id}</p>
      <label>Kreis-ID <input readOnly value={circle.id} /></label>
      <h4>Gruppenfortschritt</h4>
      {circle.reading_plan && (
        <p>Seit {circle.reading_plan.start} · {circle.reading_plan.percent_per_week} % pro Woche · Soll {circle.target_percent} %</p>
      )}
      <ul>
        {Object.entries(circle.member_progress).map(([memberId, percent]) => (
          <li key={memberId}>
            {memberId === userId ? 'Du' : circle.member_names?.[memberId] ?? 'Unbekanntes Mitglied'}: {percent} %
            {circle.members_behind.includes(memberId) ? ' · hinter dem Leseplan' : ''}
          </li>
        ))}
      </ul>
      {circle.owner_id === userId && (
        <ActionForm label="Leseplan setzen" submitLabel="Leseplan speichern" onSubmit={async (data) => {
          await setReadingPlan(id, { start: data.start, percent_per_week: Number(data.percent_per_week) })
          resource.reload()
        }}>
          <label>Startdatum <input name="start" type="date" defaultValue={circle.reading_plan?.start} required /></label>
          <label>Prozent pro Woche
            <input name="percent_per_week" type="number" min="1" max="100"
              defaultValue={circle.reading_plan?.percent_per_week} required />
          </label>
        </ActionForm>
      )}
      <ActionForm label="Lesekreis verlassen" submitLabel="Lesekreis verlassen" onSubmit={async () => {
        await leaveCircle(id)
        onLeave()
      }} />
      <DiscussionPanel circleId={id} userId={userId} />
    </section>
  )
}
