import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import Login, { VALUE_LINE } from './Login';
import { api } from '../lib/api';

vi.mock('../lib/api', () => ({ api: vi.fn(), resetCsrf: vi.fn(), ApiError: class extends Error {} }));
vi.mock('../components/Backdrop', () => ({ default: () => null }));
const { signIn } = vi.hoisted(() => ({ signIn: vi.fn() }));
vi.mock('../state/data', () => ({ useData: () => ({ signIn }) }));

/** The server's answer to /v1/signup/config: whether invitation requests are open (`open_signups`). */
const requests = (open: boolean) => vi.stubGlobal('fetch', vi.fn(async () => ({ json: async () => ({ open }) })));
const at = (path: string) => window.history.replaceState(null, '', path);

beforeEach(() => at('/app/'));
afterEach(() => { cleanup(); vi.clearAllMocks(); vi.unstubAllGlobals(); });

// Experience remodel R1 (A1, A7): one h1, visible labels, the value line, a way to ask for an invitation, and Privacy · Contact.
describe('Login', () => {
  it('signs in with visible labels, one h1 and the value line', async () => {
    requests(false); signIn.mockResolvedValue(undefined);
    render(<Login />);
    expect(screen.getAllByRole('heading', { level: 1 }).map(h => h.textContent)).toEqual(['Sign in to Lumina']);
    expect(screen.getByText(VALUE_LINE)).toBeTruthy();
    const email = screen.getByLabelText('Email'); const password = screen.getByLabelText('Password');
    for (const label of document.querySelectorAll('label')) expect(label.className).not.toContain('sr');
    expect(email.getAttribute('placeholder')).toBeNull();
    fireEvent.change(email, { target: { value: 'me@example.com' } }); fireEvent.change(password, { target: { value: 'a long password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    await waitFor(() => expect(signIn).toHaveBeenCalledWith('me@example.com', 'a long password'));
    expect(screen.getByRole('link', { name: 'Forgot your password?' }).getAttribute('href')).toBe('/account/recover/');
    expect(screen.getByRole('link', { name: 'Privacy' }).getAttribute('href')).toBe('/privacy');
    expect(screen.getByRole('link', { name: 'Contact' }).getAttribute('href')).toBe('/privacy#contact');
  });

  it('offers a request for an invitation only when requests are open', async () => {
    requests(true); render(<Login />);
    fireEvent.click(await screen.findByRole('button', { name: 'Request an invitation' }));
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Request an invitation');
    expect(screen.getByText('You will confirm your email, then we approve new accounts one by one.')).toBeTruthy();
    expect(screen.getByLabelText('Choose a password').getAttribute('aria-describedby')).toBe('password-hint');
    expect(screen.getByLabelText('Repeat the password')).toBeTruthy();
    expect(window.location.search).toBe('?signup=1');
    expect(screen.queryByText(/Lumina is in private beta/)).toBeNull();
  });

  it('opens the request form from /app/?signup=1, and sends it', async () => {
    at('/app/?signup=1'); requests(true); vi.mocked(api).mockResolvedValue({} as any);
    render(<Login />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Request an invitation' })).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'new@example.com' } });
    fireEvent.change(screen.getByLabelText('Choose a password'), { target: { value: 'a long password' } });
    fireEvent.change(screen.getByLabelText('Repeat the password'), { target: { value: 'a long password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Request an invitation' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Check your email' })).toBeTruthy();
    expect(vi.mocked(api)).toHaveBeenCalledWith('POST', '/auth/signup', { email: 'new@example.com', password: 'a long password', website: '' });
  });

  it('says how to ask for an invitation while requests are closed, even from /app/?signup=1', async () => {
    at('/app/?signup=1'); requests(false); render(<Login />);
    expect(await screen.findByText(/Lumina is in private beta/)).toBeTruthy();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Sign in to Lumina');
    expect(screen.getByRole('link', { name: 'contact us' }).getAttribute('href')).toBe('/privacy#contact');
    expect(screen.queryByRole('button', { name: 'Request an invitation' })).toBeNull();
  });

  it('confirms the email from the link and says it waits for approval', async () => {
    at('/app/verify?code=' + 'a'.repeat(32)); requests(true); vi.mocked(api).mockResolvedValue({} as any);
    render(<Login />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Email confirmed, waiting for approval' })).toBeTruthy();
    expect(vi.mocked(api)).toHaveBeenCalledWith('POST', '/auth/signup/verify', { code: 'a'.repeat(32) });
  });
});
