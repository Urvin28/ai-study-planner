import { useEffect, useRef, useState } from 'react'
import './App.css'

const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const empty = { slots: [], assignments: [] }
const storeKey = 'study-planner.profiles.v1'
const dateKey = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-')
const minutes = time => Number(time.slice(0,2))*60 + Number(time.slice(3))
const hourLabel = h => (h % 12 || 12) + (h < 12 ? ' AM' : ' PM')
function shift(date, n) {
  const next = new Date(date)
  next.setDate(next.getDate() + n)
  return next
}
function assignmentKey(item) {
  return JSON.stringify([item.course.trim(), item.title.trim(), item.due_date])
}

function sortAssignments(assignments, done, today) {
  const upcoming = []
  const overdue = []
  const completed = []
  for (const item of assignments) {
    if (item.completed) continue
    if (done.has(assignmentKey(item))) completed.push(item)
    else if (item.due_date < today) overdue.push(item)
    else upcoming.push(item)
  }
  upcoming.sort((a,b) => a.due_date.localeCompare(b.due_date))
  overdue.sort((a,b) => b.due_date.localeCompare(a.due_date))
  return { upcoming, overdue, completed }
}

function hoursLabel(item) {
  const hours = item.planned_hours ?? item.estimated_hours
  return hours == null ? 'Refresh for estimate' : `Est. ${hours} h`
}

