import { useState } from 'react'

export default function AssignmentList({ assignments, today, onChange }) {
  const [openKey, setOpenKey] = useState('')
  const [showPast, setShowPast] = useState(false)

  const key = a => a.course + '|' + a.title + '|' + a.due_date
  const sorted = [...assignments].sort((a, b) => a.due_date.localeCompare(b.due_date))
  const upcoming = sorted.filter(a => a.due_date >= today)
  const past = sorted.filter(a => a.due_date < today)

  function setHours(a, value) {
    const hours = value === '' ? null : Number(value)
    if (hours === null || hours >= 0) onChange(a, { estimated_hours: hours })
  }

  function item(a) {
    const isOpen = openKey === key(a)
    return (
      <li key={key(a)} className={a.completed ? 'done' : ''}>
        <label className="done-box">
          <input type="checkbox" checked={a.completed}
            onChange={e => onChange(a, { completed: e.target.checked })} />
          <span>
            <small>{a.course}</small>
            <strong>{a.title}</strong>
            <small>Due {a.due_date}</small>
          </span>
        </label>

        <div className="item-tools">
          <label className="hours">
            Hours
            <input type="number" min="0" step="0.5" placeholder="?"
              value={a.estimated_hours ?? ''} onChange={e => setHours(a, e.target.value)} />
          </label>
          {a.description && (
            <button type="button" className="link" onClick={() => setOpenKey(isOpen ? '' : key(a))}>
              {isOpen ? 'Hide details' : 'Details'}
            </button>
          )}
        </div>

        {isOpen && <p className="description">{a.description}</p>}
      </li>
    )
  }

  return (
    <>
      {upcoming.length ? <ul>{upcoming.map(item)}</ul> : <p>Nothing coming up.</p>}

      {past.length > 0 && (
        <>
          <button type="button" className="link past-toggle" onClick={() => setShowPast(!showPast)}>
            {showPast ? 'Hide' : 'Show'} past ({past.length})
          </button>
          {showPast && <ul className="past">{past.map(item)}</ul>}
        </>
      )}
    </>
  )
}