import { useCallback, useState } from 'react'
import { createPost, createThread, getThread, listThreads } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import ResourceStatus from './ResourceStatus'

function authorLabel(item, userId) {
  return item.author_id === userId ? 'Du' : item.author_name ?? 'Unbekannt'
}

function ThreadDetails({ circleId, threadId, userId }) {
  const load = useCallback(() => getThread(circleId, threadId), [circleId, threadId])
  const thread = useResource(load)

  return (
    <section className="prototype-panel">
      <ResourceStatus resource={thread} />
      {thread.data && <>
        <h4>{thread.data.title}</h4>
        <p>Eröffnet von {authorLabel(thread.data, userId)}</p>
        {thread.data.posts.length === 0 && <p>Es gibt noch keine Beiträge.</p>}
        <ul className="prototype-list">
          {thread.data.posts.map((post) => (
            <li key={post.id}>
              <small>{authorLabel(post, userId)} · {
                new Date(post.created_at).toLocaleString('de-DE')
              }</small>
              <p>{post.text}</p>
            </li>
          ))}
        </ul>
        <ActionForm label="Beitrag schreiben" submitLabel="Beitrag senden" onSubmit={async ({ text }) => {
          await createPost(circleId, threadId, text)
          thread.reload()
        }}>
          <label>Beitrag <textarea name="text" required /></label>
        </ActionForm>
      </>}
    </section>
  )
}

export default function DiscussionPanel({ circleId, userId }) {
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
      <ActionForm label="Thread eröffnen" submitLabel="Thread eröffnen" onSubmit={addThread}>
        <label>Thread-Titel <input name="title" required /></label>
        <label>Bereits gelesene Seite deiner Ausgabe <input name="page" type="number" min="1" required /></label>
      </ActionForm>
      <ResourceStatus resource={threads} />
      {threads.data?.length === 0 && <p>Für deinen Lesestand sind keine Threads sichtbar.</p>}
      <ul className="prototype-list">
        {threads.data?.map((thread) => (
          <li key={thread.id}>
            <button type="button" aria-pressed={selected === thread.id} onClick={() => setSelected(thread.id)}>
              {thread.title} · {authorLabel(thread, userId)} · Seite {thread.page} von {thread.total_pages}
            </button>
          </li>
        ))}
      </ul>
      {selected && <ThreadDetails key={selected} circleId={circleId} threadId={selected} userId={userId} />}
    </section>
  )
}