function defaultSlot(day = 0, hour = 9) {
  const clock = h => String(h).padStart(2,'0') + ':00'
  return { title: '', type: 'study', day, start: clock(hour), end: hour === 23 ? '23:59' : clock(hour+1) }
}
function Modal({ title, close, children }) {
  const ref = useRef(null)
  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return <dialog ref={ref} onCancel={event => { event.preventDefault(); close() }} aria-labelledby="dialog-title">
    <header><h2 id="dialog-title">{title}</h2><button onClick={close} aria-label="Close">×</button></header>
    {children}
  </dialog>
}
export default function App() {
  const [profiles, setProfiles] = useState(() => {
    try { return JSON.parse(localStorage.getItem(storeKey)) || {} } catch { return {} }
  })
  const [name, setName] = useState('')
  const [newName, setNewName] = useState('')
  const [offset, setOffset] = useState(0)
  const [modal, setModal] = useState('')
  const [draft, setDraft] = useState(defaultSlot)
  const [feed, setFeed] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const profile = profiles[name] || empty
  const { slots, assignments } = profile
  const today = new Date()
  const monday = shift(today, -((today.getDay()+6)%7) + offset*7)
  const week = days.map((_, i) => shift(monday,i))
  const shortDate = d => d.toLocaleDateString(undefined,{month:'short',day:'numeric'})
  const first = Math.min(8, ...slots.map(s => Math.floor(minutes(s.start)/60)))
  const last = Math.max(20, ...slots.map(s => Math.ceil(minutes(s.end)/60)))
  const hours = Array.from({length:last-first}, (_,i) => first+i)
  function commit(updated) {
    const next = {...profiles, [name]:updated}
    setProfiles(next)
    try { localStorage.setItem(storeKey, JSON.stringify(next)) }
    catch { setNotice('Browser storage is unavailable. Changes last for this session.') }
  }
  function open(type) { setError(''); setModal(type) }
  function edit(slot) { setDraft({...slot}); open('slot') }
  function saveSlot(event) {
    event.preventDefault()
    if (!draft.title.trim()) return setError('Enter a name for this block.')
    if (draft.start >= draft.end) return setError('Choose an end time after the start time.')
    if (slots.some(s => s.id !== draft.id && s.day === draft.day && s.start < draft.end && draft.start < s.end))
      return setError('This overlaps another block. Choose an open time.')
    const saved = {...draft, title:draft.title.trim(), id:draft.id || crypto.randomUUID()}
    commit({...profile, slots:[...slots.filter(s => s.id !== saved.id), saved]})
    setModal('')
  }
  async function importFeed(event) {
    event.preventDefault()
    setBusy(true); setError('')
    try {
      const res = await fetch('http://localhost:8000/api/assignments', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({feed_link:feed.trim()})
      })
      const data = await res.json()
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Import failed.')
      if (!Array.isArray(data.assignments)) throw new Error('Unexpected assignment response.')
      if (!data.assignments.length && !data.imported_count) throw new Error('No assignments returned. Check the feed link.')
      if (data.assignments.some(item => item.planned_hours == null)) {
        throw new Error('API returned no planned hours. Restart FastAPI with the updated api/main.py and retry.')
      }
      setNotice(data.assignments.length ? 'Canvas updated.' : 'All imported assignments are complete.')
      commit({...profile, assignments:data.assignments})
      setFeed(''); setModal('')
    } catch (err) { setError(err instanceof TypeError ? 'Cannot reach the API. Check that the backend is running.' : err.message) }
    finally { setBusy(false) }
  }
  function selectProfile(value) {
    setName(value); setOffset(0); setNotice(''); setError(''); setNewName(''); setFeed('')
  }
  const done = new Set(profile.done || [])
  const { upcoming, overdue, completed } = sortAssignments(assignments, done, dateKey(today))
  const due = [...upcoming, ...overdue]
  const needsRefresh = due.some(item => item.planned_hours == null)

  function toggleDone(item) {
    const key = assignmentKey(item)
    const next = new Set(done)
    if (next.has(key)) next.delete(key)
    else next.add(key)
    commit({...profile, done: [...next]})
  }

  function renderList(items) {
    return <ul>{items.map((item, index) => {
      const key = assignmentKey(item)
      return <li key={key}>
        <small>{item.course}</small>
        <strong>{items === upcoming && `#${index + 1} · `}{item.title}</strong>
        <div title={item.estimate_source}>{hoursLabel(item)}</div>
        <small>Due {item.due_date}</small>
        <label style={{display:'flex', alignItems:'center', marginTop:6}}>
          <input type="checkbox" style={{width:'auto'}} checked={done.has(key)}
            onChange={() => toggleDone(item)} />
          Done in planner
        </label>
      </li>
    })}</ul>
  }
  return <>
    <nav><div className="brand"><b className="mark">▦</b> Study Planner</div>
      {name && <button onClick={() => selectProfile('')}>{name} · Switch profile</button>}</nav>
    {!name ? <main className="welcome">
      <div className="mark large">▦</div><h1>Open your planner</h1>
      <p>Choose a local profile for your assignments and weekly schedule.</p>
      {Object.keys(profiles).map(n => <button className="profile" key={n} onClick={() => selectProfile(n)}>{n} <span>→</span></button>)}
      <form onSubmit={e => {
        e.preventDefault()
        const n = newName.trim()
        if (!n || n in profiles) return setError('Use a different profile name.')
        const next = {...profiles,[n]:empty}
        setProfiles(next)
        selectProfile(n)
        try { localStorage.setItem(storeKey, JSON.stringify(next)) } catch { setNotice('Profile available for this session only.') }
        open('canvas')
      }}>
        <label>New profile name<input required maxLength="48" value={newName} onChange={e => setNewName(e.target.value)} /></label>
        <button className="primary">Create profile</button>{error && <p role="alert">{error}</p>}
      </form><small>Profiles are saved in this browser. Anyone using it can open them.</small>
    </main> : <main>
      <header className="heading"><div><h1>Weekly planner</h1><p>{name}’s classes, study time, and deadlines</p></div>
        <button className="primary" onClick={() => edit(defaultSlot())}>+ Add time block</button></header>
      {notice && <p role="status">{notice}</p>}
      <div className="layout"><section className="card calendar">
        <header className="toolbar"><h2>{shortDate(monday)} – {shortDate(week[6])}, {week[6].getFullYear()}</h2>
          <div><button aria-label="Previous week" onClick={() => setOffset(offset-1)}>‹</button>
          <button onClick={() => setOffset(0)}>Today</button>
          <button aria-label="Next week" onClick={() => setOffset(offset+1)}>›</button></div></header>
        <div className="scroll"><div className="grid">
          <div className="cap"></div>{week.map((d,i) => <div className={'day '+(dateKey(d)===dateKey(today)?'current':'')} key={i}>{days[i]}<strong>{d.getDate()}</strong></div>)}
          <small className="due-label">Due</small>{week.map(d => <div className="deadlines" key={dateKey(d)}>{due.filter(a => String(a.due_date).slice(0,10)===dateKey(d)).map((a,i) => <small key={i}>
            {a.title} · {hoursLabel(a)}
          </small>)}</div>)}
          <div>{hours.map(h => <div className="hour" key={h}>{hourLabel(h)}</div>)}</div>
          {days.map((day,i) => <div className="column" key={day}>{hours.map(h => <button className="cell" key={h} aria-label={'Add block '+day+' '+hourLabel(h)} onClick={() => edit(defaultSlot(i,h))}/>)}
            {slots.filter(s => s.day===i).map(s => <button key={s.id} className={'block '+s.type}
              style={{top:(minutes(s.start)-first*60)/60*52,height:(minutes(s.end)-minutes(s.start))/60*52}}
              title={s.title+' '+s.start+'–'+s.end} onClick={() => edit(s)}><b>{s.title}</b><small>{s.start}–{s.end}</small></button>)}</div>)}
        </div></div><footer><span>● Study availability</span><span>● Class / busy</span></footer>
      </section><aside className="card"><h2>Assignments</h2>
        <button className="connect" onClick={() => open('canvas')}>
          {assignments.length ? 'Refresh Canvas feed' : 'Connect Canvas'}
        </button>
        {needsRefresh && <p>Refresh Canvas to calculate hours for saved assignments.</p>}
        <h3>Upcoming ({upcoming.length})</h3>
        {upcoming.length ? renderList(upcoming) : <p>No upcoming assignments.</p>}
        {overdue.length > 0 && <details>
          <summary>Overdue ({overdue.length})</summary>
          {renderList(overdue)}
        </details>}
        {completed.length > 0 && <details>
          <summary>Completed here ({completed.length})</summary>
          {renderList(completed)}
        </details>}
      </aside></div>
    </main>}
    {modal==='canvas' && <Modal title="Connect Canvas" close={() => { if (!busy) {setModal('');setFeed('')} }}>
      <form onSubmit={importFeed}><label>Canvas calendar feed link<input required type="url" value={feed} disabled={busy} onChange={e => setFeed(e.target.value)} placeholder="https://…" /></label>
      <small>In Canvas, open Calendar → Calendar Feed and copy the link.</small>
      {error && <p role="alert">{error}</p>}<button className="primary" disabled={busy}>{busy?'Importing…':'Import assignments'}</button></form>
    </Modal>}
    {modal==='slot' && <Modal title={draft.id?'Edit weekly block':'Add weekly block'} close={() => setModal('')}>
      <form onSubmit={saveSlot}><label>Block name<input required maxLength="80" value={draft.title} onChange={e => setDraft({...draft,title:e.target.value})} placeholder="e.g. Machine Learning" /></label>
      <label>Type<select value={draft.type} onChange={e => setDraft({...draft,type:e.target.value})}><option value="study">Study availability</option><option value="busy">Class / busy</option></select></label>
      <label>Repeats every<select value={draft.day} onChange={e => setDraft({...draft,day:Number(e.target.value)})}>{days.map((d,i) => <option key={d} value={i}>{d}</option>)}</select></label>
      <div className="times">{['start','end'].map(k => <label key={k}>{k==='start'?'Start':'End'}<input type="time" required value={draft[k]} onChange={e => setDraft({...draft,[k]:e.target.value})}/></label>)}</div>
      {error && <p role="alert">{error}</p>}<button className="primary">Save weekly block</button>
      {draft.id && <button type="button" onClick={() => {commit({...profile,slots:slots.filter(s => s.id!==draft.id)});setModal('')}}>Delete block</button>}</form>
    </Modal>}
  </>
}
