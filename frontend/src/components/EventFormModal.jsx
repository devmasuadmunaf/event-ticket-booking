import { useState } from 'react';
import { api } from '../api';
import { CATEGORIES } from '../config';
import { fromInputValue, toInputValue } from '../format';
import Modal from './Modal';
import { useToast } from './Toast';

/** Create (event = null) or edit an event. Seats can only be set on create; use "Add seats" afterwards. */
export default function EventFormModal({ event, onClose, onDone }) {
  const toast = useToast();
  const editing = Boolean(event);
  const [form, setForm] = useState({
    code: event?.code ?? '', name: event?.name ?? '', venue: event?.venue ?? '',
    category: event?.category ?? CATEGORIES[0],
    event_datetime: event ? toInputValue(event.event_datetime) : '',
    price: event?.price ?? '', seats_available: 50,
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError('');
    const body = {
      code: form.code, name: form.name, venue: form.venue, category: form.category,
      event_datetime: fromInputValue(form.event_datetime), price: Number(form.price),
    };
    try {
      if (editing) await api.updateEvent(event.id, body);
      else await api.createEvent({ ...body, seats_available: Number(form.seats_available) });
      toast(editing ? 'Event updated' : 'Event created');
      onDone();
    } catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <Modal title={editing ? 'Edit event' : 'New event'} onClose={onClose}>
      <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
        <div><label className="label" htmlFor="e-code">Event code</label>
          <input id="e-code" required className="field" value={form.code} onChange={set('code')} placeholder="CON-010" /></div>
        <div><label className="label" htmlFor="e-cat">Category</label>
          <select id="e-cat" className="field capitalize" value={form.category} onChange={set('category')}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="e-name">Name</label>
          <input id="e-name" required className="field" value={form.name} onChange={set('name')} /></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="e-venue">Venue</label>
          <input id="e-venue" required className="field" value={form.venue} onChange={set('venue')} /></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="e-dt">Date and time</label>
          <input id="e-dt" type="datetime-local" required className="field" value={form.event_datetime} onChange={set('event_datetime')} /></div>
        <div><label className="label" htmlFor="e-price">Ticket price</label>
          <input id="e-price" type="number" min="0" step="0.01" required className="field" value={form.price} onChange={set('price')} /></div>
        {!editing && (
          <div><label className="label" htmlFor="e-seats">Seats available</label>
            <input id="e-seats" type="number" min="0" step="1" required className="field" value={form.seats_available} onChange={set('seats_available')} /></div>
        )}
        {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-danger sm:col-span-2">{error}</p>}
        <div className="flex justify-end gap-2 sm:col-span-2">
          <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Create event'}</button>
        </div>
      </form>
    </Modal>
  );
}
