import { useCallback } from 'react'
import { Chip, LinearProgress } from '@mui/material'
import { getCircle, leaveCircle, removeMember, setCircleVisibility, setReadingPlan } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import ConfirmAction from './ConfirmAction'
import DiscussionPanel from './DiscussionPanel'
import ResourceStatus from './ResourceStatus'

export default function CircleDetails({ id, books, userId, onLeave }) {
  const load = useCallback(() => getCircle(id), [id])
  const resource = useResource(load)
  const circle = resource.data

  if (!circle) return <ResourceStatus resource={resource} />
  const isOwner = circle.owner_id === userId

  return (
    <section className="prototype-panel">
      <header className="detail-heading">
        <h2>{circle.name}</h2>
        <p>{books.find((book) => book.id === circle.book_id)?.title ?? circle.book_id}</p>
        <Chip size="small" label={circle.is_open ? 'Offen' : 'Geschlossen · per Kreis-ID'} />
      </header>
      <h3>Gruppenfortschritt</h3>
      {circle.reading_plan && (
        <p>Seit {circle.reading_plan.start} · {circle.reading_plan.percent_per_week} % pro Woche · Soll {circle.target_percent} %</p>
      )}
      <ul className="member-progress">
        {Object.entries(circle.member_progress).map(([memberId, percent]) => {
          const name = memberId === userId ? 'Du' : circle.member_names?.[memberId] ?? 'Unbekanntes Mitglied'
          return (
            <li key={memberId}>
              <div><strong>{name}</strong><span>{percent} %</span></div>
              <LinearProgress variant="determinate" value={percent} aria-label={`Lesefortschritt von ${name}`} />
              {circle.members_behind.includes(memberId) && <Chip size="small" label="Hinter dem Leseplan" />}
              {isOwner && memberId !== userId && (
                <ConfirmAction label={`${name} entfernen`} description={`${name} verliert die Mitgliedschaft im Lesekreis.`}
                  onConfirm={async () => { await removeMember(id, memberId); resource.reload() }} />
              )}
            </li>
          )
        })}
      </ul>
      {isOwner && <details className="inline-disclosure">
        <summary>Leseplan bearbeiten</summary>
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
      </details>}
      <details className="inline-disclosure">
        <summary>Kreis-ID und Mitgliedschaft</summary>
        <label>Kreis-ID <input readOnly value={circle.id} /></label>
        {isOwner && <ActionForm label="Sichtbarkeit ändern" submitLabel="Sichtbarkeit speichern"
          onSubmit={async ({ is_open }) => {
            await setCircleVisibility(id, is_open === 'true')
            resource.reload()
          }}>
          <label>Sichtbarkeit <select name="is_open" defaultValue={String(circle.is_open)}>
            <option value="true">Offen · in der Suche sichtbar</option>
            <option value="false">Geschlossen · nur per Kreis-ID</option>
          </select></label>
        </ActionForm>}
        <ActionForm label="Lesekreis verlassen" submitLabel="Lesekreis verlassen" onSubmit={async () => {
          await leaveCircle(id)
          onLeave()
        }} />
      </details>
      <DiscussionPanel circleId={id} userId={userId} isOwner={isOwner} />
    </section>
  )
}
