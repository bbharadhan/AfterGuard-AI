import { useState } from 'react';

export default function AuthScreen({ onAuthenticate, registrationEnabled, serviceError }) {
  const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const registering = mode === 'register';

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      await onAuthenticate({ mode, email: email.trim(), password });
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <a className="brand auth-brand" href="/" aria-label="AfterGuard AI home">
        <span className="brand-mark" aria-hidden="true">A</span>
        <span>AfterGuard <span className="brand-light">AI</span></span>
      </a>
      <section className="auth-card" aria-labelledby="auth-title">
        <p className="eyebrow">Your private workspace</p>
        <h1 id="auth-title">{registering ? 'Create your account' : 'Welcome back'}</h1>
        <p className="auth-description">Your incident details are saved to your account and kept separate from other users.</p>
        <form className="stack-form" onSubmit={handleSubmit}>
          <label htmlFor="auth-email">Email</label>
          <input
            autoComplete="email"
            id="auth-email"
            name="email"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
          <label htmlFor="auth-password">Password</label>
          <input
            autoComplete={registering ? 'new-password' : 'current-password'}
            id="auth-password"
            maxLength={128}
            minLength={12}
            name="password"
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
          {error && <p className="form-error" role="alert">{error}</p>}
          {serviceError && <p className="form-error" role="alert">{serviceError}</p>}
          <button className="primary-button" disabled={busy} type="submit">
            {busy ? 'Please wait…' : registering ? 'Create account' : 'Sign in'}
          </button>
        </form>
        {registrationEnabled && (
          <p className="auth-switch">
            {registering ? 'Already have an account?' : 'New to AfterGuard?'}{' '}
            <button className="text-button" onClick={() => { setMode(registering ? 'login' : 'register'); setError(''); }} type="button">
              {registering ? 'Sign in' : 'Create a local account'}
            </button>
          </p>
        )}
        <p className="auth-note">Never use a password you use elsewhere.</p>
      </section>
    </main>
  );
}
