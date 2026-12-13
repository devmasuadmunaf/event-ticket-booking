import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '../AuthContext';

export default function AuthPage() {
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  if (user) return <Navigate to="/" replace />;

  async function submit(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      if (mode === 'login') await login(form.email, form.password);
      else await register(form.name, form.email, form.password);
      navigate('/');
    } catch (err) { setError(err.message); setBusy(false); }
  }

  const isLogin = mode === 'login';
  return (
    <div className="mx-auto mt-6 grid max-w-4xl overflow-hidden rounded-2xl border border-line bg-white md:mt-12 md:grid-cols-2">
      <div className="bg-brand p-8 text-white md:p-10">
        <h1 className="font-display text-4xl font-extrabold leading-tight">Your seat is waiting.</h1>
        <p className="mt-4 max-w-xs text-white/85">Browse upcoming concerts, conferences, matches and plays. Pick your seats and manage every booking in one place.</p>
      </div>
      <form onSubmit={submit} className="p-8 md:p-10">
        <h2 className="mb-6 font-display text-2xl font-extrabold">{isLogin ? 'Log in' : 'Create your account'}</h2>
        {!isLogin && (
          <div className="mb-4"><label className="label" htmlFor="a-name">Full name</label>
            <input id="a-name" required className="field" value={form.name} onChange={set('name')} autoComplete="name" /></div>
        )}
        <div className="mb-4"><label className="label" htmlFor="a-email">Email</label>
          <input id="a-email" type="email" required className="field" value={form.email} onChange={set('email')} autoComplete="email" /></div>
        <div className="mb-4"><label className="label" htmlFor="a-pw">Password</label>
          <input id="a-pw" type="password" required minLength={isLogin ? undefined : 8} className="field" value={form.password}
            onChange={set('password')} autoComplete={isLogin ? 'current-password' : 'new-password'} />
          {!isLogin && <p className="mt-1 text-xs text-muted">At least 8 characters.</p>}</div>
        {error && <p role="alert" className="mb-4 rounded-lg bg-red-50 px-3 py-2 text-sm text-danger">{error}</p>}
        <button className="btn-primary w-full" disabled={busy}>{busy ? 'Please wait…' : isLogin ? 'Log in' : 'Create account'}</button>
        <p className="mt-4 text-center text-sm text-muted">
          {isLogin ? 'New here?' : 'Already registered?'}{' '}
          <button type="button" className="font-semibold text-brand hover:underline" onClick={() => { setMode(isLogin ? 'register' : 'login'); setError(''); }}>
            {isLogin ? 'Create an account' : 'Log in'}
          </button>
        </p>
      </form>
    </div>
  );
}
