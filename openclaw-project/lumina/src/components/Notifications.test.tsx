import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import Notifications from './Notifications';
import { api } from '../lib/api';
vi.mock('../lib/api', () => ({ api: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
it('unsubscribes only the requested kind and preserves the rest of the settings', async () => {
  const approval = { channels: ['in_app', 'email'], cadence: 'daily', zone: 'UTC', urgent: false, quiet: null };
  vi.mocked(api).mockResolvedValue({ enabled: true, preferences: { approval }, items: [] });
  render(<Notifications />);
  fireEvent.click(await screen.findByRole('switch', { name: 'Email' }));
  fireEvent.click(screen.getByText('Save changes'));
  await screen.findByText('Saved.');
  expect(api).toHaveBeenLastCalledWith('POST', '/v1/notifications', { kind: 'approval', settings: { ...approval, channels: ['in_app'] } });
});
