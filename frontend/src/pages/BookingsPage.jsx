import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import ConfirmDialog from '../components/ConfirmDialog';
import { useToast } from '../components/Toast';
import { formatDateTime, formatMoney } from '../format';

export default function BookingsPage() {
  const toast = useToast();
  const [bookings, setBookings] = useState(null);
  const [error, setError] = useState('');
  const [target, setTarget] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try { setBookings(await api.myBookings()); setError(''); }
    catch (e) { setError(e.message); setBookings([]); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function cancel() {
    setBusy(true);
    try {
      await api.cancelBooking(target.id);
      toast('Booking cancelled. Your tickets were released.');
      setTarget(null);
      await load();
    } catch (e) { toast(e.message, 'error'); setTarget(null); await load(); }
    finally { setBusy(false); }
  }

  return (
    <>
      <h1 className="mb-6 font-display text-3xl font-extrabold sm:text-4xl">My bookings</h1>
      {error && <p role="alert" className="mb-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-danger">{error}</p>}
      {bookings === null && <p className="py-12 text-center text-muted">Loading your bookings…</p>}
      {bookings?.length === 0 && !error && (
        <div className="rounded-2xl border border-dashed border-line py-12 text-center">
          <p className="font-display text-xl font-extrabold">No bookings yet</p>
          <p className="mt-1 text-sm text-muted">When you book tickets they will show up here.</p>
          <Link to="/" className="btn-primary mt-4">Browse events</Link>
        </div>
      )}

      <ul className="space-y-4">
        {bookings?.map((b) => (
          <li key={b.id} className="flex flex-col gap-4 rounded-2xl border border-line bg-white p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-display text-lg font-extrabold">{b.event_name}</h2>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${b.status === 'confirmed' ? 'bg-green-100 text-ok' : 'bg-red-100 text-danger'}`}>
                  {b.status === 'confirmed' ? 'Confirmed' : 'Cancelled'}
                </span>
              </div>
              <p className="mt-1 text-sm text-muted">{b.event_venue} · {formatDateTime(b.event_datetime)}</p>
              <p className="mt-2 text-sm">
                {b.tickets} ticket{b.tickets > 1 ? 's' : ''} × {formatMoney(b.price_per_ticket)} = <strong>{formatMoney(b.total_price)}</strong>
              </p>
              <p className="mt-1 text-xs text-muted">Booked {formatDateTime(b.booked_at)}</p>
            </div>
            {b.can_cancel && <button className="btn-ghost text-danger" onClick={() => setTarget(b)}>Cancel booking</button>}
          </li>
        ))}
      </ul>

      {target && (
        <ConfirmDialog title="Cancel this booking?" confirmLabel="Cancel booking" busy={busy} onConfirm={cancel} onClose={() => setTarget(null)}
          message={`${target.tickets} ticket${target.tickets > 1 ? 's' : ''} for “${target.event_name}” will be released. This can’t be undone.`} />
      )}
    </>
  );
}
