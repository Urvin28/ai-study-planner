import { useEffect, useRef, useState } from 'react'
import './App.css'
import Assistant from './Assistant'
import AssignmentList from './components/AssignmentList'
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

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
  const reminders = []
  const overdue = []
  const completed = []
  for (const item of assignments) {
    if (item.is_reminder) reminders.push(item)
    else if (done.has(assignmentKey(item))) completed.push(item)
    else if (item.due_date < today) overdue.push(item)
    else upcoming.push(item)
  }
  upcoming.sort((a,b) => a.due_date.localeCompare(b.due_date) || (studyHours(b) ?? 0) - (studyHours(a) ?? 0))
  overdue.sort((a,b) => b.due_date.localeCompare(a.due_date))
  return { upcoming, overdue, completed, reminders }
}

function manualHours(item) {
  // Profiles from the original assignment editor stored edits in estimated_hours.
  return item.manual_hours ?? (item.planned_hours == null ? item.estimated_hours : null)
}

function studyHours(item) {
  return manualHours(item) ?? item.planned_hours ?? item.estimated_hours
}

function hoursLabel(item) {
  if (item.is_reminder) return 'Reminder only'
  const hours = studyHours(item)
  if (hours == null) return 'Refresh for estimate'
  const total = Math.round(hours * 60)
  const parts = []
  if (total >= 60) parts.push(Math.floor(total / 60) + 'h')
  if (total % 60 || total === 0) parts.push((total % 60) + 'm')
  return 'Est. ' + parts.join(' ')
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
  const [generating, setGenerating] = useState(false)
  const [generatedSchedule, setGeneratedSchedule] = useState([])
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [notice, setNotice] = useState('')
  const [warning, setWarning] = useState(null)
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
  function updateSlots(nextSlots) {
    const plans = Object.values(profile.plans || {})
    const conflicts = plans.some(plan => plan.sessions.some(session =>
      !nextSlots.some(slot => slot.type === 'study' && slot.day === session.day &&
        minutes(slot.start) <= session.start && minutes(slot.end) >= session.end)))
    if (conflicts) {
      setError('This would remove time used by a saved study session. Reset that week first.')
      return
    }
    commit({...profile, slots:nextSlots})
    setModal('')
  }
  function saveSlot(event) {
    event.preventDefault()
    if (!draft.title.trim()) return setError('Enter a name for this block.')
    if (draft.start >= draft.end) return setError('Choose an end time after the start time.')
    if (slots.some(s => s.id !== draft.id && s.day === draft.day && s.start < draft.end && draft.start < s.end))
      return setError('This overlaps another block. Choose an open time.')
    const saved = {...draft, title:draft.title.trim(), id:draft.id || crypto.randomUUID()}
    updateSlots([...slots.filter(s => s.id !== saved.id), saved])
  }
  async function importFeed(event) {
    event.preventDefault()
    setBusy(true); setError('')
    try {
      const res = await fetch(`${API_URL}/api/assignments`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          feed_link:feed.trim(),
          done:[...done],
          cached:Object.fromEntries(assignments
            .filter(item => item.estimate_key && item.estimate_source === 'AI')
            .map(item => [item.estimate_key, item.steps]))
        })
      })
      const data = await res.json()
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Import failed.')
      if (!Array.isArray(data.assignments)) throw new Error('Unexpected assignment response.')
      if (!data.assignments.length && !data.imported_count) throw new Error('No assignments returned. Check the feed link.')
      if (data.assignments.some(item => item.planned_hours == null)) {
        throw new Error('API returned no planned hours. Restart FastAPI with the updated api/main.py and retry.')
      }
      setNotice(data.assignments.length ? 'Canvas updated.' : 'All imported assignments are complete.')
      const previous = new Map(assignments.map(item => [assignmentKey(item), item]))
      const refreshed = data.assignments.map(item => {
        const old = previous.get(assignmentKey(item))
        const hours = old && manualHours(old)
        return hours != null && !item.is_reminder ? {...item, manual_hours:hours} : item
      })
      const active = new Set(refreshed.filter(item => !item.is_reminder).map(assignmentKey))
      commit({...profile, assignments:refreshed, done:[...done], plans:filterPlans(key => active.has(key) && !done.has(key))})
      setFeed(''); setModal('')
    } catch (err) { setError(err instanceof TypeError ? 'Cannot reach the API. Check that the backend is running.' : err.message) }
    finally { setBusy(false) }
  }

  async function generateStudySchedule() {
    setGenerating(true)
    setError('')
    setWarning(null)
    try {
      const res = await fetch(`${API_URL}/api/schedule`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          assignments: assignments,
          availability: slots.filter(s => s.type === 'study')
        })
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Schedule generation failed.')
      setNotice('Study schedule generated successfully!')
      setGeneratedSchedule(data.schedule || []) 
      setWarning(data.warning)   } catch (err) {
      setError(err.message)
    } finally {
      setGenerating(false)
    }
  }
  function updateAssignment(target, changes) {
    const key = assignmentKey(target)
    const nextDone = new Set(done)
    if ('completed' in changes) {
      if (changes.completed) nextDone.add(key)
      else nextDone.delete(key)
    }
    const updated = assignments.map(item => {
      if (assignmentKey(item) !== key) return item
      const next = {...item, completed:nextDone.has(key)}
      if ('estimated_hours' in changes) {
        const value = changes.estimated_hours
        const hours = value == null || String(value).trim() === '' ? null : Number(value)
        if (hours !== null && (!Number.isFinite(hours) || hours < 0)) return next
        next.manual_hours = hours
        if (item.planned_hours == null) next.estimated_hours = hours
      }
      return next
    })
    commit({...profile, assignments:updated, done:[...nextDone], plans:filterPlans(id => !nextDone.has(id))})
  }
  function selectProfile(value) {
    setName(value); setOffset(0); setNotice(''); setError(''); setNewName(''); setFeed('')
  }
  const done = new Set([...(profile.done || []), ...assignments.filter(a => a.completed).map(assignmentKey)])
  const { upcoming, overdue, completed, reminders } = sortAssignments(assignments, done, dateKey(today))
  const due = [...upcoming, ...overdue, ...reminders]
  const needsRefresh = due.some(item => item.planned_hours == null)

  const weekKey = dateKey(monday)
  const plans = profile.plans || {}
  const current = plans[weekKey] || {sessions:[], excluded:[]}
  const byKey = new Map(assignments.map(item => [assignmentKey(item), item]))

  function filterPlans(keep) {
    return Object.fromEntries(Object.entries(plans).map(([key, plan]) =>
      [key, {...plan, sessions:plan.sessions.filter(s => keep(s.key))}]))
  }

  function ask(item = null) {
    setSelected(item)
    open('assistant')
  }

  function planningContext() {
    const booked = new Map()
    for (const [key, plan] of Object.entries(plans)) {
      if (key === weekKey) continue
      for (const s of plan.sessions) {
        booked.set(s.key, (booked.get(s.key) || 0) + s.end - s.start)
      }
    }
    const work = upcoming.map(item => ({
      title:item.title.slice(0,500), course:item.course.slice(0,300), due:item.due_date,
      minutes:Math.max(0, Math.round((studyHours(item) ?? 0)*60)
        - (booked.get(assignmentKey(item)) || 0)),
    }))
    const sessions = current.sessions.map(s => ({
      day:s.day, start:s.start, end:s.end,
      item:upcoming.findIndex(a => assignmentKey(a) === s.key),
    })).filter(s => s.item >= 0)
    const windows = slots.filter(s => s.type === 'study').map(s =>
      ({day:s.day, start:minutes(s.start), end:minutes(s.end)}))
    return {work, sessions, windows, monday:weekKey, today:dateKey(today), excluded:current.excluded}
  }

  function confirmPlan(proposal) {
    const now = new Date()
    const stale = [...proposal.removed, ...proposal.added].some(s => {
      const start = new Date(week[s.day])
      start.setHours(0,s.start,0,0)
      return start <= now
    })
    if (stale) {
      setNotice('A proposed session has already started. Request a fresh preview.')
      setModal('')
      return
    }
    const sessions = proposal.sessions.map(s => ({
      key:assignmentKey(upcoming[s.item]), day:s.day, start:s.start, end:s.end,
    }))
    // Preserve historical sessions for assignments that have since become overdue.
    const old = current.sessions.filter(s => overdue.some(a => assignmentKey(a) === s.key))
    const plan = {sessions:[...old,...sessions], excluded:proposal.excluded}
    setNotice('Study sessions saved for this week.')
    commit({...profile, plans:{...plans, [weekKey]:plan}})
    setModal('')
  }

  function resetPlan() {
    if (!window.confirm('Remove this week’s planned sessions and days off?')) return
    const next = {...plans}
    delete next[weekKey]
    setNotice('Week reset. Your recurring availability is saved.')
    commit({...profile, plans:next})
  }

  function toggleDone(item) {
    const key = assignmentKey(item)
    updateAssignment(item, {completed:!done.has(key)})
  }

  function renderList(items) {
    return <ul>{items.map((item, index) => {
      const key = assignmentKey(item)
      return <li key={key}>
        <small>{item.course}</small>
        <strong>{items === upcoming && `#${index + 1} · `}{item.title}</strong>
        <div title={item.estimate_source}>
          {manualHours(item) != null ? 'Edited · ' : item.estimate_source === 'AI' && 'AI · '}{hoursLabel(item)}
        </div>
        {!item.is_reminder && <>
        {manualHours(item) == null && item.steps?.length > 0 && <details>
          <summary>Study steps</summary>
          <ol>{item.steps.map((step, i) => <li key={i}>{step.task} · {step.minutes} min</li>)}</ol>
        </details>}
        <button onClick={() => ask(item)}>Ask about this</button>

        <label style={{display:'flex', alignItems:'center', marginTop:6}}>
          <input type="checkbox" style={{width:'auto'}} checked={done.has(key)}
            onChange={() => toggleDone(item)} />
          Done in planner
        </label>
        </>}
        <small>{item.is_reminder ? 'Date' : 'Due'} {item.due_date}</small>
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
        <button
          className="primary"
          onClick={generateStudySchedule}
          disabled={generating || assignments.length === 0}
        >
          {generating ? 'Generating...' : 'Generate Study Schedule'}
        </button>
      {notice && <p role="status">{notice}</p>}
      {warning && (
        <div className="warning-message">
          <h3> !! Not enough study time available !!</h3>
          <p>{warning.message}</p>
          <p>Hours required: {warning.required_hours}</p>
          <p>Hours scheduled: {warning.scheduled_hours}</p>
          <p>Hours remaining: {warning.remaining_hours}</p>
          <p>Consider adding more study hours to your availability.</p>
        </div>
      )}
      <div className="layout"><section className="card calendar">
        <header className="toolbar"><h2>{shortDate(monday)} – {shortDate(week[6])}, {week[6].getFullYear()}</h2>
          <div><button aria-label="Previous week" onClick={() => setOffset(offset-1)}>‹</button>
          <button onClick={() => setOffset(0)}>Today</button>
          <button aria-label="Next week" onClick={() => setOffset(offset+1)}>›</button></div></header>
        {plans[weekKey] && <div className="planBar">
          <span>{current.sessions.length} study sessions
            {current.excluded.map(i => ' · ' + days[i] + ' off')}</span>
          <button onClick={resetPlan}>Reset week</button>
        </div>}
        <div className="scroll"><div className="grid">
          <div className="cap"></div>{week.map((d,i) => <div className={'day '+(dateKey(d)===dateKey(today)?'current':'')} key={i}>{days[i]}<strong>{d.getDate()}</strong></div>)}
          <small className="due-label">Due</small>{week.map(d => <div className="deadlines" key={dateKey(d)}>{[...due, ...completed].filter(a => String(a.due_date).slice(0,10)===dateKey(d)).map(a => <small key={assignmentKey(a)} title={a.course} className={done.has(assignmentKey(a)) ? 'done' : ''}>
            {a.title} · {hoursLabel(a)}
          </small>)}</div>)}
          <div>{hours.map(h => <div className="hour" key={h}>{hourLabel(h)}</div>)}</div>
          {days.map((day,i) => <div className="column" key={day}>{hours.map(h => <button className="cell" key={h} aria-label={'Add block '+day+' '+hourLabel(h)} onClick={() => edit(defaultSlot(i,h))}/>)}
            {slots.filter(s => s.day===i).map(s => <button key={s.id} className={'block '+s.type+(s.type==='study' && current.excluded.includes(i) ? ' paused' : '')}
              style={{top:(minutes(s.start)-first*60)/60*52,height:(minutes(s.end)-minutes(s.start))/60*52}}
              title={s.title+' '+s.start+'–'+s.end} onClick={() => edit(s)}><b>{s.title}</b><small>{s.start}–{s.end}</small></button>)}
            {generatedSchedule.filter(item => item.day === i).map((item, index) => (
              <div
                key={index}
                className="block study"
                style={{
                  top: (minutes(item.start) - first * 60) / 60 * 52,
                  height: item.hours * 52
                }}
              >
                <b>{item.title}</b>
                <small>{item.start} · Study session</small>
              </div>
            ))}</div>)}
        </div></div><footer><span>● Study availability</span><span>● Class / busy</span></footer>
      </section><aside className="card"><h2>Assignments</h2>
        <button className="connect" onClick={() => open('canvas')}>
          {assignments.length ? 'Refresh Canvas feed' : 'Connect Canvas'}
        </button>
        {needsRefresh && <p>Refresh Canvas to calculate hours for saved assignments.</p>}
        {assignments.some(a => !a.is_reminder) && <details>
          <summary>Edit assignments</summary>
          <AssignmentList today={dateKey(today)} onChange={updateAssignment}
            assignments={assignments.filter(a => !a.is_reminder).map(a => ({
              ...a, completed:done.has(assignmentKey(a)), estimated_hours:studyHours(a)
            }))} />
        </details>}
        <h3>Upcoming ({upcoming.length})</h3>
        {upcoming.length ? renderList(upcoming) : <p>No upcoming assignments.</p>}
        {overdue.length > 0 && <details>
          <summary>Overdue ({overdue.length})</summary>
          {renderList(overdue)}
        </details>}
        {reminders.length > 0 && <details>
          <summary>Reminders ({reminders.length})</summary>
          {renderList(reminders)}
        </details>}
        {completed.length > 0 && <details>
          <summary>Completed here ({completed.length})</summary>
          {renderList(completed)}
        </details>}
      </aside></div>
      <button className="primary ask" onClick={() => ask()}>✦ Ask AI</button>
    </main>}
    {modal==='assistant' && <Assistant context={planningContext()} selected={selected}
      weekLabel={shortDate(monday)+' – '+shortDate(week[6])}
      close={() => setModal('')} confirm={confirmPlan}/>}
    {modal==='canvas' && <Modal title="Connect Canvas" close={() => { if (!busy) {setModal('');setFeed('')} }}>
      <form onSubmit={importFeed}><label>Canvas calendar feed link<input required type="url" value={feed} disabled={busy} onChange={e => setFeed(e.target.value)} placeholder="https://…" /></label>
      <small>In Canvas, open Calendar → Calendar Feed and copy the link.</small>
      <small>OpenAI estimates study time from assignment titles and descriptions. API charges may apply. If unavailable, the planner uses local estimates.</small>
      {error && <p role="alert">{error}</p>}<button className="primary" disabled={busy}>{busy?'Importing and estimating…':'Import assignments'}</button></form>
    </Modal>}
    {modal==='slot' && <Modal title={draft.id?'Edit weekly block':'Add weekly block'} close={() => setModal('')}>
      <form onSubmit={saveSlot}><label>Block name<input required maxLength="80" value={draft.title} onChange={e => setDraft({...draft,title:e.target.value})} placeholder="e.g. Machine Learning" /></label>
      <label>Type<select value={draft.type} onChange={e => setDraft({...draft,type:e.target.value})}><option value="study">Study availability</option><option value="busy">Class / busy</option></select></label>
      <label>Repeats every<select value={draft.day} onChange={e => setDraft({...draft,day:Number(e.target.value)})}>{days.map((d,i) => <option key={d} value={i}>{d}</option>)}</select></label>
      <div className="times">{['start','end'].map(k => <label key={k}>{k==='start'?'Start':'End'}<input type="time" required value={draft[k]} onChange={e => setDraft({...draft,[k]:e.target.value})}/></label>)}</div>
      {error && <p role="alert">{error}</p>}<button className="primary">Save weekly block</button>
      {draft.id && <button type="button" onClick={() => {updateSlots(slots.filter(s => s.id!==draft.id))}}>Delete block</button>}</form>
    </Modal>}
  </>
}
