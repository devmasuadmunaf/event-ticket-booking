import { CURRENCY } from './config';

const money = new Intl.NumberFormat(undefined, { style: 'currency', currency: CURRENCY, maximumFractionDigits: 2 });
export const formatMoney = (n) => (n === 0 ? 'Free' : money.format(n));

export const formatDateTime = (iso) =>
  new Date(iso).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit' });

export const dayOf = (iso) => new Date(iso).getDate();
export const monthOf = (iso) => new Date(iso).toLocaleString(undefined, { month: 'short' });
export const timeOf = (iso) => new Date(iso).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' });

// <input type="datetime-local"> works in local time without a zone; convert both ways.
export const toInputValue = (iso) => {
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};
export const fromInputValue = (value) => new Date(value).toISOString();
