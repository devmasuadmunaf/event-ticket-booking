import { dayOf, formatMoney, monthOf, timeOf } from '../format';

/**
 * The ticket stub is Passline's signature element: a dashed tear line with two punch holes
 * separates event details from the date and price. The holes use the page colour (bg-paper).
 */
export default function EventCard({ event, isAdmin, onBook, onEdit, onDelete, onAddSeats }) {
  const blocked = event.sold_out || event.has_started;
  const bookLabel = event.has_started ? 'Event started' : event.sold_out ? 'Sold out' : 'Book tickets';
  const seatsLow = !event.sold_out && event.seats_available <= 10;

  return (
    <article className="relative flex flex-col overflow-visible rounded-2xl border border-line bg-white sm:flex-row">
      <div className="flex flex-1 flex-col p-5">
        <span className="mb-2 w-fit rounded-full bg-brand-soft px-2.5 py-0.5 text-xs font-semibold capitalize text-brand">{event.category}</span>
        <h3 className="font-display text-xl font-extrabold leading-snug">{event.name}</h3>
        <p className="mt-1 text-sm text-muted">{event.venue}</p>
        <p className="mt-1 text-xs text-muted">Code {event.code}</p>

        <p className={`mt-4 text-sm font-medium ${event.sold_out ? 'text-danger' : seatsLow ? 'text-amber-700' : 'text-ok'}`}>
          {event.sold_out ? 'No seats left' : seatsLow ? `Only ${event.seats_available} seats left` : `${event.seats_available} seats available`}
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          <button className="btn-primary" disabled={blocked} onClick={() => onBook(event)}>{bookLabel}</button>
          {isAdmin && (
            <>
              <button className="btn-ghost" onClick={() => onAddSeats(event)}>Add seats</button>
              <button className="btn-ghost" onClick={() => onEdit(event)}>Edit</button>
              <button className="btn-ghost text-danger" onClick={() => onDelete(event)}>Delete</button>
            </>
          )}
        </div>
      </div>

      <div className="relative flex items-center justify-between gap-4 border-t-2 border-dashed border-line p-5 sm:w-44 sm:flex-col sm:justify-center sm:border-l-2 sm:border-t-0 sm:text-center">
        <span aria-hidden className="absolute -left-2.5 -top-2.5 h-5 w-5 rounded-full bg-paper" />
        <span aria-hidden className="absolute -top-2.5 right-[-10px] h-5 w-5 rounded-full bg-paper sm:left-[-10px] sm:right-auto sm:top-auto sm:-bottom-2.5" />
        <div>
          <p className="font-display text-4xl font-extrabold leading-none">{dayOf(event.event_datetime)}</p>
          <p className="text-sm font-semibold text-brand">{monthOf(event.event_datetime)}</p>
          <p className="text-xs text-muted">{timeOf(event.event_datetime)}</p>
        </div>
        <p className="font-display text-lg font-extrabold">{formatMoney(event.price)}</p>
      </div>
    </article>
  );
}
