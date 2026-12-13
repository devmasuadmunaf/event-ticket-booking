import { useState } from 'react';
import { api } from '../api';
import { formatDateTime, formatMoney } from '../format';
import Modal from './Modal';
import { useToast } from './Toast';

export default function BookModal({ event, onClose, onBooked }) {
  const toast = useToast();
  const [tickets, setTickets] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const max = event.seats_available;
  const clamp = (n) => Math.min(max, Math.max(1, n));

  async function submit() {
    setBusy(true); setError('');
    try {
      const booking = await api.book(event.id, tickets);
      toast(`Booked ${booking.tickets} ticket${booking.tickets > 1 ? 's' : ''} for ${event.name}`);
      onBooked();
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <Modal title={`Book ${event.name}`} onClose={onClose}>
      <p className="text-sm text-muted">{event.venue} · {formatDateTime(event.event_datetime)}</p>

      <div className="my-6 flex items-center justify-center gap-4">
        <button className="btn-ghost h-11 w-11 text-xl" aria-label="Fewer tickets" onClick={() => setTickets(clamp(tickets - 1))} disabled={tickets <= 1}>−</button>
        <div className="text-center">
          <input aria-label="Number of tickets" type="number" min="1" max={max} value={tickets}
            onChange={(e) => setTickets(e.target.value === '' ? '' : clamp(parseInt(e.target.value, 10) || 1))}
            className="field w-20 text-center font-display text-2xl font-extrabold" />
          <p className="mt-1 text-xs text-muted">{max} available</p>
        </div>
        <button className="btn-ghost h-11 w-11 text-xl" aria-label="More tickets" onClick={() => setTickets(clamp((tickets || 0) + 1))} disabled={tickets >= max}>+</button>
      </div>

      <div className="mb-4 flex items-baseline justify-between rounded-lg bg-paper px-4 py-3">
        <span className="text-sm text-muted">{tickets || 0} × {formatMoney(event.price)}</span>
        <span className="font-display text-2xl font-extrabold">{formatMoney((tickets || 0) * event.price)}</span>
      </div>

      {error && <p role="alert" className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-danger">{error}</p>}
      <div className="flex justify-end gap-2">
        <button className="btn-ghost" onClick={onClose}>Not now</button>
        <button className="btn-primary" onClick={submit} disabled={busy || !tickets}>{busy ? 'Booking…' : 'Confirm booking'}</button>
      </div>
    </Modal>
  );
}
