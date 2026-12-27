import { useCallback, useState } from 'react'
import { Alert, Avatar, List, ListItemButton, ListItemText } from '@mui/material'
import { closeThread, createPost, createThread, deleteThread, getThread, listThreads } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import ConfirmAction from './ConfirmAction'
import ResourceStatus from './ResourceStatus'

function authorLabel(item, userId) {
  return item.author_id === userId ? 'Du' : item.author_name ?? 'Unbekannt'
}

function ThreadDetails({ circleId, threadId, userId, isOwner, onChanged, onDeleted }) {
  const load = useCallback(() => getThread(circleId, threadId), [circleId, threadId])
  const thread = useResource(load)

  return (
    <section className="prototype-panel">
      <ResourceStatus resource={thread} />
      {thread.data && <>
        <h4>{thread.data.title}</h4>
        <p>Eröffnet von {authorLabel(thread.data, userId)}</p>
        {thread.data.posts.length === 0 && <p>Es gibt noch keine Beiträge.</p>}
        <ul className="prototype-list discussion-posts">
          {thread.data.posts.map((post) => (
            <li key={post.id}>
              <div className="post-byline">
                <Avatar sx={{ width: 28, height: 28, fontSize: 13, bgcolor: 'primary.main' }} aria-hidden="true">
                  {authorLabel(post, userId).charAt(0)}
                </Avatar>
                <strong>{authorLabel(post, userId)}</strong>
                <time dateTime={post.created_at}>{new Date(post.created_at).toLocaleString('de-DE')}</time>
              </div>
              <p>{post.text}</p>
            </li>
          ))}
        </ul>
        {thread.data.is_closed ? <Alert severity="info">Diese Diskussion ist geschlossen.</Alert> : (
        <ActionForm label="Beitrag schreiben" submitLabel="Beitrag senden" onSubmit={async ({ text }) => {
          await createPost(circleId, threadId, text)
          thread.reload()
        }}>
          <label>Beitrag <textarea name="text" required /></label>
        </ActionForm>
        )}
        {!thread.data.is_closed && thread.data.author_id === userId && (
          <ConfirmAction label="Diskussion schließen" description="Die Beiträge bleiben lesbar. Neue Antworten sind gesperrt."
            onConfirm={async () => { await closeThread(circleId, threadId); thread.reload(); onChanged() }} />
        )}
        {isOwner && (
          <ConfirmAction label="Diskussion löschen" description="Der Thread und seine Beiträge werden gelöscht."
            onConfirm={async () => { await deleteThread(circleId, threadId); onDeleted() }} />
        )}
      </>}
    </section>
  )
}

export default function DiscussionPanel({ circleId, userId, isOwner }) {
  const load = useCallback(() => listThreads(circleId), [circleId])
  const threads = useResource(load)
  const [selected, setSelected] = useState('')

  async function addThread({ title, page }) {
    const thread = await createThread(circleId, { title, page: Number(page) })
    threads.reload()
    setSelected(thread.id)
  }

  return (
    <section className="prototype-panel">
      <h3>Diskussionen</h3>
      <details className="inline-disclosure">
      <summary>Neue Diskussion</summary>
      <ActionForm label="Thread eröffnen" submitLabel="Thread eröffnen" onSubmit={addThread}>
        <label>Thread-Titel <input name="title" required /></label>
        <label>Bereits gelesene Seite deiner Ausgabe <input name="page" type="number" min="1" required /></label>
      </ActionForm>
      </details>
      <ResourceStatus resource={threads} />
      {threads.data?.length === 0 && <p>Für deinen Lesestand sind keine Threads sichtbar.</p>}
      <List className="thread-list" disablePadding>
        {threads.data?.map((thread) => (
          <ListItemButton key={thread.id} selected={selected === thread.id}
            aria-pressed={selected === thread.id} onClick={() => setSelected(thread.id)}>
            <ListItemText primary={thread.title}
              secondary={`${authorLabel(thread, userId)} · Seite ${thread.page} von ${thread.total_pages}${thread.is_closed ? ' · Geschlossen' : ''}`} />
          </ListItemButton>
        ))}
      </List>
      {selected && <ThreadDetails key={selected} circleId={circleId} threadId={selected} userId={userId}
        isOwner={isOwner} onChanged={threads.reload} onDeleted={() => { setSelected(''); threads.reload() }} />}
    </section>
  )
}
