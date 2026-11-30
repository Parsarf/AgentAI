import { useEffect, useState } from 'react';
import * as I from '../components/Icons';
import Backdrop from '../components/Backdrop';
import { api, resetCsrf } from '../lib/api';
import { codeFromLocation, signInMessage, signUpMessage } from '../lib/signup';
import { useData } from '../state/data';

type Mode = 'in' | 'up' | 'sent' | 'verifying' | 'pending' | 'badlink';

/** What Lumina is, in one line: the same words as the front page (platform/deploy/vercel/public/index.html). */
export const VALUE_LINE = 'An AI assistant that browses the web, works through your mail and calendar, and asks before it sends or changes anything.';

/** /app/?signup=1 (the front page's "Request an invitation") opens the request form, when requests are open. */
const asksToRequest = () => new URLSearchParams(window.location.search).get('signup') === '1';

function Footer() {
  return <p className="login-foot faint"><a href="/privacy">Privacy</a><span aria-hidden="true">·</span><a href="/privacy#contact">Contact</a></p>;
}

function Brand() {
  return <div className="brand login-brand" aria-hidden="true"><I.Spark /> LUMINA</div>;
}

export default function Login() {
  const { signIn } = useData();
  const code = codeFromLocation(window.location.pathname, window.location.search);
  const [mode, setMode] = useState<Mode>(code ? 'verifying' : 'in');
  /** Whether invitation requests are open (`open_signups`); null until the server answers. */
  const [open, setOpen] = useState<boolean | null>(null);
  const [email, setEmail] = useState(''); const [pw, setPw] = useState(''); const [pw2, setPw2] = useState(''); const [trap, setTrap] = useState('');
  const [err, setErr] = useState(''); const [busy, setBusy] = useState(false);

  useEffect(() => {
    let stop = false;
    fetch('/v1/signup/config', { credentials: 'same-origin' }).then(r => r.json())
      .then(r => { if (stop) return; const yes = r.open === true; setOpen(yes); if (yes && !code && asksToRequest()) setMode('up'); })
      .catch(() => { if (!stop) setOpen(false); });
    return () => { stop = true; };
  }, [code]);
  useEffect(() => {
    if (!code) return; let stop = false;
    api('POST', '/auth/signup/verify', { code }).then(() => { if (!stop) setMode('pending'); }).catch(() => { if (!stop) setMode('badlink'); });
    return () => { stop = true; };
  }, [code]);

  const signin = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr('');
    try { await signIn(email, pw); } catch (x) { setErr(signInMessage(x)); } finally { setBusy(false); }
  };
  const signup = async (e: React.FormEvent) => {
    e.preventDefault(); setErr('');
    if (pw !== pw2) { setErr('The two passwords are different.'); return; }
    setBusy(true);
    try { await api('POST', '/auth/signup', { email, password: pw, website: trap }); resetCsrf(); setMode('sent'); } catch (x) { setErr(signUpMessage(x)); } finally { setBusy(false); }
  };
  const show = (next: 'in' | 'up') => { window.history.replaceState(null, '', next === 'up' ? '/app/?signup=1' : '/app/'); setMode(next); setErr(''); };
  const back = () => show('in');

  return (
    <div className="login"><Backdrop />
      {(mode === 'in' || mode === 'up') && (
        <form className="panel login-card" onSubmit={mode === 'in' ? signin : signup} aria-labelledby="login-h">
          <Brand />
          <h1 id="login-h" className="login-h">{mode === 'in' ? 'Sign in to Lumina' : 'Request an invitation'}</h1>
          <p className="muted">{mode === 'in' ? VALUE_LINE : 'You will confirm your email, then we approve new accounts one by one.'}</p>
          <div className="login-field">
            <label htmlFor="email">Email</label>
            <input id="email" name="email" type="email" autoComplete="username" autoCapitalize="none" spellCheck={false} autoFocus required value={email} onChange={e => setEmail(e.target.value)} />
          </div>
          <div className="login-field">
            <label htmlFor="password">{mode === 'up' ? 'Choose a password' : 'Password'}</label>
            <input id="password" name="password" type="password" autoComplete={mode === 'in' ? 'current-password' : 'new-password'} required minLength={mode === 'up' ? 12 : undefined}
              aria-describedby={mode === 'up' ? 'password-hint' : undefined} value={pw} onChange={e => setPw(e.target.value)} />
            {mode === 'up' && <p id="password-hint" className="faint small">At least 12 characters.</p>}
          </div>
          {mode === 'up' && <>
            <div className="login-field">
              <label htmlFor="password2">Repeat the password</label>
              <input id="password2" name="password2" type="password" autoComplete="new-password" required value={pw2} onChange={e => setPw2(e.target.value)} />
            </div>
            <input className="trap" tabIndex={-1} autoComplete="off" aria-hidden="true" name="website" value={trap} onChange={e => setTrap(e.target.value)} />
          </>}
          <button type="submit" className="btn primary" disabled={busy}>{mode === 'in' ? (busy ? 'Signing in…' : 'Sign in') : (busy ? 'Sending…' : 'Request an invitation')}</button>
          {err && <p className="err" role="alert">{err}</p>}
          {mode === 'in' && <a className="faint" href="/account/recover/">Forgot your password?</a>}
          {open === true && (mode === 'in'
            ? <p className="login-switch muted">New to Lumina? <button type="button" className="linkish" onClick={() => show('up')}>Request an invitation</button></p>
            : <p className="login-switch muted">Have an account? <button type="button" className="linkish" onClick={() => show('in')}>Sign in</button></p>)}
          {open === false && mode === 'in' && <p className="login-switch muted">Lumina is in private beta. To ask for an invitation, <a href="/privacy#contact">contact us</a>.</p>}
          <Footer />
        </form>)}
      {mode === 'sent' && (
        <section className="panel card login-card" aria-labelledby="login-h">
          <Brand />
          <h1 id="login-h" className="login-h">Check your email</h1>
          <p className="muted">If the address can receive mail, a confirmation link is on its way. It works for 15 minutes. After you confirm, your request waits for approval and we email you when your account is ready.</p>
          <p><button type="button" className="btn" onClick={back}>Back to sign in</button></p>
          <Footer />
        </section>)}
      {mode === 'verifying' && <p className="muted" role="status">Confirming your email…</p>}
      {mode === 'pending' && (
        <section className="panel card login-card" aria-labelledby="login-h">
          <Brand />
          <h1 id="login-h" className="login-h">Email confirmed, waiting for approval</h1>
          <p className="muted">We will email you as soon as your account is ready. Then you can sign in with the email and password you chose.</p>
          <p><button type="button" className="btn" onClick={back}>Go to sign in</button></p>
          <Footer />
        </section>)}
      {mode === 'badlink' && (
        <section className="panel card login-card" aria-labelledby="login-h">
          <Brand />
          <h1 id="login-h" className="login-h">This link did not work</h1>
          <p className="muted">It may have expired (links last 15 minutes) or already been used. Request an invitation again with the same email to get a new link.</p>
          <p><button type="button" className="btn" onClick={back}>Back to sign in</button></p>
          <Footer />
        </section>)}
    </div>);
}
