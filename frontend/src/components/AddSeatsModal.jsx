import { useState } from 'react';
import { api } from '../api';
import Modal from './Modal';
import { useToast } from './Toast';

export default function AddSeatsModal({ event, onClose, onDone }) {
  const toast = useToast();
  const [seats, setSeats] = useState(10);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const updated = await api.addSeats(event.id, Number(seats));
      toast(`${event.name} now has ${updated.seats_available} seats available`);
      onDone();
    } catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <Modal title={`Add seats to ${event.name}`} onClose={onClose}>
      <form onSubmit={submit}>
        <p className="mb-4 text-sm text-muted">Currently {event.seats_available} seats available.</p>
        <label className="label" htmlFor="seats">Seats to add</label>
        <input id="seats" type="number" min="1" step="1" required className="field mb-4" value={seats} onChange={(e) => setSeats(e.target.value)} />
        {error && <p role="alert" className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-danger">{error}</p>}
        <div className="flex justify-end gap-2">
          <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={busy}>{busy ? 'Adding…' : 'Add seats'}</button>
        </div>
      </form>
    </Modal>
  );
}
