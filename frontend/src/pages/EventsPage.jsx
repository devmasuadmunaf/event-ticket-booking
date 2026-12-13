import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { useAuth } from '../AuthContext';
import AddSeatsModal from '../components/AddSeatsModal';
import BookModal from '../components/BookModal';
import ConfirmDialog from '../components/ConfirmDialog';
import EventCard from '../components/EventCard';
import EventFilters, { EMPTY_FILTERS } from '../components/EventFilters';
import EventFormModal from '../components/EventFormModal';
import { useToast } from '../components/Toast';

export default function EventsPage() {
  const { isAdmin } = useAuth();
  const toast = useToast();
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [events, setEvents] = useState(null); // null = loading
  const [error, setError] = useState('');
  const [modal, setModal] = useState(null); // { type: 'book'|'form'|'seats'|'delete', event? }
  const [busy, setBusy] = useState(false);
  const latest = useRef(0);

  const load = useCallback(async (f) => {
    const request = ++latest.current; // ignore out-of-order responses
    const hasFilter = Object.values(f).some(Boolean);
    try {
      const data = hasFilter ? await api.searchEvents(f) : await api.listEvents();
      if (request === latest.current) { setEvents(data); setError(''); }
    } catch (e) {
      if (request === latest.current) { setError(e.message); setEvents([]); }
    }
  }, []);

  // Debounce so we don't query on every keystroke.
  useEffect(() => {
    const t = setTimeout(() => load(filters), 300);
    return () => clearTimeout(t);
  }, [filters, load]);

  const refreshAndClose = () => { setModal(null); load(filters); };

  async function confirmDelete() {
    setBusy(true);
    try { await api.deleteEvent(modal.event.id); toast('Event deleted'); refreshAndClose(); }
    catch (e) { toast(e.message, 'error'); }
    finally { setBusy(false); }
  }

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-extrabold sm:text-4xl">Upcoming events</h1>
          <p className="mt-1 text-muted">Find something to go to and grab your tickets.</p>
        </div>
        {isAdmin && <button className="btn-primary" onClick={() => setModal({ type: 'form', event: null })}>New event</button>}
      </div>

      <EventFilters filters={filters} onChange={setFilters} />

      {error && <p role="alert" className="mb-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-danger">{error}</p>}
      {events === null && <p className="py-12 text-center text-muted">Loading events…</p>}
      {events?.length === 0 && !error && (
        <div className="rounded-2xl border border-dashed border-line py-12 text-center">
          <p className="font-display text-xl font-extrabold">No events match</p>
          <p className="mt-1 text-sm text-muted">Try a different search, or clear the filters to see everything coming up.</p>
        </div>
      )}
      <div className="grid gap-5 lg:grid-cols-2">
        {events?.map((ev) => (
          <EventCard key={ev.id} event={ev} isAdmin={isAdmin}
            onBook={(event) => setModal({ type: 'book', event })}
            onEdit={(event) => setModal({ type: 'form', event })}
            onAddSeats={(event) => setModal({ type: 'seats', event })}
            onDelete={(event) => setModal({ type: 'delete', event })} />
        ))}
      </div>

      {modal?.type === 'book' && <BookModal event={modal.event} onClose={() => setModal(null)} onBooked={refreshAndClose} />}
      {modal?.type === 'form' && <EventFormModal event={modal.event} onClose={() => setModal(null)} onDone={refreshAndClose} />}
      {modal?.type === 'seats' && <AddSeatsModal event={modal.event} onClose={() => setModal(null)} onDone={refreshAndClose} />}
      {modal?.type === 'delete' && (
        <ConfirmDialog title="Delete this event?" confirmLabel="Delete event" busy={busy} onConfirm={confirmDelete} onClose={() => setModal(null)}
          message={`“${modal.event.name}” and all bookings made for it will be permanently removed.`} />
      )}
    </>
  );
}
