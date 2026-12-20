import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { expect, it, vi, afterEach } from 'vitest';
import Boards from './Boards';
import { api } from '../lib/api';
vi.mock('../lib/api', () => ({ api: vi.fn() }));
afterEach(cleanup);
it('uses the selected repository and requests its report', async () => {
  vi.mocked(api).mockResolvedValueOnce({ connections: [{ id: 'c', service: 'github_issues', identity: 'org/repo' }] }).mockResolvedValueOnce({ message: 'Review is overdue' });
  render(<Boards />);
  fireEvent.click(await screen.findByText('Status report'));
  expect(await screen.findByText('Review is overdue')).toBeTruthy();
  expect(api).toHaveBeenLastCalledWith('POST', '/v1/boards/status', { connection: 'c', board: 'org/repo', operation: 'report' });
});
