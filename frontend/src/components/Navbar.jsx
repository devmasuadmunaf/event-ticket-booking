import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../AuthContext';

export default function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const link = ({ isActive }) => `rounded-lg px-3 py-1.5 text-sm font-semibold ${isActive ? 'bg-brand-soft text-brand' : 'text-muted hover:text-ink'}`;

  return (
    <header className="border-b border-line bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <NavLink to="/" className="font-display text-2xl font-extrabold tracking-tight text-brand">Passline</NavLink>
        {user && (
          <nav className="flex items-center gap-1 sm:gap-2">
            <NavLink to="/" end className={link}>Events</NavLink>
            <NavLink to="/bookings" className={link}>My bookings</NavLink>
            <span className="ml-2 hidden text-sm text-muted sm:inline">
              {user.name}{isAdmin && <span className="ml-1 rounded bg-ink px-1.5 py-0.5 text-xs text-white">admin</span>}
            </span>
            <button className="btn-ghost ml-1" onClick={() => { logout(); navigate('/login'); }}>Log out</button>
          </nav>
        )}
      </div>
    </header>
  );
}
