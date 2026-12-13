import { CATEGORIES } from '../config';

export const EMPTY_FILTERS = { name: '', venue: '', category: '', date_from: '', date_to: '', min_price: '', max_price: '' };

export default function EventFilters({ filters, onChange }) {
  const set = (key) => (e) => onChange({ ...filters, [key]: e.target.value });
  const active = Object.values(filters).some(Boolean);

  return (
    <section aria-label="Search and filter events" className="mb-6 rounded-2xl border border-line bg-white p-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="label" htmlFor="f-name">Event name</label>
          <input id="f-name" className="field" placeholder="e.g. summit" value={filters.name} onChange={set('name')} />
        </div>
        <div>
          <label className="label" htmlFor="f-venue">Venue</label>
          <input id="f-venue" className="field" placeholder="e.g. stadium" value={filters.venue} onChange={set('venue')} />
        </div>
        <div>
          <label className="label" htmlFor="f-cat">Category</label>
          <select id="f-cat" className="field capitalize" value={filters.category} onChange={set('category')}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="label" htmlFor="f-min">Min price</label>
            <input id="f-min" type="number" min="0" className="field" value={filters.min_price} onChange={set('min_price')} />
          </div>
          <div>
            <label className="label" htmlFor="f-max">Max price</label>
            <input id="f-max" type="number" min="0" className="field" value={filters.max_price} onChange={set('max_price')} />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="f-from">From date</label>
          <input id="f-from" type="date" className="field" value={filters.date_from} onChange={set('date_from')} />
        </div>
        <div>
          <label className="label" htmlFor="f-to">To date</label>
          <input id="f-to" type="date" className="field" value={filters.date_to} onChange={set('date_to')} />
        </div>
        <div className="flex items-end">
          <button className="btn-ghost" disabled={!active} onClick={() => onChange(EMPTY_FILTERS)}>Clear filters</button>
        </div>
      </div>
    </section>
  );
}
