import { useEffect, useRef, useState } from 'react'
import './Assistant.css'
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001'

const weekdays = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']

function stamp(minutes) {
  return [Math.floor(minutes/60), minutes%60].map(n => String(n).padStart(2,'0')).join(':')
}

function Changes({label, sessions, work}) {
  if (!sessions.length) return null
  return <section className="changes">
    <b>{label}</b>
    {sessions.map((s,i) => <div key={i}>
      {weekdays[s.day]} {stamp(s.start)}–{stamp(s.end)} · {work[s.item].title}
    </div>)}
  </section>
}

export default function Assistant({context, selected, close, confirm, weekLabel}) {
  const panel = useRef(null)
  const log = useRef(null)
  const [chat, setChat] = useState([])
  const [text, setText] = useState('')
  const [pending, setPending] = useState(false)
  const [preview, setPreview] = useState(null)
  const [error, setError] = useState('')
  const [description, setDescription] = useState((selected?.description || '').slice(0,4000))

  useEffect(() => {
    const dialog = panel.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  useEffect(() => {
    log.current.scrollTop = log.current.scrollHeight
  }, [chat, pending, error])

  async function send(message) {
    if (!message.trim() || pending || preview) return
    setError('')
    setPending(true)
    const current = new Date()
    const request = {
      ...context,
      now:current.getHours()*60 + current.getMinutes(),
      message:message.trim(),
      history:chat.slice(-6),
      assignment:selected ? {title:selected.title.slice(0,500), description} : null,
    }
    try {
      const response = await fetch(`${API_URL}/api/assistant`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify(request),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Check your schedule and try again.')
      setChat([...chat, {role:'user',text:request.message}, {role:'assistant',text:data.reply}])
      setPreview(data.proposal || null)
      setText('')
    } catch (err) {
      setError(err instanceof TypeError ? 'Start FastAPI on port 8001 and try again.' : err.message)
    } finally {
      setPending(false)
    }
  }

  return <dialog className="assistant" ref={panel} onCancel={close} aria-label="Study assistant">
    <header>
      <div><h2>Study assistant</h2><small>{weekLabel}</small></div>
      <button aria-label="Close assistant" onClick={close}>×</button>
    </header>
    {selected && <details className="topic">
      <summary>{selected.title} · Review context</summary>
      <textarea aria-label="Assignment context" value={description} maxLength={4000}
        placeholder="Add the assignment instructions here" disabled={pending}
        onChange={e => setDescription(e.target.value)} />
    </details>}
    <div className="conversation" ref={log} role="log">
      {!chat.length && <p>{selected ? 'What part of this assignment are you stuck on?' :
        'Ask about your workload or plan this week using your study availability. For tutoring, choose Ask about this on an assignment.'}</p>}
      {chat.map((m,i) => <div className={m.role} key={i}>{m.text}</div>)}
      {pending && <p>Working on your request…</p>}
      {error && <p role="alert">{error}</p>}
      {preview && <div className="preview">
        <Changes label="Remove" sessions={preview.removed} work={context.work}/>
        <Changes label="Schedule" sessions={preview.added} work={context.work}/>
        <small>Only this week changes. Sessions end before the due date because Canvas times are unavailable.</small>
      </div>}
    </div>
    {preview ? <div className="choices">
      <button onClick={() => {
        setPreview(null)
        setChat([...chat,{role:'assistant',text:'Preview canceled. Your calendar is unchanged.'}])
      }}>Cancel</button>
      <button className="primary" onClick={() => confirm(preview)}>Confirm changes</button>
    </div> : <>
      <div className="choices">
        {(selected ? ['Plan this week','Clear Sunday'] : ['Priorities','Plan this week','Clear Sunday']).map(command =>
          <button disabled={pending} key={command} onClick={() => send(command)}>{command}</button>)}
      </div>
      <form onSubmit={e => {e.preventDefault(); send(text)}}>
        <textarea aria-label="Message" rows={3} value={text} maxLength={2000} disabled={pending}
          onChange={e => setText(e.target.value)} placeholder="Ask a question or request a change…"/>
        <small>Shortcuts run locally. Other chats may share recent messages, study times, course and assignment details with OpenAI. Charges may apply.</small>
        <button className="primary" disabled={pending || !text.trim()}>Send</button>
      </form>
    </>}
  </dialog>
}
